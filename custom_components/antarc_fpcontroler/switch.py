"""Dual-heater (diode hack) switches."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN, SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_DUAL_CHANNELS, SIDE_A, SIDE_B, dual_decode, dual_next_value
from .coordinator import FpControlerConfigEntry
from .entity import FpControlerEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FpControlerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up two switches per channel configured as dual heater."""
    entities = [
        DualHeaterSwitch(entry, int(channel), side)
        for channel in entry.options.get(CONF_DUAL_CHANNELS, [])
        for side in (SIDE_A, SIDE_B)
    ]
    # Drop switches of channels that are no longer configured as dual heater.
    wanted = {entity.unique_id for entity in entities}
    registry = er.async_get(hass)
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.domain == SWITCH_DOMAIN and reg_entry.unique_id not in wanted:
            registry.async_remove(reg_entry.entity_id)
    async_add_entities(entities)


class DualHeaterSwitch(FpControlerEntity, SwitchEntity):
    """One of the two heaters sharing a fil-pilote wire through a diode."""

    def __init__(self, entry: FpControlerConfigEntry, channel: int, side: str) -> None:
        """Initialise the switch."""
        super().__init__(entry, channel, f"_{side}")
        self.side = side
        self._attr_translation_key = f"heater_{side}"

    @property
    def is_on(self) -> bool | None:
        """Return whether this heater is heating (comfort)."""
        mode = self.mode
        if mode is None:
            return None
        a_on, b_on = dual_decode(mode)
        return a_on if self.side == SIDE_A else b_on

    async def _async_set(self, on: bool) -> None:
        # Read a fresh value first so the other heater's state is preserved.
        current = await self.coordinator.async_read_mode(self.channel)
        await self.coordinator.async_write_mode(
            self.channel, dual_next_value(current, self.side, on)
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the heater on."""
        await self._async_set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the heater off."""
        await self._async_set(False)
