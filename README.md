# Crator External Services Permissions Layer

Permissions, approval, and audit gateway between AI agents and external toolkits (live GitHub MCP).

## What this is

Agents never call GitHub tools directly. They authenticate with a short-lived JWT, discover toolkits over HTTP, and invoke actions through `POST .../call/`. The backend:

1. Resolves sparse per-agent permission overrides (else action defaults)
2. Allows, denies, or queues human approval
3. Appends an immutable audit row for every attempt
4. Executes allowed/approved actions via the live GitHub MCP server

## Stack

Django 5 · Django REST Framework · SQLite · PyJWT · MCP Python SDK · Claude Agent SDK · httpx · Rich

## Quick start (Windows)

```powershell
cd C:\Users\kusha\Code\crator-permissions-layer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env — set JWT_SECRET, and optionally GITHUB_PERSONAL_ACCESS_TOKEN

python manage.py migrate
python manage.py seed_demo --create-staff
python manage.py seed_catalog          # offline demo catalog (4 actions)
# OR, with a real PAT:
# python manage.py register_github_mcp --reset-defaults

python manage.py runserver
```

Note the agent UUID printed by `seed_demo`, set `DEMO_AGENT_ID` in `.env`.

### Run tests

```powershell
.\.venv\Scripts\pytest.exe
```

### Issue a token

```powershell
curl -s -X POST http://127.0.0.1:8000/api/external-services/auth/token/ `
  -H "Content-Type: application/json" `
  -d '{"agent_id":"<uuid>"}'
```

### Resolve an approval ticket (staff)

```powershell
.\scripts\resolve_ticket.ps1 -TicketId <uuid> -Decision approved
# default basic auth admin/admin from seed_demo --create-staff
```

### Agent CLI (Fireworks or Anthropic)

Uses the Claude Agent SDK. Only custom tool is still `GenerateJWT`; toolkit calls stay Bash+curl.

**Fireworks (default)** — DeepSeek V4 Flash via Anthropic-compatible API:

```powershell
# .env
# LLM_PROVIDER=fireworks
# LLM_MODEL=accounts/fireworks/models/deepseek-v4-flash
# FIREWORKS_API_KEY=fw_...
# DEMO_AGENT_ID=<uuid>

python -m agent.cli
```

**Anthropic first-party** (optional): set `LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY`.

OpenAPI docs: http://127.0.0.1:8000/api/docs/

### Demo (video / interview)

See **[DEMO.md](DEMO.md)** for the full runbook and talking points.

```powershell
# Terminal A
python manage.py runserver

# Terminal B — interactive walkthrough (pauses between steps)
.\scripts\demo_walkthrough.ps1
# continuous:  .\scripts\demo_walkthrough.ps1 -SkipPause
# approve path: .\scripts\demo_walkthrough.ps1 -Approve
```

**Live demo:** set `GITHUB_PERSONAL_ACCESS_TOKEN` (Contents **and** Issues read/write on the demo repo), `DEMO_GITHUB_OWNER`, `DEMO_GITHUB_REPO`, `USE_FAKE_EXECUTOR=false`, then `python manage.py register_github_mcp --reset-defaults`. See [DEMO.md](DEMO.md).

## API (all under `/api/external-services/`)

| Method | Path | Auth |
|--------|------|------|
| POST | `/auth/token/` | none |
| GET | `/toolkits/` | agent JWT |
| GET | `/toolkits/<t>/actions/` | agent JWT |
| GET | `/toolkits/<t>/actions/<a>/schema/` | agent JWT |
| POST | `/toolkits/<t>/actions/<a>/call/` | agent JWT |
| GET | `/approvals/<id>/status/` | agent JWT |
| PATCH | `/approvals/<id>/resolve/` | Django staff |
| GET/PUT | `/agents/<id>/permissions/` | agent (own) or staff |
| GET | `/audit/` | agent (own) or staff |

## Demo permission map

| Action | Default |
|--------|---------|
| `get_issue` / `get_file_contents` / search reads | ALLOW |
| `create_issue` / `update_issue` / other writes | APPROVAL |
| `create_repository` (destructive demo) | DENY |
| everything else from MCP | APPROVAL |

## Assumptions

- **Demo catalog:** `seed_catalog` installs 4 GitHub-shaped actions (ALLOW / APPROVAL / DENY) without calling MCP. Use `register_github_mcp` when a `GITHUB_PERSONAL_ACCESS_TOKEN` is available for live discovery/execution.
- **Demo executor:** `USE_FAKE_EXECUTOR=true` returns deterministic results so recordings do not depend on GitHub. Same `call/` → permission → audit pipeline either way.
- **Agent auth:** token issuance is open to anyone who knows an agent UUID (assignment scope). Production would add mTLS or a per-agent secret.
- **Human resolve:** Django staff Basic/session auth on `PATCH .../resolve/`; no reviewer UI (admin + curl/script is enough).
- **Claude CLI:** only custom tool is `GenerateJWT`; external calls are Bash + curl. LLM defaults to **Fireworks** (`FIREWORKS_API_KEY` + DeepSeek V4 Flash) via Anthropic-compatible base URL; Django/GitHub path unchanged.

## Guidance checklist (assignment)

| Guidance | Status |
|----------|--------|
| Start with data model | Yes — Agent, Toolkit, Action, sparse Override, Ticket, Audit |
| Sparse permissions only | Yes — overrides table empty unless you PUT exceptions |
| Only custom LLM tool = GenerateJWT | Yes — Read/Write/Edit/Bash built-in; services via curl |
| MCP via SDK or mock, same pipeline | Yes — `ActionExecutor` + `register_github_mcp` / `seed_catalog` |
| No approval UI required | Yes — admin + `PATCH .../resolve/` |
| One toolkit, ~4 actions, one agent | Yes — `github`, 4 actions, `research-bot` |
| PyJWT | Yes |
| Clean 4-action system | Yes |
| Document assumptions | This section + [ARCHITECTURE.md](ARCHITECTURE.md) |

## Design notes

See [ARCHITECTURE.md](ARCHITECTURE.md) and [DEMO.md](DEMO.md).
