---
name: mahabharata-ingest-and-clean
description: Sanitized end-to-end case-study coordinator modeled on the Mahabharata Reels batch pipeline — downloading episodes from a fresh Gemini share link, stripping metadata with Mohit-0011/media-tag-remover and ffmpeg, syncing cleaned MP4s to Google Drive without duplicates, logging cleanup results safely, and auditing Zapier Auto Publish runs read-only.
---
# Mahabharata Reels — Complete Batch Pipeline (Sanitized Case Study)

Self-contained end-to-end procedure extracted from the live **Mahabharata Reels** YouTube Shorts & Instagram Reels pipeline (58 episodes in Adi Parva Chapter 1, scheduled 6×/day at `08:00, 11:00, 14:00, 17:00, 20:00, 23:00 IST`). Replace the placeholders below with your own IDs and folders to adapt it to any episodic channel.

> **Metadata Scope Caveat:** `media-tag-remover` strips file/container/encoder/C2PA/JUMBF/XMP/EXIF/SEI metadata only. Visible watermarks and signals embedded directly in pixels or audio (such as **SynthID**) are **not** removed.

## Placeholders & Guardrails

| Resource | Placeholder / Value |
| :--- | :--- |
| Tag remover repo | `https://github.com/Mohit-0011/media-tag-remover.git` → `<WORKSPACE>/_tag_remover` |
| Run directory | `<WORKSPACE>` *(always invoke `python3 -m _tag_remover` from here, never inside `_tag_remover/`)* |
| Local originals | `<WORKSPACE>/<SERIES_DIR>/` |
| Local cleaned copies | `<WORKSPACE>/<SERIES_CLEANED_DIR>/` |
| Local JSON reports | `<WORKSPACE>/<SERIES_CLEANED_DIR>/reports/` (`inspect.json`, `clean.json`, `check.json`, `drive_sync.json`) |
| Drive staging folder | `<DRIVE_FOLDER_ID>` *(keep `Templates/` or helper assets in a separate excluded folder)* |
| Tracking log | `<TRACKING_SHEET>` *(optional — keep status/AI-tag notes aligned per episode without overwriting live automation rows)* |
| Zapier `Auto Publish` workflow | `<AUTO_PUBLISH_WORKFLOW_ID>` *(example cadence: `08:00, 11:00, 14:00, 17:00, 20:00, 23:00 IST`)* |
| Zapier `Weekly Analytics` workflow | `<WEEKLY_ANALYTICS_WORKFLOW_ID>` *(example cadence: Sundays `10:00 AM IST`)* |

**Before starting:**
- Verify `ffmpeg`/`ffprobe` and `<WORKSPACE>/_tag_remover`.
- Verify Google Drive CLI (`gdrive`) authentication.
- Check already-connected Zapier actions before connecting duplicate Google Workspace plugins.
- Never trigger `Auto Publish` live or overwrite existing Drive files without explicit confirmation, and avoid in-place Drive updates during active publish minutes.

---

## Step 1 — Download, Verify & Extract from Share Link

1. **Frozen snapshots:** Every `share.gemini.google/...` URL is a static snapshot taken at share time. Never re-poll an old URL expecting new batches — request a fresh share link.
2. **Use a browser subagent/session** with the exact share URL verbatim:
   - Skip unchanged ZIP archives already downloaded and present in Drive.
   - Prefer **ZIP cards** (split part ZIPs under ~100 MB download reliably; archives >100 MB may fail to render a card in Gemini). Fall back to individual video players only if no ZIP card exists.
   - Match inline video downloads by actual filename (lists can be shuffled), deduplicate `(1)` / `(2)` retry copies by exact byte size, and report any missing, disabled, or HTTP 500 items.
3. **Verify & extract:**
   ```bash
   unzip -t <archive.zip>
   unzip -o <archive.zip> -d <WORKSPACE>/<SERIES_DIR>
   ```
4. If re-cleaning an existing Drive-only episode, fetch it first:
   ```bash
   gdrive readonly download <FILE_ID> --out "<WORKSPACE>/<SERIES_DIR>/<filename>"
   ```

---

## Step 2 — Inspect Metadata & Stream Safety

Run from `<WORKSPACE>`:

```bash
python3 -m _tag_remover inspect <src_dir_or_files> \
  -r --jobs 3 --report <WORKSPACE>/<SERIES_CLEANED_DIR>/reports/inspect.json
```

Check **every** MP4 with `ffprobe` before enabling `--strip-sei`:
- HDR transfer (`color_transfer` in `{"smpte2084", "arib-std-b67"}`)
- Subtitle tracks (`codec_type == "subtitle"`)

Expect different tags from different export paths:
- **ZIP exports** commonly carry `encoder=Lavf59.27.100`, `encoder=Lavc59.37.100 libx264`, and `SEI:h264 x264 - core 164`.
- **Individual web-player exports** can carry `encoder=Google`, `handler_name=ISO Media file produced by Google Inc.`, and `SEI:h264 x264 - core 165`.

---

## Step 3 — Losslessly Clean & Verify (`check`)

Write cleaned copies into a **separate folder** (keep originals intact):

- **Non-HDR, no subtitle track:**
  ```bash
  python3 -m _tag_remover clean <src_dir_or_files> -r \
    -o <WORKSPACE>/<SERIES_CLEANED_DIR> \
    --faststart --strip-sei --jobs 3 \
    --report <WORKSPACE>/<SERIES_CLEANED_DIR>/reports/clean.json
  ```
- **HDR or subtitle track present:** omit `--strip-sei`, keep `--faststart`.

Verify cleaned outputs:
```bash
python3 -m _tag_remover check <cleaned_dir_or_files> \
  -r --include-sei --jobs 3 \
  --report <WORKSPACE>/<SERIES_CLEANED_DIR>/reports/check.json
```
*(Omit `--include-sei` for any file cleaned without `--strip-sei`.)*

- Confirm zero duration or rotation warnings in `clean.json`.
- **Warning policy:** Exit code `0` means zero removable tags remain. If `check` exits non-zero, still proceed and flag remaining tags in your run log.

---

## Step 4 — Sync Cleaned MP4s to Google Drive

Preview first, then run `scripts/sync_drive.py`:
```bash
python3 scripts/sync_drive.py \
  --folder-id "<DRIVE_FOLDER_ID>" \
  --source-dir "<WORKSPACE>/<SERIES_CLEANED_DIR>" \
  --dry-run

python3 scripts/sync_drive.py \
  --folder-id "<DRIVE_FOLDER_ID>" \
  --source-dir "<WORKSPACE>/<SERIES_CLEANED_DIR>" \
  --report "<WORKSPACE>/<SERIES_CLEANED_DIR>/reports/drive_sync.json"
```
This snapshots existing files first, aborts on duplicates, updates matching filenames **in-place** (`gdrive mutate update`) to keep Drive file IDs intact, uploads only new files, spaces requests by `1.5s` with backoff (`10s`→`60s`), and verifies exact byte sizes afterward.

---

## Step 5 — Log Cleanup Results (After User Confirmation)

After showing the user the target log and sample values and getting explicit approval, record one cleanup summary per episode:
- Tags removed, `check` exit `0`: `Cleaned (AI/C2PA: <n>): <comma-separated tags>`
- Zero removable tags, `check` exit `0`: `None found — Cleaned`
- Remaining tags flagged: `Warning — Remaining: <remaining> (Removed: <removed>)`
- Not yet downloaded: `Pending`

*(Read `removed_tags` from `clean.json` using keys `location`, `key`, `value_preview`, `category`, `removable` — not `name`/`value`.)*

---

## Step 6 — Audit Zapier `Auto Publish` Runs (Read-Only)

1. Do **not** trigger `Auto Publish` live without explicit confirmation (it posts publicly to YouTube and Instagram).
2. List recent runs for `<AUTO_PUBLISH_WORKFLOW_ID>` (`pageSize=5`) and inspect condensed step statuses first (`include_results=false`), expanding full payloads only if needed.
3. Expected 10-step flow: `capture-run-time` → `read-sheet-config-and-state` → `sync-pending-zernio-ids` → `comment-next-episode-links` → `scan-drive-episodes` → `ensure-youtube-playlist` → `grant-temp-drive-link` → `publish-to-zernio` → `revoke-temp-drive-link` → `record-episode-row`.
