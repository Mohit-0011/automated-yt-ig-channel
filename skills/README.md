# Reusable AI Agent Skills

These 5 modular `SKILL.md` files package each stage of the automated YouTube & Instagram video pipeline so an AI agent can run them reliably on demand.

| Skill | Role | Best Used For |
| :--- | :--- | :--- |
| [`gemini-share-downloader`](./gemini-share-downloader/SKILL.md) | Specialist | Downloading & verifying ZIPs/videos from frozen `share.gemini.google` snapshots |
| [`media-tag-cleaner`](./media-tag-cleaner/SKILL.md) | Specialist | Losslessly stripping metadata via `Mohit-0011/media-tag-remover` + `ffmpeg` |
| [`gdrive-batch-sync`](./gdrive-batch-sync/SKILL.md) | Specialist | Updating existing Drive files in-place & uploading new batches with backoff |
| [`zapier-sheets-tracker`](./zapier-sheets-tracker/SKILL.md) | Specialist | Auditing Zapier runs read-only & safely updating a tracking log via Zapier |
| [`mahabharata-ingest-and-clean`](./mahabharata-ingest-and-clean/SKILL.md) | Case-study coordinator | Full sanitized end-to-end blueprint modeled on the Mahabharata Reels series |

---

## Installing in Antigravity

Save or import any skill folder containing `SKILL.md` using Antigravity's skills directory (or paste the file contents into the custom skill editor). Before running the full pipeline, fill in your own placeholders (`<WORKSPACE>`, `<DRIVE_FOLDER_ID>`, `<AUTO_PUBLISH_WORKFLOW_ID>`, etc.) in `mahabharata-ingest-and-clean/SKILL.md` — or copy it and rename it for your own series.

## Adapting for Other AI Agents (Claude, Cursor, Codex, Custom Agents)

Each `SKILL.md` uses standard YAML frontmatter (`name`, `description`) followed by plain Markdown instructions:
- **Claude / ChatGPT Projects:** Upload the `SKILL.md` files as Project Knowledge, or paste the relevant one into your prompt.
- **Cursor / Windsurf / Codex:** Copy the Markdown body into a rule file (e.g., `.cursor/rules/*.mdc` or `AGENTS.md`) and swap tool names (like `gdrive` or Zapier MCP actions) to whatever CLI or MCP server you use.
- **Human checklist:** They work just as well as standalone plain-English runbooks!

## Metadata Limitation Reminder

`media-tag-cleaner` removes file/container/encoder/C2PA/JUMBF/XMP/EXIF/SEI metadata only. Visible watermarks and signals embedded directly in pixels or audio (such as **SynthID**) are **not** removed.
