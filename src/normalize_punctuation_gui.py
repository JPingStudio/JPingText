#!/usr/bin/env python
# -*- coding: utf-8 -*-
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "customtkinter>=6,<7",
#     "chardet>=5,<6",
# ]
# ///
"""The 统一标点 tool of the 文本工具 window, for normalize_punctuation.py.

Run with ``uv run normalize_punctuation_gui.py`` to open the window at this
tool. Reading a file lists each line with characters that only look like an
ellipsis (┅ or ......), a colon (∶) or a decimal point (．), as it is now, and
beside it the same lines with the real ones. Below them come the lines where
such characters stay, as in a table or 3∶1. Nothing is written until Save is
pressed, an existing output file needs confirming, and the input file is never
modified.
"""

from __future__ import annotations

import sys

import gui_panel
import normalize_punctuation as core
from gui_panel import (
    PreviewPanel,
    file_summary,
    line_of_listed,
    list_text,
    listed,
    set_text,
)

TOOL = "punctuation"


def counts_text(result: core.PunctuationResult) -> str:
    """How much is replaced: 38 个省略号字符、5 个冒号和 2 个小数点."""
    counts = (
        (result.ellipses, "个省略号字符"),
        (result.colons, "个冒号"),
        (result.dots, "个小数点"),
    )
    parts = [f"{count} {name}" for count, name in counts if count]
    return "和 ".join(filter(None, ("、".join(parts[:-1]), *parts[-1:])))


def preview_summary(encoding: str, result: core.PunctuationResult) -> str:
    summary = file_summary(encoding, len(result.lines))
    if result.changes:
        summary += f"，将替换 {counts_text(result)}"
    else:
        summary += "，没有需要替换的标点"
    if result.left:
        summary += f"；{len(result.left)} 行有表格线、分隔线或比号，保持不变"
    return summary


def changes_text(result: core.PunctuationResult, after: bool = False) -> str:
    """Each line to change as "line number, text", before the change or, with
    after, after it; then the lines where such characters stay.

    The two panes show the same rows in the same order, so each row of 替换后
    is the row of the left pane once changed.
    """
    return list_text(
        [listed(number, new if after else old) for number, old, new in result.changes],
        ("表格线、分隔线或比号，保持不变的行", [listed(*row) for row in result.left]),
    )


class Panel(PreviewPanel):
    key = TOOL
    title = "统一标点"
    description = "把 ┅ 和 ...... 换成“……”，∶ 换成“：”，全角点 ．换成小数点“.”，表格线和比号不变"
    working = "正在查找标点…"
    default_output = staticmethod(core.default_output_path)

    def make(self, document) -> core.PunctuationResult:
        return core.normalize_punctuation(document.lines)

    def build_results(self, results) -> None:
        self.original_box, self.result_box = self.text_boxes(
            results,
            ("将修改的行（行号和原内容）", line_of_listed),
            ("替换后（行号和新内容）", line_of_listed),
        )

    def fill_boxes(self, result: core.PunctuationResult) -> None:
        set_text(self.original_box, changes_text(result))
        set_text(self.result_box, changes_text(result, after=True))

    def summary(self, result: core.PunctuationResult) -> str:
        return preview_summary(self.document.encoding, result)

    def save_text(self, result: core.PunctuationResult) -> str:
        return f"修改 {len(result.changes)} 行并保存" if result.changes else ""

    def saved_note(self, result: core.PunctuationResult) -> str:
        return f"替换了 {counts_text(result)}"


def main() -> int:
    return gui_panel.launch(TOOL)


if __name__ == "__main__":
    sys.exit(main())
