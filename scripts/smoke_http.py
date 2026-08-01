"""Live HTTP smoke against runserver (no GitHub PAT required for deny/approval/reject)."""

from __future__ import annotations

import base64
import sys

import httpx

BASE = "http://127.0.0.1:8000/api/external-services"
AGENT_ID = "52194b09-cfec-4785-936f-ebea160ebe8b"


def main() -> int:
    client = httpx.Client(timeout=30.0)
    errors = []

    # 1) Token
    r = client.post(f"{BASE}/auth/token/", json={"agent_id": AGENT_ID})
    if r.status_code != 200 or "access_token" not in r.json():
        errors.append(f"token: {r.status_code} {r.text}")
        print("FAIL token")
        return 1
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("OK token")

    # 2) Catalog
    r = client.get(f"{BASE}/toolkits/", headers=headers)
    if r.status_code != 200 or not r.json().get("toolkits"):
        errors.append(f"toolkits: {r.status_code} {r.text}")
    else:
        print("OK toolkits", r.json())

    r = client.get(f"{BASE}/toolkits/github/actions/", headers=headers)
    if r.status_code != 200:
        errors.append(f"actions: {r.status_code} {r.text}")
    else:
        print("OK actions count", len(r.json().get("actions", [])))

    # 3) DENY
    r = client.post(
        f"{BASE}/toolkits/github/actions/delete_file/call/",
        headers=headers,
        json={"params": {"owner": "acme", "repo": "demo", "path": "x", "message": "no"}},
    )
    if r.status_code != 403 or r.json().get("status") != "denied":
        errors.append(f"deny: {r.status_code} {r.text}")
    else:
        print("OK deny")

    # 4) APPROVAL → pending
    r = client.post(
        f"{BASE}/toolkits/github/actions/create_issue/call/",
        headers=headers,
        json={"params": {"owner": "acme", "repo": "demo", "title": "smoke"}},
    )
    if r.status_code != 202 or "ticket_id" not in r.json():
        errors.append(f"approval: {r.status_code} {r.text}")
        print("FAIL approval")
        return 1
    ticket_id = r.json()["ticket_id"]
    print("OK approval pending", ticket_id)

    r = client.get(f"{BASE}/approvals/{ticket_id}/status/", headers=headers)
    if r.status_code != 200 or r.json().get("status") != "pending":
        errors.append(f"status: {r.status_code} {r.text}")
    else:
        print("OK status pending")

    # 5) Resolve reject as staff (no MCP needed)
    basic = base64.b64encode(b"admin:admin").decode()
    r = client.patch(
        f"{BASE}/approvals/{ticket_id}/resolve/",
        headers={"Authorization": f"Basic {basic}"},
        json={"decision": "rejected", "reason": "smoke test rejection"},
    )
    if r.status_code != 200 or r.json().get("status") != "rejected":
        errors.append(f"resolve: {r.status_code} {r.text}")
    else:
        print("OK resolve rejected")

    r = client.get(f"{BASE}/approvals/{ticket_id}/status/", headers=headers)
    if r.json().get("status") != "rejected":
        errors.append(f"status after reject: {r.text}")
    else:
        print("OK status rejected")

    # 6) Audit
    r = client.get(f"{BASE}/audit/?agent_id={AGENT_ID}", headers=headers)
    if r.status_code != 200:
        errors.append(f"audit: {r.status_code} {r.text}")
    else:
        outcomes = [row["outcome"] for row in r.json().get("results", [])]
        print("OK audit outcomes", outcomes)
        for needed in ("denied", "pending", "rejected"):
            if needed not in outcomes:
                errors.append(f"audit missing {needed}")

    if errors:
        print("FAILURES:")
        for e in errors:
            print(" -", e)
        return 1
    print("SMOKE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
