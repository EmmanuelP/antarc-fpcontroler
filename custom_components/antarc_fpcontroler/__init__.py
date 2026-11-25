"""The Antarc FpControler integration."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_CHANNELS, CONF_SLAVE, DOMAIN
from .coordinator import FpControlerConfigEntry, FpControlerCoordinator, FpControlerData
from .hub import FpControlerError, FpControlerHub

PLATFORMS: list[Platform] = [Platform.SELECT, Platform.SWITCH]


async def async_setup_entry(hass: HomeAssistant, entry: FpControlerConfigEntry) -> bool:
    """Set up an FpControler from a config entry."""
    hub = FpControlerHub(
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        entry.data[CONF_SLAVE],
        entry.data[CONF_CHANNELS],
    )
    try:
        info = await hub.async_read_info()
    except FpControlerError as err:
        hub.close()
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="cannot_connect",
            translation_placeholders={"error": str(err)},
        ) from err

    coordinator = FpControlerCoordinator(hass, entry, hub)
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        hub.close()
        raise

    entry.runtime_data = FpControlerData(hub=hub, info=info, coordinator=coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: FpControlerConfigEntry
) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        entry.runtime_data.hub.close()
    return unloaded
