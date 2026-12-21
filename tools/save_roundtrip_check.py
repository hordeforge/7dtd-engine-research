#!/usr/bin/env python3
"""Save format round-trip verifier (stock 7DTD V3.1.0 dedicated).

Validates a real, stock-written save directory against the codecs documented in
docs/world/save-region.md:

  main.ttw  : magic "ttw\\0", version u32, gameVersionString, VersionInformation,
              pad/activeGameMode/pad, waterLevel, chunk sizes (Y/Z swapped),
              chunkCount, providerId, seed, worldTime, timeInTicks   (doc 1.1b)
  .7rg (V2) : magic "7rg", version byte, location table at 4096 (u16 LE sector
              offset + pad + u8 sector count), timestamp table at 8192,
              payload at sector*4096 = Int32 len + 12-byte gap + data, where
              data = Int64("ttc\\0" + Chunk.CurrentSaveVersion) + raw Noemax
              deflate of the Chunk.save body   (doc 3.4/3.5, live-verified)
  .7rr (Raw): magic "7rr", version:i32, paddingBytes:i32, location table at 11
              (64 x {i32 offset, i32 length}), timestamp table at 523
              (64 x u32)   (doc 3.5; no live sample in the probe corpus yet)

Usage: python3 tools/save_roundtrip_check.py [save_dir]
  or: python3 tools/save_roundtrip_check.py --shipped <worlddir-or-main.ttw>
  save_dir is required unless --shipped is given; there is no discovery, so
  pass the probe save under ~/.cache/7dtd-loadgen-*/Saves/*/*/ explicitly.
  --shipped checks just a main.ttw (e.g. the TFP-shipped Navezgane world).
  Exit code 0 = all checks passed; 1 = any check failed; 2 = usage error.
"""

import argparse
import glob
import os
import re
import struct
import sys
import zlib
from collections.abc import Callable
from typing import Any

RAW_DEFLATE = -15  # no zlib/gzip wrapper (Noemax.GZip.DeflateOutputStream, no header)

# A region slot's compressed length is whatever the file says; without a cap a
# crafted slot makes zlib.decompress allocate attacker-chosen gigabytes. Real
# chunk bodies are well under 1 MiB, so 64 MiB leaves generous headroom.
MAX_INFLATED = 64 * 1024 * 1024

REGION_WIDTH = 32  # CHUNK_TO_REGION_SHIFT 5: chunks per region edge

# A full run deep-parses a sample, not every region: .7rg costs a deflate and a
# chunk-body walk per allocated slot, .7rr only a header. The remainder is
# reported by count so a truncated expansion never reads as a complete one.
MAX_7RG_EXPANDED = 6
MAX_7RR_EXPANDED = 2


def slot_mod(coord: int) -> int:
    """`GetOffsetFromXz`'s per-axis slot index for a chunk coordinate.

    The stock formula is the C# remainder (truncated division, so the result
    keeps the sign of `coord`; Python's % floors instead) plus the +31 adjust
    the engine applies on the negative side. The quotient is integer
    arithmetic: a float division rounds before the truncation cast, and the
    stored coordinate is an i32 the file controls.
    """
    rem = -((-coord) % REGION_WIDTH)
    return rem + REGION_WIDTH - 1 if coord < 0 else rem


def inflate_raw_capped(data: bytes, cap: int = MAX_INFLATED) -> bytes:
    """RAW_DEFLATE-inflate `data` with a hard cap on decompressed size.

    Raises ValueError when the cap would be exceeded or the stream is
    truncated, so a crafted slot degrades to the normal 'deflate failed'
    check line instead of an OOM.
    """
    d = zlib.decompressobj(RAW_DEFLATE)
    out = bytearray()
    while not d.eof:
        before = len(out)
        out += d.decompress(data, 1 << 20)
        data = d.unconsumed_tail
        if len(out) > cap:
            raise ValueError(f"inflated body exceeds {cap} B cap")
        if not data and len(out) == before:
            # No input left and no output progress: the stream is truncated.
            raise ValueError("incomplete or truncated stream")
    return bytes(out)


def read_count(blob: bytes, off: int, what: str) -> tuple[int, int]:
    """A file-controlled i32 element count or byte length, never negative.

    Every one of these fields is a signed int32 written by the game but read
    back from a file that may be corrupt or crafted. A negative value is not a
    small or empty list: `off += ln` walks the cursor backwards, so the fields
    after it re-read bytes already consumed and the walk can still land on
    len(buf), printing "byte-exact" for a blob that is malformed. `range(n)`
    over a negative count is empty, which reads as "zero entries" and hides a
    corrupt count. Both degrade to struct.error, the parse-error line the
    callers already print.
    """
    value = struct.unpack_from("<i", blob, off)[0]
    if value < 0:
        raise struct.error(f"{what} {value} at {off} is negative")
    return value, off + 4


def read_net_string(buf: bytes, off: int) -> tuple[str, int]:
    """.NET BinaryReader.ReadString: 7-bit encoded length prefix + UTF-8.

    Raises struct.error (not IndexError) on a prefix that runs past the end:
    every blob walker catches struct.error to degrade one entry/file to a FAIL
    line, and parse_chunk_body's caller catches exactly that pair.

    The decode is strict, for the same reason and the same reason the exception
    is struct.error. BinaryReader hands the bytes to a UTF8Encoding that throws
    on an ill-formed sequence, so a blob carrying one is a blob the engine
    would not have read either; errors="replace" decoded it to U+FFFD, the byte
    offsets stayed correct, and the walk went on to report a "byte-exact" parse
    of a string that is not the one the save holds. The report's byte-exactness
    is the tool's central claim, so it cannot be asserted over a decoded value
    the tool repaired.
    """
    length = 0
    shift = 0
    while True:
        if off >= len(buf):
            raise struct.error("truncated string length prefix")
        b = buf[off]
        off += 1
        length |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
    raw = buf[off : off + length]
    try:
        return raw.decode("utf-8"), off + length
    except UnicodeDecodeError as exc:
        raise struct.error(f"string at {off} is not valid UTF-8: {raw[:32]!r}") from exc


def check_sleeper_volumes(blob: bytes, checks: list[str]) -> None:
    """Parse the sleeperVolumes blob (World.WriteSleeperVolumes IL=52 +
    SleeperVolume.Write IL=332): i32 count + per volume byte-exact."""
    if not blob:
        return
    try:
        p = 0
        count, p = read_count(blob, p, "sleeperVolumes count")
        seen = []
        for _ in range(count):
            vol_id = struct.unpack_from("<i", blob, p)[0]
            p += 4
            ver = blob[p]
            p += 1
            gname, p = read_net_string(blob, p)
            gid, smin, smax = struct.unpack_from("<3h", blob, p)
            p += 6
            bx1, by1, bz1, bx2, by2, bz2 = struct.unpack_from("<6i", blob, p)
            p += 24
            p += 8  # respawnTimer u64
            num_spawned = struct.unpack_from("<i", blob, p)[0]
            p += 4
            p += 4  # literal i32 0
            gamestage = struct.unpack_from("<i", blob, p)[0]
            p += 4
            _, p = read_net_string(blob, p)  # literal empty string
            p += 4  # literal i32 0
            p += 4  # ticks i32
            p += 2  # flags u16
            flags32 = struct.unpack_from("<i", blob, p)[0]
            p += 4
            sp_cnt = blob[p]
            p += 1
            for _ in range(sp_cnt):
                p += 12 + 4  # pos Vector3i + rot f32
                _, p = read_net_string(blob, p)  # blockType string
            avail_cnt = blob[p]
            p += 1 + avail_cnt
            p += 1  # literal byte 0
            rm_cnt = blob[p]
            p += 1
            for _ in range(rm_cnt):
                p += 4  # key i32
                _, p = read_net_string(blob, p)  # className
                p += 1  # spawnPointIndex u8
            gc_cnt = blob[p]
            p += 1
            for _ in range(gc_cnt):
                _, p = read_net_string(blob, p)  # groupName
                p += 4  # count i32
            tbi_cnt = blob[p]
            p += 1 + tbi_cnt  # TriggeredByIndices count u8 + indices
            has_min_script = bool(flags32 & 16)
            seen.append(
                (
                    vol_id,
                    gname,
                    gid,
                    (smin, smax),
                    (bx1, by1, bz1, bx2, by2, bz2),
                    ver,
                    num_spawned,
                    gamestage,
                    sp_cnt,
                    rm_cnt,
                    gc_cnt,
                    has_min_script,
                )
            )
            if has_min_script:
                # MinScript.Write (IL=107) is a variable-length bytecode script;
                # not deep-parsed. Record presence and stop the strict walk.
                checks.append(
                    f"  sleeperVolumes: volume {vol_id} carries a MinScript "
                    f"(bytecode not deep-parsed); strict end-check skipped"
                )
                return
        next_id = struct.unpack_from("<i", blob, p)[0]
        p += 4
        exact = p == len(blob)
        checks.append(
            f"  sleeperVolumes: {count} volume(s) nextId {next_id} "
            f"{'byte-exact' if exact else f'MISMATCH ({p}/{len(blob)})'}"
            + (
                f"; first: id {seen[0][0]} {seen[0][1]!r} gid {seen[0][2]} "
                f"minmax {seen[0][3]} box {seen[0][4]} v{seen[0][5]} "
                f"spawned {seen[0][6]} gs {seen[0][7]} pts {seen[0][8]} "
                f"respawn {seen[0][9]} groups {seen[0][10]}"
                f"{' +MinScript' if seen[0][11] else ''}"
                if seen
                else ""
            )
        )
    except (struct.error, IndexError) as exc:
        checks.append(f"  sleeperVolumes parse error: {exc}")


def check_ai_director_blob(blob: bytes, checks: list[str]) -> None:
    """Parse the AIDirector save blob (doc aidirector.md 'AIDirector save
    blob'): version 10 + component Write bodies in install order. Byte-exact."""
    if not blob:
        return
    try:
        p = 0
        ver = struct.unpack_from("<i", blob, p)[0]
        p += 4
        horde_next, bandit_next = struct.unpack_from("<QQ", blob, p)
        p += 16
        airdrop_next = struct.unpack_from("<Q", blob, p)[0]
        p += 8
        last_freq = struct.unpack_from("<Q", blob, p)[0]
        p += 8
        freq = [(last_freq >> (16 * i)) & 0xFFFF for i in range(4)]
        crates, p = read_count(blob, p, "airdrop crate count")
        crate_d = []
        for _ in range(crates):
            eid = struct.unpack_from("<i", blob, p)[0]
            bx, by, bz = struct.unpack_from("<3i", blob, p + 4)
            obs = blob[p + 16]
            p += 17
            crate_d.append((eid, (bx, by, bz), obs))
        ce_ver = struct.unpack_from("<i", blob, p)[0]
        ce_count = struct.unpack_from("<i", blob, p + 4)[0]
        p += 8
        bm_last, bm_day = struct.unpack_from("<2i", blob, p)
        bm_freq, bm_range = struct.unpack_from("<2h", blob, p + 8)
        p += 12
        exact = p == len(blob)
        checks.append(
            f"  aiDirectorState: version {ver}, wandering({horde_next},{bandit_next}), "
            f"airdrop(next {airdrop_next}, freq {freq}, {crates} crate(s) {crate_d}), "
            f"chunkEvent(ver {ce_ver}, active {ce_count}), "
            f"bloodMoon(last {bm_last}, next {bm_day}, freq {bm_freq}, range {bm_range}) "
            f"{'byte-exact' if exact else f'MISMATCH ({p}/{len(blob)})'}"
        )
    except (struct.error, IndexError) as exc:
        checks.append(f"  aiDirectorState parse error: {exc}")


def check_weather_blob(blob: bytes, checks: list[str]) -> None:
    """Parse the WeatherManager save blob (weather-environment.md 6): version
    u16 4 + gate byte (GamePrefs 60) + biome count u8 + per biome 40 B
    (id u8, weather group u8, stormWorldTime i32, stormDuration i16,
    nextRandWorldTime i32, 5 param f32 in [T,P,C,W,F] slot order, rain f32,
    snow f32). Byte-exact: 4 + 40*count."""
    if not blob:
        return
    try:
        ver = struct.unpack_from("<H", blob, 0)[0]
        gate = blob[2]
        count = blob[3]
        p = 4
        recs = []
        for _ in range(count):
            bid = blob[p]
            grp = blob[p + 1]
            swt, sdur, nrwt = struct.unpack_from("<ihi", blob, p + 2)
            params = struct.unpack_from("<5f", blob, p + 12)
            rain, snow = struct.unpack_from("<2f", blob, p + 32)
            p += 40
            recs.append(
                (
                    bid,
                    grp,
                    swt,
                    sdur,
                    nrwt,
                    [round(x, 2) for x in params],
                    round(rain, 3),
                    round(snow, 3),
                )
            )
        exact = p == len(blob)
        checks.append(
            f"  weatherState: version {ver} gate {gate} biomes {count} "
            f"{'byte-exact' if exact else f'MISMATCH ({p}/{len(blob)})'}: "
            + "; ".join(
                f"id {r[0]} grp {r[1]} storm({r[2]},{r[3]},{r[4]}) "
                f"params {r[5]} rain {r[6]} snow {r[7]}"
                for r in recs
            )
        )
    except (struct.error, IndexError) as exc:
        checks.append(f"  weatherState parse error: {exc}")


def check_worldstate_tail(buf: bytes, off: int, checks: list[str]) -> None:
    """Walk the full WorldState tail after the ttw header fields (version 23
    gates; WorldState.SaveLoad IL=922)."""
    try:
        sp_ver = buf[off]
        off += 1
        # sp_cnt is file-controlled: bound the walk by the buffer so a crafted
        # count cannot spin this loop for minutes before the next unpack fails,
        # and reject a negative one, which range() would swallow as "no
        # spawns" and report as byte-exact.
        sp_cnt, off = read_count(buf, off, "spawnList count")
        step = (2 if sp_ver == 2 else 0) + 12 + 4 + 8
        if sp_cnt * step > len(buf):
            raise struct.error(f"spawnList count {sp_cnt} exceeds buffer")
        for _ in range(sp_cnt):
            if sp_ver == 2:
                off += 2  # legacy u16
            off += 12 + 4  # Vector3 + heading
            off += 8  # team + activeInGameMode
        next_id = struct.unpack_from("<i", buf, off)[0]
        off += 4
        sdl = struct.unpack_from("<q", buf, off)[0]
        off += 8
        checks.append(
            f"  spawnList(ver {sp_ver}, {sp_cnt}) nextEntityID={next_id} saveDataLimit={sdl}"
        )
        blob_sizes = []
        blob_bodies = []
        for _ in ("dynamicSpawnerState", "aiDirectorState"):
            ln, off = read_count(buf, off, "state blob length")
            blob_sizes.append(ln)
            blob_bodies.append(buf[off : off + ln])
            off += ln
        vol_sizes = []
        vol_bodies = []
        for name in ("sleeperVolumes", "triggerVolumes", "wallVolumes"):
            sv = struct.unpack_from("<i", buf, off)[0]
            off += 4
            ln, off = read_count(buf, off, f"{name} length")
            vol_sizes.append((sv, ln))
            vol_bodies.append(buf[off : off + ln])
            off += ln
        checks.append(
            f"  blobs dyn={blob_sizes[0]} ai={blob_sizes[1]} volumes(v,bytes)={vol_sizes}"
        )
        check_sleeper_volumes(vol_bodies[0], checks)
        for name, body in (("triggerVolumes", vol_bodies[1]), ("wallVolumes", vol_bodies[2])):
            if len(body) >= 4:
                cnt = struct.unpack_from("<i", body, 0)[0]
                note = ""
                if len(body) == 8:
                    nxt = struct.unpack_from("<i", body, 4)[0]
                    note = f" count {cnt} nextId {nxt} (empty container, byte-exact)"
                else:
                    note = f" count {cnt} ({len(body)} B, per-entry format not deep-parsed)"
                checks.append(f"  {name}:{note}")
        if blob_bodies[0]:
            dyn = blob_bodies[0]
            checks.append(
                f"  dynamicSpawner: version {dyn[0]} currentSpawnerActive "
                f"{bool(dyn[1]) if len(dyn) > 1 else '?'} "
                f"{'byte-exact' if len(dyn) == 2 else f'({len(dyn)} B)'}"
            )
        check_ai_director_blob(blob_bodies[1], checks)
        # The weather prefix counts itself, so a valid one is 4 + at least the
        # 4-byte header (version u16 + gate byte + biome count). Anything below
        # that is a corrupt length; reading it as an empty blob and carrying on
        # hid the corruption from the byte-exact verdict.
        w_sz, off = read_count(buf, off, "weather size prefix")
        if w_sz < 4:
            raise struct.error(
                f"weather size prefix {w_sz} at {off - 4} cannot cover its own 4 bytes"
            )
        checks.append(f"  weather size prefix {w_sz} (includes itself: {w_sz - 4} B payload)")
        w_body = bytes(buf[off : off + w_sz - 4])
        off += w_sz - 4
        check_weather_blob(w_body, checks)
        guid, off = read_net_string(buf, off)
        checks.append(f"  guid: {guid[:8]}... len {len(guid.encode('utf-8'))} B")
        exact = off == len(buf)
        checks.append(
            f"  full WorldState parse {'byte-exact' if exact else 'MISMATCH'} ({off}/{len(buf)})"
        )
    except (struct.error, IndexError) as exc:
        checks.append(f"  WorldState tail parse error: {exc}")


def check_main_ttw(path: str, checks: list[str]) -> None:
    """Verify the main.ttw header codec (doc save-region.md 1.1b)."""
    with open(path, "rb") as fh:
        buf = fh.read()
    checks.append(f"{os.path.basename(path)}: size {len(buf)}")

    magic = buf[0:4]
    checks.append(
        f"  magic: {magic!r} == b'ttw\\x00'"
        if magic == b"ttw\x00"
        else "  magic: MISMATCH " + repr(magic)
    )
    version = struct.unpack_from("<I", buf, 4)[0]
    checks.append(
        f"  version: {version} == 23 (CurrentSaveVersion)"
        if version == 23
        else f"  version: {version} != 23"
    )
    off = 8
    gvs, off = read_net_string(buf, off)
    checks.append(f"  gameVersionString: {gvs!r}")
    vi = struct.unpack_from("<4i", buf, off)
    off += 16
    known = {
        (1, 3, 10, 14): "V3.1.0 (b14)",
        (1, 3, 20, 10): "V3.2.0 (b10)",
        (1, 3, 30, 18): "V3.3.0 (b18)",
        (1, 3, 40, 10): "V3.4.0 (b10)",
        (1, 3, 50, 16): "V3.5.0 (b16)",
        (1, 4, 0, 8): "V4.0 (b8) shipped world data",
    }
    vi_note = known.get(vi, "unknown build")
    checks.append(
        f"  VersionInformation (ReleaseType,Major,Minor,Build): {vi} [{vi_note}]"
        if vi in known
        else f"  VersionInformation: {vi} not in {sorted(known)}"
    )
    pad0 = struct.unpack_from("<I", buf, off)[0]
    off += 4
    agm = struct.unpack_from("<i", buf, off)[0]
    off += 4
    pad1 = struct.unpack_from("<I", buf, off)[0]
    off += 4
    checks.append(
        f"  pad0={pad0} activeGameMode={agm} pad1={pad1} (pads must be 0)"
        if pad0 == 0 and pad1 == 0
        else f"  pad0={pad0} activeGameMode={agm} pad1={pad1}: non-zero pad"
    )
    water = struct.unpack_from("<f", buf, off)[0]
    off += 4
    # Navezgane water level pin (behaviour water-level, live-observed 62.88)
    checks.append(
        f"  waterLevel: {water:.3f}"
        + (
            " (matches Navezgane pin 62.88)"
            if abs(water - 62.88) < 0.01
            else " (Navezgane pin expected 62.88)"
        )
    )
    csx = struct.unpack_from("<i", buf, off)[0]
    csy = struct.unpack_from("<i", buf, off + 4)[0]
    csz = struct.unpack_from("<i", buf, off + 8)[0]
    off += 12
    checks.append(
        f"  chunkSizeX/Y/Z: {csx}/{csy}/{csz} == 16/16/16 (Y/Z swapped on store)"
        if (csx, csy, csz) == (16, 16, 16)
        else f"  chunkSize: {csx}/{csy}/{csz} MISMATCH the 16/16/16 pin"
    )
    chunk_count = struct.unpack_from("<i", buf, off)[0]
    off += 4
    provider = struct.unpack_from("<i", buf, off)[0]
    off += 4
    seed = struct.unpack_from("<i", buf, off)[0]
    off += 4
    world_time = struct.unpack_from("<Q", buf, off)[0]
    off += 8
    ticks = struct.unpack_from("<Q", buf, off)[0]
    off += 8
    checks.append(
        f"  chunkCount={chunk_count} providerId={provider} (4=ChunkDataDriven, "
        f"the Navezgane/RWG value; 1=Disc) seed={seed} "
        f"worldTime={world_time} timeInTicks={ticks}"
    )

    check_worldstate_tail(buf, off, checks)


def parse_chunk_body(body: bytes, idx: int, checks: list[str]) -> tuple[bool, bool, str]:
    """Fully parse a decompressed Chunk.save body (Chunk.write IL=601) and
    require it to consume the body byte-exactly.

    Returns (coords_ok, exact_ok, reason). When entities or tile entities are
    present (variable-length nested formats not deep-parsed here), exact_ok is
    False with a reason recorded.
    """
    p = 0
    n = len(body)

    def need(k: int) -> bool:
        return p + k <= n

    def rd(fmt: str, k: int) -> tuple[Any, ...]:
        nonlocal p
        if not need(k):
            raise ValueError(f"truncated at {p}/{n}")
        v = struct.unpack_from(fmt, body, p)
        p += k
        return v

    x, _, z = rd("<iii", 12)
    ticks = rd("<Q", 8)[0]
    coords_ok = True
    x_mod = slot_mod(x)
    z_mod = slot_mod(z)
    if x_mod + z_mod * REGION_WIDTH != idx:
        coords_ok = False
        checks.append(
            f"  slot {idx}: coord mismatch: stored chunk ({x},{z}) maps to "
            f"slot {x_mod + z_mod * REGION_WIDTH}, not {idx}"
        )

    layers = 0
    for _ in range(64):
        if rd("<b", 1)[0]:
            layers += 1
            if rd("<b", 1)[0]:
                p += 1024
            else:
                p += 1
            if rd("<b", 1)[0]:
                p += 3072
    if not need(0):
        raise ValueError("truncated in layer block")

    def channel(bpv: int) -> None:
        nonlocal p
        for _ in range(64):
            flag = rd("<b", 1)[0]
            if flag == 0:
                p += bpv * 1024
            elif flag == 1:
                p += bpv
            else:
                raise ValueError(f"bad channel flag {flag}")

    channel(1)  # chnStability (file only)

    # Maps are written RAW: PooledBinaryWriter.Write(byte[]) (IL=14) emits no
    # length prefix. Sizes from Chunk.read IL=775: HeightMap 256, TerrainHeight
    # 256, TopSoilBroken 32 (version > 41), Biomes 256, BiomeIntensities 1536.
    p += 256 + 256 + 32 + 256 + 1536
    d_biome, am_biome = rd("<bb", 2)

    custom = rd("<H", 2)[0]
    for _ in range(custom):
        _, p = read_net_string(body, p)
        p += 8  # expiresInWorldTime u64
        p += 1  # isSavedToNetwork bool
        dlen = rd("<H", 2)[0]
        p += dlen  # data bytes

    # normal maps: 3 x 256 raw (no length prefix)
    p += 256 * 3

    channel(1)  # chnDensity
    channel(1)  # chnLight
    channel(2)  # chnDamage
    channel(6)  # chnTextures[0]
    channel(2)  # chnWater

    rd("<b", 1)  # NeedsLightCalculation

    entities = rd("<i", 4)[0]
    reason = ""
    if entities:
        reason += f"{entities} entities present (format not deep-parsed); "
        return coords_ok, False, reason
    te_count = rd("<i", 4)[0]
    if te_count:
        reason += f"{te_count} tile entities present (format not deep-parsed); "
        return coords_ok, False, reason
    rd("<b", 1)  # always false (file path)

    def volume() -> None:
        nonlocal p
        cnt = rd("<B", 1)[0]
        p += cnt * 4

    volume()  # sleeperVolumes
    volume()  # triggerVolumes
    volume()  # wallVolumes

    dev_count = rd("<h", 2)[0]
    for _ in range(dev_count):  # insideDevices runs: x, z, len, len y bytes
        _, _, ln = rd("<BBB", 3)
        p += ln

    rd("<b", 1)  # IsInternalBlocksCulled

    td_count = rd("<h", 2)[0]
    if td_count:
        reason += f"{td_count} triggerData present; "
        return coords_ok, False, reason

    if p != n:
        raise ValueError(f"body parse ended at {p}/{n}")

    # A FAIL-marked line must not also claim byte-exactness: FAILED_MARKERS
    # are the verdict contract, so the marker and the claim stay exclusive.
    body_note = (
        f"byte-exact body parse ({n} B)"
        if coords_ok
        else f"body parse consumed all {n} B [coord mismatch]"
    )
    checks.append(
        f"  slot {idx}: chunk ({x},{z}) ticks={ticks} layers={layers}/64 "
        f"biome=({d_biome},{am_biome}) custom={custom} "
        f"entities=0 te=0 devices={dev_count} culled ok; {body_note}"
    )
    return coords_ok, True, ""


def check_17b_record_file(
    path: str, checks: list[str], record_desc: str, describe_first: Callable[[bytes], str]
) -> None:
    """Shared shape of decoration.7dt / multiblocks.7dt: version byte 6 +
    i32 count + fixed 17-byte records. Reports the first record when exact."""
    with open(path, "rb") as fh:
        data = fh.read()
    ver = data[0]
    cnt = struct.unpack_from("<i", data, 1)[0]
    expect = 5 + cnt * 17
    ok = ver == 6 and expect == len(data)
    checks.append(
        f"{os.path.basename(path)}: version byte {ver} count {cnt} "
        f"{'byte-exact' if ok else f'MISMATCH ({expect} expected, {len(data)} got)'} "
        f"(17 B records: {record_desc})"
    )
    if cnt and ok:
        checks.append("  " + describe_first(data))


def check_decoration_7dt(path: str, checks: list[str]) -> None:
    """Verify decoration.7dt: version byte 6 + i32 count + 17-byte records
    (packedPos u64 + realYPos f32 + bv.rawData u32 + state u8)."""

    def first(data: bytes) -> str:
        pos, ry, raw, state = struct.unpack_from("<QfIB", data, 5)
        return f"first record: packedPos={pos} realY={ry:.1f} raw=0x{raw:x} state={state}"

    check_17b_record_file(
        path, checks, "packedPos u64 + realYPos f32 + rawData u32 + state u8", first
    )


def check_nim_mapping(path: str, checks: list[str]) -> None:
    """Verify *.nim id-name mapping: u32 version + u32 count + (u32 id + u8
    nameLen + name), byte-exact."""
    with open(path, "rb") as fh:
        data = fh.read()
    name = os.path.basename(path)
    ver, cnt = struct.unpack_from("<II", data, 0)
    p = 8
    ids = set()
    try:
        for _ in range(cnt):
            bid = struct.unpack_from("<I", data, p)[0]
            ids.add(bid)
            nl = data[p + 4]
            p += 5 + nl
    except (struct.error, IndexError) as exc:
        # The walk stopped at entry {len(ids)}: report where and why. A sentinel
        # offset here would print "consumed -1/N", which names neither the entry
        # that failed to parse nor the truncation that caused it.
        checks.append(
            f"{name}: parse error: id-name walk stopped after {len(ids)}/{cnt} "
            f"entries at offset {p}: {exc}"
        )
        return
    ok = p == len(data)
    checks.append(
        f"{name}: version {ver} count {cnt} unique_ids {len(ids)} "
        f"{'byte-exact' if ok else f'MISMATCH (consumed {p}/{len(data)})'}"
    )


def check_multiblocks_7dt(path: str, checks: list[str]) -> None:
    """Verify multiblocks.7dt: version byte 6 + i32 count + 17-byte records
    (Vector3i pos + rawData u32 + trackingTypeFlags u8). MultiBlockManager
    SaveIfDirty IL=107."""

    def first(data: bytes) -> str:
        x, y, z, raw, flags = struct.unpack_from("<iiiIB", data, 5)
        return f"first record: pos=({x},{y},{z}) raw=0x{raw:x} flags={flags}"

    check_17b_record_file(
        path,
        checks,
        "Vector3i pos + rawData u32 + flags u8 (MultiBlockManager SaveIfDirty IL=107)",
        first,
    )


def check_region_v2(path: str, checks: list[str]) -> None:
    """Verify a .7rg sector-based V2 region file (doc save-region.md 3.4/3.5)."""
    with open(path, "rb") as fh:
        data = fh.read()
    name = os.path.basename(path)
    nsec = len(data) // 4096
    checks.append(f"{name}: size {len(data)} ({nsec} sectors, mod {len(data) % 4096})")
    magic = data[0:3]
    ver = data[3]
    if magic != b"7rg":
        checks.append(f"  magic: MISMATCH {magic!r} != b'7rg'")
        return
    checks.append(f"  magic b'7rg' ok; version byte {ver} (>=1 -> RegionFileV2)")
    if ver < 1:
        checks.append("  version < 1 (V1 layout not exercised here; V1 tables at 4/4100)")
        return

    # V2 on-disk tables: location at 4096, timestamp at 8192 (IL: ctor Seek(4096)
    # + Read 4096, then Read 4096; live-verified 2026-08-12).
    slots = []
    for idx in range(1024):
        base = 4096 + idx * 4
        off = struct.unpack_from("<H", data, base)[0]
        cnt = data[base + 3]
        if off or cnt:
            stamp = struct.unpack_from("<I", data, 8192 + idx * 4)[0]
            slots.append((idx, off, cnt, stamp))
    checks.append(f"  allocated slots: {len(slots)}/1024")
    if not slots:
        checks.append("  no allocated slots (empty region)")
        return

    bad_off = [s for s in slots if s[1] < 3]
    checks.append(
        f"  sector offset >= 3 invariant: {'OK' if not bad_off else 'VIOLATED ' + str(bad_off[:3])}"
    )
    stamps = [s[3] for s in slots]
    checks.append(f"  timestamp {min(stamps)}..{max(stamps)} (WorldTimeToTotalMinutes)")

    ok = 0
    for idx, soff, _scnt, _ in slots:
        pay = soff * 4096
        # Per-slot bounds first: one slot pointing past EOF must cost only its
        # own check line, not struct.error-abort the remaining slots' checks.
        if pay + 24 > len(data):
            checks.append(f"  slot {idx}: payload start {pay} exceeds file bounds ({len(data)} B)")
            continue
        length = struct.unpack_from("<I", data, pay)[0]
        if length + 16 > len(data) - pay:
            checks.append(f"  slot {idx}: length {length} exceeds file bounds")
            continue
        magic4 = data[pay + 16 : pay + 20]
        cver = struct.unpack_from("<I", data, pay + 20)[0]
        if magic4 != b"ttc\x00" or cver != 47:
            checks.append(f"  slot {idx}: payload preamble {magic4!r} ver {cver} != ('ttc\\0', 47)")
            continue
        body = data[pay + 24 : pay + 16 + length]
        if len(body) != length - 8:
            checks.append(f"  slot {idx}: body len {len(body)} != length-8 {length - 8}")
            continue
        try:
            dec = inflate_raw_capped(body)
        except Exception as exc:
            checks.append(f"  slot {idx}: deflate failed: {exc}")
            continue
        if len(dec) < 20:
            checks.append(f"  slot {idx}: decompressed body too short ({len(dec)})")
            continue
        try:
            coords_ok, exact_ok, reason = parse_chunk_body(dec, idx, checks)
        except (ValueError, struct.error) as exc:
            checks.append(f"  slot {idx}: body parse error: {exc}")
            continue
        if exact_ok and coords_ok:
            ok += 1
        elif reason:
            checks.append(f"  slot {idx}: {reason}")
    checks.append(
        f"  full body round-trip: {ok}/{len(slots)} chunks parse byte-exactly "
        f"(coords + layers + maps + channels + volumes + devices)"
    )


def check_region_raw(path: str, checks: list[str]) -> None:
    """Verify a .7rr Raw region file header/tables (doc save-region.md 3.5)."""
    with open(path, "rb") as fh:
        data = fh.read()
    name = os.path.basename(path)
    checks.append(f"{name}: size {len(data)}")
    if data[0:3] != b"7rr":
        checks.append(f"  magic: MISMATCH {data[0:3]!r} != b'7rr'")
        return
    version = struct.unpack_from("<i", data, 3)[0]
    pad = struct.unpack_from("<i", data, 7)[0]
    checks.append(f"  magic b'7rr'; version:i32={version} paddingBytes:i32={pad}")
    checks.append("  header 11 bytes; location table 512 B @11; timestamp 256 B @523; payload @779")


# Substrings that mark a check line as failed. Keep in sync with the failure
# messages below: every violation text must contain at least one marker.
FAILED_MARKERS = (
    "MISMATCH",
    "VIOLATED",
    " != ",
    "failed",
    "MISSING",
    "bounds",
    "too short",
    "!= expected",
    "parse error",
    "non-zero pad",
    "coord mismatch",
)


# One scan per line instead of eleven: `checks` grows a line per region slot
# and per biome, and the marker set is fixed, so the alternation is compiled
# once from the tuple above.
FAILED_RE = re.compile("|".join(re.escape(marker) for marker in FAILED_MARKERS))


def any_failed(checks: list[str]) -> bool:
    return any(FAILED_RE.search(c) for c in checks)


def report(checks: list[str]) -> int:
    """Print every check line and the PASS/FAIL verdict; exit 1 on failure."""
    failed = any_failed(checks)
    print("\n".join(checks))
    print(f"\n{'FAIL' if failed else 'PASS'}: {len(checks)} checks")
    return 1 if failed else 0


def run_file_check(parse: Callable[[str, list[str]], None], path: str, checks: list[str]) -> None:
    """Run one per-file parser, converting a hard parse crash into a FAIL line.

    These parsers read stock-written but potentially truncated/corrupt files;
    a malformed input must degrade to a failed check, never abort the whole
    run with a traceback (which would also skip the remaining files' checks).
    OSError covers a file that vanished between the glob and the open or is
    unreadable (including a *.7rg path that is a directory): same degrade.
    """
    try:
        parse(path, checks)
    except (struct.error, IndexError, OSError) as exc:
        checks.append(f"{os.path.basename(path)}: parse error: {exc}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    """CLI contract: -h/--help free, usage errors exit 2 via argparse.

    The parsers above take paths, not options; an argument that starts with
    '-' is far more likely a mistyped flag than a save dir, so argparse must
    reject it instead of running a bogus report against a file named --help.
    """
    ap = argparse.ArgumentParser(
        description="Verify a real stock save against the codecs documented in docs/world/save-region.md.",
        epilog="exit 0 = all checks passed; 1 = any check failed; 2 = usage error",
    )
    ap.add_argument(
        "save_dir",
        nargs="?",
        default=None,
        help="save directory to check (required; no discovery, e.g. the probe "
        "save under ~/.cache/7dtd-loadgen-*/Saves/*/*/ with main.ttw + Region/)",
    )
    ap.add_argument(
        "--shipped",
        metavar="WORLD",
        default=None,
        help="check just a main.ttw (a world dir or a main.ttw path), e.g. the "
        "TFP-shipped Navezgane world",
    )
    return ap.parse_args(argv)


def main() -> int:
    args = parse_args(sys.argv[1:])
    shipped = args.shipped
    save_dir = args.save_dir if not shipped else None
    checks: list[str] = []
    if shipped:
        ttw = shipped if os.path.isfile(shipped) else os.path.join(shipped, "main.ttw")
        if not os.path.isfile(ttw):
            print(f"error: no main.ttw at {ttw}", file=sys.stderr)
            return 2
        print(f"Shipped world header check: {ttw}\n")
        run_file_check(check_main_ttw, ttw, checks)
        return report(checks)
    if not save_dir:
        print(
            "error: no save dir given and there is no discovery; pass one "
            "explicitly (e.g. ~/.cache/7dtd-loadgen-*/Saves/*/*/) or use --shipped",
            file=sys.stderr,
        )
        return 2
    if not os.path.isdir(save_dir):
        # A path that is not a save directory reports every file MISSING and
        # exits 1, which reads as a save that failed the round trip rather than
        # a path the caller got wrong. Refuse it before the report starts, so
        # stdout never carries a report for a directory that was never read.
        print(f"error: save_dir is not a directory: {save_dir}", file=sys.stderr)
        return 2
    print(f"Round-trip checking save: {save_dir}\n")

    ttw = os.path.join(save_dir, "main.ttw")
    if os.path.exists(ttw):
        run_file_check(check_main_ttw, ttw, checks)
    else:
        checks.append("main.ttw: MISSING")

    region = os.path.join(save_dir, "Region")
    rg: list[str] = []
    rr: list[str] = []
    if os.path.isdir(region):
        rg = sorted(glob.glob(os.path.join(region, "*.7rg")))
        rr = sorted(glob.glob(os.path.join(region, "*.7rr")))
    print(f"Region files: {len(rg)} .7rg (sector V2), {len(rr)} .7rr (raw)\n")
    for p in rg[:MAX_7RG_EXPANDED]:
        run_file_check(check_region_v2, p, checks)
    if len(rg) > MAX_7RG_EXPANDED:
        checks.append(f"  ({len(rg) - MAX_7RG_EXPANDED} further .7rg files not expanded)")
    for p in rr[:MAX_7RR_EXPANDED]:
        run_file_check(check_region_raw, p, checks)
    if rr and len(rr) > MAX_7RR_EXPANDED:
        checks.append(f"  ({len(rr) - MAX_7RR_EXPANDED} further .7rr files not expanded)")
    if not rg and not rr:
        # Same verdict as a missing main.ttw: a save with a header and no
        # region files has not round-tripped.
        checks.append("Region/: no region files (MISSING)")

    deco = os.path.join(save_dir, "decoration.7dt")
    if os.path.exists(deco):
        run_file_check(check_decoration_7dt, deco, checks)
    mb = os.path.join(save_dir, "multiblocks.7dt")
    if os.path.exists(mb):
        run_file_check(check_multiblocks_7dt, mb, checks)
    for nim in ("blockmappings.nim", "itemmappings.nim"):
        np_ = os.path.join(save_dir, nim)
        if os.path.exists(np_):
            run_file_check(check_nim_mapping, np_, checks)

    return report(checks)


if __name__ == "__main__":
    sys.exit(main())
