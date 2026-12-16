"""Tests for the diagnostics."""

from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.antarc_fpcontroler.diagnostics import (
    async_get_config_entry_diagnostics,
)


async def test_diagnostics(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    result = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert result == {
        "entry": {
            "title": REDACTED,
            "unique_id": REDACTED,
            "data": {"host": REDACTED, "port": 502, "channels": 8},
            "options": {"scan_interval": 30, "dual_channels": ["1"]},
        },
        "controller": {"firmware": 2200, "serial": REDACTED, "model": 8},
        "coordinator": {
            "last_update_success": True,
            "update_interval": 30.0,
            "registers": [5] * 8,
        },
    }
