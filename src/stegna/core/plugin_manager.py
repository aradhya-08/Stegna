from stegna.plugins.audio import analyze_audio
from stegna.plugins.image import analyze_image
from stegna.plugins.pdf import analyze_pdf


PLUGINS = {
    "PNG": analyze_image,
    "BMP": analyze_image,
    "JPEG": analyze_image,
    "GIF": analyze_image,
    "WAV": analyze_audio,
    "PDF": analyze_pdf,
}


def get_plugin(file_type):
    """Return the analysis plugin for a given file type."""

    return PLUGINS.get(file_type)
