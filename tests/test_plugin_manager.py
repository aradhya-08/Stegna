from stegna.core.plugin_manager import get_plugin
from stegna.plugins.image import analyze_image
from stegna.plugins.pdf import analyze_pdf


def test_png_plugin():
    assert get_plugin("PNG") is analyze_image


def test_bmp_plugin():
    assert get_plugin("BMP") is analyze_image


def test_jpeg_plugin():
    assert get_plugin("JPEG") is analyze_image


def test_gif_plugin():
    assert get_plugin("GIF") is analyze_image


def test_pdf_plugin():
    assert get_plugin("PDF") is analyze_pdf


def test_unknown_format():
    assert get_plugin("Unknown") is None


def test_wav_plugin():
    from stegna.plugins.audio import analyze_audio

    assert get_plugin("WAV") is analyze_audio
