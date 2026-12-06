"""Sitemap dates move only when a page's own content changes (tools/lastmod_stable.py; queue block D3, 6 Dec 2026).
Run: python3 tools/test_lastmod_stable.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lastmod_stable as L  # noqa: E402

SITE = L.SITE


def page(main, menu="Finasteride from $25/mo", foot="180 sellers"):
    return (f'<html><head><title>x</title><script>var a=1</script></head><body><header><nav>{menu}</nav></header>'
            f'<main id="main">{main}</main><footer>{foot}</footer><div id="cookie">Accept</div></body></html>')


class OwnPrint(unittest.TestCase):
    def test_menu_footer_and_dates_do_not_count(self):
        a = page("<h1>Alloy review</h1><p>Plans from $169/mo. Checked Dec 5, 2026.</p>")
        b = page("<h1>Alloy review</h1><p>Plans from $169/mo. Checked Dec 6, 2026.</p>", menu="Finasteride from $20/mo",
                 foot="181 sellers")
        self.assertEqual(L.own_print(a), L.own_print(b))

    def test_own_price_counts(self):
        self.assertNotEqual(L.own_print(page("<p>Plans from $169/mo.</p>")), L.own_print(page("<p>Plans from $179/mo.</p>")))


class Dates(unittest.TestCase):
    def run_on(self, pages, live, today="2026-12-07"):
        with tempfile.TemporaryDirectory() as d:
            dist = Path(d)
            urls = ""
            for path, html in pages.items():
                f = dist / path.strip("/") / "index.html"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(html)
                urls += f"<url><loc>{SITE}{path}</loc><lastmod>2026-12-02</lastmod></url>"
            (dist / "sitemap-main.xml").write_text(f'<urlset>{urls}</urlset>')
            marks, moved = L.stable(dist, live, today)
            L.write(dist, marks)
            return marks, moved, json.loads((dist / "lastmod.json").read_text()), (dist / "sitemap-main.xml").read_text()

    def test_unchanged_keeps_changed_moves(self):
        a, b = page("<p>A</p>"), page("<p>B</p>")
        live = {"/a/": {"h": L.own_print(a), "d": "2026-12-01", "v": 2}, "/b/": {"h": L.own_print(page("<p>old</p>")), "d": "2026-12-01", "v": 2}}
        marks, moved, lm, sm = self.run_on({"/a/": a, "/b/": b}, live)
        self.assertEqual(marks["/a/"]["d"], "2026-12-01")
        self.assertEqual(marks["/b/"]["d"], "2026-12-07")
        self.assertEqual(moved, ["/b/"])
        self.assertIn(f"{SITE}/b/</loc><lastmod>2026-12-07", sm)
        self.assertEqual(lm["/a/"]["d"], "2026-12-01")

    def test_old_mark_keeps_its_date_once(self):
        marks, moved, _, _ = self.run_on({"/a/": page("<p>A</p>")}, {"/a/": {"h": "fullbodyhash", "d": "2026-12-06"}})
        self.assertEqual((marks["/a/"]["d"], moved), ("2026-12-06", []))

    def test_second_run_same_content_moves_nothing(self):
        pages = {"/a/": page("<p>A</p>"), "/b/": page("<p>B</p>")}
        first, _, _, _ = self.run_on(pages, {})
        _, moved, _, _ = self.run_on(pages, first, today="2026-12-08")
        self.assertEqual(moved, [])

    def test_learn_guide_keeps_layer_date(self):
        marks, _, _, _ = self.run_on({"/learn/x/": page("<p>new words</p>")}, {"/learn/x/": {"h": "z", "d": "2026-11-01", "v": 2}})
        self.assertEqual(marks["/learn/x/"]["d"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
