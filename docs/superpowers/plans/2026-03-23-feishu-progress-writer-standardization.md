# Feishu Progress Writer Standardization Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the skill install as a self-contained package under `~/.codex/skills/feishu-progress-writer` without hardcoded local paths, and compress `SKILL.md` into a more standard skills entrypoint.

**Architecture:** Move setup assets that belong to the distributed skill into the skill source tree, add a copy-based installer that materializes the full skill directory into the Codex skills folder, and keep tests repo-relative so the repository can be cloned anywhere. Shrink the main `SKILL.md` into a discovery-focused document and move heavier setup details into `references/`.

**Tech Stack:** Python 3, pytest, Markdown, shell-compatible installation entrypoint

---

### Task 1: Add failing tests for portability and copy-based installation

**Files:**
- Modify: `tests/test_cli.py`
- Create: `tests/test_install.py`

- [ ] **Step 1: Write a failing test asserting the CLI module path is derived from the repository**
- [ ] **Step 2: Run the targeted test and confirm it fails against the hardcoded path**
- [ ] **Step 3: Write a failing installer test for copy-based installation into a target directory**
- [ ] **Step 4: Run the installer test and confirm it fails before the installer exists**

### Task 2: Implement self-contained installation

**Files:**
- Create: `skill-src/feishu-progress-writer/scripts/install_skill.py`
- Modify: `skill-src/feishu-progress-writer/scripts/install_link.sh`
- Create: `skill-src/feishu-progress-writer/references/examples/feishu_progress_writer.example.json`
- Create: `skill-src/feishu-progress-writer/references/examples/projects.example.json`

- [ ] **Step 1: Implement a copy-based installer that computes source and target paths dynamically**
- [ ] **Step 2: Make the shell entrypoint call the copy-based installer instead of creating a symlink**
- [ ] **Step 3: Move install-relevant example config files into the skill package**
- [ ] **Step 4: Run the targeted installer tests and confirm they pass**

### Task 3: Compress the main skill document

**Files:**
- Modify: `skill-src/feishu-progress-writer/SKILL.md`
- Modify: `skill-src/feishu-progress-writer/references/config.md`
- Create: `skill-src/feishu-progress-writer/references/draft-format.md`

- [ ] **Step 1: Rewrite frontmatter so `description` only captures triggering conditions**
- [ ] **Step 2: Reduce the main document to overview, when-to-use, workflow, quick reference, and troubleshooting**
- [ ] **Step 3: Move draft JSON details and command examples into `references/`**
- [ ] **Step 4: Re-run tests and smoke-check installation from the repository**
