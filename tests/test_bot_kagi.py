#!/usr/bin/env python3
"""Tests for `bot kagi`. A local fake Kagi API answers, so no key or network is needed.

    python3 tests/test_bot_kagi.py
"""
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KAGI = os.path.join(ROOT, "bin", "bot-kagi")


class FakeKagi(http.server.BaseHTTPRequestHandler):
    calls = []
    replies = {}

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeKagi.calls.append((self.path, self.headers.get("Authorization"), body))
        code, doc = FakeKagi.replies[self.path]
        data = json.dumps(doc).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class KagiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.HTTPServer(("127.0.0.1", 0), FakeKagi)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        FakeKagi.calls = []
        FakeKagi.replies = {}
        self.tmp = tempfile.mkdtemp(prefix="bot-kagi-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        self.dir = os.path.join(self.tmp, "Sources")
        os.makedirs(self.home)

    def put_key(self, text="secret-key\n", mode=0o600):
        path = os.path.join(self.home, ".config", "kagi", "key")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        os.chmod(path, mode)

    def run_kagi(self, *args, env_key=None):
        env = {"PATH": os.environ["PATH"], "HOME": self.home,
               "KAGI_API_URL": "http://127.0.0.1:%d/api/v1" % self.server.server_port}
        if env_key:
            env["KAGI_API_KEY"] = env_key
        return subprocess.run([sys.executable, KAGI] + list(args), env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)

    def test_no_key_fails_and_says_where(self):
        r = self.run_kagi("search", "anything")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(".config/kagi/key", r.stderr)
        self.assertEqual(FakeKagi.calls, [])

    def test_search_prints_numbered_results_with_bearer_key(self):
        self.put_key()
        FakeKagi.replies["/api/v1/search"] = (200, {"meta": {}, "data": {"search": [
            {"url": "https://a.example/x", "title": "First", "snippet": "One  two\nthree",
             "time": "2026-11-29T03:54:26Z"},
            {"url": "https://b.example/y", "title": "Second", "snippet": "<strong>Bold</strong> &quot;quoted&quot;"},
            {"url": "https://c.example/z", "title": "Third"}]}})
        r = self.run_kagi("search", "partitioned", "index", "--limit", "2")
        self.assertEqual(r.returncode, 0, r.stderr)
        path, auth, body = FakeKagi.calls[0]
        self.assertEqual(auth, "Bearer secret-key")
        self.assertEqual(body, {"query": "partitioned index"})
        self.assertIn("1. First\n   https://a.example/x\n   2026-11-29\n   One two three", r.stdout)
        self.assertIn("2. Second", r.stdout)
        self.assertIn('   Bold "quoted"', r.stdout)
        self.assertNotIn("Third", r.stdout)

    def test_env_key_wins_and_json_output(self):
        FakeKagi.replies["/api/v1/search"] = (200, {"data": {"search": [{"url": "u", "title": "t"}]}})
        r = self.run_kagi("search", "q", "--json", env_key="from-env")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(FakeKagi.calls[0][1], "Bearer from-env")
        self.assertEqual(json.loads(r.stdout), [{"url": "u", "title": "t"}])

    def test_kagi_error_exits_non_zero_with_its_message(self):
        self.put_key()
        FakeKagi.replies["/api/v1/search"] = (402, {"meta": {}, "data": None, "error": [
            {"code": "billing.insufficient_credit", "message": "Add credit", "url": "x"}]})
        r = self.run_kagi("search", "q")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("402", r.stderr)
        self.assertIn("billing.insufficient_credit: Add credit", r.stderr)

    def test_readable_key_warns(self):
        self.put_key(mode=0o644)
        FakeKagi.replies["/api/v1/search"] = (200, {"data": {"search": []}})
        r = self.run_kagi("search", "q")
        self.assertEqual(r.returncode, 0)
        self.assertIn("chmod 600", r.stderr)

    def test_fetch_saves_note_and_prints_outline(self):
        self.put_key()
        FakeKagi.replies["/api/v1/extract"] = (200, {"data": [{"url": "https://a.example/doc",
            "markdown": "# Locks: on / parents\n\nText.\n\n```\n# not a heading\n```\n\n## Detail\n"}]})
        r = self.run_kagi("fetch", "https://a.example/doc", self.dir, "--session", "s1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(FakeKagi.calls[0][2], {"pages": [{"url": "https://a.example/doc"}]})
        names = os.listdir(self.dir)
        self.assertEqual(len(names), 1)
        self.assertRegex(names[0], r"^Locks on parents [0-9a-f]{8}\.md$")
        with open(os.path.join(self.dir, names[0])) as f:
            text = f.read()
        self.assertTrue(text.startswith('---\ntype: source\nurl: "https://a.example/doc"\n'
                                        'title: "Locks: on / parents"\nread: '))
        self.assertIn('session: "s1"\n---\n\n# Locks', text)
        lines = text.splitlines()
        heading = lines.index("## Detail") + 1
        self.assertIn("%6d  ## Detail" % heading, r.stdout)
        self.assertNotIn("not a heading", r.stdout)

    def test_fetch_twice_does_not_fetch_or_overwrite(self):
        self.put_key()
        FakeKagi.replies["/api/v1/extract"] = (200, {"data": [{"url": "u", "markdown": "# T\n\nv1\n"}]})
        self.run_kagi("fetch", "https://a.example/doc", self.dir)
        FakeKagi.replies["/api/v1/extract"] = (200, {"data": [{"url": "u", "markdown": "# T\n\nv2\n"}]})
        r = self.run_kagi("fetch", "https://a.example/doc", self.dir)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Already saved.", r.stdout)
        self.assertEqual(len(FakeKagi.calls), 1)
        (name,) = os.listdir(self.dir)
        with open(os.path.join(self.dir, name)) as f:
            self.assertIn("v1", f.read())

    def test_fetch_failure_exits_non_zero(self):
        self.put_key()
        FakeKagi.replies["/api/v1/extract"] = (200, {"data": [{"url": "u", "error": "blocked by robots"}]})
        r = self.run_kagi("fetch", "https://a.example/doc", self.dir)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("blocked by robots", r.stderr)
        self.assertFalse(os.path.exists(self.dir))

    def test_fetch_without_heading_uses_url_for_title(self):
        self.put_key()
        FakeKagi.replies["/api/v1/extract"] = (200, {"data": [{"url": "u", "markdown": "plain text"}]})
        r = self.run_kagi("fetch", "https://a.example/some/page", self.dir)
        self.assertEqual(r.returncode, 0, r.stderr)
        (name,) = os.listdir(self.dir)
        self.assertRegex(name, r"^a\.example some page [0-9a-f]{8}\.md$")

    def fetch_note(self, markdown, *extra, url="https://a.example/doc"):
        self.put_key()
        FakeKagi.replies["/api/v1/extract"] = (200, {"data": [{"url": url, "markdown": markdown}]})
        r = self.run_kagi("fetch", url, self.dir, *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        (name,) = os.listdir(self.dir)
        with open(os.path.join(self.dir, name)) as f:
            return name, f.read()

    def test_title_option_wins(self):
        name, text = self.fetch_note("# Page heading\n", "--title", "Run DeepSeek on US servers")
        self.assertRegex(name, r"^Run DeepSeek on US servers [0-9a-f]{8}\.md$")
        self.assertIn('title: "Run DeepSeek on US servers"', text)

    def test_title_skips_lower_headings(self):
        name, _ = self.fetch_note("###\n\n### Is it US hosted?\n\n## Real section\n")
        self.assertRegex(name, r"^Real section [0-9a-f]{8}\.md$")
        shutil.rmtree(self.dir)
        name, _ = self.fetch_note("### Only an FAQ entry\n", url="https://a.example/blog/post")
        self.assertRegex(name, r"^a\.example blog post [0-9a-f]{8}\.md$")

    def test_long_json_line_is_left_out(self):
        blob = json.dumps({"page": {"path": "x" * 300}})
        short = '{"a": 1}'
        _, text = self.fetch_note("# T\n\nText.\n\n%s\n%s\n" % (blob, short))
        self.assertNotIn(blob, text)
        self.assertIn(short, text)
        self.assertIn("Text.", text)

    def test_long_json_line_with_markdown_escapes_is_left_out(self):
        escaped = r'{"page":{"buildId":"dpl\_E38Z","dynamics":\[\],"title":"%s"}}' % ("x" * 300)
        _, text = self.fetch_note("# T\n\nText.\n\n%s\n" % escaped)
        self.assertNotIn("dpl", text)
        self.assertIn("Text.", text)

    def test_prose_wraps_and_markdown_structure_stays(self):
        para = " ".join(["word"] * 60)
        item = "- " + " ".join(["item"] * 40)
        quote = "> " + " ".join(["said"] * 40)
        url = "https://example.com/" + "p" * 150
        code = "```\n" + "x = " + "1 + " * 40 + "1\n```"
        table = "| a | " + "b" * 150 + " |"
        _, text = self.fetch_note("# T\n\n%s\n\n%s\n\n%s\n\nSee %s now.\n\n%s\n\n%s\n"
                                  % (para, item, quote, url, code, table))
        body = text.split("---\n\n", 1)[1]
        lines = body.splitlines()
        for line in lines:
            if not (line.startswith(("|", "x = ")) or url in line):
                self.assertLessEqual(len(line), 100, line)
        self.assertEqual(" ".join(l for l in lines if l.startswith("word")), para)
        self.assertTrue(any(l.startswith("  item") for l in lines))
        self.assertTrue(all(l.startswith("> ") for l in lines if "said" in l))
        self.assertTrue(any(url in l for l in lines))
        self.assertIn(code, body)
        self.assertIn(table, body)


if __name__ == "__main__":
    unittest.main()
