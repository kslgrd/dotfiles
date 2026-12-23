#!/usr/bin/env python3
"""Tests for `bot run`. A fake `just` records its arguments, so just need not be installed.

    python3 tests/test_bot_run.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(ROOT, "bin", "bot-run")
FAKE_JUST = '#!/bin/sh\nprintf "%s\\n" "$@" > "$FAKE_JUST_LOG"\n'


class RunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="bot-run-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.repo = os.path.join(self.tmp, "repo")
        self.config = os.path.join(self.tmp, "config")
        self.bin = os.path.join(self.tmp, "bin")
        self.log = os.path.join(self.tmp, "just.log")
        for d in (self.repo, self.config, self.bin):
            os.makedirs(d)
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        subprocess.run(["git", "-C", self.repo, "remote", "add", "origin", "git@host.example:team/app.git"],
                       check=True)

    def put(self, path, text=""):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def project(self, name, pattern, justfile=".justfile"):
        folder = os.path.join(self.config, "projects", name)
        self.put(os.path.join(folder, "origin"), "# comment\n%s\n" % pattern)
        self.put(os.path.join(folder, justfile))
        return os.path.join(folder, justfile)

    def run_bot(self, *args, just=True, cwd=None):
        if just:
            fake = os.path.join(self.bin, "just")
            self.put(fake, FAKE_JUST)
            os.chmod(fake, 0o755)
        git = os.path.join(self.bin, "git")
        if not os.path.exists(git):
            os.symlink(shutil.which("git"), git)
        env = dict(os.environ, PATH=self.bin, BOT_CONFIG=self.config, FAKE_JUST_LOG=self.log)
        return subprocess.run([sys.executable, RUN] + list(args), cwd=cwd or self.repo, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)

    def called(self):
        with open(self.log) as f:
            return f.read().split("\n")[:-1]

    def test_the_worktree_justfile_runs_with_the_worktree_as_working_directory(self):
        self.put(os.path.join(self.repo, "justfile"))
        sub = os.path.join(self.repo, "deep")
        os.makedirs(sub)
        r = self.run_bot("check", "a b", cwd=sub)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.called(), ["--justfile", os.path.join(self.repo, "justfile"),
                                         "--working-directory", self.repo, "check", "a b"])

    def test_no_name_lists_the_commands(self):
        self.put(os.path.join(self.repo, ".justfile"))
        self.assertEqual(self.run_bot().returncode, 0)
        self.assertEqual(self.called()[-1], "--list")

    def test_the_repository_justfile_wins_over_a_project_folder(self):
        self.put(os.path.join(self.repo, "justfile"))
        self.project("app", "*team/app*")
        self.run_bot("x")
        self.assertEqual(self.called()[1], os.path.join(self.repo, "justfile"))

    def test_a_project_folder_matches_the_origin_pattern(self):
        self.project("other", "*nothing*")
        want = self.project("app", "*team/app*")
        r = self.run_bot("x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.called()[:4], ["--justfile", want, "--working-directory", self.repo])

    def test_no_commands(self):
        self.project("other", "*nothing*")
        r = self.run_bot("x")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no commands", r.stderr)
        self.assertIn("justfile", r.stderr)
        self.assertFalse(os.path.exists(self.log))

    def test_missing_just(self):
        self.put(os.path.join(self.repo, "justfile"))
        r = self.run_bot("x", just=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("just is not installed", r.stderr)

    def test_outside_a_worktree(self):
        r = self.run_bot("x", cwd=self.tmp)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not in a Git worktree", r.stderr)


if __name__ == "__main__":
    unittest.main()
