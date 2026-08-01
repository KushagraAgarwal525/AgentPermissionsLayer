"""Async-capable GitHub MCP stdio client with a sync facade for Django views."""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)


class MCPError(Exception):
    """Raised when the MCP server cannot be reached or a tool call fails."""


def _run_async(coro):
    """Run an async coroutine from sync Django code safely."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # Nested event loop (rare in Django sync views) — use a fresh loop in a thread.
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()
    return asyncio.run(coro)


class GitHubMCPClient:
    def __init__(
        self,
        *,
        command: str | None = None,
        args: list[str] | None = None,
        token: str | None = None,
    ):
        self.command = command or settings.MCP_COMMAND
        self.args = args if args is not None else list(settings.MCP_ARGS)
        self.token = token if token is not None else settings.GITHUB_PERSONAL_ACCESS_TOKEN

    async def _session(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        if not self.token:
            raise MCPError("GITHUB_PERSONAL_ACCESS_TOKEN is not configured.")

        env = {**os.environ, "GITHUB_PERSONAL_ACCESS_TOKEN": self.token}
        params = StdioServerParameters(command=self.command, args=self.args, env=env)
        return stdio_client(params), ClientSession

    async def list_tools_async(self) -> list[dict[str, Any]]:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        if not self.token:
            raise MCPError("GITHUB_PERSONAL_ACCESS_TOKEN is not configured.")

        env = {**os.environ, "GITHUB_PERSONAL_ACCESS_TOKEN": self.token}
        params = StdioServerParameters(command=self.command, args=self.args, env=env)

        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                tools = []
                for tool in result.tools:
                    tools.append(
                        {
                            "name": tool.name,
                            "description": tool.description or "",
                            "input_schema": tool.inputSchema or {},
                        }
                    )
                return tools

    async def call_tool_async(self, name: str, arguments: dict[str, Any]) -> Any:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        if not self.token:
            raise MCPError("GITHUB_PERSONAL_ACCESS_TOKEN is not configured.")

        env = {**os.environ, "GITHUB_PERSONAL_ACCESS_TOKEN": self.token}
        params = StdioServerParameters(command=self.command, args=self.args, env=env)

        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(name, arguments or {})
                if getattr(result, "isError", False):
                    text = _content_to_text(result.content)
                    raise MCPError(text or f"Tool {name} returned an error.")
                return _normalize_tool_result(result)

    def list_tools(self) -> list[dict[str, Any]]:
        try:
            return _run_async(self.list_tools_async())
        except MCPError:
            raise
        except Exception as exc:
            logger.exception("Failed to list MCP tools")
            raise MCPError(str(exc)) from exc

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        try:
            return _run_async(self.call_tool_async(name, arguments))
        except MCPError:
            raise
        except Exception as exc:
            logger.exception("Failed to call MCP tool %s", name)
            raise MCPError(_flatten_exc(exc)) from exc


def _flatten_exc(exc: BaseException) -> str:
    """Surface nested ExceptionGroup / McpError messages clearly."""
    messages: list[str] = []

    def walk(err: BaseException) -> None:
        if isinstance(err, BaseExceptionGroup):
            for sub in err.exceptions:
                walk(sub)
            return
        text = str(err).strip()
        if text and text not in messages:
            messages.append(text)

    walk(exc)
    return messages[-1] if messages else repr(exc)


def _content_to_text(content) -> str:
    parts = []
    for block in content or []:
        text = getattr(block, "text", None)
        if text:
            parts.append(text)
        else:
            parts.append(str(block))
    return "\n".join(parts)


def _normalize_tool_result(result) -> Any:
    """Prefer structured content; fall back to text blocks."""
    structured = getattr(result, "structuredContent", None)
    if structured is not None:
        return structured

    texts = []
    for block in getattr(result, "content", None) or []:
        text = getattr(block, "text", None)
        if text is not None:
            texts.append(text)
    if len(texts) == 1:
        return {"content": texts[0]}
    if texts:
        return {"content": texts}
    return {"content": str(result)}
