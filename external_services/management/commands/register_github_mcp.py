from django.core.management.base import BaseCommand, CommandError

from external_services.mcp.client import MCPError
from external_services.mcp.registrar import register_github_toolkit


class Command(BaseCommand):
    help = "Discover tools from the live GitHub MCP server and register them in the catalog."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-defaults",
            action="store_true",
            help="Re-apply policy_map defaults even for existing actions.",
        )

    def handle(self, *args, **options):
        try:
            toolkit, count = register_github_toolkit(reset_defaults=options["reset_defaults"])
        except MCPError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Registered toolkit '{toolkit.slug}' with {count} actions."
            )
        )
