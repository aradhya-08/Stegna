from PIL import Image, UnidentifiedImageError


def analyze_image(file_path):
    """Inspect basic properties of an image."""

    try:
        with Image.open(file_path) as image:
            image_info = {
                "format": image.format,
                "dimensions": image.size,
                "mode": image.mode,
            }

        return image_info

    except UnidentifiedImageError:
        raise ValueError(
            "The provided file is not a valid image."
        )

    except FileNotFoundError:
        raise FileNotFoundError(
            f"The file '{file_path}' does not exist."
        )
