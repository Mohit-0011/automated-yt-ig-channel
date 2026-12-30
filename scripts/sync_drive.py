#!/usr/bin/env python3
"""Safely sync local cleaned media files to a Google Drive folder via gdrive CLI.

Features:
- Snapshots the target folder first and aborts if duplicate filenames exist.
- Updates existing filenames in-place (`gdrive mutate update`) so Drive file IDs
  and downstream automation links stay intact; uploads only new filenames.
- Spaces calls (default 1.5s) and retries 403 rate limits, 429, 5xx, and
  transient network failures with exponential backoff (10s capped at 60s).
- Supports `--dry-run` to preview every action without mutating Drive.
- Re-lists the folder afterward and verifies byte-for-byte size equality.

Requires the `gdrive` CLI to be installed and authenticated.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RETRYABLE_MARKERS = (
    "ratelimitexceeded",
    "rate_limit_exceeded",
    "quota exceeded",
    "429",
    "503",
    "500",
    "timeout",
    "connection reset",
)


def run_retry(cmd: list[str], label: str, max_attempts: int = 7) -> str:
    """Run a CLI command with exponential backoff on transient/rate-limit errors."""
    for attempt in range(1, max_attempts + 1):
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0:
            return proc.stdout
        err = (proc.stderr + "\n" + proc.stdout).strip()
        print(
            f"[RETRY {attempt}/{max_attempts}] {label} rc={proc.returncode}: {err[:220]}",
            flush=True,
        )
        if any(marker in err.lower() for marker in RETRYABLE_MARKERS):
            time.sleep(min(60, attempt * 10))
        else:
            raise RuntimeError(f"{label} fatal error: {err}")
    raise RuntimeError(f"{label} exhausted retries after {max_attempts} attempts")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync local media files to a Google Drive folder without duplicates."
    )
    parser.add_argument(
        "--folder-id",
        default=os.environ.get("GDRIVE_FOLDER_ID", ""),
        required=not bool(os.environ.get("GDRIVE_FOLDER_ID")),
        help="Target Google Drive folder ID (or set GDRIVE_FOLDER_ID env var).",
    )
    parser.add_argument(
        "--source-dir",
        required=True,
        help="Local directory containing cleaned media files.",
    )
    parser.add_argument(
        "--report",
        default="reports/drive_sync.json",
        help="Output path for the JSON sync verification report.",
    )
    parser.add_argument(
        "--ext",
        default=".mp4",
        help="File extension to sync (default: .mp4).",
    )
    parser.add_argument(
        "--mime-type",
        default="video/mp4",
        help="MIME type passed to gdrive CLI (default: video/mp4).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.5,
        help="Seconds to wait between Drive calls (default: 1.5).",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=7,
        help="Maximum retry attempts per Drive command (default: 7).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List planned update/upload actions without modifying Google Drive.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    ext = args.ext if args.ext.startswith(".") else f".{args.ext}"
    source_dir = Path(args.source_dir)
    if not source_dir.is_dir():
        print(f"ERROR: Source directory does not exist: {source_dir}", file=sys.stderr)
        return 1

    local_files = sorted(glob.glob(str(source_dir / f"*{ext}")))
    if not local_files:
        print(f"Nothing to sync: no *{ext} files found in {source_dir}")
        return 0

    existing_raw = run_retry(
        ["gdrive", "readonly", "ls", args.folder_id, "--json"],
        "ls existing",
        max_attempts=args.max_attempts,
    )
    existing_list = json.loads(existing_raw)

    by_name: dict[str, list[dict]] = {}
    for item in existing_list:
        by_name.setdefault(item["name"], []).append(item)

    dups = {name: len(items) for name, items in by_name.items() if len(items) > 1}
    if dups:
        raise RuntimeError(f"Duplicate filenames already in Drive folder: {dups}")

    print(
        f"Existing in Drive: {len(existing_list)} | Local {ext} files: {len(local_files)}"
        + (" | MODE: DRY-RUN" if args.dry_run else ""),
        flush=True,
    )

    results: list[dict] = []
    for idx, path in enumerate(local_files, 1):
        name = os.path.basename(path)
        local_sz = os.path.getsize(path)

        if name in by_name:
            fid = by_name[name][0]["id"]
            old_sz = int(by_name[name][0].get("size", 0))
            action = "would_update" if args.dry_run else "updated"
            if args.dry_run:
                print(
                    f"[{idx:02d}/{len(local_files)}] DRY-RUN UPDATE {name} "
                    f"(id={fid}, {old_sz} -> {local_sz} B)",
                    flush=True,
                )
            else:
                out = run_retry(
                    ["gdrive", "mutate", "update", fid, path, "--mime-type", args.mime_type],
                    f"update {name}",
                    max_attempts=args.max_attempts,
                )
                print(
                    f"[{idx:02d}/{len(local_files)}] UPDATED {name} "
                    f"(id={fid}, {old_sz} -> {local_sz} B) | {out.strip()}",
                    flush=True,
                )
        else:
            fid = None
            action = "would_upload" if args.dry_run else "uploaded"
            if args.dry_run:
                print(
                    f"[{idx:02d}/{len(local_files)}] DRY-RUN UPLOAD {name} ({local_sz} B)",
                    flush=True,
                )
            else:
                out = run_retry(
                    [
                        "gdrive",
                        "mutate",
                        "upload",
                        path,
                        "--parent",
                        args.folder_id,
                        "--mime-type",
                        args.mime_type,
                    ],
                    f"upload {name}",
                    max_attempts=args.max_attempts,
                )
                if "(ID:" in out:
                    fid = out.split("(ID:", 1)[1].split(")", 1)[0].strip()
                print(
                    f"[{idx:02d}/{len(local_files)}] UPLOADED {name} "
                    f"(id={fid}, {local_sz} B) | {out.strip()}",
                    flush=True,
                )

        results.append(
            {"name": name, "action": action, "id": fid, "local_bytes": local_sz}
        )
        if not args.dry_run and idx < len(local_files):
            time.sleep(args.delay)

    if args.dry_run:
        updates = sum(1 for r in results if r["action"] == "would_update")
        uploads = sum(1 for r in results if r["action"] == "would_upload")
        print(
            f"=== DRY-RUN COMPLETE === Would update: {updates} | Would upload: {uploads} | No changes made."
        )
        return 0

    print("=== FINAL VERIFICATION ===", flush=True)
    after_list = json.loads(
        run_retry(
            ["gdrive", "readonly", "ls", args.folder_id, "--json"],
            "ls after",
            max_attempts=args.max_attempts,
        )
    )
    after_by_name: dict[str, list[dict]] = {}
    for item in after_list:
        after_by_name.setdefault(item["name"], []).append(item)

    after_dups = {k: len(v) for k, v in after_by_name.items() if len(v) > 1}
    mismatches: list[tuple[str, str]] = []
    for r in results:
        items = after_by_name.get(r["name"], [])
        if not items:
            mismatches.append((r["name"], "MISSING"))
            continue
        item = items[0]
        drive_sz = int(item.get("size", -1))
        if drive_sz != r["local_bytes"]:
            mismatches.append((r["name"], f"SIZE {drive_sz} != {r['local_bytes']}"))
        r["drive_bytes"] = drive_sz
        r["id"] = item["id"]

    summary = {
        "folder_id": args.folder_id,
        "drive_count": len(after_list),
        "local_count": len(local_files),
        "updated": sum(1 for r in results if r["action"] == "updated"),
        "uploaded": sum(1 for r in results if r["action"] == "uploaded"),
        "duplicates": after_dups,
        "mismatches": mismatches,
        "files": results,
    }

    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(
        f"Drive count: {summary['drive_count']} | Updated: {summary['updated']} | "
        f"Uploaded: {summary['uploaded']} | Duplicates: {len(after_dups)} | "
        f"Mismatches: {mismatches}"
    )
    print(f"Report saved to: {report_path}")
    return 1 if (mismatches or after_dups) else 0


if __name__ == "__main__":
    raise SystemExit(main())
