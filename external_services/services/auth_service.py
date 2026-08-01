from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings

from external_services.models import Agent


class AuthService:
    @staticmethod
    def issue_token(agent: Agent) -> dict:
        if not agent.is_active:
            raise ValueError("Cannot issue token for inactive agent.")

        ttl = timedelta(minutes=settings.JWT_TTL_MINUTES)
        now = datetime.now(timezone.utc)
        exp = now + ttl
        payload = {
            "agent_id": str(agent.id),
            "agent_name": agent.name,
            "exp": exp,
            "iat": now,
        }
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": int(ttl.total_seconds()),
        }

    @staticmethod
    def verify_token(token: str) -> dict:
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM],
            )
        except jwt.ExpiredSignatureError as exc:
            raise ValueError("Token has expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise ValueError("Invalid token.") from exc

        if "agent_id" not in payload:
            raise ValueError("Token missing agent_id.")
        return payload
