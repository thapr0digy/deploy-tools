#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Copy recon API keys from subfinder's provider-config.yaml into the other tools.

subfinder's config (from 1Password via playbooks/secrets.yml) is the single
place keys are maintained. This keeps these in sync with it:

  amass    <config>/amass/datasources.yaml     (amass v5; via config.yaml options.datasources)
  uncover  <config>/uncover/provider-config.yaml
  pdcp     ~/.pdcp/credentials.yaml            (ProjectDiscovery Cloud key = subfinder's chaos
                                                key; read by asnmap, vulnx, nuclei -dashboard)

<config> is the OS user config dir (macOS: ~/Library/Application Support), the
same place these tools look. Only providers with a verified 1:1 equivalent are
copied; the rest are reported as skipped. Key values are never printed.

Usage:
    scripts/sync-api-keys.py             # sync every target
    scripts/sync-api-keys.py --dry-run   # report what would change, write nothing
    scripts/sync-api-keys.py --home DIR  # treat DIR as $HOME (for testing)

Exit codes: 0 = ok (last line is "changed" or "unchanged"), 1 = error.
The chaos CLI itself reads only $PDCP_API_KEY / -key, not ~/.pdcp.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import yaml

# A field spec names the credential field for each ':'-separated part of a
# subfinder key. None drops that part: subfinder lets intelx/zoomeye keys
# carry a "host:" prefix that the other tools don't take.
Fields = tuple[str | None, ...]
APIKEY: Fields = ("apikey",)
HOST_THEN_APIKEY: Fields = (None, "apikey")

# subfinder provider -> (amass v5.1.3 datasource name, fields). amass matches names case-insensitively.
AMASS_MAP: dict[str, tuple[str, Fields]] = {
    "alienvault": ("AlienVault", APIKEY),
    "binaryedge": ("BinaryEdge", APIKEY),
    "bufferover": ("BufferOver", APIKEY),
    "chaos": ("Chaos", APIKEY),
    "dnsdb": ("DNSDB", APIKEY),
    "fullhunt": ("FullHunt", APIKEY),
    "github": ("GitHub", APIKEY),
    "intelx": ("IntelX", HOST_THEN_APIKEY),
    "leakix": ("LeakIX", APIKEY),
    "netlas": ("Netlas", APIKEY),
    "securitytrails": ("SecurityTrails", APIKEY),
    "shodan": ("Shodan", APIKEY),
    "virustotal": ("VirusTotal", APIKEY),
    "whoisxmlapi": ("WhoisXMLAPI", APIKEY),
}

# subfinder provider -> (uncover provider, fields). uncover stores keys as raw
# strings; censys/fofa keep subfinder's "id:secret" / "email:key" form.
UNCOVER_MAP: dict[str, tuple[str, Fields]] = {
    "binaryedge": ("binaryedge", APIKEY),
    "censys": ("censys", ("raw",)),
    "criminalip": ("criminalip", APIKEY),
    "fofa": ("fofa", ("raw",)),
    "netlas": ("netlas", APIKEY),
    "shodan": ("shodan", APIKEY),
    "zoomeyeapi": ("zoomeye", HOST_THEN_APIKEY),
}

PDCP_SERVER = "https://api.projectdiscovery.io"
AMASS_ENGINE_ADDR = ("127.0.0.1", 4000)


class ConfigError(Exception):
    pass


@dataclass
class Target:
    name: str
    path: Path
    content: str     # desired file content
    current: object  # parsed current content, for a format-insensitive comparison

    @property
    def changed(self) -> bool:
        return yaml.safe_load(self.content) != self.current


# ---------- shared helpers ----------

def user_config_dir(home: Path) -> Path:
    """Mirror Go's os.UserConfigDir(), which these tools use."""
    if sys.platform == "darwin":
        return home / "Library" / "Application Support"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return Path(xdg) if xdg and home == Path.home() else home / ".config"


def load_yaml(path: Path, default: object = None) -> object:
    if not path.exists():
        return default
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML ({exc})") from exc
    return default if data is None else data


def load_mapping(path: Path) -> dict:
    data = load_yaml(path, {})
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: expected a mapping at the top level")
    return data


def parse_key(raw: str, fields: Fields) -> dict[str, str]:
    """Split a subfinder key into named fields.

    Missing leading parts are allowed only when their field is None
    (e.g. an intelx key written without its "host:" prefix).
    """
    parts = str(raw).split(":", len(fields) - 1)
    missing = len(fields) - len(parts)
    if missing < 0 or any(f is not None for f in fields[:missing]):
        raise ValueError(f"expected {len(fields)} ':'-separated part(s), got {len(parts)}")
    return {f: p for f, p in zip(fields[missing:], parts) if f is not None and p}


def collect(subfinder: dict, mapping: dict[str, tuple[str, Fields]], target: str,
            notes: list[str]) -> dict[str, list[dict[str, str]]]:
    """Return {destination name: [parsed key, ...]} for every mapped subfinder provider."""
    found: dict[str, list[dict[str, str]]] = {}
    for provider, keys in sorted(subfinder.items()):
        if not keys:
            continue
        if provider not in mapping:
            notes.append(f"{target}: skipped {provider} (no equivalent)")
            continue
        dest, fields = mapping[provider]
        parsed = []
        for index, raw in enumerate(keys if isinstance(keys, list) else [keys], start=1):
            try:
                parsed.append(parse_key(raw, fields))
            except ValueError as exc:
                notes.append(f"{target}: skipped {provider} key #{index} ({exc})")
        if parsed:
            found[dest] = parsed
    return found


# ---------- per-tool targets ----------

def amass_target(subfinder: dict, config_dir: Path, notes: list[str], dry_run: bool) -> Target:
    amass_dir = config_dir / "amass"
    config_path = amass_dir / "config.yaml"
    if config_path.exists():
        rel = (load_mapping(config_path).get("options") or {}).get("datasources")
        if not rel:
            raise ConfigError(f'{config_path} has no options.datasources; add: datasources: "./datasources.yaml"')
        path = Path(os.path.expanduser(rel))
        path = path if path.is_absolute() else (amass_dir / path).resolve()
    else:
        path = amass_dir / "datasources.yaml"
        if not dry_run:
            amass_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
            config_path.write_text('options:\n  datasources: "./datasources.yaml"\n')
            notes.append(f"amass: created {config_path}")

    existing = load_mapping(path)
    sources = [s for s in (existing.get("datasources") or []) if isinstance(s, dict) and s.get("name")]
    by_name = {s["name"].lower(): s for s in sources}
    for name, accounts in collect(subfinder, AMASS_MAP, "amass", notes).items():
        entry = by_name.get(name.lower())
        if entry is None:
            entry = {"name": name}
            sources.append(entry)
        labels = ["account"] if len(accounts) == 1 else [f"account{i}" for i in range(1, len(accounts) + 1)]
        entry["creds"] = dict(zip(labels, accounts))
    desired = {
        "global_options": existing.get("global_options") or {"minimum_ttl": 1440},
        "datasources": sorted(sources, key=lambda s: s["name"].lower()),
    }
    return Target("amass", path, yaml.safe_dump(desired, sort_keys=False), existing)


def uncover_target(subfinder: dict, config_dir: Path, notes: list[str], _dry_run: bool) -> Target:
    path = config_dir / "uncover" / "provider-config.yaml"
    existing = load_mapping(path)
    desired = dict(existing)
    for name, keys in collect(subfinder, UNCOVER_MAP, "uncover", notes).items():
        desired[name] = [k.get("apikey") or k["raw"] for k in keys]
    return Target("uncover", path, yaml.safe_dump(desired, sort_keys=True), existing)


def pdcp_target(subfinder: dict, home: Path, notes: list[str], _dry_run: bool) -> Target | None:
    keys = collect({"chaos": subfinder.get("chaos")}, {"chaos": ("pdcp", APIKEY)}, "pdcp", notes)
    if not keys:
        notes.append("pdcp: skipped (no chaos key in subfinder config)")
        return None
    path = home / ".pdcp" / "credentials.yaml"
    existing = load_yaml(path, [])
    first = existing[0] if isinstance(existing, list) and existing and isinstance(existing[0], dict) else {}
    api_key = keys["pdcp"][0]["apikey"]
    same_key = first.get("api-key") == api_key
    desired = [{
        # username/email are filled in by `asnmap -auth`; keep them if the key didn't change.
        "username": first.get("username", "") if same_key else "",
        "email": first.get("email", "") if same_key else "",
        "api-key": api_key,
        "server": first.get("server") or PDCP_SERVER,
    }]
    return Target("pdcp", path, yaml.safe_dump(desired, sort_keys=False), existing)


# ---------- writing ----------

def write_private(path: Path, text: str) -> None:
    """Atomically write a 0600 file, keeping one 0600 .bak of the previous version."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.exists():
        backup = path.with_name(path.name + ".bak")
        shutil.copy2(path, backup)
        backup.chmod(0o600)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(text)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def amass_engine_running() -> bool:
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(AMASS_ENGINE_ADDR) == 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--home", type=Path, default=Path.home(), help="treat this directory as $HOME")
    parser.add_argument("--subfinder-config", type=Path,
                        help="default: <config>/subfinder/provider-config.yaml (where subfinder reads it)")
    parser.add_argument("--dry-run", action="store_true", help="report changes without writing")
    args = parser.parse_args()

    config_dir = user_config_dir(args.home)
    source = args.subfinder_config or config_dir / "subfinder" / "provider-config.yaml"
    notes: list[str] = []
    try:
        if not source.exists():
            raise ConfigError(f"{source} not found")
        subfinder = load_mapping(source)
        targets = [t for t in (
            amass_target(subfinder, config_dir, notes, args.dry_run),
            uncover_target(subfinder, config_dir, notes, args.dry_run),
            pdcp_target(subfinder, args.home, notes, args.dry_run),
        ) if t is not None]
    except (ConfigError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    any_changed = False
    for target in targets:
        if target.name == "pdcp":
            summary = "1 key"
        else:
            data = yaml.safe_load(target.content)
            entries = data.get("datasources", []) if target.name == "amass" else \
                [{"name": k, "creds": v} for k, v in data.items() if v]
            summary = ", ".join(f"{e['name']}({len(e.get('creds') or {})})" for e in entries if e.get("creds"))
        state = "changed" if target.changed else "unchanged"
        print(f"{target.name:<8} {state:<9} {target.path}\n         {summary}")
        if target.changed:
            any_changed = True
            if not args.dry_run:
                write_private(target.path, target.content)
                if target.name == "amass" and amass_engine_running():
                    print("note: amass engine is running; restart it to load the new keys "
                          "(pkill -f 'amass engine')", file=sys.stderr)
    for note in notes:
        print(f"  {note}")
    print("changed" if any_changed else "unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
