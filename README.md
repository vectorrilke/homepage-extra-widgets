# Homepage extra widgets

Small scripts that add widgets to [Homepage](https://gethomepage.dev) for things it has no built-in widget for. This is an unofficial project, not part of Homepage.

The widgets are independent: **pick the one you want and ignore the rest.**

| Widget | What it shows | What it needs |
|---|---|---|
| [Cup updates](cup-updates/) | Docker images with an update available, optional [ntfy](https://ntfy.sh) notifications | [Cup](https://github.com/sergi0g/cup) running as a server |
| [Printer ink](printer-ink/) | Ink or toner level of each cartridge | A network printer with SNMP, the `snmpwalk` command |
| [Zigbee stats](zigbee-stats/) | Number of devices, routers, end devices and weak links | Zigbee2MQTT's data folder on the same machine |

Each widget's README takes you from download to a working widget.

## How it works

```
cron -> script -> data/*.json -> small web server :8089 -> Homepage customapi widget
```

The scripts run from cron directly on your server, not in a container. Homepage's `customapi` widget can only read a URL, so something has to serve the JSON files over HTTP.

You also need: Linux with cron, Git, Python 3 (tested with 3.13, standard library only).

## The web server

One small nginx container serves `data/` for all widgets:

```bash
cd ~/homepage-extra-widgets && docker compose up -d
```

- **Already have a web server?** Serve the `data/` folder with it and skip this.
- **Port:** 8089. To change it, create a file `.env` next to `compose.yaml` with `DATA_PORT=9123`.
- **Access:** anyone who can reach the port can read the JSON files (image names, ink levels, device counts; no passwords). If Homepage uses host networking, `DATA_PORT=127.0.0.1:8089` keeps them private to the server; then use `http://127.0.0.1:8089/...` in the widget `url`.

## Troubleshooting

| Problem | Check |
|---|---|
| Homepage shows an API error | On the server: `curl http://localhost:8089/<name>.json` |
| `curl` works, Homepage still fails | `localhost` works only if Homepage uses `network_mode: host`. Otherwise use your server's IP address in the widget `url` (and don't bind the port to `127.0.0.1`) |
| 404 Not Found | The script has not run successfully yet. Run it by hand and read its message |
| Values never change | Read the log in the widget's folder, and check `crontab -l` |
| Works by hand, not from cron | Cron has a bare environment. Put settings in `config.env`, not in your shell profile |

## Updating

```bash
cd ~/homepage-extra-widgets && git pull
```

Your `config.env` files stay as they are.

## Adding your own widget

1. Make a folder with one script that needs nothing but the standard library.
2. Have it write one JSON file into `data/`: write to a temporary file, then rename it. On failure, leave the old file and print one line.
3. Add a `config.env.example` and a README in the same shape as the others.

## License

[MIT](LICENSE)

## More of my projects

[dev.rilke.io](https://dev.rilke.io)
