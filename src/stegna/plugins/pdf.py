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
            "has_javascript": False,
            "javascript_count": 0,
            "annotations": [],
            "annotation_count": 0,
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

        root = reader.trailer.get("/Root", {})
        names = root.get("/Names", {})
        if hasattr(names, "get_object"):
            names = names.get_object()

        javascript = names.get("/JavaScript", {}) if names else {}
        if hasattr(javascript, "get_object"):
            javascript = javascript.get_object()

        js_names = javascript.get("/Names", []) if javascript else []
        result["javascript_count"] = sum(
            1 for index in range(1, len(js_names), 2)
            if js_names[index] is not None
        )

        open_action = root.get("/OpenAction")
        if open_action is not None:
            if hasattr(open_action, "get_object"):
                open_action = open_action.get_object()
            if isinstance(open_action, dict) and open_action.get("/S") == "/JavaScript":
                result["javascript_count"] += 1

        result["has_javascript"] = result["javascript_count"] > 0

        for page_number, page in enumerate(reader.pages, start=1):
            page_annotations = page.get("/Annots", [])
            if hasattr(page_annotations, "get_object"):
                page_annotations = page_annotations.get_object()

            for annotation_ref in page_annotations:
                annotation = annotation_ref.get_object()
                subtype = str(annotation.get("/Subtype", "Unknown"))
                action = annotation.get("/A")
                action_type = None

                if action is not None:
                    if hasattr(action, "get_object"):
                        action = action.get_object()
                    action_type = str(action.get("/S", "Unknown"))

                result["annotations"].append({
                    "page": page_number,
                    "subtype": subtype,
                    "has_action": action is not None,
                    "action_type": action_type,
                })

        result["annotation_count"] = len(result["annotations"])

        return result

    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"The file '{file_path}' does not exist."
        ) from error

    except (PdfReadError, OSError, ValueError) as error:
        raise ValueError(
            f"Unable to analyse PDF file: {error}"
        ) from error
