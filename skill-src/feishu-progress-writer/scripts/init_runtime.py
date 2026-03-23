#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
from pathlib import Path


SKILL_NAME = "feishu-progress-writer"
EXAMPLES_DIRNAME = "examples"


def resolve_skill_dir(script_path: Path | None = None) -> Path:
    base_path = script_path or Path(__file__)
    return base_path.resolve().parents[1]


def build_runtime_dir(codex_home: Path | None = None, skill_name: str = SKILL_NAME) -> Path:
    env_codex_home = os.environ.get("CODEX_HOME", "")
    base_dir = codex_home or (Path(env_codex_home).expanduser() if env_codex_home else (Path.home() / ".codex"))
    return base_dir / skill_name


def copy_if_needed(source_path: Path, target_path: Path, force: bool = False) -> None:
    if target_path.exists() and not force:
        return
    target_path.write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")


def ensure_json_file(target_path: Path, default_text: str = "{}\n", force: bool = False) -> None:
    if target_path.exists() and not force:
        return
    target_path.write_text(default_text, encoding="utf-8")


def initialize_runtime(skill_dir: Path, runtime_dir: Path, force: bool = False) -> Path:
    resolved_skill_dir = skill_dir.resolve()
    resolved_runtime_dir = runtime_dir.expanduser()
    examples_dir = resolved_skill_dir / "references" / EXAMPLES_DIRNAME

    if not examples_dir.is_dir():
        raise NotADirectoryError(f"Examples directory does not exist: {examples_dir}")

    resolved_runtime_dir.mkdir(parents=True, exist_ok=True)
    copy_if_needed(
        examples_dir / "feishu_progress_writer.example.json",
        resolved_runtime_dir / "config.json",
        force=force,
    )
    copy_if_needed(
        examples_dir / "projects.example.json",
        resolved_runtime_dir / "projects.json",
        force=force,
    )
    ensure_json_file(resolved_runtime_dir / "sync_history.json", force=force)
    ensure_json_file(resolved_runtime_dir / "thread_targets.json", force=force)
    return resolved_runtime_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Initialize Feishu Progress Writer runtime files")
    parser.add_argument("--skill-dir", default="", help="Optional installed skill directory")
    parser.add_argument("--codex-home", default="", help="Optional CODEX_HOME override")
    parser.add_argument("--runtime-dir", default="", help="Optional runtime directory override")
    parser.add_argument("--force", action="store_true", help="Overwrite existing runtime files")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir).expanduser() if args.skill_dir else resolve_skill_dir()
    if args.runtime_dir:
        runtime_dir = Path(args.runtime_dir).expanduser()
    else:
        codex_home = Path(args.codex_home).expanduser() if args.codex_home else None
        runtime_dir = build_runtime_dir(codex_home=codex_home)

    initialized_dir = initialize_runtime(skill_dir=skill_dir, runtime_dir=runtime_dir, force=args.force)
    print(f"Initialized runtime files in {initialized_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
