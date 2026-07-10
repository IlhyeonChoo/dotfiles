if [ -f "$HOME/.zshrc.secret" ]; then
  source "$HOME/.zshrc.secret"
fi

# Oh My Zsh and Powerlevel10k bootstrap isn't re-entrant. Keep it single-shot per shell
# so `source ~/.zshrc` can refresh aliases and env vars without reinitializing the prompt stack.
if [[ -z "${__DOTFILES_ZSH_FRAMEWORK_LOADED:-}" ]]; then
  typeset -g __DOTFILES_ZSH_FRAMEWORK_LOADED=1

  if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
    source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
  fi

  export ZSH="$HOME/.oh-my-zsh"

  ZSH_THEME="powerlevel10k/powerlevel10k"

  plugins=(git zsh-autosuggestions zsh-syntax-highlighting history-substring-search rbenv)

  source $ZSH/oh-my-zsh.sh
  #  source $HOME/dotfiles/zsh/themes/catppuccin_mocha-zsh-syntax-highlighting.zsh

  # To customize prompt, run `p10k configure` or edit ~/.p10k.zsh.
  [[ ! -f ~/.p10k.zsh ]] || source ~/.p10k.zsh
  test -e "${HOME}/.iterm2_shell_integration.zsh" && source "${HOME}/.iterm2_shell_integration.zsh"

  eval "$(zoxide init zsh)"

  eval "$(rbenv init - zsh)"

  [ -f ~/.fzf.zsh ] && source ~/.fzf.zsh

  export NVM_DIR="$HOME/.nvm"
  [ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"                   # This loads nvm
  [ -s "$NVM_DIR/bash_completion" ] && \. "$NVM_DIR/bash_completion" # This loads nvm bash_completion

  # OpenClaw Completion
  if [ -f "/home/ilhyeonchu/.openclaw/completions/openclaw.zsh" ]; then
    source "/home/ilhyeonchu/.openclaw/completions/openclaw.zsh"
  fi

  typeset -g __DOTFILES_ZSH_FRAMEWORK_LOADED=loaded
fi

export PATH=$HOME/.local/bin:$PATH
export PATH=/usr/local/cuda-12.8/bin:$PATH
export LD_LIBRARY_PATH=/usr/local/cuda-12.8/lib64:$LD_LIBRARY_PATH
export MyGit=~/Documents/GitHub
export PATH="$HOME/.rbenv/bin:$PATH"
export DOTNET_ROOT="$HOME/.dotnet"
export PATH="$PATH:$HOME/.dotnet:$HOME/.dotnet/tools"
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8
export OBSIDIAN_VAULT="/home/ilhyeonchu/Documents/GitHub/obsidian"

# 단축어 모음
typeset -A shortcuts
shortcuts=(
  nv ".config/nvim/"
  tm "dotfiles/tmux"
  wez "dotfiles/wezterm"
  blog "ilhyeon-study-log.github.io"
)
_get_target_dir() {
  local shortcut=$1
  # 단축어 모음(shortcuts) 에 있으면 변환
  echo "${shortcuts[$shortcut]:-$shortcut}"
}
alias share='cd /mnt/window_share'
alias cdgit='cd $MyGit'
if command -v batcat >/dev/null 2>&1; then
  alias cat='batcat'
elif command -v bat >/dev/null 2>&1; then
  alias cat='bat'
fi
alias nv='nvim'
alias progc='cd "$MyGit/Practice-C"'
if command -v eza >/dev/null 2>&1; then
  alias ll='eza -al --icons=auto --git --group-directories-first'
  alias la='eza -A --icons=auto --group-directories-first'
  alias l='eza -F --icons=always --group-directories-first'
  alias lt='eza --tree --level=2 --icons=auto --git --group-directories-first'
else
  alias ll='ls -alF'
  alias la='ls -A'
  alias l='ls -CF'
  if command -v tree >/dev/null 2>&1; then
    alias lt='tree -L 2'
  fi
fi
alias woldesktop='wakeonlan 74:56:3c:62:0f:65'
alias woldesktop2='wakeonlan e0:d4:e8:60:dc:1f'
alias wolgpu='wakeonlan 10:ff:e0:bf:f7:33 & wakeonlan 6c:1f:f7:26:c7:2a'
alias tm='tmux'
alias wez='wezterm'
alias cdh='cd ~/'
alias pdf='~/termpdf.py/termpdf.py'
alias leaktest='ASAN_OPTIONS=detect_leaks=1 ./test'
alias makejson='bear -- make'
alias mygpu='ssh ilhyeonchu@100.89.211.62'
if command -v gitlogue >/dev/null 2>&1; then
  alias glogue='gitlogue'
fi

fm() {
  if command -v spf >/dev/null 2>&1; then
    spf "$@"
  elif command -v lf >/dev/null 2>&1; then
    lf "$@"
  elif command -v ranger >/dev/null 2>&1; then
    ranger "$@"
  else
    ll "$@"
  fi
}

# go to dotfiles directory
cdinit() {
  local target_dir=$(_get_target_dir "$1")
  cd ~/$target_dir
}

# go to git directory
cdg() {
  local target_dir=$(_get_target_dir "$1")
  cd $MyGit/$target_dir
}

gccp() {
  gcc -o $* $*.c
  ./$*
}

gcom() {
  git add .
  git commit -m "$*"
  git push
}

#. "$HOME/.local/bin/env"
export VCPKG_NUM_CPUS=$(nproc)

# Created by `pipx` on 2025-09-18 13:12:56
export PATH="$PATH:/home/ilhyeonchu/.local/bin"
export PATH="$HOME/.local/share/gem/ruby/3.1.0/bin:$PATH"

#eval $(thefuck --alias)
#eval $(thefuck --alias FUCK)
