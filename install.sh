#!/usr/bin/env bash
# Symlink dotfiles into $HOME. Works on macOS and in Dev Containers (VS Code runs
# install.sh from its cloned dotfiles repo). Safe to re-run; never overwrites real files.
set -euo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

link() { # link <source> <target>
  mkdir -p "$(dirname "$2")"
  if [[ -e $2 && ! -L $2 ]]; then echo "skip (exists, not a symlink): $2" >&2; return; fi
  ln -sfn "$1" "$2"
}

link "$D/.zshrc"                    "$HOME/.zshrc"
link "$D/.vimrc"                    "$HOME/.vimrc"
link "$D/.config/nvim/init.lua"     "$HOME/.config/nvim/init.lua"
link "$D/.config/git/config"        "$HOME/.config/git/config"
link "$D/.config/git/ignore"        "$HOME/.config/git/ignore"
link "$D/.config/starship.toml"     "$HOME/.config/starship.toml"
link "$D/.config/tmux/tmux.conf"    "$HOME/.config/tmux/tmux.conf"

# Shared agent layer: the same instructions and skills on every machine. Harnesses read
# these from fixed paths in $HOME. Skills are linked one by one, so skills installed by other
# tools survive alongside these. The instructions are built: `bot agents` adds this machine's
# own part to AGENTS.md, and links ~/.claude/CLAUDE.md to the result.
"$D/bin/bot" agents || true

# STYLE.md goes beside each copy of AGENTS.md. AGENTS.md links it as a sibling, so
# without this the link breaks in the installed location.
link "$D/.agents/STYLE.md" "$HOME/.agents/STYLE.md"
link "$D/.agents/STYLE.md" "$HOME/.claude/STYLE.md"
link "$D/.agents/STYLE.md" "$HOME/.copilot/STYLE.md"
link "$D/.config/copilot/settings.json" "$HOME/.copilot/settings.json"

# Commands on PATH. ~/.local/bin is ahead of the Nix profile in .zshrc, so this
# bot is the one that answers on every machine, VM included.
# Only `bot` goes on PATH. Its helpers live beside it and it finds them itself,
# so the command namespace stays one name, not a family of them.
mkdir -p "$HOME/.local/bin"
link "$D/bin/bot" "$HOME/.local/bin/bot"

for skill in "$D"/.agents/skills/*/; do
  [[ -d $skill ]] || continue
  name="$(basename "$skill")"
  link "${skill%/}" "$HOME/.agents/skills/$name"
  link "${skill%/}" "$HOME/.claude/skills/$name"
done

# Keep this machine current: `bot update`, every hour. Only on a machine that is set up for bot, so
# never in a Dev Container. A failure here must not undo an update that worked.
if [[ -f $HOME/.config/bot/env ]]; then "$D/bin/bot" update timer || true; fi

exit 0
