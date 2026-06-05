from __future__ import annotations

import uuid

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import callback

from .const import CONF_TOKEN, DOMAIN
from .ptz import send_ptz

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_TOKEN): str,
        vol.Optional(CONF_NAME, default=""): str,
    }
)

STEP_OPTIONS_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_TOKEN): str,
        vol.Optional(CONF_NAME, default=""): str,
    }
)


def _validate_token(token: str) -> bytes:
    try:
        token_bytes = bytes.fromhex(token)
    except ValueError:
        raise ValueError("invalid_token")
    if len(token_bytes) != 8:
        raise ValueError("invalid_token")
    return token_bytes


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
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                token_bytes = _validate_token(user_input[CONF_TOKEN])
            except ValueError:
                errors[CONF_TOKEN] = "invalid_token"
            else:
                if _host_already_configured(self, user_input[CONF_HOST]):
                    return self.async_abort(reason="already_configured")
                else:
                    try:
                        await send_ptz(user_input[CONF_HOST], token_bytes, 0, 0, 0)
                    except RuntimeError:
                        errors["base"] = "cannot_connect"
                    else:
                        await self.async_set_unique_id(str(uuid.uuid4()))
                        title = user_input.get(CONF_NAME) or user_input[CONF_HOST]
                        return self.async_create_entry(title=title, data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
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

        if user_input is not None:
            if len(user_input[CONF_TOKEN]) != 16:
                errors[CONF_TOKEN] = "invalid_token"
            else:
                updated = dict(self._entry.data)
                updated[CONF_HOST]  = user_input[CONF_HOST]
                updated[CONF_TOKEN] = user_input[CONF_TOKEN]
                updated[CONF_NAME]  = user_input.get(CONF_NAME, "")
                return self.async_create_entry(title="", data=updated)

        schema = self.add_suggested_values_to_schema(
            STEP_OPTIONS_DATA_SCHEMA,
            {
                CONF_HOST:  self._entry.data.get(CONF_HOST, ""),
                CONF_TOKEN: self._entry.data.get(CONF_TOKEN, ""),
                CONF_NAME:  self._entry.data.get(CONF_NAME, ""),
            },
        )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
        )
