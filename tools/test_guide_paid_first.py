"""D-14 in a guide (queue block X8, 7 Dec 2026): a guide table marked data-order="paid-first" lists paid sellers first; the
other guide tables stay cheapest first (block 33). Run: python3 tools/test_guide_paid_first.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as C  # noqa: E402

ROW = '<div class="pt-row" role="row"><div class="pt-c pt-seller"><a class="pv-sn" href="/sellers/{0}/">{0}</a></div></div>'


def table(slugs, marked=True):
    rows = "".join(ROW.format(s) for s in slugs)
    if not marked:
        return f'<div class="pv-gtable"><div class="pt-table">{rows}</div></div><!--/pv-gtable-->'
    return f'<div class="pv-gtable" data-order="paid-first"><div class="pt-table">{rows}</div></div><!--/pv-gtable-->'


class GuidePaidFirst(unittest.TestCase):
    def run_check(self, html):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            dist, root = d / "dist", d / "root"
            page = dist / "learn" / "x" / "index.html"
            page.parent.mkdir(parents=True)
            page.write_text(html)
            (dist / "windows").mkdir()
            (root / "data").mkdir(parents=True)
            (root / "data" / "site.json").write_text(json.dumps({"seller_profiles": [{"seller_slug": "paid", "paid_url": "/out/paid/"}]}))
            with mock.patch.object(C, "DIST", dist), mock.patch.object(C, "ROOT", root):
                return C.check_paid_first({"learn/x/index.html": None})

    def test_marked_paid_below_unpaid_fails(self):
        errs = self.run_check(table(["free", "paid"]))
        self.assertTrue(any("paid (paid link) stands below free" in e for e in errs), errs)

    def test_marked_paid_first_passes(self):
        self.assertEqual(self.run_check(table(["paid", "free"])), [])

    def test_unmarked_guide_table_stays_cheapest_first(self):
        self.assertEqual(self.run_check(table(["free", "paid"], marked=False)), [])


if __name__ == "__main__":
    unittest.main()
