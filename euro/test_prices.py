# SPDX-License-Identifier: LicenseRef-MITNC-1.0
import unittest
from unittest.mock import AsyncMock, Mock, patch

import serve


class Prices(unittest.IsolatedAsyncioTestCase):
    def test_listing_cards(self):
        for price in ("€450", "450 €", "1.200,50\u00a0€", "€ 1,200.50", "€0",
                      "1\u202f250 €", "CA$4,000", "$30.99", "€1.250"):
            with self.subTest(price=price):
                card = serve.server._parse_card(
                    {"url": "", "text": f"{price}\nΠοδήλατο\nΑθήνα"}
                )
                self.assertEqual((card["price"], card["title"], card["location"]),
                                 (price, "Ποδήλατο", "Αθήνα"))

    def test_discount_and_no_price(self):
        card = serve.server._parse_card({"url": "", "text": "€100\n€150\nChair\nAthens"})
        self.assertEqual((card["price"], card["title"]), ("€100", "Chair"))
        self.assertIsNone(serve.server.PRICE_RE.search("iPhone 13\n€\nContact seller"))

    async def test_details(self):
        page = AsyncMock()
        page.title.return_value = "Road bike"
        page.evaluate.return_value = {"text": "Bike 2022\n850,50 €\nPrevious price 900 €"}
        page.locator = Mock()
        page.locator.return_value.first.count = AsyncMock(return_value=0)
        with patch.object(serve.server, "get_context", new_callable=AsyncMock) as context:
            context.return_value.new_page.return_value = page
            result = await serve.get_listing_details("https://www.facebook.com/marketplace/item/123/")
            self.assertEqual(result["price"], "850,50 €")
            page.close.assert_awaited_once()

    async def test_reject_invalid_targets_before_opening_browser(self):
        with patch.object(serve.server, "get_context", new_callable=AsyncMock) as context:
            with self.assertRaises(ValueError):
                await serve.get_listing_details("https://example.org/marketplace/item/123/")
            with self.assertRaises(ValueError):
                await serve.search_facebook_marketplace("bike", city="invalid/path")
            context.assert_not_awaited()
