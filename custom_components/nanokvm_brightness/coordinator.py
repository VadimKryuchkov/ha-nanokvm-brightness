"""Polling coordinator for the NanoKVM backlight bridge."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_GAMMA,
    CONF_HOST,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    CONF_TOKEN,
    DEFAULT_GAMMA,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)

type NanoKVMData = dict[str, int]


class NanoKVMCoordinator(DataUpdateCoordinator[NanoKVMData]):
    """Talks to nanokvm-brightness.py running on the KVM."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialise the coordinator."""
        self.entry = entry
        self.host: str = entry.data[CONF_HOST]
        self.port: int = int(entry.data[CONF_PORT])
        self.token: str = entry.data[CONF_TOKEN]
        self.gamma: bool = bool(entry.options.get(CONF_GAMMA, DEFAULT_GAMMA))
        interval = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {self.host}",
            update_interval=timedelta(seconds=interval),
        )

    @property
    def base_url(self) -> str:
        """Return the bridge base URL."""
        return f"http://{self.host}:{self.port}"

    @property
    def headers(self) -> dict[str, str]:
        """Return auth headers."""
        return {"X-Auth-Token": self.token}

    async def _async_update_data(self) -> NanoKVMData:
        """Read the current backlight level."""
        session = async_get_clientsession(self.hass)
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                response = await session.get(
                    f"{self.base_url}/brightness", headers=self.headers
                )
                response.raise_for_status()
                payload: Any = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UpdateFailed(
                f"Cannot read brightness from {self.base_url}: {err}"
            ) from err

        try:
            return {"value": int(payload["value"]), "max": int(payload.get("max", 100))}
        except (KeyError, TypeError, ValueError) as err:
            raise UpdateFailed(f"Unexpected payload from {self.base_url}: {payload!r}") from err

    async def async_set_level(self, level: int) -> None:
        """Write a 0..100 level through the bridge and refresh the state."""
        level = max(0, min(100, int(level)))
        session = async_get_clientsession(self.hass)
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                response = await session.post(
                    f"{self.base_url}/brightness",
                    headers={**self.headers, "Content-Type": "application/json"},
                    json={"value": level},
                )
                response.raise_for_status()
                payload: Any = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise HomeAssistantError(
                f"Cannot set brightness on {self.base_url}: {err}"
            ) from err

        try:
            data = {
                "value": int(payload["value"]),
                "max": int(payload.get("max", self.data.get("max", 100) if self.data else 100)),
            }
        except (KeyError, TypeError, ValueError):
            await self.async_request_refresh()
            return
        self.async_set_updated_data(data)
