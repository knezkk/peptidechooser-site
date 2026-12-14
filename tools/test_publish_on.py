"""Publish dates (guides.py publish_on; roadmap item 2, draft rule W-10): a page dated after today (US Eastern) is held back,
a link to it keeps only its words, and tools/check.py (publish-on) fails a build that still names it.
Run: python3 tools/test_publish_on.py"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import guides  # noqa: E402
import check  # noqa: E402

A = {"slug": "a-guide"}
B = {"slug": "b-guide", "publish_on": "2026-12-15"}
C = {"slug": "c-group", "path": "/c-group/", "publish_on": "2026-12-01"}


class HoldBack(unittest.TestCase):
    def test_future_page_is_held(self):
        kept, held = guides.hold_back([A, B, C], today="2026-12-14", preview=False)
        self.assertEqual(kept, [A, C])
        self.assertEqual(held, [B])

    def test_page_goes_live_on_its_day(self):
        kept, held = guides.hold_back([A, B], today="2026-12-15", preview=False)
        self.assertEqual((kept, held), ([A, B], []))

    def test_no_publish_on_behaves_as_before(self):
        self.assertEqual(guides.hold_back([A], today="2000-01-01", preview=False), ([A], []))

    def test_preview_holds_nothing(self):
        self.assertEqual(guides.hold_back([A, B], today="2026-12-14", preview=True), ([A, B], []))

    def test_bad_dates_stop_the_build(self):
        for bad in ("15 Dec 2026", "2026-12-5", "2026-02-30", 20261215):
            with self.assertRaises(ValueError):
                guides.hold_back([{"slug": "x", "publish_on": bad}], today="2026-12-14", preview=True)

    def test_today_is_us_eastern_or_pc_today(self):
        with mock.patch.dict(os.environ, {"PC_TODAY": "2027-01-02"}):
            self.assertEqual(guides.site_today(), "2027-01-02")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PC_TODAY", None)
            self.assertEqual(guides.site_today(), guides.datetime.now(guides.SITE_TZ).date().isoformat())

    def test_paths(self):
        self.assertEqual([guides.entry_path(e) for e in (A, C)], ["/learn/a-guide/", "/c-group/"])


class Unlink(unittest.TestCase):
    P = ["/learn/b-guide/"]

    def test_links_keep_their_words(self):
        html = ('<p>Read <a href="/learn/b-guide/">the new guide</a>, <a class="x" href="https://peptidechooser.com/learn/b-guide/#faq">'
                'its FAQ</a> and <a href="/learn/b-guide-two/">another</a>.</p>')
        self.assertEqual(guides.unlink_held(html, self.P),
                         '<p>Read the new guide, its FAQ and <a href="/learn/b-guide-two/">another</a>.</p>')

    def test_nothing_held_changes_nothing(self):
        html = '<a href="/learn/b-guide/">x</a>'
        self.assertEqual(guides.unlink_held(html, []), html)


class Check(unittest.TestCase):
    P = ["/learn/b-guide/"]

    def dist(self, files):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        for name, text in files.items():
            f = Path(d.name) / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
        return Path(d.name)

    def test_clean_build_passes(self):
        d = self.dist({"index.html": '<a href="/learn/b-guide-two/">x</a> <a href="/learn/">all</a>',
                       "sitemap-guide.xml": "<loc>https://peptidechooser.com/learn/a-guide/</loc>"})
        self.assertEqual(check.held_errs(d, self.P), [])

    def test_built_page_fails(self):
        d = self.dist({"learn/b-guide/index.html": "<h1>B</h1>"})
        self.assertEqual(len(check.held_errs(d, self.P)), 1)

    def test_link_sitemap_llms_and_json_fail(self):
        d = self.dist({"index.html": '<a href="/learn/b-guide/">B</a>',
                       "sitemap-guide.xml": "<loc>https://peptidechooser.com/learn/b-guide/</loc>",
                       "llms.txt": "- [B](https://peptidechooser.com/learn/b-guide/)",
                       "search-index.json": '[{"u":"/learn/b-guide/"}]'})
        errs = check.held_errs(d, self.P)
        self.assertEqual(sorted(e.split(":")[0] for e in errs), ["index.html", "llms.txt", "search-index.json", "sitemap-guide.xml"])

    def test_redirect_page_at_the_address_passes(self):
        d = self.dist({"learn/b-guide/index.html": '<meta http-equiv="refresh" content="0; url=/learn/">'})
        self.assertEqual(check.held_errs(d, self.P), [])

    def test_nothing_held_checks_nothing(self):
        d = self.dist({"learn/b-guide/index.html": "<h1>B</h1>"})
        self.assertEqual(check.held_errs(d, []), [])


if __name__ == "__main__":
    unittest.main()
