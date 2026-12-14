from stegna.core.plugin_manager import get_plugin
from stegna.plugins.image import analyze_image


def test_png_plugin():
    assert get_plugin("PNG") is analyze_image


def test_bmp_plugin():
    assert get_plugin("BMP") is analyze_image


def test_unsupported_format():
    assert get_plugin("JPEG") is None


def test_unknown_format():
    assert get_plugin("Unknown") is None
