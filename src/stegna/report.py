import hashlib
import json
from datetime import datetime


def calculate_sha256(file_path):
    digest = hashlib.sha256()

    with open(file_path, "rb") as source:
        for chunk in iter(lambda: source.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def collect_findings(analysis):
    findings = []

    def add(severity, title, explanation, recommendation):
        findings.append({
            "severity": severity,
            "title": title,
            "explanation": explanation,
            "recommendation": recommendation,
        })

    def inspect(value, path=""):
        if isinstance(value, dict):
            for key, item in value.items():
                name = f"{path}.{key}" if path else key
                normalized = key.lower()

                if normalized in ("has_trailing_data",) and item is True:
                    add(
                        "Medium",
                        "Trailing data detected",
                        f"Additional bytes were detected after the expected file structure at {name}.",
                        "Examine the appended bytes and determine whether they contain additional data.",
                    )

                elif normalized in ("unknown_chunks", "unknown_markers") and item:
                    add(
                        "Low",
                        "Unknown structural elements detected",
                        f"Unrecognized elements were reported at {name}.",
                        "Inspect the elements and compare them with the relevant file format specification.",
                    )

                elif normalized in ("malformed", "is_malformed", "truncated", "is_truncated") and item is True:
                    add(
                        "High",
                        "Malformed or truncated data detected",
                        f"The analysis reported a structural problem at {name}.",
                        "Inspect the affected file structure and verify the file against a trusted original.",
                    )

                elif normalized in ("javascript", "javascript_detected", "has_javascript") and item:
                    add(
                        "Medium",
                        "JavaScript content detected",
                        f"JavaScript-related content was reported at {name}.",
                        "Review the script and its context in an isolated analysis environment.",
                    )

                elif normalized in ("embedded_files", "embedded_files_detected") and item:
                    add(
                        "Low",
                        "Embedded files detected",
                        f"Embedded file content was reported at {name}.",
                        "Identify and separately inspect embedded files before opening them.",
                    )

                inspect(item, name)

        elif isinstance(value, list):
            for index, item in enumerate(value):
                inspect(item, f"{path}[{index}]")

    inspect(analysis)

    if not findings:
        add(
            "Info",
            "No flagged anomalies",
            "The available analysis checks did not report any of the currently recognized anomalies.",
            "Continue with manual review if the file is part of an investigation.",
        )

    return findings


def build_report(file_path, detected_format, analysis):
    import os

    details = os.stat(file_path)

    return {
        "report_title": "Stegna Digital Forensic Report",
        "generated_at": datetime.now().astimezone().isoformat(),
        "file": os.path.abspath(file_path),
        "detected_format": detected_format,
        "file_information": {
            "file": os.path.abspath(file_path),
            "file_name": os.path.basename(file_path),
            "detected_format": detected_format,
            "size_bytes": details.st_size,
            "metadata_changed_timestamp": datetime.fromtimestamp(
                details.st_ctime
            ).astimezone().isoformat(),
            "modified_timestamp": datetime.fromtimestamp(
                details.st_mtime
            ).astimezone().isoformat(),
            "sha256": calculate_sha256(file_path),
        },
        "findings": collect_findings(analysis),
        "analysis": analysis,
    }


def format_text_report(report):
    info = report["file_information"]
    lines = [
        "=" * 60,
        "             STEGNA DIGITAL FORENSIC REPORT",
        "=" * 60,
        "",
        "FILE INFORMATION",
        f"Name: {info['file_name']}",
        f"Path: {info['file']}",
        f"Format: {info['detected_format']}",
        f"Size: {info['size_bytes']} bytes",
        f"SHA-256: {info['sha256']}",
        f"Metadata changed: {info['metadata_changed_timestamp']}",
        f"Modified: {info['modified_timestamp']}",
        f"Report generated: {report['generated_at']}",
        "",
        "FINDINGS",
    ]

    for index, finding in enumerate(report["findings"], 1):
        lines.extend([
            "",
            f"{index}. [{finding['severity'].upper()}] {finding['title']}",
            f"Explanation: {finding['explanation']}",
            f"Recommendation: {finding['recommendation']}",
        ])

    lines.extend([
        "",
        "RAW ANALYSIS RESULTS",
        json.dumps(report["analysis"], indent=4, default=str),
        "",
        "=" * 60,
        "End of report",
        "=" * 60,
    ])

    return "\n".join(lines)
