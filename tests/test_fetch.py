import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
import fetch  # noqa: E402

FIX = HERE / "fixtures"


class FakeHttp:
    """Maps URL -> bytes, or -> Exception to raise."""

    def __init__(self, routes):
        self.routes = routes

    def get(self, url):
        v = self.routes[url]
        if isinstance(v, Exception):
            raise v
        return v


def http_error(code):
    return urllib.error.HTTPError("https://x", code, "err", {}, None)


OPTS = {"max_age_days": 3, "arxiv_spacing_seconds": 0, "today": "2099-01-01"}


class ParseTests(unittest.TestCase):
    def test_atom(self):
        items = fetch.parse_feed((FIX / "atom.xml").read_bytes())
        self.assertEqual([i["link"] for i in items], ["https://example.com/v2", "https://example.com/v1"])
        self.assertEqual(items[0]["summary"], "Adds MCP support")

    def test_rss(self):
        items = fetch.parse_feed((FIX / "rss.xml").read_bytes())
        self.assertEqual(items[0]["title"], "Context engineering for docs")
        self.assertEqual(items[0]["date"].year, 2099)

    def test_html_is_not_a_feed(self):
        with self.assertRaises(Exception) as cm:
            fetch.parse_feed(b"<html><body>login</body></html>")
        self.assertIn("not a valid RSS/Atom", fetch.explain_error(cm.exception))

    def test_parse_links(self):
        items = fetch.parse_links((FIX / "blog.html").read_text(), "https://b.example/blog",
                                  r"^https://b\.example/blog/[^/]+$")
        titles = {i["link"]: i["title"] for i in items}
        self.assertEqual(titles["https://b.example/blog/first-post"], "The first post title")
        self.assertEqual(titles["https://b.example/blog/second-post"], "second post")  # slug fallback
        self.assertEqual(len(items), 2)

    def test_strip_html_drops_scripts(self):
        self.assertEqual(fetch.strip_html("<p>hi</p><script>var t=Date.now()</script>"), "hi")


class ExplainErrorTests(unittest.TestCase):
    def test_http_codes(self):
        self.assertIn("moved", fetch.explain_error(http_error(404)))
        self.assertIn("busy", fetch.explain_error(http_error(406)))

    def test_dns(self):
        import socket
        msg = fetch.explain_error(urllib.error.URLError(socket.gaierror(-2, "Name or service not known")))
        self.assertTrue(fetch.is_network_error(msg), msg)

    def test_cert(self):
        import ssl
        exc = urllib.error.URLError(ssl.SSLCertVerificationError(1, "[SSL: CERTIFICATE_VERIFY_FAILED]"))
        self.assertIn("ca_bundle", fetch.explain_error(exc))


class FetchAllTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = fetch.State(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_fetch(self, cfg, routes):
        return fetch.fetch_all(cfg, self.state, OPTS, http=FakeHttp(routes), log=lambda m: None)

    def test_feed_dedupe_age_and_keywords(self):
        cfg = {"feeds": [{"name": "A", "url": "a"}, {"name": "R", "url": "r", "keywords": ["CONTEXT"]}]}
        routes = {"a": (FIX / "atom.xml").read_bytes(), "r": (FIX / "rss.xml").read_bytes()}
        res = self.run_fetch(cfg, routes)
        self.assertEqual([i["title"] for i in res["items"]], ["New release v2", "Context engineering for docs"])
        self.assertEqual(self.run_fetch(cfg, routes)["items"], [])  # seen now

    def test_nothing_saved_until_save(self):
        cfg = {"feeds": [{"name": "A", "url": "a"}]}
        self.run_fetch(cfg, {"a": (FIX / "atom.xml").read_bytes()})
        self.assertEqual(fetch.State(self.tmp.name).seen, set())
        self.state.save()
        self.assertIn("https://example.com/v2", fetch.State(self.tmp.name).seen)

    def test_pages_baseline_then_new(self):
        cfg = {"pages": [{"name": "B", "url": "https://b.example/blog",
                          "link_pattern": r"^https://b\.example/blog/[^/]+$"}]}
        html = (FIX / "blog.html").read_bytes()
        self.assertEqual(self.run_fetch(cfg, {"https://b.example/blog": html})["items"], [])
        html2 = html.replace(b"</body>", b'<a href="/blog/third">Third post here</a></body>')
        items = self.run_fetch(cfg, {"https://b.example/blog": html2})["items"]
        self.assertEqual([i["title"] for i in items], ["Third post here"])

    def test_watch_html_and_json(self):
        cfg = {"watch": [{"name": "P", "url": "p"},
                         {"name": "I", "url": "i", "link": "https://gh/i", "json_fields": ["comments"]}]}
        r1 = {"p": b"<p>v1</p><script>noise()</script>", "i": json.dumps({"comments": 3, "x": 1}).encode()}
        self.assertEqual(self.run_fetch(cfg, r1)["items"], [])  # baseline
        r2 = {"p": b"<p>v1</p><script>other()</script>", "i": json.dumps({"comments": 3, "x": 2}).encode()}
        self.assertEqual(self.run_fetch(cfg, r2)["items"], [])  # only ignored parts changed
        r3 = {"p": b"<p>v2</p>", "i": json.dumps({"comments": 5}).encode()}
        items = self.run_fetch(cfg, r3)["items"]
        self.assertEqual(len(items), 2)
        self.assertIn("comments: 3 -> 5", items[1]["summary"])
        self.assertEqual(items[1]["link"], "https://gh/i")

    def test_failures_counted_and_warned(self):
        cfg = {"feeds": [{"name": "Dead", "url": "d"}]}
        for n in range(3):
            res = self.run_fetch(cfg, {"d": http_error(404)})
        self.assertEqual(res["sources_failed"], 1)
        self.assertEqual(len(res["warnings"]), 1)
        self.assertIn("3 runs in a row", res["warnings"][0])
        res = self.run_fetch(cfg, {"d": (FIX / "atom.xml").read_bytes()})
        self.assertEqual(res["warnings"], [])  # recovered

    def test_removed_source_health_forgotten(self):
        self.run_fetch({"feeds": [{"name": "Dead", "url": "d"}]}, {"d": http_error(404)})
        self.run_fetch({"feeds": []}, {})
        self.assertNotIn("Dead", self.state.health)

    def test_arxiv_query_url(self):
        res = self.run_fetch({"arxiv": ['"context engineering"']}, {})  # unknown URL -> KeyError
        self.assertEqual(res["errors"][0]["source"], 'arXiv: "context engineering"')
        self.assertIn("export.arxiv.org", res["errors"][0]["url"])


if __name__ == "__main__":
    unittest.main()
