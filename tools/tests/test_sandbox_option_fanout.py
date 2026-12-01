#!/usr/bin/env python3
"""Gate the per-option fan-out table in docs/admin/sandbox-options.md 5.1.

The table is the apply-path specification the clone implements: every one of the
165 `SandboxOptions` ids must have a row, and a row must either name the
`Type.Field` the pass writes plus the IL site that writes it, or say explicitly
that the pass does not touch the option (`mirror only`, `unwired`, `not
decoded`) with a note carrying the consumer that was established elsewhere. A
row dropped from the
table, an id written twice, an id outside 0..164, a field without a site, or a
name that disagrees with the option table in sandbox-options-page.md 2 fails.

Stdlib-only, DLL-free: this checks the document against the sibling document and
against its own stated shape, not the assembly.

Usage: python3 tools/tests/test_sandbox_option_fanout.py
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

DOC = _common.DOCS / "admin" / "sandbox-options.md"
PAGE = _common.DOCS / "gameplay" / "sandbox-options-page.md"
HEADING = "### 5.1 Per-option fan-out"
LAST_ID = 164
PATHS = {"direct", "helper", "mirror only", "unwired", "not decoded"}
EXEMPT = {"mirror only", "unwired", "not decoded"}
# Type.Field, including a namespace prefix (Audio.Manager.bUseAltSounds) and a
# call target (EntityBuffs.SetCustomVar). The dot is required: a bare type name
# is not a field.
FIELD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
IL_RE = re.compile(r"IL_[0-9A-F]{4}")
# sandbox-options-page.md 2 row: | # | id | Option | ...
PAGE_ROW = re.compile(r"\| \d+ \| (\d+) \| ([A-Za-z0-9_]+) \|")
ID_ROW = re.compile(r"^\| (\d+) \| ([A-Za-z0-9_]+) \|")


def page_names() -> tuple[dict[int, str], list[str]]:
    """id -> enum name from the page doc, plus the ids the page states twice."""
    names: dict[int, str] = {}
    dup: list[str] = []
    for line in PAGE.read_text(encoding="utf-8").splitlines():
        m = PAGE_ROW.match(line)
        if not m:
            continue
        ident = int(m.group(1))
        if ident in names:
            dup.append(f"page states id {ident} twice ({names[ident]}, {m.group(2)})")
        names[ident] = m.group(2)
    return names, dup


def fanout_rows() -> list[tuple[int, str, str, str, str, str]]:
    """The 5.1 table rows as (id, name, writes, site, path, note)."""
    lines = DOC.read_text(encoding="utf-8").splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith(HEADING))
    except StopIteration:
        raise SystemExit(f"FAIL: {DOC} has no {HEADING!r} section") from None
    rows: list[tuple[int, str, str, str, str, str]] = []
    in_table = False
    for line in lines[start + 1 :]:
        if line.startswith("## ") or line.startswith("### "):
            break
        if line.startswith("| id | Option |"):
            in_table = True
            continue
        if not in_table:
            continue
        if not ID_ROW.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 6:
            raise SystemExit(f"FAIL: 5.1 row has {len(cells)} cells, expected 6: {line}")
        ident, name, writes, site, path, note = cells
        rows.append((int(ident), name, writes, site, path.strip("`"), note))
    if not rows:
        raise SystemExit(f"FAIL: {HEADING!r} holds no table rows")
    return rows


def main() -> int:
    bad: list[str] = []
    names, page_dup = page_names()
    bad.extend(page_dup)
    if len(names) != LAST_ID + 1:
        bad.append(f"sandbox-options-page.md states {len(names)} option ids, expected 165")

    rows = fanout_rows()
    seen: dict[int, int] = {}
    for ident, name, writes, site, path, note in rows:
        seen[ident] = seen.get(ident, 0) + 1
        if not 0 <= ident <= LAST_ID:
            bad.append(f"row id {ident} is outside 0..{LAST_ID}")
        if ident in names and name != names[ident]:
            bad.append(f"id {ident}: table name {name!r} != page name {names[ident]!r}")
        if path not in PATHS:
            bad.append(f"id {ident}: unknown Path {path!r}")
            continue
        if path in EXEMPT:
            if not note:
                bad.append(f"id {ident}: exemption {path!r} carries no note")
            if path == "unwired" and (writes != "-" or site != "-"):
                bad.append(f"id {ident}: unwired row must carry '-' for Writes and Site")
        else:
            if not FIELD_RE.search(writes):
                bad.append(f"id {ident}: {path} row names no Type.Field in {writes!r}")
            if not IL_RE.search(site):
                bad.append(f"id {ident}: {path} row cites no IL_ site in {site!r}")

    for ident in range(LAST_ID + 1):
        count = seen.get(ident, 0)
        if count != 1:
            bad.append(f"id {ident} appears {count} times, expected exactly once")

    if bad:
        for item in bad:
            print(f"FAIL: {item}")
        return 1
    unwired = [f"{i} {n}" for i, n, _w, _s, p, _note in rows if p == "unwired"]
    print(
        f"OK: {len(rows)} fan-out rows cover ids 0..{LAST_ID}; "
        f"{len(unwired)} unwired ({', '.join(unwired)})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
