import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from .enums import AuditOutcome, PermissionChoice, TicketStatus


class Agent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.id})"


class Toolkit(models.Model):
    slug = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["slug"]

    def __str__(self) -> str:
        return self.slug


class Action(models.Model):
    toolkit = models.ForeignKey(Toolkit, on_delete=models.CASCADE, related_name="actions")
    slug = models.SlugField(max_length=128)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True)
    input_schema = models.JSONField(default=dict)
    output_schema = models.JSONField(default=dict)
    default_permission = models.CharField(
        max_length=16,
        choices=PermissionChoice.choices,
        default=PermissionChoice.APPROVAL,
    )
    is_enabled = models.BooleanField(default=True)

    class Meta:
        ordering = ["toolkit__slug", "slug"]
        constraints = [
            models.UniqueConstraint(fields=["toolkit", "slug"], name="uniq_toolkit_action_slug"),
        ]

    def __str__(self) -> str:
        return f"{self.toolkit.slug}.{self.slug}"


class PermissionOverride(models.Model):
    """Sparse per-agent override. Only store rows that differ from Action.default_permission."""

    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="permission_overrides")
    action = models.ForeignKey(Action, on_delete=models.CASCADE, related_name="permission_overrides")
    permission = models.CharField(max_length=16, choices=PermissionChoice.choices)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["agent", "action"], name="uniq_agent_action_override"),
        ]

    def __str__(self) -> str:
        return f"{self.agent.name} → {self.action} = {self.permission}"


def default_ticket_expiry():
    hours = getattr(settings, "APPROVAL_TICKET_TTL_HOURS", 24)
    return timezone.now() + timedelta(hours=hours)


class ApprovalTicket(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="approval_tickets")
    action = models.ForeignKey(Action, on_delete=models.CASCADE, related_name="approval_tickets")
    params = models.JSONField(default=dict)
    status = models.CharField(
        max_length=16,
        choices=TicketStatus.choices,
        default=TicketStatus.PENDING,
        db_index=True,
    )
    result = models.JSONField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=default_ticket_expiry, db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resolved_tickets",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "expires_at"]),
            models.Index(fields=["agent", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.id} ({self.status})"


class AuditLog(models.Model):
    """Append-only audit trail. No FK to Agent so rows survive agent deletion."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    agent_id = models.UUIDField(db_index=True)
    agent_name = models.CharField(max_length=128)
    toolkit = models.SlugField(max_length=64, db_index=True)
    action = models.SlugField(max_length=128, db_index=True)
    params = models.JSONField(default=dict)
    outcome = models.CharField(max_length=16, choices=AuditOutcome.choices, db_index=True)
    http_status = models.PositiveSmallIntegerField(null=True, blank=True)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    ticket_id = models.UUIDField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["agent_id", "created_at"]),
            models.Index(fields=["toolkit", "action"]),
            models.Index(fields=["outcome", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.outcome} {self.toolkit}.{self.action} by {self.agent_name}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise RuntimeError("AuditLog is append-only and cannot be updated.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("AuditLog is append-only and cannot be deleted.")
