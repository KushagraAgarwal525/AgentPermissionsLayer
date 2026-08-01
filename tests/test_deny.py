from unittest.mock import patch

import pytest

from external_services.models import AuditLog
from external_services.services.action_executor import ActionExecutor
from tests.conftest import FakeExecutor


@pytest.mark.django_db
def test_deny_blocks_executor(api_client, agent, github_catalog, auth_header):
    fake = FakeExecutor()
    with patch.object(ActionExecutor, "execute", side_effect=fake.execute):
        response = api_client.post(
            "/api/external-services/toolkits/github/actions/delete_file/call/",
            {"params": {"owner": "acme", "repo": "demo", "path": "x"}},
            format="json",
            **auth_header,
        )

    assert response.status_code == 403
    assert response.data["status"] == "denied"
    assert fake.calls == []
    assert AuditLog.objects.filter(outcome="denied", action="delete_file").exists()
