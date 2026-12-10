# NixOS module for every VM. It also receives loginUser and vmName.
{ lib, pkgs, ... }:
{
  nixpkgs.config.allowUnfreePredicate = pkg: builtins.elem (lib.getName pkg) [ "github-copilot-cli" ];

  # nixos-26.05 ships Copilot CLI 1.0.61, which cannot talk to Claude Haiku 5.5
  # (thinking.type.enabled 400). Releases after ~1.0.108 ship only a loader plus
  # per-platform native packages, so nixpkgs' derivation no longer fits. Use the
  # native package for the host's platform until nixpkgs catches up.
  nixpkgs.overlays = [
    (final: prev: {
      github-copilot-cli =
        let
          platform = if prev.stdenv.hostPlatform.isAarch64 then "arm64" else "x64";
          hashes = {
            arm64 = "sha256-jDVQxCL1agQ0QrOBd6/JmBranyw2xusHacokDb9MH78=";
            x64 = "sha512-gHnINm9ffFqz+G19cQUqRe3lsTAQO3Tbdj7r7Bx1ktZvC5X6iXd/nfo1DRTj9magb52aGRiuwB3yvD1lkW68xQ==";
          };
        in
        prev.stdenv.mkDerivation rec {
          pname = "github-copilot-cli";
          version = "1.0.114";
          src = prev.fetchurl {
            url = "https://registry.npmjs.org/@github/copilot-linux-${platform}/-/copilot-linux-${platform}-${version}.tgz";
            hash = hashes.${platform};
          };
          sourceRoot = "package";
          # Self-extracting binary with an appended payload: patchelf/strip corrupt it.
          dontPatchELF = true;
          dontStrip = true;
          installPhase = ''
            install -Dm755 copilot $out/bin/copilot
          '';
          meta.mainProgram = "copilot";
        };
    })
  ];

  environment.systemPackages = with pkgs; [
    github-copilot-cli

    # Headless screenshots for agents (Playwright).
    chromium
    noto-fonts
    noto-fonts-color-emoji

    # General tools, mostly for agents.
    gh
    shellcheck
    curl
    wget
    jq
    yq-go
    ripgrep
    fd
    tree
    unzip
    zip
    gnumake
    gcc
    htop
  ];
}
