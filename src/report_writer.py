"""Write CSV and JSON reports for file records."""

from __future__ import annotations

import csv
import json
import os
from typing import Dict, List

from .scanner import human_readable_size


# Keep the record type consistent across modules.
Record = Dict[str, object]


def write_reports(records: List[Record], out_dir: str) -> None:
    """Write all required reports into the output folder."""
    # Create the output directory if it does not exist.
    os.makedirs(out_dir, exist_ok=True)

    inventory_path = os.path.join(out_dir, "inventory.csv")
    largest_path = os.path.join(out_dir, "largest_files.csv")
    summary_path = os.path.join(out_dir, "summary.json")

    write_inventory_csv(records, inventory_path)
    write_largest_files_csv(records, largest_path, limit=50)
    write_summary_json(records, summary_path)


def write_inventory_csv(records: List[Record], path: str) -> None:
    """Write the full inventory CSV (one row per file)."""
    fieldnames = [
        "file_name",
        "full_path",
        "parent_folder",
        "extension",
        "category",
        "size_bytes",
        "readable_size",
        "modified_time",
    ]

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(record)


def write_largest_files_csv(records: List[Record], path: str, limit: int = 50) -> None:
    """Write a CSV of the largest files."""
    # Sort by size (largest first) and take the top N.
    sorted_records = sorted(
        records,
        key=lambda r: int(r.get("size_bytes", 0)),
        reverse=True,
    )
    top_records = sorted_records[:limit]
    write_inventory_csv(top_records, path)


def write_summary_json(records: List[Record], path: str) -> None:
    """Write a small JSON summary with totals and category counts."""
    total_files = len(records)
    total_bytes = sum(int(r.get("size_bytes", 0)) for r in records)

    # Count files by category.
    by_category: Dict[str, int] = {}
    for record in records:
        category = str(record.get("category", "other"))
        by_category[category] = by_category.get(category, 0) + 1

    # Find the single largest file (if any exist).
    largest = None
    if records:
        largest = max(records, key=lambda r: int(r.get("size_bytes", 0)))

    summary = {
        "total_files": total_files,
        "total_bytes": total_bytes,
        "total_readable": human_readable_size(total_bytes),
        "files_by_category": by_category,
        "largest_file": {
            "file_name": largest.get("file_name"),
            "full_path": largest.get("full_path"),
            "size_bytes": largest.get("size_bytes"),
            "readable_size": largest.get("readable_size"),
        }
        if largest
        else None,
    }

    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
