import wave

import pytest

from stegna.plugins.audio import analyze_audio


def create_wav(path, channels=2, sample_width=2, sample_rate=44100,
               frame_count=44100):
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(channels)
        audio.setsampwidth(sample_width)
        audio.setframerate(sample_rate)
        audio.writeframes(
            b"\x00" * frame_count * channels * sample_width
        )


def test_analyze_wav(tmp_path):
    file_path = tmp_path / "test.wav"
    create_wav(file_path)

    result = analyze_audio(file_path)

    assert result["format"] == "WAV"
    assert result["channels"] == 2
    assert result["sample_width_bytes"] == 2
    assert result["sample_rate"] == 44100
    assert result["frame_count"] == 44100
    assert result["duration_seconds"] == 1.0
    assert result["compression_type"] == "NONE"
    assert result["size_bytes"] > 0


def test_analyze_mono_wav(tmp_path):
    file_path = tmp_path / "mono.wav"
    create_wav(
        file_path,
        channels=1,
        sample_width=1,
        sample_rate=22050,
        frame_count=22050,
    )

    result = analyze_audio(file_path)

    assert result["channels"] == 1
    assert result["sample_width_bytes"] == 1
    assert result["sample_rate"] == 22050
    assert result["duration_seconds"] == 1.0


def test_analyze_empty_wav(tmp_path):
    file_path = tmp_path / "empty.wav"
    create_wav(file_path, frame_count=0)

    result = analyze_audio(file_path)

    assert result["frame_count"] == 0
    assert result["duration_seconds"] == 0


def test_invalid_wav(tmp_path):
    file_path = tmp_path / "invalid.wav"
    file_path.write_bytes(b"not a wav file")

    with pytest.raises(ValueError, match="Invalid or unsupported WAV"):
        analyze_audio(file_path)


def test_missing_wav():
    with pytest.raises(FileNotFoundError):
        analyze_audio("missing.wav")
