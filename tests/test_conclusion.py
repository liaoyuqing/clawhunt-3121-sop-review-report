# -*- coding: utf-8 -*-
"""AC4：结论限定四选一，并附判断依据的填写说明。"""

import re
from pathlib import Path

import pytest

import report_check as rc
import rules

ROOT = Path(__file__).resolve().parents[1]


def _section(name, title):
    return dict(rc.md_sections(ROOT / name))[title]


def _md_conclusion():
    body = _section("example-report.md", "9. 结论")
    for line in rc.narrative_lines(body):
        value = rc.conclusion_line(line)
        if value:
            return value
    raise AssertionError("示例报告缺少结论行")


def _docx_conclusion():
    for section in rc.docx_sections(ROOT / "example-report.docx"):
        if section["title"] != "9. 结论":
            continue
        for text in section["paragraphs"]:
            value = rc.conclusion_line(text)
            if value:
                return value
    raise AssertionError("示例报告 .docx 缺少结论行")


def _number(text):
    return float(text.replace("%", "").replace("pp", "").replace("+", "").strip())


def _metrics():
    metrics = rc.metric_map(ROOT / "example-report.md")
    recent_total = None
    for _title, body in rc.md_sections(ROOT / "example-report.md"):
        for _header, rows in rc.md_tables(body):
            for row in rows:
                if len(row) > 2 and row[1] == "近 3 期实例总数":
                    recent_total = int(re.findall(r"\d+", row[2])[0])
    assert recent_total is not None, "示例报告缺少近 3 期实例总数"
    return {
        "recent_total": recent_total,
        "completed_rate": _number(metrics["实例完成率"][0]),
        "overdue_rate": _number(metrics["实例超时率"][0]),
        "skip_rate": _number(metrics["步骤跳过率"][0]),
    }


def test_template_lists_exactly_four_options():
    body = _section("template.md", "9. 结论")
    text = "\n".join(body)
    for option in rules.OPTIONS:
        assert option in text
    option_table = [t for t in rc.md_tables(body) if t[0][0] == "结论选项"][0]
    assert [row[0] for row in option_table[1]] == list(rules.OPTIONS)


def test_template_judgement_table_matches_rule_engine():
    body = _section("template.md", "9. 结论")
    table = [t for t in rc.md_tables(body) if t[0][0] == "判断顺序"][0]
    rows = table[1]
    assert len(rows) == len(rules.THRESHOLDS) + 1
    for row, rule in zip(rows, rules.THRESHOLDS):
        assert row[0] == str(rule["order"])
        assert row[1] == rule["group"] + "条件"
        assert row[2] == rule["item"]
        assert row[3] == rule["threshold_text"]
        assert row[4] == rule["conclusion"]
    assert rows[-1][4] == rules.FALLBACK


def test_template_explains_how_to_write_the_basis():
    text = "\n".join(_section("template.md", "9. 结论"))
    assert "判断依据" in text
    assert "阈值" in text
    assert "至少引用 2 项第 2 章指标" in text
    assert "触发" in text


def test_example_conclusion_is_one_of_four():
    assert _md_conclusion() in rules.OPTIONS


def test_example_conclusion_matches_rule_engine():
    metrics = _metrics()
    expected = rules.evaluate(metrics)
    assert _md_conclusion() == expected, "结论与判定规则不一致"
    assert expected == "小修订"


def test_example_judgement_table_ends_with_same_conclusion():
    body = _section("example-report.md", "9. 结论")
    table = [t for t in rc.md_tables(body) if t[0][0] == "判断顺序"][0]
    assert table[1][-1][-1] == _md_conclusion()


def test_fifth_option_is_rejected():
    for option in rules.OPTIONS:
        assert rules.normalize_conclusion(option) == option
    for bad in ("部分修订", "继续观察", "大改", ""):
        with pytest.raises(ValueError):
            rules.normalize_conclusion(bad)


def test_docx_conclusion_matches_markdown():
    assert _docx_conclusion() == _md_conclusion()
