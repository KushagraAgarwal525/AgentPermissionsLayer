"""Interactive / CI-friendly demo walkthrough.

Prerequisites:
  - runserver on BACKEND_URL (default http://127.0.0.1:8000)
  - seed_demo + seed_catalog applied
  - USE_FAKE_EXECUTOR=true recommended for recording

Usage:
  python scripts/demo_walkthrough.py
  python scripts/demo_walkthrough.py --skip-pause --approve
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DEFAULT_AGENT = os.getenv("DEMO_AGENT_ID", "52194b09-cfec-4785-936f-ebea160ebe8b")


def pause(msg: str, skip: bool) -> None:
    print()
    print(f">>> {msg}")
    if not skip:
        input("Press Enter to continue")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend-url", default=os.getenv("BACKEND_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--agent-id", default=os.getenv("DEMO_AGENT_ID", DEFAULT_AGENT))
    parser.add_argument("--staff-user", default="admin")
    parser.add_argument("--staff-pass", default="admin")
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--skip-pause", action="store_true")
    args = parser.parse_args()

    base = args.backend_url.rstrip("/") + "/api/external-services"
    skip = args.skip_pause
    client = httpx.Client(timeout=30.0)

    print("========================================")
    print(" Crator Permissions Layer - DEMO")
    print(f" Backend: {args.backend_url}")
    print(f" Agent:   {args.agent_id}")
    print("========================================")

    # 1. JWT
    pause("STEP 1 - Issue short-lived JWT for research-bot", skip)
    r = client.post(f"{base}/auth/token/", json={"agent_id": args.agent_id})
    r.raise_for_status()
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"expires_in: {r.json().get('expires_in')}s")
    print(f"token: {token[:48]}...")

    # 2. Catalog
    pause("STEP 2 - Discover toolkits and actions (effective permissions)", skip)
    print(client.get(f"{base}/toolkits/", headers=headers).json())
    actions = client.get(f"{base}/toolkits/github/actions/", headers=headers).json()
    print(actions)
    owner = os.getenv("DEMO_GITHUB_OWNER", "KushagraAgarwal525")
    repo = os.getenv("DEMO_GITHUB_REPO", "AgentPermissionsLayer")
    print(f"Demo repo: {owner}/{repo}")
    print("Look for: get_file_contents/get_issue=ALLOW, create_issue=APPROVAL, create_repository=DENY")

    # 3. ALLOW
    pause("STEP 3 - ALLOW path: get_file_contents -> expect HTTP 200 executed (live GitHub)", skip)
    r = client.post(
        f"{base}/toolkits/github/actions/get_file_contents/call/",
        headers=headers,
        json={"params": {"owner": owner, "repo": repo, "path": "README.md"}},
    )
    print("HTTP", r.status_code)
    body = r.json()
    # Print a short preview so the demo stays readable
    preview = str(body)[:500]
    print(preview + ("..." if len(str(body)) > 500 else ""))
    assert r.status_code == 200 and body.get("status") == "executed", r.text
    print("OK ALLOW (live)")

    # 4. APPROVAL
    pause("STEP 4 - APPROVAL path: create_issue -> expect HTTP 202 + ticket_id", skip)
    r = client.post(
        f"{base}/toolkits/github/actions/create_issue/call/",
        headers=headers,
        json={
            "params": {
                "owner": owner,
                "repo": repo,
                "title": "Crator permissions demo issue",
                "body": "Created via the permissions layer after human approval.",
            }
        },
    )
    print("HTTP", r.status_code, r.json())
    assert r.status_code == 202 and "ticket_id" in r.json(), r.text
    ticket_id = r.json()["ticket_id"]
    print("ticket_id=", ticket_id)
    print(client.get(f"{base}/approvals/{ticket_id}/status/", headers=headers).json())

    # 5. Human resolve
    decision = "approved" if args.approve else "rejected"
    pause(f"STEP 5 - HUMAN resolve as staff ({decision}). Agent JWT cannot do this.", skip)
    basic = base64.b64encode(f"{args.staff_user}:{args.staff_pass}".encode()).decode()
    body: dict = {"decision": decision}
    if decision == "rejected":
        body["reason"] = "Demo rejection - not safe for production yet"
    r = client.patch(
        f"{base}/approvals/{ticket_id}/resolve/",
        headers={"Authorization": f"Basic {basic}"},
        json=body,
    )
    print("HTTP", r.status_code, r.json())
    assert r.status_code == 200, r.text
    print("Agent poll after resolve:")
    print(client.get(f"{base}/approvals/{ticket_id}/status/", headers=headers).json())

    # 6. DENY (this MCP server exposes create_repository as the hard-deny demo action)
    pause("STEP 6 - DENY path: create_repository -> expect HTTP 403 (executor never runs)", skip)
    r = client.post(
        f"{base}/toolkits/github/actions/create_repository/call/",
        headers=headers,
        json={
            "params": {
                "name": "should-not-be-created",
                "private": True,
                "description": "blocked by permissions layer",
            }
        },
    )
    print("HTTP", r.status_code, r.json())
    assert r.status_code == 403 and r.json()["status"] == "denied", r.text
    print("OK DENY")

    # 7. Audit
    pause("STEP 7 - Audit log: every attempt recorded", skip)
    audit = client.get(f"{base}/audit/?agent_id={args.agent_id}", headers=headers).json()
    print(audit)
    outcomes = {row["outcome"] for row in audit.get("results", [])}
    print("outcomes seen:", sorted(outcomes))
    print(f"Also open admin: {args.backend_url}/admin/  login {args.staff_user}/{args.staff_pass}")

    print()
    print("========================================")
    print(" DEMO COMPLETE")
    print("========================================")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print("ASSERT:", exc, file=sys.stderr)
        raise SystemExit(1)
    except httpx.HTTPError as exc:
        print("HTTP error:", exc, file=sys.stderr)
        raise SystemExit(1)
