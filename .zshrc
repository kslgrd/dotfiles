# Resolve the repo location through the symlink (~/.dotfiles on a Mac, wherever it's cloned in a container)
export DOTFILES="${${(%):-%x}:A:h}"

export GPG_TTY=$(tty)
export EDITOR=vim
HISTSIZE=1000000000
SAVEHIST=$HISTSIZE
setopt EXTENDED_HISTORY SHARE_HISTORY HIST_IGNORE_DUPS autocd
autoload -Uz compinit && compinit

if [[ $OSTYPE == darwin* ]]; then
  export LANG=en_CA.UTF-8
  [[ -z $SSH_CONNECTION ]] && export EDITOR='code --wait'
  export HOMEBREW_BUNDLE_FILE="$DOTFILES/.config/brewfile/Brewfile"
  export HOMEBREW_NO_AUTO_UPDATE=1      # update on purpose with `brewup`
  export HOMEBREW_NO_ANALYTICS=1
  export HOMEBREW_NO_INSECURE_REDIRECT=1
  export HOMEBREW_CASK_OPTS=--require-sha
fi

# Only wire up tools that exist, so this file is safe in bare containers
(( $+commands[starship] )) && eval "$(starship init zsh)"
(( $+commands[zoxide] ))   && eval "$(zoxide init zsh)"
(( $+commands[fzf] ))      && source <(fzf --zsh 2>/dev/null)

# History autocomplete: grey suggestion as you type (right arrow accepts),
# and up/down step through history entries starting with what's typed
for f in {${HOMEBREW_PREFIX:-/opt/homebrew},$HOME/.nix-profile,/usr}/share/zsh-autosuggestions/zsh-autosuggestions.zsh; do
  [[ -r $f ]] && { source $f; break }
done
autoload -Uz up-line-or-beginning-search down-line-or-beginning-search
zle -N up-line-or-beginning-search
zle -N down-line-or-beginning-search
bindkey '^[[A' up-line-or-beginning-search   '^[OA' up-line-or-beginning-search
bindkey '^[[B' down-line-or-beginning-search '^[OB' down-line-or-beginning-search

source "$DOTFILES/aliases.zsh"

# Commands installed by install.sh, and anything else local. Ahead of the Nix
# profile, so the dotfiles `bot` answers rather than the one BotBox installs.
export PATH="$HOME/.local/bin:$PATH"
typeset -U path   # keep each entry once: a nested shell (Rex, tmux) sources this file again

# Welcome banner, interactive shells only. Each machine shows its own name, from
# ~/.config/bot/banner.txt, outside Git. A machine without one shows its hostname, so no
# machine ever shows another machine's name.
if [[ -o interactive ]]; then
  _show() { if (( $+commands[lolcat] )); then lolcat --force; else cat; fi; }
  if [[ -f $HOME/.config/bot/banner.txt ]]; then
    _show < "$HOME/.config/bot/banner.txt"
  elif (( $+commands[figlet] )); then
    figlet "${HOST%%.*}" | _show
  else
    print -r -- "${HOST%%.*}" | _show
  fi
  print   # a resize redraws the prompt and can clear the line above it. Let it clear this one
  unfunction _show
fi
