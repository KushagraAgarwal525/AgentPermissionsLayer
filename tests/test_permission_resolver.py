from external_services.enums import PermissionChoice
from external_services.models import Action, Agent, PermissionOverride, Toolkit
from external_services.services.permission_service import resolve_permission


def test_sparse_override_wins(db):
    agent = Agent.objects.create(name="bot-a")
    toolkit = Toolkit.objects.create(slug="github", name="GitHub")
    action = Action.objects.create(
        toolkit=toolkit,
        slug="get_issue",
        name="Get",
        default_permission=PermissionChoice.ALLOW,
        input_schema={},
        output_schema={},
    )
    assert resolve_permission(agent, action) == PermissionChoice.ALLOW
    PermissionOverride.objects.create(
        agent=agent, action=action, permission=PermissionChoice.DENY
    )
    assert resolve_permission(agent, action) == PermissionChoice.DENY
