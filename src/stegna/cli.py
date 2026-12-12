import argparse

from stegna.core.detector import detect_file_type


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

    args = parser.parse_args()

    if args.command == "info":
        try:
            file_type = detect_file_type(args.file)
            print(f"File: {args.file}")
            print(f"Detected format: {file_type}")

        except OSError as error:
            parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
