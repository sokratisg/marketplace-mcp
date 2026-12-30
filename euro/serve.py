"""Run Marketplace Finder with euro prices and a read-only tool surface."""
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

import os
import re
from typing import Annotated

from mcp.types import ToolAnnotations
from pydantic import Field

import server


# Finder uses this pattern both to extract prices and to discard price-only
# lines before choosing a title. Never consume a newline between card fields.
_AMOUNT = r"(?:[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+|[0-9]+)(?:[.,][0-9]+)*"
_SPACE = r"[ \t\u00a0\u202f]*"
server.PRICE_RE = re.compile(
    rf"(?:(?:CA)?\$|€){_SPACE}{_AMOUNT}|{_AMOUNT}{_SPACE}€"
)

_read = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=True)
server.mcp.remove_tool("search_facebook_marketplace")
server.mcp.remove_tool("get_listing_details")


@server.mcp.tool(annotations=_read)
async def search_facebook_marketplace(
    query: Annotated[str, Field(min_length=1, max_length=200)],
    city: str = "",
    min_price: int | None = None,
    max_price: int | None = None,
    days_listed: int | None = None,
    sort: str = "best",
    max_results: int = 12,
    offset: Annotated[int, Field(ge=0, le=500)] = 0,
) -> dict:
    """Search by keyword and Facebook city slug. Use price_low, price_high,
    newest, distance or best for sort. Prices use the local currency. Use
    next_offset for another page. Locations may include nearby towns.
    """
    slug = (city or server.DEFAULT_CITY).lower().replace(" ", "")
    if not re.fullmatch(r"[a-z0-9_-]{1,80}", slug):
        raise ValueError("Use a Facebook city slug such as athens or thessaloniki.")
    return await server.search_facebook_marketplace(
        query=query, city=slug, min_price=min_price, max_price=max_price,
        days_listed=days_listed, sort=sort, max_results=max_results, offset=offset,
    )


@server.mcp.tool(annotations=_read)
async def get_listing_details(url: str) -> dict:
    """Read a Facebook Marketplace item URL returned by search."""
    match = re.fullmatch(
        r"https://(?:www\.)?facebook\.com/marketplace/item/([0-9]+)/?(?:[?#].*)?", url
    )
    if not match:
        raise ValueError("Use the Facebook Marketplace item URL returned by search.")
    return await server.get_listing_details(
        f"https://www.facebook.com/marketplace/item/{match[1]}/"
    )


if __name__ == "__main__":
    if not (os.environ.get("MCP_AUTH_TOKEN") or server._oauth_provider):
        raise SystemExit("Configure MCP_AUTH_TOKEN or OAuth before serving.")
    server.cmd_serve()
