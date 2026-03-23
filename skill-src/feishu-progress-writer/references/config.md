# Configuration

The installed skill is self-contained under `~/.codex/skills/feishu-progress-writer`.

Packaged example files live inside the installed skill at:

- `~/.codex/skills/feishu-progress-writer/references/examples/feishu_progress_writer.example.json`
- `~/.codex/skills/feishu-progress-writer/references/examples/projects.example.json`

Copy those examples into `~/.codex/feishu-progress-writer/` and rename them as needed for local runtime use.

Or run the bundled initializer after installation:

```bash
python3 ~/.codex/skills/feishu-progress-writer/scripts/init_runtime.py
```

By default, the initializer preserves existing runtime files. Use `--force` only when you intentionally want to overwrite them with packaged defaults.

## Runtime files

The CLI uses these default runtime paths:

- `~/.codex/feishu-progress-writer/config.json`
- `~/.codex/feishu-progress-writer/projects.json`
- `~/.codex/feishu-progress-writer/sync_history.json`
- `~/.codex/feishu-progress-writer/thread_targets.json`

## `config.json`

Required shape:

```json
{
  "app_id": "cli_xxx",
  "app_secret": "xxx"
}
```

The CLI uses these values to request a `tenant_access_token`.

Packaged example: `./examples/feishu_progress_writer.example.json`

## `projects.json`

Shape:

```json
{
  "项目名": {
    "project_name": "项目名",
    "wiki_node_token": "OWDpwA89FimPSokC800c61VenMh",
    "document_title": "云文档开发进度写入Codex skills测试文档",
    "document_id": "doxc..."
  }
}
```

Use this mapping to let future calls refer to a project name instead of repeating the wiki URL.

Packaged example: `./examples/projects.example.json`

## `sync_history.json`

Shape:

```json
{
  "thread-id::wiki-node-token": {
    "thread_id": "019d188e-...",
    "wiki_node_token": "OWDpwA89FimPSokC800c61VenMh",
    "document_id": "doxc...",
    "document_title": "云文档开发进度写入Codex skills测试文档",
    "entry_title": "二 2026-03-23 18:30 显式标题编号真实写入测试",
    "synced_at": "2026-03-23T18:30:00+08:00"
  }
}
```

Use this file to infer the last successful sync time for the current thread and current Feishu wiki target.

## `thread_targets.json`

Shape:

```json
{
  "thread-id": {
    "thread_id": "019d188e-...",
    "wiki_node_token": "OWDpwA89FimPSokC800c61VenMh",
    "document_id": "doxc...",
    "document_title": "云文档开发进度写入Codex skills测试文档",
    "project_name": "云文档开发进度写入"
  }
}
```

Use this file to remember the current thread's last resolved target document after a successful preview or write. That allows later calls in the same thread to omit both the wiki link and the project name.

## Notes

- Missing `projects.json` is fine. The CLI will treat it as an empty mapping.
- Missing `sync_history.json` is fine. The CLI will treat the current thread as having no previous sync record.
- Missing `thread_targets.json` is fine. The CLI will require an explicit wiki URL or saved project name until the thread establishes a target.
- Missing or incomplete `config.json` is fine for purely local preview rendering, but remote Feishu resolution and writes will fail until valid credentials are present.
- The repository source tree is the development source of truth. After changing the source files, rerun the installer to refresh `~/.codex/skills/feishu-progress-writer`.
- After installing the refreshed skill, rerun `init_runtime.py` only if you want to materialize newly packaged example files into the runtime directory.
