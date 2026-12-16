"""Fil-pilote mode select entities."""

from __future__ import annotations

from homeassistant.components.select import DOMAIN as SELECT_DOMAIN, SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_CHANNELS, MODE_TO_OPTION, OPTION_TO_MODE, FpMode
from .coordinator import FpControlerConfigEntry
from .entity import FpControlerEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FpControlerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one select per channel."""
    entities = [
        FpModeSelect(entry, channel)
        for channel in range(1, entry.data[CONF_CHANNELS] + 1)
    ]
    # Drop selects of channels the controller no longer has (smaller model).
    wanted = {entity.unique_id for entity in entities}
    registry = er.async_get(hass)
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.domain == SELECT_DOMAIN and reg_entry.unique_id not in wanted:
            registry.async_remove(reg_entry.entity_id)
    async_add_entities(entities)


class FpModeSelect(FpControlerEntity, SelectEntity):
    """Regular fil-pilote mode of one channel."""

    _attr_translation_key = "fp_mode"
    _attr_options = list(MODE_TO_OPTION.values())

    @property
    def current_option(self) -> str | None:
        """Return the current mode."""
        mode = self.mode
        if mode is None or mode not in FpMode:
            return None
        return MODE_TO_OPTION[FpMode(mode)]

    async def async_select_option(self, option: str) -> None:
        """Set the mode."""
        await self.coordinator.async_write_mode(self.channel, OPTION_TO_MODE[option])
