from django.db import models


class PermissionChoice(models.TextChoices):
    ALLOW = "ALLOW", "Always Allow"
    APPROVAL = "APPROVAL", "Requires Approval"
    DENY = "DENY", "Always Deny"


class TicketStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"
    EXPIRED = "EXPIRED", "Expired"


class AuditOutcome(models.TextChoices):
    EXECUTED = "executed", "Executed"
    DENIED = "denied", "Denied"
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    EXPIRED = "expired", "Expired"
    ERROR = "error", "Error"
