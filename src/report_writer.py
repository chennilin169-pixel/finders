"""Write CSV, JSON, and HTML reports for file records."""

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
    duplicates_path = os.path.join(out_dir, "duplicate_names.csv")
    report_html_path = os.path.join(out_dir, "report.html")

    write_inventory_csv(records, inventory_path)
    write_largest_files_csv(records, largest_path, limit=50)
    write_summary_json(records, summary_path)
    write_duplicate_names_csv(records, duplicates_path)
    write_report_html(report_html_path)


def inventory_fieldnames() -> List[str]:
    """Return the CSV field order for inventory-style reports."""
    return [
        "file_name",
        "full_path",
        "parent_folder",
        "extension",
        "category",
        "size_bytes",
        "readable_size",
        "modified_time",
        "duplicate_name_group_id",
        "duplicate_name_count",
        "is_duplicate_name",
    ]


def write_inventory_csv(records: List[Record], path: str) -> None:
    """Write the full inventory CSV (one row per file)."""
    fieldnames = inventory_fieldnames()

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


def write_duplicate_names_csv(records: List[Record], path: str) -> None:
    """Write a CSV listing only duplicate-name files."""
    duplicates = [r for r in records if bool(r.get("is_duplicate_name"))]
    write_inventory_csv(duplicates, path)


def write_summary_json(records: List[Record], path: str) -> None:
    """Write a small JSON summary with totals and category counts."""
    total_files = len(records)
    total_bytes = sum(int(r.get("size_bytes", 0)) for r in records)

    # Count files by category.
    by_category: Dict[str, int] = {}
    for record in records:
        category = str(record.get("category", "other"))
        by_category[category] = by_category.get(category, 0) + 1

    # Duplicate-name stats.
    duplicate_files = [r for r in records if bool(r.get("is_duplicate_name"))]
    duplicate_group_ids = {
        r.get("duplicate_name_group_id")
        for r in duplicate_files
        if r.get("duplicate_name_group_id")
    }

    # Find the single largest file (if any exist).
    largest = None
    if records:
        largest = max(records, key=lambda r: int(r.get("size_bytes", 0)))

    summary = {
        "total_files": total_files,
        "total_bytes": total_bytes,
        "total_readable": human_readable_size(total_bytes),
        "files_by_category": by_category,
        "duplicate_name_groups": len(duplicate_group_ids),
        "duplicate_name_files": len(duplicate_files),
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


def write_report_html(path: str) -> None:
    """Write a simple, interactive HTML report shell.

    The table loads its data from the local server at /api/report.
    """
    html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>File Audit Report</title>
  <style>
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 24px;
      color: #222;
    }
    h1 {
      margin-bottom: 8px;
    }
    .muted {
      color: #666;
      font-size: 14px;
    }
    .controls {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin: 16px 0;
      align-items: center;
    }
    input[type="text"], select {
      padding: 6px 8px;
      border: 1px solid #ccc;
      border-radius: 6px;
      font-size: 14px;
    }
    button {
      padding: 6px 10px;
      border: 1px solid #ccc;
      border-radius: 6px;
      background: #f7f7f7;
      cursor: pointer;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      margin-top: 8px;
    }
    th, td {
      text-align: left;
      padding: 8px;
      border-bottom: 1px solid #eee;
      vertical-align: top;
      font-size: 14px;
    }
    th.sortable {
      cursor: pointer;
      user-select: none;
    }
    tr:hover {
      background: #f9f9f9;
    }
    .tag {
      display: inline-block;
      padding: 2px 6px;
      border-radius: 6px;
      background: #eef2ff;
      font-size: 12px;
    }
    .actions button {
      margin-right: 6px;
    }
    .status {
      margin-top: 12px;
      font-size: 13px;
      color: #555;
    }
  </style>
</head>
<body>
  <h1>File Audit Report</h1>
  <div class="muted">Use the filters to find files. Double-click a row to reveal it in Finder.</div>

  <div id="summary" class="muted"></div>

  <div class="controls">
    <input id="search" type="text" placeholder="Search by name or path" />
    <select id="categoryFilter">
      <option value="all">All categories</option>
    </select>
    <label>
      <input id="duplicateOnly" type="checkbox" /> Duplicates only
    </label>
    <button id="reload">Reload</button>
  </div>

  <table>
    <thead>
      <tr>
        <th>File Name</th>
        <th>Parent Folder</th>
        <th>Category</th>
        <th class="sortable" data-key="size_bytes">Size</th>
        <th class="sortable" data-key="modified_time">Modified</th>
        <th>Duplicate</th>
        <th>Actions</th>
      </tr>
    </thead>
    <tbody id="tableBody"></tbody>
  </table>

  <div class="status" id="status"></div>

  <script>
    // Keep all state in one place so it is easy to understand.
    const state = {
      records: [],
      filtered: [],
      sortKey: null,
      sortDir: "desc",
    };

    async function fetchReport() {
      setStatus("Loading report data...");
      const response = await fetch("/api/report");
      const data = await response.json();
      state.records = data.records || [];
      renderSummary(data.summary || {});
      populateCategoryFilter();
      applyFilters();
    }

    function renderSummary(summary) {
      const el = document.getElementById("summary");
      if (!summary || Object.keys(summary).length === 0) {
        el.textContent = "";
        return;
      }
      el.textContent = `Total files: ${summary.total_files || 0} | ` +
        `Total size: ${summary.total_readable || "0 B"} | ` +
        `Duplicate groups: ${summary.duplicate_name_groups || 0}`;
    }

    function populateCategoryFilter() {
      const select = document.getElementById("categoryFilter");
      const categories = new Set(state.records.map(r => r.category));
      const existing = new Set([...select.options].map(o => o.value));
      categories.forEach(category => {
        if (!existing.has(category)) {
          const option = document.createElement("option");
          option.value = category;
          option.textContent = category;
          select.appendChild(option);
        }
      });
    }

    function applyFilters() {
      const search = document.getElementById("search").value.toLowerCase();
      const category = document.getElementById("categoryFilter").value;
      const dupOnly = document.getElementById("duplicateOnly").checked;

      let filtered = state.records.filter(record => {
        const haystack = `${record.file_name} ${record.full_path}`.toLowerCase();
        if (search && !haystack.includes(search)) return false;
        if (category !== "all" && record.category !== category) return false;
        if (dupOnly && !record.is_duplicate_name) return false;
        return true;
      });

      filtered = sortRecords(filtered);
      state.filtered = filtered;
      renderTable(filtered);
      setStatus(`Showing ${filtered.length} of ${state.records.length} files`);
    }

    function sortRecords(records) {
      if (!state.sortKey) return records;
      const key = state.sortKey;
      const dir = state.sortDir === "asc" ? 1 : -1;

      return [...records].sort((a, b) => {
        if (key === "size_bytes") {
          return (a.size_bytes - b.size_bytes) * dir;
        }
        if (key === "modified_time") {
          const at = Date.parse(a.modified_time || "");
          const bt = Date.parse(b.modified_time || "");
          return (at - bt) * dir;
        }
        return 0;
      });
    }

    function renderTable(records) {
      const body = document.getElementById("tableBody");
      body.innerHTML = "";

      records.forEach(record => {
        const row = document.createElement("tr");

        row.addEventListener("dblclick", () => {
          revealFile(record.full_path);
        });

        const duplicateLabel = record.is_duplicate_name
          ? `Yes (${record.duplicate_name_count})`
          : "No";

        const parentPath = getParentPath(record.full_path);

        row.innerHTML = `
          <td><a href="#" data-path="${escapeHtml(record.full_path)}" class="file-link">${escapeHtml(record.file_name)}</a></td>
          <td><a href="#" data-path="${escapeHtml(parentPath)}" class="folder-link">${escapeHtml(record.parent_folder)}</a></td>
          <td><span class="tag">${escapeHtml(record.category)}</span></td>
          <td>${escapeHtml(record.readable_size)}<br><span class="muted">${record.size_bytes} bytes</span></td>
          <td>${escapeHtml(record.modified_time)}</td>
          <td>${duplicateLabel}</td>
          <td class="actions"><button data-path="${escapeHtml(record.full_path)}" class="copy-btn">Copy path</button></td>
        `;

        body.appendChild(row);
      });

      // Wire up click handlers after the rows are in the DOM.
      body.querySelectorAll(".file-link").forEach(link => {
        link.addEventListener("click", event => {
          event.preventDefault();
          openFile(link.dataset.path);
        });
      });

      body.querySelectorAll(".folder-link").forEach(link => {
        link.addEventListener("click", event => {
          event.preventDefault();
          openFolder(link.dataset.path);
        });
      });

      body.querySelectorAll(".copy-btn").forEach(button => {
        button.addEventListener("click", () => {
          copyPath(button.dataset.path);
        });
      });
    }

    function setStatus(message) {
      document.getElementById("status").textContent = message;
    }

    function escapeHtml(text) {
      if (text === null || text === undefined) return "";
      return String(text)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
    }

    function getParentPath(fullPath) {
      const idx = fullPath.lastIndexOf("/");
      if (idx === -1) return fullPath;
      return fullPath.slice(0, idx);
    }

    async function apiCall(url) {
      await fetch(url, { method: "POST" });
    }

    function openFile(path) {
      apiCall(`/api/open?kind=file&path=${encodeURIComponent(path)}`);
    }

    function openFolder(path) {
      apiCall(`/api/open?kind=folder&path=${encodeURIComponent(path)}`);
    }

    function revealFile(path) {
      apiCall(`/api/reveal?path=${encodeURIComponent(path)}`);
    }

    async function copyPath(path) {
      try {
        await navigator.clipboard.writeText(path);
        setStatus("Path copied to clipboard.");
      } catch (err) {
        setStatus("Copy failed. You can manually copy the path.");
      }
    }

    // UI wiring.
    document.getElementById("search").addEventListener("input", applyFilters);
    document.getElementById("categoryFilter").addEventListener("change", applyFilters);
    document.getElementById("duplicateOnly").addEventListener("change", applyFilters);
    document.getElementById("reload").addEventListener("click", fetchReport);

    document.querySelectorAll("th.sortable").forEach(th => {
      th.addEventListener("click", () => {
        const key = th.dataset.key;
        if (state.sortKey === key) {
          state.sortDir = state.sortDir === "asc" ? "desc" : "asc";
        } else {
          state.sortKey = key;
          state.sortDir = "desc";
        }
        applyFilters();
      });
    });

    // Initial load.
    fetchReport();
  </script>
</body>
</html>
"""

    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
