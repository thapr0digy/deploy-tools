#!/usr/bin/env bash
# Bootstrap a fresh macOS machine. Safe to re-run: every step checks before acting.
#   ./start.sh            full run
#   ./start.sh --tags pentest   pass-through args go to ansible-playbook
set -euo pipefail
cd "$(dirname "$0")"

log() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }

# 1. Xcode Command Line Tools (git, compilers)
if ! xcode-select -p >/dev/null 2>&1; then
  log "Installing Xcode Command Line Tools (finish the GUI prompt, then re-run)"
  xcode-select --install
  exit 1
fi

# 2. Homebrew
if ! command -v brew >/dev/null 2>&1 && [ ! -x /opt/homebrew/bin/brew ]; then
  log "Installing Homebrew"
  NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi
eval "$(/opt/homebrew/bin/brew shellenv)"
SHELLENV='eval "$(/opt/homebrew/bin/brew shellenv)"'
touch "$HOME/.zprofile"
grep -qF "brew shellenv" "$HOME/.zprofile" || printf '\n%s\n' "$SHELLENV" >> "$HOME/.zprofile"

# 3a. Homebrew 7+ refuses third-party tap packages until trusted. Trust only
#     the specific tap/name entries the Brewfile lists, not whole taps.
grep -oE '^(brew|cask) "[^"/]+/[^"/]+/[^"]+"' Brewfile | tr -d '"' |
while read -r kind name; do
  flag=--formula; [ "$kind" = cask ] && flag=--cask
  brew trust -q "$flag" "$name"
done

# 3b. Everything in the Brewfile. Run here (not inside Ansible) so casks that
#    need sudo (wireshark, tunnelblick, ...) can prompt for a password.
if brew bundle check --file=Brewfile >/dev/null 2>&1; then
  log "Brewfile already satisfied"
else
  log "Installing Brewfile packages"
  brew bundle install --file=Brewfile --no-upgrade
fi

# 4. Ansible collections
ansible-galaxy collection install -r requirements.yml >/dev/null

# 5. GitHub auth: the dotfiles repo is private, so cloning needs credentials.
if ! gh auth status >/dev/null 2>&1; then
  log "Authenticating GitHub CLI (used for private repo clones)"
  gh auth login --hostname github.com --git-protocol https --web
fi
gh auth setup-git

# 6. Configuration playbooks. -K prompts once for sudo (Touch ID sudo, firewall).
log "Running Ansible"
ansible-playbook playbooks/master.yml -K "$@"

# 7. Secret config files from 1Password (needs the desktop app's CLI integration)
if op account list 2>/dev/null | grep -q .; then
  log "Copying secret config files from 1Password"
  ansible-playbook playbooks/secrets.yml
else
  log "Skipping secrets: in 1Password > Settings > Developer enable CLI integration, then run:"
  echo "    ansible-playbook playbooks/secrets.yml"
fi

log "Done. Log out/in for trackpad, mouse and keyboard settings to fully apply."
