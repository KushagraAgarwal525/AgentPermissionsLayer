from rest_framework.response import Response
from rest_framework.views import APIView

from external_services.models import Agent
from external_services.permissions import IsAdminUserOrAgent, IsAgentAuthenticated
from external_services.serializers import PermissionOverridesSerializer
from external_services.services.permission_service import PermissionService


class AgentPermissionsView(APIView):
    permission_classes = [IsAdminUserOrAgent]

    def _get_agent(self, request, agent_id):
        try:
            agent = Agent.objects.get(id=agent_id)
        except Agent.DoesNotExist:
            return None
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and user.is_staff:
            return agent
        req_agent = getattr(request, "agent", None)
        if req_agent is not None and str(req_agent.id) == str(agent.id):
            return agent
        return False  # forbidden

    def get(self, request, agent_id):
        agent = self._get_agent(request, agent_id)
        if agent is None:
            return Response(
                {"status": "error", "code": "not_found", "message": "Agent not found."},
                status=404,
            )
        if agent is False:
            return Response(
                {"status": "error", "code": "permission_denied", "message": "Forbidden."},
                status=403,
            )
        return Response({"agent_id": str(agent.id), "overrides": PermissionService.list_overrides(agent)})

    def put(self, request, agent_id):
        agent = self._get_agent(request, agent_id)
        if agent is None:
            return Response(
                {"status": "error", "code": "not_found", "message": "Agent not found."},
                status=404,
            )
        if agent is False:
            return Response(
                {"status": "error", "code": "permission_denied", "message": "Forbidden."},
                status=403,
            )
        serializer = PermissionOverridesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        overrides = PermissionService.replace_overrides(
            agent, serializer.validated_data["overrides"]
        )
        return Response({"agent_id": str(agent.id), "overrides": overrides})
