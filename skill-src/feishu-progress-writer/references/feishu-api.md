# Feishu API Notes

## v1 scope

This skill supports only Feishu wiki URLs that resolve to `docx` documents.

## Endpoint flow

1. `POST /open-apis/auth/v3/tenant_access_token/internal`
2. `GET /open-apis/wiki/v2/spaces/get_node?token=<wiki_node_token>`
3. `POST /open-apis/docx/v1/documents/<document_id>/blocks/<document_id>/descendant`
4. `GET /open-apis/docx/v1/documents/<document_id>/blocks`

## Required capability assumptions

- The Feishu app has docx-related scopes.
- The Feishu app has wiki-related scopes.
- The app has been granted access to the target wiki/document resource.

## Rendered block strategy

Append one entry to the document root with:

- one `H1` block for the stage title, with a visible Chinese chapter prefix such as `一`
- multiple root-level `H2` and optional deeper heading siblings after the stage title, with explicit dotted numbering in heading text such as `1.1`, `1.1.1`, and `1.1.1.1`
- text, bullet, code, and table descendants under each section

## Heading tree parsing

- Preview and write preparation first list existing document blocks.
- The parser reads the document's complete heading outline across all heading block levels exposed by Feishu docx, not only `H1/H2/H3`.
- Existing visible numbering prefixes are parsed from heading text where available:
  - `H1`: Chinese numerals such as `一`, `二`, `三`
  - `H2+`: dotted numerals such as `1.1`, `1.1.1`
- When explicit numbering text is absent, fallback logic still counts root `H1` blocks to avoid breaking writes on partially formatted legacy documents.

## Auto-placement heuristic

- If the latest root `H1` looks like a dated sync entry such as `2026-03-23 18:30 ...`, the next write defaults to a new `H1`.
- If the latest root `H1` looks like a generic chapter container, the next write defaults to continuing that chapter with the next `H2`.
- If the latest generic `H2` already has `H3` children, the next write can continue that section with the next `H3`.
- In `continue_current_chapter` mode, the sync entry title itself becomes that new `H2`, and the draft's normal `H2/H3/...` sections are shifted one heading level deeper on write.
- In `continue_current_section` mode, the sync entry title itself becomes that new `H3`, and the draft's normal sub-sections are flattened into正文分组 so the document stays capped at `H3`.

## Rate limits and safety

- Docx edit APIs are rate limited.
- Prefer one nested descendant request per approved write.
- Use a client token for idempotent write operations.
- Treat permission failures as configuration problems first, not content problems.
