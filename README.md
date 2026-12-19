# Homepage extra widgets

Small scripts that add widgets to [Homepage](https://gethomepage.dev) for things it has no built-in widget for. This is an unofficial project, not part of Homepage.

The widgets are independent: **pick the one you want and ignore the rest.**

- **[Cup updates](#cup-updates)**
  - Shows: Docker images with an update available, optional [ntfy](https://ntfy.sh) notifications
  - Needs: [Cup](https://github.com/sergi0g/cup) running as a server
- **[Printer ink](#printer-ink)**
  - Shows: ink or toner level of each cartridge
  - Needs: a network printer with SNMP, the `snmpwalk` command
- **[Zigbee stats](#zigbee-stats)**
  - Shows: number of devices, routers, end devices and weak links
  - Needs: Zigbee2MQTT's data folder on the same machine

## Cup updates

![Cup updates widget](images/cup-updates.png)

Script [`cup-updates.py`](cup-updates/cup-updates.py) writes `data/updates.json`. [Full instructions](cup-updates/README.md)

**JSON**

```json
{
  "count": 1,
  "checked": "2026-01-15T14:15:00+01:00",
  "updates": [
    { "name": "nginx", "label": "new build", "reference": "nginx:alpine" }
  ]
}
```

**services.yaml**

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

**Settings** (`cup-updates/config.env`)

| Setting | Default | Meaning |
|---|---|---|
| `CUP_URL` | `http://localhost:9000/api/v3/json` | Cup's JSON API |
| `OUTPUT_DIR` | `../data` | Where `updates.json` is written |
| `NTFY_URL` | empty (off) | ntfy topic URL for notifications |
| `NTFY_TOKEN` | empty | ntfy access token, if needed |
| `REMIND_HOURS` | `48` | Repeat pending updates this often, `0` = never |
| `QUIET_HOURS` | `22-8` | No reminders in these hours |

**Cron**, twice an hour:

```bash
( crontab -l 2>/dev/null | grep -vF 'homepage-extra-widgets/cup-updates/cup-updates.py'; echo '15,45 * * * * "$HOME/homepage-extra-widgets/cup-updates/cup-updates.py" >> "$HOME/homepage-extra-widgets/cup-updates/cup-updates.log" 2>&1' ) | crontab -
```

## Printer ink

![Printer ink widget](images/printer-ink.png)

Script [`printer-ink.py`](printer-ink/printer-ink.py) writes `data/printer.json`. [Full instructions](printer-ink/README.md)

**JSON**

```json
{
  "updated": "2026-01-15T14:20:00+01:00",
  "B": "8%",
  "C": "72%",
  "M": "69%",
  "Y": "69%"
}
```

A level the printer does not report is `N/A`.

**services.yaml**

```yaml
- Smarthome:
    - Printer:
        href: http://printer.local
        icon: mdi-printer
        widget:
          type: customapi
          url: http://localhost:8089/printer.json
          refreshInterval: 1800000
          mappings:
            - field: B
              label: B
              format: text
            - field: C
              label: C
              format: text
            - field: M
              label: M
              format: text
            - field: Y
              label: Y
              format: text
```

**Settings** (`printer-ink/config.env`)

| Setting | Default | Meaning |
|---|---|---|
| `PRINTER_HOST` | **required** | Printer's hostname or IP address |
| `SNMP_COMMUNITY` | `public` | SNMP read community |
| `OUTPUT_DIR` | `../data` | Where `printer.json` is written |

**Cron**, twice an hour:

```bash
( crontab -l 2>/dev/null | grep -vF 'homepage-extra-widgets/printer-ink/printer-ink.py'; echo '20,50 * * * * "$HOME/homepage-extra-widgets/printer-ink/printer-ink.py" >> "$HOME/homepage-extra-widgets/printer-ink/printer-ink.log" 2>&1' ) | crontab -
```

## Zigbee stats

![Zigbee stats widget](images/zigbee-stats.png)

Script [`zigbee-stats.py`](zigbee-stats/zigbee-stats.py) writes `data/zigbee.json`. [Full instructions](zigbee-stats/README.md)

**JSON**

```json
{
  "devices": 9,
  "routers": 3,
  "end_devices": 6,
  "low_lqi": 2,
  "updated": "2026-01-15T14:20:00+01:00"
}
```

**services.yaml**

```yaml
- Smarthome:
    - Zigbee2MQTT:
        href: http://your-server:8080
        icon: sh-zigbee2mqtt-light.svg
        widget:
          type: customapi
          url: http://localhost:8089/zigbee.json
          refreshInterval: 300000
          display: block
          mappings:
            - field: devices
              label: Devices
              format: number
            - field: routers
              label: Router
              format: number
            - field: end_devices
              label: End device
              format: number
            - field: low_lqi
              label: LQI <50
              format: number
```

**Settings** (`zigbee-stats/config.env`)

| Setting | Default | Meaning |
|---|---|---|
| `Z2M_DATA_DIR` | **required** | Zigbee2MQTT data folder |
| `LQI_LIMIT` | `50` | Link quality below this counts as weak |
| `OUTPUT_DIR` | `../data` | Where `zigbee.json` is written |

**Cron**, every 10 minutes:

```bash
( crontab -l 2>/dev/null | grep -vF 'homepage-extra-widgets/zigbee-stats/zigbee-stats.py'; echo '*/10 * * * * "$HOME/homepage-extra-widgets/zigbee-stats/zigbee-stats.py" >> "$HOME/homepage-extra-widgets/zigbee-stats/zigbee-stats.log" 2>&1' ) | crontab -
```

## Requisites

```
cron -> script -> data/*.json -> web server :8089 -> Homepage customapi widget
```

- Homepage
- Linux with cron
- Git
- Python 3 (tested with 3.13, standard library only)
- A web server for the JSON files (the included one needs Docker)

### The web server

Homepage's `customapi` widget reads a URL, so the JSON files have to be served over HTTP. One small nginx container does that for all widgets:

```bash
cd ~/homepage-extra-widgets && docker compose up -d
```

- **Already have a web server?** Serve the `data/` folder with it and skip this.
- **Port:** 8089. To change it, create a file `.env` next to `compose.yaml` with `DATA_PORT=9123`.
- **Access:** anyone who can reach the port can read the JSON files (image names, ink levels, device counts; no passwords). If Homepage uses host networking, `DATA_PORT=127.0.0.1:8089` keeps them private to the server; then use `http://127.0.0.1:8089/...` in the widget `url`.

### Troubleshooting

| Problem | Check |
|---|---|
| Homepage shows an API error | On the server: `curl http://localhost:8089/<name>.json` |
| `curl` works, Homepage still fails | `localhost` works only if Homepage uses `network_mode: host`. Otherwise use your server's IP address in the widget `url` (and don't bind the port to `127.0.0.1`) |
| 404 Not Found | The script has not run successfully yet. Run it by hand and read its message |
| Values never change | Read the log in the widget's folder, and check `crontab -l` |
| Works by hand, not from cron | Cron has a bare environment. Put settings in `config.env`, not in your shell profile |

### Updating

```bash
cd ~/homepage-extra-widgets && git pull
```

Your `config.env` files stay as they are.

## License

[MIT](LICENSE)

## More of my projects

[dev.rilke.io](https://dev.rilke.io)
