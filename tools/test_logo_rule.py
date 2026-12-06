"""Rule D-18 (owner, 6 Dec 2026, block X6): a seller with a paid link shows its logo, a seller without one never does.
Run: python3 tools/test_logo_rule.py"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as C  # noqa: E402


class LogoRule(unittest.TestCase):
    def run_check(self, pages, profiles, logos, files):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            dist, root = d / "dist", d / "root"
            for name, html in pages.items():
                (dist / name).parent.mkdir(parents=True, exist_ok=True)
                (dist / name).write_text(html)
            (root / "data").mkdir(parents=True)
            (root / "assets" / "logos").mkdir(parents=True)
            (root / "data" / "seller_logos.json").write_text(json.dumps(logos))
            for f in files:
                (root / "assets" / "logos" / f).write_text("x")
            site = d / "site.json"
            site.write_text(json.dumps({"seller_profiles": profiles, "goals": []}))
            with mock.patch.object(C, "DIST", dist), mock.patch.object(C, "ROOT", root), \
                    mock.patch.dict(os.environ, {"SITE_JSON": str(site)}), mock.patch("paid.load", lambda: {"redirects": []}):
                return C.check_logos({n: None for n in pages})

    def test_paid_with_logo_passes(self):
        errs = self.run_check({"sellers/a/index.html": '<img src="/assets/logos/a.png">'},
                              [{"seller_slug": "a", "paid_url": "/out/a/"}], {"a": {"logo_source": "x"}}, ["a.png"])
        self.assertEqual(errs, [])

    def test_paid_without_logo_fails(self):
        errs = self.run_check({"sellers/a/index.html": "<p>A</p>"}, [{"seller_slug": "a", "paid_url": "/out/a/"}], {}, [])
        self.assertTrue(any("a: has a paid link but no logo" in e for e in errs), errs)

    def test_paid_with_no_logo_reason_passes(self):
        errs = self.run_check({"sellers/a/index.html": "<p>A</p>"}, [{"seller_slug": "a", "paid_url": "/out/a/"}],
                              {"a": {"no_logo": "none of 256 px"}}, [])
        self.assertEqual(errs, [])

    def test_unpaid_logo_fails(self):
        errs = self.run_check({"sellers/b/index.html": '<img src="/assets/logos/b.png">'}, [{"seller_slug": "b"}],
                              {"b": {"logo_source": "x"}}, ["b.png"])
        self.assertTrue(any("shows the logo of b" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
