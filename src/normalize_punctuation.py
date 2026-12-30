# -*- coding: utf-8 -*-
"""Replace characters that only look like Chinese punctuation: 大大┅┅ becomes 大大……

Some books have box-drawing dashes (┅) for their ellipses, or the ratio sign (∶)
for their colons. They look much the same on screen, but programs don't know
them as punctuation. Each is replaced by one character, so nothing moves:

    ┅ ┄ ┉ ┈ ⋯    …
    ∶ ︰ ﹕       ：

Where such a character may be what it really is, it stays: a dash in a table, a
rule or the frame of a heading (see _is_drawing), and a colon between digits,
half-width letters or slashes, such as 3∶1 or http∶//.
"""

from __future__ import annotations

import re
from typing import NamedTuple

from text_io import suffixed_path, without_ending

OUTPUT_SUFFIX = "_punctuation"
ELLIPSIS, COLON = "…", "："
DASHES = "┅┄┉┈⋯"
COLONS = "∶︰﹕"
DASH_TABLE = str.maketrans(dict.fromkeys(DASHES, ELLIPSIS))
DASH_RUN_RE = re.compile(f"[{DASHES}]+")
COLON_RE = re.compile(f"[{COLONS}]")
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
    ellipses: int  # Characters replaced by …
    colons: int  # Characters replaced by ：
    # (line number from 1, line) for each line where some were left as they are.
    left: list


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
    ellipses = colons = 0
    for number, line in enumerate(lines, 1):
        new = line
        if DASH_RUN_RE.search(line) and not _is_drawing(without_ending(line).strip()):
            new = line.translate(DASH_TABLE)
            ellipses += sum(old != char for old, char in zip(line, new))
        dashed = new
        new = _replace_colons(dashed)
        colons += sum(old != char for old, char in zip(dashed, new))
        new_lines.append(new)
        if new != line:
            changes.append((number, line, new))
        if DASH_RUN_RE.search(new) or COLON_RE.search(new):
            left.append((number, line))
    return PunctuationResult(new_lines, changes, ellipses, colons, left)


def default_output_path(input_path: str) -> str:
    return suffixed_path(input_path, OUTPUT_SUFFIX)
