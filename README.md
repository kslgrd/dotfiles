# Dotfiles

Small on purpose: a terminal (zsh, starship, fzf, zoxide, tmux, git) plus a short Brewfile.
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

`.agents/` is the portable layer that makes every machine behave the same way:

- `.agents/AGENTS.md` — how to work with Keith. Machine-neutral: no hostnames, no bot
  identity. `install.sh` links it to `~/.agents/AGENTS.md` and `~/.claude/CLAUDE.md`.
- `.agents/skills/<name>/SKILL.md` — reusable skills, linked per-skill into
  `~/.agents/skills/` and `~/.claude/skills/` so skills installed by other tools (Rex's
  stub, managed skills) survive alongside them.

Linked, not copied, so editing a skill here takes effect immediately on that machine.
`install.sh` never overwrites a real file, so a machine with its own hand-written
`~/.claude/CLAUDE.md` is left alone and reports a skip.

What belongs where: this repo holds *how Keith works* and reusable skills. A particular
bot's job, priorities and history belong in notes in the Obsidian vault. Machine build
(packages, services) belongs in that resident's own Nix repo. Secrets belong in neither.

## Layout

| Path | Purpose |
| --- | --- |
| `.zshrc`, `aliases.zsh`, `banner.txt` | shell |
| `.config/{git,nvim,starship.toml,tmux}` | tool config, linked by `install.sh` |
| `.config/brewfile/Brewfile` | everything installed via Homebrew |
| `.agents/` | shared agent instructions and skills, linked into `$HOME` |
