"""Constants and fil-pilote logic for the Antarc FpControler integration."""

from __future__ import annotations

from enum import IntEnum
from typing import Final

DOMAIN: Final = "antarc_fpcontroler"
MANUFACTURER: Final = "Antarc"

CONF_CHANNELS: Final = "channels"
CONF_DUAL_CHANNELS: Final = "dual_channels"

DEFAULT_PORT: Final = 502
DEFAULT_CHANNELS: Final = 8
DEFAULT_SCAN_INTERVAL: Final = 30
CHANNEL_COUNTS: Final = (4, 8)

# Holding registers (FPControler mapping, firmware 22.00+).
REG_FW_REV: Final = 7
REG_SERIAL: Final = 17
REG_FP_BASE: Final = 20  # FP01 mode, FP02 is 21, ... FP08 is 27
REG_MODEL: Final = 97

# The Modbus device address is fixed to 20 on TCP models (manual, section 8.3).
MODBUS_SLAVE: Final = 20


class FpMode(IntEnum):
    """Fil-pilote mode register values."""

    OFF = 0
    FROST_PROTECTION = 1
    ECO = 2
    COMFORT_2 = 3
    COMFORT_1 = 4
    COMFORT = 5


MODE_TO_OPTION: Final[dict[FpMode, str]] = {
    FpMode.COMFORT: "comfort",
    FpMode.COMFORT_1: "comfort_1",
    FpMode.COMFORT_2: "comfort_2",
    FpMode.ECO: "eco",
    FpMode.FROST_PROTECTION: "frost_protection",
    FpMode.OFF: "off",
}
OPTION_TO_MODE: Final[dict[str, FpMode]] = {v: k for k, v in MODE_TO_OPTION.items()}

# Dual-heater "diode hack": one fil-pilote wire drives two heaters, each behind a
# diode of opposite direction. Heater A only sees the negative half-wave, heater B
# only the positive one. A heater with no half-wave on its side is in comfort (on);
# a heater seeing its half-wave is stopped.
#   comfort (no signal)        -> A on,  B on
#   frost protection (-1/2)    -> A on,  B off
#   off (+1/2)                 -> A off, B on
#   eco (full wave)            -> A off, B off
SIDE_A: Final = "a"
SIDE_B: Final = "b"

_DUAL_ENCODE: Final[dict[tuple[bool, bool], FpMode]] = {
    (True, True): FpMode.COMFORT,
    (True, False): FpMode.FROST_PROTECTION,
    (False, True): FpMode.OFF,
    (False, False): FpMode.ECO,
}


def dual_decode(value: int) -> tuple[bool, bool]:
    """Return the (heater A on, heater B on) state for a register value.

    Comfort -1/-2 (timed full-wave pulses) are mostly "no signal" and read as both on.
    """
    if value == FpMode.FROST_PROTECTION:
        return True, False
    if value == FpMode.OFF:
        return False, True
    if value == FpMode.ECO:
        return False, False
    return True, True


def dual_next_value(current: int, side: str, on: bool) -> FpMode:
    """Return the register value that switches one heater, keeping the other."""
    a_on, b_on = dual_decode(current)
    if side == SIDE_A:
        a_on = on
    elif side == SIDE_B:
        b_on = on
    else:
        raise ValueError(f"Unknown side: {side}")
    return _DUAL_ENCODE[(a_on, b_on)]
