# camera-ptz

Home Assistant custom integration for IPC360 PC540 PTZ cameras (Puwell firmware, `ccddeeff` binary protocol). Provides a `pan_tilt_camera` HA integration with a Lovelace card and a standalone CLI.

## Architecture

```
custom_components/pan_tilt_camera/
├── __init__.py          # HA setup, service registration, Lovelace resource injection
├── ptz.py               # Protocol: build_packet() + async send_ptz()
├── const.py             # DOMAIN, ports, directions, vectors
├── config_flow.py       # UI flow for adding/reconfiguring cameras
├── cli_ptz.py           # Standalone CLI (wraps ptz.py via dynamic import)
├── manifest.json
├── services.yaml
├── strings.json / translations/en.json
└── www/
    └── pan-tilt-camera-card.js   # Lovelace web component
tests/
cli/
    mitm_capture.py      # ARP MITM sniffer (TUI, used for protocol reverse-engineering)
get_token.py             # Token extractor via ARP MITM
```

## Protocol

Binary PTZ command packet — 72 bytes over TCP, ports 23456 or 34567 (first that accepts):

| Offset | Size | Value |
|--------|------|-------|
| 0      | 4    | Magic: `ccddeeff` |
| 4      | 4    | `0x00004F77` |
| 8      | 4    | `1` |
| 12     | 4    | `72` (packet size) |
| 20     | 8    | Session token (8 bytes) |
| 28     | 4    | `1` |
| 40     | 4    | Pan (int32 LE, ±speed) |
| 44     | 4    | Tilt (int32 LE, ±speed) |
| 48     | 4    | Zoom (int32 LE, ±speed) |

All zeros for pan/tilt/zoom = stop. Diagonals set both pan and tilt simultaneously.

The session token is obtained via `get_token.py` (ARP MITM — captures a real app packet, extracts bytes 20–27).

## Development Environment

Docker devcontainer — `homeassistant/home-assistant:dev` image, container named `camera-ptz-dev`.

```bash
make start-dev-container   # Start or restart the container
make start-home-assistant  # Launch HA inside the container
make restart               # Both at once
make log-home-assistant    # Tail /config/home-assistant.log
make test                  # Run pytest inside the container
```

HA runs at `http://localhost:8123`. Pre-configured credentials: **admin / admin** (set by `.devcontainer/setup_ha_onboarding.py` on first container creation).

Environment variables for the MITM tools:
```bash
export MITM_PHONE_IP=192.168.x.x
export MITM_CAMERA_IP=192.168.x.x
```

## Running Tests

```bash
make test
```

Tests run inside the container with `PYTHONPATH=/config`. The test suite uses `pytest-homeassistant-custom-component`. Always run `make test`, never pytest directly from the host.

21 tests: 7 config-flow + 14 service/packet tests. All must pass before merging.

Key fixtures:
- `auto_enable_custom_integrations` (autouse) — required for HA to load custom integrations in tests
- `mock_config_entry` — camera at `192.168.1.100`, token `a26fd33b65c34d4a1`

## Service

```yaml
service: pan_tilt_camera.move
data:
  camera_ip: "192.168.x.x"
  direction: "up_right"   # left right up down up_left up_right down_left down_right zoom_in zoom_out stop
  speed: 20               # 1–100, default 10
```

## Lovelace Card

```yaml
type: custom:pan-tilt-camera-card
camera_ip: "192.168.x.x"
speed: 15
name: "Living Room PTZ"
show_zoom: true
```

3×3 directional grid (↖▲↗ / ◄◉► / ↙▼↘) + optional zoom row. The `◉` center button sends a stop. Press-and-hold triggers movement; release sends stop.

The card JS is served from `/pan_tilt_camera/pan-tilt-camera-card.js` and registered automatically as a Lovelace resource on first integration setup.

## CLI

```bash
sudo python3 custom_components/pan_tilt_camera/cli_ptz.py \
  --camera 192.168.x.x --token a26fd33b65c34d4a1 \
  move left --speed 30 --duration 1.0

sudo python3 custom_components/pan_tilt_camera/cli_ptz.py \
  --camera 192.168.x.x --token a26fd33b65c34d4a1 \
  interactive
```

Interactive mode: arrow keys pan/tilt, `z`/`x` zoom, `s` stop, `q` quit.

`cli_ptz.py` uses dynamic module loading (`importlib`) to import `ptz.py` while bypassing its relative imports (the module belongs to the HA package but needs to run standalone).

## Important Implementation Notes

- **`hass.http` guard** — `async_setup` wraps the static path + `add_extra_js_url` calls with `if hass.http is not None` because HTTP is not initialized in the test environment.
- **Lovelace resource timing** — Resource registration waits for `EVENT_HOMEASSISTANT_STARTED` if HA is still booting; otherwise uses `async_create_task` directly.
- **Options flow token validation** — Only checks length (16 chars), not hex validity, intentionally.
- **Auth storage format** — `.devcontainer/setup_ha_onboarding.py` stores bcrypt hashes base64-encoded (`base64.b64encode(bcrypt.hashpw(...))`) as HA's auth provider decodes before checking (`base64.b64decode(found["password"])`).
- **`already_configured`** — Config flow uses `async_abort(reason="already_configured")`, not a form error.
