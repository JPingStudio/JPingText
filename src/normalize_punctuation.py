# -*- coding: utf-8 -*-
"""Replace characters that only look like Chinese punctuation: 大大┅┅ becomes 大大……

Some books have box-drawing dashes (┅) or six dots (......) for their ellipses,
the ratio sign (∶) for their colons, or the full-width dot (．) for their decimal
points. They look much the same on screen, but programs don't know them as
punctuation. Each character is replaced by one, and six dots by two:

    ┅ ┄ ┉ ┈ ⋯    …
    ......       ……
    ∶ ︰ ﹕       ：
    ． ﹒ ․       .

Six full-width dots are an ellipsis too. More or fewer dots than six stay dots,
such as those that lead to the page number in a table of contents.

Where such a character may be what it really is, it stays: a dash in a table, a
rule or the frame of a heading (see _is_drawing), and a colon between digits,
half-width letters or slashes, such as 3∶1 or http∶//. Six dots in such a
drawing stay as well, because …… has another width.
"""

from __future__ import annotations

import re
from typing import NamedTuple

from text_io import suffixed_path, without_ending

OUTPUT_SUFFIX = "_punctuation"
ELLIPSIS, COLON, DOT = "…", "：", "."
DASHES = "┅┄┉┈⋯"
COLONS = "∶︰﹕"
DOTS = "．﹒․"
DASH_TABLE = str.maketrans(dict.fromkeys(DASHES, ELLIPSIS))
DASH_RUN_RE = re.compile(f"[{DASHES}]+")
COLON_RE = re.compile(f"[{COLONS}]")
DOT_RE = re.compile(f"[{DOTS}]")
SIX_DOTS_RE = re.compile(f"(?<![.{DOTS}])[.{DOTS}]{{6}}(?![.{DOTS}])")
# Box-drawing lines that only run across, which text may have as its dash: 大大──大大.
ACROSS = "─━╌╍═"
# The rest of the box-drawing characters: a table's corners, sides and crossings.
TABLE_RE = re.compile(f"(?![{DASHES}{ACROSS}])[\u2500-\u257f]")
# A line of dashes alone is an ellipsis up to this length: ………… stands for a
# paragraph left out. A longer one is a rule across the page.
MAX_LONE_ELLIPSIS = 4
# Dashes at both ends of a line are a frame when longer than this: ┅┅┅ 第一部 ┅┅┅.
MAX_ELLIPSIS = 2


class PunctuationResult(NamedTuple):
    lines: list  # The new lines, each with its own line ending.
    # (line number from 1, line as it was, line as it will be) for each line
    # that changes.
    changes: list
    ellipses: int  # Characters … put in, two of them for six dots
    colons: int  # Characters replaced by ：
    dots: int  # Characters replaced by . and not part of an ellipsis
    # (line number from 1, line) for each line where some were left as they are.
    left: list


def _has_ellipsis(text: str) -> bool:
    """Whether the text has dashes or six dots that may stand for an ellipsis."""
    return bool(DASH_RUN_RE.search(text) or SIX_DOTS_RE.search(text))


def _is_drawing(text: str) -> bool:
    """Whether the dashes in a stripped line draw a table, a rule or a frame."""
    if TABLE_RE.search(text):
        return True
    if not text.strip(DASHES + ACROSS + " \t　"):
        return not (DASH_RUN_RE.fullmatch(text) and len(text) <= MAX_LONE_ELLIPSIS)
    ends = (len(text) - len(text.lstrip(DASHES)), len(text) - len(text.rstrip(DASHES)))
    return min(ends) > MAX_ELLIPSIS


def _beside_ratio(char: str) -> bool:
    return char.isdigit() or char == "/" or (char.isascii() and char.isalpha())


def _replace_colons(text: str) -> str:
    def replacement(match) -> str:
        before = text[: match.start()].rstrip()[-1:]
        after = text[match.end():].lstrip()[:1]
        return match[0] if _beside_ratio(before) and _beside_ratio(after) else COLON

    return COLON_RE.sub(replacement, text)


def normalize_punctuation(lines: list) -> PunctuationResult:
    """lines keep their own line endings, and so do the new lines."""
    new_lines, changes, left = [], [], []
    ellipses = colons = dots = 0
    for number, line in enumerate(lines, 1):
        new = line
        if _has_ellipsis(line) and not _is_drawing(without_ending(line).strip()):
            new = SIX_DOTS_RE.sub(ELLIPSIS * 2, line.translate(DASH_TABLE))
            ellipses += new.count(ELLIPSIS) - line.count(ELLIPSIS)
        dots += len(DOT_RE.findall(new))
        dotted = DOT_RE.sub(DOT, new)
        new = _replace_colons(dotted)
        colons += sum(old != char for old, char in zip(dotted, new))
        new_lines.append(new)
        if new != line:
            changes.append((number, line, new))
        if _has_ellipsis(new) or COLON_RE.search(new):
            left.append((number, line))
    return PunctuationResult(new_lines, changes, ellipses, colons, dots, left)


def default_output_path(input_path: str) -> str:
    return suffixed_path(input_path, OUTPUT_SUFFIX)
