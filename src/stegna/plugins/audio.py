import os
import struct
import wave
import math


KNOWN_CHUNKS = {
    "RIFF", "WAVE", "fmt ", "data", "LIST", "fact",
    "JUNK", "bext", "iXML", "cue ", "smpl", "inst",
    "PEAK", "cart", "ds64",
}


def inspect_wav_chunks(file_path):
    """Inspect RIFF chunks and extract INFO metadata from a WAV file."""

    with open(file_path, "rb") as file:
        data = file.read()

    result = {
        "chunks": [],
        "info_metadata": {},
        "unknown_chunks": [],
        "has_trailing_data": False,
        "trailing_bytes": 0,
        "is_truncated": False,
    }

    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return result

    declared_end = 8 + struct.unpack_from("<I", data, 4)[0]
    actual_end = min(declared_end, len(data))
    result["is_truncated"] = declared_end > len(data)

    if declared_end < len(data):
        result["has_trailing_data"] = True
        result["trailing_bytes"] = len(data) - declared_end

    position = 12

    while position + 8 <= actual_end:
        chunk_id = data[position:position + 4]
        chunk_size = struct.unpack_from("<I", data, position + 4)[0]
        chunk_start = position + 8
        chunk_end = chunk_start + chunk_size

        if chunk_end > actual_end:
            result["is_truncated"] = True
            break

        name = chunk_id.decode("ascii", errors="replace")

        result["chunks"].append({
            "id": name,
            "size_bytes": chunk_size,
        })

        if name not in KNOWN_CHUNKS:
            result["unknown_chunks"].append(name)

        if name == "LIST" and chunk_size >= 4:
            list_type = data[chunk_start:chunk_start + 4]

            if list_type == b"INFO":
                info_position = chunk_start + 4

                while info_position + 8 <= chunk_end:
                    tag = data[info_position:info_position + 4]
                    tag_size = struct.unpack_from(
                        "<I", data, info_position + 4
                    )[0]
                    value_start = info_position + 8
                    value_end = value_start + tag_size

                    if value_end > chunk_end:
                        break

                    key = tag.decode("ascii", errors="replace").strip()
                    value = data[value_start:value_end].rstrip(
                        b"\x00"
                    ).decode("utf-8", errors="replace").strip()

                    result["info_metadata"][key] = value
                    info_position = value_end + (tag_size % 2)

        position = chunk_end + (chunk_size % 2)

    return result


def analyze_pcm_samples(file_path, sample_width, channels):
    """Calculate basic statistics for 8-bit or 16-bit PCM audio."""

    with wave.open(str(file_path), "rb") as audio:
        frames = audio.readframes(audio.getnframes())

    if sample_width not in (1, 2):
        return {
            "supported": False,
            "reason": "Sample analysis supports only 8-bit and 16-bit PCM.",
        }

    if sample_width == 1:
        samples = [value - 128 for value in frames]
        minimum, maximum = -128, 127
    else:
        count = len(frames) // 2
        samples = list(struct.unpack("<" + "h" * count, frames))
        minimum, maximum = -32768, 32767

    if not samples:
        return {
            "supported": True,
            "sample_count": 0,
            "minimum": 0,
            "maximum": 0,
            "mean": 0,
            "rms": 0,
            "zero_sample_percentage": 0,
            "clipped_sample_percentage": 0,
            "lsb_zero_count": 0,
            "lsb_one_count": 0,
            "lsb_one_percentage": 0,
        }

    count = len(samples)
    zero_count = sum(value == 0 for value in samples)
    clipped_count = sum(
        value in (minimum, maximum) for value in samples
    )
    lsb_one_count = sum(value & 1 != 0 for value in samples)

    return {
        "supported": True,
        "sample_count": count,
        "minimum": min(samples),
        "maximum": max(samples),
        "mean": round(sum(samples) / count, 3),
        "rms": round(
            math.sqrt(sum(value * value for value in samples) / count),
            3,
        ),
        "zero_sample_percentage": round(zero_count / count * 100, 3),
        "clipped_sample_percentage": round(
            clipped_count / count * 100, 3
        ),
        "lsb_zero_count": count - lsb_one_count,
        "lsb_one_count": lsb_one_count,
        "lsb_one_percentage": round(lsb_one_count / count * 100, 3),
    }


def analyze_audio(file_path):
    """Inspect WAV properties, RIFF chunks and sample-level statistics."""

    try:
        with wave.open(str(file_path), "rb") as audio:
            channels = audio.getnchannels()
            sample_width = audio.getsampwidth()
            sample_rate = audio.getframerate()
            frame_count = audio.getnframes()

            duration = frame_count / sample_rate if sample_rate > 0 else 0

            result = {
                "format": "WAV",
                "channels": channels,
                "sample_width_bytes": sample_width,
                "sample_rate": sample_rate,
                "frame_count": frame_count,
                "duration_seconds": round(duration, 3),
                "compression_type": audio.getcomptype(),
                "size_bytes": os.path.getsize(file_path),
            }

        result["riff_analysis"] = inspect_wav_chunks(file_path)

        if result["compression_type"] == "NONE":
            result["sample_analysis"] = analyze_pcm_samples(
                file_path, sample_width, channels
            )

        return result

    except wave.Error as error:
        raise ValueError(
            f"Invalid or unsupported WAV file: {error}"
        ) from error

    except FileNotFoundError as error:
        raise FileNotFoundError(
            f'The file "{file_path}" does not exist.'
        ) from error
