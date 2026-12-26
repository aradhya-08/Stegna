import pytest
from pypdf import PdfWriter

from stegna.plugins.pdf import analyze_pdf


def create_pdf(path, text=None):
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)

    if text:
        from reportlab.pdfgen import canvas

        canvas_obj = canvas.Canvas(str(path))
        canvas_obj.drawString(72, 720, text)
        canvas_obj.save()

        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return reader

    with open(path, "wb") as file:
        writer.write(file)


def test_analyze_basic_pdf(tmp_path):
    path = tmp_path / "sample.pdf"
    create_pdf(path)

    result = analyze_pdf(path)

    assert result["format"] == "PDF"
    assert result["page_count"] == 1
    assert result["is_encrypted"] is False
    assert result["has_extractable_text"] is False
    assert result["page_dimensions_points"][0]["width"] == 612
    assert result["page_dimensions_points"][0]["height"] == 792


def test_analyze_encrypted_pdf(tmp_path):
    path = tmp_path / "encrypted.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.encrypt("test-password")

    with open(path, "wb") as file:
        writer.write(file)

    result = analyze_pdf(path)

    assert result["is_encrypted"] is True
    assert result["page_count"] is None
    assert result["has_extractable_text"] is None


def test_invalid_pdf(tmp_path):
    path = tmp_path / "invalid.pdf"
    path.write_bytes(b"%PDF-this-is-not-a-valid-document")

    with pytest.raises(ValueError):
        analyze_pdf(path)


def test_missing_pdf():
    with pytest.raises(FileNotFoundError):
        analyze_pdf("does_not_exist.pdf")


def test_detect_embedded_file(tmp_path):
    path = tmp_path / 'with_attachment.pdf'

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_attachment('notes.txt', b'Stegna attachment test')

    with open(path, 'wb') as file:
        writer.write(file)

    result = analyze_pdf(path)

    assert result['embedded_file_count'] == 1
    assert result['embedded_files'][0]['filename'] == 'notes.txt'
    assert result['embedded_files'][0]['size_bytes'] == len(
        b'Stegna attachment test'
    )


def test_pdf_without_attachments(tmp_path):
    path = tmp_path / 'no_attachment.pdf'
    create_pdf(path)

    result = analyze_pdf(path)

    assert result['embedded_file_count'] == 0
    assert result['embedded_files'] == []


def test_detect_javascript(tmp_path):
    path = tmp_path / 'javascript.pdf'

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    from pypdf.generic import DictionaryObject, NameObject, TextStringObject

    action = DictionaryObject({
        NameObject("/S"): NameObject("/JavaScript"),
        NameObject("/JS"): TextStringObject("app.alert('PDF test');"),
    })
    writer.add_open_action(action)

    with open(path, 'wb') as file:
        writer.write(file)

    result = analyze_pdf(path)

    assert result['has_javascript'] is True
    assert result['javascript_count'] >= 1


def test_detect_annotations(tmp_path):
    from pypdf.generic import (
        ArrayObject, DictionaryObject, NameObject, NumberObject
    )

    path = tmp_path / 'annotations.pdf'
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)

    annotation = DictionaryObject({
        NameObject('/Type'): NameObject('/Annot'),
        NameObject('/Subtype'): NameObject('/Text'),
        NameObject('/Rect'): ArrayObject([
            NumberObject(10), NumberObject(10),
            NumberObject(100), NumberObject(100)
        ]),
    })

    page[NameObject('/Annots')] = ArrayObject([
        writer._add_object(annotation)
    ])

    with open(path, 'wb') as file:
        writer.write(file)

    result = analyze_pdf(path)

    assert result['annotation_count'] == 1
    assert result['annotations'][0]['subtype'] == '/Text'
    assert result['annotations'][0]['page'] == 1
