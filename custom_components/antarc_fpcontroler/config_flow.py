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
from homeassistant.core import callback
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
    CONF_SLAVE,
    DEFAULT_CHANNELS,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLAVE,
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


STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): TextSelector(),
        vol.Required(CONF_PORT, default=DEFAULT_PORT): _int_box(1, 65535),
        vol.Required(CONF_SLAVE, default=DEFAULT_SLAVE): _int_box(1, 254),
        vol.Required(CONF_CHANNELS, default=str(DEFAULT_CHANNELS)): SelectSelector(
            SelectSelectorConfig(
                options=[str(n) for n in CHANNEL_COUNTS],
                mode=SelectSelectorMode.LIST,
                translation_key=CONF_CHANNELS,
            )
        ),
        vol.Optional(CONF_NAME): TextSelector(),
    }
)


async def _async_probe(
    host: str, port: int, slave: int, channels: int
) -> FpControlerInfo:
    """Connect to the controller and read its identity and modes."""
    hub = FpControlerHub(host, port, slave, channels)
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
            slave = int(user_input[CONF_SLAVE])
            channels = int(user_input[CONF_CHANNELS])
            self._async_abort_entries_match(
                {CONF_HOST: host, CONF_PORT: port, CONF_SLAVE: slave}
            )
            try:
                info = await _async_probe(host, port, slave, channels)
            except FpControlerError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                unique_id = (
                    str(info.serial) if info.serial else f"{host}:{port}:{slave}"
                )
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input.get(CONF_NAME) or host,
                    data={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_SLAVE: slave,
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
