# Single source of truth for everything Homebrew installs.
# `brew bundle` skips anything already installed, so re-running is cheap.
# Check status:  brew bundle check --file=Brewfile --verbose
# Upgrade later: brew bundle install --file=Brewfile --upgrade

tap "hashicorp/tap"
tap "nikitabobko/tap"
tap "FelixKratz/formulae"
tap "malpern/tap"
tap "atlassian/acli"
tap "kunchenguid/tap"

# ---------- Bootstrap / core ----------
brew "ansible"
brew "git"
brew "gh"
brew "coreutils"

# ---------- Languages & build ----------
brew "go"
brew "node"            # ships npm
brew "python"
brew "python-setuptools"
brew "uv"
brew "pipx"
brew "llvm"
brew "protobuf"
brew "tree-sitter"

# ---------- AI / agents ----------
brew "herdr"           # agent multiplexer (flowryn needs >= 0.7.5)
brew "bun"             # builds flowryn
brew "atlassian/acli/acli"   # Atlassian CLI, used by jira-axi
cask "kunchenguid/tap/pi-launcher"   # signed, notarized launcher for the Pi agent (runs as `pi-signed`)

# ---------- Containers / infra ----------
brew "docker"          # CLI only; colima provides the runtime
brew "colima"
brew "kubectl"
brew "hashicorp/tap/terraform"
brew "awscli"
brew "doctl"           # DigitalOcean
cask "gcloud-cli"      # GCP (formerly google-cloud-sdk)

# ---------- CLI quality of life ----------
brew "bat"
brew "ripgrep"
brew "eza"
brew "fd"
brew "fzf"
brew "git-delta"
brew "direnv"
brew "ffmpeg"
brew "jq"
brew "yq"
brew "neovim"
brew "poppler"
brew "sevenzip"
brew "tmux"
brew "tlrc"
brew "yazi"
brew "zoxide"

# ---------- Recon (ProjectDiscovery & friends, prebuilt bottles) ----------
# Not here on purpose: chaos, uncover, mapcidr, shuffledns, notify, proxify.
# Their bottles are built with cgo and segfault at startup in go-m1cpu on
# macOS 27; pentest.yml builds them with CGO_ENABLED=0 instead.
brew "libpcap"
brew "subfinder"
brew "httpx"
brew "nuclei"
brew "naabu"
brew "dnsx"
brew "massdns"         # resolver engine required by shuffledns and puredns
brew "asnmap"          # org/domain -> ASN -> netblocks
brew "dnstwist"        # lookalike / typosquat domains
brew "theharvester"    # emails, hosts, names from public sources
brew "cloudlist"
brew "tlsx"
brew "katana"
brew "amass"
brew "nmap"
brew "masscan"

# ---------- Web testing ----------
# Not here on purpose: Homebrew "gf" is GoFrame and "urlfinder" is pingc0y/URLFinder,
# different tools with the same names. Both come from go install in pentest.yml.
brew "ffuf"
brew "feroxbuster"
brew "gau"
brew "dalfox"
brew "sqlmap"
brew "arjun"
brew "testssl"
cask "caido"
cask "burp-suite"
cask "mitmproxy"

# ---------- Cloud / SaaS security (GCP, Google Workspace, DigitalOcean) ----------
brew "prowler"         # GCP + Google Workspace providers
brew "scoutsuite"      # GCP
brew "cloudfox"        # GCP attack-path enumeration
brew "trivy"           # containers / IaC / k8s
brew "s3scanner"       # public/misconfigured buckets on S3-compatible APIs
brew "gitleaks"
brew "trufflehog"
brew "semgrep"

# ---------- Reverse engineering ----------
brew "ghidra"

# ---------- Engagement basics ----------
cask "wireshark-app"
brew "wireguard-tools"
brew "openvpn"
cask "tunnelblick"     # GUI OpenVPN client for .ovpn files
cask "windows-app"     # RDP to the Windows fleet
cask "obsidian"
# Flameshot: cask disabled (fails Gatekeeper) -> installed by playbooks/flameshot.yml

# ---------- Apps ----------
cask "1password"
cask "1password-cli"
cask "ghostty"

# ---------- Desktop rice ----------
cask "nikitabobko/tap/aerospace"
brew "FelixKratz/formulae/sketchybar"
brew "FelixKratz/formulae/borders"
# Started by the sketchybar config (sketchybarrc) each time it loads
brew "malpern/tap/sketchybar-toggle"

# ---------- Fonts ----------
cask "font-hack-nerd-font"
cask "font-fira-mono-nerd-font"
cask "font-bitstream-vera-sans-mono-nerd-font"
cask "font-noto-nerd-font"
cask "font-sauce-code-pro-nerd-font"
cask "font-space-mono-nerd-font"
cask "font-terminess-ttf-nerd-font"
