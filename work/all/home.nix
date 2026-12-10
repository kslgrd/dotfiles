# home-manager module for the login user, for every VM. It also receives loginUser and vmName.
{ pkgs, ... }:
{
  home.packages = with pkgs; [
    tmux
    vim
    neovim
  ];

  # Linked from this repo's files, not install.sh (Mac-oriented).
  xdg.configFile."tmux/tmux.conf".source = ../../.config/tmux/tmux.conf;
  xdg.configFile."nvim/init.lua".source = ../../.config/nvim/init.lua;

  # Identity and default branch. The forge identity include and credentials stay with the project.
  programs.git.enable = true;
  programs.git.settings = {
    user.name = "Keith Silgard";
    user.email = "367342+kslgrd@users.noreply.github.com";
    init.defaultBranch = "main";
  };
}
