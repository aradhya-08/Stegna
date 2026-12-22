SIGNATURES = {
    "PNG": b"\x89PNG\r\n\x1a\n",
    "BMP": b"BM",
    "JPEG": b"\xff\xd8\xff",
    "GIF": b"GIF8",
    "PDF": b"%PDF",
}


def detect_file_type(file_path):
    """Identify a file using its signature."""

    try:
        with open(file_path, "rb") as file:
            header = file.read(12)

    except OSError as error:
        raise OSError(
            f"Unable to read file '{file_path}': {error}"
        ) from error

    if header.startswith(b"RIFF") and header[8:12] == b"WAVE":
        return "WAV"

    for file_type, signature in SIGNATURES.items():
        if header.startswith(signature):
            return file_type

    return "Unknown"
