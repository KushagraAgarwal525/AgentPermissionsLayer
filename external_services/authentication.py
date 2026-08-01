from rest_framework import authentication, exceptions

from external_services.models import Agent
from external_services.services.auth_service import AuthService


class AgentPrincipal:
    """Stand-in for request.user when an agent JWT authenticates."""

    is_authenticated = True
    is_staff = False
    is_superuser = False
    is_anonymous = False

    def __init__(self, agent: Agent):
        self.agent = agent
        self.pk = None
        self.id = None
        self.username = f"agent:{agent.name}"

    def __str__(self) -> str:
        return self.username


class AgentJWTAuthentication(authentication.BaseAuthentication):
    """Authenticate agents via Bearer JWT. Sets request.agent."""

    keyword = "Bearer"

    def authenticate(self, request):
        header = authentication.get_authorization_header(request).decode("utf-8")
        if not header:
            return None

        parts = header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            return None

        token = parts[1]
        try:
            payload = AuthService.verify_token(token)
        except ValueError as exc:
            raise exceptions.AuthenticationFailed(str(exc)) from exc

        try:
            agent = Agent.objects.get(id=payload["agent_id"])
        except Agent.DoesNotExist as exc:
            raise exceptions.AuthenticationFailed("Agent not found.") from exc

        if not agent.is_active:
            raise exceptions.AuthenticationFailed("Agent is inactive.")

        request.agent = agent
        return (AgentPrincipal(agent), token)

    def authenticate_header(self, request):
        return self.keyword
