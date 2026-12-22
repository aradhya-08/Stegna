
import pytest

from src.stegna.core.detector import detect_file_type


@pytest.mark.parametrize(
    "file_type, signature",
    [
        ("PNG", b"\x89PNG\r\n\x1a\n"),
        ("BMP", b"BM"),
        ("JPEG", b"\xff\xd8\xff"),
        ("GIF", b"GIF8"),
        ("PDF", b"%PDF"),
    ],
)
def test_detect_known_file_types(tmp_path, file_type, signature):
    file_path = tmp_path / "sample"
    file_path.write_bytes(signature)

    assert detect_file_type(file_path) == file_type


def test_detect_unknown_file_type(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_bytes(b"Hello Stegna!")

    assert detect_file_type(file_path) == "Unknown"


def test_missing_file_raises_error(tmp_path):
    file_path = tmp_path / "missing.png"

    with pytest.raises(OSError, match="Unable to read file"):
        detect_file_type(file_path)


def test_detect_wav_file(tmp_path):
    file_path = tmp_path / "test.wav"

    file_path.write_bytes(
        b"RIFF" + b"\x00\x00\x00\x00" + b"WAVE" + b"\x00" * 20
    )

    assert detect_file_type(file_path) == "WAV"
