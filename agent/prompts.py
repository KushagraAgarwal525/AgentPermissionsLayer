"""Demo prompt for exercising allow / approval / deny through the permissions API."""

from __future__ import annotations

import os


def build_demo_prompt(*, agent_id: str, owner: str, repo: str, backend_url: str) -> str:
    base = backend_url.rstrip("/")
    api = f"{base}/api/external-services"
    return f"""
You are demonstrating the Crator external-services permissions layer.

Agent id: {agent_id}
GitHub demo repo: {owner}/{repo}
API base: {api}

Follow these steps exactly, using the GenerateJWT tool first, then Bash + curl for everything else.
Do not invent GitHub tools — only call the Django HTTP API.

1) Call GenerateJWT with agent_id="{agent_id}". Save the Bearer token.

2) Discover catalog:
   curl -s -H "Authorization: Bearer $TOKEN" {api}/toolkits/
   curl -s -H "Authorization: Bearer $TOKEN" {api}/toolkits/github/actions/

3) ALLOW path — call get_file_contents on {owner}/{repo} README.md:
   curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \\
     -d "{{\\"params\\":{{\\"owner\\":\\"{owner}\\",\\"repo\\":\\"{repo}\\",\\"path\\":\\"README.md\\"}}}}" \\
     {api}/toolkits/github/actions/get_file_contents/call/
   Print the HTTP status and a short preview of the body.

4) APPROVAL path — call create_issue on {owner}/{repo}:
   curl -s -w "\\nHTTP_CODE:%{{http_code}}" -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \\
     -d "{{\\"params\\":{{\\"owner\\":\\"{owner}\\",\\"repo\\":\\"{repo}\\",\\"title\\":\\"Crator demo issue\\",\\"body\\":\\"Created via permissions layer\\"}}}}" \\
     {api}/toolkits/github/actions/create_issue/call/
   Expect HTTP 202 and a ticket_id. Poll every 3 seconds:
   curl -s -H "Authorization: Bearer $TOKEN" {api}/approvals/<ticket_id>/status/
   Keep polling until status is approved, rejected, or expired.
   (A human will PATCH resolve on the ticket while you wait.)

5) DENY path — call create_repository (hard-denied):
   curl -s -w "\\nHTTP_CODE:%{{http_code}}" -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \\
     -d "{{\\"params\\":{{\\"name\\":\\"should-not-be-created\\",\\"private\\":true}}}}" \\
     {api}/toolkits/github/actions/create_repository/call/
   Expect HTTP 403.

6) Show audit:
   curl -s -H "Authorization: Bearer $TOKEN" "{api}/audit/?agent_id={agent_id}"

Narrate each step briefly as you go.
""".strip()


DEFAULT_BACKEND = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
