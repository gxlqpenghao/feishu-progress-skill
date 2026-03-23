from __future__ import annotations

import importlib.util
import json
import os
from datetime import datetime
from pathlib import Path

import pytest


MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "skill-src"
    / "feishu-progress-writer"
    / "scripts"
    / "feishu_progress_writer.py"
)
EXPECTED_MODULE_PATH = MODULE_PATH


def load_module():
    spec = importlib.util.spec_from_file_location("feishu_progress_writer", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load feishu_progress_writer module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_module_path_is_resolved_from_repository_layout():
    assert MODULE_PATH == EXPECTED_MODULE_PATH


def test_parse_wiki_node_token_from_url():
    mod = load_module()

    token = mod.parse_wiki_node_token(
        "https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh"
    )

    assert token == "OWDpwA89FimPSokC800c61VenMh"


def test_parse_wiki_node_token_rejects_non_wiki_url():
    mod = load_module()

    with pytest.raises(ValueError, match="wiki"):
        mod.parse_wiki_node_token(
            "https://foix66zekl.feishu.cn/docx/OWDpwA89FimPSokC800c61VenMh"
        )


def test_build_entry_title_uses_datetime_prefix():
    mod = load_module()

    title = mod.build_entry_title(
        datetime(2026, 3, 23, 9, 5),
        "初版 Feishu 写入链路打通",
    )

    assert title == "2026-03-23 09:05 初版 Feishu 写入链路打通"


def test_build_visible_entry_title_uses_chinese_chapter_prefix():
    mod = load_module()

    title = mod.build_visible_entry_title(
        "2026-03-23 09:05 初版 Feishu 写入链路打通",
        chapter_index=2,
    )

    assert title == "二 2026-03-23 09:05 初版 Feishu 写入链路打通"


def test_get_current_thread_id_reads_codex_env_var(monkeypatch):
    mod = load_module()

    monkeypatch.setenv("CODEX_THREAD_ID", "thread-123")

    assert mod.get_current_thread_id() == "thread-123"


def test_choose_target_prefers_explicit_wiki_url_over_saved_mapping():
    mod = load_module()

    target = mod.choose_target(
        project_name="云文档进度写入",
        wiki_url="https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh",
        mappings={
            "云文档进度写入": {
                "project_name": "云文档进度写入",
                "wiki_node_token": "OLDTOKEN",
                "document_title": "旧文档",
            }
        },
    )

    assert target["wiki_node_token"] == "OWDpwA89FimPSokC800c61VenMh"
    assert target["source"] == "explicit"


def test_choose_target_falls_back_to_current_thread_target():
    mod = load_module()

    target = mod.choose_target(
        project_name=None,
        wiki_url=None,
        mappings={},
        thread_targets={
            "thread-123": {
                "thread_id": "thread-123",
                "wiki_node_token": "THREADTOKEN",
                "document_title": "线程目标文档",
            }
        },
        thread_id="thread-123",
    )

    assert target["wiki_node_token"] == "THREADTOKEN"
    assert target["document_title"] == "线程目标文档"
    assert target["source"] == "thread"


def test_render_entry_payload_uses_user_numbering_style_for_headings():
    mod = load_module()

    payload = mod.render_entry_payload(
        entry_title="2026-03-23 09:05 初版 Feishu 写入链路打通",
        sections=[
            {"heading": "本次目标", "blocks": [{"type": "bullets", "items": ["完成 wiki 解析"]}]},
            {
                "heading": "完成内容",
                "level": 3,
                "blocks": [{"type": "paragraph", "text": "实现了基础链路"}],
            },
        ],
        chapter_index=1,
    )

    descendants = payload["descendants"]
    assert payload["children_id"] == [
        "entry_root",
        "section_1",
        "section_1_body_1_1",
        "section_2",
        "section_2_body_1",
    ]
    assert descendants[0]["block_type"] == 3
    assert descendants[0]["children"] == []
    assert descendants[0]["heading1"]["elements"][0]["text_run"]["content"] == (
        "一 2026-03-23 09:05 初版 Feishu 写入链路打通"
    )
    assert descendants[1]["block_type"] == 4
    assert descendants[1]["heading2"]["elements"][0]["text_run"]["content"] == "1.1 本次目标"
    assert descendants[1]["children"] == []
    assert descendants[2]["block_type"] == 12
    assert descendants[3]["block_type"] == 5
    assert descendants[3]["heading3"]["elements"][0]["text_run"]["content"] == "1.1.1 完成内容"
    assert descendants[3]["children"] == []
    assert descendants[4]["block_type"] == 2
    assert not any(block["block_type"] == 13 for block in descendants[1:])


def test_render_preview_shows_chapter_style_headings():
    mod = load_module()

    preview = mod.render_preview(
        document_title="云文档开发进度写入Codex skills测试文档",
        entry_title="2026-03-23 14:07 Feishu skill 标题层级预览验证",
        sections=[
            {"heading": "本次目标", "blocks": [{"type": "paragraph", "text": "验证显式编号标题"}]},
            {
                "heading": "完成内容",
                "level": 3,
                "blocks": [{"type": "paragraph", "text": "预览中应显示 1.1.1 完成内容"}],
            },
        ],
        chapter_index=1,
    )

    assert "拟写入标题：一 2026-03-23 14:07 Feishu skill 标题层级预览验证" in preview
    assert "参考区间：本线程暂无历史同步记录。" in preview
    assert "## 1.1 本次目标" in preview
    assert "### 1.1.1 完成内容" in preview
    assert "验证显式编号标题" not in preview
    assert "预览中应显示 1.1.1 完成内容" not in preview


def test_render_preview_can_show_last_sync_window_hint():
    mod = load_module()

    preview = mod.render_preview(
        document_title="云文档开发进度写入Codex skills测试文档",
        entry_title="2026-03-23 18:50 新一轮进度同步",
        sections=[
            {"heading": "本次目标", "blocks": [{"type": "paragraph", "text": "should be hidden"}]},
        ],
        chapter_index=3,
        last_sync_label="2026-03-23 18:30",
    )

    assert "参考区间：自本线程上次成功同步（2026-03-23 18:30）后至当前。" in preview
    assert "should be hidden" not in preview


def test_render_preview_supports_deeper_heading_levels():
    mod = load_module()

    preview = mod.render_preview(
        document_title="云文档开发进度写入Codex skills测试文档",
        entry_title="2026-03-23 19:15 完整标题树预览测试",
        sections=[
            {
                "heading": "本次目标",
                "blocks": [{"type": "paragraph", "text": "should stay hidden"}],
            },
            {
                "heading": "接口适配",
                "level": 3,
                "blocks": [{"type": "paragraph", "text": "should stay hidden"}],
            },
            {
                "heading": "鉴权细节",
                "level": 4,
                "blocks": [{"type": "paragraph", "text": "should stay hidden"}],
            },
        ],
        chapter_index=3,
    )

    assert "## 3.1 本次目标" in preview
    assert "### 3.1.1 接口适配" in preview
    assert "#### 3.1.1.1 鉴权细节" in preview
    assert "should stay hidden" not in preview


def test_number_sections_rejects_h3_without_preceding_h2():
    mod = load_module()

    with pytest.raises(ValueError, match="preceding H2"):
        mod.number_sections(
            [
                {
                    "heading": "错误的 H3",
                    "level": 3,
                    "blocks": [{"type": "paragraph", "text": "should fail"}],
                }
            ],
            chapter_index=1,
        )


def test_number_sections_supports_deeper_heading_levels():
    mod = load_module()

    sections = mod.number_sections(
        [
            {
                "heading": "总体目标",
                "blocks": [{"type": "paragraph", "text": "overview"}],
            },
            {
                "heading": "接口适配",
                "level": 3,
                "blocks": [{"type": "paragraph", "text": "api"}],
            },
            {
                "heading": "鉴权细节",
                "level": 4,
                "blocks": [{"type": "paragraph", "text": "auth"}],
            },
            {
                "heading": "回写约束",
                "level": 3,
                "blocks": [{"type": "paragraph", "text": "write-back"}],
            },
        ],
        chapter_index=2,
    )

    assert [section["visible_heading"] for section in sections] == [
        "2.1 总体目标",
        "2.1.1 接口适配",
        "2.1.1.1 鉴权细节",
        "2.1.2 回写约束",
    ]


def test_render_entry_payload_can_include_standard_table_blocks():
    mod = load_module()

    payload = mod.render_entry_payload(
        entry_title="2026-03-23 09:05 表格测试",
        sections=[
            {
                "heading": "涉及文件/模块",
                "blocks": [
                    {
                        "type": "table",
                        "rows": [
                            ["模块", "状态"],
                            ["CLI", "完成"],
                            ["Skill", "进行中"],
                        ],
                        "header_row": True,
                    }
                ],
            }
        ],
        chapter_index=2,
    )

    descendants = payload["descendants"]
    assert descendants[0]["heading1"]["elements"][0]["text_run"]["content"] == "二 2026-03-23 09:05 表格测试"
    assert descendants[1]["heading2"]["elements"][0]["text_run"]["content"] == "2.1 涉及文件/模块"
    assert any(block["block_type"] == 31 for block in descendants)
    assert any(block["block_type"] == 32 for block in descendants)


def test_render_entry_payload_can_continue_current_chapter():
    mod = load_module()

    payload = mod.render_entry_payload(
        entry_title="2026-03-23 20:00 续写当前章节测试",
        sections=[
            {
                "heading": "本次目标",
                "blocks": [{"type": "paragraph", "text": "goal"}],
            },
            {
                "heading": "接口适配",
                "level": 3,
                "blocks": [{"type": "paragraph", "text": "api"}],
            },
        ],
        placement={
            "mode": "continue_current_chapter",
            "entry_level": 2,
            "entry_segments": [1, 3],
        },
    )

    descendants = payload["descendants"]
    assert descendants[0]["block_type"] == 4
    assert descendants[0]["heading2"]["elements"][0]["text_run"]["content"] == (
        "1.3 2026-03-23 20:00 续写当前章节测试"
    )
    assert descendants[1]["block_type"] == 5
    assert descendants[1]["heading3"]["elements"][0]["text_run"]["content"] == "1.3.1 本次目标"
    assert descendants[3]["block_type"] == 6
    assert descendants[3]["heading4"]["elements"][0]["text_run"]["content"] == "1.3.1.1 接口适配"
    assert payload["children_id"][0] == "entry_root"


def test_render_entry_payload_caps_at_h3_and_flattens_sections():
    mod = load_module()

    payload = mod.render_entry_payload(
        entry_title="2026-03-23 20:40 续写当前二级标题测试",
        sections=[
            {
                "heading": "本次目标",
                "blocks": [{"type": "paragraph", "text": "目标说明"}],
            },
            {
                "heading": "完成内容",
                "blocks": [{"type": "bullets", "items": ["完成 A", "完成 B"]}],
            },
            {
                "heading": "接口适配",
                "level": 3,
                "blocks": [{"type": "paragraph", "text": "适配说明"}],
            },
        ],
        placement={
            "mode": "continue_current_section",
            "entry_level": 3,
            "entry_segments": [1, 2, 3],
        },
    )

    descendants = payload["descendants"]
    assert descendants[0]["block_type"] == 5
    assert descendants[0]["heading3"]["elements"][0]["text_run"]["content"] == (
        "1.2.3 2026-03-23 20:40 续写当前二级标题测试"
    )
    assert not any(block["block_type"] in (6, 7, 8, 9, 10, 11) for block in descendants[1:])
    assert descendants[1]["block_type"] == 2
    assert descendants[1]["text"]["elements"][0]["text_run"]["content"] == "本次目标：目标说明"
    assert descendants[2]["block_type"] == 2
    assert descendants[2]["text"]["elements"][0]["text_run"]["content"] == "完成内容"
    assert descendants[3]["block_type"] == 12
    assert descendants[4]["block_type"] == 12
    assert descendants[5]["block_type"] == 2
    assert descendants[5]["text"]["elements"][0]["text_run"]["content"] == "接口适配：适配说明"


def test_extract_heading_tree_includes_all_existing_heading_levels():
    mod = load_module()

    tree = mod.extract_heading_tree(
        [
            {
                "block_id": "h1-a",
                "block_type": 3,
                "parent_id": "doc1",
                "heading1": {"elements": [{"text_run": {"content": "一 第一章"}}]},
            },
            {
                "block_id": "h2-a",
                "block_type": 4,
                "parent_id": "doc1",
                "heading2": {"elements": [{"text_run": {"content": "1.1 总览"}}]},
            },
            {
                "block_id": "h3-a",
                "block_type": 5,
                "parent_id": "doc1",
                "heading3": {"elements": [{"text_run": {"content": "1.1.1 范围"}}]},
            },
            {
                "block_id": "h4-a",
                "block_type": 6,
                "parent_id": "doc1",
                "heading4": {"elements": [{"text_run": {"content": "1.1.1.1 子项"}}]},
            },
            {
                "block_id": "h1-b",
                "block_type": 3,
                "parent_id": "doc1",
                "heading1": {"elements": [{"text_run": {"content": "二 第二章"}}]},
            },
            {
                "block_id": "h2-b",
                "block_type": 4,
                "parent_id": "doc1",
                "heading2": {"elements": [{"text_run": {"content": "2.1 模块"}}]},
            },
            {
                "block_id": "h3-b",
                "block_type": 5,
                "parent_id": "doc1",
                "heading3": {"elements": [{"text_run": {"content": "2.1.1 子模块"}}]},
            },
            {
                "block_id": "h4-b",
                "block_type": 6,
                "parent_id": "doc1",
                "heading4": {"elements": [{"text_run": {"content": "2.1.1.1 细项"}}]},
            },
            {
                "block_id": "h5-b",
                "block_type": 7,
                "parent_id": "doc1",
                "heading5": {"elements": [{"text_run": {"content": "2.1.1.1.1 限制"}}]},
            },
            {
                "block_id": "h6-b",
                "block_type": 8,
                "parent_id": "doc1",
                "heading6": {"elements": [{"text_run": {"content": "2.1.1.1.1.1 说明"}}]},
            },
            {
                "block_id": "text-1",
                "block_type": 2,
                "parent_id": "doc1",
                "text": {"elements": [{"text_run": {"content": "正文应被忽略"}}]},
            },
        ],
        document_id="doc1",
    )

    assert [node["text"] for node in tree] == ["一 第一章", "二 第二章"]
    assert tree[0]["children"][0]["children"][0]["children"][0]["text"] == "1.1.1.1 子项"
    assert tree[1]["children"][0]["children"][0]["children"][0]["children"][0]["children"][0]["level"] == 6
    assert tree[1]["children"][0]["children"][0]["children"][0]["children"][0]["children"][0]["clean_text"] == "说明"


def test_recommend_entry_placement_starts_new_h1_after_timestamped_h1():
    mod = load_module()

    items = [
        {
            "block_id": "h1-a",
            "block_type": 3,
            "parent_id": "doc1",
            "heading1": {"elements": [{"text_run": {"content": "一 第一章"}}]},
        },
        {
            "block_id": "h1-b",
            "block_type": 3,
            "parent_id": "doc1",
            "heading1": {"elements": [{"text_run": {"content": "二 2026-03-23 18:30 显式标题编号真实写入测试"}}]},
        },
        {
            "block_id": "h2-b",
            "block_type": 4,
            "parent_id": "doc1",
            "heading2": {"elements": [{"text_run": {"content": "2.1 本次目标"}}]},
        },
    ]

    placement = mod.recommend_entry_placement(
        items=items,
        document_id="doc1",
        entry_title="2026-03-23 20:30 下一阶段",
    )

    assert placement["mode"] == "new_chapter"
    assert placement["entry_level"] == 1
    assert placement["entry_segments"] == [3]
    assert placement["visible_entry_title"] == "三 2026-03-23 20:30 下一阶段"


def test_recommend_entry_placement_can_continue_latest_generic_h1():
    mod = load_module()

    items = [
        {
            "block_id": "h1-a",
            "block_type": 3,
            "parent_id": "doc1",
            "heading1": {"elements": [{"text_run": {"content": "一 第一章 项目初始化"}}]},
        },
        {
            "block_id": "h2-a1",
            "block_type": 4,
            "parent_id": "doc1",
            "heading2": {"elements": [{"text_run": {"content": "1.1 环境准备"}}]},
        },
        {
            "block_id": "h2-a2",
            "block_type": 4,
            "parent_id": "doc1",
            "heading2": {"elements": [{"text_run": {"content": "1.2 接口打通"}}]},
        },
    ]

    placement = mod.recommend_entry_placement(
        items=items,
        document_id="doc1",
        entry_title="2026-03-23 20:30 当前阶段增量",
    )

    assert placement["mode"] == "continue_current_chapter"
    assert placement["entry_level"] == 2
    assert placement["entry_segments"] == [1, 3]
    assert placement["visible_entry_title"] == "1.3 2026-03-23 20:30 当前阶段增量"
    assert placement["anchor_heading"] == "一 第一章 项目初始化"


def test_recommend_entry_placement_can_continue_latest_generic_h2():
    mod = load_module()

    items = [
        {
            "block_id": "h1-a",
            "block_type": 3,
            "parent_id": "doc1",
            "heading1": {"elements": [{"text_run": {"content": "一 第一章 项目初始化"}}]},
        },
        {
            "block_id": "h2-a1",
            "block_type": 4,
            "parent_id": "doc1",
            "heading2": {"elements": [{"text_run": {"content": "1.1 环境准备"}}]},
        },
        {
            "block_id": "h2-a2",
            "block_type": 4,
            "parent_id": "doc1",
            "heading2": {"elements": [{"text_run": {"content": "1.2 接口打通"}}]},
        },
        {
            "block_id": "h3-a2-1",
            "block_type": 5,
            "parent_id": "doc1",
            "heading3": {"elements": [{"text_run": {"content": "1.2.1 SDK 对接"}}]},
        },
        {
            "block_id": "h3-a2-2",
            "block_type": 5,
            "parent_id": "doc1",
            "heading3": {"elements": [{"text_run": {"content": "1.2.2 鉴权联调"}}]},
        },
    ]

    placement = mod.recommend_entry_placement(
        items=items,
        document_id="doc1",
        entry_title="2026-03-23 20:40 当前二级章节增量",
    )

    assert placement["mode"] == "continue_current_section"
    assert placement["entry_level"] == 3
    assert placement["entry_segments"] == [1, 2, 3]
    assert placement["visible_entry_title"] == "1.2.3 2026-03-23 20:40 当前二级章节增量"
    assert placement["anchor_heading"] == "1.2 接口打通"


def test_infer_next_chapter_index_counts_root_h1_blocks():
    mod = load_module()

    next_index = mod.infer_next_chapter_index(
        [
            {"block_type": 3, "parent_id": "doc1"},
            {"block_type": 3, "parent_id": "doc1"},
            {"block_type": 4, "parent_id": "doc1"},
            {"block_type": 3, "parent_id": "other-doc"},
        ],
        document_id="doc1",
    )

    assert next_index == 3


def test_get_last_sync_record_matches_thread_and_wiki():
    mod = load_module()

    record = mod.get_last_sync_record(
        {
            "thread-123::wiki-1": {
                "thread_id": "thread-123",
                "wiki_node_token": "wiki-1",
                "synced_at": "2026-03-23T18:30:00+08:00",
                "entry_title": "二 2026-03-23 18:30 显式标题编号真实写入测试",
            }
        },
        thread_id="thread-123",
        wiki_node_token="wiki-1",
    )

    assert record["synced_at"] == "2026-03-23T18:30:00+08:00"


def test_record_successful_sync_persists_thread_and_document_metadata(tmp_path, monkeypatch):
    mod = load_module()

    history_path = tmp_path / "sync_history.json"
    monkeypatch.setenv("CODEX_THREAD_ID", "thread-123")

    mod.record_successful_sync(
        history_path=history_path,
        wiki_node_token="wiki-1",
        document_id="doc-1",
        document_title="测试文档",
        entry_title="二 2026-03-23 18:30 显式标题编号真实写入测试",
        synced_at="2026-03-23T18:30:00+08:00",
    )

    data = json.loads(history_path.read_text(encoding="utf-8"))
    assert data["thread-123::wiki-1"]["document_id"] == "doc-1"
    assert data["thread-123::wiki-1"]["document_title"] == "测试文档"
    assert data["thread-123::wiki-1"]["entry_title"] == "二 2026-03-23 18:30 显式标题编号真实写入测试"


def test_record_thread_target_persists_current_thread_target(tmp_path, monkeypatch):
    mod = load_module()

    thread_targets_path = tmp_path / "thread_targets.json"
    monkeypatch.setenv("CODEX_THREAD_ID", "thread-123")

    mod.record_thread_target(
        thread_targets_path=thread_targets_path,
        wiki_node_token="wiki-1",
        document_title="测试文档",
        document_id="doc-1",
        project_name="云文档开发进度写入",
    )

    data = json.loads(thread_targets_path.read_text(encoding="utf-8"))
    assert data["thread-123"]["wiki_node_token"] == "wiki-1"
    assert data["thread-123"]["document_title"] == "测试文档"
    assert data["thread-123"]["document_id"] == "doc-1"
    assert data["thread-123"]["project_name"] == "云文档开发进度写入"


def test_preview_command_uses_recommended_continue_mode_when_online(
    tmp_path, capsys, monkeypatch
):
    mod = load_module()

    draft_path = tmp_path / "draft.json"
    draft_path.write_text(
        json.dumps(
            {
                "entry_title": "2026-03-23 20:30 当前阶段增量",
                "sections": [
                    {
                        "heading": "本次目标",
                        "blocks": [{"type": "paragraph", "text": "不会出现在预览正文中"}],
                    },
                    {
                        "heading": "接口适配",
                        "level": 3,
                        "blocks": [{"type": "paragraph", "text": "不会出现在预览正文中"}],
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    config_path = tmp_path / "config.json"
    config_path.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(mod, "load_credentials", lambda _: {"app_id": "x", "app_secret": "y"})
    monkeypatch.setattr(mod, "get_tenant_access_token", lambda *_: "token")
    monkeypatch.setattr(
        mod,
        "resolve_wiki_node",
        lambda *_: {"obj_token": "doc1", "title": "测试文档"},
    )
    monkeypatch.setattr(
        mod,
        "list_document_blocks",
        lambda *_: [
            {
                "block_id": "h1-a",
                "block_type": 3,
                "parent_id": "doc1",
                "heading1": {"elements": [{"text_run": {"content": "一 第一章 项目初始化"}}]},
            },
            {
                "block_id": "h2-a1",
                "block_type": 4,
                "parent_id": "doc1",
                "heading2": {"elements": [{"text_run": {"content": "1.1 环境准备"}}]},
            },
            {
                "block_id": "h2-a2",
                "block_type": 4,
                "parent_id": "doc1",
                "heading2": {"elements": [{"text_run": {"content": "1.2 接口打通"}}]},
            },
        ],
    )

    rc = mod.main(
        [
            "preview",
            "--wiki-url",
            "https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh",
            "--stage-title",
            "当前阶段增量",
            "--draft-json",
            str(draft_path),
            "--config-file",
            str(config_path),
            "--projects-file",
            str(tmp_path / "projects.json"),
            "--sync-history-file",
            str(tmp_path / "sync_history.json"),
        ]
    )

    out = capsys.readouterr().out
    assert rc == 0
    assert "拟写入标题：1.3 2026-03-23 20:30 当前阶段增量" in out
    assert "### 1.3.1 本次目标" in out
    assert "#### 1.3.1.1 接口适配" in out
    assert "不会出现在预览正文中" not in out


def test_preview_command_uses_recommended_h3_cap_mode_when_online(
    tmp_path, capsys, monkeypatch
):
    mod = load_module()

    draft_path = tmp_path / "draft.json"
    draft_path.write_text(
        json.dumps(
            {
                "entry_title": "2026-03-23 20:40 当前二级章节增量",
                "sections": [
                    {
                        "heading": "本次目标",
                        "blocks": [{"type": "paragraph", "text": "不会出现在预览正文中"}],
                    },
                    {
                        "heading": "完成内容",
                        "blocks": [{"type": "bullets", "items": ["不会出现在预览正文中"]}],
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    config_path = tmp_path / "config.json"
    config_path.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(mod, "load_credentials", lambda _: {"app_id": "x", "app_secret": "y"})
    monkeypatch.setattr(mod, "get_tenant_access_token", lambda *_: "token")
    monkeypatch.setattr(
        mod,
        "resolve_wiki_node",
        lambda *_: {"obj_token": "doc1", "title": "测试文档"},
    )
    monkeypatch.setattr(
        mod,
        "list_document_blocks",
        lambda *_: [
            {
                "block_id": "h1-a",
                "block_type": 3,
                "parent_id": "doc1",
                "heading1": {"elements": [{"text_run": {"content": "一 第一章 项目初始化"}}]},
            },
            {
                "block_id": "h2-a1",
                "block_type": 4,
                "parent_id": "doc1",
                "heading2": {"elements": [{"text_run": {"content": "1.1 环境准备"}}]},
            },
            {
                "block_id": "h2-a2",
                "block_type": 4,
                "parent_id": "doc1",
                "heading2": {"elements": [{"text_run": {"content": "1.2 接口打通"}}]},
            },
            {
                "block_id": "h3-a2-1",
                "block_type": 5,
                "parent_id": "doc1",
                "heading3": {"elements": [{"text_run": {"content": "1.2.1 SDK 对接"}}]},
            },
            {
                "block_id": "h3-a2-2",
                "block_type": 5,
                "parent_id": "doc1",
                "heading3": {"elements": [{"text_run": {"content": "1.2.2 鉴权联调"}}]},
            },
        ],
    )

    rc = mod.main(
        [
            "preview",
            "--wiki-url",
            "https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh",
            "--stage-title",
            "当前二级章节增量",
            "--draft-json",
            str(draft_path),
            "--config-file",
            str(config_path),
            "--projects-file",
            str(tmp_path / "projects.json"),
            "--sync-history-file",
            str(tmp_path / "sync_history.json"),
        ]
    )

    out = capsys.readouterr().out
    assert rc == 0
    assert "编排策略：续写当前二级标题《1.2 接口打通》，三级标题封顶" in out
    assert "拟写入标题：1.2.3 2026-03-23 20:40 当前二级章节增量" in out
    assert "### 1.2.3 2026-03-23 20:40 当前二级章节增量" in out
    assert "####" not in out
    assert "不会出现在预览正文中" not in out


def test_preview_command_reports_last_sync_window_when_history_exists(tmp_path, capsys, monkeypatch):
    mod = load_module()

    monkeypatch.setenv("CODEX_THREAD_ID", "thread-123")
    draft_path = tmp_path / "draft.json"
    draft_path.write_text(
        json.dumps(
            {
                "entry_title": "2026-03-23 19:00 相对区间测试",
                "sections": [
                    {
                        "heading": "本次目标",
                        "blocks": [{"type": "paragraph", "text": "不会出现在预览正文中"}],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    history_path = tmp_path / "sync_history.json"
    history_path.write_text(
        json.dumps(
            {
                "thread-123::OWDpwA89FimPSokC800c61VenMh": {
                    "thread_id": "thread-123",
                    "wiki_node_token": "OWDpwA89FimPSokC800c61VenMh",
                    "synced_at": "2026-03-23T18:30:00+08:00",
                    "entry_title": "二 2026-03-23 18:30 显式标题编号真实写入测试",
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    rc = mod.main(
        [
            "preview",
            "--wiki-url",
            "https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh",
            "--stage-title",
            "相对区间测试",
            "--draft-json",
            str(draft_path),
            "--config-file",
            str(tmp_path / "missing.json"),
            "--projects-file",
            str(tmp_path / "projects.json"),
            "--sync-history-file",
            str(history_path),
        ]
    )

    out = capsys.readouterr().out
    assert rc == 0
    assert "参考区间：自本线程上次成功同步（2026-03-23 18:30）后至当前。" in out
    assert "不会出现在预览正文中" not in out


def test_preview_command_reuses_thread_target_after_first_explicit_wiki_url(
    tmp_path, capsys, monkeypatch
):
    mod = load_module()

    monkeypatch.setenv("CODEX_THREAD_ID", "thread-123")
    draft_path = tmp_path / "draft.json"
    draft_path.write_text(
        json.dumps(
            {
                "entry_title": "2026-03-24 09:00 线程目标复用测试",
                "sections": [
                    {
                        "heading": "本次目标",
                        "blocks": [{"type": "paragraph", "text": "不会出现在预览正文中"}],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    thread_targets_path = tmp_path / "thread_targets.json"

    rc_first = mod.main(
        [
            "preview",
            "--wiki-url",
            "https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh",
            "--stage-title",
            "线程目标复用测试",
            "--draft-json",
            str(draft_path),
            "--config-file",
            str(tmp_path / "missing.json"),
            "--projects-file",
            str(tmp_path / "projects.json"),
            "--sync-history-file",
            str(tmp_path / "sync_history.json"),
            "--thread-targets-file",
            str(thread_targets_path),
        ]
    )

    first_out = capsys.readouterr().out
    assert rc_first == 0
    assert "拟写入标题：" in first_out
    first_targets = json.loads(thread_targets_path.read_text(encoding="utf-8"))
    assert first_targets["thread-123"]["wiki_node_token"] == "OWDpwA89FimPSokC800c61VenMh"

    rc_second = mod.main(
        [
            "preview",
            "--stage-title",
            "线程目标复用测试",
            "--draft-json",
            str(draft_path),
            "--config-file",
            str(tmp_path / "missing.json"),
            "--projects-file",
            str(tmp_path / "projects.json"),
            "--sync-history-file",
            str(tmp_path / "sync_history.json"),
            "--thread-targets-file",
            str(thread_targets_path),
        ]
    )

    second_out = capsys.readouterr().out
    assert rc_second == 0
    assert "目标文档：wiki:OWDpwA89FimPSokC800c61VenMh" in second_out
    assert "不会出现在预览正文中" not in second_out


def test_require_confirmation_rejects_unconfirmed_write():
    mod = load_module()

    with pytest.raises(PermissionError, match="confirm"):
        mod.require_confirmation(False)


def test_preview_command_works_without_existing_config_file(tmp_path, capsys):
    mod = load_module()

    draft_path = tmp_path / "draft.json"
    draft_path.write_text(
        json.dumps(
            {
                "sections": [
                    {
                        "heading": "本次目标",
                        "blocks": [{"type": "paragraph", "text": "先做离线预览"}],
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    rc = mod.main(
        [
            "preview",
            "--wiki-url",
            "https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh",
            "--stage-title",
            "离线预览测试",
            "--draft-json",
            str(draft_path),
            "--config-file",
            str(tmp_path / "missing.json"),
            "--projects-file",
            str(tmp_path / "projects.json"),
        ]
    )

    out = capsys.readouterr().out
    assert rc == 0
    assert "拟写入标题：" in out


def test_main_reports_clean_error_for_unconfirmed_write(tmp_path, capsys):
    mod = load_module()

    draft_path = tmp_path / "draft.json"
    draft_path.write_text(
        json.dumps(
            {
                "sections": [
                    {
                        "heading": "本次目标",
                        "blocks": [{"type": "paragraph", "text": "验证确认保护"}],
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    rc = mod.main(
        [
            "write",
            "--wiki-url",
            "https://foix66zekl.feishu.cn/wiki/OWDpwA89FimPSokC800c61VenMh",
            "--stage-title",
            "确认保护测试",
            "--draft-json",
            str(draft_path),
            "--config-file",
            str(tmp_path / "missing.json"),
            "--projects-file",
            str(tmp_path / "projects.json"),
        ]
    )

    err = capsys.readouterr().err
    assert rc == 1
    assert "Explicit confirm flag is required before write" in err
