from django.core.management.base import BaseCommand

from external_services.enums import PermissionChoice
from external_services.models import Action, Toolkit


DEMO_ACTIONS = [
    {
        "slug": "get_issue",
        "name": "Get Issue",
        "description": "Read a GitHub issue by number.",
        "permission": PermissionChoice.ALLOW,
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "issue_number": {"type": "number"},
            },
            "required": ["owner", "repo", "issue_number"],
        },
    },
    {
        "slug": "create_issue",
        "name": "Create Issue",
        "description": "Create a GitHub issue.",
        "permission": PermissionChoice.APPROVAL,
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "title": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["owner", "repo", "title"],
        },
    },
    {
        "slug": "update_issue",
        "name": "Update Issue",
        "description": "Update a GitHub issue.",
        "permission": PermissionChoice.APPROVAL,
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "issue_number": {"type": "number"},
                "title": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["owner", "repo", "issue_number"],
        },
    },
    {
        "slug": "delete_file",
        "name": "Delete File",
        "description": "Delete a file from a repository (destructive).",
        "permission": PermissionChoice.DENY,
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "path": {"type": "string"},
                "message": {"type": "string"},
            },
            "required": ["owner", "repo", "path", "message"],
        },
    },
]


class Command(BaseCommand):
    help = (
        "Seed a minimal github toolkit catalog for local/demo use without calling MCP. "
        "Prefer `register_github_mcp` when a GitHub PAT is available."
    )

    def handle(self, *args, **options):
        toolkit, _ = Toolkit.objects.update_or_create(
            slug="github",
            defaults={
                "name": "GitHub",
                "description": "GitHub toolkit (demo catalog; use register_github_mcp for live discovery).",
            },
        )
        for item in DEMO_ACTIONS:
            Action.objects.update_or_create(
                toolkit=toolkit,
                slug=item["slug"],
                defaults={
                    "name": item["name"],
                    "description": item["description"],
                    "input_schema": item["input_schema"],
                    "output_schema": {"type": "object"},
                    "default_permission": item["permission"],
                    "is_enabled": True,
                },
            )
        self.stdout.write(
            self.style.SUCCESS(f"Seeded toolkit '{toolkit.slug}' with {len(DEMO_ACTIONS)} demo actions.")
        )
