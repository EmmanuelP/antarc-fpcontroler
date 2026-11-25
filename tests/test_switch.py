"""Tests for the dual-heater switches."""

from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import SERIAL, FakeModbusClient

SWITCH_A = "switch.fpctrl01_channel_1_heater_a"
SWITCH_B = "switch.fpctrl01_channel_1_heater_b"


async def test_switches_created(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    registry = er.async_get(hass)
    entries = er.async_entries_for_config_entry(registry, setup_integration.entry_id)
    assert sorted(e.unique_id for e in entries if e.domain == SWITCH_DOMAIN) == [
        f"{SERIAL}_1_a",
        f"{SERIAL}_1_b",
    ]
    assert hass.states.get(SWITCH_A).state == STATE_ON
    assert hass.states.get(SWITCH_B).state == STATE_ON
    # The regular select stays available on a dual channel.
    assert hass.states.get("select.fpctrl01_channel_1").state == "comfort"


async def test_turn_off_both_then_on(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    async def call(service: str, entity: str) -> None:
        await hass.services.async_call(
            SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: entity}, blocking=True
        )

    await call(SERVICE_TURN_OFF, SWITCH_A)
    assert fake_client.registers[20] == 0
    assert hass.states.get(SWITCH_A).state == STATE_OFF
    assert hass.states.get(SWITCH_B).state == STATE_ON

    await call(SERVICE_TURN_OFF, SWITCH_B)
    assert fake_client.registers[20] == 2
    assert hass.states.get(SWITCH_B).state == STATE_OFF

    await call(SERVICE_TURN_ON, SWITCH_A)
    assert fake_client.registers[20] == 1
    assert hass.states.get(SWITCH_A).state == STATE_ON
    assert hass.states.get(SWITCH_B).state == STATE_OFF
    assert hass.states.get("select.fpctrl01_channel_1").state == "frost_protection"


async def test_turn_on_reads_fresh_value(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    # Changed on the device since the last poll: A off, B on.
    fake_client.registers[20] = 0
    await hass.services.async_call(
        SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: SWITCH_B}, blocking=True
    )
    assert fake_client.registers[20] == 2


async def test_switch_error(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    fake_client.reachable = False
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: SWITCH_A}, blocking=True
        )
