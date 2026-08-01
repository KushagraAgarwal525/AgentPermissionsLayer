"""GenerateJWT custom tool for the Claude Agent SDK CLI."""

from __future__ import annotations

import os

import httpx

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")


def fetch_jwt(agent_id: str) -> str:
    url = f"{BACKEND_URL}/api/external-services/auth/token/"
    response = httpx.post(url, json={"agent_id": agent_id}, timeout=30.0)
    response.raise_for_status()
    data = response.json()
    token = data.get("access_token")
    if not token:
        raise RuntimeError(f"Token endpoint returned unexpected payload: {data}")
    return token


try:
    from claude_agent_sdk import tool

    @tool(
        "GenerateJWT",
        "Obtain a short-lived JWT from the Crator permissions backend for the given agent_id.",
        {"agent_id": str},
    )
    async def generate_jwt(args):
        agent_id = args["agent_id"]
        try:
            token = fetch_jwt(agent_id)
            return {
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"JWT issued successfully.\n"
                            f"Use this Authorization header on all subsequent API calls:\n"
                            f"Authorization: Bearer {token}\n"
                            f"Backend base URL: {BACKEND_URL}/api/external-services/"
                        ),
                    }
                ]
            }
        except Exception as exc:
            return {
                "content": [{"type": "text", "text": f"Failed to issue JWT: {exc}"}],
                "is_error": True,
            }

except ImportError:  # pragma: no cover
    generate_jwt = None  # type: ignore
