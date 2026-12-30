---
name: media-tag-cleaner
description: Use when inspecting, losslessly stripping, or verifying metadata, encoder strings, C2PA/JUMBF/XMP/EXIF tags, or H.264/HEVC SEI payloads on videos or images with Mohit-0011/media-tag-remover and ffmpeg.
---
# Media Tag Cleaner

Inspect, losslessly strip, and verify file metadata across image and video batches using [`Mohit-0011/media-tag-remover`](https://github.com/Mohit-0011/media-tag-remover) and `ffmpeg`/`ffprobe`.

**Subagent Role:** `Media Metadata Cleaner`.

> Metadata cleaning removes file/container/encoder/C2PA/JUMBF/XMP/EXIF/SEI tags only. Visible watermarks and signals embedded in pixels or audio (such as **SynthID**) are **not** removed.

## Setup

- Ensure `ffmpeg` and `ffprobe` are installed (`sudo apt-get update && sudo apt-get install -y ffmpeg` on Ubuntu/Debian if missing).
- Clone `https://github.com/Mohit-0011/media-tag-remover.git` into `<WORKSPACE>/_tag_remover`.
- Always invoke `python3 -m _tag_remover` from `<WORKSPACE>` (the parent directory), never from inside `_tag_remover/`.

## Procedure

1. **Inspect:**
   ```bash
   python3 -m _tag_remover inspect <src_dir> -r --jobs 3 --report <reports_dir>/inspect.json
   ```
2. **Stream safety check (`ffprobe`):** Check every video for HDR transfer (`smpte2084`, `arib-std-b67`) and `codec_type == "subtitle"` before enabling `--strip-sei`.
3. **Clean into a separate output directory (never overwrite originals):**
   - Non-HDR, no subtitles:
     ```bash
     python3 -m _tag_remover clean <src_dir> -r -o <out_dir> \
       --faststart --strip-sei --jobs 3 --report <reports_dir>/clean.json
     ```
   - HDR or subtitle stream present: omit `--strip-sei` and keep `--faststart`.
4. **Verify (`check`):**
   ```bash
   python3 -m _tag_remover check <out_dir> -r --include-sei --jobs 3 --report <reports_dir>/check.json
   ```
   Omit `--include-sei` for files cleaned without `--strip-sei`. Check `clean.json` for duration or rotation warnings.
5. **Inspect every file individually:** Different export pipelines produce different tags (for example, ZIP exports may carry `Lavf59.27.100`, `Lavc59.37.100 libx264`, and `SEI: x264 - core 164`, whereas individual web-player downloads may carry `encoder=Google`, `handler_name=ISO Media file produced by Google Inc.`, and `SEI: x264 - core 165`).

## Output Contract

Return paths to `inspect.json`, `clean.json`, and `check.json`, plus one status label per file:
- Tags removed, `check` exit `0`: `Cleaned (AI/C2PA: <n>): <tags>`
- Zero removable tags, `check` exit `0`: `None found — Cleaned`
- Removable tags still flagged by `check`: `Warning — Remaining: <remaining> (Removed: <removed>)`
*(In `clean.json`, removed tag objects use keys `location`, `key`, `value_preview`, `category`, and `removable`.)*
