#!/usr/bin/env python3
"""Cup updates widget for Homepage (gethomepage.dev).

Reads Cup's API and writes updates.json for a Homepage customapi widget.
Optionally sends an ntfy notification about new updates and reminds about pending ones.

Run from cron. Prints only when it notifies or fails, so the log stays small.
  --no-notify   write updates.json only (no ntfy message, notified.json untouched)
Delete notified.json to make the next run report everything again.

Settings: config.env next to this script (see config.env.example) or environment variables.
"""
import json
import os
import sys
import tempfile
import time
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE_FILE = HERE / "notified.json"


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


def short_label(info):
    kind = info.get("type")
    if kind == "digest":
        return "new build"
    if kind == "version":
        return info.get("version_update_type") or "new version"
    return kind or "update"


def in_quiet_hours(setting):
    """'22-8' means from 22:00 up to 08:00. Empty means no quiet hours."""
    if not setting:
        return False
    start, end = (int(part) for part in setting.split("-"))
    hour = datetime.now().hour
    if start <= end:
        return start <= hour < end
    return hour >= start or hour < end


def load_state():
    """State: {update key: {"first": epoch, "last": epoch}}."""
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {}


def read_updates(cup_url):
    """Return a list of (update, key) pairs, sorted by name."""
    with urllib.request.urlopen(cup_url, timeout=30) as response:
        data = json.load(response)
    if "images" not in data:
        raise ValueError("answer has no 'images' list, is CUP_URL Cup's /api/v3/json?")

    found = []
    for image in data["images"]:
        result = image.get("result") or {}
        if not result.get("has_update"):
            continue
        info = result.get("info") or {}
        repo = (image.get("parts") or {}).get("repository") or image.get("reference", "?")
        update = {"name": repo.split("/")[-1], "label": short_label(info),
                  "reference": image.get("reference")}
        # same image + same new digest/tag = the same update, already reported
        ident = info.get("remote_digest") or info.get("new_tag") or json.dumps(info, sort_keys=True)
        found.append((update, f"{image.get('reference')}|{ident}"))

    found.sort(key=lambda pair: pair[0]["name"])
    return found


def send_ntfy(url, token, title, lines):
    headers = {"Title": title, "Tags": "package"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        url, data="\n".join(lines).encode("utf-8"), method="POST", headers=headers)
    urllib.request.urlopen(request, timeout=15).close()


def main():
    cfg = load_config()
    cup_url = cfg.get("CUP_URL") or "http://localhost:9000/api/v3/json"
    ntfy_url = cfg.get("NTFY_URL", "")
    ntfy_token = cfg.get("NTFY_TOKEN", "")
    remind_after = float(cfg.get("REMIND_HOURS") or 48) * 3600
    quiet_hours = cfg.get("QUIET_HOURS", "22-8")
    out_dir = HERE / os.path.expanduser(cfg.get("OUTPUT_DIR") or "../data")

    try:
        found = read_updates(cup_url)
    except Exception as e:
        log(f"cannot read Cup: {e}", sys.stderr)
        return 1      # the old updates.json stays in place

    updates = [update for update, _ in found]
    write_json(out_dir / "updates.json", {
        "count": len(updates),
        "checked": datetime.now().astimezone().isoformat(timespec="seconds"),
        "updates": updates,
    })

    if not ntfy_url or "--no-notify" in sys.argv:
        return 0

    state = load_state()
    now = time.time()
    quiet = in_quiet_hours(quiet_hours)
    new, due = [], []
    for update, key in found:
        entry = state.get(key)
        if entry is None:
            new.append((update, key))
        elif remind_after > 0 and now - entry["last"] >= remind_after and not quiet:
            due.append((update, key))

    if new or due:
        lines = [f"{u['name']} ({u['label']})" for u, _ in new]
        for u, key in due:
            days = int((now - state[key]["first"]) // 86400)
            lines.append(f"{u['name']} ({u['label']}) - pending {days} days")
        if new and due:
            title = f"Docker: {len(new)} new, {len(due)} still pending"
        elif new:
            title = f"Docker: {len(new)} new update(s)"
        else:
            title = f"Docker: {len(due)} update(s) still pending"
        try:
            send_ntfy(ntfy_url, ntfy_token, title, lines)
        except Exception as e:
            log(f"ntfy failed: {e}", sys.stderr)
            return 1      # state not saved, so the next run tries again
        parts = []
        if new:
            parts.append("notified: " + ", ".join(u["name"] for u, _ in new))
        if due:
            parts.append("reminded: " + ", ".join(u["name"] for u, _ in due))
        log("; ".join(parts))

    sent_new = {key for _, key in new}
    sent_due = {key for _, key in due}
    new_state = {}
    for _, key in found:   # keep only current updates; applied ones drop out
        entry = state.get(key)
        if key in sent_new:
            entry = {"first": now, "last": now}
        elif key in sent_due:
            entry = {"first": entry["first"], "last": now}
        new_state[key] = entry
    write_json(STATE_FILE, new_state)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        log(f"error: {e}", sys.stderr)
        sys.exit(1)
