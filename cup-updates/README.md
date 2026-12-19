# Cup updates widget

Lists the Docker images that have an update available, found by [Cup](https://github.com/sergi0g/cup). It can also send you an [ntfy](https://ntfy.sh) notification about new updates.

![Cup updates widget](../images/cup-updates.png)

## Requisites

- [Cup](https://github.com/sergi0g/cup) running as a server (`cup serve`), so that `http://<host>:<port>/api/v3/json` answers
- Homepage
- Linux with cron
- Git
- Python 3 (tested with 3.13, standard library only)
- A web server for the JSON files (the included one needs Docker)

## Install

Get the files (skip if you already cloned them for another widget):

```bash
git clone https://github.com/vectorrilke/homepage-extra-widgets.git ~/homepage-extra-widgets
```

Create your settings file, then edit it:

```bash
cp ~/homepage-extra-widgets/cup-updates/config.env.example ~/homepage-extra-widgets/cup-updates/config.env
```

### The web server

Homepage's `customapi` widget reads a URL, so the JSON files have to be served over HTTP. One small nginx container does that for all widgets. Skip the command if it is already running:

```bash
cd ~/homepage-extra-widgets && docker compose up -d
```

- **Existing web server:** the container only serves static files, so any HTTP server can replace it. Expose `data/` read-only (for example with nginx `root` or Caddy `file_server`), point the widget `url` at it and skip `docker compose`.
- **Port:** 8089. To change it, create a file `.env` next to `compose.yaml` with `DATA_PORT=9123`.
- **Access:** anyone who can reach the port can read the JSON files (image names, ink levels, device counts; no passwords). If Homepage uses host networking, `DATA_PORT=127.0.0.1:8089` keeps them private to the server; then use `http://127.0.0.1:8089/...` in the widget `url`.

## Settings

In `config.env`. A real environment variable with the same name overrides it.

| Setting | Default | Meaning |
|---|---|---|
| `CUP_URL` | `http://localhost:9000/api/v3/json` | Cup's JSON API |
| `OUTPUT_DIR` | `../data` | Where `updates.json` is written |
| `NTFY_URL` | empty (off) | ntfy topic URL for notifications |
| `NTFY_TOKEN` | empty | Access token, if your ntfy server needs one |
| `REMIND_HOURS` | `48` | Remind about pending updates this often, `0` = never |
| `QUIET_HOURS` | `22-8` | No reminders in these hours, empty = remind any time |

## Test

No output means success:

```bash
~/homepage-extra-widgets/cup-updates/cup-updates.py --no-notify
```

```bash
curl http://localhost:8089/updates.json
```

```json
{
  "count": 1,
  "checked": "2026-01-15T14:15:00+01:00",
  "updates": [
    { "name": "nginx", "label": "new build", "reference": "nginx:alpine" }
  ]
}
```

## CRON

**Suggested CRON:** `15,45 * * * *`

The script only reads what Cup already knows, so run it a few minutes after Cup refreshes.

This command adds the line to your crontab (running it again replaces it):

```bash
( crontab -l 2>/dev/null | grep -vF 'homepage-extra-widgets/cup-updates/cup-updates.py'; echo '15,45 * * * * "$HOME/homepage-extra-widgets/cup-updates/cup-updates.py" >> "$HOME/homepage-extra-widgets/cup-updates/cup-updates.log" 2>&1' ) | crontab -
```

If you cloned somewhere else, change the paths.

## services.yaml

Add to `services.yaml`, under one of your groups:

```yaml
- Services:
    - Cup:
        href: http://your-server:9000
        icon: sh-cup-updates-light.svg
        widget:
          type: customapi
          url: http://localhost:8089/updates.json
          refreshInterval: 300000
          display: dynamic-list
          mappings:
            items: updates
            name: name
            label: label
            limit: 6
```

### Optional: show when it was last checked

Use two widgets in one service. The second shows when the script last read Cup, so you notice if it stops running.

```yaml
- Services:
    - Cup:
        href: http://your-server:9000
        icon: sh-cup-updates-light.svg
        widgets:
          - type: customapi
            url: http://localhost:8089/updates.json
            refreshInterval: 300000
            display: dynamic-list
            mappings:
              items: updates
              name: name
              label: label
              limit: 6
          - type: customapi
            url: http://localhost:8089/updates.json
            refreshInterval: 300000
            mappings:
              - field: checked
                label: Checked
                format: relativeDate
```

## Notifications

Set `NTFY_URL` in `config.env`, for example `https://ntfy.sh/your-hard-to-guess-topic`. On a public server, anyone who knows the topic name can read it.

- The first run reports every pending update, later runs only new ones.
- Updates you have not applied are repeated every `REMIND_HOURS`, outside `QUIET_HOURS`. New updates are sent at any hour.
- The script remembers what it sent in `notified.json` next to it. Delete that file to get everything again.
- `--no-notify` writes the widget data only.

## Troubleshooting

See also the [main README](../README.md#troubleshooting).

| Message in `cup-updates.log` | Check |
|---|---|
| `cannot read Cup: ... Connection refused` | Is Cup running? Is the port in `CUP_URL` right? |
| `cannot read Cup: answer has no 'images' list` | `CUP_URL` must end in `/api/v3/json` |
| `ntfy failed` | `NTFY_URL` and `NTFY_TOKEN`. The script tries again next run |

## Updating

```bash
cd ~/homepage-extra-widgets && git pull
```

Your `config.env` stays as it is.

## Uninstall

```bash
crontab -l | grep -vF 'homepage-extra-widgets/cup-updates/cup-updates.py' | crontab -
```

Then delete `data/updates.json` and remove the service from `services.yaml`.

## License

[MIT](../LICENSE)

## More of my projects

[dev.rilke.io](https://dev.rilke.io)
