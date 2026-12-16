"""Tests for setup and unload."""

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import SERIAL, FakeModbusClient


async def test_setup_and_unload(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    entry = setup_integration
    assert entry.state is ConfigEntryState.LOADED

    device = dr.async_get(hass).async_get_device_by_identifier(
        (entry.domain, str(SERIAL)), entry.entry_id
    )
    assert device is not None
    assert device.serial_number == str(SERIAL)
    assert device.sw_version == "2200"

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_not_ready(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    fake_client.reachable = False
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_first_refresh_fails(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    original = fake_client.read_holding_registers

    async def fail_modes(self, address, **kwargs):
        if address == 20:
            fake_client.reachable = False
        return await original(self, address, **kwargs)

    fake_client.read_holding_registers = fail_modes
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


def _device_name(hass: HomeAssistant, entry: MockConfigEntry) -> str | None:
    device = dr.async_get(hass).async_get_device_by_identifier(
        (entry.domain, str(SERIAL)), entry.entry_id
    )
    assert device is not None
    return device.name


async def test_empty_title_restored_to_host(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    entry = setup_integration
    hass.config_entries.async_update_entry(entry, title="")
    await hass.async_block_till_done()
    assert entry.title == "fpctrl01.local"
    assert _device_name(hass, entry) == "fpctrl01.local"


async def test_custom_title_kept(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    entry = setup_integration
    hass.config_entries.async_update_entry(entry, title="Salon")
    await hass.async_block_till_done()
    assert entry.title == "Salon"
    assert _device_name(hass, entry) == "Salon"


async def test_empty_title_restored_on_setup(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> None:
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(config_entry, title="")
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.title == "fpctrl01.local"
    assert _device_name(hass, config_entry) == "fpctrl01.local"
