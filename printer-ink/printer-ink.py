#!/usr/bin/env python3
"""Printer ink/toner widget for Homepage (gethomepage.dev).

Reads supply levels over SNMP (standard Printer-MIB) and writes printer.json
for a Homepage customapi widget. Needs the snmpwalk command.

Run from cron. Prints only when it fails.
Settings: config.env next to this script (see config.env.example) or environment variables.
"""
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "1.3.6.1.2.1.43.11.1.1"   # standard "printer supplies" SNMP table


def load_config():
    """config.env (KEY=value lines), overridden by real environment variables."""
    cfg = {}
    try:
        with open(HERE / "config.env", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    cfg[key.strip()] = value.strip().strip("\"'")
    except FileNotFoundError:
        pass
    cfg.update(os.environ)
    return cfg


def log(message, stream=sys.stdout):
    print(f"{datetime.now():%F %T} {message}", file=stream)


def write_json(path, obj):
    """Write via a temp file + rename, so a reader never sees a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def walk(host, community, column):
    # snmpwalk -Oqv prints only the values, one per line
    result = subprocess.run(
        ["snmpwalk", "-v2c", "-c", community, "-Oqv", host, f"{BASE}.{column}"],
        capture_output=True, text=True, errors="replace", timeout=20, check=True)
    return [line.strip().strip('"').strip() for line in result.stdout.splitlines() if line.strip()]


def percent(maximum, level):
    """Text such as '72%'. Negative values mean 'unknown' in Printer-MIB: 'N/A'."""
    if maximum > 0 and level >= 0:
        return f"{round(level * 100 / maximum)}%"
    return "N/A"


def build_levels(names, maximums, levels):
    """Key each supply by its first letter (B, C, M, Y); by full name if letters clash."""
    letters = Counter(name[:1].upper() for name in names)
    data = {}
    for name, maximum, level in zip(names, maximums, levels):
        letter = name[:1].upper()
        data[letter if letters[letter] == 1 else name] = percent(int(maximum), int(level))
    return data


def main():
    cfg = load_config()
    host = cfg.get("PRINTER_HOST", "")
    community = cfg.get("SNMP_COMMUNITY") or "public"
    out_dir = HERE / os.path.expanduser(cfg.get("OUTPUT_DIR") or "../data")
    if not host:
        log("PRINTER_HOST is not set, copy config.env.example to config.env", sys.stderr)
        return 1

    # on any failure below the old printer.json stays in place
    try:
        # 6 = name, 8 = max capacity, 9 = current level
        names, maximums, levels = (walk(host, community, column) for column in (6, 8, 9))
        data = build_levels(names, maximums, levels)
    except FileNotFoundError:
        log("snmpwalk not found, install it (Debian/Ubuntu: apt install snmp)", sys.stderr)
        return 1
    except subprocess.TimeoutExpired:
        log(f"no answer from {host} (printer off or asleep?)", sys.stderr)
        return 1
    except subprocess.CalledProcessError as e:
        reason = (e.stderr or "").strip().splitlines()
        if reason and reason[0].startswith("Timeout"):
            log(f"no answer from {host} (printer off or asleep?)", sys.stderr)
        else:
            log(f"snmpwalk failed for {host}: {reason[0] if reason else e}", sys.stderr)
        return 1
    except ValueError:
        log(f"{host} did not return supply levels (no Printer-MIB support?)", sys.stderr)
        return 1
    if not data:
        log(f"{host} returned no supplies", sys.stderr)
        return 1

    data = {"updated": datetime.now().astimezone().isoformat(timespec="seconds"), **data}
    write_json(out_dir / "printer.json", data)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        log(f"error: {e}", sys.stderr)
        sys.exit(1)
