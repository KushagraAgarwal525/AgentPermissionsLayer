from unittest.mock import patch

import pytest

from external_services.models import ApprovalTicket, AuditLog
from external_services.services.action_executor import ActionExecutor
from tests.conftest import FakeExecutor


@pytest.mark.django_db
def test_approval_flow_then_resolve(api_client, agent, github_catalog, auth_header, staff_user):
    fake = FakeExecutor()

    with patch.object(ActionExecutor, "execute", side_effect=fake.execute):
        response = api_client.post(
            "/api/external-services/toolkits/github/actions/create_issue/call/",
            {"params": {"owner": "acme", "repo": "demo", "title": "hi"}},
            format="json",
            **auth_header,
        )

    assert response.status_code == 202
    assert response.data["status"] == "pending_approval"
    ticket_id = response.data["ticket_id"]
    assert ApprovalTicket.objects.filter(id=ticket_id, status="PENDING").exists()
    assert len(fake.calls) == 0
    assert AuditLog.objects.filter(outcome="pending", action="create_issue").exists()

    status_resp = api_client.get(
        f"/api/external-services/approvals/{ticket_id}/status/",
        **auth_header,
    )
    assert status_resp.status_code == 200
    assert status_resp.data["status"] == "pending"

    api_client.force_authenticate(user=staff_user)
    with patch.object(ActionExecutor, "execute", side_effect=fake.execute):
        resolve = api_client.patch(
            f"/api/external-services/approvals/{ticket_id}/resolve/",
            {"decision": "approved"},
            format="json",
        )
    assert resolve.status_code == 200
    assert resolve.data["status"] == "approved"
    assert len(fake.calls) == 1
    assert AuditLog.objects.filter(outcome="approved", action="create_issue").exists()

    # Second resolve conflicts
    conflict = api_client.patch(
        f"/api/external-services/approvals/{ticket_id}/resolve/",
        {"decision": "approved"},
        format="json",
    )
    assert conflict.status_code == 409
