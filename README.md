# Pan Tilt IPC360 camera

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

A Home Assistant custom component PTZ pour caméra IPC360.

![img.png](docs/img.png)

## Features
## Installation

### HACS (recommended)

1. Open HACS in your Home Assistant instance
2. Go to **Integrations**
3. Click the three-dot menu and select **Custom repositories**
4. Add this repository URL with category **Integration**
5. Search for **Pan Tilt camera** and install it
6. Restart Home Assistant


### How to get camera token

On your own desktop, launch `sudo get_token.py --camera 192.168.1.57 --router 192.168.1.1` 
```
Resolving MACs on en0...
  camera  192.168.x.x   xx:xx:xx:xx:xx:xx
  router  192.168.x.x   xx:xx:xx:xx:xx:xx
  us      xx:xx:xx:xx:xx:xx

Waiting for PTZ traffic (timeout: 60s)...
→ Open IPC360 app and move the camera now


SESSION_TOKEN = <REDACTED>

Restoring ARP tables...
Done.

```

### Manual

1. Copy the `custom_component/pan_tilt_camera` directory into your `<config>/custom_components/` folder
2. Restart Home Assistant

## Configuration

After installation, add the integration via **Settings → Devices & Services → Add Integration → HA Group Access**.


## Development

This integration is developed and tested inside a devcontainer. See [CLAUDE.md](CLAUDE.md) for available `make` commands.
