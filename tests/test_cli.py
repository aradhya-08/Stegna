
from PIL import Image

from stegna.cli import main


def test_cli_info(monkeypatch, tmp_path, capsys):
    file_path = tmp_path / "sample.png"
    Image.new("RGB", (10, 10), "white").save(file_path)

    monkeypatch.setattr(
        "sys.argv",
        ["stegna", "info", str(file_path)],
    )

    main()

    output = capsys.readouterr().out

    assert "Detected format: PNG" in output


def test_cli_analyze(monkeypatch, tmp_path, capsys):
    file_path = tmp_path / "sample.png"
    Image.new("RGB", (10, 10), "white").save(file_path)

    monkeypatch.setattr(
        "sys.argv",
        ["stegna", "analyze", str(file_path)],
    )

    main()

    output = capsys.readouterr().out

    assert "Analysis results:" in output
    assert "dimensions: (10, 10)" in output


def test_cli_embed_and_extract(monkeypatch, tmp_path, capsys):
    input_path = tmp_path / "input.png"
    output_path = tmp_path / "encoded.png"

    Image.new("RGB", (100, 100), "white").save(input_path)

    monkeypatch.setattr(
        "sys.argv",
        [
            "stegna",
            "embed",
            str(input_path),
            str(output_path),
            "Stegna test",
        ],
    )

    main()

    assert output_path.exists()

    monkeypatch.setattr(
        "sys.argv",
        ["stegna", "extract", str(output_path)],
    )

    main()

    output = capsys.readouterr().out

    assert "Extracted message: Stegna test" in output


def test_cli_extract_marker(monkeypatch, tmp_path, capsys):
    from stegna.plugins.lsb import replace_lsb

    path = tmp_path / "marker.png"
    Image.new("RGB", (100, 100), "white").save(path)

    with Image.open(path) as original:
        image = original.convert("RGB")

    data = b"CLI marker test$t3g0"
    bits = [(byte >> pos) & 1 for byte in data for pos in range(7, -1, -1)]
    pixels = list(image.get_flattened_data())
    index = 0

    for i, pixel in enumerate(pixels):
        updated = list(pixel)
        for channel in range(3):
            if index >= len(bits):
                break
            updated[channel] = replace_lsb(updated[channel], bits[index])
            index += 1
        pixels[i] = tuple(updated)
        if index >= len(bits):
            break

    image.putdata(pixels)
    image.save(path)

    monkeypatch.setattr("sys.argv", ["stegna", "extract", str(path), "--method", "marker"])
    main()

    assert "Extracted message: CLI marker test" in capsys.readouterr().out

def test_cli_analyze_json_report(monkeypatch, tmp_path, capsys):
    import json

    file_path = tmp_path / "sample.png"
    report_path = tmp_path / "report.json"
    Image.new("RGB", (10, 10), "white").save(file_path)

    monkeypatch.setattr(
        "sys.argv",
        ["stegna", "analyze", str(file_path), "--output", str(report_path)],
    )

    main()

    assert report_path.exists()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["detected_format"] == "PNG"
    assert report["analysis"]["dimensions"] == [10, 10]
    assert "JSON report saved to:" in capsys.readouterr().out


def test_cli_detailed_json_report(monkeypatch, tmp_path):
    import hashlib
    import json

    file_path = tmp_path / "sample.png"
    report_path = tmp_path / "detailed.json"
    Image.new("RGB", (10, 10), "white").save(file_path)

    monkeypatch.setattr(
        "sys.argv",
        ["stegna", "analyze", str(file_path),
         "--output", str(report_path), "--format", "json"],
    )

    main()

    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert report["report_title"] == "Stegna Digital Forensic Report"
    assert report["detected_format"] == "PNG"
    assert report["file_information"]["sha256"] == hashlib.sha256(
        file_path.read_bytes()
    ).hexdigest()
    assert report["findings"]
    assert "severity" in report["findings"][0]
    assert report["analysis"]["dimensions"] == [10, 10]


def test_cli_text_report(monkeypatch, tmp_path):
    file_path = tmp_path / "sample.png"
    report_path = tmp_path / "detailed.txt"
    Image.new("RGB", (10, 10), "white").save(file_path)

    monkeypatch.setattr(
        "sys.argv",
        ["stegna", "analyze", str(file_path),
         "--output", str(report_path), "--format", "txt"],
    )

    main()

    report = report_path.read_text(encoding="utf-8")

    assert "STEGNA DIGITAL FORENSIC REPORT" in report
    assert "SHA-256:" in report
    assert "FINDINGS" in report
    assert "RAW ANALYSIS RESULTS" in report
