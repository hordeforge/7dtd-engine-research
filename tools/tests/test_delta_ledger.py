#!/usr/bin/env python3
"""Check the committed V3.5.0 delta ledger against both builds.

Runs tools/delta_ledger.py --check over the V3.4.0 b10 and V3.5.0 b16 assemblies
and their full IL dumps. The check regenerates every lens (type metadata,
signatures, enums, bodies) plus the report's stock-facts, census and wire rows,
fails on any unclassified item, and compares the committed ledger byte for byte.

Prerequisite: both DLLs, the il/full-v3.4.0 and il/full-v3.5.0 dumps, the built
Mono.Cecil tools and mono/mcs. SKIPs when the local DLL or dumps are absent
(CI), and FAILs when the DLL is present but the tools are not built.

Usage: python3 tools/tests/test_delta_ledger.py [asm]
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

LEDGER = _common.REPO / "docs/inventories/v3.5.0-delta-ledger.md"
OLD_DLL = (
    Path.home() / ".cache/zdtd-scratch/sdtd_v340/7DaysToDieServer_Data/Managed/Assembly-CSharp.dll"
)
NEW_DLL = (
    Path.home() / ".cache/zdtd-scratch/sdtd_v350/7DaysToDieServer_Data/Managed/Assembly-CSharp.dll"
)
REPORT = _common.REPO / "workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md"


def main() -> int:
    asm, label = _common.asm_from_argv()
    explicit = any(os.environ.get(name) for name in ("ASM", "SEVENDTD_ASM", "SEVENDTD_DS_DIR"))
    if asm is None:
        if explicit:
            print(f"FAIL: assembly override names no assembly: {label}")
            return 1
        if NEW_DLL.is_file():
            asm = NEW_DLL
        else:
            print(f"SKIP: no V3.5.0 assembly found ({label})")
            return 0
    old_dumps = _common.REPO / "il/full-v3.4.0"
    new_dumps = _common.REPO / "il/full-v3.5.0"
    if not OLD_DLL.is_file():
        print(f"SKIP: baseline V3.4.0 assembly not cached at {OLD_DLL}")
        return 0
    if not old_dumps.is_dir() or not new_dumps.is_dir():
        print(f"SKIP: full IL dumps not present at {old_dumps} / {new_dumps}")
        return 0
    if not REPORT.is_file():
        print(f"FAIL: diff report missing: {REPORT}")
        return 1
    missing = [
        name
        for name in ("FullSurface.exe", "MethodList.exe", "EnumList.exe")
        if not (_common.BIN / name).is_file()
    ]
    if missing:
        print(f"FAIL: missing bin tools {missing}; run `cd tools && ./build.sh --skip-legacy`")
        return 1
    for launcher in ("mono", "mcs"):
        if not shutil.which(launcher):
            print(f"FAIL: {launcher} not on PATH")
            return 1
    if not LEDGER.is_file():
        print(f"FAIL: missing committed ledger {LEDGER}; run make delta-ledger")
        return 1
    proc = _common.run_cli(
        _common.TOOLS / "delta_ledger.py",
        "--check",
        "--old-dll",
        str(OLD_DLL),
        "--new-dll",
        str(asm),
        "--old-dumps",
        str(old_dumps),
        "--new-dumps",
        str(new_dumps),
        "--report",
        str(REPORT),
        "--out",
        str(LEDGER),
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)
    if proc.returncode != 0:
        print(f"FAIL: delta ledger check failed (rc={proc.returncode})")
        return 1
    print(f"OK: delta ledger current and fully classified ({LEDGER.relative_to(_common.REPO)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
