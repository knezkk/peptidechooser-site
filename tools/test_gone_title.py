"""A seller that leaves the data, or comes back, keeps its live title (28 Dec 2026: Peptira opened its catalog again and the
new title would have stopped the deploy at the Tier 1 guard). Run: python3 tools/test_gone_title.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "preview_layer"))
import base  # noqa: E402
import build as b  # noqa: E402


def title(slug, name, gone=True):
    return b.seller_title({"seller_slug": slug, "seller_name": name, "gone": gone})


class GoneTitle(unittest.TestCase):
    def test_titles_live_on_28_dec_2026_stay(self):
        for slug, name, live in (
            ("evo-labs", "EVO Labs", "EVO Labs review: prices, lab reports | Peptide Chooser"),
            ("ignite-peptides", "Ignite Peptides", "Ignite Peptides review: lab reports | Peptide Chooser"),
            ("prime-lab-peptides", "Prime Lab Peptides", "Prime Lab Peptides review: lab reports | Peptide Chooser"),
            ("go-alpha-labs", "Go Alpha Labs", "Go Alpha Labs review: prices, lab reports | Peptide Chooser"),
            ("southern-aminos", "Southern Aminos", "Southern Aminos review: prices, lab reports, FDA letters"),
            ("rocky-mountain-compounds", "Rocky Mountain Compounds", "Rocky Mountain Compounds review: prices and lab reports"),
            ("peptira", "Peptira", "Peptira reviews 2026: is it legit? | Peptide Chooser"),
            ("renova-peptides", "Renova Peptides", "Renova Peptides reviews 2026: is it legit? | Peptide Chooser"),
        ):
            self.assertEqual(title(slug, name), live)

    def test_a_shop_back_in_the_data_keeps_a_kept_title(self):
        self.assertEqual(title("peptira", "Peptira", gone=False), "Peptira reviews 2026: is it legit? | Peptide Chooser")

    def test_the_base_build_gets_the_kept_titles_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "data" / "rule8.json"
            f.parent.mkdir()
            f.write_text(json.dumps({"pages": {"/sellers/": {"title": "the base's own", "h1": "x"}}}))
            base.kept_titles(tmp)
            pages = json.loads(f.read_text())["pages"]
        self.assertEqual(pages["/sellers/"]["title"], "the base's own")
        self.assertIn("/sellers/peptira/", pages)
        self.assertNotIn("/sellers/curetonix/", pages)


if __name__ == "__main__":
    unittest.main()
