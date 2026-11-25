"""Tests for the dual-heater logic."""

import pytest

from custom_components.antarc_fpcontroler.const import (
    SIDE_A,
    SIDE_B,
    FpMode,
    dual_decode,
    dual_next_value,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (FpMode.COMFORT, (True, True)),
        (FpMode.COMFORT_1, (True, True)),
        (FpMode.COMFORT_2, (True, True)),
        (FpMode.FROST_PROTECTION, (True, False)),
        (FpMode.OFF, (False, True)),
        (FpMode.ECO, (False, False)),
    ],
)
def test_dual_decode(value: int, expected: tuple[bool, bool]) -> None:
    assert dual_decode(value) == expected


# Same truth table as the template switches in docs/homeassistant-config.yaml.
@pytest.mark.parametrize(
    ("current", "side", "on", "expected"),
    [
        (0, SIDE_A, True, 5),
        (5, SIDE_A, True, 5),
        (1, SIDE_A, True, 1),
        (2, SIDE_A, True, 1),
        (0, SIDE_A, False, 0),
        (5, SIDE_A, False, 0),
        (1, SIDE_A, False, 2),
        (2, SIDE_A, False, 2),
        (1, SIDE_B, True, 5),
        (5, SIDE_B, True, 5),
        (0, SIDE_B, True, 0),
        (2, SIDE_B, True, 0),
        (1, SIDE_B, False, 1),
        (5, SIDE_B, False, 1),
        (0, SIDE_B, False, 2),
        (2, SIDE_B, False, 2),
        (4, SIDE_A, False, 0),
        (3, SIDE_B, False, 1),
    ],
)
def test_dual_next_value(current: int, side: str, on: bool, expected: int) -> None:
    assert dual_next_value(current, side, on) == expected


def test_dual_next_value_bad_side() -> None:
    with pytest.raises(ValueError):
        dual_next_value(5, "c", True)
