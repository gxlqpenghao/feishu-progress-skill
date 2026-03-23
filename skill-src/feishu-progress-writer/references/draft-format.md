# Draft Format

## Standard Entry Structure

Default staged entries use:

- `H1`: `一 / 二 / 三 ... + 空格 + YYYY-MM-DD HH:mm + 阶段名称`
- `H2` sections:
  - `1.1 本次目标`
  - `1.2 完成内容`
  - `1.3 关键决策`
  - `1.4 涉及文件/模块`
  - `1.5 风险/问题`
  - `1.6 下一步`
- `H3+` only when a section genuinely needs deeper structure

If placement becomes `continue_current_chapter`, the sync entry itself becomes the next `H2`.

If placement becomes `continue_current_section`, the sync entry itself becomes the next `H3`, and standard sub-sections flatten into body text because the document caps at `H3`.

## Draft JSON Shape

The CLI consumes a draft file like:

```json
{
  "stage_title": "初版 Feishu 写入链路打通",
  "sections": [
    {
      "heading": "本次目标",
      "blocks": [
        {"type": "bullets", "items": ["完成 wiki 解析", "建立预览流程"]}
      ]
    },
    {
      "heading": "接口调整",
      "level": 3,
      "blocks": [
        {"type": "paragraph", "text": "实现了预览和写入的基础链路。"}
      ]
    }
  ]
}
```

Supported block types:

- `paragraph`
- `bullets`
- `code`
- `table`

Optional section fields:

- `level`
  - omit for `H2`
  - set to `3-9` for deeper heading levels when needed

For `table`, use:

```json
{
  "type": "table",
  "header_row": true,
  "rows": [
    ["模块", "状态"],
    ["CLI", "完成"]
  ]
}
```

## Commands

Use the bundled CLI:

`python3 <skill>/scripts/feishu_progress_writer.py`

Preview first:

```bash
python3 /absolute/path/to/feishu_progress_writer.py preview \
  --wiki-url 'https://example.feishu.cn/wiki/...' \
  --project-name '项目名' \
  --stage-title '阶段名称' \
  --draft-json /path/to/draft.json
```

Write only after approval:

```bash
python3 /absolute/path/to/feishu_progress_writer.py write \
  --wiki-url 'https://example.feishu.cn/wiki/...' \
  --project-name '项目名' \
  --stage-title '阶段名称' \
  --draft-json /path/to/draft.json \
  --confirm
```
