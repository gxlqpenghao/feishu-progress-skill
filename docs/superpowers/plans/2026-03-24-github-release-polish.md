# Feishu Progress Writer GitHub Release Polish Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the repository cleaner and easier for a new GitHub user to install, initialize, and understand without extra hand-holding.

**Architecture:** Add a runtime initialization script that copies packaged examples into the runtime state directory, document prerequisites and first-run setup clearly, and remove duplicate or noisy repository artifacts that do not belong in a distributable skill repository.

**Tech Stack:** Python 3, pytest, Markdown, repository housekeeping

---

### Task 1: Add failing tests for runtime initialization

**Files:**
- Create: `tests/test_runtime_setup.py`

- [ ] **Step 1: Write a failing test for copying packaged examples into the runtime state directory**
- [ ] **Step 2: Write a failing test ensuring existing runtime files are preserved by default**
- [ ] **Step 3: Run targeted tests and confirm they fail before implementation**

### Task 2: Implement runtime initialization script

**Files:**
- Create: `skill-src/feishu-progress-writer/scripts/init_runtime.py`

- [ ] **Step 1: Implement runtime initialization from packaged examples**
- [ ] **Step 2: Support `CODEX_HOME` and optional overwrite behavior**
- [ ] **Step 3: Run the targeted runtime setup tests and confirm they pass**

### Task 3: Polish distribution-facing docs and repository layout

**Files:**
- Modify: `README.md`
- Modify: `skill-src/feishu-progress-writer/references/config.md`
- Create: `.gitignore`
- Delete: `config/feishu_progress_writer.example.json`
- Delete: `config/projects.example.json`
- Delete: `config/projects.json`
- Delete: `.playwright-cli/...`
- Delete: `.DS_Store`

- [ ] **Step 1: Add prerequisites and first-run setup steps to the README**
- [ ] **Step 2: Document the new runtime init script in the config reference**
- [ ] **Step 3: Remove duplicated config entry points and noisy local artifacts**
- [ ] **Step 4: Add repository ignore rules for local clutter**

### Task 4: Verify clean install experience

**Files:**
- Modify: `tests/test_install.py` (only if verification exposes gaps)

- [ ] **Step 1: Run the full test suite**
- [ ] **Step 2: Verify install + init flow under a clean temporary `CODEX_HOME`**
