import argparse

from stegna.core.detector import detect_file_type
from stegna.core.plugin_manager import get_plugin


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

    info_parser.add_argument(
        "file",
        help="Path to the file to analyse",
    )

    analyze_parser = subparsers.add_parser(
        "analyze",
        help="Analyze a file using its format-specific plugin",
    )

    analyze_parser.add_argument(
        "file",
        help="Path to the file to analyse",
    )

    args = parser.parse_args()

    try:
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

            print("\nAnalysis results:")
            for key, value in result.items():
                print(f"{key}: {value}")

    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
