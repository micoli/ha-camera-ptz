from __future__ import annotations

import pathlib
import logging

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME, EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
import homeassistant.helpers.config_validation as cv

from .const import (
    CONF_ONVIF_PROFILE,
    CONF_PASSWORD,
    CONF_PROTOCOL,
    CONF_TOKEN,
    CONF_USERNAME,
    DEFAULT_ONVIF_PROFILE,
    DEFAULT_SPEED,
    DIRECTION_VECTORS,
    DIRECTIONS,
    DOMAIN,
    PROTOCOL_ONVIF,
)

_LOGGER = logging.getLogger(__name__)

SERVICE_MOVE = "move"
ATTR_CAMERA_NAME = "camera_name"

SERVICE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_CAMERA_NAME): cv.string,
        vol.Required("direction"): vol.In(DIRECTIONS),
        vol.Optional("speed", default=DEFAULT_SPEED): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=100)
        ),
    }
)

_CARD_URL = f"/{DOMAIN}/pan-tilt-camera-card.js"


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    hass.data.setdefault(DOMAIN, {})
    if hass.http is not None:
        www_path = pathlib.Path(__file__).parent / "www"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(f"/{DOMAIN}", str(www_path), cache_headers=False)]
        )
    websocket_api.async_register_command(hass, ws_list_cameras)
    return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/cameras"})
@websocket_api.async_response
async def ws_list_cameras(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict,
) -> None:
    cameras = [
        {"name": data.get(CONF_NAME) or data[CONF_HOST]}
        for data in hass.data.get(DOMAIN, {}).values()
        if isinstance(data, dict) and CONF_HOST in data
    ]
    connection.send_result(msg["id"], cameras)


async def _register_lovelace_resource(hass: HomeAssistant) -> None:
    try:
        lovelace = hass.data.get(LOVELACE_DATA)
        if lovelace is None:
            return
        resources = lovelace.resources
        if any(r.get("url") == _CARD_URL for r in (resources.async_items() or [])):
            return
        await resources.async_create_item({"res_type": "module", "url": _CARD_URL})
        _LOGGER.debug("Registered Lovelace resource: %s", _CARD_URL)
    except Exception as err:
        _LOGGER.warning("Could not register Lovelace resource: %s", err)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = dict(entry.data)

    if not hass.services.has_service(DOMAIN, SERVICE_MOVE):
        hass.services.async_register(
            DOMAIN, SERVICE_MOVE, _handle_move, schema=SERVICE_SCHEMA
        )

    await hass.config_entries.async_forward_entry_setups(entry, [])

    if hass.is_running:
        hass.async_create_task(_register_lovelace_resource(hass))
    else:
        hass.bus.async_listen_once(
            EVENT_HOMEASSISTANT_STARTED,
            lambda _: hass.async_create_task(_register_lovelace_resource(hass)),
        )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, [])
    hass.data[DOMAIN].pop(entry.entry_id, None)
    if not hass.data[DOMAIN]:
        hass.services.async_remove(DOMAIN, SERVICE_MOVE)
    return unload_ok


def _camera_name(data: dict) -> str:
    return data.get(CONF_NAME) or data.get(CONF_HOST, "")


def _find_camera(hass: HomeAssistant, camera_name: str) -> dict | None:
    for entry_data in hass.data.get(DOMAIN, {}).values():
        if isinstance(entry_data, dict) and _camera_name(entry_data) == camera_name:
            return entry_data
    return None


async def _handle_move(call: ServiceCall) -> None:
    camera_name: str = call.data[ATTR_CAMERA_NAME]
    direction: str = call.data["direction"]
    speed: int = call.data["speed"]

    entry_data = _find_camera(call.hass, camera_name)
    if entry_data is None:
        raise ServiceValidationError(
            f"No camera configured with name '{camera_name}'",
            translation_domain=DOMAIN,
            translation_key="camera_not_found",
        )

    host: str = entry_data[CONF_HOST]
    vec = DIRECTION_VECTORS[direction]
    protocol = entry_data.get(CONF_PROTOCOL, "tcp")

    try:
        if protocol == PROTOCOL_ONVIF:
            from .ptz_onvif_yoose import send_ptz  # noqa: PLC0415

            pan  = vec[0] * speed / 100.0
            tilt = vec[1] * speed / 100.0
            zoom = vec[2] * speed / 100.0
            profile = entry_data.get(CONF_ONVIF_PROFILE, DEFAULT_ONVIF_PROFILE)
            _LOGGER.info(
                "PTZ ONVIF: camera=%s direction=%s speed=%d (pan=%.2f tilt=%.2f zoom=%.2f)",
                camera_name, direction, speed, pan, tilt, zoom,
            )
            await send_ptz(
                host,
                entry_data.get(CONF_USERNAME, "admin"),
                entry_data.get(CONF_PASSWORD, ""),
                profile,
                pan, tilt, zoom,
            )
        else:
            from .ptz_tcp_ipc360 import send_ptz  # noqa: PLC0415

            token = bytes.fromhex(entry_data[CONF_TOKEN])
            pan, tilt, zoom = (v * speed for v in vec)
            _LOGGER.info(
                "PTZ TCP: camera=%s direction=%s speed=%d (pan=%d tilt=%d zoom=%d)",
                camera_name, direction, speed, pan, tilt, zoom,
            )
            await send_ptz(host, token, pan, tilt, zoom)

    except RuntimeError as exc:
        _LOGGER.error("PTZ send failed: %s", exc)
        raise ServiceValidationError(
            str(exc),
            translation_domain=DOMAIN,
            translation_key="send_failed",
        ) from exc

    _LOGGER.debug("PTZ move sent successfully to camera '%s'", camera_name)
