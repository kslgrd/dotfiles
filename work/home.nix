# home-manager module for the login user: settings for all your VMs (all/), then for this VM only
# (vms/<vm-name>/).
{ lib, vmName, ... }:
{
  imports = [
    ./all/home.nix
  ]
  ++ lib.optional (builtins.pathExists ./vms/${vmName}/home.nix) ./vms/${vmName}/home.nix;
}
