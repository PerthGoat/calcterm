"""Syntax token spans and ANSI colors for incomplete expressions."""

from __future__ import annotations

import re

from .core import BITWISE
from .engine import COMMANDS, EQUATION_NAMES, FUNCTIONS, MATH_WORD_OPERATORS, RESERVED, TOKEN
from .graph import GRAPH_COLORS


SYNTAX_TOKEN = re.compile(r"(?P<base>0[bB][01_]*|0[hH][0-9a-fA-F_]*|0[oO][0-7_]*)|"
                          + TOKEN.pattern + r"|(?P<unicode>[→⇒×÷−²³≤≥≠])", re.UNICODE)
SYNTAX_COLORS = {"number": "38;2;184;134;11", "function": "94", "constant": "95",
                 "unit": "92", "operator": "96", "command": "96", "secondary": "94"}
SYNTAX_COLORS.update({f"graph{index}": color for index, color in enumerate(GRAPH_COLORS)})


def expression_highlights(text, *, start=0, stop=None) -> list[tuple[int, int, str]]:
    """Return whole token spans intersecting the visible character range."""
    spans: list[tuple[int, int, str]] = []
    # Resume at a nearby token boundary when scrolled. A quoted string can
    # contain any delimiter, so lex from the beginning if one might be open.
    scan = 0
    start = min(len(text), max(0, start))
    if start == len(text) or (stop is not None and stop <= start):
        return spans
    if start and '"' not in text:
        for index in range(start - 1, max(-1, start - 128), -1):
            char = text[index]
            if char in " ()[],&|~^%" or (char in "+-" and index and text[index - 1] not in "eE."):
                scan = index + 1
                break
    for match in SYNTAX_TOKEN.finditer(text, scan):
        if stop is not None and match.start() >= stop:
            break
        if match.end() <= start:
            continue
        kind, token = match.lastgroup, match.group()
        if kind in ("base", "dms"):
            kind = "number"
        elif kind == "root":
            kind = "function"
        elif kind in ("op", "unicode") or token in BITWISE or token in MATH_WORD_OPERATORS:
            kind = "operator"
        elif kind == "name":
            if token in FUNCTIONS or token in EQUATION_NAMES:
                kind = "function"
            elif token in COMMANDS and not text[:match.start()].strip():
                kind = "command"
            elif token in RESERVED or token == "ans":
                kind = "constant"
            else:
                continue
        if kind is not None and kind in SYNTAX_COLORS:
            spans.append((match.start(), match.end(), kind))
    command = re.match(r"\s*(:[^\s:;]+)", text)
    if command and command.end(1) > start and (stop is None or command.start(1) < stop):
        spans.append((*command.span(1), "command"))
    return spans


def colorize_line(text, spans=(), selected=None):
    """Apply colors after layout; inverse selection takes precedence over syntax."""
    if not spans and selected is None:
        return text
    styles = [""] * len(text)
    for first, last, kind in spans:
        first, last = max(0, first), min(len(text), last)
        if first < last:
            styles[first:last] = [SYNTAX_COLORS[kind]] * (last - first)
    if selected is not None:
        first, last = max(0, selected[0]), min(len(text), selected[1])
        if first < last:
            styles[first:last] = ["7"] * (last - first)
    output = []
    first = 0
    while first < len(text):
        last = first + 1
        while last < len(text) and styles[last] == styles[first]:
            last += 1
        segment = text[first:last]
        output.append(f"\x1b[{styles[first]}m{segment}\x1b[0m" if styles[first] else segment)
        first = last
    return "".join(output)
