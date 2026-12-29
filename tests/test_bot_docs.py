#!/usr/bin/env python3
"""Tests for `bot docs`, and a check that bin/README.md names every command.

    python3 tests/test_bot_docs.py
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOT = os.path.join(ROOT, "bin", "bot")


class DocsTest(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix="bot-docs-")
        self.addCleanup(shutil.rmtree, self.repo)
        subprocess.run(["git", "init", "-q", self.repo], check=True)

    def put(self, path, text="", run=False):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(text)
        if run:
            os.chmod(full, 0o755)

    def check(self):
        r = subprocess.run([BOT, "docs", "check", self.repo, "--json"], env=dict(os.environ, BOT_CONFIG="/nonexistent"), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertIn(r.returncode, (0, 1), r.stderr)
        got = {(x["kind"], x["name"]) for x in json.loads(r.stdout)["found"]}
        self.assertEqual(r.returncode, 1 if got else 0)
        return got

    def test_a_true_repository_passes(self):
        self.put("bin/tool", run=True)
        self.put("docs/a b.md", "[up](../README.md#top)")
        self.put(".agents/skills/cook/SKILL.md")
        self.put("README.md", "Run `bin/tool`. See [it](docs/a%20b.md), [web](https://x.y/z) and the `cook` skill.")
        self.assertEqual(self.check(), set())

    def test_broken_link_and_missing_path(self):
        self.put("bin/tool", run=True)
        self.put("README.md", "`tool` [x](gone.md) `bin/old` `bin/old:12` `and/or` `bin/<name>`")
        self.assertEqual(self.check(), {("broken link", "gone.md"), ("missing path", "bin/old")})

    def test_what_no_document_names(self):
        self.put("bin/tool", run=True)
        self.put("bin/tool-two", run=True)
        self.put("bin/data.txt")
        self.put(".agents/skills/cook/SKILL.md", "This is `cook`.")
        self.put("README.md", "`tool-two`. A cook makes food.")
        self.assertEqual(self.check(), {("not documented", "tool"), ("not documented", "cook")})

    def test_examples_records_and_built_files_do_not_count(self):
        self.put("bin/keep")
        self.put(".gitignore", "bin/built\n")
        self.put("docs/adr/1.md", "[x](gone.md) `bin/old`")
        self.put("docs/plans/1.md", "`bin/new`")
        self.put("docs/guide.md", "Put it in a file, e.g. `bin/yours`.")
        self.put("README.md", "`bin/built`\n```\n[x](gone.md)\n```\n`[x](gone.md)`")
        self.assertEqual(self.check(), set())

    def test_a_submodule_path_does_not_hide_ignored_paths(self):
        git = lambda *a, cwd=self.repo: subprocess.run(
            ["git", "-C", cwd, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "protocol.file.allow=always"] + list(a),
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        sub = tempfile.mkdtemp(prefix="bot-docs-sub-")
        self.addCleanup(shutil.rmtree, sub)
        git("init", "-q", sub, cwd=sub)
        self.put("x", "")
        git("commit", "-q", "--allow-empty", "-m", "s", cwd=sub)
        self.put(".gitignore", "zbuilt/out\n")
        self.put("zbuilt/keep")
        self.put("README.md", "`zbuilt/out` `deps/ext/docs`")
        git("submodule", "add", "-q", sub, "deps/ext")
        self.assertEqual(self.check(), {("missing path", "deps/ext/docs")})

    def test_changed_reports_the_branch_faults_only(self):
        git = lambda *a: subprocess.run(["git", "-C", self.repo, "-c", "user.name=t", "-c", "user.email=t@t"] + list(a),
                                        check=True, stdout=subprocess.PIPE)
        self.put("old.md", "[x](gone.md)")
        self.put("target.md")
        self.put("other.md", "[t](target.md)")
        git("add", "-A")
        git("commit", "-qm", "base")
        git("branch", "-M", "main")
        git("checkout", "-qb", "work")
        git("mv", "target.md", "moved.md")
        self.put("new.md", "[y](nope.md)")
        git("add", "-A")
        git("commit", "-qm", "work")
        r = subprocess.run([BOT, "docs", "check", self.repo, "--changed", "main", "--json"], stdout=subprocess.PIPE,
                           universal_newlines=True)
        got = {(x["file"], x["name"]) for x in json.loads(r.stdout)["found"]}
        self.assertEqual(got, {("other.md", "target.md"), ("new.md", "nope.md")})
        self.assertEqual(r.returncode, 1)

    def test_this_repository(self):
        r = subprocess.run([BOT, "docs", "check", ROOT], stdout=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_the_readme_and_help_name_every_command(self):
        with open(os.path.join(ROOT, "bin", "README.md")) as f:
            readme = f.read()
        with open(BOT) as f:
            subs = re.findall(r"(?m)^    ([a-z]+)\)", f.read())
        self.assertIn("job", subs)
        usage = subprocess.run([BOT, "help"], stdout=subprocess.PIPE, universal_newlines=True).stdout
        for s in subs:
            self.assertIn("### `bot %s" % s, readme)
            self.assertIn("bot %s" % s, usage)
        with open(os.path.join(ROOT, "bin", "bot-job")) as f:
            for s in re.findall(r'add\("([a-z]+)", cmd_', f.read()):
                self.assertRegex(readme, r"`%s\b" % s)


if __name__ == "__main__":
    unittest.main()
