# -*- coding: utf-8 -*-
"""Markdown 渲染：模板与示例报告共用同一份 SECTIONS。"""

import schema


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


TEMPLATE_INTRO = [
    "> 适用对象：会员空间平台 · SOP 工作台 · 单个 SOP 模板的周期复盘（阶段 vi · SOP 复盘模块）。",
    "> 版本 v1.0 ｜ 固定 9 个章节 ｜ 配套文件：template.docx、example-report.md、example-report.docx。",
    "",
    "**使用说明**",
    "",
    "- 章节固定 9 个，顺序不可调整；某章本期无内容时保留标题并写「本期无」，不得删除章节。",
    "- 每章固定三段结构：必填字段与数据来源 → 填写说明 → 正文表格，顺序不可调换。",
    "- 「来源」列只写 S6-SOPR-006 / S6-SOPR-007 的接口字段名，或导出中心的工作表名与列名，不写「系统里查」这类模糊来源。",
    "- 表格中尖括号内容需按本机构实际情况替换，提交前必须全部改完；模板本身不承载任何真实数据。",
    "- 填写示例见 example-report.md 与 example-report.docx，示例对象为虚构的「示例一号会所」。",
    "",
    "**章节清单**：1 基本信息｜2 数据概览｜3 超时率与跳过率各 Top 5 步骤｜4 跳过原因分布｜5 根因分析｜6 一线反馈摘录｜7 改进建议与对应的改进提案编号｜8 上期行动项完成情况｜9 结论。",
]

EXAMPLE_INTRO = [
    "> 示例对象：会员入驻接待 SOP（虚构）｜ 会所：示例一号会所（虚构）｜ 复盘周期：2026-11-01 至 2026-11-30。",
    "> 本报告全部数据为虚构测试数据，不含任何真实个人信息或企业信息。",
]


def _template_section(sec):
    tpl = sec["template"]
    out = ["## %d. %s" % (sec["no"], sec["title"]), ""]
    out.append("**本章用途**：" + tpl["purpose"])
    out.append("")
    out.append("### %d.1 必填字段与数据来源" % sec["no"])
    out.append("")
    rows = [[f["name"], f["meaning"], f["source"], f["unit"], f["calc"]] for f in tpl["fields"]]
    out.append(table(schema.FIELD_HEADERS, rows))
    out.append("")
    out.append("### %d.2 填写说明" % sec["no"])
    out.append("")
    for item in tpl["instructions"]:
        out.append("- " + item)
    out.append("")
    out.append("### %d.3 正文表格" % sec["no"])
    out.append("")
    for t in tpl["tables"]:
        out.append("**%s**" % t["caption"])
        out.append("")
        out.append(table(t["headers"], t["rows"]))
        out.append("")
    for note in tpl.get("notes", []):
        out.append("**说明**：" + note)
        out.append("")
    return "\n".join(out).rstrip()


def _example_section(sec):
    ex = sec["example"]
    out = ["## %d. %s" % (sec["no"], sec["title"]), ""]
    if ex.get("lead"):
        out.append(ex["lead"])
        out.append("")
    for t in ex["tables"]:
        out.append("**%s**" % t["caption"])
        out.append("")
        out.append(table(t["headers"], t["rows"]))
        out.append("")
    for note in ex.get("notes", []):
        out.append(note)
        out.append("")
    for key, value in (ex.get("verdict") or {}).items():
        out.append("**%s**：%s" % (key, value))
        out.append("")
    return "\n".join(out).rstrip()


def render_template():
    parts = ["# " + schema.TEMPLATE_TITLE, ""]
    parts.extend(TEMPLATE_INTRO)
    parts.append("")
    for sec in schema.SECTIONS:
        parts.append(_template_section(sec))
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def render_example():
    parts = ["# " + schema.EXAMPLE_TITLE, ""]
    parts.extend(EXAMPLE_INTRO)
    parts.append("")
    for sec in schema.SECTIONS:
        parts.append(_example_section(sec))
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"
