
import zlib

from PIL import Image, UnidentifiedImageError


def replace_lsb(value, bit):
    """Replace the least significant bit of a channel value."""

    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError("Pixel value must be an integer.")

    if not 0 <= value <= 255:
        raise ValueError("Pixel value must be between 0 and 255.")

    if bit not in (0, 1):
        raise ValueError("Message bit must be 0 or 1.")

    return (value & ~1) | bit


def text_to_bits(message):
    """Convert UTF-8 text into a list of bits."""

    data = message.encode("utf-8")

    return [
        (byte >> position) & 1
        for byte in data
        for position in range(7, -1, -1)
    ]


def bits_to_bytes(bits):
    """Convert groups of eight bits into bytes."""

    if len(bits) % 8 != 0:
        raise ValueError("Bit count must be a multiple of 8.")

    return bytes(
        int("".join(map(str, bits[i:i + 8])), 2)
        for i in range(0, len(bits), 8)
    )


def embed_message(input_path, output_path, message):
    """Embed UTF-8 text into an RGB image using LSB."""

    if not isinstance(message, str):
        raise TypeError("Message must be a string.")

    data = message.encode("utf-8")
    header = len(data).to_bytes(4, "big") + zlib.crc32(data).to_bytes(4, "big")

    all_bits = [
        (byte >> position) & 1
        for byte in header + data
        for position in range(7, -1, -1)
    ]

    try:
        with Image.open(input_path) as original:
            image = original.convert("RGB")
    except UnidentifiedImageError as error:
        raise ValueError("The provided file is not a valid image.") from error

    modified = image.copy()
    capacity = modified.width * modified.height * 3

    if capacity < len(all_bits):
        raise ValueError(
            f"Image capacity is insufficient. "
            f"Required: {len(all_bits)} bits, "
            f"Available: {capacity} bits."
        )

    pixels = list(modified.get_flattened_data())
    bit_index = 0

    for pixel_index, pixel in enumerate(pixels):
        new_pixel = list(pixel)

        for channel_index in range(3):
            if bit_index >= len(all_bits):
                break

            new_pixel[channel_index] = replace_lsb(
                new_pixel[channel_index],
                all_bits[bit_index],
            )

            bit_index += 1

        pixels[pixel_index] = tuple(new_pixel)

        if bit_index >= len(all_bits):
            break

    modified.putdata(pixels)
    output_format = "BMP" if str(output_path).lower().endswith(".bmp") else "PNG"
    modified.save(output_path, format=output_format)


def extract_message(image_path):
    """Extract UTF-8 text from an RGB image using LSB."""

    try:
        with Image.open(image_path) as original:
            image = original.convert("RGB")
    except UnidentifiedImageError as error:
        raise ValueError("The provided file is not a valid image.") from error

    pixels = list(image.get_flattened_data())
    capacity = image.width * image.height * 3

    if capacity < 32:
        raise ValueError("Image is too small to contain a header.")

    all_bits = [
        pixel[channel] & 1
        for pixel in pixels
        for channel in range(3)
    ]

    header = bits_to_bytes(all_bits[:32])
    message_length = int.from_bytes(header, "big")

    required_bits = 64 + message_length * 8

    if required_bits > capacity:
        raise ValueError("Invalid message length or corrupted image.")

    checksum = int.from_bytes(bits_to_bytes(all_bits[32:64]), "big")
    message_bits = all_bits[64:required_bits]
    message_bytes = bits_to_bytes(message_bits)

    if zlib.crc32(message_bytes) != checksum:
        raise ValueError("CRC32 checksum mismatch; extracted data may be corrupted.")

    try:
        return message_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(
            "Extracted data is not valid UTF-8 text."
        ) from error


def extract_message_marker(image_path, marker=b"$t3g0"):
    """Extract UTF-8 text ending with a specified byte marker."""

    if not isinstance(marker, bytes) or not marker:
        raise ValueError("Marker must be a non-empty bytes value.")

    try:
        with Image.open(image_path) as original:
            image = original.convert("RGB")
    except UnidentifiedImageError as error:
        raise ValueError("The provided file is not a valid image.") from error

    pixels = list(image.get_flattened_data())

    all_bits = [
        pixel[channel] & 1
        for pixel in pixels
        for channel in range(3)
    ]

    usable_bits = len(all_bits) - (len(all_bits) % 8)
    data = bits_to_bytes(all_bits[:usable_bits])

    if marker not in data:
        raise ValueError("Ending marker not found in image.")

    message_bytes = data.split(marker, 1)[0]

    try:
        return message_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(
            "Extracted data is not valid UTF-8 text."
        ) from error
