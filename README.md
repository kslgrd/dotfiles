# Dotfiles

The setup that every machine shares: a terminal, a short Brewfile, and the instructions, skills and
commands that agents use. The terminal is small on purpose (zsh, starship, fzf, zoxide, tmux, git).
Real development happens in Dev Containers / Docker Sandbox.

## New machine

1. `xcode-select --install`, then install Homebrew from <https://brew.sh> (read the script first).
2. `git clone git@github.com:kslgrd/dotfiles.git ~/.dotfiles && ~/.dotfiles/install.sh`
3. `brew bundle` (uses `HOMEBREW_BUNDLE_FILE` from `.zshrc`; or pass `--file .config/brewfile/Brewfile`)

## Dev Containers

In VS Code settings: `"dotfiles.repository": "kslgrd/dotfiles"`. Containers clone this repo and run `install.sh`; `.zshrc` skips any tool that isn't installed.

## Keeping Homebrew in check

- Auto-update is off. Run `brewup` to see what's outdated, then `brew upgrade` deliberately.
- `brewsync` installs the Brewfile and shows (dry run) anything installed that isn't in it.
- Casks must match their published checksum (`--require-sha`).
- Only official `homebrew/core` and cask taps; no third-party taps.

## Shared agent layer

`.agents/` makes every machine behave the same way.

| Path | Purpose |
| --- | --- |
| `.agents/AGENTS.md` | How to work with Keith. Names no host, no bot and no private place. |
| `.agents/STYLE.md` | Writing style for documents, notes and commits. |
| `.agents/sandbox.json` | What an agent may write, read and run with sign-ins on a Mac. See `bot` in [`bin/README.md`](bin/README.md) |
| `.agents/skills/<name>/SKILL.md` | A reusable skill. |
| `bin/` | Scripted actions. See [`bin/README.md`](bin/README.md). |

| Skill | Purpose |
| --- | --- |
| `coordinator` | Hand jobs to specialists, watch them, and bring Keith what needs him |
| `developer`, `researcher`, `prototyper`, `judge` | The specialists. Each does one type of job |
| `archivist` | Tend a vault of notes. Audit documents against what exists |
| `apply-pattern`, `document-pattern`, `extract-pattern` | Move a code pattern between projects |

`install.sh` runs `bot agents`. That builds `~/.agents/AGENTS.md` from `AGENTS.md` and this
machine's own part, `~/.config/bot/AGENTS.md`, and links `~/.claude/CLAUDE.md` to it. The part
says where this machine keeps its notes, so it stays out of this public repository. It links
each skill separately into `~/.agents/skills/` and `~/.claude/skills/`, so a skill another
tool installed stays in place. It links `STYLE.md` beside each copy of `AGENTS.md`, because
AGENTS.md links it as a sibling. It links `bot` into `~/.local/bin`.

Prefer a script to an instruction. A script is cheaper and more reliable than asking a model
to repeat the same steps, so anything done more than twice belongs in `bin/`. The
portability floor is Python 3.9 and bash 3.2, standard library only, because that is what a
fresh macOS install and a fresh VM both have.

Files are linked, not copied, so an edit here applies at once on that machine. `AGENTS.md` is
built, and `bot` rebuilds it when a source changes. `install.sh`
never overwrites a real file. A machine with its own `~/.claude/CLAUDE.md` reports a skip
and keeps that file.

This repo owns how Keith works and his reusable skills. A bot's job, priorities and history
are private. Each machine's part says where they are. Packages and services belong in that
machine's Nix repo. Secrets belong in neither.

## Layout

| Path | Purpose |
| --- | --- |
| `.zshrc`, `aliases.zsh` | shell. A new shell prints this machine's name from `~/.config/bot/banner.txt`. Without that file, it prints the hostname |
| `.config/{git,nvim,starship.toml,tmux}` | tool config, linked by `install.sh` |
| `.config/copilot/settings.json` | the Copilot CLI's sandbox rules, built to match `.agents/sandbox.json`. See `bot` in [`bin/README.md`](bin/README.md) |
| `.config/brewfile/Brewfile` | everything installed via Homebrew |
| `.agents/` | shared agent instructions, style guide and skills |
| `bin/` | the `bot` command. See [`bin/README.md`](bin/README.md) |
| `docs/` | how the parts fit. [`docs/jobs.md`](docs/jobs.md): the coordinator and its specialists |
| `tests/` | tests for `bot` |
