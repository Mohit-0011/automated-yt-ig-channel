---
name: gdrive-batch-sync
description: Use when uploading new batches or replacing existing files in-place in a Google Drive folder with gdrive CLI, handling Drive API 403 rate limits, or verifying synced Drive file counts and exact byte sizes.
---
# Google Drive Batch Sync

Synchronize local files into a Google Drive folder cleanly without duplicates, broken file IDs, or rate-limit failures.

**Subagent Role:** `Google Drive Sync Operator`.

## Procedure

1. **Snapshot existing folder first:** Run `gdrive readonly ls <FOLDER_ID> --json`. Abort immediately if duplicate filenames already exist in the target folder.
2. **Choose update vs. upload by exact filename:**
   - **Existing filename:** `gdrive mutate update <FILE_ID> <local_file> --mime-type "<mime>"` (preserves Drive file ID, links, and downstream automation references).
   - **New filename:** `gdrive mutate upload <local_file> --parent <FOLDER_ID> --mime-type "<mime>"`.
3. **Rate-limit resilience:** Space operations by `1.5s`. Retry `RATE_LIMIT_EXCEEDED`, `Quota exceeded`, `429`, `500`, `503`, `timeout`, and `connection reset` with exponential backoff (`10s` capped at `60s`, up to 7 attempts).
4. **Final byte verification:** Re-list `<FOLDER_ID>` after the batch completes. Verify exact file count, zero duplicates, and byte-for-byte size equality against every local file; save a JSON summary (`drive_sync.json`).
5. **Automation window guard:** Do not run in-place updates during any caller-specified automation publish minute.

> Tip: Use `scripts/sync_drive.py --dry-run` to preview every update/upload before modifying Drive.
