"""Tests for the config and options flows."""

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.antarc_fpcontroler.const import (
    CONF_CHANNELS,
    CONF_DUAL_CHANNELS,
    DOMAIN,
)

from .conftest import SERIAL, FakeModbusClient

NEW_SERIAL = 5151
SELECT = "select.fpctrl01_channel_3"
SWITCH = "switch.fpctrl01_channel_1_heater_a"

USER_INPUT = {
    CONF_HOST: "fpctrl01.local",
    CONF_PORT: 502,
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
    assert result["result"].unique_id == "fpctrl01.local:502"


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
    # Same host/port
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


RECONFIGURE_INPUT = {
    CONF_HOST: "fpctrl02.local",
    CONF_PORT: 502,
    CONF_CHANNELS: "8",
}


async def _reconfigure(
    hass: HomeAssistant, entry: MockConfigEntry, user_input: dict
) -> dict:
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input
    )
    await hass.async_block_till_done()
    return result


async def test_reconfigure_same_controller(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    entry = setup_integration
    result = await _reconfigure(hass, entry, RECONFIGURE_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_HOST] == "fpctrl02.local"
    assert entry.unique_id == str(SERIAL)
    assert entry.state is ConfigEntryState.LOADED
    assert er.async_get(hass).async_get(SELECT).unique_id == f"{SERIAL}_3"


async def test_reconfigure_replacement_controller(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    entry = setup_integration
    hass.config_entries.async_update_entry(entry, title="Salon")
    fake_client.registers[17] = NEW_SERIAL
    result = await _reconfigure(hass, entry, RECONFIGURE_INPUT)
    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == str(NEW_SERIAL)
    assert entry.title == "Salon"

    registry = er.async_get(hass)
    assert registry.async_get(SELECT).unique_id == f"{NEW_SERIAL}_3"
    assert registry.async_get(SWITCH).unique_id == f"{NEW_SERIAL}_1_a"
    assert hass.states.get(SELECT).state == "comfort"
    assert hass.states.get(SWITCH) is not None
    selects = [
        e
        for e in er.async_entries_for_config_entry(registry, entry.entry_id)
        if e.domain == "select"
    ]
    assert len(selects) == 8

    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1
    assert devices[0].identifiers == {(DOMAIN, str(NEW_SERIAL))}
    assert devices[0].serial_number == str(NEW_SERIAL)


async def test_reconfigure_title_follows_host(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    entry = setup_integration
    hass.config_entries.async_update_entry(entry, title="fpctrl01.local")
    await _reconfigure(hass, entry, RECONFIGURE_INPUT)
    assert entry.title == "fpctrl02.local"


async def test_reconfigure_serial_of_another_entry(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    entry = setup_integration
    MockConfigEntry(domain=DOMAIN, unique_id=str(NEW_SERIAL)).add_to_hass(hass)
    fake_client.registers[17] = NEW_SERIAL
    result = await _reconfigure(hass, entry, RECONFIGURE_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.unique_id == str(SERIAL)
    assert entry.data[CONF_HOST] == "fpctrl01.local"
    assert er.async_get(hass).async_get(SELECT).unique_id == f"{SERIAL}_3"


async def test_reconfigure_cannot_connect_then_recover(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    entry = setup_integration
    fake_client.reachable = False
    result = await _reconfigure(hass, entry, RECONFIGURE_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    fake_client.reachable = True
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], RECONFIGURE_INPUT
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"


async def test_reconfigure_unknown_error(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    async def boom(*args, **kwargs):
        raise RuntimeError

    fake_client.read_holding_registers = boom
    result = await _reconfigure(hass, setup_integration, RECONFIGURE_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "unknown"}


async def test_reconfigure_smaller_model(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    entry = setup_integration
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_DUAL_CHANNELS: ["1", "6"]}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("switch.fpctrl01_channel_6_heater_a") is not None

    result = await _reconfigure(hass, entry, {**RECONFIGURE_INPUT, CONF_CHANNELS: "4"})
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_CHANNELS] == 4
    assert entry.options[CONF_DUAL_CHANNELS] == ["1"]

    registry = er.async_get(hass)
    remaining = {
        e.entity_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    assert "select.fpctrl01_channel_4" in remaining
    assert "select.fpctrl01_channel_5" not in remaining
    assert "switch.fpctrl01_channel_6_heater_a" not in remaining
    assert SWITCH in remaining
