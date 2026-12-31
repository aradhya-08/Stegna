
import argparse
import json

from stegna.core.detector import detect_file_type
from stegna.core.plugin_manager import get_plugin
from stegna.plugins.lsb import embed_message, extract_message, extract_message_marker


def main():
    parser = argparse.ArgumentParser(
        prog="stegna",
        description="Multi-Format Steganography and Digital Forensics Toolkit",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    info_parser = subparsers.add_parser(
        "info",
        help="Identify the format of a file",
    )
    info_parser.add_argument("file", help="Path to the file to analyse")

    analyze_parser = subparsers.add_parser(
        "analyze",
        help="Analyze a file using its format-specific plugin",
    )
    analyze_parser.add_argument("file", help="Path to the file to analyse")
    analyze_parser.add_argument(
        "--output",
        help="Save analysis results as a JSON report",
    )

    embed_parser = subparsers.add_parser(
        "embed",
        help="Embed a text message into a PNG image",
    )
    embed_parser.add_argument("input", help="Path to the original image")
    embed_parser.add_argument("output", help="Path for the encoded PNG image")
    embed_parser.add_argument("message", help="Text message to embed")

    extract_parser = subparsers.add_parser(
        "extract",
        help="Extract a hidden text message from an image",
    )
    extract_parser.add_argument("file", help="Path to the encoded image")
    extract_parser.add_argument("--method", choices=("length", "marker"), default="length", help="Extraction format")

    args = parser.parse_args()

    try:
        if args.command == "embed":
            embed_message(args.input, args.output, args.message)
            print("Message embedded successfully!")
            print("Output image:", args.output)
            return

        if args.command == "extract":
            if args.method == "marker":
                message = extract_message_marker(args.file)
            else:
                message = extract_message(args.file)
            print("Extracted message:", message)
            return

        file_type = detect_file_type(args.file)

        if args.command == "info":
            print(f"File: {args.file}")
            print(f"Detected format: {file_type}")

        elif args.command == "analyze":
            plugin = get_plugin(file_type)

            print(f"File: {args.file}")
            print(f"Detected format: {file_type}")

            if plugin is None:
                print("No analysis plugin available for this format.")
                return

            result = plugin(args.file)

            if args.output:
                report = {
                    "file": args.file,
                    "detected_format": file_type,
                    "analysis": result,
                }
                with open(args.output, "w", encoding="utf-8") as report_file:
                    json.dump(report, report_file, indent=4, default=str)
                print("JSON report saved to:", args.output)

            print("\nAnalysis results:")
            for key, value in result.items():
                print(f"{key}: {value}")

    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
