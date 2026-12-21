#!/usr/bin/env python3
"""Tests for `bot agents` and this machine's settings in ~/.config/bot.

    python3 tests/test_bot_agents.py
"""
import os
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOT = os.path.join(ROOT, "bin", "bot")
SHARED = os.path.join(ROOT, ".agents", "AGENTS.md")


class AgentsTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="bot-agents-")
        self.addCleanup(shutil.rmtree, self.home)
        self.config = os.path.join(self.home, ".config", "bot")
        self.built = os.path.join(self.home, ".agents", "AGENTS.md")
        self.claude = os.path.join(self.home, ".claude", "CLAUDE.md")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("BOT_")}
        self.env["HOME"] = self.home

    def bot(self, *args):
        return subprocess.run([BOT] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, env=self.env, timeout=30)

    def put(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def read(self, path):
        with open(path) as f:
            return f.read()

    def test_it_adds_this_machine_part(self):
        self.put(os.path.join(self.config, "AGENTS.md"),
                 "---\ntype: machine\n---\n\n# A title\n\nNotes go in the box.\n")
        r = self.bot("agents")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = self.read(self.built)
        self.assertIn(self.read(SHARED), text)
        self.assertIn("## This machine\n\nNotes go in the box.", text)
        self.assertNotIn("type: machine", text)
        self.assertNotIn("# A title", text)
        self.assertEqual(os.readlink(self.claude), self.built)
        self.assertEqual(os.readlink(os.path.join(self.home, ".copilot", "copilot-instructions.md")), self.built)
        self.assertEqual(os.stat(self.built).st_mode & 0o777, 0o644)

    def test_without_a_part_it_says_so(self):
        self.assertEqual(self.bot("agents").returncode, 0)
        self.assertIn("This machine has no part of its own", self.read(self.built))

    def test_it_replaces_a_link_and_not_its_target(self):
        target = os.path.join(self.home, "elsewhere.md")
        self.put(target, "keep me")
        os.makedirs(os.path.dirname(self.built))
        os.symlink(target, self.built)
        self.assertEqual(self.bot("agents").returncode, 0)
        self.assertFalse(os.path.islink(self.built))
        self.assertEqual(self.read(target), "keep me")

    def test_it_leaves_a_file_it_did_not_build(self):
        self.put(self.built, "written by hand")
        self.put(self.claude, "also by hand")
        self.assertEqual(self.bot("agents").returncode, 1)
        self.assertEqual(self.read(self.built), "written by hand")
        self.assertEqual(self.read(self.claude), "also by hand")

    def test_any_command_rebuilds_when_the_part_changes(self):
        part = os.path.join(self.config, "AGENTS.md")
        self.put(part, "Old place.\n")
        self.bot("agents")
        old = time.time() - 60
        os.utime(self.built, (old, old))
        self.put(part, "New place.\n")
        r = self.bot("help")
        self.assertIn("rebuilt", r.stderr)
        self.assertIn("New place.", self.read(self.built))
        self.assertNotIn("rebuilt", self.bot("help").stderr)

    def test_it_does_not_rebuild_another_checkout_file(self):
        self.bot("agents")
        text = self.read(self.built).replace(SHARED, "/another/checkout/.agents/AGENTS.md", 1)
        self.put(self.built, text)
        old = time.time() - 60
        os.utime(self.built, (old, old))
        self.put(os.path.join(self.config, "AGENTS.md"), "Changed.\n")
        self.bot("help")
        self.assertEqual(self.read(self.built), text)

    def test_the_settings_file_sets_the_work_vault(self):
        vault = os.path.join(self.home, "notes")
        self.put(os.path.join(vault, "Work", "Do it.md"), "---\ntype: work\nstatus: next\npriority: 1\n---\n")
        self.put(os.path.join(self.config, "env"), "BOT_WORK_VAULT=%s\n" % vault)
        r = self.bot("work")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Do it", r.stdout)

    def test_work_without_a_vault_says_what_to_set(self):
        r = self.bot("work")
        self.assertEqual(r.returncode, 2)
        self.assertIn("BOT_WORK_VAULT", r.stderr)

    def test_the_shared_file_names_no_private_place(self):
        text = self.read(SHARED).lower()
        for word in ("vault", "obsidian", "~/", "/users/", "/home/"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
