# -*- coding: utf-8 -*-
"""AC3：示例报告 9 章全部填写，文中数字与指标表可相互核对。"""

import re
from pathlib import Path

import report_check as rc
import skip_source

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


SKIP_STEP_HEADER = ["排名", "步骤名称", "步骤样本数", "跳过次数", "步骤跳过率"]
SKIP_REASON_HEADER = ["原因代码", "原因名称", "关联步骤", "跳过次数", "占比"]


def _table_with_header(header):
    for table_header, rows in _all_tables():
        if table_header == header:
            return rows
    raise AssertionError("未找到表头为 %s 的表格" % header)


def _section_body(no):
    for title, body in rc.md_sections(ROOT / "example-report.md"):
        if title.startswith("%d. " % no):
            return "\n".join(body)
    raise AssertionError("未找到第 %d 章" % no)


def test_cross_table_step_consistency():
    """表 3-2（按步骤）与表 4-1（按原因 × 步骤）同源，步骤级数字必须逐一相等。"""
    step_rows = _table_with_header(SKIP_STEP_HEADER)
    reason_rows = _table_with_header(SKIP_REASON_HEADER)

    by_step = {}
    for row in step_rows:
        step, count = row[1], int(row[3])
        assert step not in by_step, "表 3-2 中步骤重复出现：%s" % step
        by_step[step] = count

    by_reason = {}
    seen_pairs = set()
    total = None
    for row in reason_rows:
        if row[0] == "合计":
            total = int(row[3])
            continue
        pair = (row[0], row[2])
        assert pair not in seen_pairs, "表 4-1 中原因 × 步骤重复出现：%s" % (pair,)
        seen_pairs.add(pair)
        by_reason[row[2]] = by_reason.get(row[2], 0) + int(row[3])

    assert by_step == by_reason, "表 3-2 与表 4-1 的步骤级跳过次数不一致"
    assert sum(by_step.values()) == sum(by_reason.values()) == total
    assert total == skip_source.total() == 14, "两表合计与步骤级跳过记录总数不一致"


def test_chapter_5_and_7_cite_skip_numbers_from_tables():
    """第 5 章 P-01/P-02、第 7 章 IP-03 引用的跳过次数与跳过率，必须能由表 3-2 复现。"""
    step_rows = _table_with_header(SKIP_STEP_HEADER)
    counts = {row[1]: int(row[3]) for row in step_rows}
    rates = {row[1]: float(row[4].rstrip("%")) for row in step_rows}

    ch5 = _section_body(5)
    p01 = re.search(r"跳过 (\d+) 次", ch5)
    assert p01 and int(p01.group(1)) == counts["会员资质预审"], "P-01 的跳过次数与表 3-2 不一致"
    p02 = re.search(r"到访签到跳过 (\d+) 次", ch5)
    assert p02 and int(p02.group(1)) == counts["到访签到"], "P-02 的跳过次数与表 3-2 不一致"

    ch7 = _section_body(7)
    ip03 = re.search(r"到访签到跳过率由 (\d+\.\d)%（(\d+)÷128）", ch7)
    assert ip03, "IP-YZ1-202612-03 的预期效果未引用可核对的跳过次数与分母"
    assert float(ip03.group(1)) == rates["到访签到"], "IP-03 的跳过率与表 3-2 不一致"
    assert int(ip03.group(2)) == counts["到访签到"], "IP-03 的分子与表 3-2 不一致"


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

def test_three_period_total_adds_up():
    """近 3 期实例总数必须能由本期、上期、上上期三行逐项相加核对。"""
    data = rc.period_total_sources(ROOT / "example-report.md")
    assert data["current"] == 128
    assert data["previous"] == 116
    assert data["previous_previous"] == 97
    assert data["current"] + data["previous"] + data["previous_previous"] == data["table_total"] == 341
    assert data["judge_total"] == 341
    assert data["judge_previous_previous"] == 97


def test_every_mention_of_period_total_lists_three_components():
    """正文里每处 341 都必须同时写出 128、116、97，避免出现无法核对的合计值。"""
    for line in _narrative().splitlines():
        if "341" in line:
            for part in ("128", "116", "97"):
                assert part in line, "出现 341 的段落未列出分量 %s：%s" % (part, line)


def test_docx_contains_three_period_rows():
    """新增的表格行必须真的存在于 example-report.docx。"""
    flat = [" | ".join(row) for table in rc.docx_all_tables(ROOT / "example-report.docx") for row in table]
    assert any("上上期实例总数" in row and "97" in row for row in flat), ".docx 缺少上上期实例总数行"
    assert any("近 3 期实例总数" in row and "341" in row for row in flat), ".docx 缺少近 3 期实例总数行"
    assert any("上上期实例总数" in row and "97" in row and "1a" in row for row in flat), ".docx 表 9-1 缺少上上期实例总数行"
    assert any("341 = 128 + 116 + 97" in row for row in flat), ".docx 表 9-1 缺少相加式子"

