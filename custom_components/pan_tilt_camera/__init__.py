from __future__ import annotations

import pathlib
import logging

import voluptuous as vol
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
import homeassistant.helpers.config_validation as cv

from .const import (
    CONF_TOKEN,
    DEFAULT_SPEED,
    DIRECTION_VECTORS,
    DIRECTIONS,
    DOMAIN,
)
from .ptz import send_ptz

_LOGGER = logging.getLogger(__name__)

SERVICE_MOVE = "move"

ATTR_CAMERA_IP = "camera_ip"

SERVICE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_CAMERA_IP): cv.string,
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
    return True


async def _register_lovelace_resource(hass: HomeAssistant) -> None:
    """Add the card JS to Lovelace resources if not already present."""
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

    if hass.is_running:
        hass.async_create_task(_register_lovelace_resource(hass))
    else:
        hass.bus.async_listen_once(
            EVENT_HOMEASSISTANT_STARTED,
            lambda _: hass.async_create_task(_register_lovelace_resource(hass)),
        )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data[DOMAIN].pop(entry.entry_id, None)
    if not hass.data[DOMAIN]:
        hass.services.async_remove(DOMAIN, SERVICE_MOVE)
    return True



def _find_camera(hass: HomeAssistant, camera_ip: str) -> dict | None:
    for entry_data in hass.data.get(DOMAIN, {}).values():
        if isinstance(entry_data, dict) and entry_data.get(CONF_HOST) == camera_ip:
            return entry_data
    return None


async def _handle_move(call: ServiceCall) -> None:
    camera_ip: str = call.data[ATTR_CAMERA_IP]
    direction: str = call.data["direction"]
    speed: int = call.data["speed"]

    entry_data = _find_camera(call.hass, camera_ip)
    if entry_data is None:
        raise ServiceValidationError(
            f"No camera configured for {camera_ip}",
            translation_domain=DOMAIN,
            translation_key="camera_not_found",
        )

    token = bytes.fromhex(entry_data[CONF_TOKEN])
    vec = DIRECTION_VECTORS[direction]
    pan, tilt, zoom = (v * speed for v in vec)

    _LOGGER.info(
        "PTZ move: camera=%s direction=%s speed=%d (pan=%d tilt=%d zoom=%d)",
        camera_ip, direction, speed, pan, tilt, zoom,
    )
    try:
        await send_ptz(camera_ip, token, pan, tilt, zoom)
    except RuntimeError as exc:
        _LOGGER.error("PTZ send failed: %s", exc)
        raise ServiceValidationError(
            str(exc),
            translation_domain=DOMAIN,
            translation_key="send_failed",
        ) from exc
    _LOGGER.debug("PTZ move sent successfully to %s", camera_ip)
