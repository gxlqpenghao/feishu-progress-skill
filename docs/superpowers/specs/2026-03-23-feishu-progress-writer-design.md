# Feishu Progress Writer Design

**Goal:** Build a Codex skill that drafts and, after explicit user approval, writes staged project-development progress into a specified Feishu wiki-backed cloud document.

## Scope

### In scope

- Accept a Feishu wiki URL of the form `/wiki/<node_token>`.
- Resolve the wiki node to the underlying `docx` document token through the Feishu Wiki API.
- Read the current thread context and optional user-supplied notes to prepare a draft progress update.
- Present a write preview to the user before any remote write.
- Support user revisions through normal chat before final confirmation.
- After explicit confirmation, append one new staged update section to the document body.
- Write structured content using Feishu heading, paragraph, bullet list, code block, and standard table blocks.
- Cache project-to-document mappings locally so later invocations can use project names instead of URLs.

### Out of scope for v1

- Direct `/docx/...` URL support.
- Image insertion, generated diagrams, native Feishu diagrams, boards, or mind maps.
- Embedded Sheet or Bitable content management.
- Silent or automatic writes without user confirmation.
- Background automation or autonomous periodic syncing.

## User Experience

### Trigger patterns

The skill is intended for prompts such as:

- "Use this skill to write the current development progress to my Feishu document."
- "Use this skill to write progress for project X."
- "Use this skill to draft the progress first, then let me confirm."

### Interaction flow

1. Parse the target from either:
   - a wiki URL supplied in the current request, or
   - a previously saved project mapping.
2. Resolve the wiki node and fetch the human-readable document title.
3. Prepare a draft update from:
   - current thread context,
   - current implementation state when available,
   - optional user-provided emphasis or additional notes.
4. Present a preview that includes:
   - project name,
   - target Feishu document title,
   - proposed section title,
   - structured body content.
5. Wait for explicit approval.
6. If the user revises the content, regenerate the preview and repeat.
7. Only after explicit approval, write the content to Feishu.
8. Report the result, including the resolved document title and the section title that was appended.

## Document Structure

The target Feishu document already has its top-level title created manually by the user. The skill must append only to the body.

### Heading hierarchy

- Existing document title: keep as document `H1` managed by Feishu.
- New progress entry: append as body `H1`.
- Standard sections under each entry: append as `H2`.

### H1 title format

`YYYY-MM-DD HH:mm + 阶段名称/里程碑名称`

Example:

`2026-03-23 15:20 初版 Feishu 写入链路打通`

### Standard H2 sections

- `本次目标`
- `完成内容`
- `关键决策`
- `涉及文件/模块`
- `风险/问题`
- `下一步`

### Content rendering rules

- Use paragraphs for short prose.
- Use bullet lists when multiple items are present.
- Use code blocks only when concrete snippets materially help the record.
- Use standard Feishu tables only when the content is naturally tabular.
- Do not flatten headings into plain text paragraphs.

## Architecture

## Skill layer

`SKILL.md` defines:

- when to use the skill,
- the required preview-before-write protocol,
- the supported input modes,
- the requirement to request explicit confirmation before writing,
- how to call the bundled CLI.

## CLI layer

A Python CLI will handle all deterministic work:

- config loading,
- project mapping storage,
- URL parsing,
- wiki node resolution,
- Feishu authentication,
- draft serialization,
- Feishu block rendering,
- write requests,
- error formatting.

## Local storage

Two local files are sufficient for v1:

- `config/feishu_progress_writer.example.json`
  - template for `app_id`, `app_secret`, optional defaults.
- `config/projects.json`
  - project mapping store keyed by project name.

Each project record stores:

- project name,
- wiki node token,
- latest resolved document title,
- latest resolved `docx` token,
- last used time.

## Feishu API flow

1. Get `tenant_access_token`.
2. Resolve wiki node with `wiki/v2/spaces/get_node`.
3. Verify the returned `obj_type` is `docx`.
4. Use `obj_token` as `document_id`.
5. Append one descendant payload to the document root through the `docx` API.

### Write strategy

Use `create descendant` against the document root to append:

- one `H1` block,
- multiple root-level `H2` sibling blocks that follow the `H1`,
- body blocks under each section.

This keeps the hierarchy stable and reduces the number of edit requests.

## Reliability Requirements

- Enforce explicit confirmation before any write.
- Use client tokens for idempotent write requests.
- Handle Feishu edit rate limits with retry/backoff.
- Surface permission failures clearly and tell the user whether the app likely lacks document or wiki access.
- Reject unsupported URLs and non-wiki targets in v1.

## Testing Strategy

The implementation should be developed with tests first.

### Core tests

- Parse wiki URL into node token.
- Resolve project target selection from explicit URL and from saved mapping.
- Render preview title format correctly.
- Render heading/list/code/table content into Feishu block payloads.
- Reject unsupported `/docx/` URLs in v1.
- Validate that unconfirmed write requests are not executed.

### Integration-adjacent tests

- Mock tenant token fetch.
- Mock wiki node resolution.
- Mock docx write calls and assert the correct endpoints and payload shape.

## Setup Requirements For Real Use

The user must provide:

- Feishu app `app_id`
- Feishu app `app_secret`
- app scopes for `docx` and `wiki`
- permission for the app to access the target wiki/document resource

The provided test URL for v1 validation is:

`https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh`
