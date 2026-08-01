from external_services.models import Action, Toolkit
from external_services.services.permission_service import resolve_permission


class ToolkitService:
    @staticmethod
    def list_toolkits() -> list[dict]:
        return [
            {"slug": t.slug, "name": t.name, "description": t.description}
            for t in Toolkit.objects.all()
        ]

    @staticmethod
    def list_actions(toolkit_slug: str, agent=None) -> dict:
        toolkit = Toolkit.objects.get(slug=toolkit_slug)
        actions = []
        for action in toolkit.actions.filter(is_enabled=True):
            permission = (
                resolve_permission(agent, action) if agent is not None else action.default_permission
            )
            actions.append(
                {
                    "slug": action.slug,
                    "name": action.name,
                    "description": action.description,
                    "permission": permission,
                }
            )
        return {"toolkit": toolkit.slug, "actions": actions}

    @staticmethod
    def get_schema(toolkit_slug: str, action_slug: str) -> dict:
        action = Action.objects.select_related("toolkit").get(
            toolkit__slug=toolkit_slug, slug=action_slug
        )
        return {
            "toolkit": action.toolkit.slug,
            "action": action.slug,
            "input_schema": action.input_schema,
            "output_schema": action.output_schema,
        }
