import os
import wave


def analyze_audio(file_path):
    """Inspect basic properties of an uncompressed WAV audio file."""

    try:
        with wave.open(str(file_path), "rb") as audio:
            channels = audio.getnchannels()
            sample_width = audio.getsampwidth()
            sample_rate = audio.getframerate()
            frame_count = audio.getnframes()

            duration = (
                frame_count / sample_rate
                if sample_rate > 0 else 0
            )

            return {
                "format": "WAV",
                "channels": channels,
                "sample_width_bytes": sample_width,
                "sample_rate": sample_rate,
                "frame_count": frame_count,
                "duration_seconds": round(duration, 3),
                "compression_type": audio.getcomptype(),
                "size_bytes": os.path.getsize(file_path),
            }

    except wave.Error as error:
        raise ValueError(
            f"Invalid or unsupported WAV file: {error}"
        ) from error

    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"The file '{file_path}' does not exist."
        ) from error
