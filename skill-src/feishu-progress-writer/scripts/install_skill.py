#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path


SKILL_NAME = "feishu-progress-writer"
IGNORE_NAMES = {".DS_Store", "__pycache__"}
IGNORE_SUFFIXES = {".pyc", ".pyo"}


def resolve_source_dir(script_path: Path | None = None) -> Path:
    base_path = script_path or Path(__file__)
    return base_path.resolve().parents[1]


def build_target_dir(codex_home: Path | None = None, skill_name: str = SKILL_NAME) -> Path:
    env_codex_home = os.environ.get("CODEX_HOME", "")
    base_dir = codex_home or (Path(env_codex_home).expanduser() if env_codex_home else (Path.home() / ".codex"))
    return base_dir / "skills" / skill_name


def ignore_copy_names(_: str, names: list[str]) -> set[str]:
    ignored: set[str] = set()
    for name in names:
        if name in IGNORE_NAMES:
            ignored.add(name)
            continue
        if any(name.endswith(suffix) for suffix in IGNORE_SUFFIXES):
            ignored.add(name)
    return ignored


def remove_existing_target(target_dir: Path) -> None:
    if not target_dir.exists() and not target_dir.is_symlink():
        return
    if target_dir.is_symlink() or target_dir.is_file():
        target_dir.unlink()
        return
    shutil.rmtree(target_dir)


def install_skill(source_dir: Path, target_dir: Path) -> Path:
    resolved_source = source_dir.resolve()
    resolved_target = target_dir.expanduser()

    if not resolved_source.is_dir():
        raise NotADirectoryError(f"Skill source directory does not exist: {resolved_source}")

    if (
        resolved_target.exists()
        and not resolved_target.is_symlink()
        and resolved_target.resolve() == resolved_source
    ):
        return resolved_target

    resolved_target.parent.mkdir(parents=True, exist_ok=True)
    remove_existing_target(resolved_target)
    shutil.copytree(resolved_source, resolved_target, ignore=ignore_copy_names)
    return resolved_target


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Install the Feishu Progress Writer skill into Codex")
    parser.add_argument("--source-dir", default="", help="Optional source skill directory")
    parser.add_argument("--codex-home", default="", help="Optional CODEX_HOME override")
    parser.add_argument("--target-dir", default="", help="Optional full target directory override")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    source_dir = Path(args.source_dir).expanduser() if args.source_dir else resolve_source_dir()
    if args.target_dir:
        target_dir = Path(args.target_dir).expanduser()
    else:
        codex_home = Path(args.codex_home).expanduser() if args.codex_home else None
        target_dir = build_target_dir(codex_home=codex_home)

    installed_dir = install_skill(source_dir, target_dir)
    print(f"Installed skill to {installed_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
