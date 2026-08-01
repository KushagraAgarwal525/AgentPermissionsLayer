import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from external_services.enums import PermissionChoice
from external_services.models import Action, Agent, ApprovalTicket, AuditLog, Toolkit
from external_services.services.auth_service import AuthService


@pytest.fixture
def agent(db):
    return Agent.objects.create(name="research-bot", is_active=True)


@pytest.fixture
def staff_user(db):
    User = get_user_model()
    user = User.objects.create_user(username="admin", password="admin", is_staff=True, is_superuser=True)
    return user


@pytest.fixture
def github_catalog(db):
    toolkit = Toolkit.objects.create(slug="github", name="GitHub", description="demo")
    schemas = {
        "type": "object",
        "properties": {
            "owner": {"type": "string"},
            "repo": {"type": "string"},
        },
    }
    actions = {
        "get_issue": PermissionChoice.ALLOW,
        "create_issue": PermissionChoice.APPROVAL,
        "delete_file": PermissionChoice.DENY,
    }
    created = {}
    for slug, perm in actions.items():
        created[slug] = Action.objects.create(
            toolkit=toolkit,
            slug=slug,
            name=slug,
            description=slug,
            input_schema={"type": "object"},  # permissive for tests
            output_schema={"type": "object"},
            default_permission=perm,
        )
    return toolkit, created


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_header(agent):
    token = AuthService.issue_token(agent)["access_token"]
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}


class FakeExecutor:
    def __init__(self):
        self.calls = []

    def execute(self, action_slug, params):
        self.calls.append((action_slug, params))
        return {"ok": True, "action": action_slug, "params": params}
