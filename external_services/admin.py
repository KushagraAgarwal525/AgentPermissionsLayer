from django.contrib import admin

from external_services.models import (
    Action,
    Agent,
    ApprovalTicket,
    AuditLog,
    PermissionOverride,
    Toolkit,
)


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ("name", "id", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "id")


@admin.register(Toolkit)
class ToolkitAdmin(admin.ModelAdmin):
    list_display = ("slug", "name", "updated_at")
    search_fields = ("slug", "name")


@admin.register(Action)
class ActionAdmin(admin.ModelAdmin):
    list_display = ("slug", "toolkit", "default_permission", "is_enabled")
    list_filter = ("toolkit", "default_permission", "is_enabled")
    search_fields = ("slug", "name", "description")


@admin.register(PermissionOverride)
class PermissionOverrideAdmin(admin.ModelAdmin):
    list_display = ("agent", "action", "permission", "updated_at")
    list_filter = ("permission",)
    search_fields = ("agent__name", "action__slug")


@admin.register(ApprovalTicket)
class ApprovalTicketAdmin(admin.ModelAdmin):
    list_display = ("id", "agent", "action", "status", "created_at", "expires_at", "resolved_at")
    list_filter = ("status",)
    search_fields = ("id", "agent__name", "action__slug")
    readonly_fields = ("params", "result", "created_at")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "outcome",
        "toolkit",
        "action",
        "agent_name",
        "http_status",
        "latency_ms",
    )
    list_filter = ("outcome", "toolkit")
    search_fields = ("agent_name", "agent_id", "action", "toolkit")
    readonly_fields = (
        "id",
        "agent_id",
        "agent_name",
        "toolkit",
        "action",
        "params",
        "outcome",
        "http_status",
        "latency_ms",
        "ticket_id",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
