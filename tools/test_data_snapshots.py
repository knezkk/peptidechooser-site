"""The preview layer's data snapshots (tools/preview_layer/data_snapshots.py; queue block D1, 4 Dec 2026): the row strings
match the pack's copy of pv-table.json. Run: python3 tools/test_data_snapshots.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "preview_layer"))
import data_snapshots as D  # noqa: E402


class Rows(unittest.TestCase):
    def test_terms(self):
        p = {"membership_fee_monthly": 291.42, "consult_fee": 65, "commitment_months": 3}
        self.assertEqual(D.plan_terms(p), "incl. $291/mo membership, $65 consult, 3-month commitment")
        self.assertEqual(D.plan_terms({"commitment_months": 1}), "")

    def test_desc(self):
        self.assertEqual(D.plan_desc(None, {"product_kind": "compounded", "dosage_form": "injection_vial"}), "Pharmacy-made · injection vial")
        self.assertEqual(D.plan_desc(None, {"product_kind": "oral_branded", "dosage_form": "tablet"}), "Brand pill · tablet")
        self.assertEqual(D.plan_desc(None, {"product_kind": "not_stated", "dosage_form": "odt"}), "odt")
        self.assertEqual(D.plan_desc(None, {"product_kind": "compounded"}), "Pharmacy-made")

    def test_money(self):
        self.assertEqual(D.money(158), "$158")
        self.assertEqual(D.money(941.42), "$941.42")
        self.assertEqual(D.money(1391), "$1,391")

    def test_maker_pharmacy_is_not_a_clinic(self):
        self.assertTrue(D.MAKER.search("NovoCare Pharmacy"))
        self.assertFalse(D.MAKER.search("Alloy"))

    def test_prepass_starts_with_peplist(self):
        self.assertEqual(D.PREPASS[0], "peplist")
        self.assertEqual(D.PREPASS[-1], "clinicpages")


if __name__ == "__main__":
    unittest.main()
