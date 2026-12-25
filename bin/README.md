# Commands

Scripted actions for agents and for Keith. A script is cheaper and more reliable than
instructing a model to do the same work by hand, so anything done more than twice belongs
here rather than in `AGENTS.md` or a skill.

## What is here

| File | On PATH | Purpose |
|---|---|---|
| `bot` | yes | The only entry point. Dispatches to everything else. |
| `bot-agent` | no | `bot` with no command — start this machine's agent, in the sandbox on a Mac. |
| `bot-docs` | no | `bot docs` — find documents that do not match the repository. |
| `bot-job` | no | `bot job` — hand jobs to specialists and hear back from them. |
| `bot-update` | no | `bot update` — keep this machine's repositories current, and say when it cannot. |
| `bot-vault` | no | `bot vault` — check, prune and repair an Obsidian vault. |
| `bot-run` | no | `bot run` — run a project's own commands. |
| `bot-kagi` | no | `bot kagi` — search the web with Kagi, and save pages as source notes. |
| `bot-work` | no | `bot work` — list the work items in a vault. |

`install.sh` links **only `bot`** into `~/.local/bin`. Helpers sit beside it and `bot` finds
them by its own path, so the command namespace stays one name instead of a family.

These are commands, not agent configuration, so they sit at the repository root rather than
under `.agents/`.

On a Nix host, `~/.local/bin` comes before the Nix profile in `.zshrc`, so this `bot` answers
rather than the one BotBox installs. That overlap is deliberate but unresolved: see the note
at the end.

## Commands

### `bot`

`bot` starts this machine's agent in the current folder, and the agent may write there. In a Git
repository it may write to the whole repository and its `.git` folder, so it can commit. In the sandbox,
from the home folder or a folder above it, `bot` starts in `BOT_HOME` instead, so the whole home
folder is never writable. Without the sandbox, as on a VM, it starts in the home folder too. `bot help` lists the commands.

| Command | Starts |
|---|---|
| `bot` | the harness `BOT_HARNESS` names, else `claude` |
| `bot --harness copilot` | another harness. `bot` knows `claude` and `copilot`, and refuses one that is not installed |
| `bot --dir PATH` | the agent in another folder, as if started there |
| `bot -- ARGS` | the agent, with ARGS passed to the harness, such as `--resume` |

Plain `claude` or `copilot` starts the raw tool, outside all of this.

**The sandbox.** `BOT_SANDBOX` turns it on or off. Unset, it is on for macOS and off elsewhere: a VM
is its own boundary, so an agent there runs with every permission. In the sandbox an agent works
with no approval prompts, and:

- writes only to the folder it started in, `BOT_HOME`, the vaults `BOT_VAULTS` lists, this repository, `~/.config/bot`,
  `~/.local/state/bot` and the temporary folder. A job adds its worktree and the repository's `.git`
  folder;
- cannot read the sign-in files: `~/.ssh`, `~/.azure`, `~/.config/gh` and the others in the list;
- runs `az`, `gh`, `ssh`, `rex` and `git push` with Keith's sign-ins.

`.agents/sandbox.json` describes the sandbox once. `bot-agent` turns it into each harness's settings:

| Harness | In the sandbox | Without it |
|---|---|---|
| `claude` | `claude --settings FILE`. `bot` writes FILE under `~/.local/state/bot/agent`, from the description. The five commands above run outside the sandbox, with no prompt. A command with a pipe, such as `gh … \| head`, stays inside it, where they fail | `claude --permission-mode bypassPermissions` |
| `copilot` | `copilot --sandbox --allow-all-tools --allow-all-paths`, under `.config/copilot/settings.json`, which `install.sh` links to `~/.copilot/settings.json`. `bot` passes the writable folders as `BOT_WRITE_1` to `BOT_WRITE_20`. Copilot cannot run one command outside its sandbox, so `~/.azure` is writable for `az`. It has no socket rule, so Rex's socket is writable, and nothing else in Rex's folder. `git` and `gh` sign in through Copilot's own proxy (`sandbox.auth`). That works over HTTPS only, so `bot` sends `git@github.com:` remotes over HTTPS | `COPILOT_ALLOW_ALL=true copilot --allow-all` |

Copilot's sign-ins in the sandbox need its proxy certificate in the Keychain. Copilot asks once, and
Keith approves it with his password.

**Rex in the sandbox.** Rex is not ours. Claude Code runs `rex` outside its sandbox; Copilot
cannot, so it reaches Rex only at its socket's path, and so does a `rex` in a Claude Code pipe.
The sandbox allows the socket `REX_SERVER` names, which Rex sets in every pane, and Rex's default
socket. Before it starts an agent in the sandbox, `bot` checks that one of them is there. After the
harness, Rex or the sandbox changes, it also has the harness run `rex whoami` in its sandbox once,
which takes a few seconds of model time, and keeps the answer under `~/.local/state/bot/agent`.
When either check fails, `bot` prints a warning and starts the agent anyway. `BOT_REX_CHECK=0` skips
both.

On a machine that is not set up, `bot` lists what is missing and the command that fixes each, then
offers to start an agent to help. It needs `~/.config/bot/env`, `BOT_HOME`, the harness, the built
instructions (`bot agents`) and `BOT_VAULTS`.

### `bot agents`

Builds `~/.agents/AGENTS.md`, the instructions every harness loads, and links
`~/.claude/CLAUDE.md` and `~/.copilot/copilot-instructions.md` to it. The file holds `.agents/AGENTS.md` from this repository, then this
machine's part, `~/.config/bot/AGENTS.md`, under the heading `This machine`. It drops the
part's frontmatter and title. Without a part, the file says that none exists.

The shared file names no private place. This machine's part says where this machine keeps its
work, decisions and notes. Each machine describes only itself.

`install.sh` runs it. After that, every `bot` command rebuilds the file when a source is newer,
and says so. A session reads its instructions when it starts, so an open session keeps the old
ones. It leaves alone a file that `bot agents` did not build, and a file built from another
checkout.

### `bot session`

Starts or rejoins a persistent agent session in tmux. Rex is the multiplexer on Keith's
machines, so use this only on a machine where Rex is unavailable. It runs only when asked for
by name. Until 2026-12-20 a bare `bot` did this. Keith changed it because Rex replaced tmux.

| Variable | Default | Meaning |
|---|---|---|
| `BOT_SESSION` | `bot` | tmux session name |
| `BOT_AGENT` | `$BOTBOX_DEFAULT_AGENT`, else `claude` | command to run |

### `bot where`

Prints the host, the user, which tools are present, which are missing, and every Obsidian
vault with its note count. A vault is any folder holding `.obsidian/`, directly in `$HOME`. Set
`BOT_VAULTS` to list the vault folders instead. Resolves symlinks and
deduplicates.

Written because an agent on a fresh host should check what exists rather than assume it.

### `bot run [NAME [ARGS...]]`

Runs a project's own commands from a `justfile`, so every project looks the same to an agent.
[`docs/jobs.md`](../docs/jobs.md) lists the names that carry a meaning.

| Command | Does |
|---|---|
| `bot run` | Lists the project's commands and their descriptions, as `just --list` does |
| `bot run NAME [ARGS...]` | Runs the recipe `NAME` in the root of the current Git worktree |

`bot run` looks for the justfile in this order, and stops at the first match:

1. `justfile` or `.justfile` at the worktree root.
2. A folder in `~/.config/bot/projects/` whose `origin` file holds a pattern that matches
   `git remote get-url origin`. The folder holds the justfile, named `justfile` or `.justfile`. The `origin` file has one shell-style pattern per line. A line that starts with `#` is a comment.
3. Otherwise it says that the project has no commands, and how to add some.

It runs `just --justfile FILE --working-directory WORKTREE`, so a justfile outside the repository
runs against the right worktree. Without `just` installed, it stops and says how to install it.
`BOT_CONFIG` replaces `~/.config/bot`. It exits non-zero outside a Git worktree.

### `bot kagi search QUERY` and `bot kagi fetch URL DIR`

Searches the web with the [Kagi Search API](https://redocly-api-docs.kagi.com/api/docs/openapi/), and
saves pages for research. The `research` skill uses it. It is a command and not an MCP server, so
a page goes to a file and stays out of the model's context until the agent reads the lines it needs.

| Command | Does |
|---|---|
| `bot kagi search QUERY` | Prints the web results, numbered: title, URL, date and snippet. `--limit N` keeps the first N, 10 by default. `--json` prints Kagi's results as JSON |
| `bot kagi fetch URL DIR` | Saves the page as a source note in `DIR` and prints its path, its line count and an outline of its headings with line numbers. `--title TITLE` names the note, for example with the title from `bot kagi search`. `--session NAME` records the session |

A source note is named after the page's title, then the first 8 characters of the SHA-256 of the
URL, such as `Partitioned tables 3f9a1c2e.md`. The title is `--title`, or else the page's first
level 1 heading, or else its first level 2 heading, or else the URL. Its properties are
`type: source`, `url`, `title`, `read` (the date), and `session` when `--session NAME` is given.

The page follows as Markdown, cleaned so that a line range quotes a small passage:

- Prose is wrapped at 100 characters. Code blocks, tables, headings and HTML lines stay as they are.
- A long line that is only JSON, such as page metadata from the site, is left out.

`bot kagi fetch` never overwrites a note. When `DIR` already holds the note for that URL, it
prints that note and does not fetch the page again, so a source is paid for once.

The key comes from `KAGI_API_KEY`, or else from `~/.config/kagi/key`. Keep the file out of Git and
the vault, with mode 600. `bot kagi` warns when others can read it. With no key, or when Kagi
answers with an error, it exits non-zero and prints Kagi's message. `KAGI_API_URL` replaces
`https://kagi.com/api/v1`, for tests.

Kagi charges per search and per page fetched: see [its prices](https://kagi.com/api/pricing).

### `bot work [PATH]`

Lists the work items in the vault's `Work/` folder, in three groups:

| Group | Holds |
|---|---|
| Now | `status: active` |
| Ready | `status: next`, and every `depends_on` item is done |
| Waiting | `status: blocked`, or `next` with a dependency not done |

`PATH` defaults to `$BOT_WORK_VAULT`. Without either, it stops and says so. Add `--all` to list done items, and
`--json` for machine-readable output. Exits non-zero when an item has a bad property or a
dependency that is not a work item.

It mirrors the views of `Work/Work.base`, but reads the note files itself. Obsidian's
`base:query` needs the desktop app, and a VM runs only headless sync. The vault's `AGENTS.md`
defines the properties.

Run it at the start of a session. Work that lives only in a session's context is lost when the
session ends.

### `bot docs check [PATH] [--changed BASE]`

Compares the documents of a Git repository with its files. `PATH` defaults to the current
directory. Exits non-zero when it finds something. Add `--json` for machine-readable output.

Add `--changed BASE`, such as `--changed origin/main`, to report only what a branch did: faults in
files that differ from the merge base with `BASE` (committed, uncommitted or untracked), and faults
that the base did not have, such as a link from an unchanged file to a file the branch moved or
deleted. Older faults in other files stay unreported.

| Finds | Meaning |
|---|---|
| `broken link` | A relative link to a file that does not exist |
| `missing path` | A path in inline code, such as `bin/bot`, whose first folder exists but whose file does not |
| `not documented` | An executable in `bin/` or `scripts/`, or a skill, that no other document names in code format |

It skips records and plans, because they may name things that are gone or not built: folders named
`adr`, `adrs`, `decisions` or `plans`, and `CHANGELOG.md`. It skips a path on a line with "e.g." or
"for example", because an example may name a file in another repository. It cannot tell if an
explanation is still right. The `archivist` skill audits that.

### `bot job <command>`

[`docs/jobs.md`](../docs/jobs.md) explains how the coordinator, the specialists and these commands
fit together.

Hands a job to a specialist in its own Rex tab, and brings back what it reports. A coordinator
uses it. The `coordinator` skill says how. It needs Rex.

| Command | Does |
|---|---|
| `start NAME --as SPECIALIST --item NOTE` | Makes a worktree on branch `job/NAME`, opens a tab, and starts the agent on the work item. `--brief FILE` replaces `--item` for a job with no work item. `--harness claude` or `copilot` picks the agent, `--model` its model. Without `--harness` the agent is the one `bot` starts on this machine: `BOT_HARNESS`, else `claude`. `--command` runs any other. `--branch` names the branch, for a project with its own branch rule. A branch that is already on the remote is refused, because another machine may have the job. `--branch B --existing` continues it instead: the worktree tracks `origin/B`, and `finish` leaves the remote branch alone. |
| `pr [NAME] [--target BRANCH]` | Pushes the job's branch and opens a draft pull request: `gh` for GitHub, `az repos pr create` for Azure DevOps. It reads which from `origin`, an SSH host alias included. The specialist runs it when its work is committed. Refuses work that is not committed. |
| `report STATE 'line' [--pr URL] [--docs 'line']` | The specialist says how the job stands: `working`, `blocked`, `review`, `done` or `failed`. In a worktree, `review` needs `--docs`: which document changed, or why none did. |
| `status` | Every open job on one screen, with what its pane shows now. |
| `show NAME` | One job, with the end of its screen. |
| `inbox`, `handled ID` | Lists the messages nobody has handled. Marks one as handled. |
| `follow` | Prints each message as it arrives. A coordinator listens to this. `--once` stops after it prints messages it has not printed before, so a message that is still unread, but already printed, does not make a loop restart print it again. `inbox` lists every unread message. |
| `tell NAME 'text'` | Sends a message to a specialist. Refuses while a dialog is open, because Enter would answer it. |
| `finish NAME` | Runs the project's `down` (`bot run down`, in the worktree) when the project has one, closes the tab and removes the worktree. Refuses while work is not committed or not pushed, or when `down` fails. `--keep` skips `down` and keeps the worktree. |
| `specialists` | The skills on this machine with `capability: specialist` in their frontmatter. |
| `watch` | The watcher. The other commands start it in a tab named `job-watcher`. |

A specialist starts exactly as `bot` starts an agent, sandbox included: see `bot`. It may also write
to its worktree, the repository's `.git` folder and the job folder. No dialog may open at the start,
because a dialog stops a job before it reports. If `bot job pr` fails in the sandbox, the specialist
reports `blocked`, and the coordinator runs `bot job pr NAME`.

Each machine needs one step by hand: start `copilot` once in `~/.local/state/bot/worktrees` and
choose "Yes, and remember this folder". Every worktree inside it is then trusted. Rex shows that
question as idle, so a job that waits on it reports `silent` after 30 seconds.

With `--item`, the work item in the vault is the job's brief and its record. The specialist writes
what it finds under `## Notes` in the item. `bot job` keeps the item's `status` (`active`, or
`blocked` while the job waits) and its `job_` properties: `job_state`, `job_needs`, `job_branch`,
`job_pr` and the rest. It adds a line under `## Job log` at each change. It changes nothing else
in the note, and it does not close the item: the coordinator does that after review. The item must
be in a vault that `BOT_VAULTS` lists, so a specialist in the sandbox can write to it.

A message stays unread until `handled` moves it, so a closed session loses none. The watcher
looks at every pane and pull request, and adds a message when:

- a dialog is open in a tab
- a specialist stopped without a report. A pane that goes idle within `BOT_JOB_REPORTED` seconds of a report waits for an answer, and is not a stop
- a new job shows no sign of work
- a program ended
- a pull request merged, closed or failed its checks

After a reboot, Rex opens the tabs again with a plain shell in them. `bot job` reports those jobs
as ended, and sends them no message. The watcher starts again at the next `bot job` command, not
at boot.

It sends a desktop notification when a message waits 10 minutes, or at once when no coordinator
listens. Pull requests need `gh` for GitHub, or `az` with its `azure-devops` extension for Azure DevOps.
Another forge gets no pull request messages.

| Variable | Default | Meaning |
|---|---|---|
| `BOT_JOB_STATE` | `~/.local/state/bot` | jobs, inbox and worktrees |
| `BOT_JOB_NOTES` | none | a vault folder. Each job then keeps one note there |
| `BOT_JOB_POLL` | 3 | seconds between two looks at the panes |
| `BOT_JOB_SETTLE` | 6 | seconds a pane status must hold before it counts |
| `BOT_JOB_SILENT` | 30 | seconds a new job may show no sign of work |
| `BOT_JOB_REPORTED` | 60 | seconds after a report in which an idle pane is not a stop |
| `BOT_JOB_PR_POLL` | 60 | seconds between two looks at the pull requests |
| `BOT_JOB_WAIT` | 600 | seconds a message may wait before Keith gets a notification |

Test it with `python3 tests/test_bot_job.py`. The tests use stand-ins for Rex, `gh` and `az`. Test
`bot docs` with `python3 tests/test_bot_docs.py`.

### `bot update`

Keeps this machine's repositories current: these dotfiles, and the machine's fleet repository when
`BOT_FLEET` names one. `install.sh` sets up an hourly timer, launchd on a Mac and systemd on Linux.
Without either, as in some WSL installs, run it by hand.

| Command | Does |
|---|---|
| `bot update` | Updates each repository now |
| `bot update status` | Shows every machine's last report |
| `bot update problems` | Shows only what someone must act on. `bot` and `bot work` print the same lines |
| `bot update timer` | Sets up the hourly run |

For each repository it fetches, fast-forwards `main` and runs `install.sh`. It never merges, commits or
discards. What it does when it cannot:

| State | Cause | What it does | A problem |
|---|---|---|---|
| `offline` | the fetch failed: no network, or no sign-in | tries again next hour | after a day |
| `edited`, `unpushed`, `branch` | someone's work is in the checkout | leaves the repository alone | after a day |
| `waiting` | a step needs a person, such as a Nix switch | repeats the message | after a day |
| `broken` | the new version failed to install, or `bot help` fails with it | goes back to the last version, and waits for a newer commit | at once |
| `missing` | the folder is not a Git repository | nothing | at once |

**Who hears of it.** Each machine writes one note, `_data/updates/MACHINE.md` in the vault
`BOT_WORK_VAULT`, when something changes and twice a day as a sign of life. So every machine knows
about every other. A machine that is silent for 3 days is a problem too. Each Mac shows one
notification for each new problem, on any machine. Delete the note of a machine that is retired.

**Who fixes it.** No agent starts by itself. An agent that sees a problem line finds out why it is
there. For a local edit, it moves the edit to where it belongs: here, or the fleet repository.

An `install.sh` that needs a person writes one line to a file in `~/.local/state/bot/update/waiting/`,
and the step removes that file.

### `bot vault <command> [PATH]`

`PATH` defaults to the current directory. Exits non-zero when a check fails, so it works in a
hook or a pre-commit check.

| Command | Does |
|---|---|
| `doctor` | Reports unreadable notes, missing frontmatter, unresolved links, orphans, and relative `.md` links that should be wiki links. |
| `stats` | Note count, word count, notes per folder, modification date range. |
| `prune --list` | Lists notes tagged `prune: candidate` with their reasons. |
| `prune --apply` | Removes approved candidates in one commit and logs the commit that still holds each body. |
| `prune --restore PATH` | Restores a pruned note from the log. |
| `fetch` | Forces iCloud-evicted files down and verifies each one reads. No-op elsewhere. |

Add `--json` to `doctor` and `stats` for machine-readable output.

`prune --apply` refuses to run unless the vault is a Git repository with a clean working tree.
A prune without a recoverable commit is a deletion. The log is `$BOT_PRUNE_LOG` in the vault.

## This machine's settings

`bot` reads `~/.config/bot/env` before it runs a command, when the file exists. The file sets
shell variables. It is not in Git, because it says where this machine keeps things. Set
`BOT_CONFIG` to use another folder.

| Variable | Default | Meaning |
|---|---|---|
| `BOT_VAULTS` | search `$HOME` | colon-separated vault folders. Replaces the search |
| `BOT_WORK_VAULT` | none | the vault `bot work` reads |
| `BOT_PRUNE_LOG` | `Prune Log.md` | the prune log, relative to the vault |
| `BOT_JOB_NOTES` | none | a vault folder for job notes, for a job with no work item. See `bot job` |
| `BOT_HOME` | none | the folder `bot` starts the agent in from the home folder, in the sandbox. The agent may always write there |
| `BOT_HARNESS` | `claude` | the harness `bot` starts |
| `BOT_SANDBOX` | on for macOS, off elsewhere | `1` or `0`. See `bot` |
| `BOT_REX_CHECK` | `1` | `0` skips the check that Rex works in the sandbox. See `bot` |
| `BOT_FLEET` | none | the checkout of this machine's fleet repository. See `bot update` |
| `BOT_NOTIFY` | `1` | `0` stops `bot update`'s notifications on a Mac |
| `BOT_MACHINE` | the hostname | this machine's name, as its note in the vault gives it. A job records it |

The same folder holds this machine's part of the instructions, `AGENTS.md`. See `bot agents`.

## Rules for adding a command

1. **Portability floor is Python 3.9 and bash 3.2.** macOS ships both. Do not use `match`,
   `tomllib`, `dict | dict`, or bash 4 features such as associative arrays or `mapfile`.
2. **Standard library only.** No `pip install`, no `npm`, no new runtime. It must work on a
   fresh VM with nothing set up.
3. **One entry point.** Add a subcommand to `bot`, not a new name on PATH. Implementation goes
   in `bot-<topic>` beside it.
4. **Document it in this file** first, and in `bot help`. A test fails when a command is missing
   here.
5. **Exit non-zero on failure**, so a hook or CI can use it.
6. **Read-only unless the name says otherwise.** A command that changes or deletes anything
   states what it will do and refuses to run when it cannot be undone.
7. **Take a path argument.** Never hardcode a vault, host or account. A default that differs by
   machine goes in `~/.config/bot/env`.

## Known overlap

BotBox's Home Manager module also installs a `bot`, built from `home/bin/bot.sh`. Two sources
now provide the same command. On a VM, PATH order decides, and `~/.local/bin` wins.

They no longer behave the same. BotBox's `bot` starts tmux with no arguments. This one prints
help, and starts tmux only as `bot session`. The tmux logic is a copy of that script. It
should not stay duplicated. Either BotBox stops shipping `bot`, or this file defers to it.
That is Keith's call, and still open.
