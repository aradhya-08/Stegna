
# Stegna

**Multi-Format Steganography and Digital Forensics Toolkit**

Stegna is a Python-based command-line toolkit developed to explore image steganography and basic digital forensics.

The project aims to provide a modular platform for identifying file formats, inspecting images, embedding text using Least Significant Bit (LSB) steganography, and extracting hidden messages.

## Current Features

- File format identification using file signatures.
- Basic image analysis (format, dimensions, and color mode).
- Modular plugin-based architecture.
- LSB-based text embedding and extraction.
- UTF-8 support, including non-English text.
- Image capacity validation before embedding.
- Basic validation of extracted message length.
- Command-line interface.
- Automated tests using pytest.

## Supported Formats

| Format | Current Support |
|---|---|
| PNG | Image analysis, EXIF metadata, chunk inspection, text metadata (tEXt, zTXt, iTXt), unknown chunk detection, trailing data detection, LSB analysis, embedding and extraction |
| BMP | Image analysis, DIB header inspection, color depth, compression, pixel-data offset and file-size validation, LSB embedding and extraction |
| JPEG | Image analysis, EXIF metadata, marker segment inspection and trailing data detection |
| GIF | Image analysis, frame count, animation detection, color table inspection, image descriptor parsing, application and comment extension extraction |
| WAV | Identification, RIFF chunk and INFO metadata inspection, trailing and truncated data detection, PCM sample statistics (8-bit and 16-bit), and sample LSB distribution |
| PDF | Identification and basic document analysis |

**Note:** LSB embedding supports PNG and BMP output. A 32-bit message-length header and CRC32 checksum are stored with each payload, and extraction verifies the checksum.

## Installation

Clone the repository:

```bash
git clone https://github.com/aradhya-08/stegna.git
cd stegna
```

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it on Linux or WSL:

```bash
source .venv/bin/activate
```

Install the project:

```bash
python3 -m pip install -e .
```

Install the dependencies:

```bash
python3 -m pip install Pillow pytest
```

## Usage

### 1. Identify a file

```bash
python3 -m stegna info samples/learning.png
```

### 2. Analyze an image

```bash
python3 -m stegna analyze samples/learning.png
```

### 3. Export a JSON forensic report

Analysis results can also be saved as a structured JSON report:

```bash
python3 -m stegna analyze samples/learning.png --output report.json
```

The report includes the file path, detected format, and analysis results.

### 4. Embed a text message

```bash
python3 -m stegna embed samples/large.png samples/encoded.png "Hello from Stegna!"
```

### 5. Extract a hidden message

Default length-prefixed extraction:

```bash
python3 -m stegna extract samples/encoded.png
```

Marker-based extraction (for images using an ending marker such as `$t3g0`):

```bash
python3 -m stegna extract challenge.png --method marker
```

### 6. View available commands

```bash
python3 -m stegna --help
```

## How LSB Steganography Works

LSB stands for Least Significant Bit.

Each RGB channel in a typical image has an 8-bit value. The least significant bit is the final bit in that value.

Stegna replaces selected least significant bits with message bits.

For example:

```text
Original:  01100100  (100)
Modified:  01100101  (101)
```

Only the least significant bit changes.

The current implementation:

1. Converts text into UTF-8 bytes.
2. Adds a 32-bit message-length header.
3. Converts the header and message into bits.
4. Embeds those bits into RGB image channels.
5. Extracts the header to determine message length.
6. Recovers and decodes the original text.

## Running Tests

Run the automated test suite:

```bash
pytest -v
```

## Project Structure

```text
stegna/
├── src/
│   └── stegna/
│       ├── core/
│       │   ├── detector.py
│       │   └── plugin_manager.py
│       ├── plugins/
│       │   ├── image.py
│       │   └── lsb.py
│       ├── cli.py
│       └── __main__.py
├── tests/
│   ├── test_cli.py
│   ├── test_detector.py
│   ├── test_image.py
│   ├── test_lsb_plugin.py
│   └── test_plugin_manager.py
├── pyproject.toml
└── README.md
```

## Current Limitations

- LSB embedding and extraction support RGB-based PNG and BMP images, with CRC32 payload integrity verification.
- Encoded output is saved as PNG.
- The current implementation embeds text messages, not arbitrary files.
- Image analysis is currently limited to basic properties.
- No advanced statistical steganalysis is implemented yet.
- Length-prefixed extraction validates the declared message length and UTF-8 decoding. Marker-based extraction searches for an ending marker and validates UTF-8. Neither method provides cryptographic authentication.

## Planned Improvements

- Enhanced PNG and BMP forensic analysis.
- Metadata inspection.
- Additional steganalysis techniques.
- Structured forensic reports.
- Support for additional media formats.
- Optional cryptographic protection for embedded payloads.

## Disclaimer

Stegna is an educational project intended for learning about steganography and digital forensics. Its findings should not be treated as definitive proof that an image contains hidden information.
