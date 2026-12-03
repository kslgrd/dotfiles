-- Basic Neovim config: no plugins yet. Mirrors .vimrc, tuned for reading Markdown.
local o = vim.opt

o.number = true
o.cursorline = true
o.mouse = "a"
o.ignorecase = true
o.smartcase = true
o.hlsearch = true
o.incsearch = true
o.expandtab = true
o.tabstop = 4
o.shiftwidth = 4
o.smartindent = true
o.wrap = true
o.linebreak = true
o.termguicolors = true
o.background = "dark"
o.splitright = true
o.updatetime = 500
o.autoread = true -- worker files change under us

-- Reload files changed on disk (workers keep editing them)
vim.api.nvim_create_autocmd({ "FocusGained", "BufEnter", "CursorHold" }, {
  command = "silent! checktime",
})

-- File tree: built-in netrw as a tree, toggled with <Space>e
vim.g.mapleader = " "
vim.g.netrw_liststyle = 3
vim.g.netrw_banner = 0
vim.keymap.set("n", "<leader>e", "<cmd>Lexplore<cr>", { desc = "File tree" })
vim.keymap.set("n", "<Esc>", "<cmd>nohlsearch<cr>")
vim.keymap.set("n", "<leader>q", "<cmd>qa<cr>", { desc = "Quit all" })
