from rest_framework.permissions import BasePermission


class IsAgentAuthenticated(BasePermission):
    """Require a valid agent JWT (request.agent set by AgentJWTAuthentication)."""

    def has_permission(self, request, view):
        return getattr(request, "agent", None) is not None


class IsAdminUserOrAgent(BasePermission):
    """Allow Django staff users or authenticated agents."""

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and user.is_staff:
            return True
        return getattr(request, "agent", None) is not None
