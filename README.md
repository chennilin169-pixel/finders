# File Audit (macOS, Python CLI)

A beginner-friendly, read-only file audit tool for macOS. It scans a directory and produces simple inventory reports so you can understand what is taking up space and what kinds of files you have.

## Safety
- Read-only by design
- No deletion, moving, renaming, or modification of scanned files
- Permission errors are skipped so the scan can continue
- The local server only opens/reveals files that were found in the scan

## Requirements
- Python 3.9+ (no external dependencies)

## Step 1: Run a scan
Run from the project root:
```bash
python3 -m src.main --root ~/Documents --out ~/Desktop/file_audit_output
```

The output folder will be created if it does not exist.

## Step 2: View the HTML report
Start the local report server:
```bash
python3 -m src.server --out ~/Desktop/file_audit_output --port 8000
```

Then open the report in your browser:
[http://127.0.0.1:8000](http://127.0.0.1:8000)

## Reports
The tool writes these files to the output folder:
- `inventory.csv`: one row per file
- `largest_files.csv`: the largest files (top 50)
- `summary.json`: totals and category counts
- `duplicate_names.csv`: files that share the same name (case-insensitive)
- `report.html`: interactive report (use the local server)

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
- duplicate_name_group_id
- duplicate_name_count
- is_duplicate_name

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
- `src/main.py`: CLI entry point for scanning
- `src/scanner.py`: file scanning logic and duplicate-name detection
- `src/classifier.py`: file category rules
- `src/report_writer.py`: report generation (CSV/JSON/HTML)
- `src/server.py`: local report server and API
- `requirements.txt`: empty on purpose (standard library only)
