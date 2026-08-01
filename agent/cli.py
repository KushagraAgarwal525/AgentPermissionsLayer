"""Claude Agent SDK CLI for the Crator permissions demo.

Supports Anthropic directly, or Fireworks Anthropic-compatible API
(e.g. DeepSeek V4 Flash) via env — Django/GitHub path unchanged.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

from dotenv import load_dotenv
from rich.console import Console

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

load_dotenv(os.path.join(ROOT, ".env"))

console = Console()

FIREWORKS_BASE_URL = "https://api.fireworks.ai/inference"
DEFAULT_FIREWORKS_MODEL = "accounts/fireworks/models/deepseek-v4-flash"


def _provider_env() -> tuple[str, dict[str, str]]:
    """
    Returns (model_id, env_overrides) for ClaudeAgentOptions.

    LLM_PROVIDER=fireworks  -> Fireworks Anthropic-compatible endpoint
    LLM_PROVIDER=anthropic  -> default Anthropic (needs ANTHROPIC_API_KEY)
    """
    provider = os.getenv("LLM_PROVIDER", "fireworks").strip().lower()
    model = os.getenv("LLM_MODEL", "").strip()
    env: dict[str, str] = {}

    if provider in {"fireworks", "fw"}:
        key = os.getenv("FIREWORKS_API_KEY") or os.getenv("ANTHROPIC_API_KEY") or ""
        if not key:
            raise RuntimeError(
                "FIREWORKS_API_KEY is required when LLM_PROVIDER=fireworks "
                "(or set ANTHROPIC_API_KEY to your fw_... key)."
            )
        model = model or DEFAULT_FIREWORKS_MODEL
        # Short ids like deepseek-v4-flash -> full Fireworks path
        if not model.startswith("accounts/"):
            model = f"accounts/fireworks/models/{model}"
        env = {
            "ANTHROPIC_BASE_URL": os.getenv("ANTHROPIC_BASE_URL", FIREWORKS_BASE_URL),
            "ANTHROPIC_API_KEY": key,
            "ANTHROPIC_AUTH_TOKEN": key,
            "ANTHROPIC_CUSTOM_HEADERS": f"x-fireworks-api-key: {key}",
            "ANTHROPIC_MODEL": model,
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": model,
            "ANTHROPIC_DEFAULT_SONNET_MODEL": model,
            "ANTHROPIC_DEFAULT_OPUS_MODEL": model,
            "CLAUDE_CODE_SUBAGENT_MODEL": model,
        }
        return model, env

    # Anthropic first-party
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic.")
    model = model or os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
    return model, env


async def run_agent(prompt: str) -> None:
    from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, create_sdk_mcp_server

    from agent.jwt_tool import generate_jwt

    if generate_jwt is None:
        raise RuntimeError("claude-agent-sdk is not installed or GenerateJWT tool failed to load.")

    model, provider_env = _provider_env()
    console.print(f"[dim]LLM model:[/dim] {model}")
    if provider_env.get("ANTHROPIC_BASE_URL"):
        console.print(f"[dim]LLM base:[/dim]  {provider_env['ANTHROPIC_BASE_URL']}")

    server = create_sdk_mcp_server(name="auth", version="1.0.0", tools=[generate_jwt])
    options = ClaudeAgentOptions(
        mcp_servers={"auth": server},
        allowed_tools=[
            "mcp__auth__GenerateJWT",
            "Read",
            "Write",
            "Edit",
            "Bash",
        ],
        permission_mode="acceptEdits",
        model=model,
        env=provider_env,
    )

    console.rule("[bold]Crator Agent CLI")
    console.print(prompt)
    console.rule()

    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)
        async for message in client.receive_response():
            console.print(message)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Crator permissions-layer agent CLI")
    parser.add_argument("--agent-id", default=os.getenv("DEMO_AGENT_ID", ""))
    parser.add_argument("--owner", default=os.getenv("DEMO_GITHUB_OWNER", "octocat"))
    parser.add_argument("--repo", default=os.getenv("DEMO_GITHUB_REPO", "Hello-World"))
    parser.add_argument("--backend-url", default=os.getenv("BACKEND_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--prompt-file", default="", help="Optional path to a custom prompt file")
    args = parser.parse_args(argv)

    if not args.agent_id:
        console.print(
            "[red]DEMO_AGENT_ID / --agent-id is required. Run: python manage.py seed_demo[/red]"
        )
        return 1

    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as f:
            prompt = f.read()
    else:
        from agent.prompts import build_demo_prompt

        prompt = build_demo_prompt(
            agent_id=args.agent_id,
            owner=args.owner,
            repo=args.repo,
            backend_url=args.backend_url,
        )

    try:
        asyncio.run(run_agent(prompt))
    except RuntimeError as exc:
        console.print(f"[red]{exc}[/red]")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
