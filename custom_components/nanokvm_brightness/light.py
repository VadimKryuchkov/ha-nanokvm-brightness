"""Light platform: the NanoKVM Desk LCD backlight."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ColorMode, LightEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import NanoKVMConfigEntry
from .const import DEFAULT_ON_LEVEL, DOMAIN
from .coordinator import NanoKVMCoordinator

# The NanoKVM app maps its slider through a gamma of about 3, so a linear Home
# Assistant slider feels wrong next to the device UI. With gamma enabled the two
# agree: HA 50 % -> raw 13 -> the KVM app also calls it 50 %.
GAMMA = 3.0


def level_to_brightness(level: int, maximum: int, gamma: bool) -> int:
    """Convert a raw backlight level into a Home Assistant brightness (0..255)."""
    maximum = maximum or 100
    ratio = max(0.0, min(1.0, level / maximum))
    if gamma:
        ratio = ratio ** (1 / GAMMA)
    return max(0, min(255, round(ratio * 255)))


def brightness_to_level(brightness: int, gamma: bool) -> int:
    """Convert a Home Assistant brightness (0..255) into a raw level (0..100)."""
    ratio = max(0.0, min(1.0, brightness / 255))
    if gamma:
        ratio = ratio**GAMMA
    return max(0, min(100, round(ratio * 100)))


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NanoKVMConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the backlight light entity."""
    async_add_entities([NanoKVMBrightnessLight(entry.runtime_data, entry)])


class NanoKVMBrightnessLight(CoordinatorEntity[NanoKVMCoordinator], LightEntity):
    """The LCD backlight, controlled through the HTTP bridge."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_icon = "mdi:monitor-dashboard"
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(self, coordinator: NanoKVMCoordinator, entry: NanoKVMConfigEntry) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_backlight"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Sipeed",
            model="NanoKVM Pro (Desk)",
            name=entry.title,
            configuration_url=f"http://{coordinator.host}",
        )

    @property
    def _level(self) -> int:
        return int(self.coordinator.data.get("value", 0))

    @property
    def _maximum(self) -> int:
        return int(self.coordinator.data.get("max", 100)) or 100

    @property
    def is_on(self) -> bool:
        """Return true when the backlight is not switched off."""
        return self._level > 0

    @property
    def brightness(self) -> int:
        """Return the level as a 0..255 brightness."""
        return level_to_brightness(self._level, self._maximum, self.coordinator.gamma)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on, optionally to a given brightness."""
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        if brightness is None:
            level = self._level if self.is_on else DEFAULT_ON_LEVEL
        else:
            level = brightness_to_level(int(brightness), self.coordinator.gamma)
            if level == 0:
                level = DEFAULT_ON_LEVEL
        await self.coordinator.async_set_level(level)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch the backlight off (the panel is dark, the KVM keeps running)."""
        await self.coordinator.async_set_level(0)
