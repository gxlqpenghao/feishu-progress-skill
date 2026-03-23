# Feishu Progress Writer Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Codex skill and bundled CLI that drafts and, after explicit user approval, writes structured development progress entries into a Feishu wiki-backed docx document.

**Architecture:** Keep the conversational contract in `SKILL.md` and move all deterministic Feishu logic into a Python CLI. Resolve `/wiki/...` URLs to docx tokens, render the approved draft into heading-based Feishu block trees, and append one staged entry per confirmed write.

**Tech Stack:** Markdown skill docs, Python 3 standard library, pytest or unittest-style CLI tests, Feishu Wiki and Docx OpenAPI.

---

### Task 1: Scaffold The Skill Workspace

**Files:**
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer/...`
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/tests/...`

- [ ] **Step 1: Initialize the skill skeleton**

Run: `python3 /Users/paul/.codex/skills/.system/skill-creator/scripts/init_skill.py feishu-progress-writer --path /Users/paul/Documents/AI协作/feishu-progress-skill/skill-src --resources scripts,references`

Expected: a new skill folder with `SKILL.md`, `agents/openai.yaml`, and resource directories.

- [ ] **Step 2: Inspect the generated files**

Run: `find /Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer -maxdepth 3 -type f | sort`

Expected: skeleton file list is visible and ready for editing.

### Task 2: Write The First Failing Tests

**Files:**
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/tests/test_cli.py`
- Test: `/Users/paul/Documents/AI协作/feishu-progress-skill/tests/test_cli.py`

- [ ] **Step 1: Write failing tests for URL parsing, mapping, preview rendering, and write guards**

- [ ] **Step 2: Run the tests to verify failure**

Run: `python3 -m pytest /Users/paul/Documents/AI协作/feishu-progress-skill/tests/test_cli.py -q`

Expected: failure due to missing implementation module.

### Task 3: Implement The Minimal CLI

**Files:**
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer/scripts/feishu_progress_writer.py`
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer/references/feishu-api.md`
- Modify: `/Users/paul/Documents/AI协作/feishu-progress-skill/tests/test_cli.py`

- [ ] **Step 1: Implement parsing and preview-only behavior**

- [ ] **Step 2: Run the focused tests**

Run: `python3 -m pytest /Users/paul/Documents/AI协作/feishu-progress-skill/tests/test_cli.py -q`

Expected: parsing and preview tests pass; any remaining Feishu API tests still fail if not yet implemented.

- [ ] **Step 3: Implement auth, wiki resolution, and docx payload rendering**

- [ ] **Step 4: Run the full test file again**

Run: `python3 -m pytest /Users/paul/Documents/AI协作/feishu-progress-skill/tests/test_cli.py -q`

Expected: all tests pass.

### Task 4: Implement The Skill Contract

**Files:**
- Modify: `/Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer/SKILL.md`
- Modify: `/Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer/agents/openai.yaml`
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer/references/config.md`
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer/scripts/install_link.sh`

- [ ] **Step 1: Update `SKILL.md` with the preview-confirm-write flow**

- [ ] **Step 2: Add setup references and the CLI invocation contract**

- [ ] **Step 3: Regenerate or update `agents/openai.yaml` metadata if needed**

- [ ] **Step 4: Run skill validation**

Run: `python3 /Users/paul/.codex/skills/.system/skill-creator/scripts/quick_validate.py /Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer`

Expected: validation succeeds.

### Task 5: Verify Local Integration

**Files:**
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/config/feishu_progress_writer.example.json`
- Create: `/Users/paul/Documents/AI协作/feishu-progress-skill/config/projects.example.json`

- [ ] **Step 1: Add example config files**

- [ ] **Step 2: Run preview mode against the provided wiki URL without writing**

Run: `python3 /Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer/scripts/feishu_progress_writer.py preview --wiki-url 'https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh' --stage-title '测试阶段' --summary-file <tempfile>`

Expected: local validation of CLI argument handling; remote API calls may still require real credentials.

- [ ] **Step 3: Create a symlink into `~/.codex/skills` for local discovery**

Run: `ln -sfn /Users/paul/Documents/AI协作/feishu-progress-skill/skill-src/feishu-progress-writer /Users/paul/.codex/skills/feishu-progress-writer`

Expected: skill becomes locally discoverable.

- [ ] **Step 4: If credentials are available, run a real preview and optionally a confirmed write against the provided test wiki URL**

Run: exact command depends on the final CLI flags and provided config path.

Expected: preview succeeds first; confirmed write only runs after explicit user approval.
