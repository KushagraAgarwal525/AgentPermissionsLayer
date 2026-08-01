from rest_framework.authentication import BasicAuthentication, SessionAuthentication
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from external_services.models import ApprovalTicket
from external_services.permissions import IsAgentAuthenticated
from external_services.serializers import ResolveSerializer
from external_services.services.approval_service import ApprovalService


class ApprovalStatusView(APIView):
    permission_classes = [IsAgentAuthenticated]

    def get(self, request, ticket_id):
        try:
            ticket = ApprovalTicket.objects.select_related(
                "agent", "action", "action__toolkit"
            ).get(id=ticket_id)
        except ApprovalTicket.DoesNotExist:
            return Response(
                {"status": "error", "code": "not_found", "message": "Ticket not found."},
                status=404,
            )
        if ticket.agent_id != request.agent.id:
            return Response(
                {"status": "error", "code": "permission_denied", "message": "Not your ticket."},
                status=403,
            )
        return Response(ApprovalService().get_status(ticket))


class ResolveApprovalView(APIView):
    """Human reviewer endpoint — Django staff auth, no agent JWT."""

    authentication_classes = [SessionAuthentication, BasicAuthentication]
    permission_classes = [IsAdminUser]

    def patch(self, request, ticket_id):
        serializer = ResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        status_code, body = ApprovalService().resolve(
            ticket_id,
            decision=serializer.validated_data["decision"],
            reason=serializer.validated_data.get("reason") or "",
            resolved_by=request.user if request.user.is_authenticated else None,
        )
        return Response(body, status=status_code)
