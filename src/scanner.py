"""Scan a directory and return file records.

This module is intentionally small and read-only. It only reads metadata
and never changes any files.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Dict, List

from .classifier import classify_extension


# Each record is a simple dict so it is easy to write to CSV/JSON.
Record = Dict[str, object]


def scan_directory(root: str) -> List[Record]:
    """Walk the directory tree and collect file metadata.

    Permission errors are skipped so the scan can continue.
    """
    records: List[Record] = []

    def onerror(_err: OSError) -> None:
        # os.walk calls this when it cannot enter a directory.
        # We intentionally ignore the error and keep going.
        return None

    # os.walk is recursive by default (it walks into subfolders).
    for dirpath, _dirnames, filenames in os.walk(root, onerror=onerror):
        for filename in filenames:
            full_path = os.path.join(dirpath, filename)

            # os.stat reads metadata only (size, timestamps, etc.).
            try:
                stat = os.stat(full_path)
            except OSError:
                # If we cannot read this file's metadata, skip it.
                continue

            extension = normalize_extension(os.path.splitext(filename)[1])
            category = classify_extension(extension)

            # Build a record that matches the required inventory fields.
            record: Record = {
                "file_name": filename,
                "full_path": os.path.abspath(full_path),
                "parent_folder": os.path.basename(dirpath),
                "extension": extension,
                "category": category,
                "size_bytes": stat.st_size,
                "readable_size": human_readable_size(stat.st_size),
                "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
            }
            records.append(record)

    # Add duplicate-name fields to every record.
    annotate_duplicate_names(records)

    return records


def annotate_duplicate_names(records: List[Record]) -> None:
    """Add duplicate-name fields to each record.

    We group by filename (case-insensitive). If a name appears more than
    once, it is considered a duplicate group.
    """
    # Group records by lowercase filename.
    groups: Dict[str, List[Record]] = {}
    for record in records:
        name = str(record.get("file_name", ""))
        key = name.lower()
        groups.setdefault(key, []).append(record)

    group_index = 0
    for group in groups.values():
        count = len(group)
        if count > 1:
            group_index += 1
            group_id = f"DN{group_index:04d}"
            for record in group:
                record["duplicate_name_group_id"] = group_id
                record["duplicate_name_count"] = count
                record["is_duplicate_name"] = True
        else:
            record = group[0]
            record["duplicate_name_group_id"] = ""
            record["duplicate_name_count"] = 1
            record["is_duplicate_name"] = False


def normalize_extension(ext: str) -> str:
    """Normalize a file extension (remove dot and lowercase)."""
    if not ext:
        return ""
    if ext.startswith("."):
        ext = ext[1:]
    return ext.lower()


def human_readable_size(num_bytes: int) -> str:
    """Convert bytes into a human-readable string (e.g., 10.5 MB)."""
    size = float(num_bytes)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"
