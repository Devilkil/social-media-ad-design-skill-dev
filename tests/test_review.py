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


if __name__ == "__main__":
    unittest.main()
