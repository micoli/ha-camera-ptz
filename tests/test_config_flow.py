from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.pan_tilt_camera.const import DOMAIN

VALID_TCP = {"host": "192.168.1.100", "token": "a26fd13f65c32b91", "name": "Cam"}
PATCH_SEND_TCP = "custom_components.pan_tilt_camera.ptz_tcp_ipc360.send_ptz"
PATCH_SEND_ONVIF = "custom_components.pan_tilt_camera.ptz_onvif_yoose.send_ptz"


async def _init_flow(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def _select_protocol(hass, flow_id, protocol):
    return await hass.config_entries.flow.async_configure(
        flow_id, {"protocol": protocol}
    )


# ── TCP flow ──────────────────────────────────────────────────────────────────

async def test_user_step_success(hass: HomeAssistant):
    with patch(PATCH_SEND_TCP, new=AsyncMock(return_value=None)):
        result = await _init_flow(hass)
        result = await _select_protocol(hass, result["flow_id"], "tcp")
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "tcp"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], VALID_TCP
        )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["host"] == "192.168.1.100"
    assert result["data"]["token"] == "a26fd13f65c32b91"
    assert result["data"]["protocol"] == "tcp"


async def test_user_step_invalid_token_short(hass: HomeAssistant):
    result = await _init_flow(hass)
    result = await _select_protocol(hass, result["flow_id"], "tcp")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**VALID_TCP, "token": "abc"}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"]["token"] == "invalid_token"


async def test_user_step_invalid_token_nonhex(hass: HomeAssistant):
    result = await _init_flow(hass)
    result = await _select_protocol(hass, result["flow_id"], "tcp")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**VALID_TCP, "token": "XXXXXXXXXXXXXXXX"}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"]["token"] == "invalid_token"


async def test_user_step_cannot_connect(hass: HomeAssistant):
    with patch(PATCH_SEND_TCP, new=AsyncMock(side_effect=RuntimeError("unreachable"))):
        result = await _init_flow(hass)
        result = await _select_protocol(hass, result["flow_id"], "tcp")
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], VALID_TCP
        )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"]["base"] == "cannot_connect"


async def test_user_step_already_configured(hass: HomeAssistant, mock_config_entry):
    mock_config_entry.add_to_hass(hass)

    with patch(PATCH_SEND_TCP, new=AsyncMock(return_value=None)):
        result = await _init_flow(hass)
        result = await _select_protocol(hass, result["flow_id"], "tcp")
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], VALID_TCP
        )

    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"


# ── ONVIF flow ────────────────────────────────────────────────────────────────

VALID_ONVIF = {
    "host": "192.168.1.200",
    "username": "admin",
    "password": "secret",
    "name": "Yoose",
}


async def test_onvif_step_success(hass: HomeAssistant):
    with patch(PATCH_SEND_ONVIF, new=AsyncMock(return_value=None)):
        result = await _init_flow(hass)
        result = await _select_protocol(hass, result["flow_id"], "onvif")
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "onvif"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], VALID_ONVIF
        )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["host"] == "192.168.1.200"
    assert result["data"]["protocol"] == "onvif"
    assert result["data"]["username"] == "admin"


async def test_onvif_step_cannot_connect(hass: HomeAssistant):
    with patch(PATCH_SEND_ONVIF, new=AsyncMock(side_effect=RuntimeError("unreachable"))):
        result = await _init_flow(hass)
        result = await _select_protocol(hass, result["flow_id"], "onvif")
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], VALID_ONVIF
        )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"]["base"] == "cannot_connect"


# ── Options flow ──────────────────────────────────────────────────────────────

async def test_options_flow(hass: HomeAssistant, mock_config_entry):
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"host": "192.168.1.200", "token": "b37fe44c76d88c02", "name": "Updated"},
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["host"] == "192.168.1.200"
    assert result["data"]["token"] == "b37fe44c76d88c02"


async def test_options_flow_invalid_token(hass: HomeAssistant, mock_config_entry):
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"host": "192.168.1.100", "token": "bad"}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"]["token"] == "invalid_token"
