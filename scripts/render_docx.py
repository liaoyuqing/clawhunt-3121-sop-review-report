# -*- coding: utf-8 -*-
"""Word 渲染：与 Markdown 共用同一份 SECTIONS，章节标题与表格逐项对应。"""

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

import schema
from render_markdown import EXAMPLE_INTRO, TEMPLATE_INTRO

CN_FONT = "微软雅黑"


def _set_font(style, size):
    style.font.name = "Microsoft YaHei"
    style.font.size = Pt(size)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), CN_FONT)


def new_document():
    doc = Document()
    _set_font(doc.styles["Normal"], 10.5)
    _set_font(doc.styles["Title"], 22)
    _set_font(doc.styles["Heading 1"], 16)
    _set_font(doc.styles["Heading 2"], 12)
    return doc


def _shade(cell, color):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(shd)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    for index, head in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = ""
        run = cell.paragraphs[0].add_run(head)
        run.bold = True
        run.font.size = Pt(9)
        _shade(cell, "D9E2F3")
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = ""
            run = cells[index].paragraphs[0].add_run(str(value))
            run.font.size = Pt(9)
    return table


def _labeled(doc, label, text):
    para = doc.add_paragraph()
    run = para.add_run(label + "：")
    run.bold = True
    para.add_run(text)
    return para


def _plain(line):
    line = line.replace("**", "")
    if line.startswith("> "):
        line = line[2:]
    return line.strip()


def _intro(doc, lines):
    for line in lines:
        if not line.strip():
            continue
        if line.startswith("- "):
            doc.add_paragraph(_plain(line)[2:].strip(), style="List Bullet")
        else:
            doc.add_paragraph(_plain(line))


def build_template(path):
    doc = new_document()
    doc.add_heading(schema.TEMPLATE_TITLE, level=0)
    _intro(doc, TEMPLATE_INTRO)
    for sec in schema.SECTIONS:
        tpl = sec["template"]
        doc.add_heading("%d. %s" % (sec["no"], sec["title"]), level=1)
        _labeled(doc, "本章用途", tpl["purpose"])
        doc.add_heading("%d.1 必填字段与数据来源" % sec["no"], level=2)
        rows = [[f["name"], f["meaning"], f["source"], f["unit"], f["calc"]] for f in tpl["fields"]]
        add_table(doc, schema.FIELD_HEADERS, rows)
        doc.add_heading("%d.2 填写说明" % sec["no"], level=2)
        for item in tpl["instructions"]:
            doc.add_paragraph(item, style="List Bullet")
        doc.add_heading("%d.3 正文表格" % sec["no"], level=2)
        for item in tpl["tables"]:
            caption = doc.add_paragraph()
            caption.add_run(item["caption"]).bold = True
            add_table(doc, item["headers"], item["rows"])
        for note in tpl.get("notes", []):
            _labeled(doc, "说明", note)
    doc.save(path)


def build_example(path):
    doc = new_document()
    doc.add_heading(schema.EXAMPLE_TITLE, level=0)
    _intro(doc, EXAMPLE_INTRO)
    for sec in schema.SECTIONS:
        ex = sec["example"]
        doc.add_heading("%d. %s" % (sec["no"], sec["title"]), level=1)
        if ex.get("lead"):
            doc.add_paragraph(ex["lead"])
        for item in ex["tables"]:
            caption = doc.add_paragraph()
            caption.add_run(item["caption"]).bold = True
            add_table(doc, item["headers"], item["rows"])
        for note in ex.get("notes", []):
            doc.add_paragraph(note)
        for key, value in (ex.get("verdict") or {}).items():
            _labeled(doc, key, value)
    doc.save(path)
