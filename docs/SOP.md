# Standard Operating Procedure — Ingest, Metadata Cleanup & Drive Sync

A reusable checklist for turning raw AI-generated or batch-exported short videos into clean, verified files staged in Google Drive and ready for scheduled publishing on YouTube Shorts and Instagram Reels.

> **Metadata Scope Note:** [`Mohit-0011/media-tag-remover`](https://github.com/Mohit-0011/media-tag-remover) strips file/container metadata (encoder strings, C2PA/JUMBF, XMP, EXIF, and H.264/HEVC SEI `user_data_unregistered` payloads). Visible watermarks and signals embedded directly in pixels or audio (such as **SynthID**) are **not** removed.

---

## Placeholders Used in This SOP

| Placeholder | What to Substitute |
| :--- | :--- |
| `<WORKSPACE>` | Parent directory where you run commands (keep `_tag_remover` inside it) |
| `<ORIGINALS_DIR>` | Folder storing untouched source videos (e.g., `./media/raw`) |
| `<CLEANED_DIR>` | Separate output folder for cleaned copies (e.g., `./media/cleaned`) |
| `<REPORTS_DIR>` | Folder for JSON inspection/clean/check/sync logs (e.g., `./reports`, gitignored) |
| `<DRIVE_FOLDER_ID>` | Target Google Drive folder ID watched by your publishing automation |
| `<EXCLUDED_FOLDER>` | Optional subfolder (e.g., `Templates/`) excluded from auto-publishing |
| `<PUBLISH_WINDOWS>` | Scheduled publish times (e.g., `08:00, 11:00, 14:00, 17:00, 20:00, 23:00` local time) |

---

## Prerequisites

1. `ffmpeg` and `ffprobe` installed and available on `PATH`.
2. [`Mohit-0011/media-tag-remover`](https://github.com/Mohit-0011/media-tag-remover) cloned at `<WORKSPACE>/_tag_remover`.
3. `gdrive` CLI installed and authenticated (or swap in `rclone` / your preferred storage CLI).
4. Fresh source link or batch archive (note: public `share.gemini.google/...` links are **frozen snapshots** and never show newly generated turns — always ask for a fresh share URL for each new batch).

---

## Step 1 — Collect, Verify & Extract New Batches

1. **Prefer split ZIP archives under ~100 MB.** Very large archives (>100 MB) can fail to render a download card in shared web chats.
2. **Skip unchanged archives** you already downloaded and verified in Google Drive.
3. **If falling back to individual web-player downloads:**
   - Match files by actual downloaded filename rather than page order (inline players may be shuffled).
   - Deduplicate browser `(1)` / `(2)` retry copies by exact byte size.
   - Log any missing, disabled, or HTTP 500 downloads so you can re-fetch them cleanly.
4. **Test every ZIP before extracting:**
   ```bash
   unzip -t <batch.zip>
   unzip -o <batch.zip> -d <ORIGINALS_DIR>
   ```
5. To re-clean a file that only lives in Google Drive, pull it locally first:
   ```bash
   gdrive readonly download <FILE_ID> --out "<ORIGINALS_DIR>/<filename>.mp4"
   ```

---

## Step 2 — Inspect Metadata & Stream Safety

Always run `python3 -m _tag_remover` from `<WORKSPACE>` (the parent folder), never from inside `_tag_remover/`.

```bash
mkdir -p "<CLEANED_DIR>" "<REPORTS_DIR>"

python3 -m _tag_remover inspect "<ORIGINALS_DIR>" \
  -r --jobs 3 --report "<REPORTS_DIR>/inspect.json"
```

Before turning on `--strip-sei`, check **every** MP4 with `ffprobe` for:
- **HDR transfer characteristics:** `color_transfer` in `{"smpte2084", "arib-std-b67"}`
- **Subtitle tracks:** `codec_type == "subtitle"`

> Inspect every file individually. Different export routes attach different tags — for example, ZIP exports often carry `Lavf`/`Lavc`/`libx264` tags, while web-player downloads can carry `encoder=Google` and Google ISO handler metadata.

---

## Step 3 — Losslessly Clean Into a Separate Folder

Keep originals intact until everything is verified:

- **Non-HDR videos with no subtitle track:**
  ```bash
  python3 -m _tag_remover clean "<ORIGINALS_DIR>" -r \
    -o "<CLEANED_DIR>" \
    --faststart --strip-sei --jobs 3 \
    --report "<REPORTS_DIR>/clean.json"
  ```
- **HDR videos or videos with subtitles:** omit `--strip-sei`, keep `--faststart`.

---

## Step 4 — Verify Cleaned Outputs (`check`)

```bash
python3 -m _tag_remover check "<CLEANED_DIR>" \
  -r --include-sei --jobs 3 \
  --report "<REPORTS_DIR>/check.json"
```
*(Omit `--include-sei` for any file cleaned without `--strip-sei`.)*

1. Confirm zero duration or rotation warnings in `clean.json`.
2. **Warn-don't-block policy:** exit code `0` means zero removable tags remain. If `check` exits non-zero, still sync the file if needed, and flag the remaining tags in your run log.
3. Optional status labels for your tracking log:
   - Tags removed, `check` exit `0`: `Cleaned (AI/C2PA: <n>): <tags>`
   - Nothing removable found, `check` exit `0`: `None found — Cleaned`
   - Remaining tags flagged: `Warning — Remaining: <remaining> (Removed: <removed>)`
   - Not yet downloaded: `Pending`

*(In `clean.json`, removed tag objects use keys `location`, `key`, `value_preview`, `category`, and `removable`.)*

---

## Step 5 — Sync to Google Drive Without Duplicates

1. Avoid in-place updates during `<PUBLISH_WINDOWS>`.
2. Run a safe preview first using [`scripts/sync_drive.py`](../scripts/sync_drive.py):
   ```bash
   python3 scripts/sync_drive.py \
     --folder-id "<DRIVE_FOLDER_ID>" \
     --source-dir "<CLEANED_DIR>" \
     --dry-run
   ```
3. Run the real sync:
   ```bash
   python3 scripts/sync_drive.py \
     --folder-id "<DRIVE_FOLDER_ID>" \
     --source-dir "<CLEANED_DIR>" \
     --report "<REPORTS_DIR>/drive_sync.json"
   ```
4. The script enforces all four safety checks automatically:
   - Aborts immediately if duplicate filenames already exist in Drive.
   - Replaces existing files **in-place** (`gdrive mutate update`) so Drive file IDs stay stable.
   - Spaces calls by `1.5s` and retries `403 RATE_LIMIT_EXCEEDED`, `429`, `5xx`, and network resets with exponential backoff (`10s` → `60s`).
   - Re-lists the folder afterward and checks byte-for-byte size equality against every local cleaned file.

---

## Step 6 — Log Results & Verify Downstream Publishing

1. Record which files were cleaned and synced (plus any remaining-tag warnings) in your preferred tracker or log.
2. Perform a **read-only audit** of the latest publishing workflow run (see [`docs/zapier-blueprint.md`](./zapier-blueprint.md)) rather than triggering a live post just to test.
3. Keep non-episode assets (outros, SOPs, templates) inside `<EXCLUDED_FOLDER>` so your publishing automation never picks them up.

---

## Common Pitfalls

| Pitfall | Fix |
| :--- | :--- |
| Running `python3 -m _tag_remover` inside `_tag_remover/` | Invoke from the parent `<WORKSPACE>` directory |
| Re-polling an old `share.gemini.google` link | Links are frozen snapshots — request a fresh share URL |
| Uploading existing episodes as new files | Breaks downstream Drive file IDs — update in-place |
| Drive `403 RATE_LIMIT_EXCEEDED` on large batches | Keep `1.5s` spacing + exponential backoff (`10s` → `60s`) |
| Assuming all files in a batch share the same tags | Web-player downloads often differ from ZIP exports — inspect every file |
| Parsing `clean.json` with `name`/`value` | Use `key` and `value_preview` |
