"""Tests for the bundled brand images."""

from pathlib import Path

from PIL import Image
import pytest

BRAND_DIR = (
    Path(__file__).parent.parent / "custom_components" / "antarc_fpcontroler" / "brand"
)


@pytest.mark.parametrize(("name", "size"), [("icon.png", 256), ("icon@2x.png", 512)])
def test_brand_icon(name: str, size: int) -> None:
    with Image.open(BRAND_DIR / name) as image:
        assert image.format == "PNG"
        assert image.mode == "RGBA"
        assert image.size == (size, size)
        # Transparent background: the corners must be fully transparent.
        last = size - 1
        for corner in ((0, 0), (last, 0), (0, last), (last, last)):
            assert image.getpixel(corner)[3] == 0
