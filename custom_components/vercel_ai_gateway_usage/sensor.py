"""Sensors for Vercel AI Gateway Usage."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, KEY_BALANCE, KEY_TOTAL_USED
from .coordinator import VercelAIGatewayUsageCoordinator

# (field key, entity name, state_class)
SENSOR_DEFINITIONS: tuple[tuple[str, str, SensorStateClass], ...] = (
    (KEY_BALANCE, "Balance", SensorStateClass.TOTAL),
    (KEY_TOTAL_USED, "Total Used", SensorStateClass.TOTAL),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the Balance and Total Used sensors for one config entry."""
    coordinator: VercelAIGatewayUsageCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        VercelAIGatewayUsageSensor(coordinator, entry, key, name, state_class)
        for key, name, state_class in SENSOR_DEFINITIONS
    )


class VercelAIGatewayUsageSensor(
    CoordinatorEntity[VercelAIGatewayUsageCoordinator], SensorEntity
):
    """USD balance or total-used sensor backed by the per-entry coordinator."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "USD"
    _attr_suggested_display_precision = 2

    def __init__(
        self,
        coordinator: VercelAIGatewayUsageCoordinator,
        entry: ConfigEntry,
        key: str,
        name: str,
        state_class: SensorStateClass,
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_state_class = state_class
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Vercel",
            model="AI Gateway",
        )

    @property
    def native_value(self) -> float:
        """Return the parsed USD value from the coordinator."""
        return self.coordinator.data[self._key]

    @property
    def available(self) -> bool:
        """Only report a value when the last coordinator update succeeded."""
        return super().available and self.coordinator.data is not None
