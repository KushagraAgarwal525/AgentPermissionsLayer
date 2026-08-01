from unittest.mock import patch

import pytest

from external_services.models import AuditLog
from external_services.services.action_executor import ActionExecutor
from tests.conftest import FakeExecutor


@pytest.mark.django_db
def test_allow_executes_and_audits(api_client, agent, github_catalog, auth_header):
    fake = FakeExecutor()
    with patch.object(ActionExecutor, "execute", side_effect=fake.execute):
        response = api_client.post(
            "/api/external-services/toolkits/github/actions/get_issue/call/",
            {"params": {"owner": "acme", "repo": "demo"}},
            format="json",
            **auth_header,
        )

    assert response.status_code == 200
    assert response.data["status"] == "executed"
    assert response.data["result"]["ok"] is True
    assert len(fake.calls) == 1
    assert AuditLog.objects.filter(outcome="executed", action="get_issue").exists()
