"""Lightweight local server for the HTML report.

This server is localhost-only and exposes a tiny API:
- GET  /           -> report.html
- GET  /api/report -> JSON data for the report
- POST /api/open   -> open a file or folder (kind=file|folder)
- POST /api/reveal -> reveal a file in Finder

All file operations are read-only and only allow paths that exist in the
latest scan results.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List, Tuple
from urllib.parse import parse_qs, urlparse


Record = Dict[str, object]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve the file audit HTML report.")
    parser.add_argument(
        "--out",
        required=True,
        help="Output directory that contains report.html and CSV/JSON files",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host to bind (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to bind (default: 8000)",
    )
    return parser.parse_args()


def read_inventory_csv(out_dir: str) -> List[Record]:
    path = os.path.join(out_dir, "inventory.csv")
    records: List[Record] = []
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Convert numeric/boolean fields so the UI can sort/filter easily.
            row["size_bytes"] = int(row.get("size_bytes", "0") or 0)
            row["duplicate_name_count"] = int(row.get("duplicate_name_count", "0") or 0)
            row["is_duplicate_name"] = str(row.get("is_duplicate_name", "")).lower() == "true"
            records.append(row)
    return records


def read_summary_json(out_dir: str) -> Dict[str, object]:
    path = os.path.join(out_dir, "summary.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_report_data(out_dir: str) -> Tuple[List[Record], Dict[str, object], set, set]:
    records = read_inventory_csv(out_dir)
    summary = read_summary_json(out_dir)

    allowed_files = {os.path.abspath(r.get("full_path", "")) for r in records}
    allowed_folders = {os.path.dirname(path) for path in allowed_files if path}

    return records, summary, allowed_files, allowed_folders


def open_file(path: str) -> None:
    subprocess.run(["open", path], check=False)


def open_folder(path: str) -> None:
    subprocess.run(["open", path], check=False)


def reveal_file(path: str) -> None:
    subprocess.run(["open", "-R", path], check=False)


class ReportHandler(BaseHTTPRequestHandler):
    """HTTP handler for the report server."""

    def do_GET(self) -> None:  # noqa: N802 (keep method name for BaseHTTPRequestHandler)
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/report.html"):
            self.serve_report_html()
            return
        if parsed.path == "/api/report":
            self.serve_report_json()
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:  # noqa: N802 (keep method name for BaseHTTPRequestHandler)
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path == "/api/open":
            self.handle_open(query)
            return

        if parsed.path == "/api/reveal":
            self.handle_reveal(query)
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def serve_report_html(self) -> None:
        path = os.path.join(self.server.out_dir, "report.html")
        if not os.path.isfile(path):
            self.send_error(HTTPStatus.NOT_FOUND, "report.html not found")
            return

        with open(path, "r", encoding="utf-8") as f:
            content = f.read().encode("utf-8")

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def serve_report_json(self) -> None:
        try:
            records, summary, _allowed_files, _allowed_folders = load_report_data(self.server.out_dir)
        except FileNotFoundError:
            self.send_error(HTTPStatus.NOT_FOUND, "Report files not found. Run a scan first.")
            return

        payload = {
            "records": records,
            "summary": summary,
        }
        content = json.dumps(payload).encode("utf-8")

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def handle_open(self, query: Dict[str, List[str]]) -> None:
        kind = (query.get("kind") or [""])[0]
        path = (query.get("path") or [""])[0]
        path = os.path.abspath(path)

        try:
            _records, _summary, allowed_files, allowed_folders = load_report_data(self.server.out_dir)
        except FileNotFoundError:
            self.send_error(HTTPStatus.NOT_FOUND, "Report files not found. Run a scan first.")
            return

        if kind == "file" and path in allowed_files and os.path.exists(path):
            open_file(path)
            self.respond_ok()
            return

        if kind == "folder" and path in allowed_folders and os.path.exists(path):
            open_folder(path)
            self.respond_ok()
            return

        self.send_error(HTTPStatus.BAD_REQUEST, "Path not allowed")

    def handle_reveal(self, query: Dict[str, List[str]]) -> None:
        path = (query.get("path") or [""])[0]
        path = os.path.abspath(path)

        try:
            _records, _summary, allowed_files, _allowed_folders = load_report_data(self.server.out_dir)
        except FileNotFoundError:
            self.send_error(HTTPStatus.NOT_FOUND, "Report files not found. Run a scan first.")
            return

        if path in allowed_files and os.path.exists(path):
            reveal_file(path)
            self.respond_ok()
            return

        self.send_error(HTTPStatus.BAD_REQUEST, "Path not allowed")

    def respond_ok(self) -> None:
        payload = json.dumps({"ok": True}).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        # Keep the server output clean for beginners.
        return


class ReportServer(ThreadingHTTPServer):
    """Server class that stores the output directory."""

    def __init__(self, server_address: Tuple[str, int], out_dir: str):
        super().__init__(server_address, ReportHandler)
        self.out_dir = out_dir


def main() -> int:
    args = parse_args()

    out_dir = os.path.abspath(os.path.expanduser(args.out))
    if not os.path.isdir(out_dir):
        print(f"Error: output directory not found: {out_dir}")
        return 1

    server = ReportServer((args.host, args.port), out_dir)

    print(f"Serving report on http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
