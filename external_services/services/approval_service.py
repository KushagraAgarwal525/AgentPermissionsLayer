from django.db import transaction
from django.utils import timezone

from external_services.enums import AuditOutcome, TicketStatus
from external_services.mcp.client import MCPError
from external_services.models import ApprovalTicket
from external_services.services.action_executor import ActionExecutor
from external_services.services.audit_service import AuditService


class ApprovalService:
    def __init__(self, executor: ActionExecutor | None = None):
        self.executor = executor or ActionExecutor()

    def get_status(self, ticket: ApprovalTicket) -> dict:
        self._expire_if_needed(ticket)
        ticket.refresh_from_db()

        if ticket.status == TicketStatus.PENDING:
            return {"status": "pending"}
        if ticket.status == TicketStatus.APPROVED:
            return {"status": "approved", "result": ticket.result}
        if ticket.status == TicketStatus.REJECTED:
            return {"status": "rejected", "reason": ticket.rejection_reason}
        return {"status": "expired"}

    @transaction.atomic
    def resolve(
        self,
        ticket_id,
        *,
        decision: str,
        reason: str = "",
        resolved_by=None,
    ) -> tuple[int, dict]:
        try:
            ticket = (
                ApprovalTicket.objects.select_for_update()
                .select_related("agent", "action", "action__toolkit")
                .get(id=ticket_id)
            )
        except ApprovalTicket.DoesNotExist:
            return 404, {"status": "error", "code": "not_found", "message": "Ticket not found."}

        self._expire_if_needed(ticket)
        ticket.refresh_from_db()

        if ticket.status != TicketStatus.PENDING:
            return 409, {
                "status": "error",
                "code": "conflict",
                "message": f"Ticket is already {ticket.status.lower()}.",
            }

        decision = (decision or "").lower()
        if decision == "rejected":
            if not reason:
                return 400, {
                    "status": "error",
                    "code": "bad_request",
                    "message": "Rejection reason is required.",
                }
            ticket.status = TicketStatus.REJECTED
            ticket.rejection_reason = reason
            ticket.resolved_at = timezone.now()
            ticket.resolved_by = resolved_by
            ticket.save(update_fields=["status", "rejection_reason", "resolved_at", "resolved_by"])
            AuditService.append(
                agent=ticket.agent,
                toolkit=ticket.action.toolkit.slug,
                action=ticket.action.slug,
                params=ticket.params,
                outcome=AuditOutcome.REJECTED,
                http_status=200,
                ticket_id=ticket.id,
            )
            return 200, {"status": "rejected", "reason": reason}

        if decision != "approved":
            return 400, {
                "status": "error",
                "code": "bad_request",
                "message": "decision must be 'approved' or 'rejected'.",
            }

        try:
            result = self.executor.execute(ticket.action.slug, ticket.params)
        except MCPError as exc:
            AuditService.append(
                agent=ticket.agent,
                toolkit=ticket.action.toolkit.slug,
                action=ticket.action.slug,
                params=ticket.params,
                outcome=AuditOutcome.ERROR,
                http_status=502,
                ticket_id=ticket.id,
            )
            return 502, {
                "status": "error",
                "code": "upstream_error",
                "message": f"Upstream tool failed: {exc}",
            }

        ticket.status = TicketStatus.APPROVED
        ticket.result = result
        ticket.resolved_at = timezone.now()
        ticket.resolved_by = resolved_by
        ticket.save(update_fields=["status", "result", "resolved_at", "resolved_by"])
        AuditService.append(
            agent=ticket.agent,
            toolkit=ticket.action.toolkit.slug,
            action=ticket.action.slug,
            params=ticket.params,
            outcome=AuditOutcome.APPROVED,
            http_status=200,
            ticket_id=ticket.id,
        )
        return 200, {"status": "approved", "result": result}

    def _expire_if_needed(self, ticket: ApprovalTicket) -> None:
        if ticket.status == TicketStatus.PENDING and ticket.expires_at <= timezone.now():
            ticket.status = TicketStatus.EXPIRED
            ticket.resolved_at = timezone.now()
            ticket.save(update_fields=["status", "resolved_at"])
            AuditService.append(
                agent=ticket.agent,
                toolkit=ticket.action.toolkit.slug,
                action=ticket.action.slug,
                params=ticket.params,
                outcome=AuditOutcome.EXPIRED,
                http_status=200,
                ticket_id=ticket.id,
            )
