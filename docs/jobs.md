# How jobs work

How a coordinator, its specialists and `bot job` work together.

## The idea

The tools remember. The coordinator judges. Keith decides what only he can decide.

| Part | What it is |
|---|---|
| Coordinator | An agent session that Keith talks to. It writes briefs, starts jobs, answers questions and checks results |
| Specialist | An agent session in its own Rex tab, with one brief. Today: developer, researcher, prototyper, judge |
| Job | One work item, one specialist, one tab. In a Git repository, also one worktree on branch `job/NAME`. The work item in the vault is its brief and its record |
| Inbox | A folder of messages. A message stays unread until someone marks it handled |
| Watcher | A program in the tab `job-watcher`. It looks at every open job, and it is not an agent |

## How a message travels

```mermaid
flowchart LR
  K[Keith] <--> C[Coordinator]
  C -- "start, tell" --> S[Specialist tab]
  S -- report --> I[(Inbox)]
  S -. "pane status" .-> W[Watcher]
  G[Pull request: GitHub or Azure DevOps] -.-> W
  W --> I
  I -- follow --> C
  W -- "nobody listens, or 10 minutes unread" --> K
```

A message to a specialist is typed into its tab. A message from a specialist goes to the inbox, and wakes the coordinator.

## The life of a job

1. Keith asks for something. The coordinator writes the brief in a work item in the vault, and runs `bot job start --item`.
2. The specialist reads its skill and the item, then works. It writes what it finds in the item as it goes. `bot job` keeps the item's status.
3. It reports `blocked`, `review`, `done` or `failed`. A `review` report says which document changed. The coordinator gets the message.
4. The coordinator answers, checks the result, or brings the question to Keith.
5. `bot job finish` closes the tab and removes the worktree. It refuses while work is not committed or not pushed.

## What the watcher notices without a report

| Event | Why it matters |
|---|---|
| A dialog is open | Only a person can answer it. The message names the tab |
| It stopped without a report | A question in plain text looks like finished work to Rex |
| No sign of work after 30 seconds | A startup screen can hold a new job |
| Its program ended | A crash, a closed tab or a reboot |
| A pull request merged or closed | `gh` for GitHub, `az` with its `azure-devops` extension for Azure DevOps |
| A GitHub pull request failed its checks | Azure DevOps checks are not read |

## What the judge returns

The judge reviews one plan, pull request, ready check or rework round, as Keith would. It reads the code and changes nothing. It does not post, approve or merge. The coordinator drives the loop and posts.

| Review | Input | Result |
|---|---|---|
| Plan | A plan or spec, with its story, spec and prototype | Approve or revise |
| Pull request | A draft pull request | Principle-tagged comments |
| Ready | A pull request that may go to Keith | Ready, or the failed checks |
| Rework | A pull request after rework | A status and a next action for each thread |

Every review ends with a verdict (approve, revise or ask Keith), questions for Keith that each have a recommended default, and a human-eyes list of new names and placements. The judge writes it under `## Notes` in the work item, then reports `done`. [`.agents/skills/judge/SKILL.md`](../.agents/skills/judge/SKILL.md) holds the method.

## Project commands

`bot run` runs a project's own commands, from its `justfile`. [`bin/README.md`](../bin/README.md) says where it looks for one. A specialist and Keith then run the same names in every project.

Some names carry a meaning, as `test` and `start` do in npm. Every other name is free.

| Name | Means |
|---|---|
| `check` | lint, build and test: the gate before review |
| `fmt` | format the code |
| `up`, `down` | run this worktree's app, stop it |
| `open` | show this worktree's app in Keith's browser |
| `setup` | prepare a new worktree |

A specialist runs `bot run fmt` and `bot run check` before `bot job report review`, when the project has them.

## Use it

Run `install.sh` once. Open Claude Code in the project, in Rex. Say "Coordinate these for me", and give the jobs. `bot job status` shows everything on one screen.

## Where things are

| What | Where |
|---|---|
| Commands and settings | [`bin/README.md`](../bin/README.md), or `bot job --help` |
| How the coordinator behaves and decides | [`.agents/skills/coordinator/SKILL.md`](../.agents/skills/coordinator/SKILL.md) |
| The specialists | `.agents/skills/`. A skill with `capability: specialist` counts as one |
| Jobs, inbox and worktrees | `~/.local/state/bot` on each machine |
| The record of a job | Its work item in the vault: the brief, the specialist's notes, the state and a log. A job started with `--brief` has none, unless `BOT_JOB_NOTES` names a folder |

## Limits

- Each machine has its own jobs and inbox. One coordinator cannot see the jobs of another machine.
- Claude Code and the Copilot CLI are tested as harnesses. Real specialists have run on macOS only.
- Azure DevOps checks are not read. There is no tmux version.
- Scores, model suggestions, and checks of memory, disk and token limits are not built.
- After a reboot, the watcher starts at the next `bot job` command.
