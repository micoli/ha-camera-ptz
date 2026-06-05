import struct
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.pan_tilt_camera.const import DOMAIN
from custom_components.pan_tilt_camera.ptz import build_packet, send_ptz

PATCH_SEND = "custom_components.pan_tilt_camera._handle_move.__globals__"
TOKEN_HEX = "a26fd13f65c32b91"
TOKEN_BYTES = bytes.fromhex(TOKEN_HEX)
CAMERA_IP = "192.168.1.100"


# ── build_packet unit tests (no HA needed) ─────────────────────────────────

def test_packet_length():
    pkt = build_packet(TOKEN_BYTES, 0, 0, 0)
    assert len(pkt) == 72


def test_packet_magic_header():
    pkt = build_packet(TOKEN_BYTES, 0, 0, 0)
    assert pkt[0:4] == bytes.fromhex("ccddeeff")


def test_packet_token():
    pkt = build_packet(TOKEN_BYTES, 0, 0, 0)
    assert pkt[20:28] == TOKEN_BYTES


def test_packet_pan():
    pkt = build_packet(TOKEN_BYTES, pan=-20, tilt=0, zoom=0)
    assert struct.unpack_from("<i", pkt, 40)[0] == -20


def test_packet_tilt():
    pkt = build_packet(TOKEN_BYTES, pan=0, tilt=15, zoom=0)
    assert struct.unpack_from("<i", pkt, 44)[0] == 15


def test_packet_zoom():
    pkt = build_packet(TOKEN_BYTES, pan=0, tilt=0, zoom=50)
    assert struct.unpack_from("<i", pkt, 48)[0] == 50


def test_packet_stop_all_zero():
    pkt = build_packet(TOKEN_BYTES, 0, 0, 0)
    assert struct.unpack_from("<i", pkt, 40)[0] == 0
    assert struct.unpack_from("<i", pkt, 44)[0] == 0
    assert struct.unpack_from("<i", pkt, 48)[0] == 0


# ── service call integration tests ────────────────────────────────────────

async def _setup(hass: HomeAssistant, mock_config_entry):
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()


async def test_service_move_left(hass: HomeAssistant, mock_config_entry):
    await _setup(hass, mock_config_entry)

    with patch(
        "custom_components.pan_tilt_camera.send_ptz", new=AsyncMock()
    ) as mock_send:
        await hass.services.async_call(
            DOMAIN,
            "move",
            {"camera_ip": CAMERA_IP, "direction": "left", "speed": 20},
            blocking=True,
        )

    mock_send.assert_called_once_with(CAMERA_IP, TOKEN_BYTES, -20, 0, 0)


async def test_service_move_right(hass: HomeAssistant, mock_config_entry):
    await _setup(hass, mock_config_entry)

    with patch(
        "custom_components.pan_tilt_camera.send_ptz", new=AsyncMock()
    ) as mock_send:
        await hass.services.async_call(
            DOMAIN,
            "move",
            {"camera_ip": CAMERA_IP, "direction": "right", "speed": 10},
            blocking=True,
        )

    mock_send.assert_called_once_with(CAMERA_IP, TOKEN_BYTES, 10, 0, 0)


async def test_service_move_up(hass: HomeAssistant, mock_config_entry):
    await _setup(hass, mock_config_entry)

    with patch(
        "custom_components.pan_tilt_camera.send_ptz", new=AsyncMock()
    ) as mock_send:
        await hass.services.async_call(
            DOMAIN,
            "move",
            {"camera_ip": CAMERA_IP, "direction": "up", "speed": 30},
            blocking=True,
        )

    mock_send.assert_called_once_with(CAMERA_IP, TOKEN_BYTES, 0, 30, 0)


async def test_service_move_zoom_in(hass: HomeAssistant, mock_config_entry):
    await _setup(hass, mock_config_entry)

    with patch(
        "custom_components.pan_tilt_camera.send_ptz", new=AsyncMock()
    ) as mock_send:
        await hass.services.async_call(
            DOMAIN,
            "move",
            {"camera_ip": CAMERA_IP, "direction": "zoom_in", "speed": 50},
            blocking=True,
        )

    mock_send.assert_called_once_with(CAMERA_IP, TOKEN_BYTES, 0, 0, 50)


async def test_service_move_stop(hass: HomeAssistant, mock_config_entry):
    await _setup(hass, mock_config_entry)

    with patch(
        "custom_components.pan_tilt_camera.send_ptz", new=AsyncMock()
    ) as mock_send:
        await hass.services.async_call(
            DOMAIN,
            "move",
            {"camera_ip": CAMERA_IP, "direction": "stop", "speed": 10},
            blocking=True,
        )

    mock_send.assert_called_once_with(CAMERA_IP, TOKEN_BYTES, 0, 0, 0)


async def test_service_unknown_camera(hass: HomeAssistant, mock_config_entry):
    await _setup(hass, mock_config_entry)

    with pytest.raises(Exception):
        await hass.services.async_call(
            DOMAIN,
            "move",
            {"camera_ip": "10.0.0.99", "direction": "left", "speed": 10},
            blocking=True,
        )


async def test_service_default_speed(hass: HomeAssistant, mock_config_entry):
    await _setup(hass, mock_config_entry)

    with patch(
        "custom_components.pan_tilt_camera.send_ptz", new=AsyncMock()
    ) as mock_send:
        await hass.services.async_call(
            DOMAIN,
            "move",
            {"camera_ip": CAMERA_IP, "direction": "down"},
            blocking=True,
        )

    # default speed=10, down → tilt=-10
    mock_send.assert_called_once_with(CAMERA_IP, TOKEN_BYTES, 0, -10, 0)
