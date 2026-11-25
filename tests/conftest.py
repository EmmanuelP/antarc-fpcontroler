"""Fixtures for the Antarc FpControler tests."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass, field
from typing import Any
from unittest.mock import patch

from homeassistant.const import CONF_HOST, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from pymodbus.exceptions import ConnectionException
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.antarc_fpcontroler.const import (
    CONF_CHANNELS,
    CONF_DUAL_CHANNELS,
    CONF_SLAVE,
    DOMAIN,
)

SERIAL = 4242


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: Any) -> None:
    """Enable custom integrations in all tests."""


@dataclass
class _Response:
    registers: list[int] = field(default_factory=list)
    error: bool = False

    def isError(self) -> bool:
        return self.error


class FakeModbusClient:
    """In-memory stand-in for AsyncModbusTcpClient."""

    registers: dict[int, int]
    reachable: bool = True
    writes: list[tuple[int, int, int]]

    def __init__(self, host: str, **kwargs: Any) -> None:
        self.host = host
        self.connected = False

    async def connect(self) -> bool:
        self.connected = type(self).reachable
        return self.connected

    def close(self) -> None:
        self.connected = False

    async def read_holding_registers(
        self, address: int, *, count: int = 1, device_id: int = 1
    ) -> _Response:
        if not type(self).reachable:
            raise ConnectionException("unreachable")
        return _Response(
            [type(self).registers.get(address + i, 0) for i in range(count)]
        )

    async def write_register(
        self, address: int, value: int, *, device_id: int = 1
    ) -> _Response:
        if not type(self).reachable:
            raise ConnectionException("unreachable")
        type(self).registers[address] = value
        type(self).writes.append((device_id, address, value))
        return _Response()


@pytest.fixture
def fake_client() -> Generator[type[FakeModbusClient]]:
    """Patch pymodbus with an in-memory controller."""
    client = type(
        "Client",
        (FakeModbusClient,),
        {
            "registers": {7: 2200, 17: SERIAL, 97: 8} | {20 + i: 5 for i in range(8)},
            "reachable": True,
            "writes": [],
        },
    )
    with patch("custom_components.antarc_fpcontroler.hub.AsyncModbusTcpClient", client):
        yield client


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Return a config entry with channel 1 configured as dual heater."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="fpctrl01",
        unique_id=str(SERIAL),
        data={
            CONF_HOST: "fpctrl01.local",
            CONF_PORT: 502,
            CONF_SLAVE: 20,
            CONF_CHANNELS: 8,
        },
        options={CONF_SCAN_INTERVAL: 30, CONF_DUAL_CHANNELS: ["1"]},
    )


@pytest.fixture
async def setup_integration(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    fake_client: type[FakeModbusClient],
) -> MockConfigEntry:
    """Set up the integration."""
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry
