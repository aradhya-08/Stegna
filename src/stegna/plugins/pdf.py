import os

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def analyze_pdf(file_path):
    """Inspect PDF metadata, structure and embedded attachments."""

    try:
        reader = PdfReader(str(file_path), strict=False)

        result = {
            "format": "PDF",
            "size_bytes": os.path.getsize(file_path),
            "is_encrypted": reader.is_encrypted,
            "page_count": None,
            "metadata": {},
            "page_dimensions_points": [],
            "has_extractable_text": None,
            "embedded_files": [],
            "embedded_file_count": 0,
        }

        # Do not attempt to bypass PDF encryption.
        if reader.is_encrypted:
            return result

        metadata = reader.metadata

        if metadata:
            for key in (
                "/Title", "/Author", "/Subject", "/Creator",
                "/Producer", "/CreationDate", "/ModDate",
            ):
                value = metadata.get(key)
                if value is not None:
                    result["metadata"][key.lstrip("/").lower()] = str(value)

        result["page_count"] = len(reader.pages)

        has_text = False

        for page in reader.pages:
            width = float(page.mediabox.width)
            height = float(page.mediabox.height)

            result["page_dimensions_points"].append({
                "width": round(width, 2),
                "height": round(height, 2),
            })

            if not has_text:
                extracted = page.extract_text()
                if extracted and extracted.strip():
                    has_text = True

        result["has_extractable_text"] = has_text

        attachments = reader.attachments

        for filename, file_contents in attachments.items():
            for content in file_contents:
                result["embedded_files"].append({
                    "filename": filename,
                    "size_bytes": len(content),
                })

        result["embedded_file_count"] = len(result["embedded_files"])

        return result

    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"The file '{file_path}' does not exist."
        ) from error

    except (PdfReadError, OSError, ValueError) as error:
        raise ValueError(
            f"Unable to analyse PDF file: {error}"
        ) from error
