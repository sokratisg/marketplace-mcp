"""Private, read-only MCP process. Only the tunnel holds a platform key."""
# SPDX-License-Identifier: LicenseRef-MITNC-1.0
import asyncio
import hashlib
import logging
import re
import signal
from pathlib import Path

import uvicorn
import serve


def load_allowlist(path):
    entries = path.read_text(encoding="ascii").splitlines()
    if not entries or any(not re.fullmatch(r"[a-f0-9]{64}", s) for s in entries):
        raise SystemExit("Missing or invalid ChatGPT subject allowlist")
    return frozenset(entries)


def restrict_tools(mcp, allowed):
    # Match FastMCP 1.30's dispatch and argument validation. Only tool calls
    # carry the subject. Discovery still requires the separate bearer token.
    @mcp._mcp_server.call_tool(validate_input=False)
    async def dispatch(name, arguments):
        meta = mcp.get_context().request_context.meta
        subject = getattr(meta, "openai/subject", None)
        if (not isinstance(subject, str) or not subject.strip() or len(subject) > 1024
                or hashlib.sha256(subject.encode()).hexdigest() not in allowed):
            raise PermissionError("ChatGPT account not authorized")
        return await mcp.call_tool(name, arguments)


async def main():
    auth = Path("/run/secrets/local_auth").read_text().strip()
    if not re.fullmatch("Bearer [0-9a-f]{64}", auth):
        raise SystemExit("Local tunnel credential missing or invalid")
    logging.disable(logging.INFO)
    upstream = serve.server
    restrict_tools(upstream.mcp, load_allowlist(Path("/run/secrets/allowed_subjects")))
    app = upstream._TokenAuth(upstream.mcp.streamable_http_app(), auth.split()[1])
    http = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=8000,
                                         access_log=False, log_level="warning"))
    # Uvicorn replays SIGTERM after serving. Let Playwright flush the profile first.
    def shutdown(*_):
        http.should_exit = True

    signal.signal(signal.SIGTERM, shutdown)
    try:
        browser = await upstream.get_context()
        browser.on("close", shutdown)
        await http.serve()
    finally:
        if upstream._ctx:
            await upstream._ctx.close()
        if upstream._pw:
            await upstream._pw.stop()


if __name__ == "__main__":
    asyncio.run(main())
