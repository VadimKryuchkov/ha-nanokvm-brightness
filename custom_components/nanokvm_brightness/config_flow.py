"""Config and options flow for the NanoKVM Desk Brightness integration."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_GAMMA,
    CONF_HOST,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    CONF_TOKEN,
    DEFAULT_GAMMA,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    REQUEST_TIMEOUT,
)


async def _async_probe(hass, host: str, port: int, token: str) -> str | None:
    """Try a GET /brightness. Returns an error key or None when it works."""
    session = async_get_clientsession(hass)
    url = f"http://{host}:{port}/brightness"
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            response = await session.get(url, headers={"X-Auth-Token": token})
            if response.status == 401:
                return "invalid_auth"
            if response.status == 403:
                return "forbidden_network"
            response.raise_for_status()
            payload: Any = await response.json(content_type=None)
    except aiohttp.ClientConnectorError:
        return "cannot_connect"
    except (aiohttp.ClientError, TimeoutError):
        return "cannot_connect"
    except ValueError:
        return "bad_response"
    if not isinstance(payload, dict) or "value" not in payload:
        return "bad_response"
    return None


class NanoKVMConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the bridge address and token."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input[CONF_PORT])
            token = str(user_input[CONF_TOKEN]).strip()

            error = await _async_probe(self.hass, host, port, token)
            if error is None:
                await self.async_set_unique_id(f"{host}:{port}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"NanoKVM {host}",
                    data={CONF_HOST: host, CONF_PORT: port, CONF_TOKEN: token},
                )
            errors["base"] = error

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default="192.168.1.50"): TextSelector(),
                vol.Required(CONF_PORT, default=DEFAULT_PORT): NumberSelector(
                    NumberSelectorConfig(
                        min=1, max=65535, mode=NumberSelectorMode.BOX
                    )
                ),
                vol.Required(CONF_TOKEN): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "token_hint": "cat /etc/nanokvm-brightness.token"
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return NanoKVMOptionsFlow()


class NanoKVMOptionsFlow(OptionsFlow):
    """Tune polling and the gamma mapping."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Handle the options step."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=int(options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL,
                        max=MAX_SCAN_INTERVAL,
                        step=1,
                        unit_of_measurement="s",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(
                    CONF_GAMMA,
                    default=bool(options.get(CONF_GAMMA, DEFAULT_GAMMA)),
                ): BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
