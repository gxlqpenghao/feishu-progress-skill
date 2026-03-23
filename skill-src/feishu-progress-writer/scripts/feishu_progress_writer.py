#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib import error, parse, request


OPEN_BASE_URL = "https://open.feishu.cn"
STATE_DIR = Path.home() / ".codex" / "feishu-progress-writer"
DEFAULT_CONFIG_FILE = STATE_DIR / "config.json"
DEFAULT_PROJECTS_FILE = STATE_DIR / "projects.json"
DEFAULT_SYNC_HISTORY_FILE = STATE_DIR / "sync_history.json"
DEFAULT_THREAD_TARGETS_FILE = STATE_DIR / "thread_targets.json"
MIN_HEADING_LEVEL = 1
MAX_HEADING_LEVEL = 9
MIN_SECTION_LEVEL = 2
VISIBLE_HEADING_PREFIX = re.compile(r"^(?:[零一二三四五六七八九十百千万两]+|\d+(?:\.\d+)*)(?:[.)、．])?\s+")
VISIBLE_NUMERIC_HEADING_PREFIX = re.compile(r"^(?P<prefix>\d+(?:\.\d+)*)(?:[.)、．])?\s+")
VISIBLE_CHINESE_HEADING_PREFIX = re.compile(r"^(?P<prefix>[零一二三四五六七八九十百千万两]+)(?:[.)、．])?\s+")
STAGE_TITLE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\b")


def parse_wiki_node_token(value: str) -> str:
    if not value:
        raise ValueError("A wiki URL or token is required")
    if value.startswith("http://") or value.startswith("https://"):
        parsed = parse.urlparse(value)
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) != 2 or parts[0] != "wiki" or not parts[1]:
            raise ValueError("Only Feishu wiki URLs are supported in v1")
        return parts[1]
    if "/" in value:
        raise ValueError("Expected a Feishu wiki token, not a non-wiki path")
    return value


def build_entry_title(now: datetime, stage_title: str) -> str:
    normalized = stage_title.strip()
    if not normalized:
        raise ValueError("stage_title must not be empty")
    return f"{now:%Y-%m-%d %H:%M} {normalized}"


def to_chinese_numeral(value: int) -> str:
    if value <= 0:
        raise ValueError("chapter index must be positive")

    digits = "零一二三四五六七八九"

    if value < 10:
        return digits[value]
    if value < 20:
        suffix = digits[value % 10] if value % 10 else ""
        return f"十{suffix}"
    if value < 100:
        tens, ones = divmod(value, 10)
        suffix = digits[ones] if ones else ""
        return f"{digits[tens]}十{suffix}"
    if value < 1000:
        hundreds, remainder = divmod(value, 100)
        if remainder == 0:
            return f"{digits[hundreds]}百"
        if remainder < 10:
            return f"{digits[hundreds]}百零{to_chinese_numeral(remainder)}"
        return f"{digits[hundreds]}百{to_chinese_numeral(remainder)}"
    if value < 10000:
        thousands, remainder = divmod(value, 1000)
        if remainder == 0:
            return f"{digits[thousands]}千"
        if remainder < 100:
            return f"{digits[thousands]}千零{to_chinese_numeral(remainder)}"
        return f"{digits[thousands]}千{to_chinese_numeral(remainder)}"
    raise ValueError("chapter index is too large")


def parse_chinese_numeral(value: str) -> int:
    digits = {
        "零": 0,
        "一": 1,
        "二": 2,
        "两": 2,
        "三": 3,
        "四": 4,
        "五": 5,
        "六": 6,
        "七": 7,
        "八": 8,
        "九": 9,
    }
    units = {"十": 10, "百": 100, "千": 1000, "万": 10000}
    total = 0
    section = 0
    number = 0

    for char in value:
        if char in digits:
            number = digits[char]
            continue
        if char not in units:
            raise ValueError(f"Unsupported Chinese numeral: {value}")
        unit = units[char]
        if unit == 10000:
            section = (section + number) or 1
            total += section * unit
            section = 0
            number = 0
            continue
        section += (number or 1) * unit
        number = 0

    return total + section + number


def strip_visible_heading_prefix(text: str) -> str:
    normalized = text.strip()
    if not normalized:
        raise ValueError("heading text must not be empty")
    return VISIBLE_HEADING_PREFIX.sub("", normalized)


def build_visible_entry_title(entry_title: str, chapter_index: int) -> str:
    return f"{to_chinese_numeral(chapter_index)} {strip_visible_heading_prefix(entry_title)}"


def format_visible_heading_number(segments: tuple[int, ...] | list[int]) -> str:
    normalized = tuple(int(part) for part in segments)
    if len(normalized) == 1:
        return to_chinese_numeral(normalized[0])
    return ".".join(str(part) for part in normalized)


def build_visible_title_from_segments(entry_title: str, entry_segments: tuple[int, ...] | list[int]) -> str:
    return f"{format_visible_heading_number(entry_segments)} {strip_visible_heading_prefix(entry_title)}"


def build_default_entry_placement(entry_title: str, chapter_index: int) -> dict[str, Any]:
    entry_segments = [chapter_index]
    return {
        "mode": "new_chapter",
        "entry_level": 1,
        "entry_segments": entry_segments,
        "visible_entry_title": build_visible_title_from_segments(entry_title, entry_segments),
        "anchor_heading": None,
        "flatten_sections": False,
    }


def normalize_section_level(section: dict[str, Any]) -> int:
    level = int(section.get("level", MIN_SECTION_LEVEL))
    if not MIN_SECTION_LEVEL <= level <= MAX_HEADING_LEVEL:
        raise ValueError(f"section level must be between {MIN_SECTION_LEVEL} and {MAX_HEADING_LEVEL}")
    return level


def number_sections(
    sections: list[dict[str, Any]],
    chapter_index: int,
    entry_level: int = 1,
    entry_segments: tuple[int, ...] | list[int] | None = None,
) -> list[dict[str, Any]]:
    numbered_sections: list[dict[str, Any]] = []
    counters = {level: 0 for level in range(MIN_SECTION_LEVEL, MAX_HEADING_LEVEL + 1)}
    resolved_entry_segments = tuple(entry_segments or (chapter_index,))

    for section in sections:
        level = normalize_section_level(section)
        heading_text = strip_visible_heading_prefix(section["heading"])
        actual_level = entry_level + level - 1
        if actual_level > MAX_HEADING_LEVEL:
            raise ValueError(
                f"section level H{level} is too deep for entry level H{entry_level}"
            )

        if level > MIN_SECTION_LEVEL and counters[level - 1] == 0:
            raise ValueError(f"H{level} section requires a preceding H{level - 1} section")

        counters[level] += 1
        for deeper_level in range(level + 1, MAX_HEADING_LEVEL + 1):
            counters[deeper_level] = 0

        segments = list(resolved_entry_segments)
        for current_level in range(MIN_SECTION_LEVEL, level + 1):
            if counters[current_level] == 0:
                raise ValueError(f"H{level} numbering is missing H{current_level} context")
            segments.append(counters[current_level])
        visible_heading = f"{'.'.join(str(part) for part in segments)} {heading_text}"

        numbered_section = dict(section)
        numbered_section["level"] = actual_level
        numbered_section["draft_level"] = level
        numbered_section["visible_heading"] = visible_heading
        numbered_sections.append(numbered_section)

    return numbered_sections


def choose_target(
    project_name: str | None,
    wiki_url: str | None,
    mappings: dict[str, Any],
    thread_targets: dict[str, Any] | None = None,
    thread_id: str | None = None,
) -> dict[str, Any]:
    if wiki_url:
        return {
            "project_name": project_name,
            "wiki_node_token": parse_wiki_node_token(wiki_url),
            "document_title": None,
            "source": "explicit",
        }
    if project_name and project_name in mappings:
        target = dict(mappings[project_name])
        target["source"] = "mapping"
        return target
    if thread_id and thread_targets:
        record = thread_targets.get(thread_id)
        if isinstance(record, dict) and record.get("wiki_node_token"):
            target = dict(record)
            target["source"] = "thread"
            return target
    raise KeyError("No target document found for the given project")


def get_current_thread_id(env: dict[str, str] | None = None) -> str | None:
    source = env or os.environ
    return source.get("CODEX_THREAD_ID") or None


def build_sync_history_key(thread_id: str, wiki_node_token: str) -> str:
    return f"{thread_id}::{wiki_node_token}"


def get_last_thread_target(
    thread_targets: dict[str, Any],
    thread_id: str | None,
) -> dict[str, Any] | None:
    if not thread_id:
        return None
    record = thread_targets.get(thread_id)
    if isinstance(record, dict) and record.get("wiki_node_token"):
        return record
    return None


def get_last_sync_record(
    history: dict[str, Any],
    thread_id: str | None,
    wiki_node_token: str,
) -> dict[str, Any] | None:
    if not thread_id:
        return None
    record = history.get(build_sync_history_key(thread_id, wiki_node_token))
    if isinstance(record, dict):
        return record
    return None


def format_sync_timestamp(value: str) -> str:
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return value


def build_last_sync_label(record: dict[str, Any] | None) -> str | None:
    if not record:
        return None
    synced_at = record.get("synced_at")
    if not synced_at:
        return None
    return format_sync_timestamp(str(synced_at))


def record_successful_sync(
    history_path: Path,
    wiki_node_token: str,
    document_id: str,
    document_title: str,
    entry_title: str,
    synced_at: str,
    thread_id: str | None = None,
) -> None:
    current_thread_id = thread_id or get_current_thread_id()
    if not current_thread_id:
        return
    history = load_json(history_path, {})
    history[build_sync_history_key(current_thread_id, wiki_node_token)] = {
        "thread_id": current_thread_id,
        "wiki_node_token": wiki_node_token,
        "document_id": document_id,
        "document_title": document_title,
        "entry_title": entry_title,
        "synced_at": synced_at,
    }
    save_json(history_path, history)


def record_thread_target(
    thread_targets_path: Path,
    wiki_node_token: str,
    document_title: str | None = None,
    document_id: str | None = None,
    project_name: str | None = None,
    thread_id: str | None = None,
) -> None:
    current_thread_id = thread_id or get_current_thread_id()
    if not current_thread_id:
        return

    thread_targets = load_json(thread_targets_path, {})
    existing = thread_targets.get(current_thread_id)
    same_target = isinstance(existing, dict) and existing.get("wiki_node_token") == wiki_node_token

    record: dict[str, Any] = {
        "thread_id": current_thread_id,
        "wiki_node_token": wiki_node_token,
    }
    for field_name, field_value in (
        ("document_title", document_title),
        ("document_id", document_id),
        ("project_name", project_name),
    ):
        if field_value:
            record[field_name] = field_value
        elif same_target and isinstance(existing, dict) and existing.get(field_name):
            record[field_name] = existing[field_name]

    thread_targets[current_thread_id] = record
    save_json(thread_targets_path, thread_targets)


def require_confirmation(confirm: bool) -> None:
    if not confirm:
        raise PermissionError("Explicit confirm flag is required before write")


def text_element(content: str) -> dict[str, Any]:
    return {"text_run": {"content": content}}


def heading_block(block_id: str, level: int, text: str, children: list[str]) -> dict[str, Any]:
    if not MIN_HEADING_LEVEL <= level <= MAX_HEADING_LEVEL:
        raise ValueError(f"heading level must be between {MIN_HEADING_LEVEL} and {MAX_HEADING_LEVEL}")
    field_name = f"heading{level}"
    return {
        "block_id": block_id,
        "block_type": level + 2,
        field_name: {"elements": [text_element(text)]},
        "children": children,
    }


def text_block(block_id: str, text: str) -> dict[str, Any]:
    return {
        "block_id": block_id,
        "block_type": 2,
        "text": {"elements": [text_element(text)]},
        "children": [],
    }


def bullet_block(block_id: str, text: str) -> dict[str, Any]:
    return {
        "block_id": block_id,
        "block_type": 12,
        "bullet": {"elements": [text_element(text)]},
        "children": [],
    }


def code_block(block_id: str, text: str, language: int = 1) -> dict[str, Any]:
    return {
        "block_id": block_id,
        "block_type": 14,
        "code": {
            "elements": [text_element(text)],
            "language": language,
            "wrap": True,
        },
        "children": [],
    }


def table_blocks(prefix: str, rows: list[list[str]], header_row: bool = False) -> tuple[list[dict[str, Any]], str]:
    if not rows or not rows[0]:
        raise ValueError("table rows must not be empty")

    row_size = len(rows)
    column_size = max(len(row) for row in rows)
    table_id = f"{prefix}_table"
    descendants: list[dict[str, Any]] = []
    cell_ids: list[str] = []

    for row_index in range(row_size):
        normalized_row = rows[row_index] + [""] * (column_size - len(rows[row_index]))
        for col_index in range(column_size):
            cell_id = f"{table_id}_cell_{row_index}_{col_index}"
            content_id = f"{cell_id}_text"
            cell_ids.append(cell_id)
            descendants.append(
                {
                    "block_id": cell_id,
                    "block_type": 32,
                    "table_cell": {},
                    "children": [content_id],
                }
            )
            descendants.append(text_block(content_id, str(normalized_row[col_index])))

    descendants.insert(
        0,
        {
            "block_id": table_id,
            "block_type": 31,
            "table": {
                "property": {
                    "row_size": row_size,
                    "column_size": column_size,
                    "header_row": bool(header_row),
                }
            },
            "children": cell_ids,
        },
    )
    return descendants, table_id


def render_content_blocks(prefix: str, blocks: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    descendants: list[dict[str, Any]] = []
    child_ids: list[str] = []

    for block_index, block in enumerate(blocks, start=1):
        block_type = block["type"]
        base_id = f"{prefix}_body_{block_index}"

        if block_type == "paragraph":
            child_ids.append(base_id)
            descendants.append(text_block(base_id, block["text"]))
            continue

        if block_type == "bullets":
            for item_index, item in enumerate(block["items"], start=1):
                item_id = f"{base_id}_{item_index}"
                child_ids.append(item_id)
                descendants.append(bullet_block(item_id, item))
            continue

        if block_type == "code":
            child_ids.append(base_id)
            descendants.append(code_block(base_id, block["text"]))
            continue

        if block_type == "table":
            table_descendants, table_id = table_blocks(
                base_id,
                rows=block["rows"],
                header_row=block.get("header_row", False),
            )
            child_ids.append(table_id)
            descendants.extend(table_descendants)
            continue

        raise ValueError(f"Unsupported content block type: {block_type}")

    return descendants, child_ids


def flatten_sections_to_blocks(sections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    flattened_blocks: list[dict[str, Any]] = []

    for section in sections:
        heading_text = strip_visible_heading_prefix(section["heading"])
        blocks = list(section.get("blocks", []))

        if len(blocks) == 1 and blocks[0]["type"] == "paragraph":
            flattened_blocks.append(
                {
                    "type": "paragraph",
                    "text": f"{heading_text}：{blocks[0]['text']}",
                }
            )
            continue

        flattened_blocks.append({"type": "paragraph", "text": heading_text})
        flattened_blocks.extend(blocks)

    return flattened_blocks


def render_entry_payload(
    entry_title: str,
    sections: list[dict[str, Any]],
    chapter_index: int = 1,
    placement: dict[str, Any] | None = None,
) -> dict[str, Any]:
    descendants: list[dict[str, Any]] = []
    root_child_ids: list[str] = ["entry_root"]
    resolved_placement = placement or build_default_entry_placement(entry_title, chapter_index)
    entry_level = int(resolved_placement["entry_level"])
    entry_segments = tuple(int(part) for part in resolved_placement["entry_segments"])
    entry_visible_title = resolved_placement.get("visible_entry_title") or build_visible_title_from_segments(
        entry_title, entry_segments
    )
    flatten_sections = bool(resolved_placement.get("flatten_sections")) or (
        resolved_placement.get("mode") == "continue_current_section"
    )

    if flatten_sections:
        body_descendants, body_ids = render_content_blocks(
            "entry_flat",
            flatten_sections_to_blocks(sections),
        )
        root_child_ids.extend(body_ids)
        descendants.insert(0, heading_block("entry_root", entry_level, entry_visible_title, []))
        descendants.extend(body_descendants)
        return {
            "index": -1,
            "children_id": root_child_ids,
            "descendants": descendants,
        }

    numbered_sections = number_sections(
        sections,
        chapter_index=chapter_index,
        entry_level=entry_level,
        entry_segments=entry_segments,
    )

    for section_index, section in enumerate(numbered_sections, start=1):
        section_id = f"section_{section_index}"
        body_descendants, body_ids = render_content_blocks(section_id, section["blocks"])
        root_child_ids.append(section_id)
        root_child_ids.extend(body_ids)
        descendants.append(heading_block(section_id, section["level"], section["visible_heading"], []))
        descendants.extend(body_descendants)

    descendants.insert(0, heading_block("entry_root", entry_level, entry_visible_title, []))
    return {
        "index": -1,
        "children_id": root_child_ids,
        "descendants": descendants,
    }


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def http_json(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = None
    request_headers = dict(headers or {})
    if body is not None:
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json; charset=utf-8")
    req = request.Request(url, data=payload, headers=request_headers, method=method)
    try:
        with request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} for {url}: {details}") from exc


def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    url = f"{OPEN_BASE_URL}/open-apis/auth/v3/tenant_access_token/internal"
    response = http_json(
        url,
        method="POST",
        body={"app_id": app_id, "app_secret": app_secret},
    )
    if response.get("code") != 0:
        raise RuntimeError(f"Failed to get tenant access token: {response}")
    return response["tenant_access_token"]


def resolve_wiki_node(access_token: str, wiki_node_token: str) -> dict[str, Any]:
    query = parse.urlencode({"token": wiki_node_token})
    url = f"{OPEN_BASE_URL}/open-apis/wiki/v2/spaces/get_node?{query}"
    response = http_json(
        url,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    if response.get("code") != 0:
        raise RuntimeError(f"Failed to resolve wiki node: {response}")
    node = response["data"]["node"]
    if node.get("obj_type") != "docx":
        raise RuntimeError(f"Resolved object is not docx: {node.get('obj_type')}")
    return node


def append_entry(access_token: str, document_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    query = parse.urlencode(
        {
            "document_revision_id": -1,
            "client_token": str(uuid.uuid4()),
        }
    )
    url = (
        f"{OPEN_BASE_URL}/open-apis/docx/v1/documents/{document_id}/blocks/"
        f"{document_id}/descendant?{query}"
    )
    response = http_json(
        url,
        method="POST",
        headers={"Authorization": f"Bearer {access_token}"},
        body=payload,
    )
    if response.get("code") != 0:
        raise RuntimeError(f"Failed to append entry: {response}")
    return response


def list_document_blocks(access_token: str, document_id: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page_token: str | None = None

    while True:
        params = {
            "page_size": 500,
            "document_revision_id": -1,
        }
        if page_token:
            params["page_token"] = page_token
        query = parse.urlencode(params)
        url = f"{OPEN_BASE_URL}/open-apis/docx/v1/documents/{document_id}/blocks?{query}"
        response = http_json(url, headers={"Authorization": f"Bearer {access_token}"})
        if response.get("code") != 0:
            raise RuntimeError(f"Failed to list document blocks: {response}")
        data = response.get("data", {})
        items.extend(data.get("items", []))
        page_token = data.get("page_token")
        if not page_token:
            break

    return items


def heading_level_from_block_type(block_type: Any) -> int | None:
    try:
        normalized = int(block_type)
    except (TypeError, ValueError):
        return None
    level = normalized - 2
    if MIN_HEADING_LEVEL <= level <= MAX_HEADING_LEVEL:
        return level
    return None


def extract_plain_text(elements: list[dict[str, Any]] | None) -> str:
    if not elements:
        return ""
    parts: list[str] = []
    for element in elements:
        if "text_run" in element:
            parts.append(element["text_run"].get("content", ""))
    return "".join(parts).strip()


def parse_visible_heading_segments(text: str, level: int) -> tuple[int, ...] | None:
    normalized = text.strip()
    if not normalized:
        return None

    if level == 1:
        match = VISIBLE_CHINESE_HEADING_PREFIX.match(normalized)
        if not match:
            return None
        return (parse_chinese_numeral(match.group("prefix")),)

    match = VISIBLE_NUMERIC_HEADING_PREFIX.match(normalized)
    if not match:
        return None
    return tuple(int(part) for part in match.group("prefix").split("."))


def extract_heading_tree(items: list[dict[str, Any]], document_id: str) -> list[dict[str, Any]]:
    del document_id

    roots: list[dict[str, Any]] = []
    stack: list[dict[str, Any]] = []

    for item in items:
        level = heading_level_from_block_type(item.get("block_type"))
        if level is None:
            continue
        text = extract_plain_text(item.get(f"heading{level}", {}).get("elements"))
        if not text:
            continue
        node = {
            "block_id": item.get("block_id"),
            "parent_id": item.get("parent_id"),
            "level": level,
            "text": text,
            "clean_text": strip_visible_heading_prefix(text),
            "numbering_segments": parse_visible_heading_segments(text, level),
            "children": [],
        }

        while stack and stack[-1]["level"] >= level:
            stack.pop()

        if stack:
            stack[-1]["children"].append(node)
        else:
            roots.append(node)

        stack.append(node)

    return roots


def resolve_root_heading_index(node: dict[str, Any], fallback_index: int) -> int:
    numbering_segments = node.get("numbering_segments") or ()
    if numbering_segments and len(numbering_segments) == 1:
        return int(numbering_segments[0])
    return fallback_index


def resolve_heading_index(node: dict[str, Any], fallback_index: int) -> int:
    numbering_segments = node.get("numbering_segments") or ()
    if numbering_segments:
        return int(numbering_segments[-1])
    return fallback_index


def infer_next_immediate_child_index(parent_node: dict[str, Any], child_level: int) -> int:
    parent_segments = tuple(parent_node.get("numbering_segments") or ())
    candidate_indices: list[int] = []
    fallback_count = 0

    for child in parent_node.get("children", []):
        if child.get("level") != child_level:
            continue
        fallback_count += 1
        numbering_segments = tuple(child.get("numbering_segments") or ())
        if (
            numbering_segments
            and len(numbering_segments) == len(parent_segments) + 1
            and numbering_segments[: len(parent_segments)] == parent_segments
        ):
            candidate_indices.append(int(numbering_segments[-1]))

    if candidate_indices:
        return max(candidate_indices) + 1
    return fallback_count + 1


def looks_like_stage_entry_title(text: str) -> bool:
    return bool(STAGE_TITLE_PREFIX.match(text.strip()))


def recommend_entry_placement(
    items: list[dict[str, Any]],
    document_id: str,
    entry_title: str,
) -> dict[str, Any]:
    heading_tree = extract_heading_tree(items, document_id)
    root_headings = [
        node for node in heading_tree if node.get("level") == 1 and node.get("parent_id") == document_id
    ]
    if not root_headings:
        return build_default_entry_placement(entry_title, chapter_index=1)

    latest_root = root_headings[-1]
    latest_root_index = resolve_root_heading_index(latest_root, fallback_index=len(root_headings))

    if not looks_like_stage_entry_title(latest_root["clean_text"]):
        level2_children = [child for child in latest_root.get("children", []) if child.get("level") == 2]
        if level2_children:
            latest_h2 = level2_children[-1]
            latest_h2_index = resolve_heading_index(latest_h2, fallback_index=len(level2_children))
            level3_children = [child for child in latest_h2.get("children", []) if child.get("level") == 3]
            if level3_children and not looks_like_stage_entry_title(latest_h2["clean_text"]):
                next_grandchild_index = infer_next_immediate_child_index(latest_h2, child_level=3)
                entry_segments = [latest_root_index, latest_h2_index, next_grandchild_index]
                return {
                    "mode": "continue_current_section",
                    "entry_level": 3,
                    "entry_segments": entry_segments,
                    "visible_entry_title": build_visible_title_from_segments(entry_title, entry_segments),
                    "anchor_heading": latest_h2["text"],
                    "flatten_sections": True,
                }

        next_child_index = infer_next_immediate_child_index(latest_root, child_level=2)
        entry_segments = [latest_root_index, next_child_index]
        return {
            "mode": "continue_current_chapter",
            "entry_level": 2,
            "entry_segments": entry_segments,
            "visible_entry_title": build_visible_title_from_segments(entry_title, entry_segments),
            "anchor_heading": latest_root["text"],
            "flatten_sections": False,
        }

    next_chapter_index = max(
        resolve_root_heading_index(node, fallback_index=index)
        for index, node in enumerate(root_headings, start=1)
    ) + 1
    placement = build_default_entry_placement(entry_title, chapter_index=next_chapter_index)
    placement["anchor_heading"] = latest_root["text"]
    return placement


def infer_next_chapter_index(items: list[dict[str, Any]], document_id: str) -> int:
    heading_tree = extract_heading_tree(items, document_id)
    chapter_indices: list[int] = []
    fallback_index = 0

    for node in heading_tree:
        if node["level"] != 1 or node.get("parent_id") != document_id:
            continue
        fallback_index += 1
        numbering_segments = node.get("numbering_segments") or ()
        chapter_indices.append(numbering_segments[0] if numbering_segments else fallback_index)

    if chapter_indices:
        return max(chapter_indices) + 1

    root_h1_count = sum(
        1
        for item in items
        if heading_level_from_block_type(item.get("block_type")) == 1 and item.get("parent_id") == document_id
    )
    return root_h1_count + 1 if root_h1_count else 1


def format_preview_heading_line(level: int, visible_heading: str) -> str:
    if level <= 6:
        return f"{'#' * level} {visible_heading}"
    indent = "  " * (level - 7)
    return f"{indent}- [H{level}] {visible_heading}"


def render_preview(
    document_title: str,
    entry_title: str,
    sections: list[dict[str, Any]],
    chapter_index: int = 1,
    last_sync_label: str | None = None,
    placement: dict[str, Any] | None = None,
) -> str:
    resolved_placement = placement or build_default_entry_placement(entry_title, chapter_index)
    visible_entry_title = resolved_placement.get("visible_entry_title") or build_visible_title_from_segments(
        entry_title,
        resolved_placement["entry_segments"],
    )
    lines = [
        f"目标文档：{document_title}",
        (
            f"参考区间：自本线程上次成功同步（{last_sync_label}）后至当前。"
            if last_sync_label
            else "参考区间：本线程暂无历史同步记录。"
        ),
        "编排策略：新建一级标题",
        f"拟写入标题：{visible_entry_title}",
        "",
    ]
    if resolved_placement.get("mode") == "continue_current_chapter" and resolved_placement.get("anchor_heading"):
        lines[2] = f"编排策略：续写当前一级标题《{resolved_placement['anchor_heading']}》"
    if resolved_placement.get("mode") == "continue_current_section" and resolved_placement.get("anchor_heading"):
        lines[2] = f"编排策略：续写当前二级标题《{resolved_placement['anchor_heading']}》，三级标题封顶"

    flatten_sections = bool(resolved_placement.get("flatten_sections")) or (
        resolved_placement.get("mode") == "continue_current_section"
    )

    if flatten_sections:
        lines.append(format_preview_heading_line(int(resolved_placement["entry_level"]), visible_entry_title))
        lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    for section in number_sections(
        sections,
        chapter_index=chapter_index,
        entry_level=int(resolved_placement["entry_level"]),
        entry_segments=resolved_placement["entry_segments"],
    ):
        lines.append(format_preview_heading_line(section["level"], section["visible_heading"]))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Draft and write Feishu progress updates")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name in ("preview", "write"):
        sub = subparsers.add_parser(name)
        sub.add_argument("--wiki-url")
        sub.add_argument("--project-name")
        sub.add_argument("--stage-title", required=True)
        sub.add_argument("--draft-json", required=True, help="Path to a JSON draft file")
        sub.add_argument("--projects-file", default=str(DEFAULT_PROJECTS_FILE))
        sub.add_argument("--config-file", default=str(DEFAULT_CONFIG_FILE))
        sub.add_argument("--sync-history-file", default=str(DEFAULT_SYNC_HISTORY_FILE))
        sub.add_argument("--thread-targets-file", default=str(DEFAULT_THREAD_TARGETS_FILE))
        sub.add_argument("--document-title", default="")
        if name == "write":
            sub.add_argument("--confirm", action="store_true")

    return parser


def load_credentials(config_file: str) -> dict[str, Any]:
    data = load_json(Path(config_file), {})
    if not data.get("app_id") or not data.get("app_secret"):
        raise RuntimeError("Config file must include app_id and app_secret")
    return data


def command_preview(args: argparse.Namespace) -> int:
    mappings = load_json(Path(args.projects_file), {}) if args.projects_file else {}
    thread_targets = load_json(Path(args.thread_targets_file), {}) if args.thread_targets_file else {}
    draft = load_json(Path(args.draft_json), {})
    history = load_json(Path(args.sync_history_file), {}) if args.sync_history_file else {}
    thread_id = get_current_thread_id()
    target = choose_target(
        args.project_name,
        args.wiki_url,
        mappings,
        thread_targets=thread_targets,
        thread_id=thread_id,
    )
    last_sync_label = build_last_sync_label(
        get_last_sync_record(history, thread_id=thread_id, wiki_node_token=target["wiki_node_token"])
    )
    sections = draft["sections"]
    entry_title = draft.get("entry_title") or build_entry_title(datetime.now(), args.stage_title)
    document_title = args.document_title or target.get("document_title") or f"wiki:{target['wiki_node_token']}"
    document_id = target.get("document_id")
    chapter_index = 1
    placement = build_default_entry_placement(entry_title, chapter_index)
    if args.config_file and Path(args.config_file).exists():
        credentials = load_credentials(args.config_file)
        access_token = get_tenant_access_token(credentials["app_id"], credentials["app_secret"])
        node = resolve_wiki_node(access_token, target["wiki_node_token"])
        items = list_document_blocks(access_token, node["obj_token"])
        chapter_index = infer_next_chapter_index(items, node["obj_token"])
        placement = recommend_entry_placement(items, node["obj_token"], entry_title)
        document_title = node["title"]
        document_id = node["obj_token"]
        if args.project_name and args.projects_file:
            mappings[args.project_name] = {
                "project_name": args.project_name,
                "wiki_node_token": target["wiki_node_token"],
                "document_title": node["title"],
                "document_id": node["obj_token"],
            }
            save_json(Path(args.projects_file), mappings)
    print(
        render_preview(
            document_title,
            entry_title,
            sections,
            chapter_index=chapter_index,
            last_sync_label=last_sync_label,
            placement=placement,
        )
    )
    if args.thread_targets_file:
        record_thread_target(
            thread_targets_path=Path(args.thread_targets_file),
            wiki_node_token=target["wiki_node_token"],
            document_title=document_title if not document_title.startswith("wiki:") else None,
            document_id=document_id,
            project_name=target.get("project_name") or args.project_name,
            thread_id=thread_id,
        )
    return 0


def command_write(args: argparse.Namespace) -> int:
    require_confirmation(args.confirm)
    mappings = load_json(Path(args.projects_file), {}) if args.projects_file else {}
    thread_targets = load_json(Path(args.thread_targets_file), {}) if args.thread_targets_file else {}
    draft = load_json(Path(args.draft_json), {})
    thread_id = get_current_thread_id()
    target = choose_target(
        args.project_name,
        args.wiki_url,
        mappings,
        thread_targets=thread_targets,
        thread_id=thread_id,
    )
    sections = draft["sections"]
    entry_title = draft.get("entry_title") or build_entry_title(datetime.now(), args.stage_title)

    credentials = load_credentials(args.config_file)
    access_token = get_tenant_access_token(credentials["app_id"], credentials["app_secret"])
    node = resolve_wiki_node(access_token, target["wiki_node_token"])
    items = list_document_blocks(access_token, node["obj_token"])
    chapter_index = infer_next_chapter_index(items, node["obj_token"])
    placement = recommend_entry_placement(items, node["obj_token"], entry_title)
    visible_entry_title = placement["visible_entry_title"]
    payload = render_entry_payload(
        entry_title,
        sections,
        chapter_index=chapter_index,
        placement=placement,
    )
    response = append_entry(access_token, node["obj_token"], payload)
    record_successful_sync(
        history_path=Path(args.sync_history_file),
        wiki_node_token=target["wiki_node_token"],
        document_id=node["obj_token"],
        document_title=node["title"],
        entry_title=visible_entry_title,
        synced_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        thread_id=thread_id,
    )
    if args.thread_targets_file:
        record_thread_target(
            thread_targets_path=Path(args.thread_targets_file),
            wiki_node_token=target["wiki_node_token"],
            document_title=node["title"],
            document_id=node["obj_token"],
            project_name=target.get("project_name") or args.project_name,
            thread_id=thread_id,
        )

    if args.project_name and args.projects_file:
        mappings[args.project_name] = {
            "project_name": args.project_name,
            "wiki_node_token": target["wiki_node_token"],
            "document_title": node["title"],
            "document_id": node["obj_token"],
        }
        save_json(Path(args.projects_file), mappings)

    print(
        json.dumps(
            {
                "document_title": node["title"],
                "entry_title": visible_entry_title,
                "response_code": response.get("code", 0),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        parser = build_parser()
        args = parser.parse_args(argv)
        if args.command == "preview":
            return command_preview(args)
        if args.command == "write":
            return command_write(args)
        raise RuntimeError(f"Unsupported command: {args.command}")
    except Exception as exc:  # pragma: no cover - exercised by CLI behavior tests
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
