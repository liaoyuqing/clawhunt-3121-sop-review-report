# -*- coding: utf-8 -*-
"""AC1：Markdown 与 .docx 章节一致且均为 9 章；AC2：模板每个数据字段都标注来源。"""

import re
from pathlib import Path

import report_check as rc

ROOT = Path(__file__).resolve().parents[1]


def test_template_headings_are_nine_and_identical():
    md_titles = [title for title, _body in rc.md_sections(ROOT / "template.md")]
    docx_titles = rc.docx_headings(ROOT / "template.docx")
    assert len(md_titles) == 9, "模板 Markdown 章节数为 %d" % len(md_titles)
    assert md_titles == rc.EXPECTED_TITLES
    assert docx_titles == md_titles, "模板 .docx 与 Markdown 章节不一致"


def test_example_headings_are_nine_and_identical():
    md_titles = [title for title, _body in rc.md_sections(ROOT / "example-report.md")]
    docx_titles = rc.docx_headings(ROOT / "example-report.docx")
    assert len(md_titles) == 9
    assert md_titles == rc.EXPECTED_TITLES
    assert docx_titles == md_titles, "示例报告 .docx 与 Markdown 章节不一致"


def test_section_bodies_and_table_counts_match():
    md_sections = rc.md_sections(ROOT / "template.md")
    docx_sections = rc.docx_sections(ROOT / "template.docx")
    assert len(docx_sections) == len(md_sections) == 9
    for (title, body), section in zip(md_sections, docx_sections):
        assert title == section["title"]
        assert len("\n".join(body).strip()) > 200, "%s 的 Markdown 正文过短" % title
        assert section["chars"] > 300, "%s 的 .docx 正文过短" % title
        assert len(rc.md_tables(body)) == len(section["tables"]), "%s 的表格数量两版不一致" % title


def test_every_template_field_row_has_source_in_markdown():
    rows = []
    for title, body in rc.md_sections(ROOT / "template.md"):
        for header, table_rows in rc.md_tables(body):
            index = rc.source_column_index(header)
            if index is None:
                continue
            assert table_rows, "%s 的来源表没有数据行" % title
            for row in table_rows:
                rows.append((title, row[index]))
    assert len(rows) >= 55, "带来源列的字段行只有 %d 条" % len(rows)
    for title, value in rows:
        assert value and value != "—", "%s 存在空的来源单元格" % title
        assert rc.SOURCE_PATTERN.match(value), "%s 的来源不具体：%r" % (title, value)


def test_every_template_field_row_has_source_in_docx():
    rows = []
    for section in rc.docx_sections(ROOT / "template.docx"):
        for table in section["tables"]:
            header, body = table[0], table[1:]
            index = rc.source_column_index(header)
            if index is None:
                continue
            for row in body:
                rows.append((section["title"], row[index]))
    assert len(rows) >= 55
    for title, value in rows:
        assert rc.SOURCE_PATTERN.match(value), "%s 的来源不具体：%r" % (title, value)


def test_source_column_never_uses_vague_words():
    vague = re.compile(r"系统里|后台看|自己查|大概|若干")
    for _title, body in rc.md_sections(ROOT / "template.md"):
        for header, table_rows in rc.md_tables(body):
            index = rc.source_column_index(header)
            if index is None:
                continue
            for row in table_rows:
                assert not vague.search(row[index]), "来源描述含糊：%r" % row[index]
