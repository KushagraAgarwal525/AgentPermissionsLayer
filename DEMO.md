# Demo Runbook — Crator Permissions Layer

Use this for the video walkthrough and interview live demo.

**Target length:** 6–8 minutes  
**Goal:** Show JWT → discover → ALLOW → APPROVAL (human resolve) → DENY → audit, and narrate *why* the HTTP funnel exists.

---

## 0. Prep (5 minutes before recording)

### Terminals (3 panes)

| Pane | Purpose |
|------|---------|
| A | Django server |
| B | Demo walkthrough / curl |
| C | Resolve ticket (human) + Django admin optional |

### One-time reset (clean audit story)

```powershell
cd C:\Users\kusha\Code\crator-permissions-layer
.\.venv\Scripts\Activate.ps1

# Reliable demo without GitHub flakiness (recommended for recording)
# Already in .env: USE_FAKE_EXECUTOR=true

# Fresh DB optional — only if you want a clean slate:
# Remove-Item db.sqlite3 -ErrorAction SilentlyContinue
# python manage.py migrate
# python manage.py seed_demo --create-staff
# python manage.py seed_catalog

python manage.py runserver 127.0.0.1:8000
```

**Credentials / IDs**

| Item | Value |
|------|-------|
| Agent | `research-bot` |
| Agent UUID | `52194b09-cfec-4785-936f-ebea160ebe8b` |
| Staff (resolve) | `admin` / `admin` |
| Admin UI | http://127.0.0.1:8000/admin/ |
| API docs | http://127.0.0.1:8000/api/docs/ |

### Live GitHub mode (what you want for the video)

1. Create a **throwaway** GitHub repo (e.g. `crator-demo`).
2. Create a PAT with access to **AgentPermissionsLayer**. Required permissions:
   - **Fine-grained:** Repository access = this repo; **Contents: Read and write**; **Issues: Read and write**; **Metadata: Read**
   - **Classic:** `repo` scope
   - Read-only Contents is enough for ALLOW (`get_file_contents`) but APPROVAL writes will 403 without write scopes.
3. Put in `.env` (never commit):
   - `GITHUB_PERSONAL_ACCESS_TOKEN=...`
   - `DEMO_GITHUB_OWNER=KushagraAgarwal525`
   - `DEMO_GITHUB_REPO=AgentPermissionsLayer`
   - `USE_FAKE_EXECUTOR=false`
   - `FIREWORKS_API_KEY=...`
   - `LLM_PROVIDER=fireworks` / `LLM_MODEL=accounts/fireworks/models/deepseek-v4-flash`
4. Restart server, then:
   ```powershell
   python manage.py register_github_mcp --reset-defaults
   ```
5. Confirm actions exist and permissions: get/list = ALLOW, create/update = APPROVAL, delete_file = DENY.

**Say on camera:**  
*"Catalog came from live MCP discovery. ALLOW and approved APPROVAL calls hit the real GitHub MCP server. The PAT never leaves the Django process."*

---

## 1. Opening (30–45 sec) — say this

> “Crator agents connect to external tools. Without a gateway, an agent that can read a mailbox can also delete it. I built a permissions and audit layer that sits between the agent and the toolkit.
>
> The agent only gets one custom tool — GenerateJWT. Everything else goes through Bash and curl into this Django API. GitHub credentials never live on the agent.”

Show briefly: project tree → `external_services/services/` + `agent/jwt_tool.py`.

---

## 2. Automated walkthrough (easiest for video)

With the server running in pane A:

```powershell
# Pane B
cd C:\Users\kusha\Code\crator-permissions-layer
python scripts\demo_walkthrough.py
# or:  .\scripts\demo_walkthrough.ps1
# continuous:  python scripts\demo_walkthrough.py --skip-pause --approve
```

The script pauses between steps. Narrate while it runs (see script below).

**Manual alternative:** follow §3 with curl.

---

## 3. Step-by-step narrative (what to show / say)

### Step 1 — JWT (identity)

```powershell
$AGENT = "52194b09-cfec-4785-936f-ebea160ebe8b"
$BASE  = "http://127.0.0.1:8000/api/external-services"

$tok = Invoke-RestMethod -Method Post -Uri "$BASE/auth/token/" `
  -ContentType "application/json" `
  -Body (@{ agent_id = $AGENT } | ConvertTo-Json)
$TOKEN = $tok.access_token
"TTL seconds: $($tok.expires_in)"
```

**Say:**  
> “Short-lived HS256 JWT. Payload is agent_id, agent_name, exp — fifteen minutes. Every later call carries Bearer. Inactive agents fail even with a previously issued token.”

### Step 2 — Discover catalog

```powershell
$H = @{ Authorization = "Bearer $TOKEN" }
Invoke-RestMethod -Uri "$BASE/toolkits/" -Headers $H | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri "$BASE/toolkits/github/actions/" -Headers $H | ConvertTo-Json -Depth 5
```

**Say:**  
> “Effective permissions are computed per agent: sparse override if present, otherwise the action default. Read is ALLOW, create/update need APPROVAL, delete is DENY.”

Point at: `get_issue=ALLOW`, `create_issue=APPROVAL`, `delete_file=DENY`.

### Step 3 — ALLOW → 200

```powershell
Invoke-RestMethod -Method Post `
  -Uri "$BASE/toolkits/github/actions/get_issue/call/" `
  -Headers ($H + @{ "Content-Type" = "application/json" }) `
  -Body (@{ params = @{ owner = "acme"; repo = "demo"; issue_number = 1 } } | ConvertTo-Json -Depth 5)
```

**Say:**  
> “Permission resolves to ALLOW, ActionExecutor runs, we return 200, and we append an audit row with outcome executed.”

### Step 4 — APPROVAL → 202 + poll

```powershell
$pending = Invoke-RestMethod -Method Post `
  -Uri "$BASE/toolkits/github/actions/create_issue/call/" `
  -Headers ($H + @{ "Content-Type" = "application/json" }) `
  -Body (@{ params = @{ owner = "acme"; repo = "demo"; title = "Demo issue"; body = "via permissions layer" } } | ConvertTo-Json -Depth 5)

$TICKET = $pending.ticket_id
"Ticket: $TICKET"
Invoke-RestMethod -Uri "$BASE/approvals/$TICKET/status/" -Headers $H
```

**Say:**  
> “Mutating action is held. Agent gets 202 and a ticket_id. It cannot self-approve — resolve requires Django staff auth, not the agent JWT. Params are frozen on the ticket.”

### Step 5 — Human resolve (pane C)

```powershell
.\scripts\resolve_ticket.ps1 -TicketId $TICKET -Decision approved
# or reject:
# .\scripts\resolve_ticket.ps1 -TicketId $TICKET -Decision rejected -Reason "too risky"
```

Then show poll returns `approved` + result.

**Say:**  
> “Resolve uses select_for_update so a double-approve is a 409. On approve we execute the ticket’s stored params — not a new body from the agent.”

### Step 6 — DENY → 403

```powershell
try {
  Invoke-RestMethod -Method Post `
    -Uri "$BASE/toolkits/github/actions/delete_file/call/" `
    -Headers ($H + @{ "Content-Type" = "application/json" }) `
    -Body (@{ params = @{ owner = "acme"; repo = "demo"; path = "README.md"; message = "nope" } } | ConvertTo-Json -Depth 5)
} catch {
  $_.Exception.Response.StatusCode.value__
  $reader = [IO.StreamReader]::new($_.Exception.Response.GetResponseStream())
  $reader.ReadToEnd()
}
```

**Say:**  
> “Destructive action is hard-denied. Executor is never called. Audit still records the attempt.”

### Step 7 — Audit + admin

```powershell
Invoke-RestMethod -Uri "$BASE/audit/?agent_id=$AGENT" -Headers $H | ConvertTo-Json -Depth 6
```

Also open http://127.0.0.1:8000/admin/ → Audit logs (read-only).

**Say:**  
> “Every attempt — executed, pending, approved/rejected, denied — is append-only. We store agent_id and agent_name without a FK, so deleting the agent later cannot erase history.”

---

## 4. Claude Agent CLI (Fireworks / DeepSeek V4 Flash)

```powershell
# .env already has LLM_PROVIDER=fireworks + FIREWORKS_API_KEY
$env:DEMO_AGENT_ID = "52194b09-cfec-4785-936f-ebea160ebe8b"
python -m agent.cli
```

While it polls on create_issue, run `resolve_ticket.ps1` in pane C.

**Say while code walks:**  
> “GenerateJWT is the only custom tool. Read/Write/Edit/Bash are built-in. No send_email or create_issue LLM tool — that would bypass the layer.”

If the model wanders, nudge: “Call GenerateJWT, then curl the toolkits endpoint.”

---

## 5. Code walk (90 sec) — open these files

1. **`external_services/services/permission_service.py`** — sparse resolve (tiny, correct)  
2. **`external_services/services/call_service.py`** — ALLOW / APPROVAL / DENY branches  
3. **`external_services/services/approval_service.py`** — `select_for_update` + atomic  
4. **`external_services/models.py`** — `AuditLog.save/delete` guards  
5. **`agent/jwt_tool.py`** — GenerateJWT registration  
6. **`external_services/mcp/registrar.py`** — MCP discovery → catalog  

---

## 6. Closing tradeoffs (30 sec)

> “Sparse overrides scale with exceptions, not agents×actions. Polling is simple for the assignment; production would use webhooks. SQLite audit immutability is app-level — production would use DB roles or WORM storage. Stdio MCP per request is fine for demo; we’d pool workers in production.”

---

## 7. Quick FAQ (interview)

| Question | Answer |
|----------|--------|
| Why not give the agent GitHub tools directly? | Then policy/audit never see the call. HTTP chokepoint is the point. |
| Why sparse overrides? | Most agents use defaults; only store differences. |
| Can the agent approve itself? | No — resolve is staff-only. |
| What if the agent is deleted? | Audit keeps denormalized agent_id/name. |
| Mock vs live MCP? | Same `ActionExecutor` interface; registration is decoupled from enforcement. |

---

## 8. Day-of checklist

- [ ] `.venv` activated  
- [ ] `USE_FAKE_EXECUTOR=true` (or live PAT path verified once)  
- [ ] `runserver` up  
- [ ] `seed_demo` + `seed_catalog` already applied  
- [ ] `.\scripts\demo_walkthrough.ps1` dry-run once  
- [ ] Admin login works (`admin`/`admin`)  
- [ ] Close Slack/email notifications; large font in terminal  
- [ ] Mic test; browser zoom 125% on admin/docs  

**Do not** live-debug MCP during the recording. If live GitHub misbehaves, switch `USE_FAKE_EXECUTOR=true`, restart server, continue — the permission story is what they’re grading.
