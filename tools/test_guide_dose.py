"""The "Price by dose" cell of the guide table (queue block X8e, B-6a): the page's own words or steps, never derived.
Run: python3 tools/test_guide_dose.py"""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import guide_tables as G  # noqa: E402

PLAN = {"seller_slug": "a", "plan_slug": "p"}


def fake(doses):
    return types.SimpleNamespace(DATA={"plan_doses": doses})


def reading(kind, *steps):
    if not steps:
        return [{"seller_slug": "a", "plan_slug": "p", "dose_pricing": kind, "dose_mg_from": None, "dose_mg_to": None, "price_monthly": None}]
    return [{"seller_slug": "a", "plan_slug": "p", "dose_pricing": kind, "dose_mg_from": f, "dose_mg_to": t, "price_monthly": m}
            for f, t, m in steps]


class Dose(unittest.TestCase):
    def test_no_reading_is_not_checked(self):
        self.assertIn("Not checked yet", G._dose(fake([]), PLAN))

    def test_same_every_dose(self):
        self.assertIn("Same at every dose", G._dose(fake(reading("same_every_dose")), PLAN))

    def test_not_stated(self):
        self.assertIn("Not stated", G._dose(fake(reading("not_stated")), PLAN))

    def test_steps_and_range(self):
        cell = G._dose(fake(reading("per_dose", (2.5, 2.5, 299), (5, 5, 399), (7.5, 15, 449.5))), PLAN)
        self.assertIn("2.5 mg $299 · 5 mg $399 · 7.5 to 15 mg $450", cell)

    def test_other_plan_ignored(self):
        other = [dict(r, plan_slug="q") for r in reading("same_every_dose")]
        self.assertIn("Not checked yet", G._dose(fake(other), PLAN))


if __name__ == "__main__":
    unittest.main()
