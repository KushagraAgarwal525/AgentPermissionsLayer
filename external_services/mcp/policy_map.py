"""Default permission map applied during GitHub MCP registration."""

from external_services.enums import PermissionChoice

# Exact MCP tool names vary by server version; match by slug.
ALLOW_SLUGS = {
    "get_issue",
    "list_issues",
    "get_file_contents",
    "search_code",
    "search_issues",
    "search_repositories",
    "get_pull_request",
    "list_pull_requests",
}

APPROVAL_SLUGS = {
    "create_issue",
    "update_issue",
    "add_issue_comment",
    "create_pull_request",
    "create_or_update_file",
    "push_files",
    "create_branch",
    "merge_pull_request",
    "update_pull_request",
    "create_pull_request_review",
}

DENY_SLUGS = {
    "delete_file",
    "create_repository",  # high-impact; gate as deny for demo clarity if present
}


def permission_for_tool(slug: str) -> str:
    if slug in DENY_SLUGS:
        return PermissionChoice.DENY
    if slug in ALLOW_SLUGS:
        return PermissionChoice.ALLOW
    if slug in APPROVAL_SLUGS:
        return PermissionChoice.APPROVAL
    # Fail-closed default for anything unknown.
    return PermissionChoice.APPROVAL
