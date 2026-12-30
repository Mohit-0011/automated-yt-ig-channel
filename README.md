# Automated YouTube & Instagram Channel Playbook

A practical, end-to-end blueprint for running an automated **YouTube Shorts** and **Instagram Reels** channel — from collecting AI-generated video batches and stripping file metadata, to syncing safely to Google Drive, auto-publishing on a schedule with **Zapier + Zernio**, and reviewing weekly analytics.

> **Interactive Workflow Map:** Open [`index.html`](./index.html) locally or launch the live version on **GitHub Pages** once enabled:
> `https://mohit-0011.github.io/automated-yt-ig-channel/`

---

## How the Pipeline Works

```mermaid
flowchart LR
    A["1. Collect Batch<br/>(ZIP / AI Video Tool)"] --> B["2. Clean Metadata<br/>(media-tag-remover + ffmpeg)"]
    B --> C["3. Sync to Google Drive<br/>(update in-place or upload)"]
    C --> D["4. Zapier Auto Publish<br/>(10-step scheduled workflow)"]
    D --> E["YouTube Shorts +<br/>Instagram Reels<br/>(via Zernio or API)"]
    E --> F["5. Weekly Analytics<br/>(tag & timing review)"]
```

Every stage is designed so you can run it **manually step-by-step**, **assisted by an AI agent** using the bundled [`skills/`](./skills/), or **fully scheduled** in Zapier.

---

## The Stack (and Swappable Alternatives)

| Stage | Real Stack Used | Alternatives You Can Swap In |
| :--- | :--- | :--- |
| **Video intake** | Shared Gemini chats (`share.gemini.google/...`) | Kling AI, Runway, Veo, local renders, editor exports |
| **Metadata cleanup** | [`Mohit-0011/media-tag-remover`](https://github.com/Mohit-0011/media-tag-remover) + `ffmpeg` / `ffprobe` | `exiftool`, custom `ffmpeg -map_metadata -1` script |
| **Cloud staging** | Google Drive (`gdrive` CLI via [`scripts/sync_drive.py`](./scripts/sync_drive.py)) | `rclone`, Dropbox, S3 / Cloudflare R2 |
| **Publishing automation** | **Zapier** (Next Gen Zaps) + **Zernio** | Buffer, Late, Make, n8n, or direct YouTube & IG APIs |
| **Progress & analytics** | Lightweight tracking log (any spreadsheet or dashboard) | Airtable, Notion, native Studio / Insights exports |
| **Visual planning** | Standalone [`index.html`](./index.html) flow builder | Any flowchart tool |

---

## Quick Start

### 1. Explore the Interactive Workflow Map
Double-click [`index.html`](./index.html) in any browser — it uses **zero external dependencies**, includes a **light/dark toggle**, and ships with 4 focused presets:
- **Automated YT & IG Channel** *(default generic flow)*
- **Mahabharata Reels (Simple)** *(real-world case study)*
- **Mahabharata (With Audit)** *(adds read-only Zapier run checks)*
- **Content Creator** *(idea → script → visuals → approval → save)*

Keep the **Details** toggle off for a clean overview, flip it on to see technical flags, or click **Export Prompt** to copy a ready-to-run checklist into your AI assistant.

### 2. Clean a Batch of Videos Losslessly
```bash
# Install ffmpeg / ffprobe (Ubuntu/Debian example)
sudo apt-get update && sudo apt-get install -y ffmpeg

# Clone the metadata cleaner into your workspace parent directory
git clone https://github.com/Mohit-0011/media-tag-remover.git _tag_remover

# Inspect metadata
python3 -m _tag_remover inspect ./videos -r --jobs 3 --report ./reports/inspect.json

# Clean into a separate folder (keep originals untouched)
# Use --strip-sei only for non-HDR videos with no subtitle streams
python3 -m _tag_remover clean ./videos -r -o ./videos_cleaned \
  --faststart --strip-sei --jobs 3 --report ./reports/clean.json

# Verify cleaned files (warn, don't block, if any tags remain)
python3 -m _tag_remover check ./videos_cleaned -r --include-sei --jobs 3 --report ./reports/check.json
```

> **Honest Metadata Caveat:** `media-tag-remover` strips file/container metadata, encoder strings, C2PA/JUMBF, XMP, EXIF, and H.264/HEVC SEI `user_data_unregistered` payloads only. Visible watermarks and signals embedded directly in pixels or audio (such as **SynthID**) are **not** removed. Always follow platform disclosure rules for AI-generated content.

### 3. Sync Cleaned Videos to Google Drive Safely
Use [`scripts/sync_drive.py`](./scripts/sync_drive.py) so existing files are **updated in-place** (preserving Drive file IDs and automation links) instead of creating duplicates:

```bash
# Preview every update/upload safely first
python3 scripts/sync_drive.py \
  --folder-id "<YOUR_DRIVE_FOLDER_ID>" \
  --source-dir "./videos_cleaned" \
  --dry-run

# Run the real sync (1.5s spacing, 403/429 backoff, final byte verification)
python3 scripts/sync_drive.py \
  --folder-id "<YOUR_DRIVE_FOLDER_ID>" \
  --source-dir "./videos_cleaned" \
  --report "./reports/drive_sync.json"
```

> Never run in-place Drive replacements during an active scheduled publish minute.

### 4. Wire Up Automated Publishing & Weekly Review
Read [`docs/zapier-blueprint.md`](./docs/zapier-blueprint.md) for the exact **10-step Auto Publish** flow (temporary Drive link grant → Zernio publish → link revoke → log result) and the **Weekly Analytics** loop.

### 5. Optional: Drop the Reusable Skills Into Your AI Agent
Copy the standalone folders in [`skills/`](./skills/) into your agent environment — see [`skills/README.md`](./skills/README.md) for Antigravity and generic agent instructions.

---

## Featured Real-World Case Study: Mahabharata Reels Series

This playbook was extracted from running a live **Mahabharata Reels & Shorts** pipeline (`58` cleaned vertical episodes in Adi Parva Chapter 1, totaling ~`1,042 MB`):

- **Intake:** Batches arrived as split ZIPs under ~100 MB via shared Gemini links (`share.gemini.google/...`). Because shared links are frozen snapshots, each new batch required a fresh link. Archives over 100 MB occasionally failed to render a ZIP card, so single-video fallback + byte-size deduplication handled edge cases.
- **Metadata findings:** Even within the same series, export paths differed:
  - ZIP exports carried `encoder=Lavf59.27.100`, `encoder=Lavc59.37.100 libx264`, and `SEI: x264 - core 164`.
  - Individual web-player exports carried `encoder=Google`, `handler_name=ISO Media file produced by Google Inc.`, and `SEI: x264 - core 165`.
  - All `58` cleaned copies passed `check` with zero remaining removable tags and zero duration/rotation warnings.
- **Drive safety:** Replacing existing episodes with `gdrive mutate update` preserved every Drive file ID referenced by Zapier; new batches uploaded cleanly with `1.5s` pacing to avoid Drive API `403 RATE_LIMIT_EXCEEDED` errors.
- **Publishing cadence (example):** Scheduled **6×/day IST** — `08:00`, `11:00`, `14:00`, `17:00`, `20:00`, and `23:00 IST` (configurable in any timezone), excluding the `Templates/` folder from publishing.
- **Weekly loop:** Every Sunday morning (`10:00 AM IST`), a companion analytics workflow reviewed views, engagement, and tag performance to guide future batches.

*(All private Drive IDs, spreadsheet IDs, workflow UUIDs, account IDs, emails, and raw media files have been stripped from this repository.)*

---

## Repository Contents

```text
automated-yt-ig-channel/
├── index.html                           # Zero-dependency interactive workflow map (GitHub Pages)
├── README.md                            # This playbook
├── LICENSE                              # MIT License
├── .github/workflows/ci.yml             # Validates JSON, Python syntax & generic secret patterns
├── docs/
│   ├── SOP.md                           # Step-by-step ingest, clean & Drive sync SOP
│   └── zapier-blueprint.md              # 10-step Auto Publish & Weekly Analytics blueprint
├── scripts/
│   └── sync_drive.py                    # Safe Drive sync CLI (--dry-run, backoff, byte verify)
└── skills/
    ├── README.md                        # Install notes for Antigravity & other agents
    ├── gemini-share-downloader/SKILL.md # Frozen-snapshot download & ZIP verification rules
    ├── media-tag-cleaner/SKILL.md       # Lossless inspection, HDR/sub check & stripping
    ├── gdrive-batch-sync/SKILL.md       # In-place Drive sync & rate-limit resilience
    ├── zapier-sheets-tracker/SKILL.md   # Read-only Zap audits & safe tracker updates
    └── mahabharata-ingest-and-clean/SKILL.md  # Full sanitized case-study coordinator
```

## Safety Guardrails

- **Reads are free; writes and live publishes need confirmation.** Never run a live publishing workflow automatically while inspecting or testing.
- **Keep originals separate** from cleaned outputs until you've verified duration, rotation, and playback.
- **Never commit secrets, tokens, emails, raw media, or private cloud IDs.** The included GitHub Action checks for common secret and private-path patterns on every push.

## License

[MIT](./LICENSE) © 2026 Mohit-0011
