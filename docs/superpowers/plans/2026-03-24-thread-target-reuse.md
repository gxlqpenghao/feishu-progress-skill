# Feishu Progress Writer Thread Target Reuse Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let the skill reuse the same Feishu target within a thread after the first explicit wiki link, without requiring the user to repeat the link or project name on later calls.

**Architecture:** Add a thread-scoped target state file keyed by `CODEX_THREAD_ID`, resolve targets by priority order (`wiki_url` > `project_name` > thread target), and persist the resolved target after successful preview or write. Keep project mappings for cross-thread reuse and document that development changes must be reinstalled into `~/.codex/skills/feishu-progress-writer`.

**Tech Stack:** Python 3, pytest, Markdown

---

### Task 1: Add failing tests for thread-level target reuse

**Files:**
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Write a failing unit test for fallback target resolution from thread state**
- [ ] **Step 2: Write a failing CLI behavior test proving preview can persist thread target state**
- [ ] **Step 3: Run targeted tests and confirm they fail before implementation**

### Task 2: Implement thread target persistence and fallback resolution

**Files:**
- Modify: `skill-src/feishu-progress-writer/scripts/feishu_progress_writer.py`

- [ ] **Step 1: Add a default runtime file for thread-scoped target state**
- [ ] **Step 2: Resolve targets by explicit wiki URL, then project mapping, then current thread state**
- [ ] **Step 3: Persist the resolved target after successful preview and write**
- [ ] **Step 4: Re-run targeted tests and confirm they pass**

### Task 3: Document the runtime and development workflow clearly

**Files:**
- Modify: `README.md`
- Modify: `skill-src/feishu-progress-writer/SKILL.md`
- Modify: `skill-src/feishu-progress-writer/references/config.md`

- [ ] **Step 1: Document that installed files in `~/.codex/skills/feishu-progress-writer` are build artifacts, not the source of truth**
- [ ] **Step 2: Document that development changes are made in the repository and applied by rerunning the installer**
- [ ] **Step 3: Document the new thread target state file and fallback behavior**

### Task 4: Verify behavior end-to-end

**Files:**
- Modify: `tests/test_cli.py` (if verification gaps surface)

- [ ] **Step 1: Run the full test suite**
- [ ] **Step 2: Reinstall the skill into `~/.codex/skills/feishu-progress-writer`**
- [ ] **Step 3: Smoke-test preview from the installed skill path**
