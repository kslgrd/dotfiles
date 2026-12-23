#!/usr/bin/env python3
"""Tests for `bot update`. Real Git repositories in a temporary home; no timer and no notification.

    python3 tests/test_bot_update.py
"""
import datetime
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class UpdateTest(unittest.TestCase):
    def setUp(self):
        self.home = os.path.realpath(tempfile.mkdtemp(prefix="bot-update-"))
        self.addCleanup(shutil.rmtree, self.home)
        self.vault = os.path.join(self.home, "Vault")
        os.makedirs(self.vault)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("BOT_", "GIT_"))}
        self.env.update(HOME=self.home, BOT_WORK_VAULT=self.vault, BOT_MACHINE="Box", BOT_NOTIFY="0",
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
                        GIT_CONFIG_GLOBAL=os.devnull)
        self.origin = os.path.join(self.home, "origin")
        self.here = os.path.join(self.home, "dots")
        os.makedirs(os.path.join(self.origin, "bin"))
        shutil.copy(os.path.join(ROOT, "bin", "bot-update"), os.path.join(self.origin, "bin"))
        self.write("bin/bot", "#!/bin/sh\nexit 0\n")
        self.write("install.sh", "#!/bin/sh\necho one > $HOME/installed\n")
        self.git(self.origin, "init", "-q", "-b", "main")
        self.commit()
        self.git(self.home, "clone", "-q", self.origin, self.here)

    def write(self, name, text, root=None):
        path = os.path.join(root or self.origin, name)
        with open(path, "w") as f:
            f.write(text)
        os.chmod(path, 0o755)

    def git(self, where, *a):
        return subprocess.run(["git"] + list(a), cwd=where, env=self.env, check=True, stdout=subprocess.PIPE,
                              universal_newlines=True).stdout.strip()

    def commit(self):
        self.git(self.origin, "add", "-A")
        self.git(self.origin, "commit", "-qm", "x")
        return self.git(self.origin, "rev-parse", "HEAD")

    def bot(self, *a):
        r = subprocess.run([os.path.join(self.here, "bin", "bot-update")] + list(a), env=self.env, timeout=30,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        return r.stdout

    def state(self):
        with open(os.path.join(self.home, ".local/state/bot/update/state.json")) as f:
            return json.load(f)["repos"]["~/dots"]

    def head(self):
        return self.git(self.here, "rev-parse", "HEAD")

    def installed(self):
        with open(os.path.join(self.home, "installed")) as f:
            return f.read().strip()

    def report(self, name, **repo):
        old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=repo.pop("days", 0), minutes=5)).isoformat()
        folder = os.path.join(self.vault, "_data", "updates")
        os.makedirs(folder, exist_ok=True)
        d = {"machine": name, "checked": old, "repos": {"~/r": dict({"since": old, "detail": ""}, **repo)}}
        with open(os.path.join(folder, name + ".md"), "w") as f:
            f.write("```json\n%s\n```\n" % json.dumps(d))

    def test_it_pulls_and_installs(self):
        self.write("install.sh", "#!/bin/sh\necho two > $HOME/installed\n")
        new = self.commit()
        self.bot()
        self.assertEqual((self.head(), self.installed(), self.state()["state"]), (new, "two", "ok"))
        self.assertEqual(self.bot("problems"), "")

    def test_a_local_edit_stops_it_and_survives(self):
        old = self.head()
        self.write("mine.txt", "keep me", self.here)
        self.write("other", "x")
        self.commit()
        self.bot()
        self.assertEqual((self.head(), self.state()["state"], self.state()["detail"]), (old, "edited", "mine.txt"))
        self.assertTrue(os.path.exists(os.path.join(self.here, "mine.txt")))
        self.assertEqual(self.bot("problems"), "", "work in progress is not a problem on the first day")

    def test_an_unpushed_commit_stops_it(self):
        self.write("mine.txt", "x", self.here)
        self.git(self.here, "add", "-A")
        self.git(self.here, "commit", "-qm", "mine")
        self.bot()
        self.assertEqual(self.state()["state"], "unpushed")

    def test_a_failed_install_goes_back_and_is_not_tried_again(self):
        old = self.head()
        self.write("install.sh", "#!/bin/sh\necho try >> $HOME/tries\necho no such tool\nexit 3\n")
        self.commit()
        self.bot()
        self.bot()
        self.assertEqual((self.head(), self.installed(), self.state()["state"]), (old, "one", "broken"))
        self.assertIn("no such tool", self.bot("problems"))
        with open(os.path.join(self.home, "tries")) as f:
            self.assertEqual(f.read(), "try\n")
        self.write("install.sh", "#!/bin/sh\necho fixed > $HOME/installed\n")
        self.commit()
        self.bot()
        self.assertEqual((self.installed(), self.state()["state"], self.bot("problems")), ("fixed", "ok", ""))

    def test_a_version_that_breaks_bot_goes_back(self):
        old = self.head()
        self.write("bin/bot", "#!/bin/sh\nexit 1\n")
        self.commit()
        self.bot()
        self.assertEqual((self.head(), self.state()["state"]), (old, "broken"))

    def test_offline_is_quiet_for_a_day(self):
        self.git(self.here, "remote", "set-url", "origin", os.path.join(self.home, "gone"))
        self.bot()
        self.assertEqual((self.state()["state"], self.bot("problems")), ("offline", ""))

    def test_another_machines_problem_shows_here(self):
        self.report("Far", state="broken", detail="bad\x1b[31mthing")
        self.report("Quiet", state="ok", days=5)
        out = self.bot("problems")
        self.assertIn("Far: ~/r broken: bad [31mthing", out)
        self.assertIn("Quiet has not checked for updates in 5 days", out)

    def test_the_note_changes_only_with_the_news(self):
        self.bot()
        note = os.path.join(self.vault, "_data", "updates", "Box.md")
        first = os.stat(note).st_mtime_ns
        self.bot()
        self.assertEqual(os.stat(note).st_mtime_ns, first)

    def test_a_waiting_step_is_reported(self):
        folder = os.path.join(self.home, ".local/state/bot/update/waiting")
        os.makedirs(folder)
        with open(os.path.join(folder, "nix"), "w") as f:
            f.write("run switch.sh")
        self.assertIn("waiting   nix  run switch.sh", self.bot())


if __name__ == "__main__":
    unittest.main()
