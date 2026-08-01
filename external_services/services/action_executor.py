import logging
from typing import Any

from django.conf import settings

from external_services.mcp.client import GitHubMCPClient, MCPError

logger = logging.getLogger(__name__)


class ActionExecutor:
    """Dispatches catalog actions to GitHub MCP, or a demo fake when configured."""

    def __init__(self, client: GitHubMCPClient | None = None):
        self._client = client or GitHubMCPClient()

    def execute(self, action_slug: str, params: dict[str, Any]) -> Any:
        if getattr(settings, "USE_FAKE_EXECUTOR", False):
            logger.info("USE_FAKE_EXECUTOR=1 — returning demo payload for %s", action_slug)
            return {
                "demo": True,
                "action": action_slug,
                "params": params or {},
                "message": "Fake executor result (set USE_FAKE_EXECUTOR=false + GitHub PAT for live MCP).",
            }
        try:
            return self._client.call_tool(action_slug, params or {})
        except MCPError:
            raise
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("Unexpected MCP execution failure for %s", action_slug)
            raise MCPError(str(exc)) from exc
