"""Thin async Modbus/TCP client for an FpControler."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .const import REG_FP_BASE, REG_FW_REV, REG_MODEL, REG_SERIAL

_LOGGER = logging.getLogger(__name__)


class FpControlerError(Exception):
    """Raised when the FpControler cannot be reached or answers with an error."""


@dataclass(frozen=True)
class FpControlerInfo:
    """Static device information."""

    firmware: int
    serial: int
    model: int


class FpControlerHub:
    """Serialised access to one FpControler."""

    def __init__(self, host: str, port: int, slave: int, channels: int) -> None:
        """Initialise the hub."""
        self.host = host
        self.port = port
        self.slave = slave
        self.channels = channels
        self._client = AsyncModbusTcpClient(host, port=port, timeout=3, retries=1)
        self._lock = asyncio.Lock()

    async def _ensure_connected(self) -> None:
        if not self._client.connected and not await self._client.connect():
            raise FpControlerError(f"Cannot connect to {self.host}:{self.port}")

    async def _read(self, address: int, count: int) -> list[int]:
        async with self._lock:
            await self._ensure_connected()
            try:
                result = await self._client.read_holding_registers(
                    address, count=count, device_id=self.slave
                )
            except ModbusException as err:
                raise FpControlerError(str(err)) from err
            if result.isError():
                raise FpControlerError(f"Error reading register {address}: {result}")
            return list(result.registers)

    async def async_read_info(self) -> FpControlerInfo:
        """Read firmware, serial and model numbers."""
        (firmware,) = await self._read(REG_FW_REV, 1)
        (serial,) = await self._read(REG_SERIAL, 1)
        (model,) = await self._read(REG_MODEL, 1)
        return FpControlerInfo(firmware=firmware, serial=serial, model=model)

    async def async_read_modes(self) -> list[int]:
        """Read the fil-pilote mode of every channel."""
        return await self._read(REG_FP_BASE, self.channels)

    async def async_read_mode(self, channel: int) -> int:
        """Read the fil-pilote mode of one channel (1-based)."""
        (value,) = await self._read(REG_FP_BASE + channel - 1, 1)
        return value

    async def async_write_mode(self, channel: int, value: int) -> None:
        """Write the fil-pilote mode of one channel (1-based)."""
        address = REG_FP_BASE + channel - 1
        async with self._lock:
            await self._ensure_connected()
            try:
                result = await self._client.write_register(
                    address, value, device_id=self.slave
                )
            except ModbusException as err:
                raise FpControlerError(str(err)) from err
            if result.isError():
                raise FpControlerError(f"Error writing register {address}: {result}")
        _LOGGER.debug("Wrote %s to register %s on %s", value, address, self.host)

    def close(self) -> None:
        """Close the connection."""
        self._client.close()
