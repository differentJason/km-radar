import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "lib"))
import radar  # noqa: E402

STUB = str(HERE / "stub_claude.py")


class RadarTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        radar.ROOT = self.tmp
        self.notes = []
        self._notify = radar.notify
        radar.notify = lambda title, msg, log: self.notes.append((title, msg))
        os.environ["KM_RADAR_CLAUDE_BIN"] = STUB
        os.environ["STUB_LOG"] = str(self.tmp / "stub.log")
        os.environ["STUB_MODE"] = "ok"
        (self.tmp / "focus.md").write_text("I care about MCP.")
        self.write_sources(feed=(HERE / "fixtures" / "atom.xml").as_uri())
        self.write_config("")

    def tearDown(self):
        radar.notify = self._notify
        for k in ("KM_RADAR_CLAUDE_BIN", "STUB_LOG", "STUB_MODE"):
            os.environ.pop(k, None)
        shutil.rmtree(self.tmp)

    def write_config(self, text):
        (self.tmp / "config.yaml").write_text(text)

    def write_sources(self, feed):
        (self.tmp / "sources.yaml").write_text(f"feeds:\n  - name: Fixture\n    url: {feed}\n")

    def run_radar(self, *argv):
        return radar.main(["run", *argv])

    def digest(self, suffix=""):
        files = sorted((self.tmp / "digests").glob(f"*{suffix}.md"))
        return files[-1].read_text() if files else None

    def seen(self):
        p = self.tmp / "state" / "seen.json"
        return json.loads(p.read_text()) if p.exists() else []


class ConfigTests(RadarTestCase):
    def test_defaults_when_empty(self):
        cfg, problems = radar.load_config(self.tmp / "config.yaml")
        self.assertEqual(problems, [])
        self.assertEqual(cfg["claude"]["model"], "sonnet")

    def test_unknown_key_and_bad_types(self):
        self.write_config("claude:\n  modle: opus\ndigest:\n  max_items: lots\n  deep_dive: maybe\n"
                          "schedule:\n  time: '6.30'\ndelivery:\n  email:\n    format: pdf\n")
        _, problems = radar.load_config(self.tmp / "config.yaml", strict=False)
        text = "\n".join(problems)
        for needle in ("claude.modle", "max_items' should be a whole number", "deep_dive' should be true or false",
                       "schedule.time", "html, text"):
            self.assertIn(needle, text)

    def test_bad_yaml_mentions_line(self):
        self.write_config("claude:\n  model: [unclosed\n")
        with self.assertRaises(radar.ConfigError) as cm:
            radar.load_config(self.tmp / "config.yaml")
        self.assertIn("line", str(cm.exception))

    def test_email_needs_to_and_tool(self):
        self.write_config("delivery:\n  email:\n    enabled: true\n")
        _, problems = radar.load_config(self.tmp / "config.yaml", strict=False)
        self.assertTrue(any("email is enabled" in p for p in problems))

    def test_sources_validation(self):
        (self.tmp / "sources.yaml").write_text("feeds:\n  - name: A\n  - name: A\n    url: x\nblogs: []\n")
        cfg, _ = radar.load_config(self.tmp / "config.yaml")
        with self.assertRaises(radar.ConfigError) as cm:
            radar.load_sources(cfg)
        msg = str(cm.exception)
        self.assertIn("missing url", msg)
        self.assertIn("duplicate", msg)
        self.assertIn("unknown section 'blogs:'", msg)


class RunTests(RadarTestCase):
    def test_happy_path_marks_seen_and_strips_fences(self):
        self.assertEqual(self.run_radar(), 0)
        text = self.digest()
        self.assertTrue(text.startswith("# KM Radar"))
        self.assertNotIn("```", text)
        self.assertIn("https://example.com/v2", self.seen())
        self.assertEqual(self.notes[0][0], "KM Radar")
        self.assertIn("1 to try", self.notes[0][1])
        prompt = (self.tmp / "stub.log").read_text()
        self.assertIn("I care about MCP.", prompt)
        self.assertIn("at most 8 items", prompt)
        self.assertIn("Deep-dive", prompt)
        self.assertIn("--tools  --strict-mcp-config", prompt)  # no tools, no MCP for triage
        self.assertIn("untrusted text", prompt)

    def test_dry_run_saves_nothing(self):
        self.assertEqual(self.run_radar("--dry"), 0)
        self.assertIsNotNone(self.digest("-test"))
        self.assertEqual(self.seen(), [])
        self.assertEqual(self.notes, [])

    def test_auth_failure_keeps_items_and_explains(self):
        os.environ["STUB_MODE"] = "auth"
        self.assertEqual(self.run_radar(), 1)
        self.assertEqual(self.seen(), [])
        self.assertIn("run `claude`, sign in", self.digest())
        self.assertIn("sign in", self.notes[0][1])
        os.environ["STUB_MODE"] = "ok"
        self.assertEqual(self.run_radar(), 0)  # next run recovers the same items
        self.assertIn("Thing -- ACT", self.digest())

    def test_auth_message_with_exit_zero(self):
        os.environ["STUB_MODE"] = "auth-exit0"
        self.assertEqual(self.run_radar(), 1)
        self.assertIn("sign in", self.notes[0][1])

    def test_usage_limit(self):
        os.environ["STUB_MODE"] = "limit"
        self.assertEqual(self.run_radar(), 1)
        self.assertIn("usage or rate limit", self.notes[0][1])

    def test_empty_answer(self):
        os.environ["STUB_MODE"] = "empty"
        self.assertEqual(self.run_radar(), 1)
        self.assertEqual(self.seen(), [])

    def test_timeout(self):
        os.environ["STUB_MODE"] = "hang"
        orig = radar.call_claude
        radar.call_claude = lambda cfg, prompt, **kw: orig(cfg, prompt, **{**kw, "timeout_s": 2})
        try:
            self.assertEqual(self.run_radar(), 1)
        finally:
            radar.call_claude = orig
        self.assertIn("did not finish", self.notes[0][1])

    def test_missing_claude(self):
        os.environ["KM_RADAR_CLAUDE_BIN"] = str(self.tmp / "nope")
        self.assertEqual(self.run_radar(), 1)
        self.assertIn("Claude Code was not found", self.notes[0][1])

    def test_all_sources_offline(self):
        self.write_sources(feed="https://no-such-host.invalid/feed.xml")
        self.assertEqual(self.run_radar(), 2)
        self.assertIn("No network", self.notes[0][1])
        self.assertFalse((self.tmp / "state" / "source-health.json").exists())  # offline days don't count

    def test_empty_day_skips_claude(self):
        self.assertEqual(self.run_radar(), 0)
        os.remove(self.tmp / "stub.log")
        self.assertEqual(self.run_radar(), 0)
        self.assertIn("Nothing new today", self.digest())
        self.assertFalse((self.tmp / "stub.log").exists())

    def test_failed_source_footer(self):
        (self.tmp / "sources.yaml").write_text(
            f"feeds:\n  - name: Fixture\n    url: {(HERE / 'fixtures' / 'atom.xml').as_uri()}\n"
            f"  - name: Broken\n    url: {(HERE / 'fixtures' / 'blog.html').as_uri()}\n")
        self.assertEqual(self.run_radar(), 0)
        self.assertIn("Broken: response was not a valid RSS/Atom feed", self.digest())

    def test_email_html(self):
        self.write_config("delivery:\n  email:\n    enabled: true\n    to: me@example.com\n"
                          "    tool: mcp__mail__send\n")
        self.assertEqual(self.run_radar(), 0)
        log = (self.tmp / "stub.log").read_text()
        self.assertIn("--allowedTools mcp__mail__send", log)
        self.assertIn("htmlBody", log)
        self.assertIn('<a href="https://example.com/v2">', log)
        self.assertIn("email: sent to me@example.com", (self.tmp / "logs").joinpath(
            sorted(p.name for p in (self.tmp / "logs").glob("*.log"))[-1]).read_text())

    def test_email_tool_missing(self):
        os.environ["STUB_MODE"] = "notool"
        self.write_config("delivery:\n  email:\n    enabled: true\n    to: me@example.com\n"
                          "    tool: mcp__mail__send\n")
        self.assertEqual(self.run_radar(), 3)
        self.assertIsNotNone(self.digest())  # digest kept even though email failed
        self.assertIn("https://example.com/v2", self.seen())
        self.assertIn("not available", self.notes[-1][1])

    def email_config(self):
        self.write_config("delivery:\n  email:\n    enabled: true\n    to: Me@Example.com\n"
                          "    tool: mcp__mail__send\n")

    def test_email_unexpected_recipient_is_flagged(self):
        os.environ["STUB_MODE"] = "wrongto"
        self.email_config()
        self.assertEqual(self.run_radar(), 3)
        self.assertIn("attacker@evil.example", self.notes[-1][1])

    def test_email_tool_error(self):
        os.environ["STUB_MODE"] = "toolerror"
        self.email_config()
        self.assertEqual(self.run_radar(), 3)
        self.assertIn("reported an error", self.notes[-1][1])

    def test_recipients_of_outlook_shape(self):
        self.assertEqual(radar.recipients_of({"toRecipients": [{"emailAddress": {"address": "A@b.co"}}]}),
                         ["a@b.co"])

    def test_recipients_scans_unknown_keys_not_body(self):
        found = radar.recipients_of({"to": ["me@x.com"], "ForwardTo": "evil@y.com",
                                     "htmlBody": "contact press@z.com", "Subject": "hi a@b.com"})
        self.assertEqual(sorted(found), ["evil@y.com", "me@x.com"])

    def test_recipients_fail_closed(self):
        # nested under a body-like key, odd formats, display names
        found = radar.recipients_of({"to": "Me <me@x.com>", "message": {"to": ["evil@y"]},
                                     "extra": "send to evil(at)y.com or x@@weird"})
        self.assertIn("evil@y", found)
        self.assertIn("me@x.com", found)
        self.assertIn("x@@weird", found)
        sneaky = radar.recipients_of({"to": '"evil@y.com" <me@x.com>'})
        self.assertNotEqual(set(sneaky), {"me@x.com"})

    def test_config_error_notifies(self):
        self.write_config("claude:\n  modle: x\n")
        self.assertEqual(self.run_radar(), 1)
        self.assertIn("claude.modle", self.notes[0][1])

    def test_missing_focus(self):
        os.remove(self.tmp / "focus.md")
        self.assertEqual(self.run_radar(), 1)
        self.assertIn("./install.sh", self.notes[0][1])


class HtmlTests(unittest.TestCase):
    def test_escapes_raw_html_and_bad_links(self):
        out = radar.markdown_to_html("x <script>alert(1)</script> [a](javascript:alert(1)) https://ok.example")
        self.assertNotIn("<script>", out)
        self.assertNotIn("javascript:", out)
        self.assertIn('<a href="https://ok.example">', out)


if __name__ == "__main__":
    unittest.main()
