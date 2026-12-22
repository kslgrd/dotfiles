"""Tests for bin/bot-agent: how `bot` starts an agent, in the sandbox or not."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "bin", "bot-agent")
BOT = os.path.join(ROOT, "bin", "bot")

# Prints its own name, its arguments and the variables bot sets, instead of starting a harness.
FAKE = r'''#!%s
import json, os, sys
keep = {k: v for k, v in os.environ.items() if k.startswith(("BOT_WRITE_", "GIT_CONFIG", "COPILOT_"))}
print(json.dumps({"argv": [os.path.basename(sys.argv[0])] + sys.argv[1:], "env": keep, "cwd": os.getcwd()}))
''' % sys.executable


class AgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="bot-agent-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        for name in ("claude", "copilot"):
            path = os.path.join(self.bin, name)
            with open(path, "w") as f:
                f.write(FAKE)
            os.chmod(path, 0o755)
        self.config = os.path.join(self.tmp, "config")
        os.makedirs(self.config)
        self.home = os.path.join(self.tmp, "home")
        self.vault = os.path.join(self.tmp, "vault")
        os.makedirs(self.home)
        os.makedirs(self.vault)
        open(os.path.join(self.config, "env"), "w").close()
        agents = os.path.join(self.tmp, "fakehome", ".agents")
        os.makedirs(agents)
        open(os.path.join(agents, "AGENTS.md"), "w").close()
        self.env = dict(os.environ, PATH=self.bin + os.pathsep + "/usr/bin:/bin", HOME=os.path.join(self.tmp, "fakehome"),
                        BOT_CONFIG=self.config, BOT_STATE=os.path.join(self.tmp, "state"), BOT_HOME=self.home,
                        BOT_VAULTS=self.vault, BOT_SANDBOX="1")
        for k in ("BOT_HARNESS", "REX_BLOCK", "REX_SESSION"):
            self.env.pop(k, None)

    def run_agent(self, *args, ok=True, **env):
        r = subprocess.run([AGENT] + list(args), env=dict(self.env, **env), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, universal_newlines=True, timeout=30)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def started(self, *args, **env):
        return json.loads(self.run_agent(*args, **env).stdout)

    def test_claude_starts_in_home_with_the_sandbox(self):
        s = self.started()
        self.assertEqual(s["cwd"], self.home)
        self.assertEqual(s["argv"][:2], ["claude", "--settings"])
        with open(s["argv"][2]) as f:
            settings = json.load(f)
        box = settings["sandbox"]
        self.assertTrue(box["enabled"] and box["autoAllowBashIfSandboxed"] and box["failIfUnavailable"])
        self.assertFalse(box["allowUnsandboxedCommands"])
        self.assertIn("git push *", box["excludedCommands"])
        self.assertIn("Bash(git push *)", settings["permissions"]["allow"])
        self.assertIn("//" + self.vault.lstrip("/"), box["filesystem"]["allowWrite"])
        self.assertIn("//" + ROOT.lstrip("/"), box["filesystem"]["allowWrite"])
        self.assertIn("~/.ssh", box["filesystem"]["denyRead"])
        self.assertIn("Read(~/.ssh/**)", settings["permissions"]["deny"])
        self.assertTrue(any(p.endswith("rex/server.sock") for p in box["network"]["allowUnixSockets"]))

    def test_without_the_sandbox_it_has_every_permission(self):
        s = self.started(BOT_SANDBOX="0")
        self.assertEqual(s["argv"], ["claude", "--permission-mode", "bypassPermissions"])
        s = self.started("--harness", "copilot", BOT_SANDBOX="0")
        self.assertEqual(s["argv"], ["copilot", "--allow-all"])
        self.assertEqual(s["env"]["COPILOT_ALLOW_ALL"], "true")

    def test_copilot_in_the_sandbox(self):
        s = self.started("--harness", "copilot", "--", "--model", "gpt-5")
        self.assertEqual(s["argv"][:4], ["copilot", "--sandbox", "--allow-all-tools", "--allow-all-paths"])
        self.assertIn("gpt-5", s["argv"])
        written = set(s["env"][k] for k in s["env"] if k.startswith("BOT_WRITE_"))
        self.assertIn(self.vault, written)
        # az needs its sign-in folder, and Copilot cannot run one command outside the sandbox.
        self.assertIn(os.path.join(self.env["HOME"], ".azure"), written)
        self.assertTrue(any(p.endswith("rex/server.sock") for p in written))
        self.assertEqual(s["env"]["GIT_CONFIG_VALUE_0"], "git@github.com:")

    def test_the_copilot_settings_follow_the_description(self):
        with open(os.path.join(ROOT, ".agents", "sandbox.json")) as f:
            d = json.load(f)
        with open(os.path.join(ROOT, ".config", "copilot", "settings.json")) as f:
            fs = json.load(f)["sandbox"]["userPolicy"]["filesystem"]
        needed = {p for paths in d["outside"].values() for p in paths}
        self.assertEqual(fs["deniedPaths"], [p for p in d["hidden"] if p not in needed])
        slots = int(re.search(r"^SLOTS = (\d+)", open(os.path.join(ROOT, "bin", "bot-agent")).read(), re.M).group(1))
        self.assertEqual(fs["readwritePaths"][1:], ["${BOT_WRITE_%d:-.}" % i for i in range(1, slots + 1)])

    def test_print_gives_the_command_and_starts_nothing(self):
        argv = json.loads(self.run_agent("--print", "--harness", "copilot", "--write", "/x/y", "--prompt", "go").stdout)
        self.assertEqual(argv[0], "env")
        self.assertIn("/x/y", [a.split("=", 1)[1] for a in argv if a.startswith("BOT_WRITE_")])
        self.assertEqual(argv[-2:], ["-i", "go"])

    def test_an_unknown_or_missing_harness_is_refused(self):
        r = self.run_agent("--harness", "codex", ok=False)
        self.assertIn("knows how to start", r.stderr)
        os.remove(os.path.join(self.bin, "copilot"))
        r = self.run_agent("--harness", "copilot", ok=False)
        self.assertIn("not installed", r.stderr)

    def test_a_machine_that_is_not_set_up_gets_a_checklist(self):
        r = self.run_agent(ok=False, BOT_HOME="", BOT_VAULTS="")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not set up", r.stdout)
        self.assertIn("BOT_HOME", r.stdout)
        self.assertIn("BOT_VAULTS", r.stdout)

    def test_bot_with_only_options_starts_the_agent(self):
        r = subprocess.run([BOT, "--harness", "copilot"], env=self.env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, timeout=30)
        self.assertEqual(json.loads(r.stdout)["argv"][0], "copilot", r.stderr)
        r = subprocess.run([BOT, "help"], env=self.env, stdout=subprocess.PIPE, universal_newlines=True, timeout=30)
        self.assertIn("bot job", r.stdout)


if __name__ == "__main__":
    unittest.main()
