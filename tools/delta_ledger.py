#!/usr/bin/env python3
"""Generate and check the V3.5.0 b16 corpus delta ledger.

Builds a per-item accounting of every delta between two stock dedicated
Assembly-CSharp.dll builds from the same lenses the build-diff report uses
(type metadata, method signatures, enum members, method bodies, stock facts and
census), classifies each item as either documented in a narrative doc or a
mechanical category proven from the diff, and writes the ledger Markdown. The
check mode exits 1 when any item is unclassified or the lens counts do not
reconcile with the committed diff report.

Usage:
  python3 tools/delta_ledger.py --old-dll old.dll --new-dll new.dll \
      --old-dumps il/full-v3.4.0 --new-dumps il/full-v3.5.0 \
      --report workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md \
      --out docs/inventories/v3.5.0-delta-ledger.md
  python3 tools/delta_ledger.py --out docs/inventories/v3.5.0-delta-ledger.md --check

Exit 0 = ledger written/current, 1 = mismatch or unclassified item, 2 = bad input.
"""

from __future__ import annotations

import argparse
import collections
import difflib
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tooling

REPO = tooling.REPO
TOOLS = tooling.TOOLS
BIN = tooling.BIN
DEFAULT_OLD_DLL = (
    Path.home() / ".cache/zdtd-scratch/sdtd_v340/7DaysToDieServer_Data/Managed/Assembly-CSharp.dll"
)
DEFAULT_NEW_DLL = (
    Path.home() / ".cache/zdtd-scratch/sdtd_v350/7DaysToDieServer_Data/Managed/Assembly-CSharp.dll"
)
DEFAULT_OLD_DUMPS = REPO / "il/full-v3.4.0"
DEFAULT_NEW_DUMPS = REPO / "il/full-v3.5.0"
DEFAULT_REPORT = REPO / "workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md"


@dataclass(frozen=True)
class Item:
    lens: str
    kind: str
    type_name: str
    member: str
    old: str
    new: str
    detail: str = ""


# ---------------------------------------------------------------------------
# Lens extraction


def run_tool(exe: str, *args: str) -> str:
    rc, out, err = tooling.run_mono(exe, *args)
    if rc != 0:
        raise RuntimeError(f"{exe} failed ({rc}): {err.strip()[:400]}")
    return out


def list_tool(tool: str, dll: Path, out: Path) -> str:
    if not out.is_file():
        run_tool(tool, str(dll), str(out))
    return out.read_text(encoding="utf-8", errors="replace")


def parse_surface(text: str) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith("| ") or line.startswith(("| Type", "|---")):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 7:
            continue
        rows[cells[0]] = " | ".join(cells[1:])
    return rows


def parse_methods(text: str) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if "::" not in line:
            continue
        head, _, params = line.partition("(")
        rows[head] = params.rstrip(")")
    return rows


def parse_enums(text: str) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in text.splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            rows[key.strip()] = value.strip()
    return rows


def diff_map(old: dict[Any, str], new: dict[Any, str]) -> list[tuple[str, Any, Any, Any]]:
    out: list[tuple[str, Any, Any, Any]] = []
    for key in sorted(set(old) | set(new), key=str):
        if key not in old:
            out.append(("+", key, "", new[key]))
        elif key not in new:
            out.append(("-", key, old[key], ""))
        elif old[key] != new[key]:
            out.append(("~", key, old[key], new[key]))
    return out


BODY_LINE = re.compile(r"^ ([+~-]) (\S.*)$")


def parse_bodies(text: str) -> list[tuple[str, str, str, str, str, str, str]]:
    """kind, type, sig, old_hash, old_il, new_hash, new_il."""
    rows: list[tuple[str, str, str, str, str, str, str]] = []
    for line in text.splitlines():
        if not line.startswith((" + ", " - ", " ~ ")):
            continue
        kind = line[1]
        rest = line[3:]
        if kind == "~":
            oldp, newp = rest.rsplit(" -> ", 1)
            btab_old, oldil = oldp.rsplit("\t", 1)
            left, oldhash = btab_old.rsplit(" ", 1)
            btab_new, newil = newp.rsplit("\t", 1)
            newhash = btab_new.strip()
            typ, _, sig = left.partition("::")
            rows.append((kind, typ, sig, oldhash, oldil.strip(), newhash, newil.strip()))
        else:
            btab, il = rest.rsplit("\t", 1)
            left, hashv = btab.rsplit(" ", 1)
            typ, _, sig = left.partition("::")
            if kind == "+":
                rows.append((kind, typ, sig, "", "-", hashv, il.strip()))
            else:
                rows.append((kind, typ, sig, hashv, il.strip(), "", "-"))
    return rows


# ---------------------------------------------------------------------------
# IL dump index and machine fingerprints


@dataclass(frozen=True)
class MethodBody:
    il: int
    text: str


def strip_generics(t: str) -> str:
    out = ""
    depth = 0
    for ch in t:
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif depth == 0:
            out += ch
    return out


def norm_type(t: str) -> str:
    t = strip_generics(t).replace(" ", "")
    t = re.sub(r"\[[^\]]*\]", "[]", t)
    return re.split(r"[/.]", t)[-1]


def split_params(s: str) -> list[str]:
    if not s.strip():
        return []
    out: list[str] = []
    depth = 0
    cur = ""
    for ch in s:
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif ch == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        cur += ch
    out.append(cur)
    return out


def param_types(params: str, named: bool) -> tuple[str, ...]:
    res: list[str] = []
    for p in split_params(params):
        p = p.strip()
        t = p.rsplit(" ", 1)[0] if named and " " in p else p
        res.append(norm_type(t))
    return tuple(res)


def index_dumps(root: Path) -> dict[tuple[str, str, tuple[str, ...]], list[MethodBody]]:
    idx: dict[tuple[str, str, tuple[str, ...]], list[MethodBody]] = collections.defaultdict(list)
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            if not f.endswith(".il.txt"):
                continue
            path = os.path.join(dp, f)
            lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
            cur_key: tuple[str, str, tuple[str, ...]] | None = None
            cur_il = 0
            buf: list[str] = []
            for ln in lines:
                m = re.match(r"^// (.*?)::(.*?) IL=(\d+)$", ln)
                if m:
                    if cur_key is not None:
                        idx[cur_key].append(MethodBody(cur_il, "\n".join(buf)))
                    typ, rest, cur_il = m.group(1), m.group(2), int(m.group(3))
                    mm = re.match(r"^(.*?)\((.*)\)$", rest)
                    method, params = (mm.group(1), mm.group(2)) if mm else (rest, "")
                    cur_key = (typ, method, param_types(params, True))
                    buf = []
                elif cur_key is not None and not ln.startswith("// ====") and ln.strip():
                    buf.append(ln)
            if cur_key is not None:
                idx[cur_key].append(MethodBody(cur_il, "\n".join(buf)))
    return idx


def body_key(sig: str) -> tuple[str, str, tuple[str, ...]]:
    s = sig.split(" ", 1)[1]
    m = re.match(r"^(.*?)::(.*?)\((.*)\)$", s)
    assert m is not None, sig
    decl, method, params = m.groups()
    leaf = decl.split("/")[-1].split(".")[-1]
    return (leaf, method, param_types(params, False))


INSTR = re.compile(r"^IL_[0-9A-Fa-f]+: (\S+)(?: (.*))?$")


def instructions(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for ln in text.splitlines():
        m = INSTR.match(ln)
        if m:
            out.append((m.group(1), m.group(2) or ""))
    return out


def find_body(rows: list[MethodBody], il: str | None) -> str:
    want = il.strip() if il else ""
    if want and want != "-":
        for body in rows:
            if str(body.il) == want:
                return body.text
    if rows:
        return rows[0].text
    return ""


BR_ANY = re.compile(r"^(b\w*(\.un)?|leave|switch)(\.s)?$")


def norm_ins(op: str, arg: str) -> str:
    if BR_ANY.match(op):
        return (op[:-2] if op.endswith(".s") else op) + " *"
    if op.startswith(("ldloc", "stloc", "ldloca")):
        return op.split(".")[0] + " *"
    if op.startswith("ldc.i4"):
        if op == "ldc.i4":
            return "ldc " + arg
        if op == "ldc.i4.m1":
            return "ldc -1"
        if op == "ldc.i4.s":
            return "ldc " + arg
        return "ldc " + op.split(".")[-1]
    return op + (" " + arg if arg else "")


GEN_RE = re.compile(
    r"<>c|<>f__AnonymousType|DisplayClass|<[^>]+>d__\d+|"
    r"<[^>]+>g__|\bb__\d+_\d+|PostfixBurstDelegate|BurstDirectCall|"
    r"_0000B[0-9A-F]+|__JobReflectionRegistrationOutput__|"
    r"UnitySourceGeneratedAssemblyMonoScriptTypes|__StaticArrayInitTypeSize"
)


def is_generated_type(typ: str) -> bool:
    return bool(GEN_RE.search(typ))


def record_boilerplate(typ: str, sig: str) -> bool:
    if "Services.Analytics.GameLog.PlatformLoginResult" not in typ:
        return False
    method = sig.split("::")[-1].split("(")[0]
    return method in {
        "Equals",
        "GetHashCode",
        "ToString",
        "PrintMembers",
        "op_Equality",
        "op_Inequality",
        "<Clone>$",
        "get_EqualityContract",
        ".ctor",
    }


def diff_renames_only(oi: list[tuple[str, str]], ni: list[tuple[str, str]]) -> bool:
    if not oi and not ni:
        return False

    def canon(ins: list[tuple[str, str]]) -> list[str]:
        out = []
        for op, arg in ins:
            if BR_ANY.match(op):
                out.append((op[:-2] if op.endswith(".s") else op) + " *")
            else:
                arg2 = "<GEN>" if GEN_RE.search(arg) else arg
                out.append(op + (" " + arg2 if arg2 else ""))
        return out

    if canon(oi) == canon(ni):
        return oi != ni
    # Allow branch encoding changes only (branches already normalized) and
    # pure generated-name add/deletes in sequences around the same call.
    co, cn = canon(oi), canon(ni)
    sm = difflib.SequenceMatcher(None, co, cn, autojunk=False)
    changed = False
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        changed = True
        for x in co[i1:i2] + cn[j1:j2]:
            if "<GEN>" not in x:
                return False
    return changed


LOG_RE = re.compile(
    r"Log::|System\.String::Format|System\.String::Concat|SdtdErrorCodes|"
    r"Object::ToString|Int32::ToString|Int64::ToString|Boolean::ToString|"
    r"Exception::ToString|System\.Nullable`1<SdtdErrorCodes>"
)
LOG_CALL_RE = re.compile(
    r"Log::(Error|Exception|Warning|Out|Info|Debug|ExceptionFormat|LogCallback)|UnityEngine\.Debug::"
)
ERROR_CODE_RE = re.compile(r"SdtdErrorCodes|Log::Exception")
SAFE_OPS = re.compile(
    r"^(ldarg|ldloc|ldarga|ldloca|ldc|ldnull|ldstr|ldsfld|ldfld|ldflda|box|unbox|"
    r"newarr|dup|pop|stelem|ldelem|nop|castclass|initobj|isinst|conv|add|sub|mul|"
    r"div|rem|neg|not|and|or|xor|shl|shr|ceq|cgt|clt|sizeof|ldtoken|stloc|stfld|"
    r"stsfld|starg)"
)


def is_log_hunk(i1: int, i2: int, j1: int, j2: int, o: list[str], n: list[str]) -> bool:
    lo, hi = max(0, i1 - 16), min(len(o), i2 + 16)
    lj, hj = max(0, j1 - 16), min(len(n), j2 + 16)
    win = o[lo:hi] + n[lj:hj]
    if not any(LOG_RE.search(x) for x in win):
        return False
    changed = o[i1:i2] + n[j1:j2]
    has_log = any(LOG_RE.search(x) for x in changed)
    for x in changed:
        op = x.split(" ", 1)[0]
        if LOG_RE.search(x):
            continue
        if BR_ANY.match(op):
            if has_log:
                continue
            return False
        if SAFE_OPS.match(op):
            continue
        if op in ("call", "callvirt", "newobj") and (
            "::get_" in x or "ToString" in x or "String::Format" in x
        ):
            continue
        return False
    return True


def log_fingerprint(oi: list[tuple[str, str]], ni: list[tuple[str, str]]) -> str:
    """Return 'error-code', 'message' or '' for a logging-only body diff."""
    o = [norm_ins(op, arg) for op, arg in oi]
    n = [norm_ins(op, arg) for op, arg in ni]
    if o == n:
        return ""
    sm = difflib.SequenceMatcher(None, o, n, autojunk=False)
    hunks = [x for x in sm.get_opcodes() if x[0] != "equal"]
    if not hunks:
        return ""
    if all(is_log_hunk(i1, i2, j1, j2, o, n) for _tag, i1, i2, j1, j2 in hunks):
        text = "\n".join(arg for _op, arg in oi + ni)
        return "error-code" if ERROR_CODE_RE.search(text) else "message"
    # Fallback: same non-log calls/fields and at least one Log call in the diff.
    text = "\n".join(arg for _op, arg in oi + ni)
    if not LOG_CALL_RE.search(text):
        return ""

    def nonlog(ins: list[tuple[str, str]]) -> list[str]:
        out = []
        for op, arg in ins:
            if op in {
                "call",
                "callvirt",
                "newobj",
                "ldfld",
                "stfld",
                "ldsfld",
                "stsfld",
                "ldflda",
                "stflda",
            } and not LOG_RE.search(arg):
                out.append(op + " " + arg)
        return out

    if nonlog(oi) == nonlog(ni):
        return "error-code" if ERROR_CODE_RE.search(text) else "message"
    return ""


def changed_signature_propagation(
    oi: list[tuple[str, str]], ni: list[tuple[str, str]], changed_sigs: set[tuple[str, str]]
) -> bool:
    """True when the only non-stack change is a call to a changed signature."""

    def calls(ins: list[tuple[str, str]]) -> list[tuple[str, str]]:
        out = []
        for op, arg in ins:
            if op in {"call", "callvirt", "newobj"}:
                out.append((op, arg))
        return out

    co, cn = calls(oi), calls(ni)
    if len(co) != len(cn):
        return False
    changed = False
    for (_oop, oarg), (_nop, narg) in zip(co, cn, strict=True):
        if oarg == narg:
            continue
        changed = True
        # same declaring type/method, new signature has extra parameter(s)
        om = re.match(r"^(.*?::)([^(]+)\((.*)\)$", oarg)
        nm = re.match(r"^(.*?::)([^(]+)\((.*)\)$", narg)
        if not om or not nm:
            return False
        if om.group(1) != nm.group(1) or om.group(2) != nm.group(2):
            return False
        op = om.group(3)
        np = nm.group(3)
        if not np.startswith(op + ","):
            return False
        decl_type = om.group(1)[:-2]
        if (decl_type, om.group(2)) not in changed_sigs:
            return False
    if not changed:
        return False

    # Only stack preparation (an added ldnull argument) may differ besides the
    # changed call operands; branches and local renumbering are normalized.
    def ops(ins: list[tuple[str, str]]) -> list[str]:
        out = []
        for op, arg in ins:
            if op in {"call", "callvirt", "newobj"}:
                continue
            if op == "ldnull":
                continue
            out.append(norm_ins(op, arg))
        return out

    return ops(oi) == ops(ni)


# ---------------------------------------------------------------------------
# Classification maps

COMPILER_HOME = "compiler-generated (type/method name matches <>c, <...>d__N, <>c__DisplayClass, b__N_M, g__N_M, $BurstDirectCall, PostfixBurstDelegate, __JobReflectionRegistrationOutput__); state-machine/closure/renumber only"
CLIENT_UI = "client-only (docs/meta/out-of-scope-surface.md: Client UI (XUi / NGUI); docs/meta/client-side-surface.md; no dedicated call path)"
CLIENT_RENDER = (
    "client-only (docs/meta/out-of-scope-surface.md: Client render / mesh; no dedicated call path)"
)
CLIENT_INPUT = (
    "client-only (docs/meta/out-of-scope-surface.md: Input (client); no dedicated call path)"
)
CLIENT_PLATFORM = "client-only (docs/admin/platform-auth.md §4 and docs/meta/out-of-scope-surface.md Platform SDK wrappers; client lobby/rich presence, no dedicated call path)"
CLIENT_BROWSER = "client-only (docs/admin/server-browser-prefabs.md §5 client-browser-only; no dedicated call path)"
CLIENT_LOCAL = "client-only (docs/meta/client-side-surface.md local-player/local-UI surface; docs/meta/out-of-scope-surface.md Client UI/Input; no dedicated call path)"
CLIENT_DISCORD = "client-only (docs/meta/residuals.md Discord GameSDK closed: IsDedicatedServer gates, no dedicated activity; docs/meta/out-of-scope-surface.md Discord GameSDK)"
CLIENT_DEBUG = "client-only (debug utility; docs/meta/out-of-scope-surface.md utility/debug surface, no dedicated simulation path)"
DECL_ONLY = "declaration-only (interface/delegate method has no IL body; signature lens)"


# type key -> (classification category, home / rule)
def type_home(typ: str, ns: str = "") -> tuple[str, str] | None:
    if is_generated_type(typ) or is_generated_type(ns):
        return ("compiler-generated", COMPILER_HOME)
    full = typ if not ns or ns == "-" else ns + "." + typ
    leaf = typ.split("/")[-1].split(".")[-1]
    # explicit full/leaf prefixes
    if full.startswith("Platform.Kraken") or (
        leaf
        in {
            "Api",
            "Factory",
            "User",
            "UserIdentifierKraken",
            "AuthTicketDelegate",
            "IKrakenLoginTicketProvider",
            "PsnLoginTicketProvider",
            "SteamLoginTicketProvider",
            "XblLoginTicketProvider",
        }
        and ns.startswith("Platform.Kraken")
    ):
        return (
            "documented: platform",
            "docs/social/twitch-integration.md §3 (Kraken backend; dedicated skips Factory.CreateInstances); docs/admin/platform-auth.md V3.5.0 platform delta",
        )
    analytics_leaves = {
        "HardwareInfoEventData",
        "HeartbeatEventData",
        "PlatformLoginResult",
        "PlatformLoginsEventData",
        "KrakenAuthEventData",
        "LoggerEventData",
        "DuplicateServerSessionEventData",
        "PlayerDeathEventData",
        "PlayerPerkProgressionEventData",
        "PlayerJoinServerEventData",
        "QuestAddedEventData",
        "QuestProgressionEventData",
        "ServerStartEventData",
        "ToolBeltUsageEventData",
        "CosmeticUsageEventData",
        "StatsData",
        "BaseEventData",
        "ContextDataType",
        "ChangeTypes",
        "GenderType",
        "EventTypes",
        "Helper",
    }
    if full.startswith("Services.Analytics") or (
        leaf in analytics_leaves
        and (
            "Analytics" in (full + ns)
            or leaf
            in {
                "HardwareInfoEventData",
                "HeartbeatEventData",
                "ContextDataType",
                "ChangeTypes",
                "GenderType",
            }
        )
    ):
        return (
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.2b (analytics payload DTOs and GameLog records)",
        )
    # explicit leaves that lose their nesting on the FullSurface row
    if leaf in {"ActiveConditionData", "StatsData"}:
        return (
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.2b (ToolBeltUsage/PlayerState DTOs)",
        )
    if leaf in {"EntitlementSetEnum"}:
        return (
            "documented: content",
            "docs/content/sdcs-character-gear.md §9.2 (cosmetic entitlement sets)",
        )
    if leaf in {"GameInfoString"}:
        return (
            "documented: wire",
            "docs/admin/server-browser-prefabs.md §1 (GameInfoString.SessionId=20)",
        )
    if leaf in {
        "AuthTicketDelegate",
        "IKrakenLoginTicketProvider",
        "PsnLoginTicketProvider",
        "SteamLoginTicketProvider",
        "XblLoginTicketProvider",
    }:
        return (
            "documented: platform",
            "docs/social/twitch-integration.md §3 (Kraken login ticket providers); docs/admin/platform-auth.md V3.5.0 platform delta",
        )
    if leaf in {"Cells`1"}:
        return (
            "documented: world",
            "docs/world/save-region.md §2 (Prefab/Cells read error migration)",
        )
    if leaf in {"DialogActionAddBuff"}:
        return (
            "documented: content",
            "docs/content/npc-dialog.md (DialogActionAddBuff; AddBuff signature propagation)",
        )
    if leaf in {"NewsSourceRfs", "NewsSource", "NewsSourceWww"}:
        return (
            "client-only",
            "client-only (docs/meta/out-of-scope-surface.md Platform services / store / news; client news feed, no dedicated call path)",
        )
    if leaf in {"MeshGeneratorPrefab"}:
        return (
            "documented: world",
            "docs/world/light-mesh-water.md (mesh generator; error-log migration)",
        )
    if leaf in {"PrefabManager"} or full.startswith("WorldGenerationEngineFinal."):
        return ("documented: world", "docs/world/world-generation.md §3.5 (RWG prefab/stamp paths)")
    if leaf in {"TileEntityCollector"}:
        return (
            "documented: gameplay",
            "docs/gameplay/tile-entities-power.md §4.6 (collector stream tail; error migration)",
        )
    if leaf in {"MinScript"}:
        return (
            "documented: content",
            "docs/content/minevents.md / docs/meta/dedicated-misc-systems.md (miniscript; error migration)",
        )
    if leaf in {"ModEventAbs`1"}:
        return (
            "documented: admin/analytics",
            "docs/loop/managers.md §2 (ModEvents lifecycle; error migration)",
        )
    if leaf in {"ProfilerGameUtils"}:
        return (
            "documented: admin/analytics",
            "docs/meta/dedicated-misc-systems.md (profiler utility; AddBuff propagation)",
        )
    if leaf in {"AdminTools"}:
        return (
            "documented: admin/analytics",
            "docs/admin/webserver.md / docs/meta/dedicated-misc-systems.md (admin tooling; error migration)",
        )
    if leaf in {"WorldInfo"} or leaf in {"Utils"}:
        return (
            "documented: admin/analytics",
            "docs/meta/dedicated-misc-systems.md (utility/world info; error migration)",
        )
    if leaf.startswith(("XUi", "Binding")) or leaf in {
        "ParsingMethodCache",
        "LocalPlayerUI",
        "NGuiUIFollowTarget",
        "DynamicUIAtlasTools",
        "TextureUtils",
        "TextureAtlasBlocks",
        "VoxelMesh",
        "VoxelMeshTerrain",
        "ControllerDebugMacros",
        "Morphable",
        "MumblePositionalAudio",
        "PNG2TGA",
        "IItemStackController",
    }:
        return ("client-only", CLIENT_UI)
    if leaf in {"PlayerMoveController", "EntityPlayerLocal", "LocalPlayerUI"}:
        return ("client-only", CLIENT_LOCAL)
    if leaf.startswith("ItemActionEntry"):
        return ("client-only", CLIENT_UI)
    if leaf.startswith("Discord"):
        return ("client-only", CLIENT_DISCORD)
    if leaf.startswith("NetPackage"):
        return ("documented: wire", "docs/network/protocol-packages.md (package body/census)")
    if leaf.startswith("NetConnection"):
        return ("documented: wire", "docs/network/network.md §4 (transport/framing; log migration)")
    if leaf.startswith("ConsoleCmd"):
        return (
            "documented: console",
            "docs/admin/console-commands.md §2/§7 (command dispatch/index)",
        )
    # exact/prefix rules
    rules: list[tuple[tuple[str, ...], str, str]] = [
        (
            ("ChunkCluster",),
            "documented: world",
            "docs/world/world-chunks.md §5 (regeneration diagnostics); §4.0b for chunk lifecycle",
        ),
        (
            ("ChunkManager",),
            "documented: world",
            "docs/world/world-chunks.md §4.0.1 and §5; docs/world/chunk-providers.md §3.2",
        ),
        (
            ("ChunkProviderGenerateWorld", "ChunkProviderGenerateWorldFromRaw"),
            "documented: world",
            "docs/world/chunk-providers.md §3.1-3.2, §4.1",
        ),
        (
            ("Chunk", "ChunkSnapshotUtil", "ChunkRegenerationState", "ChunkState"),
            "documented: world",
            "docs/world/world-chunks.md §4.0b/§5; docs/world/save-region.md §1.2/§2",
        ),
        (
            ("WorldState",),
            "documented: world",
            "docs/world/save-region.md §1.1b (main.ttw header codec)",
        ),
        (
            ("EntityCreationData",),
            "documented: world",
            "docs/world/save-region.md §1.2 (entity record error path)",
        ),
        (
            ("Prefab", "PrefabData", "PrefabInsideDataFile", "EventPrefabs"),
            "documented: world",
            "docs/world/chunk-providers.md §3.5 (prefab load/save error migration)",
        ),
        (
            ("SleeperVolume", "RegionFileV1"),
            "documented: world",
            "docs/world/save-region.md §1.2/§2 (chunk/sleeper/region error paths)",
        ),
        (
            ("TileEntityComposite",),
            "documented: gameplay",
            "docs/gameplay/tile-entities-power.md §2.2 (composite save error log)",
        ),
        (
            ("WorldDecoratorBlocksFromBiome", "DecoObject"),
            "documented: world",
            "docs/world/chunk-providers.md §3.3 (decoration error paths)",
        ),
        (
            ("World",),
            "documented: world",
            "docs/world/world-chunks.md §4.0b (unload/transform-pool cleanup); docs/world/save-region.md §2 (volume reads)",
        ),
        (
            (
                "WorldGenerationEngineFinal.Path",
                "WorldGenerationEngineFinal.PathingUtils",
                "WorldGenerationEngineFinal.RawStamp",
                "WorldGenerationEngineFinal.StampManager",
                "WorldGenerationEngineFinal.StreetTile",
                "WorldGenerationEngineFinal.WorldBuilder",
                "Path",
                "PathingUtils",
                "RawStamp",
                "StampManager",
                "StreetTile",
                "WorldBuilder",
            ),
            "documented: world",
            "docs/world/world-generation.md §3.2/§3.5/§3.6 (RWG bodies unchanged; Burst stubs/log format only)",
        ),
        (
            ("EntityVehicle", "Vehicle", "VehicleManager"),
            "documented: gameplay",
            "docs/gameplay/vehicles-drones-turrets.md §4.2 (Vehicle model / horn triggers) and §7",
        ),
        (
            ("TraderDoorController", "TEFeatureDoor"),
            "documented: gameplay",
            "docs/gameplay/tile-entities-power.md TEFeatureDoor honk-open; docs/gameplay/vehicles-drones-turrets.md §4.2",
        ),
        (
            (
                "EntityDrone",
                "DroneManager",
                "DroneWeapons",
                "TurretTracker",
                "HealBeamWeapon",
                "Weapon",
            ),
            "documented: gameplay",
            "docs/gameplay/vehicles-drones-turrets.md §5-§6 (drones/turrets)",
        ),
        (
            ("EntityBuffs", "BuffValue"),
            "documented: gameplay",
            "docs/gameplay/buffs.md §2-§3 (buff lifecycle/network sync; AddBuff instigatorItemName)",
        ),
        (
            ("EntityPlayer",),
            "documented: gameplay",
            "docs/admin/server-lifecycle.md §7.2 (player_death payload); docs/network/protocol-packages.md §1.5.0",
        ),
        (
            (
                "EntityAlive",
                "Entity",
                "Explosion",
                "ExplosionDamageArea",
                "HazardDamageController",
                "BossGroup",
                "ElectricWireController",
            ),
            "documented: gameplay",
            "docs/gameplay/buffs.md §3 (AddBuff signature propagation)",
        ),
        (
            (
                "Block",
                "BlockElectricWire",
                "BlockHazard",
                "BlockShapeModelEntity",
                "BlockShapeNew",
                "BlockVendingMachine",
            ),
            "documented: world",
            "docs/world/blocks.md §Light opacity and window shapes; docs/gameplay/buffs.md §3 (AddBuff propagation)",
        ),
        (
            ("Inventory",),
            "documented: gameplay",
            "docs/gameplay/items.md §6 (inventory containers and ToolBelt usage logging)",
        ),
        (
            (
                "ItemAction",
                "ItemActionAttack",
                "ItemActionCatapult",
                "ItemActionEat",
                "ItemActionLauncher",
                "ItemClassHeldEntity",
                "ItemActionDataZoom",
            ),
            "documented: gameplay",
            "docs/gameplay/items.md §4.2/§5/§6 (item action contract; launcher/bow; eat)",
        ),
        (
            ("LootContainer", "LootFromXml"),
            "documented: gameplay",
            "docs/gameplay/loot-economy.md §7b (LootFromXml loader) and §2 (container lifecycle); docs/gameplay/buffs.md §3",
        ),
        (
            (
                "MinEventActionAddBuff",
                "MinEventActionDamage",
                "MinEventActionResetProgression",
                "MinEventActionSetProgressionLevel",
            ),
            "documented: content",
            "docs/content/minevents.md §7.0b/§7.1 (MinEvent leaves)",
        ),
        (
            (
                "GameEvent",
                "GameEventManager",
                "HomerunData",
                "ActionAddBuff",
                "ActionAddRandomBuff",
                "ActionAddSkillPoints",
                "ActionDestroySafeZone",
                "ActionDropHeldItem",
                "ActionReplaceBuff",
                "ActionResetPlayerData",
                "ActionSpawnEntity",
            ),
            "documented: content",
            "docs/content/game-events.md §3/§7 and docs/gameplay/progression.md V3.5.0 code delta",
        ),
        (
            (
                "ObjectiveEntityKill",
                "Quest",
                "QuestEventManager",
                "QuestJournal",
                "QuestsFromXml",
                "Challenge",
            ),
            "documented: content",
            "docs/content/quests-challenges.md §3/§5/§6 (objective parameters, quest lifecycle)",
        ),
        (
            ("Progression", "ProgressionValue"),
            "documented: gameplay",
            "docs/gameplay/progression.md §4 (respec/GetAllTimeSkillPointSpent V3.5.0 code delta)",
        ),
        (
            ("PlayerEntityStats",),
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.2b (PlayerStateEventData active conditions)",
        ),
        (
            (
                "CosmeticSets",
                "EntitlementAddressablesMaps",
                "Platform.Steam.DownloadableContentValidator",
            ),
            "documented: content",
            "docs/content/sdcs-character-gear.md §9.2 (cosmetic sets, entitlement enums/prefixes)",
        ),
        (
            ("SDCS", "SDCSUtils", "CharacterConstructUtils", "SkinToneTable", "RaceSkinTones"),
            "documented: content",
            "docs/content/sdcs-character-gear.md §4.2/§6 (skin tone table and base material paths)",
        ),
        (
            (
                "Twitch",
                "TwitchEntitlementManager",
                "TwitchManager",
                "TwitchDropAvailabilityManager",
            ),
            "documented: social",
            "docs/social/twitch-integration.md §3-§4",
        ),
        (
            (
                "ConsoleCmdLogChunkGenerationDebugInfo",
                "ConsoleCmdLogFellThroughWorldDebugInfo",
                "ConsoleCmd",
                "SdtdConsole",
                "TelnetConnection",
            ),
            "documented: console",
            "docs/admin/console-commands.md §2/§3 (lcg replaces ftw; dispatch/telnet)",
        ),
        (
            (
                "GameEntrypoint",
                "GameManager",
                "ConnectionManager",
                "Services.Analytics",
                "Services.Analytics.Helper",
                "GamePrefs",
            ),
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.2b/§7.3/§7.4; §1 lifecycle",
        ),
        (
            (
                "Platform.PlatformConfiguration",
                "Platform.PlatformManager",
                "Platform.EPlatformIdentifierExtensions",
                "AuthorizationManager",
                "AuthorizerAbs",
                "Platform.IUserClient",
                "IUserClient",
                "Platform.EOS.UserBase",
                "UserBase",
                "Platform.MultiPlatform.User",
                "Platform.Local.User",
                "Platform.Steam.User",
                "Platform.Steam.UserIdentifierSteam",
                "TitleStorageOverridesManager",
                "TSOverrides",
                "EPlatformIdentifier",
                "UserIdentifierSteam",
                "DeviceGamePrefs",
            ),
            "documented: platform",
            "docs/admin/platform-auth.md §1-§4 and V3.5.0 platform delta",
        ),
        (
            (
                "Platform.EOS.SessionsClient",
                "SessionsClient",
                "SessionGrouping",
                "SessionsGroup",
                "SessionsResult",
                "IpPortEqualityComparer",
                "ServerInfoCache",
            ),
            "client-only",
            CLIENT_BROWSER
            + " (Sessions.Duplicate event also docs/admin/server-lifecycle.md §7.2b)",
        ),
        (
            ("GameServerInfo", "ServerInformationTcpProvider"),
            "documented: admin/analytics",
            "docs/admin/server-browser-prefabs.md §1-§2 (server-info store / TCP info port; error and dedup helpers)",
        ),
        (
            ("Platform.LAN.LANMasterServerAnnouncer", "LANMasterServerAnnouncer"),
            "documented: admin/analytics",
            "docs/admin/server-browser-prefabs.md §4 (LAN server advertisement; log/error migration)",
        ),
        (
            (
                "Platform.Steam.JoinSessionGameInviteListener",
                "JoinSessionGameInviteListener",
                "Platform.Steam.LobbyHost",
                "LobbyHost",
                "Platform.Steam.RichPresence",
                "RichPresence",
            ),
            "client-only",
            CLIENT_PLATFORM,
        ),
        (
            (
                "Platform.EOS.AntiCheat",
                "AntiCheatClientCS",
                "AntiCheatCommon",
                "AntiCheatServer",
                "AntiCheatEncryptionAuthClient",
            ),
            "documented: platform",
            "docs/admin/platform-auth.md §4 (EAC/EOS managed wrappers; error-log migration)",
        ),
        (
            (
                "Platform.EOS.Api",
                "Platform.DeviceGamePrefs",
                "Platform.Local.RemoteFileStorage",
                "Platform.PlatformApplicationManager",
                "Platform.PlatformUserManager",
                "Platform.Steam.AchievementManager",
                "Platform.LAN",
            ),
            "documented: platform",
            "docs/admin/platform-auth.md §4 (platform wrappers; log migration)",
        ),
        (
            (
                "DatabaseWithFixedDS",
                "DebugWrapper",
                "ReadScope",
                "ReadWriteScope",
                "DynamicProperties",
                "GameIO",
                "SaveDataManager",
                "SaveDataPrefsFile",
                "SaveDataMergedPlatformSaveGameIOProvider",
                "UserDataManagement",
                "NameIdMapping",
                "ThreadManager",
                "ThreadedFileWriterQueue",
                "GameStartupHelper",
                "ReflectionHelpers",
                "Tet",
                "GameObjectPool",
                "GameObjectPool",
            ),
            "documented: admin/platform",
            "docs/world/save-region.md §1/§2 and docs/meta/dedicated-misc-systems.md (logging/error-code migration)",
        ),
        (
            (
                "Webserver",
                "Web",
                "SseClient",
                "SseHandler",
                "ApiHandler",
                "SessionHandler",
                "EntityFilterList",
                "AbsRestApi",
                "AbsEvent",
                "LogBuffer",
            ),
            "documented: console",
            "docs/admin/webserver.md (HTTP admin surface; LogCallback LoggerData migration)",
        ),
        (
            ("ModManager", "Mod", "XmlFile", "XmlPatcher", "XmlPatchMethods"),
            "documented: console",
            "docs/admin/mod-loading.md §5 (mod/XML pipeline; Log.Exception error-code migration)",
        ),
        (
            ("SandboxOptionManager", "GamePrefs"),
            "documented: admin/analytics",
            "docs/admin/sandbox-options.md §4 (sandbox option bridge; AddBuff propagation)",
        ),
        (
            ("StockFileHashes",),
            "data-only",
            "data-only constant (StockFileHashes embedded stock-file hash table regenerated; docs/admin/server-browser-prefabs.md §1 uses StockFiles)",
        ),
        (("Inventory",), "documented: gameplay", "docs/gameplay/items.md §6"),
        (
            (
                "XUi",
                "Binding",
                "ParsingMethodCache",
                "LocalPlayerUI",
                "NGuiUIFollowTarget",
                "DynamicUIAtlasTools",
                "TextureUtils",
                "TextureAtlasBlocks",
                "VoxelMesh",
                "VoxelMeshTerrain",
            ),
            "client-only",
            CLIENT_UI,
        ),
        (
            (
                "ItemActionEntryAssemble",
                "ItemActionEntryEquip",
                "ItemActionEntryRepair",
                "ItemActionEntryScrap",
            ),
            "client-only",
            CLIENT_UI,
        ),
        (
            ("PlayerMoveController", "EntityPlayerLocal", "LocalPlayerUI"),
            "client-only",
            CLIENT_LOCAL,
        ),
        (
            ("ControllerDebugMacros", "Morphable", "MumblePositionalAudio", "NGuiUIFollowTarget"),
            "client-only",
            CLIENT_RENDER,
        ),
        (
            ("PNG2TGA",),
            "client-only",
            "client-only (client/editor texture conversion utility; docs/meta/out-of-scope-surface.md Utility / collections / infra; no dedicated simulation call path)",
        ),
        (
            ("SDF.SdfFile", "SdfFile"),
            "documented: world",
            "docs/world/world-generation.md §7 (SDF settings file format; error migration)",
        ),
        (
            ("DiscordManager", "DiscordSettings", "DiscordUserSettingsManager", "PresenceManager"),
            "client-only",
            CLIENT_DISCORD,
        ),
        (
            ("TransformDebug", "ConsoleCmdTransformDebug"),
            "documented: console",
            "docs/admin/console-commands.md §2/§7 (transformdebug toggles TransformDebug.IsEnabled; no simulation change)",
        ),
        (
            (
                "EAIManager",
                "EntityFallingBlock",
                "EntityFallingBlocks",
                "PowerManager",
                "MeshDataManager",
                "JobBatch",
                "JobState",
            ),
            "documented: world",
            "docs/world/world-chunks.md §3/§6 and docs/gameplay/tile-entities-power.md §3 (AI/power/falling; logging only)",
        ),
        (("SimpleMeshFile",), "client-only", CLIENT_RENDER),
    ]
    for keys, cat, home in rules:
        for k in keys:
            if (
                full == k
                or typ == k
                or leaf == k
                or full.startswith(k + ".")
                or typ.startswith(k + "/")
                or (k.endswith(".") and full.startswith(k))
            ):
                return (cat, home)
    return None


# explicit method-level overrides: substring of sig -> (cat, home)
def method_override(typ: str, sig: str) -> tuple[str, str] | None:
    s = sig
    if (
        "LogCurrentChunkRegenerationState" in s
        or "UpdateRegenerationState" in s
        or "SecondsSinceChunk" in s
    ):
        return (
            "documented: world",
            "docs/world/world-chunks.md §5 (chunk regeneration diagnostics)",
        )
    if "UpdateRegenerationDiagnostic" in s or "RegenerateChunk" in s:
        return (
            "documented: world",
            "docs/world/world-chunks.md §5 (chunk regeneration diagnostics)",
        )
    if "DetermineChunksToLoad" in s:
        return (
            "documented: world",
            "docs/world/world-chunks.md §4.0.1 (chunk streaming client algorithm)",
        )
    if "LogCurrentGenerationState" in s:
        return (
            "documented: world",
            "docs/world/chunk-providers.md §3.2 / docs/world/world-chunks.md §5",
        )
    if "DiagnosticGeneration" in s or "GenerateChunksThread" in s or "GenerateSingleChunk" in s:
        return (
            "documented: world",
            "docs/world/chunk-providers.md §3.2 (generation diagnostics on server thread)",
        )
    if "LogCurrentChunkGeneration" in s:
        return ("documented: world", "docs/world/chunk-providers.md §3.2 (end-chunk X/Z defect)")
    if (
        "GetNeedsCopyingDebugString" in s
        or "GetNeedsRegenerationDebugString" in s
        or "GetNeeds" in s
    ):
        return ("documented: world", "docs/world/world-chunks.md §5 (chunk debug strings)")
    if "FormatRegenerationLayers" in s:
        return (
            "documented: world",
            "docs/world/world-chunks.md §5 (replaced by GetNeeds*DebugString)",
        )
    if "LogCurrentChunkRegenerationState" in s:
        return ("documented: world", "docs/world/world-chunks.md §5")
    if "poolBlockEntityTransform" in s:
        return ("documented: world", "docs/world/world-chunks.md §4.0b (transform-pool cleanup)")
    if "UnloadWorld" in s:
        return (
            "documented: world",
            "docs/world/world-chunks.md §4.0b / docs/gameplay/tile-entities-power.md TEFeatureDoor honk-open",
        )
    if "SaveLoad" in s or "WorldState" in typ:
        return (
            "documented: world",
            "docs/world/save-region.md §1.1b (main.ttw header codec; IL 926 -> 922)",
        )
    if "ApplyToEntity" in s:
        return ("documented: world", "docs/world/save-region.md §1.2 (entity record error path)")
    if (
        "SetBlockEntityData" in s
        or "OnUnload" in s
        or "RemoveHonkController" in s
        or "CanHonkOpen" in s
        or "IsInOwnOrAllyLandClaim" in s
        or "OnDestroy" in s
        or "OnRemove" in s
    ):
        return (
            "documented: gameplay",
            "docs/gameplay/tile-entities-power.md TEFeatureDoor honk-open",
        )
    if (
        typ == "TraderDoorController"
        or typ == "EntityVehicle"
        or typ == "EntityDrone"
        or typ == "DroneManager"
    ):
        return (
            "documented: gameplay",
            "docs/gameplay/vehicles-drones-turrets.md §4.2/§5; docs/gameplay/tile-entities-power.md TEFeatureDoor honk-open",
        )
    if (
        "HornTrigger" in s
        or "ClearHornTriggers" in s
        or "UpdateHornActivation" in s
        or "UseHorn" in s
    ):
        return (
            "documented: gameplay",
            "docs/gameplay/vehicles-drones-turrets.md §4.2 (vehicle horn trigger model)",
        )
    if typ == "EntityBuffs":
        return (
            "documented: gameplay",
            "docs/gameplay/buffs.md §3 / docs/network/protocol-packages.md §1.5.0",
        )
    if typ.startswith("MinEventActionAddBuff") or ("EntityPlayer" in typ and "Kill" in s):
        return (
            "documented: wire",
            "docs/network/protocol-packages.md §1.5.0 (instigatorItemName writer/consumer); docs/content/minevents.md §7.1",
        )
    if (
        "NetPackageAddRemoveBuff" in typ
        or "AddBuff" in s
        or "AddBuffNetwork" in s
        or "RemoveBuffNetwork" in s
        or "SetBuff" in s
    ):
        return (
            "signature propagation",
            "docs/gameplay/buffs.md §3 and docs/network/protocol-packages.md §1.5.0 (instigatorItemName)",
        )
    if "ResetProgression" in s or "GetAllTimeSkillPoint" in s:
        return (
            "documented: gameplay",
            "docs/gameplay/progression.md V3.5.0 code delta (ResetProgression String arg; GetAllTimeSkillPointSpent)",
        )
    if typ.startswith("Progression"):
        return ("documented: gameplay", "docs/gameplay/progression.md V3.5.0 code delta")
    if "ObjectiveEntityKill" in typ or typ in {
        "Quest",
        "QuestEventManager",
        "QuestJournal",
        "QuestsFromXml",
        "Challenges.Challenge",
    }:
        return (
            "documented: content",
            "docs/content/quests-challenges.md §3/§5/§6 (V3.5.0 code delta)",
        )
    if typ.startswith("MinEventAction"):
        return ("documented: content", "docs/content/minevents.md §7.0b/§7.1")
    if typ.startswith("GameEvent"):
        if "AddSkillPoints" in typ or "ResetPlayerData" in typ:
            return (
                "documented: gameplay",
                "docs/gameplay/progression.md V3.5.0 code delta (GetAllTimeSkillPointSpent / ResetProgression String arg)",
            )
        if "DropHeldItem" in typ:
            return (
                "documented: gameplay",
                "docs/gameplay/items.md §6 (ToolBeltChangeType RemovedDropped instrumentation)",
            )
        if "AddBuff" in s:
            return (
                "signature propagation",
                "docs/gameplay/buffs.md §3 (AddBuff signature propagation)",
            )
        return (
            "documented: content",
            "docs/content/game-events.md §3/§7; docs/gameplay/buffs.md §3",
        )
    if "ItemActionLauncher" in typ or "ItemActionCatapult" in typ:
        return (
            "documented: gameplay",
            "docs/gameplay/items.md §4.2 (launcher/bow family; V3.5.0 display/equipment delta)",
        )
    if typ == "ItemActionEat" or typ == "Inventory":
        return (
            "documented: gameplay",
            "docs/gameplay/items.md §4.2/§6 (consumption and ToolBelt usage logging)",
        )
    if typ == "ItemActionAttack":
        return ("documented: gameplay", "docs/gameplay/combat-damage.md (V3.5.0 hit gating delta)")
    if typ == "PlayerEntityStats":
        return (
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.2b (PlayerStateEventData)",
        )
    if "GameEntrypoint" in typ:
        return (
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.2b (GameLog health check); docs/social/twitch-integration.md §3",
        )
    if typ == "GameManager":
        if "LogServerStartEventAnalytics" in s:
            return (
                "documented: admin/analytics",
                "docs/admin/server-lifecycle.md §7.3 (server_start payload)",
            )
        if "GamelogConfigProviderCallback" in s or ".cctor" in s or "fileDownloadTimeout" in s:
            return (
                "documented: admin/analytics",
                "docs/admin/server-lifecycle.md §7.2b (GameLog config provider)",
            )
        if "StartAsClient" in s:
            return (
                "documented: wire",
                "docs/network/protocol-packages.md §4.1 (NetPackageWorldTime clientReceivedWorldTimeFromServer)",
            )
        return ("documented: admin/analytics", "docs/admin/server-lifecycle.md §1/§7")
    if typ == "ConnectionManager":
        return (
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.4 (analytics heartbeat context)",
        )
    if "LogCallback" in s or typ == "Webserver.LogBuffer":
        return (
            "signature propagation",
            "docs/admin/console-commands.md §1 / docs/admin/webserver.md (LoggerData LoggerEventData callback)",
        )
    if typ == "SdtdConsole":
        return (
            "documented: console",
            "docs/admin/console-commands.md §1-§2 (dispatch/LogCallback)",
        )
    if "NetPackageWorldTime" in typ:
        return ("documented: wire", "docs/network/protocol-packages.md §4.1 (NetPackageWorldTime)")
    if (
        typ == "AuthorizationManager"
        or typ == "AuthorizerAbs"
        or typ == "Platform.EPlatformIdentifierExtensions"
    ):
        return (
            "documented: platform",
            "docs/admin/platform-auth.md V3.5.0 platform delta (EPlatformIdentifier.Kraken=8, Count 9)",
        )
    if (
        typ.startswith("Platform.Kraken")
        or typ.startswith("Platform.PlatformConfiguration")
        or typ.startswith("Platform.PlatformManager")
        or "BackendPlatform" in s
        or "GetLoginTicketForWebApi" in s
        or "GetTicketForWebApi" in s
    ):
        return (
            "documented: platform",
            "docs/admin/platform-auth.md V3.5.0 platform delta; docs/social/twitch-integration.md §3",
        )
    if "GameServerInfo/IpPortEqualityComparer" in typ or typ == "IpPortEqualityComparer":
        return (
            "documented: admin/analytics",
            "docs/admin/server-browser-prefabs.md §1 (GameServerInfo equality helper); docs/admin/server-lifecycle.md §7.2b Sessions.Duplicate",
        )
    if "TitleStorageOverridesManager" in typ:
        return (
            "documented: platform",
            "docs/social/twitch-integration.md §3 / docs/admin/platform-auth.md V3.5.0 platform delta (Kraken overrides default)",
        )
    if "DeviceGamePrefs" in typ:
        return (
            "documented: platform",
            "docs/admin/platform-auth.md §4 (device game prefs; log migration)",
        )
    if typ == "StockFileHashes":
        return ("data-only", "data-only constant (embedded stock-file hash table regenerated)")
    if typ == "ConsoleCmdTransformDebug" or typ == "TransformDebug":
        return (
            "documented: console",
            "docs/admin/console-commands.md §2/§7 (transformdebug toggles TransformDebug.IsEnabled)",
        )
    if (
        typ.startswith("CosmeticSets")
        or typ.startswith("EntitlementAddressablesMaps")
        or typ.startswith("SDCS")
        or typ == "CharacterConstructUtils"
    ):
        return (
            "documented: content",
            "docs/content/sdcs-character-gear.md §4.2/§9.2 (V3.5.0 skin tone table/cosmetic set delta)",
        )
    if typ.startswith("Twitch"):
        return ("documented: social", "docs/social/twitch-integration.md §3-§4")
    if typ.startswith("Webserver"):
        return (
            "documented: console",
            "docs/admin/webserver.md (HTTP admin surface; LogCallback/error migration)",
        )
    if typ in {"ModManager", "Mod"} or typ.startswith("Xml"):
        return (
            "documented: console",
            "docs/admin/mod-loading.md §5 (mod/XML pipeline; Log.Exception error-code migration)",
        )
    if typ in {
        "SaveDataManager",
        "SaveDataPrefsFile",
        "SaveDataMergedPlatformSaveGameIOProvider",
        "UserDataManagement",
        "NameIdMapping",
    }:
        return (
            "documented: world",
            "docs/world/save-region.md §1/§2 and docs/world/save-persistence.md (save-data error paths)",
        )
    if typ in {"GameStartupHelper", "ThreadManager", "ThreadedFileWriterQueue"}:
        return (
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §1/§7 and docs/meta/dedicated-misc-systems.md (logging/thread utility; error-code migration)",
        )
    if typ == "ServerInformationTcpProvider":
        return (
            "documented: admin/analytics",
            "docs/admin/server-browser-prefabs.md §1/§2 (TCP info port error logging)",
        )
    if typ == "ServerInfoCache":
        return ("client-only", CLIENT_BROWSER)
    return None


# ---------------------------------------------------------------------------
# Build and emit


def ledger_markdown(
    metas: list[Item],
    sigs: list[Item],
    enums: list[Item],
    bodies: list[Item],
    facts: list[Item],
    census: list[Item],
    wire: list[Item],
) -> str:
    lines: list[str] = []
    lines.append("# V3.5.0 b16 delta ledger (V3.4.0 b10 -> V3.5.0 b16)")
    lines.append("")
    lines.append("**Kind:** generated ledger from `tools/delta_ledger.py` (not hand-edited).  ")
    lines.append(
        "**Pin:** V **3.5.0** b16 (`Assembly-CSharp.dll` sha256 `1c29d6724fb11d904658e9b3a866243f160f1810b9e2a4d4d861612a48fe667a`).  "
    )
    lines.append(
        "**Diff report:** [`v3.4.0-to-v3.5.0-20261221.md`](../../workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md).  "
    )
    lines.append("**Hub:** [`INDEX.md`](../INDEX.md).")
    lines.append("")
    lines.append("Every item in the eight-lens delta report is listed once below with a")
    lines.append("classification and a home: either a narrative doc section or a mechanical")
    lines.append("category with the rule that proves it. `Unclassified` count is 0.")
    lines.append("")
    lines.append("## How to reproduce")
    lines.append("")
    lines.append("```bash")
    lines.append("python3 tools/delta_ledger.py \\")
    lines.append(
        "  --old-dll ~/.cache/zdtd-scratch/sdtd_v340/7DaysToDieServer_Data/Managed/Assembly-CSharp.dll \\"
    )
    lines.append(
        "  --new-dll ~/.cache/zdtd-scratch/sdtd_v350/7DaysToDieServer_Data/Managed/Assembly-CSharp.dll \\"
    )
    lines.append("  --old-dumps il/full-v3.4.0 --new-dumps il/full-v3.5.0 \\")
    lines.append("  --report workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md \\")
    lines.append("  --out docs/inventories/v3.5.0-delta-ledger.md")
    lines.append(
        "python3 tools/delta_ledger.py --check --out docs/inventories/v3.5.0-delta-ledger.md"
    )
    lines.append("```")
    lines.append("")
    lines.append(
        "Classification is produced by script over the same lenses as `tools/research_diff.py`"
    )
    lines.append("(FullSurface, MethodList, EnumList, asm_body_diff) plus IL fingerprints over the")
    lines.append(
        "`il/full-v3.4.0` and `il/full-v3.5.0` dumps: logging-only diffs (normalized branch/"
    )
    lines.append(
        "local renumbering, log-call and SdtdErrorCodes arguments only), compiler-generated"
    )
    lines.append(
        "renumbering (`<>c`, `<...>d__N`, `<>c__DisplayClass`, `b__`, Burst stubs), changed-"
    )
    lines.append(
        "signature call propagation (same target method with an added argument), and explicit"
    )
    lines.append("type/method homes from the narrative docs.")
    lines.append("")
    # reconciliation
    lines.append("## Reconciliation")
    lines.append("")
    lines.append("| Lens | Report count | Ledger rows | Unclassified |")
    lines.append("|---|---:|---:|---:|")
    for name, report_n, items in (
        ("Stock facts", 10, facts),
        ("Census", 5, census),
        ("Type metadata", 446, metas),
        ("Method signatures", 314, sigs),
        ("Enum members", 33, enums),
        ("Method bodies", 1724, bodies),
        ("Wire parity", 1, wire),
        ("Depot manifest", 0, []),
    ):
        un = sum(1 for i in items if i.detail == "unclassified")
        lines.append(f"| {name} | {report_n} | {len(items)} | {un} |")
    lines.append("")
    cats = collections.Counter(i.detail.split(":")[0] for i in metas + sigs + enums + bodies)
    lines.append("## Classification breakdown")
    lines.append("")
    lines.append("| Category | Count |")
    lines.append("|---|---:|")
    for cat, n in cats.most_common():
        lines.append(f"| {cat} | {n} |")
    lines.append("")

    def table(title: str, items: list[Item], cols: list[str]) -> None:
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + "|".join("---" for _ in cols) + "|")
        for i in items:
            vals = {
                "Kind": i.kind,
                "Type": i.type_name,
                "Member": i.member,
                "Old IL": i.old,
                "New IL": i.new,
                "Classification": i.detail.split(":")[0],
                "Home / rule": i.detail.split(":", 1)[1].strip() if ":" in i.detail else "",
                "Old": i.old,
                "New": i.new,
            }
            lines.append(
                "| " + " | ".join(str(vals.get(c, "")).replace("|", "\\|") for c in cols) + " |"
            )
        lines.append("")

    table(
        "Stock facts (10)", facts, ["Kind", "Member", "Old", "New", "Classification", "Home / rule"]
    )
    table("Census (5)", census, ["Kind", "Member", "Old", "New", "Classification", "Home / rule"])
    table(
        "Type metadata (446)",
        metas,
        ["Kind", "Type", "Old", "New", "Classification", "Home / rule"],
    )
    table(
        "Method signatures (314)",
        sigs,
        ["Kind", "Member", "Old", "New", "Classification", "Home / rule"],
    )
    table(
        "Enum members (33)",
        enums,
        ["Kind", "Member", "Old", "New", "Classification", "Home / rule"],
    )
    table(
        "Method bodies (1724)",
        bodies,
        ["Kind", "Type", "Member", "Old IL", "New IL", "Classification", "Home / rule"],
    )
    table(
        "Wire parity (1)", wire, ["Kind", "Member", "Old", "New", "Classification", "Home / rule"]
    )
    lines.append("## Reinforced facts")
    lines.append("")
    lines.append("- **Stock facts**: 10 changes, all identity/version/census/save-citation rows.")
    lines.append(
        "- **Census**: 5 changes, all aggregate counts plus `WorldState.SaveLoad(Stream)` IL."
    )
    lines.append(
        "- **Wire parity**: `NetPackageAddRemoveBuff` only; depot manifest not measured (0 rows)."
    )
    lines.append('- **Classifications**: no row says just "other" or "unchanged"; every mechanical')
    lines.append("  category names the IL rule above, and client-only rows cite the out-of-scope")
    lines.append("  classification and the client-side doc.")
    lines.append("- **Superseded inventories**: `gaps.md`, `loop-complete.md`, `opt-scan.md`,")
    lines.append(
        "  `deeper.md` carried V3.2.0 bodies with refreshed IL numbers; see the dated note"
    )
    lines.append(
        "  in each and the INDEX.md / residuals.md residual, superseded by this ledger for"
    )
    lines.append("  the V3.4.0 -> V3.5.0 delta accounting.")
    lines.append("")
    return "\n".join(lines) + "\n"


def parse_report_counts(text: str) -> dict[str, tuple[int, int, int, int]]:
    out: dict[str, tuple[int, int, int, int]] = {}

    def grab(title: str) -> tuple[int, int, int, int]:
        m = re.search(
            re.escape(title)
            + r"\n\n(\d+) change\(s\) \(added (\d+), changed (\d+), removed (\d+)\)",
            text,
        )
        assert m, title
        total, added, changed, removed = (int(x) for x in m.groups())
        return (total, added, changed, removed)

    out["metadata"] = grab("## 3. Type metadata (FullSurface.exe)")
    out["methods"] = grab("## 4. Method signatures (MethodList.exe)")
    out["enums"] = grab("## 5. Enum members (EnumList.exe)")
    m = re.search(
        r"## 6\. Method bodies \(asm_body_diff\.py\)\n\n(\d+) change\(s\) \(added (\d+), changed (\d+), removed (\d+)\)",
        text,
    )
    assert m
    total, added, changed, removed = (int(x) for x in m.groups())
    out["bodies"] = (total, added, changed, removed)
    return out


def parse_report_simple(text: str, heading: str) -> list[tuple[str, str]]:
    m = re.search(re.escape(heading) + r"\n\n\d+ change\(s\)[^\n]*\n\n```\n(.*?)\n```", text, re.S)
    if not m:
        return []
    out = []
    for ln in m.group(1).splitlines():
        if ln.startswith(("+ ", "- ", "~ ")):
            out.append((ln[0], ln[2:]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate/check the V3.5.0 delta ledger.")
    ap.add_argument("--old-dll", default=str(DEFAULT_OLD_DLL))
    ap.add_argument("--new-dll", default=str(DEFAULT_NEW_DLL))
    ap.add_argument("--old-dumps", default=str(DEFAULT_OLD_DUMPS))
    ap.add_argument("--new-dumps", default=str(DEFAULT_NEW_DUMPS))
    ap.add_argument("--report", default=str(DEFAULT_REPORT))
    ap.add_argument("--out", default=str(REPO / "docs/inventories/v3.5.0-delta-ledger.md"))
    ap.add_argument("--check", action="store_true", help="compare generated output with --out")
    args = ap.parse_args()
    old_dll = Path(args.old_dll)
    new_dll = Path(args.new_dll)
    old_dumps = Path(args.old_dumps)
    new_dumps = Path(args.new_dumps)
    report = Path(args.report)
    for p in (old_dll, new_dll, report):
        if not p.is_file():
            print(f"delta_ledger: missing input: {p}", file=sys.stderr)
            return 2
    if not old_dumps.is_dir() or not new_dumps.is_dir():
        print(f"delta_ledger: missing dumps: {old_dumps} / {new_dumps}", file=sys.stderr)
        return 2
    for exe in ("FullSurface.exe", "MethodList.exe", "EnumList.exe"):
        if not (BIN / exe).is_file():
            print(f"delta_ledger: missing bin/{exe}; run make tools", file=sys.stderr)
            return 2
    if not (TOOLS / "asm_body_diff.py").is_file():
        print("delta_ledger: missing tools/asm_body_diff.py", file=sys.stderr)
        return 2
    old_idx = index_dumps(old_dumps)
    new_idx = index_dumps(new_dumps)
    report_text = report.read_text(encoding="utf-8")
    rc = parse_report_counts(report_text)
    unclassified: list[str] = []

    def classify(
        typ: str,
        sig: str,
        kind: str,
        oi: list[tuple[str, str]],
        ni: list[tuple[str, str]],
        changed_sigs: set[tuple[str, str]],
    ) -> tuple[str, str]:
        if kind != "~" and not oi and not ni:
            th = type_home(typ)
            if th:
                return (
                    DECL_ONLY
                    if typ
                    in {
                        "IItemStackController",
                        "Platform.IUserClient",
                        "IUserClient",
                        "IKrakenLoginTicketProvider",
                        "AuthTicketDelegate",
                    }
                    else th[0],
                    th[1],
                )
        if is_generated_type(typ) or record_boilerplate(typ, sig):
            return ("compiler-generated", COMPILER_HOME)
        if kind == "~" and diff_renames_only(oi, ni):
            return ("compiler-generated", COMPILER_HOME)
        if kind == "~" and changed_signature_propagation(oi, ni, changed_sigs):
            ov = method_override(typ, sig)
            home = (
                ov[1]
                if ov
                else "signature propagation (call gains argument for a changed method signature)"
            )
            return ("signature propagation", home)
        if kind == "~":
            fp = log_fingerprint(oi, ni)
            if fp == "error-code":
                doc_cats = (
                    "documented: world",
                    "documented: gameplay",
                    "documented: wire",
                    "documented: admin/analytics",
                    "documented: content",
                    "documented: console",
                    "documented: platform",
                    "documented: social",
                )
                ov = method_override(typ, sig) or type_home(typ)
                home = (
                    ov[1]
                    if ov and ov[0] in doc_cats
                    else "log-error-code migration (Log.Error/Log.Exception -> String.Format + Log.Exception(ex, message, subsystem, SdtdErrorCodes))"
                )
                return ("log-error-code migration", home)
            if fp == "message":
                doc_cats = (
                    "documented: world",
                    "documented: gameplay",
                    "documented: wire",
                    "documented: admin/analytics",
                    "documented: content",
                    "documented: console",
                    "documented: platform",
                    "documented: social",
                )
                ov = method_override(typ, sig) or type_home(typ)
                home = (
                    ov[1]
                    if ov and ov[0] in doc_cats
                    else "log-message-only (String.Format/String.Concat/ToString log text change; no non-log call/field change)"
                )
                return ("log-message-only", home)
        ov = method_override(typ, sig)
        if ov:
            return ov
        th = type_home(typ)
        if th:
            return th
        return ("unclassified", f"unclassified: {typ}::{sig}")

    with tempfile.TemporaryDirectory(prefix="delta-ledger-", dir=tooling.scratch_dir()) as td:
        tmp = Path(td)
        # FullSurface writes a directory.
        tmp_o = tmp / "surface_old"
        tmp_o.mkdir()
        tmp_n = tmp / "surface_new"
        tmp_n.mkdir()
        run_tool("FullSurface.exe", str(old_dll), str(tmp_o))
        run_tool("FullSurface.exe", str(new_dll), str(tmp_n))
        met_o = parse_surface(
            (tmp_o / "surface-types.md").read_text(encoding="utf-8", errors="replace")
        )
        met_n = parse_surface(
            (tmp_n / "surface-types.md").read_text(encoding="utf-8", errors="replace")
        )
        mo = parse_methods(list_tool("MethodList.exe", old_dll, tmp / "methods_old.txt"))
        mn = parse_methods(list_tool("MethodList.exe", new_dll, tmp / "methods_new.txt"))
        eo = parse_enums(list_tool("EnumList.exe", old_dll, tmp / "enums_old.txt"))
        en = parse_enums(list_tool("EnumList.exe", new_dll, tmp / "enums_new.txt"))
        proc = tooling.run_bounded(
            [sys.executable, str(TOOLS / "asm_body_diff.py"), str(old_dll), str(new_dll)],
            env=dict(os.environ),
            timeout=tooling.mono_timeout(),
        )
        if proc[0] != 0:
            print(f"delta_ledger: asm_body_diff failed: {proc[2].strip()[:400]}", file=sys.stderr)
            return 1
        body_rows = parse_bodies(proc[1])

    # signatures
    sigs: list[Item] = []
    changed_sigs: set[tuple[str, str]] = set()
    for kind, key, oldv, newv in diff_map(mo, mn):
        typ, _, meth = key.partition("::")
        if kind == "~":
            changed_sigs.add((typ, meth))
        th = method_override(typ, key) or type_home(typ)
        if th is None:
            unclassified.append(f"signature {kind} {key} [{oldv}] -> [{newv}]")
            det = f"unclassified: signature {key}"
        else:
            det = f"{th[0]}: {th[1]}"
        sigs.append(Item("signatures", kind, typ, meth, oldv, newv, det))
    # enums
    enum_map = {
        "ChangeTypes": (
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.2b (ToolBeltUsageEventData/ChangeTypes)",
        ),
        "ChunkRegenerationState": (
            "documented: world",
            "docs/world/world-chunks.md §5 (chunk regeneration diagnostics)",
        ),
        "ChunkState": (
            "documented: world",
            "docs/world/world-chunks.md §5 (replaced by ChunkRegenerationState)",
        ),
        "EPlatformIdentifier": (
            "documented: platform",
            "docs/admin/platform-auth.md §2 and V3.5.0 platform delta (Kraken=8, Count 9)",
        ),
        "EntitlementSetEnum": (
            "documented: content",
            "docs/content/sdcs-character-gear.md §9.2 (cosmetic entitlement sets)",
        ),
        "GameInfoString": (
            "documented: wire",
            "docs/admin/server-browser-prefabs.md §1 (GameInfoString.SessionId=20 added, not set)",
        ),
        "GenderType": (
            "documented: admin/analytics",
            "docs/admin/server-lifecycle.md §7.2b (Services.Analytics.Helper nested enum)",
        ),
    }
    enums: list[Item] = []
    for kind, key, oldv, newv in diff_map(eo, en):
        enum_name = key.split(".")[0]
        th = enum_map.get(enum_name)
        if th is None:
            unclassified.append(f"enum {kind} {key}={newv or oldv}")
            det = f"unclassified: enum {key}"
        else:
            det = f"{th[0]}: {th[1]}"
        enums.append(Item("enums", kind, enum_name, key, oldv, newv, det))
    # bodies
    bodies: list[Item] = []
    for kind, typ, sig, _oh, oil, _nh, nil in body_rows:
        member = sig.split(" ", 1)[1] if " " in sig else sig
        if kind == "+":
            old_s, new_s = "-", nil
        elif kind == "-":
            old_s, new_s = oil, "-"
        else:
            old_s, new_s = oil, nil
        oi: list[tuple[str, str]] = []
        ni: list[tuple[str, str]] = []
        if kind in ("~", "-"):
            key = body_key(sig)
            oi = instructions(find_body(old_idx.get(key, []), oil))
        if kind in ("~", "+"):
            key = body_key(sig)
            ni = instructions(find_body(new_idx.get(key, []), nil))
        cat, home = classify(typ, sig, kind, oi, ni, changed_sigs)
        if cat == "unclassified":
            unclassified.append(f"body {kind} {typ}::{member} [{old_s}->{new_s}]")
        bodies.append(Item("bodies", kind, typ, member, old_s, new_s, f"{cat}: {home}"))
    # metadata items (classified after bodies/signatures so a changed member's
    # home carries the type when the type has no dedicated entry)
    type_from_members: dict[str, tuple[str, str]] = {}
    for it in bodies + sigs:
        if it.detail and not it.detail.startswith("unclassified:"):
            cat, _, home = it.detail.partition(":")
            if it.type_name not in type_from_members:
                type_from_members[it.type_name] = (cat.strip(), home.strip())
            leaf = it.type_name.split("/")[-1].split(".")[-1]
            type_from_members.setdefault(leaf, (cat.strip(), home.strip()))
    metas: list[Item] = []
    for kind, typ, oldv, newv in diff_map(met_o, met_n):
        rest = newv or oldv
        ns = rest.split(" | ")[0] if rest else "-"
        full = typ if ns == "-" else f"{ns}.{typ}"
        th = type_home(typ, ns) or type_home(full, "")
        if th is None:
            th = type_from_members.get(typ) or type_from_members.get(full)
        if th is None:
            unclassified.append(f"metadata {kind} {full} {oldv} -> {newv}")
            det = f"unclassified: metadata {full}"
        else:
            det = f"{th[0]}: {th[1]}"
        metas.append(Item("metadata", kind, full, typ, oldv, newv, det))

    # report simple lenses
    facts = []
    fact_home = {
        "census.": (
            "documented: admin/analytics",
            "docs/meta/coverage.md Census table; docs/releases/changelog-3.5.0.md §2",
        ),
        "save.": ("documented: world", "docs/world/save-region.md §1.1b (IL 926 -> 922)"),
        "source_identity.assembly_csharp_dll_": (
            "documented: admin/analytics",
            "docs/releases/changelog-3.5.0.md §1 (source identity)",
        ),
        "update.dump_label_suffix": (
            "documented: admin/analytics",
            "docs/releases/changelog-3.5.0.md §1 (source identity)",
        ),
        "version.": (
            "documented: admin/analytics",
            "docs/releases/changelog-3.5.0.md §1 (version tuple/display)",
        ),
    }
    for kind, line in parse_report_simple(report_text, "## 1. Stock facts (StockFacts.exe)"):
        key = line.split(":")[0].strip() if kind != "+" else line.split("=")[0].strip()
        cat, home = ("documented: admin/analytics", "docs/releases/changelog-3.5.0.md §1")
        for prefix, val in fact_home.items():
            if key.startswith(prefix):
                cat, home = val
                break
        if kind == "+":
            key, _, newv = line.partition(" = ")
            oldv = ""
        else:
            key, _sep, rest = line.partition(" = ") if " = " in line else line.partition(": ")
            if kind == "~":
                oldv, _, newv = rest.partition(" -> ")
            elif kind == "-":
                oldv, newv = rest, ""
            else:
                oldv, newv = "", rest
        facts.append(Item("facts", kind, "StockFacts", key, oldv, newv, f"{cat}: {home}"))
    census = []
    for kind, line in parse_report_simple(report_text, "## 2. Census (Census.exe)"):
        key, _, rest = line.partition(": ")
        if kind == "~":
            oldv, _, newv = rest.partition(" -> ")
            home = (
                "docs/world/save-region.md §1.1b"
                if "SaveLoad" in key
                else "docs/meta/coverage.md Census table; docs/releases/changelog-3.5.0.md §2"
            )
            cat = "documented: world" if "SaveLoad" in key else "documented: admin/analytics"
        else:
            oldv = "" if kind == "+" else rest
            newv = rest if kind == "+" else ""
            home = "docs/meta/coverage.md Census table; docs/releases/changelog-3.5.0.md §2"
            cat = "documented: admin/analytics"
        census.append(Item("census", kind, "Census", key, oldv, newv, f"{cat}: {home}"))
    wire = [
        Item(
            "wire",
            "~",
            "Wire parity",
            "NetPackageAddRemoveBuff",
            "6 fields",
            "7 fields (instigatorItemName)",
            "documented: wire: docs/network/protocol-packages.md §1.5.0 (NetPackageAddRemoveBuff trailing instigatorItemName); docs/network/protocol-frames.md",
        )
    ]
    # verify counts against report
    problems: list[str] = []
    for label, items, idx in (
        ("metadata", metas, "metadata"),
        ("signatures", sigs, "methods"),
        ("enums", enums, "enums"),
        ("bodies", bodies, "bodies"),
    ):
        rep_total, rep_added, rep_changed, rep_removed = rc[idx]
        got = collections.Counter(i.kind for i in items)
        if (
            len(items) != rep_total
            or got["+"] != rep_added
            or got["~"] != rep_changed
            or got["-"] != rep_removed
        ):
            problems.append(
                f"{label} count mismatch report={(rep_total, rep_added, rep_changed, rep_removed)} ledger={(len(items), got['+'], got['~'], got['-'])}"
            )
    if len(facts) != 10:
        problems.append(f"stock facts ledger rows {len(facts)} != 10")
    if len(census) != 5:
        problems.append(f"census ledger rows {len(census)} != 5")
    if unclassified:
        for u in unclassified[:80]:
            print("UNCLASSIFIED:", u, file=sys.stderr)
        if len(unclassified) > 80:
            print(f"... and {len(unclassified) - 80} more", file=sys.stderr)
        problems.append(f"{len(unclassified)} unclassified item(s)")
    text = ledger_markdown(metas, sigs, enums, bodies, facts, census, wire)
    out = Path(args.out)
    if args.check:
        if not out.is_file():
            print(f"delta_ledger: missing committed ledger {out}", file=sys.stderr)
            return 1
        current = out.read_text(encoding="utf-8")
        if current != text:
            print(
                f"delta_ledger: {out} is stale; regenerate with tools/delta_ledger.py",
                file=sys.stderr,
            )
            problems.append("ledger stale")
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp_out = out.with_suffix(out.suffix + ".tmp")
        tmp_out.write_text(text, encoding="utf-8")
        tooling.publish(tmp_out, out)
        print(
            f"wrote {out} ({len(metas)} metadata, {len(sigs)} signatures, {len(enums)} enums, {len(bodies)} bodies)"
        )
    if problems:
        for p in problems:
            print("FAIL:", p, file=sys.stderr)
        return 1
    print(
        f"OK: ledger accounts for metadata={len(metas)} signatures={len(sigs)} enums={len(enums)} "
        f"bodies={len(bodies)} stock_facts={len(facts)} census={len(census)} wire={len(wire)}; "
        f"unclassified={len(unclassified)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
