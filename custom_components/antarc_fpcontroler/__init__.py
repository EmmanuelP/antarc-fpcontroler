"""The Antarc FpControler integration."""

from __future__ import annotations

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
)
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import CONF_CHANNELS, DOMAIN
from .coordinator import FpControlerConfigEntry, FpControlerCoordinator, FpControlerData
from .hub import FpControlerError, FpControlerHub

PLATFORMS: list[Platform] = [Platform.SELECT, Platform.SWITCH]


@callback
def _async_restore_default_title(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Use the host as title when the user cleared it, as on first setup."""
    if not entry.title.strip():
        hass.config_entries.async_update_entry(entry, title=entry.data[CONF_HOST])


@callback
def _async_track_title(hass: HomeAssistant, entry: FpControlerConfigEntry) -> None:
    """Keep the title non-empty and the device name in sync with it.

    An update listener is not allowed together with OptionsFlowWithReload,
    so listen to the config entry change signal instead.
    """

    @callback
    def _entry_changed(change: ConfigEntryChange, changed: ConfigEntry) -> None:
        if change is not ConfigEntryChange.UPDATED:
            return
        if changed.entry_id != entry.entry_id:
            return
        _async_restore_default_title(hass, entry)
        if not entry.title.strip():
            return
        registry = dr.async_get(hass)
        device = registry.async_get_device_by_identifier(
            (DOMAIN, str(entry.unique_id)), entry.entry_id
        )
        if device is not None and device.name != entry.title:
            registry.async_update_device(device.id, name=entry.title)

    entry.async_on_unload(
        async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _entry_changed)
    )


async def async_setup_entry(hass: HomeAssistant, entry: FpControlerConfigEntry) -> bool:
    """Set up an FpControler from a config entry."""
    _async_restore_default_title(hass, entry)
    hub = FpControlerHub(
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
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
    _async_track_title(hass, entry)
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
