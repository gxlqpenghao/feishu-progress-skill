---
name: feishu-progress-writer
description: Use when the user wants the current thread's project progress synced into a Feishu wiki-backed document, especially from a Feishu wiki link or a saved project mapping.
---

# Feishu Progress Writer

## Overview

Draft locally, preview the heading outline, and write to Feishu only after explicit user approval.

The bundled CLI resolves Feishu wiki links to backing `docx` documents, reads the live heading tree, recommends where the new entry should be placed, and records sync history per thread.

## When to Use

- The user wants to sync progress from the current thread into a fixed Feishu progress document
- The request includes a Feishu `/wiki/...` link or a project name that should resolve through a saved mapping
- The current thread already established a target document earlier and the user wants to continue syncing without repeating the link
- The document needs numbered stage entries that continue from the existing heading tree

Do not use this skill when:

- The target link is `/docx/...` instead of `/wiki/...`
- The user has not approved the preview
- The task is only to discuss progress locally without writing to Feishu

## Workflow

1. Identify the target from an explicit Feishu wiki URL or a saved project mapping.
   If neither is provided, reuse the current thread's last resolved target when available.
2. Build the draft from the current thread, current implementation state, and any user-requested additions.
3. Run the CLI in `preview` mode first and show only the outline plus the inferred sync window.
4. If the user requests changes, revise the draft and preview again.
5. Only after explicit approval, run `write --confirm`.

## Quick Reference

- Always preview before writing.
- After the first successful preview or write in a thread, later calls can omit the link and reuse that thread's last target.
- Keep preview output to title hierarchy and sync-window hint, not the full body.
- Keep heading numbers visible in heading text: `一`, `1.1`, `1.1.1`.
- Auto-placement modes:
  - `new_chapter`
  - `continue_current_chapter`
  - `continue_current_section`
- In `continue_current_section` mode, the document caps at `H3`, so standard sub-sections flatten into body text.
- Use tables only when the content is naturally tabular.
- Read [draft-format.md](./references/draft-format.md) for draft JSON shape, entry structure, and CLI commands.
- Read [config.md](./references/config.md) for setup, runtime files, installation notes, and packaged example configs.
- Develop in the repository source tree, then reinstall into `~/.codex/skills/feishu-progress-writer`; do not edit the installed copy as your source of truth.

## Writing Rules

- Keep content factual and traceable to the current thread.
- If the user says "上述" or "上一阶段", interpret it against the last successful sync record for the current thread and wiki target.
- Surface the real Feishu document title when it is available.
- Do not recreate the document title inside the body.
- Do not use ordered-list blocks to fake heading numbering.

## Troubleshooting

- If preview cannot resolve the document title, check Feishu credentials and wiki/document permissions.
- If write fails with permission errors, confirm the Feishu app has both API scopes and document access.
- If the target is not a wiki URL, stop and explain that v1 supports only `/wiki/...`.
- If the user has not approved the content, stay in preview mode.
