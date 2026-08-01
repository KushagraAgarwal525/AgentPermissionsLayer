# Deliverables status

## Assignment video / presentation

| # | Deliverable | Status | What's left |
|---|-------------|--------|-------------|
| 1 | **Video walkthrough** (primary) | Not done — you record | Record with voiceover using [DEMO.md](DEMO.md) |
| 2 | Data model + design decisions | Ready to narrate | Cover in video; source: [ARCHITECTURE.md](ARCHITECTURE.md) + models |
| 3 | Live demo full flow | **Blocked on your secrets** | Need GitHub PAT + demo repo + `FIREWORKS_API_KEY` (DeepSeek V4 Flash); then we verify live MCP + CLI |
| 4 | Code walkthrough of 3 parts | Ready to narrate | Files listed below — open during video |
| 5 | Tradeoffs and limitations | Ready to narrate | [ARCHITECTURE.md](ARCHITECTURE.md) closing section |

## Repo deliverables

| # | Deliverable | Status | What's left |
|---|-------------|--------|-------------|
| 1 | GitHub repository | Local git only | Create remote + push (say the word; need `gh` auth / repo name) |
| 2 | Django backend | Done | Live MCP verify after PAT |
| 3 | Claude Agent SDK CLI + GenerateJWT | Done | Needs `FIREWORKS_API_KEY` (default provider) for on-camera CLI run |
| 4 | README setup for both | Done | Live-path instructions in README + DEMO.md |

## Code walkthrough — open these in the video

1. **GenerateJWT registration** — `agent/jwt_tool.py` + `agent/cli.py` (`create_sdk_mcp_server`, `allowed_tools`)
2. **Permission check in call/** — `external_services/services/call_service.py` + `permission_service.py`
3. **MCP → catalog** — `external_services/mcp/registrar.py` + `manage.py register_github_mcp`

## Live path checklist (your action)

- [ ] Create throwaway GitHub repo
- [ ] Create PAT with access to that repo
- [ ] Put in `.env`: `GITHUB_PERSONAL_ACCESS_TOKEN`, `DEMO_GITHUB_OWNER`, `DEMO_GITHUB_REPO`, `USE_FAKE_EXECUTOR=false`, `ANTHROPIC_API_KEY`
- [ ] Tell me when `.env` is filled (do **not** paste the PAT in chat if you can avoid it)
- [ ] I will run: `register_github_mcp`, smoke ALLOW against real issue, approval+resolve, deny, then optional `python -m agent.cli`
- [ ] You record the video
- [ ] Push GitHub repo when you ask
