import os

from PIL import Image, UnidentifiedImageError


EXIF_TAGS = {
    271: "camera_make",
    272: "camera_model",
    274: "orientation",
    305: "software",
    306: "datetime",
    36867: "datetime_original",
}


def inspect_trailing_data(file_path, file_format):
    """Check for bytes after the expected end of supported image formats."""

    with open(file_path, "rb") as file:
        data = file.read()

    end_position = None

    if file_format == "JPEG":
        marker = data.find(b"\xff\xd9", 2)
        if marker != -1:
            end_position = marker + 2

    elif file_format == "PNG":
        position = 8

        while position + 12 <= len(data):
            chunk_length = int.from_bytes(
                data[position:position + 4], "big"
            )
            chunk_type = data[position + 4:position + 8]
            chunk_end = position + 12 + chunk_length

            if chunk_end > len(data):
                break

            if chunk_type == b"IEND":
                end_position = chunk_end
                break

            position = chunk_end

    elif file_format == "BMP":
        if len(data) >= 6:
            declared_size = int.from_bytes(data[2:6], "little")
            if 14 <= declared_size <= len(data):
                end_position = declared_size

    if end_position is None:
        return {
            "checked": False,
            "has_trailing_data": None,
            "trailing_bytes": None,
        }

    trailing_bytes = len(data) - end_position

    return {
        "checked": True,
        "has_trailing_data": trailing_bytes > 0,
        "trailing_bytes": trailing_bytes,
    }


def analyze_image(file_path):
    """Inspect basic properties and available EXIF metadata."""

    try:
        with Image.open(file_path) as image:
            exif = image.getexif()

            metadata = {
                name: str(exif[tag])
                for tag, name in EXIF_TAGS.items()
                if tag in exif
            }

            image_info = {
                "format": image.format,
                "dimensions": image.size,
                "mode": image.mode,
                "size_bytes": os.path.getsize(file_path),
                "frame_count": getattr(image, "n_frames", 1),
                "is_animated": getattr(image, "is_animated", False),
                "exif_metadata": metadata,
                "trailing_data": inspect_trailing_data(
                    file_path, image.format
                ),
                "lsb_analysis": analyze_lsb_distribution(image),
            }

        return image_info

    except UnidentifiedImageError as error:
        raise ValueError(
            "The provided file is not a valid image."
        ) from error

    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"The file '{file_path}' does not exist."
        ) from error


def analyze_lsb_distribution(image):
    """Measure the distribution of least-significant bits in RGB channels."""

    rgb_image = image.convert("RGB")
    zero_bits = 0
    one_bits = 0

    for pixel in rgb_image.get_flattened_data():
        for channel in pixel:
            if channel & 1:
                one_bits += 1
            else:
                zero_bits += 1

    total_bits = zero_bits + one_bits

    return {
        "total_bits_checked": total_bits,
        "zero_bits": zero_bits,
        "one_bits": one_bits,
        "one_bit_ratio": round(one_bits / total_bits, 4) if total_bits else 0,
    }
