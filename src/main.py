"""CLI entry point for the file audit tool.

Run this module from the project root:
    python3 -m src.main --root ~/Documents --out ~/Desktop/file_audit_output
"""

import argparse
import os
import sys

from .scanner import scan_directory
from .report_writer import write_reports


def parse_args() -> argparse.Namespace:
    """Define and parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Scan a directory and generate file inventory reports."
    )
    parser.add_argument(
        "--root",
        required=True,
        help="Root directory to scan",
    )
    parser.add_argument(
        "--out",
        required=True,
        help="Output directory for reports",
    )
    return parser.parse_args()


def main() -> int:
    """Main program flow."""
    args = parse_args()

    # Expand ~ to the user's home directory and normalize paths.
    root = os.path.abspath(os.path.expanduser(args.root))
    out_dir = os.path.abspath(os.path.expanduser(args.out))

    # Validate the root directory before scanning.
    if not os.path.isdir(root):
        print(f"Error: root directory not found: {root}", file=sys.stderr)
        return 1

    # Scan and build the list of file records (read-only).
    records = scan_directory(root)

    # Write the CSV/JSON reports to the output directory.
    write_reports(records, out_dir)

    # Simple summary for the user.
    print(f"Scanned: {root}")
    print(f"Files found: {len(records)}")
    print(f"Reports written to: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
