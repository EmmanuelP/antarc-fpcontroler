"""Base entity for the Antarc FpControler integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import FpControlerConfigEntry, FpControlerCoordinator


class FpControlerEntity(CoordinatorEntity[FpControlerCoordinator]):
    """Entity bound to one fil-pilote channel."""

    _attr_has_entity_name = True

    def __init__(
        self, entry: FpControlerConfigEntry, channel: int, key_suffix: str = ""
    ) -> None:
        """Initialise the entity."""
        super().__init__(entry.runtime_data.coordinator)
        info = entry.runtime_data.info
        self.channel = channel
        self._attr_unique_id = f"{entry.unique_id}_{channel}{key_suffix}"
        self._attr_translation_placeholders = {"channel": str(channel)}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(entry.unique_id))},
            manufacturer=MANUFACTURER,
            model=f"FpControler ({info.model})",
            name=entry.title,
            serial_number=str(info.serial) if info.serial else None,
            sw_version=str(info.firmware),
        )

    @property
    def mode(self) -> int | None:
        """Return the raw register value of this channel."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data[self.channel - 1]
