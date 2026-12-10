# NixOS module: settings for all your VMs (all/), then for this VM only (vms/<vm-name>/).
{ lib, vmName, ... }:
{
  imports = [
    ./all/default.nix
  ]
  ++ lib.optional (builtins.pathExists ./vms/${vmName}/default.nix) ./vms/${vmName}/default.nix;
}
