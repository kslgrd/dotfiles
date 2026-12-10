# work/

The personal layer for all my work NixOS VMs (built with `deft-vm`). Nothing in here is used on the Mac.

## Why it is here

`deft-vm` builds a dev VM from a definition plus any number of personal configs: git repos cloned into
`personal-config/<name>/` in the VM definition. This repo is that personal config for me. The VM-side files are
kept in `work/` so they don't mix with the macOS dotfiles at the root.

## What it holds

- `all/default.nix`: NixOS module for every VM: Copilot CLI pinned to a native npm release (arm64 and x64), the
  unfree-package predicate it needs, and the agent toolset (gh, shellcheck, headless Chromium, and so on).
- `all/home.nix`: home-manager module for the login user: tmux and Neovim config linked from `../.config/` in
  this repo (the same files the Mac uses), git name, email and default branch.
- `vms/<vm-name>/`: settings for one VM only. See below.
- `default.nix`, `home.nix`: import `all/`, then `vms/<vm-name>/` when it exists.
- `example.json`: marks this folder as a `personal-config`; deft-vm's own checks use it.

## How deft-vm picks it up

Clone this repo into the VM definition, with submodules, and rebuild:

```sh
git clone --recurse-submodules https://github.com/kslgrd/dotfiles <vm-definition>/personal-config/dotfiles
```

deft-vm imports `default.nix` as a NixOS module and `home.nix` as a home-manager module from the **root** of each
`personal-config/<name>/` folder. It has no option to point at a subfolder, so two tiny files at the repo root,
`default.nix` and `home.nix`, only forward to `work/`. They exist only because deft-vm reads the repo root; put
nothing else in them.

## Adding a per-VM override

Create `work/vms/<vm-name>/default.nix` (NixOS) and/or `home.nix` (home-manager), named as the VM is. Both receive
`loginUser` and `vmName`. They apply to that VM only and win over `all/` when assigned plainly.

## Not here

The macOS setup stays at the repo root, untouched: `.zshrc`, `aliases.zsh`, `banner.txt`, `install.sh`, `.vimrc`,
the Homebrew `Brewfile`. Do not run `install.sh` on a VM. Also not here: the credential helper, forge identity
include, toolchains and ports; those belong to the VM definition or shared config.
