"""Tests for the icon translations."""

import json
from pathlib import Path

from custom_components.antarc_fpcontroler.const import MODE_TO_OPTION

COMPONENT_DIR = (
    Path(__file__).parent.parent / "custom_components" / "antarc_fpcontroler"
)


def _load(name: str) -> dict:
    return json.loads((COMPONENT_DIR / name).read_text(encoding="utf-8"))


def test_every_entity_has_icons() -> None:
    icons = _load("icons.json")["entity"]
    strings = _load("strings.json")["entity"]
    assert {(platform, key) for platform, keys in strings.items() for key in keys} == {
        (platform, key) for platform, keys in icons.items() for key in keys
    }
    for keys in icons.values():
        for entry in keys.values():
            assert entry["default"].startswith("mdi:")
            for icon in entry.get("state", {}).values():
                assert icon.startswith("mdi:")


def test_every_mode_has_an_icon() -> None:
    states = _load("icons.json")["entity"]["select"]["fp_mode"]["state"]
    assert set(states) == set(MODE_TO_OPTION.values())
