from external_services.models import Action, Agent, PermissionOverride


def resolve_permission(agent: Agent, action: Action) -> str:
    """Sparse override lookup; fall back to action default."""
    override = (
        PermissionOverride.objects.filter(agent=agent, action=action)
        .values_list("permission", flat=True)
        .first()
    )
    return override if override is not None else action.default_permission


class PermissionService:
    resolve = staticmethod(resolve_permission)

    @staticmethod
    def list_overrides(agent: Agent) -> list[dict]:
        rows = (
            PermissionOverride.objects.filter(agent=agent)
            .select_related("action", "action__toolkit")
            .order_by("action__toolkit__slug", "action__slug")
        )
        return [
            {
                "toolkit": row.action.toolkit.slug,
                "action": row.action.slug,
                "permission": row.permission,
            }
            for row in rows
        ]

    @staticmethod
    def replace_overrides(agent: Agent, overrides: list[dict]) -> list[dict]:
        """
        PUT body: [{toolkit, action, permission}, ...]
        Replaces the sparse set for this agent (delete missing, upsert provided).
        """
        from external_services.models import Toolkit

        keep_keys: set[tuple[str, str]] = set()
        for item in overrides:
            toolkit = Toolkit.objects.get(slug=item["toolkit"])
            action = Action.objects.get(toolkit=toolkit, slug=item["action"])
            PermissionOverride.objects.update_or_create(
                agent=agent,
                action=action,
                defaults={"permission": item["permission"]},
            )
            keep_keys.add((toolkit.slug, action.slug))

        existing = PermissionOverride.objects.filter(agent=agent).select_related(
            "action", "action__toolkit"
        )
        for row in existing:
            key = (row.action.toolkit.slug, row.action.slug)
            if key not in keep_keys:
                row.delete()

        return PermissionService.list_overrides(agent)
