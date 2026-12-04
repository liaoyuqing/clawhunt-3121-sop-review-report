# -*- coding: utf-8 -*-
"""交付物自检工具：解析 Markdown 与 .docx，供 pytest 与命令行共用。

命令行用法（仓库根目录）：
    python scripts/report_check.py

只做只读解析，不修改任何文件。
"""

import re
import sys
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

EXPECTED_TITLES = [
    "1. 基本信息",
    "2. 数据概览",
    "3. 超时率与跳过率各 Top 5 步骤",
    "4. 跳过原因分布",
    "5. 根因分析",
    "6. 一线反馈摘录",
    "7. 改进建议与对应的改进提案编号",
    "8. 上期行动项完成情况",
    "9. 结论",
]

SOURCE_PATTERN = re.compile(r"^(S6-SOPR-00[67]|导出[：:])")
NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?")
CAPTION_PREFIX = "**表 "


def md_sections(path):
    """按二级标题切分 Markdown，返回 [(标题, [正文行])]。"""
    sections = []
    title = None
    body = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            if title is not None:
                sections.append((title, body))
            title = line[3:].strip()
            body = []
        elif title is not None:
            body.append(line)
    if title is not None:
        sections.append((title, body))
    return sections


def md_tables(lines):
    """从行列表中解析管道表格，返回 [(表头, 数据行)]。"""
    tables = []
    block = []
    for line in list(lines) + [""]:
        if line.startswith("|"):
            block.append(line)
            continue
        if block:
            rows = [[c.strip() for c in row.strip().strip("|").split("|")] for row in block]
            tables.append((rows[0], [r for r in rows[2:] if any(c for c in r)]))
            block = []
    return tables


def narrative_lines(lines):
    """正文段落：去掉标题、表格行与表标题。"""
    out = []
    for line in lines:
        text = line.strip()
        if not text or text.startswith("#") or text.startswith("|") or text.startswith(CAPTION_PREFIX):
            continue
        out.append(text)
    return out


def docx_blocks(path):
    doc = Document(str(path))
    blocks = []
    for child in doc.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            blocks.append(("p", Paragraph(child, doc)))
        elif tag == "tbl":
            blocks.append(("tbl", Table(child, doc)))
    return blocks


def docx_sections(path):
    """按 Heading 1 切分 .docx，返回 [dict(title, paragraphs, tables, chars)]。"""
    sections = []
    current = None
    for kind, obj in docx_blocks(path):
        if kind == "p" and obj.style.name == "Heading 1":
            current = {"title": obj.text.strip(), "paragraphs": [], "tables": [], "chars": 0}
            sections.append(current)
            continue
        if current is None:
            continue
        if kind == "p":
            text = obj.text.strip()
            if text:
                current["paragraphs"].append(text)
                current["chars"] += len(text)
        else:
            rows = [[cell.text.strip() for cell in row.cells] for row in obj.rows]
            current["tables"].append(rows)
            current["chars"] += sum(len(cell) for row in rows for cell in row)
    return sections


def docx_headings(path):
    return [s["title"] for s in docx_sections(path)]


def docx_narrative(path):
    lines = []
    for section in docx_sections(path):
        for text in section["paragraphs"]:
            if text.startswith("表 "):
                continue
            lines.append(text)
    return lines


def docx_all_tables(path):
    tables = []
    for section in docx_sections(path):
        tables.extend(section["tables"])
    return tables


def source_column_index(header):
    for index, cell in enumerate(header):
        if cell.startswith("来源"):
            return index
    return None


def collect_source_rows(tables):
    """返回 [(表头, 行, 来源列下标)]，只取带来源列的表。"""
    out = []
    for header, rows in tables:
        index = source_column_index(header)
        if index is None:
            continue
        for row in rows:
            out.append((header, row, index))
    return out


def numbers(text):
    return NUMBER_PATTERN.findall(text)


def table_numbers(tables):
    found = set()
    for header, rows in tables:
        for cell in header:
            found.update(numbers(cell))
        for row in rows:
            for cell in row:
                found.update(numbers(cell))
    return found


def metric_map(path):
    """解析示例报告「表 2-1 指标对比表」，返回 {指标: [本期, 上期, 变化, 单位]}。"""
    for _title, body in md_sections(path):
        for header, rows in md_tables(body):
            if header[:2] == ["指标", "本期"]:
                return {row[0]: row[1:] for row in rows}
    raise AssertionError("未找到表 2-1 指标对比表")


PERIOD_TOTAL_LABEL = "近 3 期实例总数"


def _find_table(tables, predicate):
    for header, rows in tables:
        if predicate(header):
            return header, rows
    return None, None


def period_total_sources(path):
    """读出近 3 期实例总数的三个分量与合计，口径来源：表 2-1 与表 9-1。"""
    metrics = {}
    judge_rows = None
    for _title, body in md_sections(path):
        tables = md_tables(body)
        header, rows = _find_table(tables, lambda h: h[:2] == ["指标", "本期"])
        if rows:
            for row in rows:
                metrics[row[0]] = row[1:]
        header, rows = _find_table(tables, lambda h: h[:1] == ["判断顺序"] and "是否触发" in h)
        if rows:
            judge_rows = rows
    if not metrics or judge_rows is None:
        raise AssertionError("未找到表 2-1 指标表或表 9-1 判断表")

    def _int(text):
        return int(re.findall(r"\d+", text)[0])

    previous_previous = None
    for name, cells in metrics.items():
        if name.startswith("上上期实例总数"):
            previous_previous = _int(cells[0])
    total_in_metrics = None
    for name, cells in metrics.items():
        if name.startswith(PERIOD_TOTAL_LABEL):
            total_in_metrics = _int(cells[0])
    if previous_previous is None or total_in_metrics is None:
        raise AssertionError("表 2-1 缺少「上上期实例总数」或「近 3 期实例总数」行")

    judge_total = None
    judge_previous_previous = None
    for row in judge_rows:
        if len(row) > 2 and row[1] == PERIOD_TOTAL_LABEL:
            judge_total = _int(row[2])
        if len(row) > 2 and row[1] == "上上期实例总数":
            judge_previous_previous = _int(row[2])
    if judge_total is None or judge_previous_previous is None:
        raise AssertionError("表 9-1 缺少近 3 期实例总数或上上期实例总数行")

    return {
        "current": _int(metrics["实例总数"][0]),
        "previous": _int(metrics["实例总数"][1]),
        "previous_previous": previous_previous,
        "table_total": total_in_metrics,
        "judge_total": judge_total,
        "judge_previous_previous": judge_previous_previous,
    }


def period_total_problems(path):
    data = period_total_sources(path)
    sum_of_periods = data["current"] + data["previous"] + data["previous_previous"]
    problems = []
    if sum_of_periods != data["table_total"]:
        problems.append(
            "表 2-1 近 3 期实例总数 %d 与三项相加 %d 不一致"
            % (data["table_total"], sum_of_periods)
        )
    if data["judge_total"] != data["table_total"]:
        problems.append(
            "表 9-1 的近 3 期实例总数 %d 与表 2-1 的 %d 不一致"
            % (data["judge_total"], data["table_total"])
        )
    if data["judge_previous_previous"] != data["previous_previous"]:
        problems.append(
            "表 9-1 的上上期实例总数 %d 与表 2-1 的 %d 不一致"
            % (data["judge_previous_previous"], data["previous_previous"])
        )
    return problems, data


def conclusion_line(text):
    """从一行文本里取出结论值；支持 **结论**：X 与 结论：X 两种写法。"""
    match = re.match(r"^\*{0,2}结论\*{0,2}\s*[：:]\s*(.+)$", text.strip())
    return match.group(1).strip() if match else None


def main():
    root = Path(__file__).resolve().parents[1]
    problems = []
    for name in ("template", "example-report"):
        md_path = root / (name + ".md")
        docx_path = root / (name + ".docx")
        md_titles = [title for title, _body in md_sections(md_path)]
        dx_titles = docx_headings(docx_path)
        print("[%s] Markdown 章节 %d 个，.docx 章节 %d 个" % (name, len(md_titles), len(dx_titles)))
        if md_titles != EXPECTED_TITLES:
            problems.append("%s: Markdown 章节与预期不一致" % name)
        if dx_titles != md_titles:
            problems.append("%s: .docx 与 Markdown 章节不一致" % name)
    template_sections = md_sections(root / "template.md")
    rows = []
    for _title, body in template_sections:
        rows.extend(collect_source_rows(md_tables(body)))
    bad = [row for _h, row, index in rows if index >= len(row) or not SOURCE_PATTERN.match(row[index])]
    print("[template] 带来源列的数据行 %d 条，来源不合规 %d 条" % (len(rows), len(bad)))
    if bad:
        problems.append("template: 存在未标注来源的字段行")
    total_problems, total_data = period_total_problems(root / "example-report.md")
    print(
        "[example-report] 近 3 期实例总数 %d = 本期 %d + 上期 %d + 上上期 %d，表 2-1 与表 9-1 口径一致 %s"
        % (
            total_data["table_total"],
            total_data["current"],
            total_data["previous"],
            total_data["previous_previous"],
            "是" if not total_problems else "否",
        )
    )
    problems.extend(total_problems)
    if problems:
        for item in problems:
            print("FAIL " + item)
        return 1
    print("OK 全部结构检查通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
