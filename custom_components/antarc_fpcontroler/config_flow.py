"""Config flow for the Antarc FpControler integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
import voluptuous as vol

from .const import (
    CHANNEL_COUNTS,
    CONF_CHANNELS,
    CONF_DUAL_CHANNELS,
    DEFAULT_CHANNELS,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .coordinator import FpControlerConfigEntry
from .hub import FpControlerError, FpControlerHub, FpControlerInfo

_LOGGER = logging.getLogger(__name__)


def _int_box(minimum: int, maximum: int) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(
            min=minimum, max=maximum, step=1, mode=NumberSelectorMode.BOX
        )
    )


STEP_RECONFIGURE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): TextSelector(),
        vol.Required(CONF_PORT, default=DEFAULT_PORT): _int_box(1, 65535),
        vol.Required(CONF_CHANNELS, default=str(DEFAULT_CHANNELS)): SelectSelector(
            SelectSelectorConfig(
                options=[str(n) for n in CHANNEL_COUNTS],
                mode=SelectSelectorMode.LIST,
                translation_key=CONF_CHANNELS,
            )
        ),
    }
)

STEP_USER_SCHEMA = STEP_RECONFIGURE_SCHEMA.extend(
    {vol.Optional(CONF_NAME): TextSelector()}
)


def _unique_id(info: FpControlerInfo, host: str, port: int) -> str:
    """Return the entry unique ID: the serial, or host:port without one."""
    return str(info.serial) if info.serial else f"{host}:{port}"


@callback
def _async_migrate_unique_id(
    hass: HomeAssistant, entry: FpControlerConfigEntry, new_uid: str
) -> None:
    """Move the entities and the device of an entry to a new controller ID.

    Entity IDs, names, areas and history are tied to the registry entries,
    so they survive the replacement of the controller.
    """
    old_uid = str(entry.unique_id)
    ent_reg = er.async_get(hass)
    for reg_entry in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if reg_entry.unique_id.startswith(f"{old_uid}_"):
            ent_reg.async_update_entity(
                reg_entry.entity_id,
                new_unique_id=new_uid + reg_entry.unique_id[len(old_uid) :],
            )
    dev_reg = dr.async_get(hass)
    device = dev_reg.async_get_device_by_identifier((DOMAIN, old_uid), entry.entry_id)
    if device is not None:
        dev_reg.async_update_device(device.id, new_identifiers={(DOMAIN, new_uid)})


async def _async_probe(host: str, port: int, channels: int) -> FpControlerInfo:
    """Connect to the controller and read its identity and modes."""
    hub = FpControlerHub(host, port, channels)
    try:
        info = await hub.async_read_info()
        await hub.async_read_modes()
    finally:
        hub.close()
    return info


class FpControlerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for an FpControler."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the connection parameters and test them."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input[CONF_PORT])
            channels = int(user_input[CONF_CHANNELS])
            self._async_abort_entries_match({CONF_HOST: host, CONF_PORT: port})
            try:
                info = await _async_probe(host, port, channels)
            except FpControlerError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(_unique_id(info, host, port))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input.get(CONF_NAME) or host,
                    data={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_CHANNELS: channels,
                    },
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_SCHEMA, user_input
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the connection settings, or replace the controller.

        A controller with another serial number is accepted on purpose, so
        that a faulty unit can be swapped without losing its entities.
        """
        entry: FpControlerConfigEntry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input[CONF_PORT])
            channels = int(user_input[CONF_CHANNELS])
            try:
                info = await _async_probe(host, port, channels)
            except FpControlerError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                new_uid = _unique_id(info, host, port)
                if new_uid != entry.unique_id:
                    if self.hass.config_entries.async_entry_for_domain_unique_id(
                        DOMAIN, new_uid
                    ):
                        return self.async_abort(reason="already_configured")
                    _async_migrate_unique_id(self.hass, entry, new_uid)
                options = dict(entry.options)
                if CONF_DUAL_CHANNELS in options:
                    options[CONF_DUAL_CHANNELS] = [
                        c for c in options[CONF_DUAL_CHANNELS] if int(c) <= channels
                    ]
                title = entry.title
                if title == entry.data[CONF_HOST]:
                    title = host
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=new_uid,
                    title=title,
                    data_updates={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_CHANNELS: channels,
                    },
                    options=options,
                )
        suggested = user_input or {
            **entry.data,
            CONF_CHANNELS: str(entry.data[CONF_CHANNELS]),
        }
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                STEP_RECONFIGURE_SCHEMA, suggested
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: FpControlerConfigEntry,
    ) -> FpControlerOptionsFlow:
        """Return the options flow."""
        return FpControlerOptionsFlow()


class FpControlerOptionsFlow(OptionsFlowWithReload):
    """Polling interval and dual-heater channels."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(
                data={
                    CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                    CONF_DUAL_CHANNELS: sorted(
                        (str(c) for c in user_input.get(CONF_DUAL_CHANNELS, [])),
                        key=int,
                    ),
                }
            )
        channels = self.config_entry.data[CONF_CHANNELS]
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL
                ): _int_box(5, 3600),
                vol.Optional(CONF_DUAL_CHANNELS, default=[]): SelectSelector(
                    SelectSelectorConfig(
                        options=[str(n) for n in range(1, channels + 1)],
                        multiple=True,
                        mode=SelectSelectorMode.LIST,
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema, self.config_entry.options
            ),
        )
