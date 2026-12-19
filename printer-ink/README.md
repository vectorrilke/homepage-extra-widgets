# Printer ink widget

Shows the ink or toner level of each cartridge in your network printer.

![Printer ink widget](../images/printer-ink.png)

It reads the standard "printer supplies" SNMP table (Printer-MIB), so it is not tied to one brand. It has been tested with one Epson inkjet.

## Requisites

- A network printer with SNMP v2c enabled (look in the printer's web settings)
- `snmp` (the `snmpwalk` command):

  ```bash
  sudo apt install snmp
  ```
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

Create your settings file, then set `PRINTER_HOST` in it:

```bash
cp ~/homepage-extra-widgets/printer-ink/config.env.example ~/homepage-extra-widgets/printer-ink/config.env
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
| `PRINTER_HOST` | none, **required** | Printer's hostname or IP address |
| `SNMP_COMMUNITY` | `public` | SNMP read community |
| `OUTPUT_DIR` | `../data` | Where `printer.json` is written |

## Test

With the printer switched on. No output means success:

```bash
~/homepage-extra-widgets/printer-ink/printer-ink.py
```

```bash
curl http://localhost:8089/printer.json
```

```json
{
  "updated": "2026-01-15T14:20:00+01:00",
  "B": "8%",
  "C": "72%",
  "M": "69%",
  "Y": "69%"
}
```

A cartridge whose level the printer does not report shows `N/A`.

**Check your names.** Each cartridge is stored under the first letter of the name your printer reports. If two cartridges start with the same letter (say "Black" and "Blue"), both use their full name. Use whatever you see in the JSON as `field` in the widget.

## CRON

**Suggested CRON:** `20,50 * * * *`

This command adds the line to your crontab (running it again replaces it):

```bash
( crontab -l 2>/dev/null | grep -vF 'homepage-extra-widgets/printer-ink/printer-ink.py'; echo '20,50 * * * * "$HOME/homepage-extra-widgets/printer-ink/printer-ink.py" >> "$HOME/homepage-extra-widgets/printer-ink/printer-ink.log" 2>&1' ) | crontab -
```

If you cloned somewhere else, change the paths.

## services.yaml

Add to `services.yaml`, under one of your groups:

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

The default layout shows at most four values. With more cartridges, add `display: list`.

### Optional: show when it was last updated

A sleeping or switched-off printer does not answer, and the widget keeps the last values. This version shows their age:

```yaml
        widget:
          type: customapi
          url: http://localhost:8089/printer.json
          refreshInterval: 1800000
          display: list
          mappings:
            - field: B
              label: Black
              format: text
            - field: C
              label: Cyan
              format: text
            - field: M
              label: Magenta
              format: text
            - field: Y
              label: Yellow
              format: text
            - field: updated
              label: Updated
              format: relativeDate
```

## Troubleshooting

See also the [main README](../README.md#troubleshooting).

| Symptom | Check |
|---|---|
| `no answer from ...` in the log | Printer off or asleep (normal now and then), wrong `PRINTER_HOST`, SNMP disabled, or wrong community |
| `did not return supply levels` | The printer does not support Printer-MIB over SNMP |
| Widget shows `N/A` | The printer does not report a level for that cartridge |
| Widget shows `-` | `field` does not match a name in `printer.json` |

## Updating

```bash
cd ~/homepage-extra-widgets && git pull
```

Your `config.env` stays as it is.

## Uninstall

```bash
crontab -l | grep -vF 'homepage-extra-widgets/printer-ink/printer-ink.py' | crontab -
```

Then delete `data/printer.json` and remove the service from `services.yaml`.

## License

[MIT](../LICENSE)

## More of my projects

[dev.rilke.io](https://dev.rilke.io)
