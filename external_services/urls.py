from django.urls import path

from external_services.views.approvals import ApprovalStatusView, ResolveApprovalView
from external_services.views.audit import AuditLogView
from external_services.views.auth import IssueTokenView
from external_services.views.call import CallActionView
from external_services.views.catalog import ActionListView, ActionSchemaView, ToolkitListView
from external_services.views.permissions import AgentPermissionsView

urlpatterns = [
    path("auth/token/", IssueTokenView.as_view(), name="issue-token"),
    path("toolkits/", ToolkitListView.as_view(), name="toolkit-list"),
    path("toolkits/<slug:toolkit>/actions/", ActionListView.as_view(), name="action-list"),
    path(
        "toolkits/<slug:toolkit>/actions/<slug:action>/schema/",
        ActionSchemaView.as_view(),
        name="action-schema",
    ),
    path(
        "toolkits/<slug:toolkit>/actions/<slug:action>/call/",
        CallActionView.as_view(),
        name="action-call",
    ),
    path(
        "approvals/<uuid:ticket_id>/status/",
        ApprovalStatusView.as_view(),
        name="approval-status",
    ),
    path(
        "approvals/<uuid:ticket_id>/resolve/",
        ResolveApprovalView.as_view(),
        name="approval-resolve",
    ),
    path(
        "agents/<uuid:agent_id>/permissions/",
        AgentPermissionsView.as_view(),
        name="agent-permissions",
    ),
    path("audit/", AuditLogView.as_view(), name="audit-log"),
]
