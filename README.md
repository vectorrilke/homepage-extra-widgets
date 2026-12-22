# Homepage widgets
### **Zigbee2MQTT, Cup and printer ink stats widgets for [Homepage](https://gethomepage.dev) by GetHomepage.dev.**

&nbsp;

Collection of python scripts that add widgets to [Homepage](https://gethomepage.dev) for services that have no widget support. 

When I set up my homelab quite recently and chose *Homepage* as a *landing page*, it bothered me that there is no support **[Zigbee2MQTT](https://github.com/Koenkk/zigbee2mqtt)** docker container. I also quite enjoy **[Cup](https://github.com/sergi0g/cup)** service for simple check for available docker updates so it was logical to widgetize it too. And finally for **Printer support**, I was just caught up in playful mood. I used Claude to "anonymize" my scripts and prepare them for use by other people since I thought they may come handy to others and therefore wanted to share my work.

- **[Zigbee2MQTT](#zigbee2mqtt)**
  - Shows: number of devices, routers, end devices and weak links
  - Needs: Zigbee2MQTT's data folder on the same machine
- **[Cup updates](#cup-updates)**
  - Shows: Docker images with an update available, optional [ntfy](https://ntfy.sh) notifications
  - Needs: [Cup](https://github.com/sergi0g/cup) running as a server
- **[Printer ink](#printer-ink)**
  - Shows: ink or toner level of each cartridge
  - Needs: a network printer with SNMP, the `snmp` package

## Requisites

- Homepage
- Python 3 (tested with 3.13)
- A web server for the JSON files (the included one needs Docker)


### The web server
Homepage's `customapi` widget reads a URL, so the JSON files have to be served over HTTP. One small nginx container does that for all widgets:
```bash
cd ~/homepage-extra-widgets && docker compose up -d
```
> [!NOTE]  
> - **Existing web server:** the container only serves static files, so any HTTP server can replace it. Expose `data/` read-only (for example with nginx `root` or Caddy `file_server`), point the widget `url` at it and skip `docker compose`.
> - **Port:** 8089. To change it, create a file `.env` next to `compose.yaml` with `DATA_PORT=9123`.
> - **Access:** anyone who can reach the port can read the JSON files (image names, ink levels, device counts; no passwords). If Homepage uses host networking, `DATA_PORT=127.0.0.1:8089` keeps them private to the server; then use `http://127.0.0.1:8089/...` in the widget `url`.

&nbsp;

## Zigbee2MQTT

![Zigbee2MQTT widget](images/zigbee2mqtt.png)

Script [`zigbee2mqtt.py`](zigbee2mqtt/zigbee2mqtt.py) writes `data/zigbee.json`.

**[Full instructions & suggested setup](zigbee2mqtt/README.md)**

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

**Settings** (`zigbee2mqtt/config.env`)

| Setting | Default | Description |
|---|---|---|
| `Z2M_DATA_DIR` | **required** | Zigbee2MQTT data folder |
| `LQI_LIMIT` | `50` | Link quality below this counts as weak |
| `OUTPUT_DIR` | `../data` | `zigbee.json` output location |

**Suggested CRON:** `*/10 * * * *`

&nbsp;

## Cup updates

![Cup updates widget](images/cup-updates.png)

Script [`cup-updates.py`](cup-updates/cup-updates.py) writes `data/updates.json`. 

I use script to send notifications via **[ntfy](https://github.com/binwiederhier/ntfy)** for updates, so that's included too.

**[Full instructions & suggested setup](cup-updates/README.md)**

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

| Setting | Default | Description |
|---|---|---|
| `CUP_URL` | `http://localhost:9000/api/v3/json` | Cup's JSON API |
| `OUTPUT_DIR` | `../data` | `updates.json` output location |
| `NTFY_URL` | empty (off) | ntfy topic URL for notifications |
| `NTFY_TOKEN` | empty | ntfy access token, if needed |
| `REMIND_HOURS` | `48` | repeat pending updates this often, `0` = never |
| `QUIET_HOURS` | `22-8` | no reminders in these hours |

**Suggested CRON:** set cron few minutes after Cup runs, if Cup is set to `10,40 * * * *`, then widget script in crontable `15,45 * * * *`

&nbsp; 

## Printer ink

![Printer ink widget](images/printer-ink.png)

Script [`printer-ink.py`](printer-ink/printer-ink.py) writes `data/printer.json`. Requires `snmp`.

**[Full instructions & suggested setup](printer-ink/README.md)**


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

| Setting | Default | Description |
|---|---|---|
| `PRINTER_HOST` | **required** | printer's hostname or IP address |
| `SNMP_COMMUNITY` | `public` | SNMP read community |
| `OUTPUT_DIR` | `../data` | `printer.json` output location |

**Suggested CRON:** `20,50 * * * *`

&nbsp;

## Troubleshooting

> **Homepage shows an API error**
>  - On the server: `curl http://localhost:8089/<name>.json`
>
> **`curl` works, Homepage still fails**
>  - `localhost` works only if Homepage uses `network_mode: host`. Otherwise use your server's IP address in the widget `url` (and don't bind the port to `127.0.0.1`)
>
> **404 Not Found**
>  - The script has not run successfully yet. Run it by hand and read its message
>
> **Values never change**
>  - Read the log in the widget's folder, and check `crontab -l`
>
> **Works by hand, not from cron**
>  - Cron has a bare environment. Put settings in `config.env`, not in your shell profile

## License

[MIT](LICENSE)

## More of my projects

[dev.rilke.io](https://dev.rilke.io)
