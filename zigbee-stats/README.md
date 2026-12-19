# Zigbee stats widget

Shows how many devices are in your Zigbee2MQTT network, how many are routers and end devices, and how many have a weak link.

```
Devices   Router   End device   LQI <50
   9         3          6           2
```

The script only reads Zigbee2MQTT's files. It does not connect to MQTT and changes nothing.

## Requirements

- Zigbee2MQTT on the same machine, and its data folder (with `database.db` and `state.json`) readable by your user. With Docker, this is the host folder mounted into the container
- Python 3, cron, Homepage
- Docker for the small web server (or your own web server, see the [main README](../README.md#the-web-server))

`database.db` and `state.json` are Zigbee2MQTT's internal files, so a future Zigbee2MQTT version could change them.

## Install

Get the files (skip if you already cloned them for another widget):

```bash
git clone https://github.com/vectorrilke/homepage-extra-widgets.git ~/homepage-extra-widgets
```

Create your settings file, then set `Z2M_DATA_DIR` in it:

```bash
cp ~/homepage-extra-widgets/zigbee-stats/config.env.example ~/homepage-extra-widgets/zigbee-stats/config.env
```

Start the web server (skip if it is already running):

```bash
cd ~/homepage-extra-widgets && docker compose up -d
```

## Settings

In `config.env`. A real environment variable with the same name overrides it.

| Setting | Default | Meaning |
|---|---|---|
| `Z2M_DATA_DIR` | none, **required** | Zigbee2MQTT data folder |
| `LQI_LIMIT` | `50` | Link quality below this counts as weak |
| `OUTPUT_DIR` | `../data` | Where `zigbee.json` is written |

## Test

No output means success:

```bash
~/homepage-extra-widgets/zigbee-stats/zigbee-stats.py
```

```bash
curl http://localhost:8089/zigbee.json
```

```json
{
  "devices": 9,
  "routers": 3,
  "end_devices": 6,
  "low_lqi": 2,
  "updated": "2026-01-15T14:20:00+01:00"
}
```

The coordinator is not counted.

## Cron

Suggested: every 10 minutes, `*/10 * * * *`.

This command adds the line to your crontab (running it again replaces it):

```bash
( crontab -l 2>/dev/null | grep -vF 'homepage-extra-widgets/zigbee-stats/zigbee-stats.py'; echo '*/10 * * * * "$HOME/homepage-extra-widgets/zigbee-stats/zigbee-stats.py" >> "$HOME/homepage-extra-widgets/zigbee-stats/zigbee-stats.log" 2>&1' ) | crontab -
```

If you cloned somewhere else, change the paths.

## Homepage

Add to `services.yaml`, under one of your groups:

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

If you change `LQI_LIMIT`, change the label too.

### Optional: show when it was last updated

The default layout shows at most four values, so this version uses a list:

```yaml
        widget:
          type: customapi
          url: http://localhost:8089/zigbee.json
          refreshInterval: 300000
          display: list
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
            - field: updated
              label: Updated
              format: relativeDate
```

## Troubleshooting

See also the [main README](../README.md#troubleshooting).

| Symptom | Check |
|---|---|
| `cannot read the device database` in the log | `Z2M_DATA_DIR` is wrong, or your user may not read the folder |
| LQI count is always 0 | `state.json` must exist and contain `linkquality`. Devices that have not reported it are not counted |

## Uninstall

```bash
crontab -l | grep -vF 'homepage-extra-widgets/zigbee-stats/zigbee-stats.py' | crontab -
```

Then delete `data/zigbee.json` and remove the service from `services.yaml`.
