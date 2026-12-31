import os

from PIL import ExifTags, Image, UnidentifiedImageError


EXIF_TAGS = {
    33434: "exposure_time",
    33437: "f_number",
    34855: "iso_speed",
    37386: "focal_length",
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

            metadata = {}

            for tag_id, value in exif.items():
                if tag_id == 0x8825:
                    continue
                name = EXIF_TAGS.get(tag_id, ExifTags.TAGS.get(tag_id, f"tag_{tag_id}"))
                key = name if tag_id in EXIF_TAGS else str(name).lower().replace(" ", "_")
                metadata[key] = str(value)

            try:
                exif_ifd = exif.get_ifd(0x8769)
                for tag_id, value in exif_ifd.items():
                    name = EXIF_TAGS.get(tag_id, ExifTags.TAGS.get(tag_id, f"tag_{tag_id}"))
                    key = name if tag_id in EXIF_TAGS else str(name).lower().replace(" ", "_")
                    metadata[key] = str(value)

                gps_info = exif.get_ifd(0x8825)
                if gps_info:
                    metadata["gps_info"] = {
                        ExifTags.GPSTAGS.get(tag_id, f"tag_{tag_id}"): str(value)
                        for tag_id, value in gps_info.items()
                    }
            except (AttributeError, KeyError, TypeError, ValueError):
                pass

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

        if image.format == "PNG":
            image_info["png_analysis"] = analyze_png_chunks(file_path)
        elif image.format == "JPEG":
            image_info["jpeg_analysis"] = analyze_jpeg_segments(file_path)
        elif image.format == "GIF":
            image_info["gif_analysis"] = analyze_gif_blocks(file_path)
        elif image.format == "BMP":
            image_info["bmp_analysis"] = analyze_bmp_structure(file_path)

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



def analyze_png_chunks(file_path):
    """Inspect PNG chunks and extract available text metadata."""
    import zlib

    known_chunks = {
        b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS",
        b"cHRM", b"gAMA", b"iCCP", b"sBIT", b"sRGB",
        b"bKGD", b"hIST", b"pHYs", b"sPLT", b"tIME",
        b"tEXt", b"zTXt", b"iTXt",
    }

    chunks = []
    text_metadata = {}
    unknown_chunks = []
    position = 8

    with open(file_path, "rb") as file:
        data = file.read()

    if not data.startswith(bytes.fromhex("89504e470d0a1a0a")):
        raise ValueError("The provided file is not a valid PNG.")

    while position + 12 <= len(data):
        length = int.from_bytes(data[position:position + 4], "big")
        chunk_type = data[position + 4:position + 8]
        chunk_end = position + 12 + length

        if chunk_end > len(data):
            raise ValueError("PNG contains a truncated chunk.")

        chunk_data = data[position + 8:position + 8 + length]
        chunk_name = chunk_type.decode("ascii", errors="replace")

        chunks.append({"type": chunk_name, "size": length})

        if chunk_type not in known_chunks:
            unknown_chunks.append(chunk_name)

        if chunk_type == b"tEXt":
            keyword, separator, value = chunk_data.partition(bytes([0]))
            if separator:
                text_metadata[keyword.decode("latin-1")] = value.decode("latin-1", errors="replace")

        elif chunk_type == b"zTXt":
            keyword, separator, rest = chunk_data.partition(bytes([0]))
            if separator and len(rest) >= 2 and rest[0] == 0:
                try:
                    text_metadata[keyword.decode("latin-1")] = zlib.decompress(rest[1:]).decode("latin-1", errors="replace")
                except zlib.error:
                    text_metadata[keyword.decode("latin-1")] = "[Invalid compressed text]"

        elif chunk_type == b"iTXt":
            keyword, separator, rest = chunk_data.partition(bytes([0]))
            if separator and len(rest) >= 2:
                flag, method = rest[0], rest[1]
                language, separator, rest = rest[2:].partition(bytes([0]))
                translated, separator, value = rest.partition(bytes([0]))
                if separator:
                    try:
                        if flag == 1 and method == 0:
                            value = zlib.decompress(value)
                        text_metadata[keyword.decode("latin-1")] = value.decode("utf-8", errors="replace")
                    except zlib.error:
                        text_metadata[keyword.decode("latin-1")] = "[Invalid compressed text]"

        if chunk_type == b"IEND":
            break

        position = chunk_end

    return {
        "chunks": chunks,
        "chunk_count": len(chunks),
        "text_metadata": text_metadata,
        "unknown_chunks": unknown_chunks,
    }


def analyze_jpeg_segments(file_path):
    """Inspect JPEG marker segments and their declared sizes."""
    with open(file_path, "rb") as file:
        data = file.read()

    if not data.startswith(bytes.fromhex("ffd8")):
        raise ValueError("The provided file is not a valid JPEG.")

    segments = []
    position = 2
    malformed = False
    standalone = {0x01, *range(0xD0, 0xDA)}

    while position < len(data):
        if data[position] != 0xFF:
            malformed = True
            break

        while position < len(data) and data[position] == 0xFF:
            position += 1

        if position >= len(data):
            malformed = True
            break

        marker = data[position]
        position += 1

        if marker == 0x00:
            continue

        if marker in standalone or marker == 0xD9:
            segments.append({"marker": f"FF{marker:02X}", "size": 0})
            if marker == 0xD9:
                break
            continue

        if position + 2 > len(data):
            malformed = True
            break

        length = int.from_bytes(data[position:position + 2], "big")

        if length < 2 or position + length > len(data):
            malformed = True
            break

        segments.append({"marker": f"FF{marker:02X}", "size": length})
        position += length

        if marker == 0xDA:
            break

    return {
        "segments": segments,
        "segment_count": len(segments),
        "malformed_segment_data": malformed,
    }


def analyze_gif_blocks(file_path):
    """Inspect GIF headers, image descriptors, color tables and extensions."""
    with open(file_path, "rb") as file:
        data = file.read()

    if len(data) < 13 or data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("Invalid or truncated GIF file.")

    version = data[:6].decode("ascii")
    width = int.from_bytes(data[6:8], "little")
    height = int.from_bytes(data[8:10], "little")
    packed = data[10]

    position = 13
    global_table = bool(packed & 0x80)
    global_table_entries = 0

    if global_table:
        global_table_entries = 2 ** ((packed & 0x07) + 1)
        position += global_table_entries * 3

    if position > len(data):
        raise ValueError("Truncated GIF global color table.")

    images = []
    applications = []
    comments = []
    extension_counts = {}
    malformed = False
    trailer_found = False

    def read_sub_blocks(pos):
        blocks = []
        while pos < len(data):
            size = data[pos]
            pos += 1
            if size == 0:
                return blocks, pos, True
            if pos + size > len(data):
                return blocks, len(data), False
            blocks.append(data[pos:pos + size])
            pos += size
        return blocks, pos, False

    while position < len(data):
        block_type = data[position]
        position += 1

        if block_type == 0x3B:
            trailer_found = True
            break

        if block_type == 0x2C:
            if position + 9 > len(data):
                malformed = True
                break

            left = int.from_bytes(data[position:position + 2], "little")
            top = int.from_bytes(data[position + 2:position + 4], "little")
            image_width = int.from_bytes(data[position + 4:position + 6], "little")
            image_height = int.from_bytes(data[position + 6:position + 8], "little")
            image_packed = data[position + 8]
            position += 9

            local_table = bool(image_packed & 0x80)
            local_entries = 0

            if local_table:
                local_entries = 2 ** ((image_packed & 0x07) + 1)
                position += local_entries * 3

            if position >= len(data):
                malformed = True
                break

            position += 1  # LZW minimum code size
            _, position, valid = read_sub_blocks(position)

            images.append({
                "left": left,
                "top": top,
                "width": image_width,
                "height": image_height,
                "local_color_table": local_table,
                "local_color_table_entries": local_entries,
            })

            if not valid:
                malformed = True
                break

        elif block_type == 0x21:
            if position >= len(data):
                malformed = True
                break

            label = data[position]
            position += 1
            extension_counts[label] = extension_counts.get(label, 0) + 1

            if label == 0xF9:
                if position >= len(data):
                    malformed = True
                    break
                size = data[position]
                position += 1
                if size != 4 or position + size >= len(data):
                    malformed = True
                    break
                position += size
                if data[position] != 0:
                    malformed = True
                    break
                position += 1

            else:
                first_block = None

                if label in (0xFF, 0x01):
                    if position >= len(data):
                        malformed = True
                        break
                    size = data[position]
                    position += 1
                    if position + size > len(data):
                        malformed = True
                        break
                    first_block = data[position:position + size]
                    position += size

                blocks, position, valid = read_sub_blocks(position)

                if not valid:
                    malformed = True
                    break

                if label == 0xFE:
                    comments.append(b"".join(blocks).decode("latin-1"))

                elif label == 0xFF and first_block is not None:
                    applications.append(first_block.decode("latin-1", errors="replace"))

        else:
            malformed = True
            break

    return {
        "version": version,
        "logical_screen": {"width": width, "height": height},
        "global_color_table": global_table,
        "global_color_table_entries": global_table_entries,
        "image_count": len(images),
        "images": images,
        "application_extensions": applications,
        "comments": comments,
        "extension_counts": extension_counts,
        "trailer_found": trailer_found,
        "malformed_data": malformed or not trailer_found,
    }


def analyze_bmp_structure(file_path):
    """Inspect the Windows BMP file header and DIB information header."""
    with open(file_path, "rb") as file:
        data = file.read()

    if len(data) < 18 or data[:2] != b"BM":
        raise ValueError("Invalid or truncated BMP file.")

    declared_size = int.from_bytes(data[2:6], "little")
    pixel_offset = int.from_bytes(data[10:14], "little")
    dib_size = int.from_bytes(data[14:18], "little")

    if dib_size < 40:
        raise ValueError("Unsupported BMP DIB header size.")

    header_end = 14 + dib_size

    if len(data) < header_end:
        raise ValueError("Truncated BMP DIB header.")

    width = int.from_bytes(data[18:22], "little", signed=True)
    height = int.from_bytes(data[22:26], "little", signed=True)
    planes = int.from_bytes(data[26:28], "little")
    bits_per_pixel = int.from_bytes(data[28:30], "little")
    compression = int.from_bytes(data[30:34], "little")
    image_size = int.from_bytes(data[34:38], "little")
    x_pixels_per_meter = int.from_bytes(data[38:42], "little", signed=True)
    y_pixels_per_meter = int.from_bytes(data[42:46], "little", signed=True)
    colors_used = int.from_bytes(data[46:50], "little")

    compression_types = {
        0: "BI_RGB",
        1: "BI_RLE8",
        2: "BI_RLE4",
        3: "BI_BITFIELDS",
        4: "BI_JPEG",
        5: "BI_PNG",
        6: "BI_ALPHABITFIELDS",
    }

    malformed = (
        pixel_offset < header_end
        or pixel_offset > len(data)
        or declared_size > len(data)
        or planes != 1
    )

    return {
        "declared_file_size": declared_size,
        "actual_file_size": len(data),
        "dib_header_size": dib_size,
        "pixel_data_offset": pixel_offset,
        "width": width,
        "height": height,
        "bits_per_pixel": bits_per_pixel,
        "planes": planes,
        "compression": compression_types.get(
            compression, f"UNKNOWN ({compression})"
        ),
        "image_data_size": image_size,
        "horizontal_resolution": x_pixels_per_meter,
        "vertical_resolution": y_pixels_per_meter,
        "colors_used": colors_used,
        "bytes_before_pixel_data": max(0, pixel_offset - header_end),
        "malformed_header": malformed,
    }
