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


def add_riff_chunk(path, chunk_id, payload, update_size=True):
    data = path.read_bytes()
    chunk = chunk_id.encode() + len(payload).to_bytes(4, 'little') + payload
    if len(payload) % 2:
        chunk += bytes([0])
    data += chunk
    if update_size:
        data = data[:4] + (len(data) - 8).to_bytes(4, 'little') + data[8:]
    path.write_bytes(data)


def test_detect_info_metadata(tmp_path):
    from stegna.plugins.audio import inspect_wav_chunks

    path = tmp_path / 'info.wav'
    create_wav(path, frame_count=10)
    value = b'Demo Track' + bytes([0])
    entry = b'INAM' + len(value).to_bytes(4, 'little') + value
    if len(value) % 2:
        entry += bytes([0])
    add_riff_chunk(path, 'LIST', b'INFO' + entry)

    result = inspect_wav_chunks(path)
    assert result['info_metadata']['INAM'] == 'Demo Track'


def test_detect_unknown_chunk(tmp_path):
    from stegna.plugins.audio import inspect_wav_chunks

    path = tmp_path / 'unknown.wav'
    create_wav(path, frame_count=10)
    add_riff_chunk(path, 'XTRA', b'test')

    result = inspect_wav_chunks(path)
    assert 'XTRA' in result['unknown_chunks']


def test_detect_trailing_data(tmp_path):
    from stegna.plugins.audio import inspect_wav_chunks

    path = tmp_path / 'trailing.wav'
    create_wav(path, frame_count=10)
    add_riff_chunk(path, 'JUNK', b'extra', update_size=False)

    result = inspect_wav_chunks(path)
    assert result['has_trailing_data'] is True
    assert result['trailing_bytes'] > 0


def test_detect_truncated_wav(tmp_path):
    from stegna.plugins.audio import inspect_wav_chunks

    path = tmp_path / 'truncated.wav'
    create_wav(path, frame_count=100)
    data = path.read_bytes()
    path.write_bytes(data[:-20])

    result = inspect_wav_chunks(path)
    assert result['is_truncated'] is True


def test_sample_level_analysis(tmp_path):
    import struct

    path = tmp_path / "samples.wav"

    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(struct.pack("<hhhh", 0, 1000, -1000, 32767))

    result = analyze_audio(path)["sample_analysis"]

    assert result["supported"] is True
    assert result["sample_count"] == 4
    assert result["minimum"] == -1000
    assert result["maximum"] == 32767
    assert result["zero_sample_percentage"] == 25.0
    assert result["clipped_sample_percentage"] == 25.0
    assert result["lsb_one_count"] == 1


def test_empty_wav_sample_analysis(tmp_path):
    path = tmp_path / "empty_samples.wav"
    create_wav(path, frame_count=0)

    result = analyze_audio(path)["sample_analysis"]

    assert result["supported"] is True
    assert result["sample_count"] == 0
    assert result["rms"] == 0


def test_unsupported_sample_width(tmp_path):
    path = tmp_path / "wide_samples.wav"
    create_wav(path, sample_width=3, frame_count=10)

    result = analyze_audio(path)["sample_analysis"]

    assert result["supported"] is False
