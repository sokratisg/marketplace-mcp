# SPDX-License-Identifier: LicenseRef-MITNC-1.0
import hashlib
import logging
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

import httpx

from runner import load_allowlist, restrict_tools, serve


class Access(unittest.IsolatedAsyncioTestCase):
    def test_bad_configuration_stops_startup(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "allowlist"
            with self.assertRaises(FileNotFoundError):
                load_allowlist(path)
            for entries in ("", "user", "a" * 64 + "\n\n", "z" * 64):
                path.write_text(entries)
                with self.assertRaises(SystemExit):
                    load_allowlist(path)

    async def test_dispatch(self):
        logging.disable(logging.INFO)
        self.addCleanup(logging.disable, logging.NOTSET)
        upstream = serve.server
        mcp = upstream.mcp
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "allowlist"
            path.write_text(hashlib.sha256(b"owner").hexdigest() + "\n")
            restrict_tools(mcp, load_allowlist(path))
        app = upstream._TokenAuth(mcp.streamable_http_app(), "fixture")
        calls = {
            "search_facebook_marketplace": {"query": "bike"},
            "get_listing_details": {"url": "https://www.facebook.com/marketplace/item/1/"},
        }
        client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://marketplace:8000",
            headers={"Accept": "application/json, text/event-stream"},
        )
        with patch.object(upstream, "get_context", new_callable=AsyncMock) as browser:
            async with mcp.session_manager.run(), client:
                listing = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
                self.assertEqual((await client.post("/mcp", json=listing)).status_code, 401)
                client.headers["Authorization"] = "Bearer fixture"
                tools = (await client.post("/mcp", json=listing)).json()["result"]["tools"]
                self.assertEqual({t["name"] for t in tools}, set(calls))
                for name, args in calls.items():
                    with patch.object(upstream, name, new_callable=AsyncMock, return_value={"ok": True}) as handler:
                        for meta in (None, {}, {"openai/session": "owner"}, {"openai/subject": "other"},
                                     {"openai/subject": ["owner"]}, {"openai/subject": ""},
                                     {"openai/subject": "owner"}):
                            params = {"name": name, "arguments": args}
                            if meta is None:
                                params["arguments"] = {**args, "openai/subject": "owner"}
                            else:
                                params["_meta"] = meta
                            req = {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": params}
                            if meta == {"openai/subject": "owner"}:
                                bad = await client.post("/mcp", json=req, headers={"Authorization": "Bearer wrong"})
                                self.assertEqual(bad.status_code, 401)
                                handler.assert_not_awaited()
                            result = (await client.post("/mcp", json=req)).json()["result"]
                            if meta == {"openai/subject": "owner"}:
                                self.assertFalse(result["isError"])
                                handler.assert_awaited_once()
                            else:
                                self.assertTrue(result["isError"])
                                self.assertEqual(result["content"][0]["text"], "ChatGPT account not authorized")
                                handler.assert_not_awaited()
            # The MCP lifespan prewarms the context on every stateless call.
            browser.return_value.new_page.assert_not_awaited()
