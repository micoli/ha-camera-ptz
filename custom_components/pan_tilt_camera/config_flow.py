from __future__ import annotations

import uuid

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback

from .const import (
    CONF_ONVIF_PROFILE,
    CONF_PROTOCOL,
    CONF_TOKEN,
    DEFAULT_ONVIF_PROFILE,
    DOMAIN,
    PROTOCOL_ONVIF,
    PROTOCOL_TCP,
)


def _host_already_configured(flow: config_entries.ConfigFlow, host: str) -> bool:
    return any(
        e.data.get(CONF_HOST) == host
        for e in flow._async_current_entries()
    )


class PanTiltCameraConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        if user_input is not None:
            self._protocol = user_input[CONF_PROTOCOL]
            if self._protocol == PROTOCOL_ONVIF:
                return await self.async_step_onvif()
            return await self.async_step_tcp()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_PROTOCOL, default=PROTOCOL_TCP): vol.In(
                    [PROTOCOL_TCP, PROTOCOL_ONVIF]
                ),
            }),
        )

    async def async_step_tcp(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                token_bytes = _validate_token(user_input[CONF_TOKEN])
            except ValueError:
                errors[CONF_TOKEN] = "invalid_token"
            else:
                if _host_already_configured(self, user_input[CONF_HOST]):
                    return self.async_abort(reason="already_configured")
                from .ptz_tcp_ipc360 import send_ptz
                try:
                    await send_ptz(user_input[CONF_HOST], token_bytes, 0, 0, 0)
                except RuntimeError:
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(str(uuid.uuid4()))
                    data = {**user_input, CONF_PROTOCOL: PROTOCOL_TCP}
                    title = user_input.get(CONF_NAME) or user_input[CONF_HOST]
                    return self.async_create_entry(title=title, data=data)

        return self.async_show_form(
            step_id="tcp",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_TOKEN): str,
                vol.Optional(CONF_NAME, default=""): str,
            }),
            errors=errors,
        )

    async def async_step_onvif(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            if _host_already_configured(self, user_input[CONF_HOST]):
                return self.async_abort(reason="already_configured")
            from .ptz_onvif_yoose import send_ptz
            try:
                await send_ptz(
                    user_input[CONF_HOST],
                    user_input[CONF_USERNAME],
                    user_input[CONF_PASSWORD],
                    user_input.get(CONF_ONVIF_PROFILE, DEFAULT_ONVIF_PROFILE),
                    0.0, 0.0, 0.0,
                )
            except RuntimeError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(str(uuid.uuid4()))
                data = {**user_input, CONF_PROTOCOL: PROTOCOL_ONVIF}
                if CONF_ONVIF_PROFILE not in data:
                    data[CONF_ONVIF_PROFILE] = DEFAULT_ONVIF_PROFILE
                title = user_input.get(CONF_NAME) or user_input[CONF_HOST]
                return self.async_create_entry(title=title, data=data)

        return self.async_show_form(
            step_id="onvif",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_USERNAME, default="admin"): str,
                vol.Required(CONF_PASSWORD): str,
                vol.Optional(CONF_ONVIF_PROFILE, default=DEFAULT_ONVIF_PROFILE): str,
                vol.Optional(CONF_NAME, default=""): str,
            }),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> PanTiltCameraOptionsFlow:
        return PanTiltCameraOptionsFlow(config_entry)


class PanTiltCameraOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        protocol = self._entry.data.get(CONF_PROTOCOL, PROTOCOL_TCP)

        if user_input is not None:
            updated = dict(self._entry.data)
            if protocol == PROTOCOL_ONVIF:
                updated.update(user_input)
            else:
                if len(user_input[CONF_TOKEN]) != 16:
                    errors[CONF_TOKEN] = "invalid_token"
                else:
                    updated.update(user_input)
            if not errors:
                return self.async_create_entry(title="", data=updated)

        if protocol == PROTOCOL_ONVIF:
            schema = self.add_suggested_values_to_schema(
                vol.Schema({
                    vol.Required(CONF_HOST): str,
                    vol.Required(CONF_USERNAME, default="admin"): str,
                    vol.Required(CONF_PASSWORD): str,
                    vol.Optional(CONF_ONVIF_PROFILE, default=DEFAULT_ONVIF_PROFILE): str,
                    vol.Optional(CONF_NAME, default=""): str,
                }),
                {
                    CONF_HOST: self._entry.data.get(CONF_HOST, ""),
                    CONF_USERNAME: self._entry.data.get(CONF_USERNAME, "admin"),
                    CONF_PASSWORD: self._entry.data.get(CONF_PASSWORD, ""),
                    CONF_ONVIF_PROFILE: self._entry.data.get(CONF_ONVIF_PROFILE, DEFAULT_ONVIF_PROFILE),
                    CONF_NAME: self._entry.data.get(CONF_NAME, ""),
                },
            )
        else:
            schema = self.add_suggested_values_to_schema(
                vol.Schema({
                    vol.Required(CONF_HOST): str,
                    vol.Required(CONF_TOKEN): str,
                    vol.Optional(CONF_NAME, default=""): str,
                }),
                {
                    CONF_HOST: self._entry.data.get(CONF_HOST, ""),
                    CONF_TOKEN: self._entry.data.get(CONF_TOKEN, ""),
                    CONF_NAME: self._entry.data.get(CONF_NAME, ""),
                },
            )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
            description_placeholders={"protocol": protocol},
        )


def _validate_token(token: str) -> bytes:
    try:
        token_bytes = bytes.fromhex(token)
    except ValueError:
        raise ValueError("invalid_token")
    if len(token_bytes) != 8:
        raise ValueError("invalid_token")
    return token_bytes
