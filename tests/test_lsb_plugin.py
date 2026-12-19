
import pytest
from PIL import Image

from stegna.plugins.lsb import (
    replace_lsb,
    text_to_bits,
    bits_to_bytes,
    embed_message,
    extract_message,
)


def test_replace_lsb():
    assert replace_lsb(100, 1) == 101
    assert replace_lsb(101, 0) == 100


def test_text_to_bits():
    assert text_to_bits("A") == [0, 1, 0, 0, 0, 0, 0, 1]


def test_bits_to_bytes():
    assert bits_to_bytes([0, 1, 0, 0, 0, 0, 0, 1]) == b"A"


def test_embed_and_extract_english(tmp_path):
    input_path = tmp_path / "input.png"
    output_path = tmp_path / "encoded.png"

    Image.new("RGB", (100, 100), "white").save(input_path)

    embed_message(input_path, output_path, "HELLO")

    assert extract_message(output_path) == "HELLO"


def test_embed_and_extract_hindi(tmp_path):
    input_path = tmp_path / "input.png"
    output_path = tmp_path / "encoded.png"

    Image.new("RGB", (100, 100), "white").save(input_path)

    embed_message(input_path, output_path, "नमस्ते")

    assert extract_message(output_path) == "नमस्ते"


def test_empty_message(tmp_path):
    input_path = tmp_path / "input.png"
    output_path = tmp_path / "encoded.png"

    Image.new("RGB", (100, 100), "white").save(input_path)

    embed_message(input_path, output_path, "")

    assert extract_message(output_path) == ""


def test_insufficient_capacity(tmp_path):
    input_path = tmp_path / "small.png"
    output_path = tmp_path / "encoded.png"

    Image.new("RGB", (3, 3), "white").save(input_path)

    with pytest.raises(ValueError, match="capacity is insufficient"):
        embed_message(input_path, output_path, "HELLO")


def test_corrupted_header(tmp_path):
    input_path = tmp_path / "input.png"
    output_path = tmp_path / "encoded.png"

    Image.new("RGB", (100, 100), "white").save(input_path)

    embed_message(input_path, output_path, "HELLO")

    with Image.open(output_path) as original:
        image = original.convert("RGB")

    pixel = list(image.getpixel((0, 0)))
    pixel[0] = pixel[0] | 1
    image.putpixel((0, 0), tuple(pixel))
    image.save(output_path)

    with pytest.raises(ValueError, match="Invalid message length"):
        extract_message(output_path)
