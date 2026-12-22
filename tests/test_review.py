"""Defects found in the review of 22 December 2026, one test each: every one failed before its fix."""
import json
import sys
import unittest

from tests.test_skill import SCRIPTS, T, run

sys.path.insert(0, str(SCRIPTS))
PAGE = ("<!doctype html><meta charset=utf-8><style>%s</style><body style='margin:0;background:#1d5c8f;color:#fff;font-family:Georgia'>"
        "<h1 data-role=headline style='position:absolute;left:80px;top:90px;font-size:140px;margin:0'>Baked at 5</h1>"
        "<div style='position:absolute;left:80px;top:600px;font-size:40px;width:900px'>%s</div></body>")


def unbacked(brief, *lines):
    from claims import compare
    return compare(list(lines), brief)["unbacked"]


class Claims(unittest.TestCase):
    def test_prices_in_lakh_written_as_l(self):
        """Indian property ads write ₹85 lakh as ₹85 L. It was read as 85 litres in the brief and not at all in the ad."""
        self.assertEqual(unbacked("2 BHK from ₹85 L", "₹85 L onwards"), [])
        self.assertEqual(unbacked("2 BHK from ₹85L", "₹85 lakh onwards"), [])
        self.assertEqual(unbacked("2 BHK flats", "₹85L onwards"), ["₹85L"])
        self.assertEqual(unbacked("2 BHK from ₹85 L", "From ₹58L"), ["₹58L"])
        self.assertEqual(unbacked("A price of our own", "₹499only"), ["₹499"])
        self.assertEqual(unbacked("5 L of oil", "₹5 only"), ["₹5"])  # litres still don't back a price

    def test_a_price_or_offer_in_pieces_is_still_one(self):
        """A small ₹ beside a large 499 is two pieces of text, and "Buy one / get one" two lines. Neither was seen."""
        self.assertEqual(unbacked("Bread", "Fresh today", "₹", "499"), ["₹499"])
        self.assertEqual(unbacked("Bread", "Rs.", "499", "only"), ["Rs.499"])
        self.assertEqual(unbacked("Bread", "Flat", "50", "%"), ["50%"])
        self.assertEqual(unbacked("Bread", "BUY ONE", "GET ONE"), ["BUY ONE GET ONE"])
        self.assertEqual(unbacked("Bread", "Limited", "seats"), ["Limited seats"])
        self.assertEqual(unbacked("Bread at ₹499, 50% off, buy one get one", "₹", "499", "50", "%", "off", "Buy one", "get one"), [])
        self.assertEqual(unbacked("Open since 1985, bread ₹499", "Since 1985", "₹", "499", "Open till 11"), [])
        self.assertEqual(unbacked("Bread", "Open till 11", "Fresh at 5", "We bake once"), [])

    def test_what_the_client_forbids_does_not_back_a_claim(self):
        for brief, ad in (("No free delivery. Bread sells out.", "Free delivery"), ("Don't mention any discount or guarantee", "Money-back guarantee"),
                          ("Never say organic", "Organic flour"), ("Avoid words like award-winning, bestseller", "Our bestseller"), ("We are not certified yet", "Certified bakers"),
                          ("Discount nahi dena hai", "Big discount"), ("मुफ़्त डिलीवरी नहीं है", "मुफ़्त डिलीवरी")):
            with self.subTest(brief):
                self.assertEqual(len(unbacked(brief, ad)), 1)
        for brief, ad in (("Delivery at no charge", "Free delivery"), ("No minimum order, free delivery", "Free delivery"), ("Don't use photos. Free delivery over 300.", "Free delivery"),
                          ("Don't shout.\nFree delivery", "Free delivery"), ("Not only organic but vegan", "Organic. Vegan."), ("There is no catch: free delivery", "Free delivery"),
                          ("No. 1 bakery in Pune", "Pune's No. 1 bakery"), ("No animal products", "Vegan bread"), ("Don't forget to mention free delivery", "Free delivery"), ("Offer: free delivery, no discount", "Free delivery")):
            with self.subTest(brief):
                self.assertEqual(unbacked(brief, ad), [])


if __name__ == "__main__":
    unittest.main()
