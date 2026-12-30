---
name: zapier-sheets-tracker
description: Use when updating a tracking log through Zapier MCP, checking whether an app is already connected in Zapier before requesting a new plugin, or auditing Zapier Next Gen Zap workflow runs step by step.
---
# Zapier Sheets & Workflow Tracker

Inspect connected Zapier apps, audit Next Gen Zap runs safely, and update tracking logs through Zapier MCP.

**Subagent Role:** `Zapier & Sheets Auditor`.

## Rules & Procedure

1. **Check Zapier before requesting plugins:** Always inspect connected Zapier actions before asking the user to connect a duplicate OAuth plugin (such as Google Sheets or Google Drive).
2. **Safety model:** Reads are free; writes and live triggers require explicit user confirmation. Before running any write action, show the exact destination name, range/record, and sample values. Never trigger a live publishing workflow without explicit approval.
3. **Auditing workflow runs (read-only):**
   - List workflows to find the target workflow ID.
   - List recent runs (`pageSize=5`) to locate the latest run ID.
   - Fetch run output with condensed step statuses first (`include_results=false`); expand full payloads (`include_results=true`) only when debugging a specific step.
4. **Updating tracking logs:** Read existing live entries and check for formulas or protected ranges before writing, so updates never overwrite downstream automations or user notes.
