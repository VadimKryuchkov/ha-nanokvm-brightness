"""Sensors exposing the raw backlight level and its maximum."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import NanoKVMConfigEntry
from .const import DOMAIN
from .coordinator import NanoKVMCoordinator


@dataclass(frozen=True, kw_only=True)
class NanoKVMSensorDescription(SensorEntityDescription):
    """Describes a NanoKVM sensor."""

    value_fn: Callable[[dict[str, int]], int]


SENSORS: tuple[NanoKVMSensorDescription, ...] = (
    NanoKVMSensorDescription(
        key="level",
        translation_key="level",
        icon="mdi:brightness-5",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: int(data.get("value", 0)),
    ),
    NanoKVMSensorDescription(
        key="maximum",
        translation_key="maximum",
        icon="mdi:brightness-7",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: int(data.get("max", 100)),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NanoKVMConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_entities(
        NanoKVMSensor(entry.runtime_data, entry, description) for description in SENSORS
    )


class NanoKVMSensor(CoordinatorEntity[NanoKVMCoordinator], SensorEntity):
    """A read-only value read from the bridge."""

    entity_description: NanoKVMSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: NanoKVMCoordinator,
        entry: NanoKVMConfigEntry,
        description: NanoKVMSensorDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}
        )

    @property
    def native_value(self) -> int:
        """Return the value from the coordinator."""
        return self.entity_description.value_fn(self.coordinator.data or {})
