# NixOS module for every VM. It also receives loginUser and vmName.
{ ... }:
{
  # For zsh as the login shell, enable it here and in all/home.nix, and add pkgs and loginUser to
  # the arguments above:
  # programs.zsh.enable = true;
  # users.users.${loginUser}.shell = pkgs.zsh;
}
