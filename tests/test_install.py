from __future__ import annotations

import importlib.util
import os
from pathlib import Path


INSTALLER_PATH = (
    Path(__file__).resolve().parents[1]
    / "skill-src"
    / "feishu-progress-writer"
    / "scripts"
    / "install_skill.py"
)


def load_module():
    spec = importlib.util.spec_from_file_location("install_skill", INSTALLER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load install_skill module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_install_skill_copies_skill_tree_instead_of_symlink(tmp_path):
    mod = load_module()

    source_dir = tmp_path / "source-skill"
    target_dir = tmp_path / "codex" / "skills" / "feishu-progress-writer"
    (source_dir / "references").mkdir(parents=True)
    (source_dir / "scripts").mkdir(parents=True)
    (source_dir / "SKILL.md").write_text("# Demo Skill\n", encoding="utf-8")
    (source_dir / "references" / "config.md").write_text("config docs\n", encoding="utf-8")
    (source_dir / "scripts" / "tool.py").write_text("print('ok')\n", encoding="utf-8")

    mod.install_skill(source_dir, target_dir)

    assert target_dir.exists()
    assert target_dir.is_dir()
    assert not target_dir.is_symlink()
    assert (target_dir / "SKILL.md").read_text(encoding="utf-8") == "# Demo Skill\n"
    assert (target_dir / "references" / "config.md").read_text(encoding="utf-8") == "config docs\n"
    assert (target_dir / "scripts" / "tool.py").read_text(encoding="utf-8") == "print('ok')\n"


def test_install_skill_replaces_existing_symlink_target(tmp_path):
    mod = load_module()

    source_dir = tmp_path / "source-skill"
    target_dir = tmp_path / "codex" / "skills" / "feishu-progress-writer"
    source_dir.mkdir(parents=True)
    (source_dir / "SKILL.md").write_text("# Installed Copy\n", encoding="utf-8")
    target_dir.parent.mkdir(parents=True)
    target_dir.symlink_to(source_dir, target_is_directory=True)

    mod.install_skill(source_dir, target_dir)

    assert target_dir.exists()
    assert target_dir.is_dir()
    assert not target_dir.is_symlink()
    assert (target_dir / "SKILL.md").read_text(encoding="utf-8") == "# Installed Copy\n"


def test_build_target_dir_uses_codex_home_environment_variable(tmp_path, monkeypatch):
    mod = load_module()

    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "custom-codex-home"))

    target_dir = mod.build_target_dir()

    assert target_dir == Path(os.environ["CODEX_HOME"]) / "skills" / "feishu-progress-writer"
