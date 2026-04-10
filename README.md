# File Audit (macOS, Python CLI)

A beginner-friendly, read-only file audit tool for macOS. It scans a directory and produces simple inventory reports so you can understand what is taking up space and what kinds of files you have.

## Safety
- Read-only by design
- No deletion, moving, renaming, or modification of scanned files
- Permission errors are skipped so the scan can continue

## Requirements
- Python 3.9+ (no external dependencies)

## Usage
Run from the project root:
```bash
python3 -m src.main --root ~/Documents --out ~/Desktop/file_audit_output
```

The output folder will be created if it does not exist.

## Reports
The tool writes these files to the output folder:
- `inventory.csv`: one row per file
- `largest_files.csv`: the largest files (top 50)
- `summary.json`: totals and category counts

## Inventory fields
Each file record includes:
- file name
- full path
- parent folder
- extension (without the dot, lowercase)
- category
- size in bytes
- readable size
- modified time (local time, ISO format)

## Categories
- documents
- spreadsheets
- slides
- images
- videos
- audio
- archives
- apps
- code
- other

## Project layout
- `src/main.py`: CLI entry point
- `src/scanner.py`: file scanning logic
- `src/classifier.py`: file category rules
- `src/report_writer.py`: report generation
- `requirements.txt`: empty on purpose (standard library only)
