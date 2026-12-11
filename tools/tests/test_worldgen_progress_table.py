#!/usr/bin/env python3
"""Gate the RWG progress table in docs/world/world-generation.md 4.3.

The table is the consumer-facing phase list: every row is one step in the
GenerateTask/serialize/save path, in execution order, and every row must carry
an IL citation (an `IL_xxxx` site or an `IL=N` body size) or an explicit
`not decoded` marker. The gate also pins the phase count, so a row cannot be
dropped silently, and checks that the section keeps its cross-stage
`not decoded` finding and its "chunks are not a unit here" note.

Stdlib-only, DLL-free: this checks the document's own stated shape, not the
assembly.

Usage: python3 tools/tests/test_worldgen_progress_table.py
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

DOC = _common.DOCS / "world" / "world-generation.md"
HEADING = "### 4.3 Progress reporting: ordered phases and denominators"
EXPECTED_PHASES = 27
CITE_RE = re.compile(r"IL_[0-9A-F]{4}|IL=\d+")
ROW_RE = re.compile(r"^\|\s*(\d+)\s*\|")
REQUIRED_NOTES = (
    "Cross-stage weight: `not decoded`.",
    "**Chunks are not a unit here.**",
)


def parse_rows(text: str) -> list[list[str]]:
    """The numbered table rows under the 4.3 heading as five-cell lists."""
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith(HEADING))
    except StopIteration:
        raise SystemExit(f"FAIL: {DOC} has no {HEADING!r} section") from None
    rows: list[list[str]] = []
    in_table = False
    for line in lines[start + 1 :]:
        if line.startswith("## ") or line.startswith("### "):
            break
        if line.startswith("| # |"):
            in_table = True
            continue
        if not in_table:
            continue
        if not ROW_RE.match(line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 5:
            raise SystemExit(f"FAIL: 4.3 row has {len(cells)} cells, expected 5: {line}")
        rows.append(cells)
    return rows


def check_rows(rows: list[list[str]], expected: int) -> list[str]:
    """Every row is numbered in order, cited or not decoded, and non-empty."""
    bad: list[str] = []
    if len(rows) != expected:
        bad.append(f"table has {len(rows)} rows, expected {expected}")
    for index, (ident, phase, site, surface, weight) in enumerate(rows, start=1):
        if ident != str(index):
            bad.append(f"row {ident}: expected row number {index}")
        if not phase:
            bad.append(f"row {ident}: empty phase")
        if not surface:
            bad.append(f"row {ident}: empty progress surface")
        if not weight:
            bad.append(f"row {ident}: empty weight/denominator")
        if not CITE_RE.search(site) and "not decoded" not in site:
            bad.append(f"row {ident}: no IL citation and no not decoded marker")
    return bad


def self_test() -> None:
    """Prove the citation and count checks can fire on a known-bad table."""
    cited = ["1", "P", "`T::M` IL=1, `IL_0001`", "none", "none"]
    uncited = ["1", "P", "`T::M` only", "none", "none"]
    if check_rows([cited], 1):
        raise SystemExit("FAIL: self-test rejected a cited row")
    if not check_rows([uncited], 1):
        raise SystemExit("FAIL: self-test accepted a row with no citation")
    if not check_rows([cited], 2):
        raise SystemExit("FAIL: self-test accepted a shrunken table")


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    self_test()
    rows = parse_rows(text)
    bad = check_rows(rows, EXPECTED_PHASES)
    for note in REQUIRED_NOTES:
        if note not in text:
            bad.append(f"missing required note: {note}")
    if bad:
        for item in bad:
            print("FAIL:", item)
        return 1
    print(f"OK: {len(rows)} RWG progress phases, every row cited or not decoded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
