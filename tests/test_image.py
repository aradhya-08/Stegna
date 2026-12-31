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
    assert result["size_bytes"] > 0
    assert result["frame_count"] == 1
    assert result["is_animated"] is False


def test_analyze_bmp_image(tmp_path):
    file_path = tmp_path / "test.bmp"
    Image.new("RGB", (100, 80), "blue").save(file_path)

    result = analyze_image(file_path)

    assert result["format"] == "BMP"
    assert result["dimensions"] == (100, 80)


def test_analyze_jpeg_image(tmp_path):
    file_path = tmp_path / "test.jpg"
    Image.new("RGB", (200, 150), "red").save(file_path, format="JPEG")

    result = analyze_image(file_path)

    assert result["format"] == "JPEG"
    assert result["dimensions"] == (200, 150)
    assert result["size_bytes"] > 0


def test_analyze_gif_image(tmp_path):
    file_path = tmp_path / "test.gif"
    Image.new("RGB", (120, 90), "green").save(file_path, format="GIF")

    result = analyze_image(file_path)

    assert result["format"] == "GIF"
    assert result["dimensions"] == (120, 90)
    assert result["frame_count"] == 1
    assert result["is_animated"] is False


def test_analyze_animated_gif(tmp_path):
    file_path = tmp_path / "animated.gif"

    frame1 = Image.new("RGB", (50, 50), "red")
    frame2 = Image.new("RGB", (50, 50), "blue")

    frame1.save(
        file_path,
        save_all=True,
        append_images=[frame2],
        duration=200,
        loop=0,
    )

    result = analyze_image(file_path)

    assert result["format"] == "GIF"
    assert result["frame_count"] == 2
    assert result["is_animated"] is True


def test_analyze_invalid_file(tmp_path):
    file_path = tmp_path / "test.txt"
    file_path.write_text("This is not an image")

    with pytest.raises(ValueError, match="not a valid image"):
        analyze_image(file_path)


def test_analyze_missing_file(tmp_path):
    file_path = tmp_path / "missing.png"

    with pytest.raises(FileNotFoundError, match="does not exist"):
        analyze_image(file_path)


def test_analyze_image_without_exif(tmp_path):
    file_path = tmp_path / "no_metadata.jpg"
    Image.new("RGB", (100, 80), "blue").save(file_path, format="JPEG")

    result = analyze_image(file_path)

    assert result["exif_metadata"] == {}


def test_analyze_image_with_exif(tmp_path):
    file_path = tmp_path / "metadata.jpg"

    image = Image.new("RGB", (100, 80), "blue")
    exif = Image.Exif()
    exif[271] = "Test Camera"
    exif[272] = "Model X"
    exif[306] = "2026:12:22 10:30:00"

    image.save(file_path, format="JPEG", exif=exif)

    result = analyze_image(file_path)

    assert result["exif_metadata"]["camera_make"] == "Test Camera"
    assert result["exif_metadata"]["camera_model"] == "Model X"
    assert result["exif_metadata"]["datetime"] == "2026:12:22 10:30:00"


def test_png_without_trailing_data(tmp_path):
    file_path = tmp_path / "clean.png"
    Image.new("RGB", (20, 20), "blue").save(file_path)

    result = analyze_image(file_path)

    assert result["trailing_data"]["checked"] is True
    assert result["trailing_data"]["has_trailing_data"] is False
    assert result["trailing_data"]["trailing_bytes"] == 0


def test_png_with_trailing_data(tmp_path):
    file_path = tmp_path / "appended.png"
    Image.new("RGB", (20, 20), "blue").save(file_path)

    with open(file_path, "ab") as file:
        file.write(b"EXTRA_TEST_DATA")

    result = analyze_image(file_path)

    assert result["trailing_data"]["checked"] is True
    assert result["trailing_data"]["has_trailing_data"] is True
    assert result["trailing_data"]["trailing_bytes"] == 15


def test_jpeg_with_trailing_data(tmp_path):
    file_path = tmp_path / "appended.jpg"
    Image.new("RGB", (20, 20), "red").save(file_path, format="JPEG")

    with open(file_path, "ab") as file:
        file.write(b"EXTRA_TEST_DATA")

    result = analyze_image(file_path)

    assert result["trailing_data"]["checked"] is True
    assert result["trailing_data"]["has_trailing_data"] is True
    assert result["trailing_data"]["trailing_bytes"] == 15


def test_gif_trailing_data_not_supported(tmp_path):
    file_path = tmp_path / "test.gif"
    Image.new("RGB", (20, 20), "green").save(file_path)

    result = analyze_image(file_path)

    assert result["trailing_data"]["checked"] is False


def test_lsb_distribution_all_zero(tmp_path):
    file_path = tmp_path / "even_pixels.png"
    Image.new("RGB", (2, 2), (100, 100, 100)).save(file_path)

    result = analyze_image(file_path)["lsb_analysis"]

    assert result["total_bits_checked"] == 12
    assert result["zero_bits"] == 12
    assert result["one_bits"] == 0
    assert result["one_bit_ratio"] == 0


def test_lsb_distribution_mixed_bits(tmp_path):
    file_path = tmp_path / "mixed_pixels.png"
    Image.new("RGB", (2, 2), (101, 102, 103)).save(file_path)

    result = analyze_image(file_path)["lsb_analysis"]

    assert result["total_bits_checked"] == 12
    assert result["zero_bits"] == 4
    assert result["one_bits"] == 8
    assert result["one_bit_ratio"] == round(8 / 12, 4)



def test_analyze_nested_exif_metadata(tmp_path):
    file_path = tmp_path / "nested_metadata.jpg"

    image = Image.new("RGB", (100, 80), "blue")
    exif = Image.Exif()
    exif[271] = "Test Camera"
    exif[272] = "Model X"

    exif._ifds[34665] = {
        33434: (1, 125),
        33437: (28, 10),
        34855: 200,
        37386: (50, 1),
    }

    image.save(file_path, format="JPEG", exif=exif)

    result = analyze_image(file_path)
    metadata = result["exif_metadata"]

    assert metadata["camera_make"] == "Test Camera"
    assert metadata["camera_model"] == "Model X"
    assert metadata["exposure_time"] == "(1, 125)"
    assert metadata["f_number"] == "(28, 10)"
    assert metadata["iso_speed"] == "200"
    assert metadata["focal_length"] == "(50, 1)"



def test_analyze_png_chunks(tmp_path):
    from PIL import PngImagePlugin
    from stegna.plugins.image import analyze_png_chunks

    path = tmp_path / "metadata.png"
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Comment", "Stegna PNG test")
    Image.new("RGB", (10, 10), "white").save(path, pnginfo=metadata)

    result = analyze_png_chunks(path)

    assert result["chunk_count"] >= 3
    assert result["chunks"][0]["type"] == "IHDR"
    assert result["chunks"][-1]["type"] == "IEND"
    assert result["text_metadata"]["Comment"] == "Stegna PNG test"


def test_analyze_png_truncated_chunk(tmp_path):
    from stegna.plugins.image import analyze_png_chunks

    path = tmp_path / "truncated.png"
    path.write_bytes(
        bytes.fromhex("89504e470d0a1a0a")
        + bytes.fromhex("00000010")
        + b"tEXt"
        + b"short"
    )

    with pytest.raises(ValueError, match="truncated chunk"):
        analyze_png_chunks(path)


def test_analyze_png_compressed_and_international_text(tmp_path):
    from PIL import PngImagePlugin
    from stegna.plugins.image import analyze_png_chunks

    path = tmp_path / "advanced_metadata.png"
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Compressed", "Stegna compressed test", zip=True)
    metadata.add_itxt("International", "Stegna international test", zip=True)
    metadata.add(b"vpAg", b"unknown payload")

    Image.new("RGB", (10, 10), "white").save(path, pnginfo=metadata)

    result = analyze_png_chunks(path)

    assert result["text_metadata"]["Compressed"] == "Stegna compressed test"
    assert result["text_metadata"]["International"] == "Stegna international test"
    assert "vpAg" in result["unknown_chunks"]



def test_analyze_jpeg_segments(tmp_path):
    file_path = tmp_path / "segments.jpg"
    Image.new("RGB", (100, 80), "red").save(file_path, format="JPEG")

    result = analyze_image(file_path)
    analysis = result["jpeg_analysis"]
    markers = [segment["marker"] for segment in analysis["segments"]]

    assert analysis["segment_count"] > 0
    assert "FFE0" in markers
    assert "FFDB" in markers
    assert "FFDA" in markers
    assert analysis["malformed_segment_data"] is False


def test_analyze_jpeg_truncated_segment(tmp_path):
    from stegna.plugins.image import analyze_jpeg_segments

    file_path = tmp_path / "truncated.jpg"
    file_path.write_bytes(bytes.fromhex("ffd8ffe00010") + b"short")

    result = analyze_jpeg_segments(file_path)

    assert result["malformed_segment_data"] is True


def test_analyze_gif_block_structure(tmp_path):
    file_path = tmp_path / "blocks.gif"
    frame1 = Image.new("RGB", (40, 30), "red")
    frame2 = Image.new("RGB", (40, 30), "blue")

    frame1.save(
        file_path,
        save_all=True,
        append_images=[frame2],
        duration=200,
        loop=0,
        comment=b"Stegna GIF test",
    )

    result = analyze_image(file_path)["gif_analysis"]

    assert result["version"] in ("GIF87a", "GIF89a")
    assert result["logical_screen"] == {"width": 40, "height": 30}
    assert result["image_count"] == 2
    assert result["global_color_table"] is True
    assert result["trailer_found"] is True
    assert result["malformed_data"] is False
    assert "NETSCAPE2.0" in result["application_extensions"]
    assert "Stegna GIF test" in result["comments"]


def test_analyze_truncated_gif_blocks(tmp_path):
    file_path = tmp_path / "truncated.gif"
    Image.new("RGB", (20, 20), "green").save(file_path, format="GIF")
    file_path.write_bytes(file_path.read_bytes()[:-1])

    result = analyze_image(file_path)["gif_analysis"]

    assert result["malformed_data"] is True
    assert result["trailer_found"] is False


def test_analyze_bmp_structure(tmp_path):
    file_path = tmp_path / "structure.bmp"
    Image.new("RGB", (100, 80), "blue").save(file_path, format="BMP")

    result = analyze_image(file_path)["bmp_analysis"]

    assert result["dib_header_size"] >= 40
    assert result["width"] == 100
    assert abs(result["height"]) == 80
    assert result["bits_per_pixel"] == 24
    assert result["planes"] == 1
    assert result["compression"] == "BI_RGB"
    assert result["pixel_data_offset"] >= 54
    assert result["declared_file_size"] == result["actual_file_size"]
    assert result["malformed_header"] is False


def test_analyze_bmp_invalid_pixel_offset(tmp_path):
    file_path = tmp_path / "invalid_offset.bmp"
    Image.new("RGB", (20, 20), "red").save(file_path, format="BMP")

    data = bytearray(file_path.read_bytes())
    data[10:14] = (10).to_bytes(4, "little")
    file_path.write_bytes(data)

    from stegna.plugins.image import analyze_bmp_structure

    result = analyze_bmp_structure(file_path)

    assert result["malformed_header"] is True
