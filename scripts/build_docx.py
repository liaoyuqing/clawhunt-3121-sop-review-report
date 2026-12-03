# -*- coding: utf-8 -*-
"""一条命令生成全部交付文件（Markdown 与 Word 同源）。

用法（在仓库根目录执行）：
    python scripts/build_docx.py

输出：
    template.md / template.docx
    example-report.md / example-report.docx
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import render_docx
import render_markdown

ROOT = os.path.dirname(HERE)


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def main():
    outputs = []
    template_md = os.path.join(ROOT, "template.md")
    example_md = os.path.join(ROOT, "example-report.md")
    template_docx = os.path.join(ROOT, "template.docx")
    example_docx = os.path.join(ROOT, "example-report.docx")

    write_text(template_md, render_markdown.render_template())
    write_text(example_md, render_markdown.render_example())
    render_docx.build_template(template_docx)
    render_docx.build_example(example_docx)

    for path in (template_md, template_docx, example_md, example_docx):
        size = os.path.getsize(path)
        outputs.append("%s  %d bytes" % (os.path.basename(path), size))
        print("wrote " + outputs[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
