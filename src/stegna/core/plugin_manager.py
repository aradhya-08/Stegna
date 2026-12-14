from stegna.plugins.image import analyze_image


PLUGINS = {
    "PNG": analyze_image,
    "BMP": analyze_image,
}


def get_plugin(file_type):
    """Return the analysis plugin for a given file type."""

    return PLUGINS.get(file_type)
