This script will download all tools that are normally used for most hacking.



## API keys
`~/Library/Application Support/subfinder/provider-config.yaml` (pulled from 1Password by
`playbooks/secrets.yml`) is the one place recon API keys are kept. `secrets.yml` then runs
`scripts/sync-api-keys.py`, which copies the matching keys to:

| Tool | File | Notes |
|------|------|-------|
| amass v5 | `~/Library/Application Support/amass/datasources.yaml` | restart the engine after a change: `pkill -f 'amass engine'` |
| uncover | `~/Library/Application Support/uncover/provider-config.yaml` | shodan, censys, zoomeye, ... |
| asnmap, vulnx | `~/.pdcp/credentials.yaml` | subfinder's `chaos` key is the ProjectDiscovery Cloud key |

`chaos` reads only `$PDCP_API_KEY` or `-key`, so pass it per command:
`PDCP_API_KEY=$(yq '.[0]."api-key"' ~/.pdcp/credentials.yaml) chaos -d example.com`.

Preview with `scripts/sync-api-keys.py --dry-run`. It prints tool names and key counts, never keys.

## macOS 27 note
The Homebrew bottles of chaos, uncover, mapcidr, shuffledns, notify and proxify are built
with cgo and segfault at startup (`go-m1cpu`). `playbooks/pentest.yml` builds them, and every
other Go tool, with `CGO_ENABLED=0`. A tool that needs cgo opts in with `cgo: true` (jsluice).
