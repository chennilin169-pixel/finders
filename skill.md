# File Audit Skill

## Goal
Build a beginner-friendly Python CLI tool for macOS that scans a user-specified directory and generates file inventory reports.

## Scope
This project is for file auditing only.

## Strict Rules
- Read-only by default
- Do not delete any files
- Do not move any files
- Do not rename any files
- Do not modify the scanned files
- Skip permission errors and continue
- Prefer compatibility with macOS
- Keep the code simple and easy for a beginner to read

## Required Outputs
The tool should generate:
- inventory.csv
- largest_files.csv
- summary.json

## Inventory Fields
Each file record should include:
- file name
- full path
- parent folder
- extension
- category
- size in bytes
- readable size
- modified time

## Categories
Use these categories:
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

## Project Requirements
Create a small Python project with:
- README.md
- requirements.txt
- src/main.py
- src/scanner.py
- src/classifier.py
- src/report_writer.py

## CLI Requirements
The command should support:
- --root
- --out

## Non-Goals
Do not add:
- auto-cleanup
- auto-organizing
- file deletion
- file moving
- GUI