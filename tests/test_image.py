import pytest
from PIL import Image

from stegna.plugins.image import analyze_image


def test_analyze_valid_image(tmp_path):
    file_path = tmp_path / "test.png"

    Image.new("RGB", (800, 600), "blue").save(file_path)

    result = analyze_image(file_path)

    assert result["format"] == "PNG"
    assert result["dimensions"] == (800, 600)
    assert result["mode"] == "RGB"


def test_analyze_invalid_file(tmp_path):
    file_path = tmp_path / "test.txt"
    file_path.write_text("This is not an image")

    with pytest.raises(ValueError, match="not a valid image"):
        analyze_image(file_path)


def test_analyze_missing_file(tmp_path):
    file_path = tmp_path / "missing.png"

    with pytest.raises(FileNotFoundError, match="does not exist"):
        analyze_image(file_path)
