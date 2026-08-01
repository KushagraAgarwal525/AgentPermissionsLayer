from django.db import transaction

from external_services.mcp.client import GitHubMCPClient
from external_services.mcp.policy_map import permission_for_tool
from external_services.models import Action, Toolkit


@transaction.atomic
def register_github_toolkit(
    *,
    client: GitHubMCPClient | None = None,
    reset_defaults: bool = False,
) -> tuple[Toolkit, int]:
    """
    Discover tools from the live GitHub MCP server and upsert Toolkit/Action rows.
    Returns (toolkit, action_count).
    """
    client = client or GitHubMCPClient()
    tools = client.list_tools()

    toolkit, _ = Toolkit.objects.update_or_create(
        slug="github",
        defaults={
            "name": "GitHub",
            "description": "Live GitHub MCP toolkit (issues, PRs, files, search).",
        },
    )

    seen: set[str] = set()
    for tool in tools:
        slug = tool["name"]
        seen.add(slug)
        defaults = {
            "name": slug.replace("_", " ").title(),
            "description": tool.get("description") or "",
            "input_schema": tool.get("input_schema") or {},
            "output_schema": {"type": "object"},
            "is_enabled": True,
        }
        action, created = Action.objects.get_or_create(
            toolkit=toolkit,
            slug=slug,
            defaults={**defaults, "default_permission": permission_for_tool(slug)},
        )
        if not created:
            action.name = defaults["name"]
            action.description = defaults["description"]
            action.input_schema = defaults["input_schema"]
            action.output_schema = defaults["output_schema"]
            action.is_enabled = True
            if reset_defaults:
                action.default_permission = permission_for_tool(slug)
            action.save()

    # Disable tools that disappeared from the server (do not delete — preserves history refs).
    toolkit.actions.exclude(slug__in=seen).update(is_enabled=False)
    return toolkit, len(seen)
