from rest_framework.response import Response
from rest_framework.views import APIView

from external_services.permissions import IsAdminUserOrAgent
from external_services.services.audit_service import AuditService


class AuditLogView(APIView):
    permission_classes = [IsAdminUserOrAgent]

    def get(self, request):
        agent_id = request.query_params.get("agent_id")
        toolkit = request.query_params.get("toolkit")
        outcome = request.query_params.get("outcome")

        user = getattr(request, "user", None)
        is_staff = user is not None and user.is_authenticated and user.is_staff
        req_agent = getattr(request, "agent", None)

        if not is_staff:
            if req_agent is None:
                return Response(
                    {"status": "error", "code": "unauthorized", "message": "Authentication required."},
                    status=401,
                )
            # Agents may only query their own audit rows.
            agent_id = str(req_agent.id)

        rows = AuditService.query(agent_id=agent_id, toolkit=toolkit, outcome=outcome)
        return Response(
            {
                "results": [
                    {
                        "id": str(row.id),
                        "agent_id": str(row.agent_id),
                        "agent_name": row.agent_name,
                        "toolkit": row.toolkit,
                        "action": row.action,
                        "params": row.params,
                        "outcome": row.outcome,
                        "http_status": row.http_status,
                        "latency_ms": row.latency_ms,
                        "ticket_id": str(row.ticket_id) if row.ticket_id else None,
                        "created_at": row.created_at.isoformat(),
                    }
                    for row in rows
                ]
            }
        )
