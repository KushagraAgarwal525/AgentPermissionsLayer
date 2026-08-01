from __future__ import annotations

import jsonschema
from django.utils import timezone

from external_services.enums import AuditOutcome, PermissionChoice, TicketStatus
from external_services.mcp.client import MCPError
from external_services.models import Action, Agent, ApprovalTicket, Toolkit
from external_services.services.action_executor import ActionExecutor
from external_services.services.audit_service import AuditService
from external_services.services.permission_service import resolve_permission


class CallResult:
    def __init__(self, *, http_status: int, body: dict):
        self.http_status = http_status
        self.body = body


class CallService:
    def __init__(self, executor: ActionExecutor | None = None):
        self.executor = executor or ActionExecutor()

    def call(self, agent: Agent, toolkit_slug: str, action_slug: str, params: dict) -> CallResult:
        started = timezone.now()
        try:
            toolkit = Toolkit.objects.get(slug=toolkit_slug)
            action = Action.objects.get(toolkit=toolkit, slug=action_slug, is_enabled=True)
        except (Toolkit.DoesNotExist, Action.DoesNotExist):
            return CallResult(
                http_status=404,
                body={"status": "error", "code": "not_found", "message": "Toolkit or action not found."},
            )

        params = params or {}
        try:
            if action.input_schema:
                jsonschema.validate(instance=params, schema=action.input_schema)
        except jsonschema.ValidationError as exc:
            AuditService.append(
                agent=agent,
                toolkit=toolkit.slug,
                action=action.slug,
                params=params,
                outcome=AuditOutcome.ERROR,
                http_status=400,
            )
            return CallResult(
                http_status=400,
                body={
                    "status": "error",
                    "code": "bad_request",
                    "message": f"Invalid params: {exc.message}",
                },
            )

        permission = resolve_permission(agent, action)
        latency = int((timezone.now() - started).total_seconds() * 1000)

        if permission == PermissionChoice.DENY:
            AuditService.append(
                agent=agent,
                toolkit=toolkit.slug,
                action=action.slug,
                params=params,
                outcome=AuditOutcome.DENIED,
                http_status=403,
                latency_ms=latency,
            )
            return CallResult(
                http_status=403,
                body={
                    "status": "denied",
                    "message": "This action is not permitted for this agent.",
                },
            )

        if permission == PermissionChoice.APPROVAL:
            ticket = ApprovalTicket.objects.create(
                agent=agent,
                action=action,
                params=params,
                status=TicketStatus.PENDING,
            )
            AuditService.append(
                agent=agent,
                toolkit=toolkit.slug,
                action=action.slug,
                params=params,
                outcome=AuditOutcome.PENDING,
                http_status=202,
                latency_ms=latency,
                ticket_id=ticket.id,
            )
            return CallResult(
                http_status=202,
                body={
                    "status": "pending_approval",
                    "ticket_id": str(ticket.id),
                    "message": "This action requires human approval before execution.",
                },
            )

        # ALLOW
        try:
            result = self.executor.execute(action.slug, params)
        except MCPError as exc:
            AuditService.append(
                agent=agent,
                toolkit=toolkit.slug,
                action=action.slug,
                params=params,
                outcome=AuditOutcome.ERROR,
                http_status=502,
                latency_ms=int((timezone.now() - started).total_seconds() * 1000),
            )
            return CallResult(
                http_status=502,
                body={
                    "status": "error",
                    "code": "upstream_error",
                    "message": f"Upstream tool failed: {exc}",
                },
            )

        AuditService.append(
            agent=agent,
            toolkit=toolkit.slug,
            action=action.slug,
            params=params,
            outcome=AuditOutcome.EXECUTED,
            http_status=200,
            latency_ms=int((timezone.now() - started).total_seconds() * 1000),
        )
        return CallResult(
            http_status=200,
            body={"status": "executed", "result": result},
        )
