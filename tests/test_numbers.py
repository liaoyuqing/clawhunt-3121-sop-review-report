# -*- coding: utf-8 -*-
"""AC3：示例报告 9 章全部填写，文中数字与指标表可相互核对。"""

from pathlib import Path

import report_check as rc

ROOT = Path(__file__).resolve().parents[1]
METRICS = rc.metric_map(ROOT / "example-report.md")


def _number(text):
    cleaned = text.replace("%", "").replace("pp", "").replace("+", "").strip()
    return float(cleaned)


def _pct(part, whole):
    return round(part / whole * 100, 1)


def _narrative():
    lines = []
    for _title, body in rc.md_sections(ROOT / "example-report.md"):
        lines.extend(rc.narrative_lines(body))
    return "\n".join(lines)


def _all_tables():
    tables = []
    for _title, body in rc.md_sections(ROOT / "example-report.md"):
        tables.extend(rc.md_tables(body))
    return tables


def test_example_has_nine_sections_all_filled():
    sections = rc.md_sections(ROOT / "example-report.md")
    assert len(sections) == 9
    for title, body in sections:
        tables = rc.md_tables(body)
        assert tables, "%s 没有任何数据表" % title
        assert len("\n".join(body).strip()) > 150, "%s 的正文过短" % title


def test_completion_rate_matches_counts():
    total = _number(METRICS["实例总数"][0])
    completed = _number(METRICS["已完成实例数"][0])
    assert total == 128 and completed == 121
    assert _pct(completed, total) == _number(METRICS["实例完成率"][0]) == 94.5


def test_overdue_rate_matches_counts():
    total = _number(METRICS["实例总数"][0])
    overdue = _number(METRICS["超时实例数"][0])
    assert overdue == 9
    assert _pct(overdue, total) == _number(METRICS["实例超时率"][0]) == 7.0


def test_skip_rate_matches_counts():
    total = _number(METRICS["实例总数"][0])
    skipped = _number(METRICS["跳过实例数"][0])
    assert skipped == 14
    assert _pct(skipped, total) == _number(METRICS["步骤跳过率"][0]) == 10.9


def test_previous_period_is_self_consistent():
    total = _number(METRICS["实例总数"][1])
    completed = _number(METRICS["已完成实例数"][1])
    overdue = _number(METRICS["超时实例数"][1])
    skipped = _number(METRICS["跳过实例数"][1])
    assert total == 116
    assert _pct(completed, total) == _number(METRICS["实例完成率"][1])
    assert _pct(overdue, total) == _number(METRICS["实例超时率"][1])
    assert _pct(skipped, total) == _number(METRICS["步骤跳过率"][1])


def test_period_over_period_delta_matches():
    for key in ("实例完成率", "实例超时率", "步骤跳过率"):
        delta = _number(METRICS[key][2])
        expected = round(_number(METRICS[key][0]) - _number(METRICS[key][1]), 1)
        assert delta == expected, "%s 的环比变化与本期、上期不一致" % key
    for key in ("P50 耗时", "P90 耗时"):
        delta = _number(METRICS[key][2])
        expected = round(_number(METRICS[key][0]) - _number(METRICS[key][1]), 1)
        assert delta == expected


def test_p50_not_greater_than_p90():
    assert _number(METRICS["P50 耗时"][0]) == 3.2
    assert _number(METRICS["P90 耗时"][0]) == 6.8
    assert _number(METRICS["P50 耗时"][0]) < _number(METRICS["P90 耗时"][0])


def test_five_key_metrics_appear_in_narrative_and_tables():
    narrative = _narrative()
    table_text = " ".join(cell for header, rows in _all_tables() for cell in header)
    table_text += " " + " ".join(cell for header, rows in _all_tables() for row in rows for cell in row)
    for token in ("94.5%", "7.0%", "10.9%", "3.2", "6.8"):
        assert token in narrative, "正文缺少关键数字 %s" % token
        assert token in table_text, "表格缺少关键数字 %s" % token


def test_every_narrative_number_traces_to_a_table():
    allowed = rc.table_numbers(_all_tables())
    used = set(rc.numbers(_narrative()))
    missing = sorted(used - allowed)
    assert not missing, "正文出现表外数字：%s" % missing


def test_docx_narrative_numbers_trace_to_docx_tables():
    allowed = set()
    for table in rc.docx_all_tables(ROOT / "example-report.docx"):
        for row in table:
            for cell in row:
                allowed.update(rc.numbers(cell))
    used = set()
    for line in rc.docx_narrative(ROOT / "example-report.docx"):
        used.update(rc.numbers(line))
    missing = sorted(used - allowed)
    assert not missing, ".docx 正文出现表外数字：%s" % missing
