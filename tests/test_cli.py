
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
