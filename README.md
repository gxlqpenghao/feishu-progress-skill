# Feishu Progress Writer Skill

Self-contained Codex skill for drafting, previewing, and writing project progress into a Feishu wiki-backed document.

## Prerequisites

Before first use, the user still needs:

- A Feishu app with valid `app_id` and `app_secret`
- API permission scopes required for wiki/docx access
- Access permission to the target Feishu wiki-backed document
- A restarted Codex session after installation so the new skill is discoverable

## Install

From the repository root:

```bash
python3 skill-src/feishu-progress-writer/scripts/install_skill.py
```

This installs the full skill package into:

`~/.codex/skills/feishu-progress-writer`

The installed directory contains:

- `SKILL.md`
- `scripts/`
- `references/`
- `agents/`

The installed directory is a generated artifact for Codex to consume. The repository source files remain the source of truth.

Restart Codex after installation so new sessions can discover the skill reliably.

## Initialize Runtime

After installing the skill, initialize the runtime files:

```bash
python3 ~/.codex/skills/feishu-progress-writer/scripts/init_runtime.py
```

This creates or preserves the runtime state directory:

- `~/.codex/feishu-progress-writer/config.json`
- `~/.codex/feishu-progress-writer/projects.json`
- `~/.codex/feishu-progress-writer/sync_history.json`
- `~/.codex/feishu-progress-writer/thread_targets.json`

Then edit:

- `~/.codex/feishu-progress-writer/config.json`

Optionally prefill:

- `~/.codex/feishu-progress-writer/projects.json`

## Runtime Setup

The skill keeps runtime state outside the skill package in:

- `~/.codex/feishu-progress-writer/config.json`
- `~/.codex/feishu-progress-writer/projects.json`
- `~/.codex/feishu-progress-writer/sync_history.json`
- `~/.codex/feishu-progress-writer/thread_targets.json`

Packaged example files are installed here:

- `~/.codex/skills/feishu-progress-writer/references/examples/feishu_progress_writer.example.json`
- `~/.codex/skills/feishu-progress-writer/references/examples/projects.example.json`

Copy the example files into `~/.codex/feishu-progress-writer/` and rename them as:

- `config.json`
- `projects.json`

The packaged examples are also consumed automatically by `init_runtime.py`.

## Target Reuse

Within the same Codex thread:

- On the first call, provide either a Feishu `wiki` link or a saved project name.
- After a successful `preview` or `write`, the resolved target is saved into `thread_targets.json`.
- Later calls in the same thread can omit both the link and the project name, and the skill will reuse the current thread's last target.

Across different threads:

- Reuse works through `projects.json`, so giving a stable project name is still the best cross-thread workflow.

## Development Workflow

Make code changes in the repository source files:

- `feishu-progress-skill/skill-src/feishu-progress-writer/...`

After changing the source, reinstall the built skill into Codex:

```bash
python3 skill-src/feishu-progress-writer/scripts/install_skill.py
```

If the packaged examples or runtime bootstrap behavior changed, rerun:

```bash
python3 ~/.codex/skills/feishu-progress-writer/scripts/init_runtime.py
```

Do not treat `~/.codex/skills/feishu-progress-writer` as the source of truth. It will be replaced by the installer.

## Smoke Test

After setup, a typical preview call looks like:

```bash
python3 ~/.codex/skills/feishu-progress-writer/scripts/feishu_progress_writer.py preview \
  --wiki-url 'https://example.feishu.cn/wiki/...' \
  --stage-title '阶段名称' \
  --draft-json /path/to/draft.json
```
