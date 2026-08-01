from uuid import UUID

from external_services.enums import AuditOutcome
from external_services.models import Agent, AuditLog


class AuditService:
    @staticmethod
    def append(
        *,
        agent: Agent | None = None,
        agent_id: UUID | str | None = None,
        agent_name: str | None = None,
        toolkit: str,
        action: str,
        params: dict,
        outcome: str,
        http_status: int | None = None,
        latency_ms: int | None = None,
        ticket_id: UUID | str | None = None,
    ) -> AuditLog:
        if agent is not None:
            agent_id = agent.id
            agent_name = agent.name
        if agent_id is None or agent_name is None:
            raise ValueError("agent or agent_id/agent_name required")

        return AuditLog.objects.create(
            agent_id=agent_id,
            agent_name=agent_name,
            toolkit=toolkit,
            action=action,
            params=params or {},
            outcome=outcome,
            http_status=http_status,
            latency_ms=latency_ms,
            ticket_id=ticket_id,
        )

    @staticmethod
    def query(*, agent_id=None, toolkit=None, outcome=None, limit: int = 100):
        qs = AuditLog.objects.all()
        if agent_id:
            qs = qs.filter(agent_id=agent_id)
        if toolkit:
            qs = qs.filter(toolkit=toolkit)
        if outcome:
            qs = qs.filter(outcome=outcome)
        return qs[:limit]
