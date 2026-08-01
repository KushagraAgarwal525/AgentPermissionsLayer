# Architecture

## Problem

Giving an AI agent a toolkit usually grants the whole surface (read, write, delete). This layer sits between the agent and external services so every call is authenticated, authorized, audited, and optionally human-approved.

## Hard boundary

```text
Claude Agent CLI
  └─ GenerateJWT (only custom LLM tool)
  └─ Bash + curl ──HTTP──► Django permissions API ──► GitHub MCP
```

The GitHub personal access token never leaves the backend process. The agent cannot bypass policy by calling GitHub directly.

## Permission model

- Defaults live on `Action.default_permission` (`ALLOW` | `APPROVAL` | `DENY`)
- `PermissionOverride` is **sparse**: only store rows that differ from the default
- Resolution:

```python
override = PermissionOverride.objects.filter(agent=agent, action=action).first()
permission = override.permission if override else action.default_permission
```

## Call pipeline

1. Authenticate JWT → `request.agent`
2. Load toolkit/action
3. Validate params against JSON Schema
4. Resolve permission
5. Branch: execute / create approval ticket / deny
6. Append audit row (every attempt)

Approval resolve uses `select_for_update` inside `transaction.atomic`. A second resolve returns **409**.

## Audit survival

`AuditLog` stores `agent_id` and `agent_name` as immutable fields — **no FK** to `Agent`. Deleting an agent cannot cascade-delete history. The table is append-only at the application layer (updates/deletes raise; admin is read-only).

## Live GitHub MCP

`register_github_mcp` connects over stdio to `@modelcontextprotocol/server-github`, discovers tools, and upserts the catalog. `ActionExecutor` calls `tools/call` for ALLOW and approved APPROVAL paths.

For local work without a PAT, `seed_catalog` installs the four demo actions with the same permission map.

## Tradeoffs / what we'd change in production

| Choice here | Production direction |
|-------------|----------------------|
| SQLite + app-level immutability | Postgres + DB role denying UPDATE/DELETE on audit |
| Stdio MCP per request | Persistent MCP worker / HTTP MCP |
| Agent polls approval status | Webhooks or SSE to the agent runtime |
| HS256 shared secret | Per-agent credentials, short-lived mint via mTLS |
| Fail-closed APPROVAL default | Policy-as-code (OPA) for param/time predicates |

## Why one Django app

This is one domain. Separation of concerns is by **layer** (`models` → `services` → `views` → `mcp`), not by many installed apps. Split apps later if ownership boundaries appear.
