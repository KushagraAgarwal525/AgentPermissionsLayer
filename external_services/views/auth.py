from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from external_services.models import Agent
from external_services.serializers import IssueTokenSerializer
from external_services.services.auth_service import AuthService


class IssueTokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = IssueTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            agent = Agent.objects.get(id=serializer.validated_data["agent_id"])
        except Agent.DoesNotExist:
            return Response(
                {"status": "error", "code": "unauthorized", "message": "Agent not found."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not agent.is_active:
            return Response(
                {"status": "error", "code": "unauthorized", "message": "Agent is inactive."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        try:
            payload = AuthService.issue_token(agent)
        except ValueError as exc:
            return Response(
                {"status": "error", "code": "unauthorized", "message": str(exc)},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response(payload, status=status.HTTP_200_OK)
