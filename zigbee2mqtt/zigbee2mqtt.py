#!/usr/bin/env python3
"""Zigbee2MQTT device statistics widget for Homepage (gethomepage.dev).

Reads Zigbee2MQTT's database.db and state.json and writes zigbee.json
for a Homepage customapi widget. Does not talk to MQTT and changes nothing
in Zigbee2MQTT.

Run from cron. Prints only when it fails.
Settings: config.env next to this script (see config.env.example) or environment variables.
"""
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent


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


def read_devices(database):
    """Return (routers, end_devices, addresses). The coordinator is not counted."""
    routers = end_devices = 0
    addresses = set()
    with open(database, encoding="utf-8") as f:   # one JSON object per line
        for line in f:
            try:
                device = json.loads(line)
            except ValueError:
                continue
            kind = device.get("type")
            if kind == "Router":
                routers += 1
            elif kind == "EndDevice":
                end_devices += 1
            else:
                continue
            addresses.add(device.get("ieeeAddr"))
    return routers, end_devices, addresses


def count_low_lqi(state_file, addresses, limit):
    try:
        with open(state_file, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        return 0      # no state yet: report 0 instead of failing
    low = 0
    for address, values in state.items():
        lqi = values.get("linkquality") if isinstance(values, dict) else None
        if address in addresses and isinstance(lqi, (int, float)) and lqi < limit:
            low += 1
    return low


def main():
    cfg = load_config()
    data_dir = cfg.get("Z2M_DATA_DIR", "")
    limit = int(cfg.get("LQI_LIMIT") or 50)
    out_dir = HERE / os.path.expanduser(cfg.get("OUTPUT_DIR") or "../data")
    if not data_dir:
        log("Z2M_DATA_DIR is not set, copy config.env.example to config.env", sys.stderr)
        return 1
    data_dir = HERE / os.path.expanduser(data_dir)

    try:
        routers, end_devices, addresses = read_devices(data_dir / "database.db")
    except OSError as e:
        log(f"cannot read the device database: {e}", sys.stderr)
        return 1      # the old zigbee.json stays in place

    write_json(out_dir / "zigbee.json", {
        "devices": routers + end_devices,
        "routers": routers,
        "end_devices": end_devices,
        "low_lqi": count_low_lqi(data_dir / "state.json", addresses, limit),
        "updated": datetime.now().astimezone().isoformat(timespec="seconds"),
    })
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        log(f"error: {e}", sys.stderr)
        sys.exit(1)
