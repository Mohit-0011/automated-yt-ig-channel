---
name: gemini-share-downloader
description: Use when downloading ZIP archives or individual media files from a share.gemini.google link, checking whether a shared Gemini chat has new batches, or extracting downloaded episode archives without duplicates.
---
# Gemini Share Downloader

Download, verify, and extract media batches from public `share.gemini.google/...` links.

**Subagent Role:** `Gemini Share Downloader` (use a browser subagent or interactive browser session).

## Rules & Procedure

1. **Frozen snapshots:** Every `share.gemini.google/...` URL is a static snapshot taken when shared. Never re-poll an old link expecting new turns; ask the user for a fresh share URL.
2. **Browser delegation:** Pass the exact share URL verbatim to the browser tool/subagent. Do not probe or fetch share URLs with `curl`, `wget`, or scripts. Skip unchanged archives already owned locally or in Drive.
3. **Prefer ZIP cards:** Download ZIP archive cards (including split part ZIPs under ~100 MB). Large archives (>100 MB) sometimes fail to render a download card in Gemini; fall back to individual video players only when no ZIP card exists.
4. **Shuffled DOM & retries:** Inline video-player lists can appear out of order. Match files by actual downloaded filename rather than DOM position, deduplicate browser `(1)` / `(2)` retry copies by exact byte size, and record any missing, disabled, or HTTP 500 items.
5. **Verify before extracting:**
   ```bash
   unzip -t <archive.zip>
   unzip -o <archive.zip> -d <destination_dir>
   ```
   Report exact filenames, byte sizes, skipped items/notes from the chat, and any new Drive or tracker links mentioned.
