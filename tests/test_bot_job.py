#!/usr/bin/env python3
"""Tests for `bot job`. They run the real command against a stand-in for Rex and gh.

    python3 tests/test_bot_job.py

Python 3.9 and the standard library only. Nothing outside a temporary folder changes.
"""
import datetime
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOT = os.path.join(ROOT, "bin", "bot")

FAKE_REX = r'''#!%s
import json, os, subprocess, sys
root = os.environ["FAKE_REX"]
args = sys.argv[1:]
def path(b): return os.path.join(root, b.replace("block:", "") + ".json")
if os.path.exists(os.path.join(root, "down")):
    sys.exit("Error: connection refused")
if args[:2] == ["window", "new"]:
    if os.path.exists(os.path.join(root, "refuse")):
        sys.exit("Error: refused")
    name, command = args[2], args[args.index("--") + 1:]
    json.dump({"records": [], "command": command, "args": args}, open(path(name), "w"))
    if name == "job-watcher":
        log = open(os.path.join(root, "watcher.log"), "a")
        p = subprocess.Popen(command, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
        open(os.path.join(root, "pids"), "a").write("%%d\n" %% p.pid)
    print(json.dumps({"block_ids": ["block:" + name]}))
elif args[:2] == ["block", "call"]:
    b = args[args.index("-b") + 1]
    if not os.path.exists(path(b)):
        print("Error: block target \"%%s\" not found" %% b, file=sys.stderr); sys.exit(3)
    d = json.load(open(path(b)))
    print(json.dumps(d if args[-1] == "program_status" else d.get("process", {"last_exit": None, "child": {"pid": 7}})))
elif args[:2] == ["block", "close"]:
    os.remove(path(args[-1]))
elif args[0] in ("send", "send-key"):
    open(os.path.join(root, "sent"), "a").write(json.dumps(args) + "\n")
elif args[0] == "capture":
    print("the screen")
elif args[0] == "ls":
    print(json.dumps({"sessions": [{"session_id": "session:1", "label": "test"}]}))
else:
    sys.exit("Error: unexpected " + " ".join(args))
''' % sys.executable

FAKE_GH = r'''#!%s
import json, os, sys
if sys.argv[1:3] == ["pr", "create"]:
    json.dump(sys.argv[1:], open(os.path.join(os.environ["FAKE_REX"], "gh-create.json"), "w"))
    sys.exit(print("https://github.com/o/r/pull/9"))
f = os.path.join(os.environ["FAKE_REX"], "pr")
if not os.path.exists(f): sys.exit("no pull requests found")
print(open(f).read())
''' % sys.executable


FAKE_AZ = r'''#!%s
import json, os, sys
root = os.environ["FAKE_REX"]
if sys.argv[1:4] == ["repos", "pr", "create"]:
    json.dump(sys.argv[1:], open(os.path.join(root, "az-create.json"), "w"))
    sys.exit(print(json.dumps({"pullRequestId": 7})))
if sys.argv[1:4] == ["repos", "pr", "list"]:
    f = os.path.join(root, "az-prs")
    sys.exit(print(open(f).read() if os.path.exists(f) else "[]"))
sys.exit("unexpected: %%s" %% sys.argv[1:])
''' % sys.executable


def stamp(seconds_ago=0):
    t = datetime.datetime.now().astimezone() - datetime.timedelta(seconds=seconds_ago)
    return t.isoformat()


class JobTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="bot-job-"))
        self.fake = os.path.join(self.tmp, "fake")
        self.state = os.path.join(self.tmp, "state")
        bin_ = os.path.join(self.tmp, "bin")
        for d in (self.fake, bin_):
            os.makedirs(d)
        for name, text in (("rex", FAKE_REX), ("gh", FAKE_GH), ("az", FAKE_AZ)):
            p = os.path.join(bin_, name)
            with open(p, "w") as f:
                f.write(text)
            os.chmod(p, 0o755)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("BOT_", "REX_", "GIT_"))}
        self.env.update(BOT_CONFIG=os.path.join(self.tmp, "no-config"), PATH=bin_ + os.pathsep + os.environ["PATH"], FAKE_REX=self.fake,
                        BOT_JOB_STATE=self.state, BOT_JOB_POLL="0.1", BOT_JOB_SETTLE="0.2",
                        BOT_JOB_PR_POLL="0.2", BOT_JOB_WAIT="600")
        self.origin = os.path.join(self.tmp, "origin.git")
        self.repo = os.path.join(self.tmp, "repo")
        self.git(None, "init", "-q", "--bare", self.origin)
        self.git(None, "init", "-q", self.repo)
        self.git(self.repo, "remote", "add", "origin", self.origin)
        self.commit(self.repo, "first")
        self.brief = os.path.join(self.tmp, "brief.md")
        with open(self.brief, "w") as f:
            f.write("# Goal\n\nFix 'it' with $HOME and `ticks`.\n")

    def tearDown(self):
        pids = os.path.join(self.fake, "pids")
        if os.path.exists(pids):
            for pid in open(pids).read().split():
                try:
                    os.kill(int(pid), signal.SIGTERM)
                except ProcessLookupError:
                    pass
        time.sleep(0.15)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, repo, *args):
        ident = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        where = ["-C", repo] if repo else []
        return subprocess.run(["git"] + ident + where + list(args), check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True).stdout.strip()

    def commit(self, repo, text):
        with open(os.path.join(repo, "file"), "a") as f:
            f.write(text + "\n")
        self.git(repo, "add", "file")
        self.git(repo, "commit", "-qm", text)

    def bot(self, *args, **kw):
        ok = kw.pop("ok", True)
        env = dict(self.env, **kw.pop("env", {}))
        r = subprocess.run([BOT, "job"] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True, env=env, timeout=30, **kw)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout + r.stderr

    def start(self, name="one", *extra, **kw):
        return self.bot("start", name, "--as", "developer", "--brief", self.brief, "--dir", self.repo,
                        "--session", "test", *extra, **kw)

    def job(self, name="one"):
        with open(os.path.join(self.state, "jobs", name, "job.json")) as f:
            return json.load(f)

    def pane(self, state=None, name="one", ago=5, **more):
        """Say what the pane of a job reports. The status is old enough to count."""
        path = os.path.join(self.fake, name + ".json")
        with open(path) as f:
            d = json.load(f)
        d["records"] = [dict(state=state, updated_at=stamp(ago), **more)] if state else []
        with open(path + ".t", "w") as f:
            json.dump(d, f)
        os.replace(path + ".t", path)

    def pr(self, state="OPEN", head="abc", checks=()):
        with open(os.path.join(self.fake, "pr.t"), "w") as f:
            json.dump({"url": "https://example.com/pull/1", "state": state, "headRefOid": head,
                       "statusCheckRollup": list(checks)}, f)
        os.replace(os.path.join(self.fake, "pr.t"), os.path.join(self.fake, "pr"))

    def mail(self):
        return json.loads(self.bot("inbox", "--json"))

    def wait(self, count, seconds=6):
        end = time.time() + seconds
        while time.time() < end:
            m = self.mail()
            if len(m) >= count:
                break
            time.sleep(0.1)
        self.assertEqual(len(m), count, m)
        return m

    def quiet(self, count, seconds=1.2):
        """Nothing more arrives during many polls."""
        time.sleep(seconds)
        m = self.mail()
        self.assertEqual(len(m), count, m)

    def sent(self):
        p = os.path.join(self.fake, "sent")
        return [json.loads(x) for x in open(p)] if os.path.exists(p) else []

    # --- the failures that made Keith carry the messages himself ---

    def test_two_reports_at_once_both_arrive(self):
        self.start("one")
        self.start("two")
        self.bot("report", "review", "one is ready", "--docs", "none", env={"BOT_JOB": "one"})
        self.bot("report", "blocked", "two needs an answer", env={"BOT_JOB": "two"})
        self.assertEqual({(m["job"], m["kind"]) for m in self.mail()}, {("one", "review"), ("two", "blocked")})

    def test_a_report_with_no_watcher_or_listener_still_waits(self):
        self.start()
        self.stop_watcher()
        self.bot("report", "done", "finished", env={"BOT_JOB": "one"})
        out = self.bot("follow", "--once")
        self.assertIn("DONE one: finished", out)
        self.assertEqual(len(self.mail()), 1, "to print a message does not handle it")

    def test_a_finished_job_makes_no_more_noise(self):
        self.start()
        self.bot("report", "review", "ready", "--docs", "none", env={"BOT_JOB": "one"})
        self.pane("done")
        self.quiet(1)

    def test_a_merge_arrives_once(self):
        self.start()
        self.pr()
        time.sleep(0.5)
        self.assertEqual(self.mail(), [])
        self.pr("MERGED")
        self.assertEqual(self.wait(1)[0]["kind"], "merged")
        self.quiet(1)

    def test_failed_checks_arrive_once_for_each_push(self):
        self.start()
        bad = [{"name": "lint", "conclusion": "FAILURE"}, {"context": "ci", "state": "SUCCESS"}]
        self.pr(checks=bad)
        self.assertIn("lint", self.wait(1)[0]["text"])
        self.quiet(1)
        self.pr(head="def", checks=bad)
        self.wait(2)

    def test_an_open_dialog_arrives_with_its_text(self):
        self.start()
        self.pane("blocked", kind="permission", msg="approve Bash: rm x")
        m = self.wait(1)[0]
        self.assertEqual(m["kind"], "blocked")
        self.assertIn("approve Bash: rm x", m["text"])
        self.quiet(1)
        self.assertEqual(self.job()["needs"], "Keith")

    def test_stopped_without_a_report_arrives_once_for_each_stop(self):
        self.start()
        self.pane("done")
        self.assertEqual(self.wait(1)[0]["kind"], "stopped")
        self.quiet(1)
        self.bot("tell", "one", "go on")
        self.pane("done", ago=1)
        self.wait(2)

    def test_a_job_that_never_shows_work_arrives(self):
        self.env["BOT_JOB_SILENT"] = "0.5"
        self.start()
        self.assertEqual(self.wait(1)[0]["kind"], "silent")
        self.quiet(1)

    def test_a_closed_tab_arrives(self):
        self.start()
        os.remove(os.path.join(self.fake, "one.json"))
        self.assertEqual(self.wait(1)[0]["kind"], "gone")
        self.quiet(1)

    def test_a_program_that_ended_in_a_kept_tab_arrives(self):
        self.start()
        p = os.path.join(self.fake, "one.json")
        d = json.load(open(p))
        d["process"] = {"last_exit": {"exit_code": 1}, "child": None}
        json.dump(d, open(p, "w"))
        self.assertEqual(self.wait(1)[0]["kind"], "gone")

    def test_a_plain_shell_after_a_reboot_is_not_the_job(self):
        self.start()
        p = os.path.join(self.fake, "one.json")
        d = json.load(open(p))
        d["process"] = {"last_exit": None, "child": {"pid": 8}}
        json.dump(d, open(p, "w"))
        self.assertIn("has ended", self.bot("tell", "one", "rm -rf x", ok=False))
        self.assertEqual(self.sent(), [], "a shell would run the message")
        self.assertEqual(self.wait(1)[0]["kind"], "gone")
        self.assertIn("program ended", self.bot("status"))
        self.bot("finish", "one")
        self.assertFalse(os.path.exists(p), "finish closes the leftover tab")

    def test_an_unreachable_rex_is_not_a_closed_tab(self):
        self.start()
        open(os.path.join(self.fake, "down"), "w").close()
        self.quiet(0)
        os.remove(os.path.join(self.fake, "down"))
        self.pane("done")
        self.assertEqual(self.wait(1)[0]["kind"], "stopped")

    # --- the watcher ---

    def stop_watcher(self):
        for pid in open(os.path.join(self.fake, "pids")).read().split():
            try:
                os.kill(int(pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
        time.sleep(0.2)

    def test_the_watcher_comes_back_and_catches_up(self):
        self.start()
        self.stop_watcher()
        self.pane("blocked", kind="question", msg="answer: red or blue?")
        self.bot("status")
        self.assertIn("red or blue", self.wait(1)[0]["text"])

    def test_a_listener_restarts_the_watcher(self):
        self.start()
        self.stop_watcher()
        self.pane("done")
        self.assertIn("STOPPED one", self.bot("follow", "--once"))

    def test_an_idle_prompt_just_after_a_report_is_not_a_stop(self):
        self.start()
        self.bot("report", "working", "on it", env={"BOT_JOB": "one"})
        self.pane("idle", ago=0.5)
        self.quiet(0, seconds=1.5)

    def test_follow_once_prints_a_message_once(self):
        self.start()
        self.stop_watcher()
        self.bot("report", "done", "finished", env={"BOT_JOB": "one"})
        self.assertIn("DONE one", self.bot("follow", "--once"))
        proc = subprocess.Popen([BOT, "job", "follow", "--once"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                universal_newlines=True, env=self.env)
        time.sleep(1.5)
        self.assertIsNone(proc.poll(), "an unread message that was printed does not end it")
        self.bot("report", "failed", "oops", env={"BOT_JOB": "one"})
        out, _ = proc.communicate(timeout=10)
        self.assertIn("FAILED one", out)
        self.assertNotIn("DONE one", out)

    def test_many_starts_make_one_watcher(self):
        ps = [subprocess.Popen([BOT, "job", "start", "job-%d" % i, "--as", "developer", "--brief", self.brief,
                                "--dir", self.repo, "--session", "test"], env=self.env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for i in range(5)]
        for p in ps:
            out = p.communicate(timeout=30)[0].decode()
            self.assertEqual(p.returncode, 0, out)
        self.assertEqual(len(open(os.path.join(self.fake, "pids")).read().split()), 1)
        self.assertEqual(len(json.loads(self.bot("status", "--json"))["jobs"]), 5)

    def test_keith_hears_when_nobody_listens(self):
        self.start()
        self.bot("report", "done", "finished", env={"BOT_JOB": "one"})
        log = os.path.join(self.fake, "watcher.log")
        end = time.time() + 9
        while time.time() < end and "NOTIFY" not in open(log).read():
            time.sleep(0.2)
        self.assertEqual(open(log).read().count("NOTIFY one: finished"), 1)

    def test_many_reports_at_once_lose_nothing(self):
        self.start()
        ps = [subprocess.Popen([BOT, "job", "report", "done", "n%d" % i], env=dict(self.env, BOT_JOB="one"),
                               stdout=subprocess.DEVNULL) for i in range(12)]
        self.assertEqual([p.wait(timeout=30) for p in ps], [0] * 12)
        self.assertEqual({m["text"] for m in self.mail()}, {"n%d" % i for i in range(12)})

    def test_review_says_what_happened_to_the_docs(self):
        self.start()
        self.assertIn("--docs", self.bot("report", "review", "ready", env={"BOT_JOB": "one"}, ok=False))
        self.assertEqual(self.mail(), [])
        self.bot("report", "review", "ready", "--docs", "README.md: new flag", env={"BOT_JOB": "one"})
        self.assertIn("Docs: README.md: new flag", self.mail()[0]["text"])

    # --- start, tell, finish ---

    def test_start_gives_the_specialist_what_it_needs(self):
        self.start("one", "--model", "haiku")
        args = json.load(open(os.path.join(self.fake, "one.json")))["args"]
        self.assertIn("BOT_JOB=one", args)
        self.assertIn("haiku", args)
        self.assertIn("--focus=false", args)
        text = open(os.path.join(self.state, "jobs", "one", "brief.md")).read()
        self.assertIn("Fix 'it' with $HOME and `ticks`.", text)
        self.assertIn("skills/developer/SKILL.md", text)
        self.assertEqual(self.git(self.job()["cwd"], "branch", "--show-current"), "job/one")

    def test_copilot_runs_free_unless_the_machine_asks_for_the_sandbox(self):
        self.start("vm", "--harness", "copilot", env={"BOT_SANDBOX": "0"})
        command = json.load(open(os.path.join(self.fake, "vm.json")))["command"]
        self.assertIn("COPILOT_ALLOW_ALL=true", command)
        self.assertIn("--allow-all", command)
        self.assertNotIn("--sandbox", command)

    def test_copilot_starts_without_a_dialog(self):
        notes = os.path.join(self.tmp, "notes")
        self.start("cp", "--harness", "copilot", "--model", "gpt-5", env={"BOT_VAULTS": notes, "BOT_SANDBOX": "1"})
        command = json.load(open(os.path.join(self.fake, "cp.json")))["command"]
        self.assertIn("--sandbox", command)
        self.assertFalse([c for c in command if c.startswith("COPILOT_ALLOW_ALL")])
        written = [c.split("=", 1)[1] for c in command if c.startswith("BOT_WRITE_")]
        self.assertIn(os.path.realpath(os.path.join(self.repo, ".git")), written)
        self.assertEqual(command[command.index("-i") + 1].split()[0], "Read")
        self.assertIn(os.path.realpath(os.path.join(self.state, "jobs")), written)
        self.assertIn(ROOT, written)
        self.assertIn("gpt-5", command)
        self.assertIn(notes, written)

    def test_claude_jobs_get_the_same_sandbox_as_bot(self):
        self.start("cl", env={"BOT_SANDBOX": "1"})
        command = json.load(open(os.path.join(self.fake, "cl.json")))["command"]
        self.assertEqual(command[:2], ["claude", "--settings"])
        self.assertEqual(command[-2], "--")

    def test_a_failed_start_leaves_nothing(self):
        open(os.path.join(self.fake, "refuse"), "w").close()
        self.start(ok=False)
        self.assertEqual(self.git(self.repo, "branch", "--list", "job/*"), "")
        self.assertEqual(os.listdir(os.path.join(self.state, "jobs")), [])
        os.remove(os.path.join(self.fake, "refuse"))
        self.start()

    def test_start_refuses_a_name_in_use(self):
        self.start()
        self.assertIn("already exists", self.start(ok=False))
        self.assertTrue(os.path.isdir(self.job()["cwd"]), "the first job is untouched")

    def test_start_refuses_a_branch_from_another_machine(self):
        self.git(self.repo, "push", "-q", "origin", "HEAD:refs/heads/job/one")
        self.assertIn("another machine", self.start(ok=False).lower())

    def test_start_refuses_bad_input(self):
        self.assertIn("lower-case", self.bot("start", "../x", "--as", "developer", "--brief", self.brief, ok=False))
        self.assertIn("developer", self.bot("start", "x", "--as", "nobody", "--brief", self.brief, ok=False))

    def test_start_continues_an_existing_branch(self):
        self.git(self.repo, "push", "-q", "origin", "HEAD:refs/heads/feature")
        self.assertIn("--existing", self.start("one", "--branch", "feature", ok=False))
        self.assertIn("not on the remote", self.start("one", "--branch", "nope", "--existing", ok=False))
        self.assertIn("--branch", self.start("one", "--existing", ok=False))
        self.start("one", "--branch", "feature", "--existing")
        tree = self.job()["cwd"]
        self.assertEqual(self.git(tree, "branch", "--show-current"), "feature")
        self.assertEqual(self.git(tree, "rev-parse", "--abbrev-ref", "@{upstream}"), "origin/feature")
        self.assertEqual(self.job()["base"], self.git(tree, "rev-parse", "HEAD"))
        self.bot("finish", "one")
        self.assertFalse(os.path.exists(tree))

    def test_the_harness_follows_the_machine(self):
        self.start("one", env={"BOT_HARNESS": "copilot"})
        self.assertEqual(self.job()["harness"], "copilot")
        self.start("two", "--harness", "claude", env={"BOT_HARNESS": "copilot"})
        self.assertEqual(self.job("two")["harness"], "claude")

    def test_finish_runs_the_projects_down_first(self):
        if not shutil.which("just"):
            self.skipTest("just is not installed")
        with open(os.path.join(self.repo, "justfile"), "w") as f:
            f.write("down:\n    test -d \"$PWD\" && touch \"%s\"\n" % os.path.join(self.tmp, "down-ran"))
        self.git(self.repo, "add", "justfile")
        self.git(self.repo, "commit", "-qm", "commands")
        self.start()
        self.bot("finish", "one")
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "down-ran")))
        self.start("two")
        with open(os.path.join(self.job("two")["cwd"], "justfile"), "w") as f:
            f.write("down:\n    exit 1\n")
        self.git(self.job("two")["cwd"], "commit", "-qam", "break")
        self.git(self.job("two")["cwd"], "push", "-q", "origin", "job/two")
        self.git(self.repo, "fetch", "-q")
        self.assertIn("down", self.bot("finish", "two", ok=False))
        self.assertTrue(os.path.isdir(self.job("two")["cwd"]), "the worktree stays")

    def test_tell_types_a_short_message_and_files_a_long_one(self):
        self.start()
        self.bot("tell", "one", "use blue")
        self.assertEqual([x[-1] for x in self.sent()], ["use blue", "enter"])
        self.bot("tell", "one", "line\n" * 100)
        typed = self.sent()[2][-1]
        self.assertTrue(typed.startswith("Read ") and "\n" not in typed)
        self.assertIn("line\nline", open(typed.split()[1]).read())

    def test_tell_never_answers_a_dialog(self):
        self.start()
        self.pane("blocked", kind="permission", msg="approve Bash: rm x")
        self.assertIn("approve Bash", self.bot("tell", "one", "yes", ok=False))
        self.assertEqual(self.sent(), [])

    def test_finish_refuses_to_lose_work(self):
        self.start()
        tree = self.job()["cwd"]
        with open(os.path.join(tree, "new"), "w") as f:
            f.write("x")
        self.assertIn("not committed", self.bot("finish", "one", ok=False))
        self.git(tree, "add", "new")
        self.git(tree, "commit", "-qm", "work")
        self.assertIn("not pushed", self.bot("finish", "one", ok=False))
        self.assertTrue(os.path.exists(os.path.join(self.fake, "one.json")), "the tab stays open")
        self.git(tree, "push", "-q", "origin", "job/one")
        self.git(self.repo, "fetch", "-q")
        self.bot("finish", "one")
        self.assertFalse(os.path.exists(tree))
        self.assertIn("job/one", self.git(self.repo, "branch"), "a branch that has not merged stays")

    def test_finish_after_a_squash_merge_removes_the_branch(self):
        self.start()
        tree = self.job()["cwd"]
        self.commit(tree, "work")
        self.pr("MERGED", head=self.git(tree, "rev-parse", "HEAD"))
        self.wait(1)
        self.bot("finish", "one")
        self.assertEqual(self.git(self.repo, "branch", "--list", "job/one"), "")
        self.assertEqual(self.mail(), [], "a finished job leaves no unread message")

    def test_finish_keeps_commits_made_after_the_merge(self):
        self.start()
        tree = self.job()["cwd"]
        self.commit(tree, "work")
        self.pr("MERGED", head=self.git(tree, "rev-parse", "HEAD"))
        self.wait(1)
        self.commit(tree, "later")
        self.assertIn("not pushed", self.bot("finish", "one", ok=False))

    def test_a_folder_without_git(self):
        plain = os.path.join(self.tmp, "plain")
        os.makedirs(plain)
        self.bot("start", "one", "--as", "researcher", "--brief", self.brief, "--dir", plain, "--session", "test")
        self.bot("report", "done", "answer", env={"BOT_JOB": "one"})
        self.bot("finish", "one")
        self.assertTrue(os.path.isdir(plain))

    # --- the note ---

    def test_the_note_keeps_what_keith_wrote(self):
        notes = os.path.join(self.tmp, "vault")
        self.env["BOT_JOB_NOTES"] = notes
        self.start()
        path = os.path.join(notes, "one.md")
        text = open(path).read()
        self.assertIn('status: "working"', text)
        with open(path, "w") as f:
            f.write(text.replace("type: ", "score: 4\ntype: ", 1).replace("## Log", "Keith: a remark.\n\n## Log"))
        self.bot("report", "review", "ready", "--docs", "none", env={"BOT_JOB": "one"})
        text = open(path).read()
        for want in ("score: 4", "Keith: a remark.", 'status: "review"', "Review: ready"):
            self.assertIn(want, text)

    def test_the_work_item_is_the_brief_and_the_record(self):
        item = os.path.join(self.tmp, "vault", "Work", "Fix it.md")
        os.makedirs(os.path.dirname(item))
        with open(item, "w") as f:
            f.write("---\ntype: work\nstatus: next\nowner: Keith\n---\n\n# Fix it\n\nMake `it` work.\n")
        self.bot("start", "one", "--as", "developer", "--item", item, "--dir", self.repo, "--session", "test")
        brief = open(os.path.join(self.state, "jobs", "one", "brief.md")).read()
        self.assertIn("Make `it` work.", brief)
        self.assertIn(os.path.realpath(item), brief)
        text = open(item).read()
        for want in ('status: "active"', 'job_state: "working"', "owner: Keith", "Make `it` work.", "## Job log"):
            self.assertIn(want, text)
        with open(item, "a") as f:
            f.write("\n## Notes\n\nFound the cause.\n")
        self.bot("report", "blocked", "which one?", env={"BOT_JOB": "one"})
        text = open(item).read()
        for want in ('status: "blocked"', 'job_needs: "coordinator"', "Found the cause.", "Blocked: which one?"):
            self.assertIn(want, text)
        log, notes = text.index("## Job log"), text.index("## Notes")
        self.assertTrue(log < text.index("Blocked: which one?") < notes, text)

    def test_start_needs_an_item_or_a_brief(self):
        out = self.bot("start", "one", "--as", "developer", "--dir", self.repo, "--session", "test", ok=False)
        self.assertIn("--item", out)

    # --- delivery ---

    def azure(self):
        """Make `origin` look like Azure DevOps, while pushes still go to the local bare repo."""
        self.git(self.repo, "remote", "set-url", "origin", "https://dev.azure.com/acme/Big%20Project/_git/app")
        self.git(self.repo, "remote", "set-url", "--push", "origin", self.origin)

    def test_pr_opens_a_draft_on_azure_devops(self):
        self.start("one", "--branch", "kit/one")
        tree = self.job()["cwd"]
        self.commit(tree, "work")
        self.azure()
        url = self.bot("pr", "one", "--target", "next").strip()
        self.assertEqual(url, "https://dev.azure.com/acme/Big%20Project/_git/app/pullrequest/7")
        args = json.load(open(os.path.join(self.fake, "az-create.json")))
        for want in ("--draft", "next", "kit/one", "Big Project", "app", "https://dev.azure.com/acme"):
            self.assertIn(want, args)
        self.assertTrue(self.git(self.origin, "branch", "--list", "kit/one"))
        self.assertEqual(self.job()["pr"], url)

    def test_the_watcher_follows_an_azure_devops_merge(self):
        self.start()
        self.azure()
        with open(os.path.join(self.fake, "az-prs"), "w") as f:
            json.dump([{"pullRequestId": 7, "status": "completed", "lastMergeSourceCommit": {"commitId": "abc"}}], f)
        m = self.wait(1)[0]
        self.assertEqual(m["kind"], "merged")
        self.assertIn("/pullrequest/7", m["text"])

    def test_pr_opens_a_draft_on_github(self):
        self.start()
        self.commit(self.job()["cwd"], "work")
        self.git(self.repo, "remote", "set-url", "origin", "https://github.com/o/r.git")
        self.git(self.repo, "remote", "set-url", "--push", "origin", self.origin)
        self.assertEqual(self.bot("pr", env={"BOT_JOB": "one"}).strip(), "https://github.com/o/r/pull/9")
        self.assertIn("--draft", json.load(open(os.path.join(self.fake, "gh-create.json"))))

    def test_pr_refuses_work_that_is_not_committed(self):
        self.start()
        with open(os.path.join(self.job()["cwd"], "loose.txt"), "w") as f:
            f.write("x")
        self.assertIn("not committed", self.bot("pr", "one", ok=False))


if __name__ == "__main__":
    unittest.main()
