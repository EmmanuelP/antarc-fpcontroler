"""Data update coordinator for the Antarc FpControler integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_SCAN_INTERVAL, DOMAIN
from .hub import FpControlerError, FpControlerHub, FpControlerInfo

_LOGGER = logging.getLogger(__name__)


@dataclass
class FpControlerData:
    """Runtime data stored on the config entry."""

    hub: FpControlerHub
    info: FpControlerInfo
    coordinator: FpControlerCoordinator


type FpControlerConfigEntry = ConfigEntry[FpControlerData]


class FpControlerCoordinator(DataUpdateCoordinator[list[int]]):
    """Poll the fil-pilote mode of all channels in one request."""

    config_entry: FpControlerConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: FpControlerConfigEntry,
        hub: FpControlerHub,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.hub = hub

    async def _async_update_data(self) -> list[int]:
        try:
            return await self.hub.async_read_modes()
        except FpControlerError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err

    async def async_write_mode(self, channel: int, value: int) -> None:
        """Write a channel mode, then update the cached state."""
        try:
            await self.hub.async_write_mode(channel, value)
        except FpControlerError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        data = list(self.data)
        data[channel - 1] = value
        self.async_set_updated_data(data)

    async def async_read_mode(self, channel: int) -> int:
        """Read a fresh value for one channel."""
        try:
            return await self.hub.async_read_mode(channel)
        except FpControlerError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="read_failed",
                translation_placeholders={"error": str(err)},
            ) from err
