"""Tests for the config and options flows."""

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.antarc_fpcontroler.const import (
    CONF_CHANNELS,
    CONF_DUAL_CHANNELS,
    CONF_SLAVE,
    DOMAIN,
)

from .conftest import SERIAL, FakeModbusClient

USER_INPUT = {
    CONF_HOST: "fpctrl01.local",
    CONF_PORT: 502,
    CONF_SLAVE: 20,
    CONF_CHANNELS: "8",
    CONF_NAME: "Étage 2",
}


async def test_user_flow(
    hass: HomeAssistant, fake_client: type[FakeModbusClient]
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Étage 2"
    assert result["data"] == {
        CONF_HOST: "fpctrl01.local",
        CONF_PORT: 502,
        CONF_SLAVE: 20,
        CONF_CHANNELS: 8,
    }
    assert result["result"].unique_id == str(SERIAL)


async def test_user_flow_no_serial(
    hass: HomeAssistant, fake_client: type[FakeModbusClient]
) -> None:
    fake_client.registers[17] = 0
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, CONF_NAME: ""}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "fpctrl01.local"
    assert result["result"].unique_id == "fpctrl01.local:502:20"


async def test_user_flow_cannot_connect_then_recover(
    hass: HomeAssistant, fake_client: type[FakeModbusClient]
) -> None:
    fake_client.reachable = False
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    fake_client.reachable = True
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_unknown_error(
    hass: HomeAssistant, fake_client: type[FakeModbusClient]
) -> None:
    async def boom(*args, **kwargs):
        raise RuntimeError

    fake_client.read_holding_registers = boom
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "unknown"}


async def test_user_flow_already_configured(
    hass: HomeAssistant,
    fake_client: type[FakeModbusClient],
    config_entry: MockConfigEntry,
) -> None:
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    # Same host/port/slave
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"

    # Different host, same serial number
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, CONF_HOST: "10.0.0.1"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    entry = setup_integration
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_SCAN_INTERVAL: 60, CONF_DUAL_CHANNELS: ["8", "2"]},
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_SCAN_INTERVAL: 60, CONF_DUAL_CHANNELS: ["2", "8"]}
    # Reloaded with the new dual channels
    assert hass.states.get("switch.fpctrl01_channel_2_heater_a") is not None
    assert hass.states.get("switch.fpctrl01_channel_8_heater_b") is not None
    assert hass.states.get("switch.fpctrl01_channel_1_heater_a") is None
