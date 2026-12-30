# Zapier Auto Publish & Weekly Analytics Blueprint

This blueprint describes the **pipeline steps** behind the two scheduled automations that run the channel end-to-end:

1. **Auto Publish** — picks the next unpublished video from Google Drive and publishes it to **YouTube Shorts** and **Instagram Reels** on a schedule via **Zernio** *(swappable for Buffer, Late, or direct platform APIs)*.
2. **Weekly Analytics** — reviews published post performance once a week to highlight top-performing hooks, lengths, posting times, and tags.

*(Focused on workflow steps only — no private workflow IDs, webhook URLs, account IDs, or spreadsheet schema details are included.)*

---

## Workflow 1 — `Auto Publish` (10 Steps)

**Schedule example (Mahabharata Reels case study):** 6 times per day at `08:00`, `11:00`, `14:00`, `17:00`, `20:00`, and `23:00 IST` (easily adjusted to any timezone and cadence).

| # | Step Name | Purpose |
| :--- | :--- | :--- |
| 1 | `capture-run-time` | Stamp the exact UTC/local timestamp for logging and idempotency. |
| 2 | `read-sheet-config-and-state` | Load active schedule settings, excluded folders (e.g., `Templates/`), visibility setting, and already-published episodes so nothing posts twice. |
| 3 | `sync-pending-zernio-ids` | Check any previously queued posts (`pending` / `processing`) and finalize their live platform URLs and post IDs. |
| 4 | `comment-next-episode-links` | Optional engagement step: once the next episode is live, leave a follow-up comment linking forward to keep binge-watching flowing. |
| 5 | `scan-drive-episodes` | List the staged Drive folder, skip excluded folders, sort deterministically by episode number, and pick the next unposted video. *(Avoid decimal filenames if your parser expects integers.)* |
| 6 | `ensure-youtube-playlist` | Verify the destination YouTube playlist exists (or create it once) so new Shorts attach cleanly in series order. |
| 7 | `grant-temp-drive-link` | Temporarily expose a readable download URL for **only the single video being posted** so the publishing bridge can fetch it. |
| 8 | `publish-to-zernio` | Submit the video, title, caption, tags, visibility, and target accounts (YouTube Shorts + Instagram Reels) to Zernio *(or your alternative publisher API)*. |
| 9 | `revoke-temp-drive-link` | Immediately revoke the temporary public Drive permission once the publisher ingests the file — keeps your Drive folder private by default. |
| 10 | `record-episode-row` | Log the publish attempt, timestamps, platform statuses, and returned post IDs/URLs for future runs and weekly analytics. |

### Why Steps 7–9 Matter
Most cloud publishers need a temporary HTTPS URL to pull a video binary. Granting temporary read access **per file** and **revoking it right after ingestion** avoids making your entire Google Drive folder permanently public.

---

## Workflow 2 — `Weekly Analytics`

**Schedule example:** Once weekly (e.g., Sundays at `10:00 AM` local time).

1. **Collect published posts** from the past period along with their platform IDs.
2. **Fetch performance metrics** (views, watch/completion signals, likes, saves, shares, comments) from YouTube and Instagram (via Zernio or native analytics APIs).
3. **Compare tags, lengths, and posting slots** to score which topics and formats perform best.
4. **Write a concise weekly snapshot** so you can tune future scripts, hooks, titles, and posting times.

---

## Swapping Out Zernio

Steps 3, 7–9, and analytics pulls are isolated behind the publisher bridge, so you can replace Zernio with:
- **Buffer / Late / Metricool** — swap step 8 to their scheduling/publish API.
- **Direct YouTube Data API v3 + Instagram Graph API** — handle OAuth directly and upload binaries without a third-party bridge.
- **Make / n8n** — mirror the exact same 10 sequential nodes with the same revoke-link guardrail.

---

## Safety & Read-Only Auditing Rules

- **Never trigger `Auto Publish` live just to test** — it publishes publicly to real YouTube and Instagram channels. Always require explicit confirmation first.
- **Audit runs read-only first:** list recent runs → inspect condensed step statuses (`include_results=false` equivalent) → expand full payloads only for the step that needs debugging.
- **Check already-connected integrations first:** if you use Zapier MCP with an AI agent, inspect connected Zapier actions before connecting duplicate OAuth plugins.
- **Exclude helper folders:** keep intros/outros, SOPs, and test clips inside a dedicated `Templates/` folder excluded from step 5.
