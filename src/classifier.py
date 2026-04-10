"""Simple file extension classifier.

We only use the file extension to pick a category. Unknown extensions
fall back to "other".
"""

from __future__ import annotations

from typing import Dict


# Map file extensions to the required categories.
CATEGORY_MAP: Dict[str, str] = {
    # Documents
    "txt": "documents",
    "pdf": "documents",
    "doc": "documents",
    "docx": "documents",
    "rtf": "documents",
    "md": "documents",
    # Spreadsheets
    "csv": "spreadsheets",
    "xls": "spreadsheets",
    "xlsx": "spreadsheets",
    "numbers": "spreadsheets",
    # Slides
    "ppt": "slides",
    "pptx": "slides",
    "key": "slides",
    # Images
    "jpg": "images",
    "jpeg": "images",
    "png": "images",
    "gif": "images",
    "heic": "images",
    "tif": "images",
    "tiff": "images",
    # Videos
    "mp4": "videos",
    "mov": "videos",
    "mkv": "videos",
    "avi": "videos",
    "m4v": "videos",
    # Audio
    "mp3": "audio",
    "wav": "audio",
    "m4a": "audio",
    "flac": "audio",
    "aac": "audio",
    # Archives
    "zip": "archives",
    "tar": "archives",
    "gz": "archives",
    "bz2": "archives",
    "7z": "archives",
    "rar": "archives",
    # Apps / installers
    "app": "apps",
    "dmg": "apps",
    "pkg": "apps",
    # Code
    "py": "code",
    "js": "code",
    "ts": "code",
    "jsx": "code",
    "tsx": "code",
    "java": "code",
    "c": "code",
    "cpp": "code",
    "h": "code",
    "hpp": "code",
    "rs": "code",
    "go": "code",
    "html": "code",
    "css": "code",
    "json": "code",
    "yml": "code",
    "yaml": "code",
    "sh": "code",
}


def classify_extension(extension: str) -> str:
    """Return a category name for a given extension."""
    if not extension:
        return "other"
    return CATEGORY_MAP.get(extension.lower(), "other")
