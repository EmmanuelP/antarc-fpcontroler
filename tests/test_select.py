"""Tests for the fil-pilote mode selects."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.select import (
    ATTR_OPTION,
    DOMAIN as SELECT_DOMAIN,
    SERVICE_SELECT_OPTION,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from .conftest import SERIAL, FakeModbusClient

ENTITY = "select.fpctrl01_channel_3"


async def test_selects_created(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    registry = er.async_get(hass)
    entries = er.async_entries_for_config_entry(registry, setup_integration.entry_id)
    selects = [e for e in entries if e.domain == SELECT_DOMAIN]
    assert len(selects) == 8
    assert registry.async_get(ENTITY).unique_id == f"{SERIAL}_3"
    state = hass.states.get(ENTITY)
    assert state.state == "comfort"
    assert state.attributes["options"] == [
        "comfort",
        "comfort_1",
        "comfort_2",
        "eco",
        "frost_protection",
        "off",
    ]


@pytest.mark.parametrize(
    ("option", "value"),
    [
        ("comfort", 5),
        ("comfort_1", 4),
        ("comfort_2", 3),
        ("eco", 2),
        ("frost_protection", 1),
        ("off", 0),
    ],
)
async def test_select_option(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
    option: str,
    value: int,
) -> None:
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: ENTITY, ATTR_OPTION: option},
        blocking=True,
    )
    assert fake_client.writes == [(20, 22, value)]
    assert hass.states.get(ENTITY).state == option


async def test_poll_updates_state(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
    freezer: FrozenDateTimeFactory,
) -> None:
    fake_client.registers[22] = 1
    fake_client.registers[23] = 9  # not a valid mode
    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY).state == "frost_protection"
    assert hass.states.get("select.fpctrl01_channel_4").state == STATE_UNKNOWN

    fake_client.reachable = False
    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY).state == STATE_UNAVAILABLE


async def test_select_write_error(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    fake_client.reachable = False
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            SELECT_DOMAIN,
            SERVICE_SELECT_OPTION,
            {ATTR_ENTITY_ID: ENTITY, ATTR_OPTION: "eco"},
            blocking=True,
        )
