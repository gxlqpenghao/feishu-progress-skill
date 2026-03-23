from __future__ import annotations

import importlib.util
from pathlib import Path


RUNTIME_SETUP_PATH = (
    Path(__file__).resolve().parents[1]
    / "skill-src"
    / "feishu-progress-writer"
    / "scripts"
    / "init_runtime.py"
)


def load_module():
    spec = importlib.util.spec_from_file_location("init_runtime", RUNTIME_SETUP_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load init_runtime module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_initialize_runtime_copies_packaged_examples_into_runtime_dir(tmp_path):
    mod = load_module()

    skill_dir = tmp_path / "skill"
    examples_dir = skill_dir / "references" / "examples"
    examples_dir.mkdir(parents=True)
    runtime_dir = tmp_path / "runtime"
    (examples_dir / "feishu_progress_writer.example.json").write_text(
        '{"app_id":"cli_x","app_secret":"secret"}\n',
        encoding="utf-8",
    )
    (examples_dir / "projects.example.json").write_text(
        '{"项目":{"wiki_node_token":"token"}}\n',
        encoding="utf-8",
    )

    mod.initialize_runtime(skill_dir=skill_dir, runtime_dir=runtime_dir)

    assert (runtime_dir / "config.json").read_text(encoding="utf-8") == '{"app_id":"cli_x","app_secret":"secret"}\n'
    assert (runtime_dir / "projects.json").read_text(encoding="utf-8") == '{"项目":{"wiki_node_token":"token"}}\n'
    assert (runtime_dir / "sync_history.json").read_text(encoding="utf-8") == "{}\n"
    assert (runtime_dir / "thread_targets.json").read_text(encoding="utf-8") == "{}\n"


def test_initialize_runtime_preserves_existing_runtime_files_by_default(tmp_path):
    mod = load_module()

    skill_dir = tmp_path / "skill"
    examples_dir = skill_dir / "references" / "examples"
    examples_dir.mkdir(parents=True)
    runtime_dir = tmp_path / "runtime"
    runtime_dir.mkdir(parents=True)
    (examples_dir / "feishu_progress_writer.example.json").write_text(
        '{"app_id":"cli_new","app_secret":"secret"}\n',
        encoding="utf-8",
    )
    (examples_dir / "projects.example.json").write_text(
        '{"项目":{"wiki_node_token":"new-token"}}\n',
        encoding="utf-8",
    )
    (runtime_dir / "config.json").write_text(
        '{"app_id":"cli_existing","app_secret":"keep"}\n',
        encoding="utf-8",
    )

    mod.initialize_runtime(skill_dir=skill_dir, runtime_dir=runtime_dir)

    assert (runtime_dir / "config.json").read_text(encoding="utf-8") == (
        '{"app_id":"cli_existing","app_secret":"keep"}\n'
    )
