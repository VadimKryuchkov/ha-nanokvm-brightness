"""The NanoKVM Desk Brightness integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import NanoKVMCoordinator

PLATFORMS: list[Platform] = [Platform.LIGHT, Platform.SENSOR]

type NanoKVMConfigEntry = ConfigEntry[NanoKVMCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: NanoKVMConfigEntry) -> bool:
    """Set up a NanoKVM bridge from a config entry."""
    coordinator = NanoKVMCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NanoKVMConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: NanoKVMConfigEntry) -> None:
    """Reload the entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
