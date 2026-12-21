# Save, WorldState, and region files (dedicated V3.5.0)

**Owns:** WorldState, Chunk write/read, `RegionFile`* managed layout, snapshot/Deflate path, the per-record save version registry, WorldBlockTicker schedule wire (generic engine).  
**Product expand/inject notes:** `7dtd-realearth/docs/realearth-surfaces.md`.  
**Dumps:** `../il/loop-complete-v3.3.0/`, `../il/realearth-surfaces-v3.3.0/`, `../il/dedi-complete-v3.3.0/`, `../il/full-v3.3.0/`.  
**Hub:** [`INDEX.md`](../INDEX.md).

---

## 0. Save-format versions (V3.3.0 b18 vs V3.2.0 b10; no version moved on V3.5.0 b16)

The b10 -> b18 diff migrated every `Read`/`Write` from `BinaryReader`/`BinaryWriter`
to `PooledBinaryReader`/`PooledBinaryWriter` (342 changed signatures; 5296
method-body changes across the assembly).
That migration is **byte-neutral**: a normalized IL diff of all 7297 dump files
(method bodies compared after mapping the pooled types back to the framework types)
leaves 108 changed serialization methods, and those changes are the explicit record
version bumps below, not the reader swap. `PooledBinaryWriter` IL is identical in
both builds; `PooledBinaryReader` only gained `ReadExact(Span<byte>)`. The pooled
types are buffers and pool membership, not an encoding, compression or string table
(details: [dedicated-misc-systems.md](../meta/dedicated-misc-systems.md)).

| Surface | Version field | b10 | b18 | Changed? |
|---|---|---:|---:|---|
| `main.ttw` world header | `WorldState.CurrentSaveVersion` (u32 in file) | 23 | **23** | no |
| Region container | `.7rg` magic + file version byte (V1 0 / V2 >=1) | 0 / 1 | **0 / 1** | no |
| Per-chunk payload preamble | `"ttc\0"` + `Chunk.CurrentSaveVersion` u32 | 47 | **47** | no |
| Chunk record floor | `Chunk.SupportedSaveVersion` (read throws below) | 32 | **32** | no |
| Entity record (chunk + `.ttp`) | `EntityCreationData` file version byte | 37 | **38** | **yes** |
| Tile-entity storage feature | `TEFeatureStorage` local u16 | 18 | **20** | **yes** |
| Item grid (inside TE/bag/equip) | `ItemStackGrid` u16 | n/a (new type) | **2** | **new** |
| Backpack bag | `Bag` version byte | 1 | **2** | **yes** |
| Player equipment | `Equipment` version byte | 4 | **6** | **yes** |
| Quest record (journal blob) | `Quest.FileVersion` | 8 | **9** | **yes** |
| Player data file | `.ttp` header version byte | 59 | **62** | **yes** |
| Decorations / block mappings / multi-blocks | `decoration.7dt` 6, `.nim` 1, `multiblocks.7dt` 6 | 6/1/6 | **6/1/6** | no |

Direction of compatibility: **b18 reads b10, b10 does not read b18** for any record
that bumped (its reader takes the new length-prefixed blob as the old inline layout).
The `.7rg` container, `main.ttw` header and chunk geometry/map/channel sections are
byte-compatible in both directions. Live check: a b10 `main.ttw` loaded on the b18
dedicated server with only `Loaded world file from different version: 'V 3.2.0 (b10)'`
(`.scratch` evidence, see changelog).

**V3.4.0 b10 and V3.5.0 b16:** no save-format version moved. Every version in
the table above is unchanged, including `WorldState.CurrentSaveVersion` 23
(`il/full-v3.5.0/_global/WorldState.il.txt:1397-1398`), the `.ttp` header 62
(`il/full-v3.5.0/_global/PlayerDataFile.il.txt:1044`, `:1767`) and its inner
versions 38 and 47 (`:1545`, `:1645`). A b10 save loads on a b16 server without
a layout change; only the embedded `gameVersionString`/structured `gameVersion`
values and error logs move.

The new records all use one helper pair added to `StreamUtils`:
`WriteBlob(PooledBinaryWriter, MemoryStream)` = `i32 length` + bytes;
`ReadBlob(PooledBinaryReader)` = `i32 length` + bytes (`length <= 0` -> empty stream);
`ToBlob(Action<PooledBinaryWriter>)` / `FromBlob(MemoryStream, Action<PooledBinaryReader>)`
wrap an in-memory pooled writer/reader around the same framing. The blobs are
uncompressed; the only compressed save path is still the chunk snapshot through
`Noemax.GZip.DeflateOutputStream` (unchanged). `RegionFileManager` did not gain a
new compression or layout mode.

---

## 1. Save call chain (managed)

```mermaid
flowchart TD
  SW[GameManager.SaveWorld IL=7]
  SW --> WS[World.Save / SaveWorldState IL=16]
  WS --> PID[provider.GetProviderId]
  PID --> SF[WorldState.SetFrom IL=203]
  SF --> SAVE[WorldState.Save path IL=21]
  SAVE --> SL[SaveLoad Stream IL=922 (V3.5.0; 926 on V3.1.0 through V3.4.0, 884 on V3.0.1)]
  SL --> MON[Monitor.Enter]
  MON --> RW[~59× ReadWrite fields]
  RW --> BLOB[AIDirector / spawner / sleeper streams]
  BLOB --> WX[WeatherManager when server]
  WX --> GUID[Guid if empty]
  GUID --> OUT[Monitor.Exit]
```

Also: optional backup copy on `Save(String)` before `SaveLoad`.

### 1.1 World save state machine (managed)

```mermaid
stateDiagram-v2
  [*] --> Running
  Running --> Snapshotting: SaveWorld / SaveWorldState
  Snapshotting --> SetFrom: WorldState.SetFrom
  SetFrom --> Writing: Save path open
  Writing --> SaveLoad: stream lock
  SaveLoad --> Running: Monitor.Exit ok
  SaveLoad --> Failed: exception logged
  Failed --> Running: error path
  Running --> Loading: WorldState.Load
  Loading --> SaveLoad: read path
  SaveLoad --> Running: fields restored
```

### WorldState fields (serialized via ReadWrite / streams)

| Field | Type | Role |
|---|---|---|
| `version` / `CurrentSaveVersion` | uint / static int | Format version |
| `gameVersionString` / `gameVersion` | string / VersionInformation | Build pin |
| `waterLevel` | float | |
| `chunkSizeX/Y/Z`, `chunkCount` | int | |
| `seed`, `worldTime`, `timeInTicks` | int / ulong | |
| `nextEntityID` | int | from EntityFactory |
| `providerId` | EnumChunkProviderId | |
| `activeGameMode` | int | |
| `playerSpawnPoints` | SpawnPointList | |
| `dynamicSpawnerState` | MemoryStream | dynamic spawn blob |
| `aiDirectorState` | MemoryStream | AIDirector.Save |
| `sleeperVolumeState` (+ version) | MemoryStream | World.WriteSleeperVolumes |
| `triggerVolumeState` (+ version) | MemoryStream | |
| `wallVolumeState` (+ version) | MemoryStream | |
| `saveDataLimit` | long | |
| `Guid` | string | world identity |

`SetFrom(World, EnumChunkProviderId)` (IL=203) snapshots water level (`WorldConstants.WaterLevel` = `Block.cWaterLevel` = **62.88**, Block cctor `ldc.r4 62.88`), seed, time, entity id, writes sleeper/trigger/wall volumes, dynamic spawner, **`new AIDirector()` path via Save**, chunk sizes (includes literal **256** for area-related sizes on stock). Blobs are held as `MemoryStream` fields until `SaveLoad` writes them length-prefixed.
`World.get_Guid()` (IL=9) is the world-identity accessor: `worldState?.get_Guid()` (null world state -> null).

### 1.1b `main.ttw` header codec (`SaveLoad(Stream)`, IL=922; was 926 on V3.3.0 b18 and V3.4.0 b10)

Symmetric reader/writer via `IBinaryReaderOrWriter` under a lock on `this`.

**Magic (verified):** three chars + trailing byte:

```text
't' 't' 'w' 0x00     // ASCII "ttw\0"  (filename main.ttw)
```

On save, those four values are written first. On load, four reads are compared to
`116,116,119,0`; mismatch logs `Invalid magic bytes in world header` and fails.

**Then (high level, version-gated; verified on V3.2.0, V3.3.0 b18 and V3.4.0 b10, all IL=926; re-verified on V3.5.0 b16 at IL=922):**

`WorldState.CurrentSaveVersion` = **23** (`0x17`, cctor). File `version:u32` is
compared to that on load (reject newer).

| Stage | Gate (file version) | Contents |
|---|---|---|
| Version | always | `uint version` vs `CurrentSaveVersion` |
| Game version string | version &gt; 11 | `gameVersionString` + warn if != `Constants.cVersionInformation.LongString` |
| Structured `VersionInformation` | version &gt; 14 | ReleaseType, Major, Minor, Build as i32s (else legacy string parse) |

**Live-verified 2026-08-11 (real `main.ttw`, V3.1.0 b14):** the file header is
`ttw\0` + `version:u32 = 23` + `gameVersionString = "V 3.2.0 (b9)"` +
`VersionInformation (1, 3, 10, 14)` - every field matches the layout above. The
`waterLevel` float (after the active-game-mode + mode pad) reads **62.88**,
confirming the `behaviour` water-level pin in a real save.

**Live-verified 2026-10-24 (V3.3.0 b18, both directions):** a fresh stock b18
dedicated save (Empty world, `saveworld`, clean shutdown) writes a 470 B
`main.ttw` that `tools/save_roundtrip_check.py` parses **byte-exactly 470/470**:
`ttw\0`, `version = 23`, `gameVersionString = "V 3.3.0 (b18)"`,
`VersionInformation (1, 3, 30, 18)`, pads 0, `activeGameMode 1`,
waterLevel 62.88, chunk sizes 16/16/16, chunkCount 0,
`providerId 7 = FlatWorld` for the Empty world (`EnumChunkProviderId` order:
None 0, Disc 1, GenerateFromDtm 2, NetworkClient 3, ChunkDataDriven 4, Random 5,
Random2 6, FlatWorld 7), seed, worldTime 7000, SpawnPointList, nextEntityID 171,
saveDataLimit -1, the four blobs, weather prefix 208, 32-char Guid. A b10 save
(same Empty-world recipe: 470 B, version 23, `"V 3.2.0 (b10)"`,
`VersionInformation (1, 3, 20, 10)`) was then copied into the b18 user data and
the b18 server booted on it: the only line about it is
`WRN Loaded world file from different version: 'V 3.2.0 (b10)'`, then
`StartGame done`. No header or blob field differs between the builds.
The two `ReadWrite` literal changes in the b18 read branch (`20 -> 30`,
`9 -> 18`) are arguments to `PooledBinaryReader.ReadWrite(int)`, which ignores
the argument (`ldarg.0; callvirt BinaryReader::ReadInt32; ret`), so they do not
move bytes.

**V3.5.0 b16 re-check (IL 926 -> 922):** the instruction diff of
`WorldState.SaveLoad(Stream)` has two changes only. In the version > 14 load
branch the four literal arguments to `IBinaryReaderOrWriter.ReadWrite(int)`
changed from 1, 3, 40, 10 to 1, 3, 50, 16
(`il/full-v3.5.0/_global/WorldState.il.txt:276-291`), matching the b16 tuple;
`PooledBinaryReader.ReadWrite(Int32)` ignores its argument and returns
`ReadInt32()` (`il/full-v3.5.0/_global/PooledBinaryReader.il.txt:1235-1238`), so
load bytes do not move. On the write branch the four values come from the
`gameVersion` fields (`il/full-v3.5.0/_global/WorldState.il.txt:307-330`); the
file version field still reads `CurrentSaveVersion`
(`il/full-v3.5.0/_global/WorldState.il.txt:212-214`). The catch handler changed
from `Log.Error(format, args)` plus `Log.Exception(ex)` to `String.Format` plus
`Log.Exception(ex, message, "Engine.Terrain", (SdtdErrorCodes)200100)`
(`il/full-v3.5.0/_global/WorldState.il.txt:1007-1018`), which accounts for the
4 lost instructions. It is logging only: the lock, stream, reader/writer
pooling, `false` error return and finally cleanup are unchanged. No record or
field order moved anywhere in the body (`il/full-v3.5.0/_global/WorldState.il.txt:114-1036`).

**Full-file round-trip 2026-08-12 (4 real saves, `tools/save_roundtrip_check.py`):**
the complete WorldState parses byte-exactly to EOF on every probe save. Tail
fields confirmed: `SpawnPointList.Read` starts with a **version byte** (0 here)
+ i32 count (0 - Navezgane spawn points come from `spawnpoints.xml`, not the
state file), per point = Vector3 (3xf32) + heading f32 + team i32 +
activeInGameMode i32 (+ u16 only when list version == 2); `nextEntityID` 243-494;
`saveDataLimit -1`; `providerId` **4 = ChunkDataDriven** on every probe save
(consistent with chunk-providers.md: Navezgane and RWG output run
`ChunkProviderGenerateWorldFromRaw`, not Disc - the cctor Disc=1 default only
survives for world folders that ship their own `/Region` files). A fresh RWG
4096 save (2026-08-12) confirms: providerId 4, `main.ttw` stays at the 470 B
minimal header (worldTime 7000, world paused with zero players) and
**`saveworld` writes 0 chunk region files** (`Saving 0 of chunks`) until a
player joins and materializes chunks - while the world-wide `decoration.7dt`
(30,935 records) and `blockmappings.nim` are written immediately;
`dynamicSpawnerState` 2 B (`01 00`), `aiDirectorState`
77 B; the three volume blobs each carry the **version-23 save-version i32**
(1) + i32 byte-length + blob (sleeper volumes grow as POIs load: 5 KiB fresh ->
23-59 KiB explored); **weather size prefix counts itself** (observed 208 =
4 + 204 B payload, read consumes size-4); trailing `Guid` string (32 chars).

**Game-reader round-trip (2026-08-12, live):** the stock dedicated server was
booted directly on an existing probe save (`RE_DEDICATED_USERDATA` =
airdrop probe dir). It loaded cleanly (zero `Invalid magic` / `Incorrect` /
load-failure lines; 9722 chunks from the saved region files) and `gettime`
reported **Day 4, 12:38** - exactly the `worldTime = 84635` (day 4 12:38)
read from that save's `main.ttw` by the byte parser. The game's own reader and
the documented codec agree end-to-end.

**Shipped-world version skew (2026-08-12, live):** the TFP-shipped Navezgane
`Data/Worlds/Navezgane/main.ttw` (7.9 MB) parses with the same codec - magic
`ttw\0`, version 23, waterLevel 62.88, chunkSize 16, providerId 4
(ChunkDataDriven), seed -1634985719 - but its `gameVersionString` is
**"V 4.0 (b8)"** (`VersionInformation (1, 4, 0, 8)`), i.e. the world data was
tooled with a V4.0 build while the dedicated server was V3.2.0 (b9), and its
`activeGameMode` is **8 = `EditWorld`** (`EnumGameMode`; probe saves carry
1 = `Survival`) - the file was exported from the world-editor tooling. Every
3.x boot of the shipped world (re-checked on V3.3.0 b18: same string, version 23,
providerId 4, seed -1634985719, waterLevel 62.88) logs
`Loaded world file from different version: 'V 4.0 (b8)'` and proceeds -
the mismatch is a warning only, and the **save-version 23 codec is shared**
across the two builds (the version gate reads the string, not the other way
around; save-region reads/writes work on both).
| Active game mode | version &gt; 6 | `activeGameMode:i32` |
| Water + chunk geometry | always after mode pad | `waterLevel`, `chunkSizeX`, then Y/Z **swapped on store** (Y field written from Z read and vice versa - stock quirk), `chunkCount`, `providerId`, `seed`, `worldTime` |
| `timeInTicks` | version &gt; 8 | u64 |
| Spawn points | version &gt; 5 (modern path) | `SpawnPointList.Read` |
| `nextEntityID` | version &gt; 3 | i32; on load FastMax with 171 |
| `saveDataLimit` | version &gt;= 21 | i64; else -1 |
| Dynamic spawner blob | version &gt; 7 | len:i32 + bytes -> `dynamicSpawnerState` |
| AIDirector blob | version &gt; 10 | len:i32 + bytes -> `aiDirectorState` |
| Sleeper volumes | version &gt; 12 | if version &gt;= 23: `sleeperVolumesSaveVersion:i32`; then len+bytes blob |
| Trigger volumes | version &gt;= 19 | if version &gt;= 23: `triggerVolumesSaveVersion:i32`; then blob |
| Wall volumes | version &gt;= 20 | if version &gt;= 23: `wallVolumesSaveVersion:i32`; then blob |
| Weather manager | version &gt; 11 | if version &gt; 15: size prefix; if version &gt;= 22: `weatherManagerState` blob (try/catch; seek-recover on fail) |
| Guid | version &gt; 13 (and weather ok / version &gt; 15) | string; generate if empty on load |

**Nested blob layouts (all byte-exact-verified 2026-08-12 on live saves; the
round-trip tool decodes every one):**
- `aiDirectorState`: version i32 10 + component Write bodies in install order
  (Marker/Player none, WanderingHorde 16 B, AirDrop 37 B + crates, ChunkEvent
  8 B, BloodMoon 12 B) - see aidirector.md "AIDirector save blob".
- `weatherManagerState`: version u16 4 + gate byte (GamePrefs 60) + biome count
  u8 + per biome 40 B (m_Id u8, weather group u8, stormWorldTime i32,
  stormDuration i16, nextRandWorldTime i32, 5 param f32 in [T,P,C,W,F] order,
  rain f32, snow f32) - see weather-environment.md 6.
- `dynamicSpawnerState`: version u8 1 + bool currentSpawnerActive
  (`SpawnManagerDynamic.Write` IL=21; the universal 2-byte `01 00`).
- `sleeperVolumes`: i32 count + per volume (key id i32 + `SleeperVolume.Write`
  IL=332: version u8 21, groupName string, groupId i16, spawnCountMin/Max i16,
  BoxMin/Max 6xi32, respawnTime u64, numSpawned i32, literal i32 0, gameStage
  i32, empty string, literal i32 0, ticksUntilDespawn i32, flags u16
  (isQuestExclude 1 | isPriority 2 | isSpawning 4 | wasCleared 8), flags i32
  (16 = MinScript data), spawnPoints count u8 + (pos Vector3i, rot f32,
  blockName string), spawnsAvailable count u8 + u8s, literal byte 0,
  respawnMap count u8 + (key i32, className string, spawnPointIndex u8),
  groupCountList count u8 + (groupName string, count i32),
  TriggeredByIndices count u8 + u8s, optional `MinScript.Write` bytecode when
  flags & 16) + trailing `nextSleeperVolumeId` i32
  (`World.WriteSleeperVolumes` IL=52).
- `triggerVolumes` / `wallVolumes`: same container pattern; empty in the probe
  saves (count 0 + nextId 0 = 8 B).

**V3.1.0 vs V3.0.1 growth (884 -> 926 IL):** not a new top-level field list, but
tighter **version-23** gates that serialize per-subsystem
`sleeper/trigger/wallVolumesSaveVersion` integers before those blobs, plus the
structured VersionInformation path (version &gt; 14) and weather size-prefix /
blob path (versions 15/22). Field inventory on the type is unchanged
(`weatherManagerState` already present).

Ctor defaults: `providerId = Disc (1)`, `saveDataLimit = -1`, empty
`SpawnPointList`, new Guid.

**`SaveDataLimitUtils.CalculatePlayerMapSize(worldSize)` (IL=28):** the player
map byte budget: `area = worldSize.x * worldSize.y` (throws
`ArgumentException` on a non-positive area), then
`Min(area / 256 * 516, 270532608)` - 516 bytes per 16x16 chunk of the world,
capped at 258 MiB for the map data.

### 1.2 File path helpers

| Method | IL | Behavior |
|---|---:|---|
| `Save(string)` | 21 | if file exists and size &gt; 0, copy to `*.bak`; then `SaveLoad(path, load=false)` |
| `Save(Stream)` | 7 | `SaveLoad(stream, load=false)` |
| `Load(string, …)` | 102 | try primary; on fail copy to `*.loadFailed`, try `*.bak`, then `*.ext.bak` (last successful load extra backup) |

**`main.ttw.ext.bak` mechanism (IL + live, 2026-08-12):** `DoExtraBackup`
(IL=23) copies the loaded `main.ttw` to `.ext.bak` **after a successful load**
(when `makeExtraBackupOnSuccess`), so `.ext.bak` holds the previous session's
file, not a save-time snapshot. Live-observed: a fresh world keeps a 264 B
boot-state `.ext.bak` (header-only, worldTime 7000) while `main.ttw` grows;
after the game-reader round-trip session re-booted the airdrop save, its
`.ext.bak` holds the full pre-reload 24008 B file (worldTime 84635) with
`main.ttw` unchanged - exactly the "last successful load" copy. The regular
`.bak` is the save-time rotation (previous file copied before the new write):
BMGSProbe's `.bak` carries worldTime 167661 vs `main.ttw` 167761 (100 units
earlier), the cleanest rotation evidence.
| `SaveLoad(string,…)` | 76 | lock; open read or buffered create; call stream `SaveLoad` |

---

### 1.3 PlayerDataFile (per-player `*.ttp`)

Path: `{playerDir}/{playerId}.{EXT}` with atomic `*.tmp` write and `*.bak` backup
(Save IL=130 on V3.3.0 b18; was 129). Separate `*.meta` via `PlayerMetaInfo.Write`.

**On-disk header (verified, IL):**

```text
't' 't' 'p' 0x00     // magic ttp\0
version : u8         // 62 on V3.3.0 b18 and V3.5.0 b16 (was 59 on b10)
// then PlayerDataFile.Write body
```

The header version is the only top-level version; the blobs below carry their own
(`EntityCreationData` 38, `Bag` 2 / `ItemStackGrid` 2, `Equipment` 6,
`Quest.FileVersion` 9). V3.5.0 b16 keeps the header at 62
(`il/full-v3.5.0/_global/PlayerDataFile.il.txt:1044` reader, `:1767` writer) and
the inner versions at 38 and 47 (`:1545`, `:1645`); `PlayerDataFile.Read` is
IL=657 (`:1031`) and `Save` is IL=130 (`:1690`).

**Dedicated observation (2026-08-12):** 8 live stock V3.1.0 sessions with
Local-platform test clients (join, wander, `saveworld`, clean disconnect)
produced **zero** `Player/*.ttp` files - the live player surface on dedicated is
`players.xml` (persistent player data) plus the per-world files; the `.ttp`
codec above stays IL-pinned (not yet live-observed). No `Player/` directory is
ever created in these sessions.

Load (IL=225 on V3.3.0 b18; was 223) checks magic; on failure rolls to `*.bak`.
Network form used by `NetPackagePlayerData` / join `PlayerId`:

```text
PlayerDataFile.Write  +  PlayerMetaInfo.Write     // WriteNetwork IL=9 (was 8)
ReadNetwork: Read(version=-1, mode) + PlayerMetaInfo.FromStream   // IL=10
```

**`Write` body (IL=325 on V3.3.0 b18; was 372) major sections** (order; nested
codecs own details):

1. `EntityCreationData.write(StreamModeWrite.Persistency)` (disk ECD, file version 38)
2. `StreamUtils::WriteBlob(inventoryData)` - the inventory blob
3. `StreamUtils::WriteBlob(bagData)` - the backpack blob (`Bag` v2 +
   `ItemStackGrid` v2 inside)
4. drag-and-drop stack (`ItemStack.Write`)
5. already-crafted name set (u16 count + strings)
6. spawn selection key / last spawn / loaded flag
7. entity id, kills, deaths, score
8. `StreamUtils::WriteBlob(equipmentData)` - the equipment blob (`Equipment` v6
   + `ItemStackGrid` v2 + cosmetics inside)
9. unlocked + favorite recipe lists
10. map marker, crouched lock, `CraftingData`
11. craft totals, distance walked, lives, game-stage birth time
12. `WaypointCollection`, `QuestJournal`, `ChallengeJournal`
13. death/life flags, rented VM position, further progression fields

`FromPlayer` / `ToPlayer` (IL=277 / 463 on V3.3.0 b18; FromPlayer was 300 and
now calls the extracted `SetInventoryFrom` IL=27) bridge live `EntityPlayer` and
this blob
(join path in [protocol.md](../network/protocol.md) section 5).

**`Read` body (IL=657 on V3.3.0 b18; was 564)** mirrors `Write` with version gates.
b18 gates: whole body requires `version > 37` (unchanged); inventory is
`StreamUtils::ReadBlob` at v >= 62, a blob-fed `ItemStackGrid` at v >= 61,
inline `ItemStackGrid::ReadInto` at v >= 60, else `GameUtils::ReadItemStack` and
`ReadItemStackOld` (v < 10) (unchanged); `Bag` is `Bag.Read` (v >= 61), or an
inline `Bag.Read` converted with `StreamUtils::ToBlob` (v >= 58); the v >= 57/55/53
locked-slot paths, v >= 52 drag-and-drop first stack, v < 49 three legacy ints,
v < 54 legacy `Equipment`, `craftingData` `Read` (v >= 59) else `ReadLegacy`,
`rentalEndTime` u64 at v <= 38 else `rentalEndDay` i32, v <= 55 legacy u16 count,
the `progressionData` / `buffData` / `stealthData` length-prefixed blobs,
`favoriteShapes` v > 50, `ownedEntities` v > 44 (`OwnedEntityData.Read` at
v > 47), `totalTimePlayed` v > 45 all stand. A `bModdedSaveGame` flag logs
`Modded save game` on load.

**`FromPlayer(player)` (IL=277 on V3.3.0 b18)** is the extraction mirror: clones the bag,
equipment, waypoints, quest/challenge journals, and inventory slots, writes the
`progressionData` / `buffData` / `stealthData` blobs via pooled writers, copies
kills/deaths/score, marker position, rented-VM position, and the drag-and-drop
stack (when the XUi is ready), and clears shared quest markers.

**`ToPlayer(player)` (IL=463)** applies the blob: entity id / `SetStats` /
position / rotation from the `ecd`; inventory slots + focused/holding idx; the
bag; the dummy slot overflow is pushed into the bag, then the inventory, else
`ItemDropServer(stack, GetDropPosition(), zero, id, 60, false)` +
`BroadcastPlay("itemdropped")`; first spawn point, `onGround`, selected spawn
key, `lastSpawnPosition`, `belongsPlayerId`, kills/deaths/score, equipment
apply; lights off when no primary player; nav marker + crouch lock +
`deathUpdateTime`; `bDead -> SetDead()`. `EntityPlayerLocal` only: the
crafting lists (`AlreadyCraftedList` / `UnlockedRecipeList` / `FavoriteRecipeList`),
drag-and-drop stack, per-waypoint `waypoint` NavObjects, creative favorites.
The length-prefixed blobs become `Progression.Read`, `EntityBuffs.Read`, and
`PlayerStealth.Read` via pooled readers; owned entities are re-added;
`gameStageBornAtWorldTime` clamps to the current `worldTime`.

**`Save(dir, playerId)` (IL=130)** makes the directory, backs the existing file
to `.bak` (overwrite), writes `'t' 't' 'p' 0x00` + version **62** + the `Write`
body to a fresh `.tmp` (`FileMode.Create`, `FileShare.Read`), clears
`bModifiedSinceLastSave`, promotes `.tmp` over the target, and writes the
`.meta` sidecar via `PlayerMetaInfo.Write`. `Exists(dir, playerName)` (IL=25)
is a plain `SdFile.Exists` on the `.ttp` path.
`ToggleWaypointHiddenStatus(nav)` (IL=12) copies `nav.hiddenOnCompass` onto the
matching waypoint.

**`PlayerMetaInfo` (the `.meta` sidecar):** `{NativeId, Name, Level,
DistanceWalked}`. XML `Write(path)` (IL=43) emits a `PlayerMetaInfo` root with
`nativeid` (`CombinedString`, omitted when null), `name`, `level`,
`distanceWalked`. `TryRead(path, out meta)` (IL=133) hard-fails (logs + false)
on a missing file, null root, unparsable `nativeid` (`TryFromCombinedString`),
`level`, or `distanceWalked`; a missing `name`/`nativeid` attribute only warns.
The network form (`Write`/`FromStream`, IL=38/30) prefixes the native id and
name with presence bools before the i32 level and f32 distance - used by
`NetPackagePlayerData` and the join `PlayerId`.

## 2. Chunk binary format (stock IL)

| Method | IL | Bound |
|---|---:|---|
| `Chunk.write(PooledBinaryWriter, bool)` | 605 (was 601 on b10) | **layer loop `i < 64` hardcoded** |
| `Chunk.read(PooledBinaryReader, uint, bool)` | 767 (was 779 on b18, 775 on b10) | **same `i < 64`** |
| `Chunk.save` / `load` | 14 / 9 | wrappers |
| `CurrentSaveVersion` | 47 | unchanged on b18 |
| `SupportedSaveVersion` | 32 | read throws if version &lt; 32 (IL_0065 `ldc.i4.s 32`) |

The V3.3.0 growth (4 IL each) is only the `EntityCreationData` `bool ->
StreamModeRead/Write` conversion and the nested `TileEntity/StreamMode*` enum
moving to top level; the field order below is unchanged. The **records nested in
section 7 did change** (entity file version 38 with a bag blob, TE storage
version 20 with an `ItemStackGrid` blob), so a b18 chunk body is not byte-identical
to a b10 body even though the envelope is.

**V3.5.0 b16 error-path logging only:** `Chunk.read` (IL=767, was 779 on b18)
loses 12 instructions solely from converting three invalid-volume-id `Log.Error`
calls to `String.Format` plus `Log.Error`
(`il/full-v3.5.0/_global/Chunk.il.txt:1515`, `:1551`, `:1585`); its version gates
(37, 44, 45) and field reads are identical. `ChunkSnapshotUtil.LoadChunk`
(IL=124) converts its error pairs to
`Log.Exception(ex, message, "Engine.Terrain", code)` with codes 200100 and
200004 (`il/full-v3.5.0/_global/ChunkSnapshotUtil.il.txt:104-165`); no return,
backup or read logic changed. `World.ReadSleeperVolumes`, `ReadTriggerVolumes`
and `ReadWallVolumes` (IL=146 each) and `SleeperVolume.Write` (IL=328) only move
duplicate-key and group-count errors to `String.Format`
(`il/full-v3.5.0/_global/World.il.txt:11629`, `:11697`, `:12271`, `:12339`,
`:12876`, `:12944`; `il/full-v3.5.0/_global/SleeperVolume.il.txt:3223-3226`).
`EntityCreationData.ApplyToEntity` changes only its catch block to
`Log.Exception(ex, "Error loading entity {0}", "Entity", (SdtdErrorCodes)500200)`
(`il/full-v3.5.0/_global/EntityCreationData.il.txt:534-541`); serialization is
unchanged. Log text and the log sink moved; accepted data and on-disk formats
did not. The corpus has no separate log-taxonomy document; error formats are
noted in the owning subsystem docs.

Write order (measured; bytes up to section 6 identical in b10/b18):

1. `m_X`, `m_Y`, `m_Z`, `SavedInWorldTicks`  
2. For `i in 0..63`: bool present + optional `ChunkBlockLayer.Write`  
3. Optional `chnStability.Write`  
4. Maps (raw, no length prefix): `m_HeightMap` 256, `m_TerrainHeight` 256,
   `m_bTopSoilBroken` **32**, `m_Biomes` 256, `m_BiomeIntensities` **1536**
   (sizes from `Chunk.read` IL=767: version > 41 reads 32 topsoil bytes; the
   1536 biome-intensity bytes = 3 bytes per cell)
5. `DominantBiome`, `AreaMasterDominantBiome` bytes, custom-data count u16 + entries, `m_NormalX/Y/Z` 256 raw each  
6. Channels: `chnDensity` (bpv 1), `chnLight` (bpv 1), `chnDamage` (bpv 2),
   `chnTextures[0]` (bpv 6), `chnWater` (bpv 2)  
7. `NeedsLightCalculation` bool, entity count i32 + `EntityCreationData.write`
   (file version 38: after `id/lifetime/pos/rot/onGround/bodyDamage/stats/deathTime`
   a `hasBagData:bool` + `i32 length` + blob, where b10 v37 had `hasBag:bool` +
   inline `Bag`), TE count i32 + per-TE (type i32 + `TileEntity.write`; the
   storage feature writes its local version 20 then an `ItemStackGrid` v2 record),
   bool false, sleeper/trigger/wall volume counts, `insideDevices` runs,
   `IsInternalBlocksCulled`, triggerData

**Raw-map pin:** maps and normal arrays are written by
`PooledBinaryWriter.Write(Byte[])` (IL=14), which writes the bytes **raw with
no length prefix** (the base `BinaryWriter.Write(byte[])` length-prefix is
overridden away). The reader (`Chunk.read` IL=767) uses raw `Read(buf, 0, N)`.
A reader that assumes length-prefixed maps will desync immediately.

**`SavedInWorldTicks` first-save quirk:** `Chunk.save` (IL=14) calls
`write(stream, false)` and only *then* sets `SavedInWorldTicks = GameTimer.ticks`,
so a chunk's first save carries ticks **0** (observed: all probe chunks read
0), and the value persists only from the second save onward.

**Layer write (`ChunkBlockLayer.Write` IL=36):** `bool lower8 != null`; if
present 1024 raw bytes else 1 byte `lower8BitSameValue`; then
`bool upper24 != null`; if present 3072 raw bytes (24-bit block ids) else
nothing. **Channel write (`ChunkBlockChannel.Write` IL=120):** per band
(64): 1 flag byte (0 = `layers[bandStart] != null` data, 1 = compressed), then
per sub-layer `bytesPerVal` count: 1024 data bytes or 1 `sameValue` byte.

**Expand note:** changing only `WorldConstants.ChunkBlockLayers` does **not** change this loop; patcher must rewrite the `ldc.i4.s 64` sites. Detail: `7dtd-realearth/docs/realearth-surfaces.md` §5.0.

```mermaid
flowchart LR
  W[Chunk.write] --> L{i from 0 to 63}
  L -->|present| LAY[ChunkBlockLayer.Write]
  L -->|null| SKIP[write false]
  LAY --> L
  SKIP --> L
  L -->|done| MAPS[heightmap / biome byte arrays 256]
  MAPS --> CH[density light damage channels]
```

### Density/light channel persistence

`ChunkBlockChannel.Write` IL=120, `Read` IL=151. The storage model behind
them (V3.2.0 b9 IL):

**Layout:** the channel is `defaultValue : i64`, `bytesPerVal : i32`, and two
arrays of length `64 * bytesPerVal`: `CBCLayer[] layers` (allocated cell
data, pooled from `MemoryPools.poolCBC`) and `Byte[] sameValue` (the
run-compression: a null layer means "every cell in this band equals the
assembled `sameValue` byte sequence"). The ctor (IL=27) allocates both and
fills `sameValue` with `defaultValue`. A cell reads as:

- `bandStart = (y >> 2) * bytesPerVal` - a value's bytes live in
  `bytesPerVal` **consecutive layers** starting there, at the same cell
  offset.
- `cellOffs = z*16 + x + (y & 3) * 256` (`calcOffset` IL=12) - each layer
  holds four 16x16 sub-planes, **1024 cells**, matching the write literal.
- `layers[bandStart] == null` -> `sameValue[bandStart]` (compressed);
  otherwise `getData(bandStart, cellOffs)` (IL=39) assembles the
  `bytesPerVal` bytes little-endian (`data[cellOffs] << (i*8)`).

**Write (`GetSet` IL=79):** a write into a compressed band whose value equals
the old is a no-op; otherwise it allocates the band's layers and **pre-fills
every 1024 cells of each with the old value's byte**, then
`getSetData` (IL=49) writes the new bytes and returns the old value.
`checkSameValue(idx)` (IL=49) re-compresses after writes: when all 1024
offsets of a band read back equal, it calls `setSameValue` and `freeLayer`
(each pooled `CBCLayer` back to the pool); `CheckSameValue()` (IL=17) sweeps
every band. `GetByte(x,y,z)` (IL=31) is the byte fast path (layer index
`y >> 2`), `Get(x, y, z)` (IL=44) the 64-bit read (`getSameValue(bandStart)`
when compressed, else `getData(bandStart, cellOffs)` - the accessor
`Chunk.GetWater` decodes from), and `FreeLayers()` frees the whole array
then resets `sameValue` to `defaultValue`.

`SmartArray` is the pooled x/y/z-addressed `Byte` storage the legacy
`ChunkBlockChannel`/`ChunkBlockLayerLegacy` use: `get(x,y,z)` (IL=46) /
`set(x,y,z,b)` (IL=71) with `clear` (IL=19), `copyFrom` (IL=7),
`GetUsedMem` (IL=5) and the `write`/`read` (IL=5/7) save pair - the
3D-array primitive under the channel layers above.

Read path: `ReadByte` / `Read` / `allocLayer` / `freeLayer` / `onLayerRead`.

### TileEntity save preamble and type registry

The base `TileEntity.write` (IL=19) / `read` (IL=37) define the per-TE
preamble every subclass extends:

| Mode | Fields |
|---|---|
| Save (`StreamModeWrite 0`) | `u16` version (**19**), `Vector3i chunkPos`, `u64 heapMapUpdateTime` |
| Live (stream mode != 0) | `Vector3i chunkPos` only |

The read side mirrors this and adds compatibility: `readVersion > 18` means
a legacy `i32` (old block id) is read and discarded; `readVersion >= 2`
reads `heapMapUpdateTime` and sets `heapMapLastTime = heapMapUpdateTime -
AIDirector.GetActivityWorldTimeDelay()` (the delay is subtracted at load so
the TE counts as recently active); older versions leave the time zero.
Each subclass appends its own `u16` version + fields after the base preamble
(e.g. `TileEntityCollector.write` IL=278 writes its own version **21** after
calling the base; unchanged on V3.3.0 b18). These per-subclass versions did not
all stay put in b18: the storage feature composite module
(`TEFeatureStorage`, the crate/forge/workstation/collector storage) moved from
local version **18** to **20** and replaced its inline container layout with an
`ItemStackGrid` v2 record, so a v20 container TE record is not byte-compatible
with b10 (details in §0 and §2; the read side keeps the <=18 legacy layout).

**`TileEntity.InstantiateFromRead(br, mode, type, chunk, blockIdMapping,
getBlock)` (IL=88)** is the type registry: in Save mode it first asks
`TileEntityLegacyUtils.TryReadLegacyType`, then switches on `type - 3`
constructing the concrete `new TileEntityX(chunk)`: Collector, Forge,
Workstation, VendingMachine, PoweredBlock, PowerSource, PoweredRangedTrap,
PoweredMeleeTrap, Light, PoweredTrigger, Sleeper, Composite. A type outside
the table logs `Dropping TE with unknown/outdated type: {0}` and returns
null. Composites read through the 3-arg
`TileEntityComposite.read(br, mode, blockIdMapping)` (the per-block id
remap); every other type reads through the 2-arg base `read`.

**Legacy migration (`TryReadLegacyType` IL=81):** only in Save mode. Legacy
`TileEntityType` values 4 (land claim), 5 (loot), 10 (secure loot),
11 (secure door), 13 (sign), and 22 (secure-loot signed) are rewritten into
`TileEntityComposite` via the `ReadLegacy*IntoComposite(br, chunk, getBlock)`
helpers; type 14 (gore) is read and **discarded** (`ReadLegacyGoreAndDiscard`),
type 6 is dropped silently, and anything else falls through to the modern
registry above.

The base virtuals are stubs - `UpdateTick` IL=1, `CopyFrom` IL=3,
`UpgradeDowngradeFrom` IL=3, `OnLoad` / `OnReadComplete` / `OnUnload` IL=1 -
all real behavior lives in the subclasses (`TileEntityComposite` feature
modules, see [`tile-entities-power.md`](../gameplay/tile-entities-power.md)).

---

## 3. Region file system

**The container is unchanged between V3.2.0 b10 and V3.3.0 b18.** Whole-file IL
comparison of `RegionFile`, `RegionFileV1`, `RegionFileV2`,
`RegionFileSectorBased`, `RegionFileRaw`, `RegionFileAccessAbstract`,
`RegionFileAccessMultipleChunks`, `RegionFileAccessSectorBased`, `RegionFileAccessRaw`,
`RegionFileChunkReader`, `RegionFileChunkWriter`, `RegionFileChunkSnapshot`,
`IRegionFileChunkSnapshotUtil` and both factories is empty, so every constant,
header offset, sector allocation rule and the Deflate framing below still holds.
Only `RegionFileManager` (the cache/cull orchestration above the container)
changed; see §3.1.

### Type hierarchy

```text
`RegionFile`
  ├─ `RegionFileRaw`          (CurrentVersion=1, 8x8 chunks)
  └─ `RegionFileSectorBased` → V1 / V2

RegionFileAccessAbstract → MultipleChunks → Raw | SectorBased
RegionFileManager : WorldChunkCache  (cache, cull, claim protect)
Factories: RegionFileFactoryRaw / RegionFileFactorySectorBased
           (RegionFilePlatform.CreateFactory picks platform default)
```

### `RegionFileRaw` constants

| Constant | Value |
|---|---|
| ChunksPerRegionPerDimension | **8** |
| ChunksPerRegion | **64** |
| fileHeaderLength | 11 |
| locationHeaderLength | **128** (array **element** count: `Int32[128]` = 512 bytes on disk) |
| timestampHeaderLength | **64** (array **element** count: `UInt32[64]` = 256 bytes on disk) |
| sectorsStartOffset | **779** (= 11+512+256; free-list / payload base) |
| reservedBytesPerEntry | 4 (sector-based location slot size; see §3.5) |
| CurrentVersion | 1 |
| FileHeaderMagicBytesLength | 3 |
| `MapChunkDatabaseByRegion` | `CHUNK_DATA_LENGTH` 256, `CHUNK_TO_REGION_SHIFT` 5, `REGION_CHUNK_WIDTH` 32, `REGION_CHUNK_AREA` 1024 |

`GetOffsetFromXz`: `(x%8) + (z%8)*8` with negative adjust.  
`RegionFileManager.cChunkFileExt` = **`.ttc`**.

**Standalone chunk files (`r.<x>.<z>.ttc`) are legacy-unwired in V3.2.0:**
`RegionFileAccessAbstract` carries the full filename contract but nothing in the
assembly calls either helper (`RegionFileAccessAbstract::MakeFilename` (Xref=0)
/ `ExtractKey` (Xref=0)). `MakeFilename(x,z)` (IL=26, exact) builds
`"r." + x + "." + z + ".ttc"`; `ExtractKey(filename)` (IL=53, exact) parses it
back: requires the `r.` prefix and `.ttc` suffix, strips the extension via
`GameIO::RemoveExtension` (IL=21: `OrdinalIgnoreCase` `EndsWith`, returns the
filename unchanged when it does not match), splits the remainder on the first
`.`, `TryParse`s
both ints, and returns `WorldChunkCache::MakeChunkKey(x, z)`; false on any
shape mismatch. All live chunk writes route through
`RegionFile::WriteData` instead - the standalone `.ttc` surface is
present-but-dead, and the region accessor's `GetChunkByteCount` throws
`NotImplementedException`. (The `ZCH3` magic seen on hand-made fixture saves
belongs to the zdtd clone, not stock; see [stability.md](../world/stability.md).)

**`RegionFileRaw` occupancy queries (exact):** `HasChunk(cX, cZ)` (IL=15) is
`GetLocationInfo(...) -> offset > 0 && length > 0` - the location-table
presence test. `ChunkCount()` (IL=41) locks, enumerates `usedSectors`
values, and counts the entries with value `> 0` - populated chunk slots in
the raw region.

Protection margins (cull): land claim / bedroll / offline / backpack / vehicle / quest / supply = **1** chunk each.

**`RegionFileManager` memory/cull constants (IL):** `cHeadroomBytes` = **5242880**
(5 MB), `cMinimumByteAllowance` = **20971520** (20 MB), `cMaxChunksToCull` =
**10000**.

### 3.1 Runtime path (manager)

`RegionFileManager` is the live cache + save orchestrator (extends
`WorldChunkCache`). Key methods verified this pass:

| Method | IL | Role |
|---|---:|---|
| `cacheChunk` | 114 | insert into live cache; if `NeedsSaving`, queue into pending dict and `startSavingTask` |
| `GetChunkSync(Int64)` | 178 | live cache → pending snapshot → pending chunk → load from save dir → load from load dir → `cacheChunk` |
| `DoSaveChunks` | **308** (was 292 on b10) | free locked unload list, `CullExpiredChunks`, then the deferred chunkless-data cull (below), `OptimizeLayouts`, drain snapshot dict + dirty chunk dict via `IRegionFileChunkSnapshotUtil.TakeSnapshot` / write |
| `CullExpiredChunks` | 179 | refresh protection levels + group timestamps; remove unprotected expired keys (`RemoveChunks`) |
| `MakeRoom` / `MakeRoomForChunk` | 297 / 322 (same sizes; `MakeRoomForChunk` body rewritten) | the save-size-limit eviction core: sort `chunksInSaveDir` culling candidates (timestamp comparer), `RemoveChunks` the oldest until the target bytes are free; `Requested space ({0} bytes) exceeds maximum available space ({1} bytes).` when the request exceeds `maxBytes`; `Failed to clear as much space as requested.` on a shortfall; `MakeRoom` warns `RegionFileManager has been requested to clear more space than is currently occupied by region data...` when the target exceeds the occupied bytes |
| `AssertSafeToCallMultiBlockManager(String)` | 9 (new on b18) | logs `... : thread safety violation. MultiBlockManager must not be called while the lock on "chunksInSaveDir" is held; see the lock ordering note on saveLock.` when `Monitor.IsEntered(chunksInSaveDir)` |
| `IsChunkSavedAndDormant` | 62 | in `chunksInSaveDir`, not in the live cache, not in `chunksToSave`, and not the chunk currently saving |
| `GetUniqueChunkKeys` | 78 | unions `chunksInLoadDir` + `chunksInSaveDir` keys, skipping chunks whose protection level intersects the excluded set |
| `GetChunkTimestamp` / `SetChunkTimestamp` | 29 / 30 | the group / per-chunk save timestamps (`No timestamp available for chunk with key: {0}` on a miss; `Set` keeps the earlier group timestamp unless `groupTimestampsDirty`) |
| `GetChunkProtectionLevelWithGrouping` | 24 | the chunk group's protection level, else the per-chunk level (0 default) |
| `LoadResetRequests` | 44 | reads `{saveDir}/PendingResets.7pr` (`i32` count + `i64` keys) into `resetRequestedChunks` |
| `isChunkInLoadDir` / `isChunkInSaveDir` | 5 / 21 | the load-dir hashset / locked save-dir dict membership |
| `SetCacheSize` / `get_MaxBytes` / `get_SaveDataSlot` / `get_ChunkGroups` | 4 / 3 / 3 / 3 | the cache-size, byte budget, slot and chunk-group accessors |

**b18 chunkless-data cull:** `RegionFileManager` gained a volatile
`cullChunklessDataPending` flag (fields 65 -> 66; methods 73 -> 72; type IL
5250 -> 5290). `RemoveChunks` sets it (and schedules
`NetPackageDeleteChunkData`); the next `DoSaveChunks` clears it, calls
`AssertSafeToCallMultiBlockManager("DoSaveChunks")`, then
`MultiBlockManager.Instance.CullChunklessData()`. Multi-block data registers and
deregisters on the main thread, so the save thread defers the call and the assert
documents the lock ordering. `resetVolumeDataForChunks` (b10 IL=26) is gone:
`RemoveChunks`' local `RemoveChunk` function now calls `WorldBase.ResetTriggerVolumes`
/ `ResetSleeperVolumes` directly (`RegionFileManager` IL_039E / IL_03AF).

There is **no** `RegionFileManager.Update` call site in the assembly (Xref=0).
Save work is task-driven from `cacheChunk` / world save, not a per-frame MB.

```mermaid
flowchart TD
  Load[GetChunkSync key] --> Live{in WorldChunkCache?}
  Live -->|yes| Ret[return chunk]
  Live -->|no| Snap{pending snapshot?}
  Snap -->|yes| FreeSnap[free snapshot util]
  Snap -->|no| Pend{pending dirty chunk?}
  Pend -->|yes| OnLoad[Chunk.OnLoadedFromCache]
  Pend -->|no| DiskSave{in save dir?}
  DiskSave -->|yes| LoadSave[snapshotUtil.LoadChunk saveDir]
  DiskSave -->|no| DiskLoad{in load dir?}
  DiskLoad -->|yes| LoadLoad[snapshotUtil.LoadChunk loadDir]
  DiskLoad -->|no| Miss[null]
  LoadSave --> Cache[cacheChunk]
  LoadLoad --> Cache
  OnLoad --> Cache
  Cache --> Dirty{NeedsSaving?}
  Dirty -->|yes| Queue[pending dict + startSavingTask]
  Queue --> Save[DoSaveChunks on worker]
  Save --> Cull[CullExpiredChunks]
  Save --> CullChunkless{"cullChunklessDataPending?"}
  CullChunkless -->|yes| MBM[MultiBlockManager.CullChunklessData]
  CullChunkless -->|no| SnapTake
  MBM --> SnapTake
  Save --> SnapTake[TakeSnapshot]
  SnapTake --> Write[RegionFileChunkWriter.WriteStreamCompressed]
```

**Protection cache (`RegionFileManager/ProtectedPositionCache`):** the ctor
(IL=30) builds nine position lists: bedrolls, lpBlocks (land-claim),
offlinePlayers, backpacks, quests, vendingMachines, vehicles, drones and
supplyCrates. The manager's `ppdPositionCache` feeds the protection-level
refresh (`s_UpdateProtectionLevels` marker) so `CullExpiredChunks` never
evicts chunks that still protect player positions; the per-category margins
are the static `cProtected*ChunkMargin` fields (land claim, bedroll,
offline player, dropped backpack, vehicle, quest objective, supply crate).

**Chunk access scopes:** `ScopedChunkAccess.GetChunkReadAccess(chunks, x, z)`
(IL=6) wraps `GetChunkSync(x, z)` in a `ScopedChunkReadAccess`;
`GetChunkWriteAccess` (IL=5/6) does the same for the write scope.
`ScopedChunkReadAccess.Dispose` (IL=8) is a null-guarded
`Chunk.ExitReadLock()` - the RAII read/write-lock pattern used around chunk
mutations on the save thread (the lock entry point is
`Chunk.EnterReadLock` / `EnterWriteLock`).

**Chunk groups (`LongSetGroups`):** `RegionFileManager.chunkGroups` is the
group-clustering set (`groups` list + `groupsByLongKey` map,
`MergeOrCreateGroup(HashSetLong)` IL=100) that batches chunks into groups
for the cull pass - the `s_ComputeChunkGroups` / `s_AddGroupedChunks` /
`s_RemoveGroupedChunks` / `s_UpdateGroupTimestamps` profiler markers around
`CullExpiredChunks` (§3.1 table).

**Save-thread record (`ThreadManager/ThreadInfo`):** `RegionFileManager`
starts its save worker with `ThreadManager.StartThread(...)` and keeps the
returned `ThreadInfo taskInfoThreadSaveChunks` (the `thread_SaveChunks`
function delegate). The record carries the thread delegate + parameter and
the shutdown surface `RequestTermination` / `TerminationRequested` /
`HasTerminated` / `WaitForEnd(timeout)` (IL=47) that `DoSaveChunks` /
disconnect paths use to drain the save thread.

**`RegionItemData`** (IL=10/15) is the dynamic-mesh region record:
`Update(x, z, updateTime)` stores the triple, and the `DynamicMeshItem`
overload copies `WorldPosition.x/z` plus `UpdateTime` from the item
([dynamic-mesh.md](../world/dynamic-mesh.md) §1).

### 3.2 Snapshot blob (in-memory before region write)

`RegionFileChunkSnapshot.Update(Chunk, saveIfUnchanged)` IL=111:

1. Skip unless `saveIfUnchanged` or `Chunk.NeedsSaving`.
2. Reset/alloc pooled memory stream + binary writer.
3. Write magic **4 bytes**: `116, 116, 99, 0` = ASCII **`ttc\0`**.
4. Write `UInt32` chunk format version **47**.
5. `Chunk.save(PooledBinaryWriter)` (the §2 layer loop).
6. Rewind stream to 0 for the writer stage.

`RegionFileChunkWriter.WriteStreamCompressed` IL=48:

1. `RegionFileAccessAbstract.GetOutputStream(dir, chunkX, chunkZ, ext)`.
2. Prefix with `Int64` length field.
3. Copy payload through **`Noemax.GZip.DeflateOutputStream`** (Deflate, not raw zlib wrapper name in managed).
4. Close stream.

`RegionFileChunkReader.readIntoLoadStream` IL=123 is the inverse: input stream →
read header/version → **`DeflateInputStream`** → pooled load stream for
`Chunk.read`.

### 3.3 Access layer → region file

`RegionFileAccessMultipleChunks.Write` IL=20 is a thin fan-in:

1. `GetRegionCoords(chunkX, chunkZ)` → region indices.
2. `GetRFC` opens/caches the `RegionFile` for that region + extension.
3. `RegionFile.WriteData(chunkX, chunkZ, length, compression, bytes, saveHeader)`.

(`RegionFileAccessMultipleChunks/RegionExtensions` is the cached
`Dictionary<string, RegionFile>` collection that `GetRFC` populates, ctor
only; the `Region` type's own `Dictionary<Vector2, RegionExtensions>` lookup
uses the `Vector2EqualityComparer` singleton as its key comparer.)

`RegionFileRaw.WriteData` IL=229:

1. `GetLocationInfo` / `FindBestFreeSpace` / `SetLocationInfo` / `SetTimestampInfo`.

**`FindBestFreeSpace(requiredLength)` (IL=77, verified):** under lock on the
region file object, walk `usedSectors` (`SortedDictionary<int,int>` of
start→length) in order. Maintain a free-gap cursor starting at
`sectorsStartOffset` (**779**). For each used sector starting at `key` with
length `val`:

- gap size before this sector = `key - cursor`
- if gap size **exactly** equals `requiredLength`, return `cursor` (perfect fit)
- if gap size **>** required and residual waste
  `(gap - required)` is **strictly smaller** than the best waste seen so far,
  remember this `cursor` as best-fit
- advance cursor to `key + val` (end of this used run)

After the walk: return the best-fit start if any, else append at the final
cursor (end of last used sector / still 779 if empty). Exact-fit wins over
best-fit; append is last resort.
2. Open file (`SdFile.Open`), seek to sector payload (`sectorsStartOffset` **779**
   appears on the free-space path).
3. Write length (`StreamUtils.Write` Int32) + payload bytes + compression byte.
4. Optionally `SaveHeaderData` (location + timestamp headers).

`RegionFileRaw.ReadData` IL=96: location lookup → seek → read Int32 length →
`StreamCopy` into target stream.

Factories: `RegionFileFactoryRaw.CreateRegionFileAccess` and
`RegionFileFactorySectorBased.CreateRegionFileAccess` are 2-IL wrappers;
`RegionFilePlatform.CreateFactory` selects the platform default.

**Chunk buffered IO leaves:** `ChunkMemoryStreamReader` (MemoryStream over a
**512000**-byte default buffer; `Close` (IL=7) just `Seek(0, Begin)` - rewind,
no dispose) is the chunk load buffer. `ChunkMemoryStreamWriter` (same default
buffer, ctor also keeps the `buffer` field) is the save buffer:
`Init(regionFileAccess, dir, x, z, ext)` (IL=22) stores the target and rewinds;
`Close` (IL=17) flushes via
`regionFileAccess.Write(dir, chunkX, chunkZ, ext, buffer, (int)Position)` -
the buffered chunk blob reaches the region file only at close.

### 3.4 Sector-based region files (V1 / V2)

`RegionFileSectorBased` is the abstract parent of **V1** and **V2** (platform
default often sector-based rather than Raw). Shared ideas: **4096-byte** sectors,
location table via `GetLocationInfo` / `SetLocationInfo` (i16 sector index + u8
sector count style fields), optional header flush through `SaveHeaderData`.
Magic: `FileHeaderMagicBytes` = ASCII **`7rg`** (`.cctor`).

#### On-disk header (closed 2026-08-07)

`RegionFileSectorBased.Get` (IL=77) opens or creates the file:

1. If missing: create empty file, construct **`RegionFileV2`** with version **1**.
2. If present: read **3** magic bytes, must equal `"7rg"` else throw
   `Incorrect region file header!` + path.
3. Read **1** version byte (`Stream.ReadByte` → u8).
4. **`version < 1` → `RegionFileV1`**, else **`RegionFileV2`** (same stream).

`RegionFileV1.SaveHeaderData` (IL=46) / empty-file ctor path (V1 layout):

```text
offset 0..2 : magic "7rg"
offset 3    : version:u8 = 0 for V1 writes (WriteByte(0))
offset 4    : regionLocationHeader  4096 bytes  (1024 chunks × 4-byte slots)
offset 4100 : regionTimestampHeader 4096 bytes  (1024 × u32 via BitConverter base)
offset 8196 : first payload sector
```

`3 + 1 + 4096 + 4096 = 8196` matches the V1 ctor header buffer size.

**V2 on-disk layout differs (corrected 2026-08-12, IL + live):** the
`RegionFileV2` ctor (IL=89) writes magic+version at 0, then reads its tables
from **offset 4096** (`Seek(4096)` + Read 4096, then Read 4096); the sector-0
space after the 4-byte header is left as padding, not tables:

```text
offset 0..3  : magic "7rg" + version:u8 (>= 1; new files write 1)
offset 4096  : regionLocationHeader  4096 bytes  (sector 1)
offset 8192  : regionTimestampHeader 4096 bytes  (sector 2)
offset 12288 : first payload sector (index 3; WriteData/ReadData validate
               sector offset >= 3, logged "Sector offset < 3" / "ChunkRead:")
```

V2 ctor allocates **12288** bytes for its working header buffer (the 12288
on-disk prefix above); location/timestamp use the same 4-byte-slot packing as
V1 (§3.5). Live files (stock V3.2.0 saves) show exactly this: sector 0 holds
only the 4 header bytes, sectors 1-2 the tables.

| | **RegionFileV1** | **RegionFileV2** |
|---|---|---|
| ctor header buffer | **8196** bytes | **12288** bytes |
| file version byte | **0** | **>= 1** (new files use 1) |
| free space | reuse existing location when fits; else grow | `findFreeSectorOfSize` + `usedSectors` map |
| WriteData IL | **180** | **244** |
| payload write | length Int32 + compression byte + data + pad byte | **length Int32 + 12-byte gap + data** (WriteData IL=244 does `Seek(+12)` after the length; ReadData IL=239 mirrors it) |
| SaveHeaderData IL | 46 | 48 |

**V1 WriteData (IL=180):** if existing allocation has enough sectors, overwrite
in place (seek `sectorIndex * 4096`); else allocate new sector run, update
location, seek, write `StreamUtils.Write(Int32 length)`, compression byte,
payload, trailing byte, optional `SaveHeaderData`.

**V2 WriteData (IL=244):** always consult free-sector allocator
(`findFreeSectorOfSize`); maintains `usedSectors` for layout; logs
`Sector offset < 3` and `Wrong write end` if layout invariants break; writes
length + 12-byte gap + payload (compression handled in access layer / header
differently from V1's inline compression byte path).

**Chunk payload preamble (closed 2026-08-12, IL + live round-trip):** the
`data` behind the V2 `length` is produced by the access layer, not the chunk
serializer alone:

1. `RegionFileChunkSnapshot.Update` (IL=111) writes the snapshot stream:
   `"ttc\0"` (4 bytes) + `Chunk.CurrentSaveVersion` as **u32** (**47**), then
   `Chunk.save` (doc §2 field order).
2. `RegionFileChunkWriter.WriteStreamCompressed` (IL=48) reads the first
   **Int64** of that stream (the `"ttc\0"` + version packed little-endian) and
   writes it raw, then copies the remainder through a
   **`Noemax.GZip.DeflateOutputStream`** (level 3, no header/footer = raw
   deflate).
3. `RegionFileAccessMultipleChunks.Write` (IL=20) forwards the result to
   `RegionFile::WriteData` (framing above).

On-disk payload at `sectorOffset * 4096`:

```text
+0   Int32 dataLength            (== 8 + len(deflate body))
+4   12 bytes gap                (WriteData/ReadData Seek(+12); zeros in fresh files)
+16  Int64 "ttc\0" + version 47  (region snapshot magic + Chunk.CurrentSaveVersion)
+24  raw deflate of Chunk.save body (Noemax level 3, no header)
pad  zeros to the sector run end
```

**Live-verified 2026-08-12** (`tools/save_roundtrip_check.py`, three real stock
saves from the live-probe sessions): 620+ allocated slots across `r.*.7rg`
files all round-trip: `"7rg"` + version 1, sector offset >= 3 everywhere,
`ttc\0` + 47 preamble, raw deflate decompresses, and the stored `m_X/m_Y/m_Z`
map back to the exact slot via the `GetOffsetFromXz` formula (including
negative coords). `main.ttw` header (magic/version/string/VI/pads/agm/
waterLevel 62.88/chunk sizes 16) re-confirmed on every save.

Raw vs sector: Raw uses byte-offset free list from **779** (section 3.3);
sector formats use **4 KiB** sector indices and larger per-region headers.

### 3.5 Location / timestamp header packing (bit-level, closed)

Residual from the annotation backlog: exact packing of the per-chunk location and
timestamp headers. Verified on V3.2.0 b9 via `DumpMethod` (`GetLocationInfo` /
`SetLocationInfo` / `ToShort` / `FromShort` / `GetTimestampInfo` / `GetOffsetFromXz`).

#### Raw (`RegionFileRaw`)

**Dead path on stock dedicated (pinned 2026-08-12):** `RegionFileManager`'s
cctor calls `RegionFilePlatform.CreateFactory()` (IL=2), which unconditionally
returns `RegionFileFactorySectorBased` - every stock dedicated world uses the
sector-based `.7rg` format; Raw `.7rr` files are never produced on this build
(0 observed across 10 probe saves). The Raw layout below stays documented as
the IL-pinned alternative (used on other platforms/builds).

| Piece | Layout |
|---|---|
| Region size | **8×8** chunks (64 entries) |
| `locationHeader` | `Int32[128]` (ctor `ldc.i4 128`) = **2 ints × 64 chunks** |
| Index | `base = GetOffsetFromXz(cX,cZ) * 2` |
| Fields | `locationHeader[base] = offset` (byte offset); `locationHeader[base+1] = length` |
| `timestampHeader` | `UInt32[64]` (one stamp per chunk) |
| Lock | `Monitor` on the region file object for get/set |
| Free map side effect | `SetLocationInfo` with `offset > 0` also does `usedSectors[offset] = length` |

No bit packing: two full little-endian `i32` values per chunk in the location table.

**11-byte file header (closed 2026-08-07):** `RegionFileRaw.New` / `Load` (IL=70 / 74).

```text
offset 0..2 : magic 3 bytes  FileHeaderMagicBytes = ASCII "7rr"  (.cctor Encoding.ASCII.GetBytes("7rr"))
offset 3..6 : version:i32 LE   (New writes CurrentVersion=1; Load reads into ctor)
offset 7..10: paddingBytes:i32 LE  (ctor arg; free-list / alignment policy)
// New asserts Stream.Position == 11 after header write
```

`Load` compares each of the 3 magic bytes to `FileHeaderMagicBytes[i]` and throws
`Incorrect header: <path>` on mismatch. Then `ReadInt32` version, `ReadInt32`
paddingBytes, constructs `RegionFileRaw`, `ReadBytes` into `locationHeader` and
`timestampHeader`, `InitUsedSectors()`, sets `Length` from stream.

**On-disk header flush (`SaveHeaderData` IL=50):** open file, `Seek(11)`, then
`WriteBytes` of the entire `locationHeader` array (128×4 = **512** bytes), then
the entire `timestampHeader` (64×4 = **256** bytes). Full file layout:

```text
offset 0:   file header 11 bytes  ("7rr" + version:i32 + paddingBytes:i32)
offset 11:  location table  512 bytes  (64 × {i32 offset, i32 length})
offset 523: timestamp table 256 bytes  (64 × u32)
offset 779: payload area (sectorsStartOffset; free-list byte offsets)
```

`11 + 512 + 256 = 779`, matching the free-list base. Doc constants
`locationHeaderLength=128` / `timestampHeaderLength=64` are **array element
counts**, not byte lengths.

#### Sector-based (`RegionFileSectorBased` → V1/V2)

| Piece | Layout |
|---|---|
| Region size | **32×32** chunks (1024 entries) |
| `regionLocationHeader` | `byte[]` |
| Slot index | `GetOffsetFromXz`: `4 * (x_mod + z_mod * 32)` with negative-mod adjust to `[0,31]` |
| Per-chunk slot | **4 bytes** at `base..base+3` |
| Bytes 0-1 | `sectorOffset` as **little-endian u16** via `RegionFile.ToShort` / `FromShort` |
| Byte 2 | **unused** by get/set (skipped: length is read/written at `base+3` only) |
| Byte 3 | `sectorLength` as **u8** (number of 4096-byte sectors) |
| `regionTimestampHeader` | `byte[]`; `BitConverter.ToUInt32(regionTimestampHeader, (int)base)` with **same** `base` as location slot start |
| Header buffer sizes | V1 ctor **8196**; V2 ctor **12288** (includes magic + tables) |
| Payload unit | sector index × **4096** (see WriteData §3.4) |

`ToShort(byteLo, byteHi)` = `(byteHi << 8) + byteLo`. `FromShort(value, &lo, &hi)`
stores `lo = value & 0xFF`, `hi = value >> 8` into the two header bytes (LE).

**Negative-coordinate wrap (live-observed 2026-08-12):** `GetOffsetFromXz` uses
C# remainder + a `+31` adjust for negative coords, while `GetRegionCoords`
uses `floor(cX/32)`; the two disagree at exact multiples of 32 on the negative
side, so chunk **-32** lives at slot **31** of region **-1** (not region 0
slot 0). Consequence: slot `x_mod` of a negative region holds chunk
`regionX*32 + (x_mod + 1)` for `x_mod in 0..30`, and chunk `regionX*32` sits at
slot 31. A reader that assumes a plain `region*32 + slot` map will mis-seek
negative regions; the round-trip checker validates with the forward formula
instead.
Empty/unallocated: sectorOffset 0 and/or sectorLength 0 (callers treat 0 offset as free).

```text
Sector location slot (4 bytes):
  +0  sectorOffset.lo
  +1  sectorOffset.hi     // u16 LE sector index
  +2  (padding / unused by Get/SetLocationInfo)
  +3  sectorLength        // u8 count of 4 KiB sectors
```

```mermaid
flowchart LR
  xz[cX,cZ] --> off[GetOffsetFromXz]
  off -->|Raw: base=idx*2| raw[Int32 offset + Int32 length]
  off -->|Sector: base=idx*4| sec[u16 LE sectorIndex + pad + u8 sectorCount]
  sec --> pay[seek sectorIndex * 4096]
  raw --> pay2[seek byte offset from free list]
```

**Clone note:** a sector-based reader that treats the slot as three packed fields
without the skipped byte at `+2`, or that uses big-endian u16, will mis-seek every
chunk. Raw readers that assume 4 KiB sector indices on a Raw file will also fail.

### 3.6 WorldBlockTicker (scheduled + random block ticks)

Not a region-file type, but it is the other persistence-adjacent world tick that
serializes into chunk/player save state via scheduled entries.

**Caller:** `World.OnUpdateTick` → `WorldBlockTicker.Tick` (Xref=1).

`Tick` IL=20 (server only, `GameManager.bTickingActive`):

1. If not remote: `tickScheduled(_rnd)`.
2. If not remote: `tickRandom(activeChunks, _rnd)`.

| Path | IL | Cap / cadence | Work |
|---|---:|---|---|
| `tickScheduled` | **151** | at most **100** due entries per call | sorted by time; drop if `scheduledTime > GameTimer.ticks`; if chunk area unloaded, reschedule **+30..45** ticks; else `execute` |
| `tickRandom` | 97 | `max(activeCount/100, 1)` chunks per frame | rebuild key list when index wraps; per chunk `tickChunkRandom` |
| `tickChunkRandom` | 97 | requires `GameTimer.ticks - LastTimeRandomTicked >= **1200**` | walk `Chunk.GetTickedBlocks()` reverse; skip if already scheduled; `Block.UpdateTick(..., random=true, …)` |
| `execute` | **24** | type must match entry `blockID` | else silent drop; `UpdateTick(..., random=false, ticksIfLoaded, rnd)` |
| `AddScheduledBlockUpdate` | **39** | under lock | if same pos/id already scheduled, `remove` then `add` with `ticks + GameTimer.ticks` |

`Chunk.UpdateTick` (IL=26, profiler `TeTick`) only walks `tileEntities.list` →
`TileEntity.UpdateTick` (not block random ticks).

`WorldBlockTickerEntry` fields: `worldPos`, `blockID`, `scheduledTime`,
`nextTickEntryID`, `tickEntryID`.

**Entry wire (`Write` IL=33 / `Read` IL=28):**

| Order | Field | Encoding |
|---|---|---|
| 1 | local X | `u8` (`toBlockXZ`) |
| 2 | Y | `u8` |
| 3 | local Z | `u8` |
| 4 | blockID | `u16` |
| 5 | scheduledTime | `u64` |
| 6 | trailing u16 | written; **read and discarded** (pop) |

Read reconstructs world XZ as `local + chunk*16`.

### 3.7 Managed completeness

| Question | Answer |
|---|---|
| How chunks enter disk? | Snapshot (`ttc\0` + ver 47 + `Chunk.save`) → Deflate → `RegionFile.WriteData` via access layer |
| Header layout constants? | Measured above; sectorsStartOffset 779 re-hit in WriteData IL; location/timestamp bit packing in §3.5 |
| Who drives save? | `cacheChunk` / world save → `DoSaveChunks` (no `RegionFileManager.Update`) |
| Exact sector free-list algorithm? | **Closed:** best-fit with exact-fit short-circuit over `usedSectors` (above) |
| Location table bit packing? | **Closed:** Raw i32 pairs; sector LE u16 + pad + u8 (§3.5) |
| Random tick interval? | 1200 game ticks between per-chunk random passes |
| b10 save readable by b18? | **TTW/header yes (live-proven, §1.1b); chunks inferred** from the version-gated record readers (§0). Region container byte-identical |
| b18 save readable by b10? | **No** for records at ECD 38 / TE storage 20 / Bag 2 / Equipment 6 / Quest 9 / `.ttp` 62; container and maps still parse |

---

## 4. Other save surfaces

| Surface | IL / note |
|---|---|
| `PersistentPlayerList.Write` | 73 (unchanged on b18; pooled-writer signature only) |
| `PersistentPlayerList.SavePersistentPlayerData` | 12 |
| `GameManager.SaveLocalPlayerData` | 46 (was 45 on b10) |
| `GameManager.SaveAndCleanupWorld` | 502 (was 499 on b10; adds the shutdown `SignDataManager.Cleanup()` call, which flushes pending player sign writes and the deleted-sign store) |
| `ChunkProviderGenerateWorld.SaveRandomChunks` | 99 |
| `World.SaveDecorations` | 3 |
| `blockmappings.nim` / `itemmappings.nim` | id-name mapping files (observed real save, byte-exact): `version:u32` (1) + `count:u32` + entries of `id:u32` + `nameLen:u8` + name. E.g. air=0, terrStone=1, terrBedrock=4, terrDirt=5 (the terrain id band) |
| `decoration.7dt` | distant-deco records: **version byte 6** + `count:i32` + per record `packedPos:u64` + `realYPos:f32` + `bv.rawData:u32` + `state:u8` (17 B); live-verified byte-exact on 7 saves (75-76k records). Unchanged on b18 (`DecoManager` IL identical) |
| `multiblocks.7dt` | MultiBlockManager tracked data (`SaveIfDirty` IL=107): **version byte 6** + `count:i32` + per record `pos:Vector3i` (3xi32) + `rawData:u32` + `trackingTypeFlags:u8` (17 B); live-verified byte-exact on 7 saves (92-1240 records). Unchanged on b18 (`MultiBlockManager` IL identical) |
| `{saveDir}/deletedSigns.dat` | **new in V3.3.0 b18, not decoded.** `DeletedSignStore` ctor literal; `SignStoreIO` reads/writes a versioned, backed-up store (`magic:u32`, `version`, `recordCount`, `flags` header validated before payload). `SignDataManager.Cleanup` calls `Flush()` on it during shutdown. Contents/layout not read back from the dump in this pass |
| `{playerDir}/{player}.signs` (+ `.signs.bak`) | **new in V3.3.0 b18, not decoded.** `PlayerSignStore` owns the per-player sign library; `SignData`/`SignLayer` gained rewrite/versioned serialization; `SignDataManager` flushes pending player sign writes on save |
| `main.ttw` sign section | none found in the V3.5.0 b16 `WorldState.SaveLoad` body (IL=922); sign state lives in the `.signs`/`deletedSigns.dat` stores above |

**Chunk save callback:** `WorldChunkCache.NotifyOnChunkBeforeSave(chunk)`
(IL=19) is the fan-out the save path drives before a chunk writes: it calls
`IChunkCallback.OnChunkBeforeSave(chunk)` on every registered callback
(`AddChunkCallback`, IL=5), letting subscribers (tile entities, power grid)
flush state into the chunk before `DoSaveChunks` snapshots it.

**Dropped-backpack tracking (server-persisted).** Each `PersistentPlayerData`
holds `backpacksByID: Dictionary<int, ProtectedBackpack>` with
`ProtectedBackpack{EntityID, Pos, Timestamp}`. `AddDroppedBackpack(id, pos,
timestamp)` (IL=69) inserts the record, flags `sortedBackpacksDirty`,
`RefreshSortedBackpacksList()` (IL=44, timestamp-ordered list), then enforces
the tracking limit: when more than **3** backpacks are tracked it drops the
oldest (`TryRemoveDroppedBackpack`, IL=14, which removes from both the dict
and the sorted list), logging
`AddDroppedBackpack failed: dropped backpack timestamp is older than other
tracked backpacks and the tracking limit has been reached.` when the
newly-added backpack is itself the evicted one. On the server, after the
update it broadcasts `NetPackagePlayerSetBackpackPosition.Setup(EntityId,
GetDroppedBackpackPositions())` on channel 192. So a player's dropped bags
on the map are capped at the three most recent, oldest first. The same
persistent-data surface tracks the player's rented vending machines via the
`OwnedVendingMachinePositions` list (`AddVendingMachinePosition` IL=10
dedupes before appending; `TryRemoveVendingMachinePosition` IL=5 removes).

Backpack cleanup: `ClearDroppedBackpacks` (IL=10) empties both
`backpacksByID` and `backpacksSortedByTimestamp` and flags
`sortedBackpacksDirty` (the full reset); `RemoveBackpacks(predicate)`
(IL=30) refreshes the sorted list, then removes every entry the predicate
matches via `TryRemoveDroppedBackpack(EntityID)` (the selective cleanup
used by e.g. the backpack-expiry path).
`PersistentPlayerList.AddPlayerEventHandler` / `RemovePlayerEventHandler`
(IL=11/6) manage the `m_dispatch` handler list on the shared player list.

## See also

| Doc | Why |
|---|---|
| `realearth-surfaces.md` | Product expand/inject surfaces (not generic research) |
| [world-chunks.md](../world/world-chunks.md) | Load/unload pipeline |
| [terrain-height.md](../world/terrain-height.md) | YDim pin vs byte heightmaps |
| [loop.md](../loop/loop.md) | When SaveWorldState is invoked |
| [light-mesh-water.md](../world/light-mesh-water.md) | Water sim also schedules via WorldBlockTicker |
| [../inventories/dedicated-leaves.md](../inventories/dedicated-leaves.md) | RegionFile* / ticker leaf rows |
| `tools/save_roundtrip_check.py` | Machine-verifies a real stock save against these codecs (`make save-roundtrip`) |

## Save-data file layer (`SaveDataManager`)

Above the world/region byte format documented here, `SaveDataManager` (with the
`Sd*` file abstraction: `SdFile`/`SdDirectoryInfo`/`SdFileInfo`) is the platform-abstracted
save-file I/O layer (local disk and, on console/platform, cloud/managed save slots). It
owns paths and file lifecycle; the on-disk byte formats (WorldState, region, player) are
the sections above. The platform cloud-save backend is native (residual).

## Save entry points (IL re-pin 2026-08-07)

| Method | IL | Behaviour |
|---|---:|---|
| `GameManager.SaveWorld` | 7 | `World.Save()` if world non-null |
| `ChunkCluster.Save` | 7 | `ChunkProvider.SaveAll()` |
| `ChunkProviderGenerateWorld.SaveAll` | 46 | prefab decorator save; spawn points; `RegionFileManager.MakePersistent` + `WaitSaveDone`; event prefabs |
| `PersistentPlayerList.SavePersistentPlayerData` | 12 | server non-edit: write `{SaveGameDir}/players.xml` |

**Server-relevant classified leaves (re-narrated for the coverage census):**

| Leaf | base | key methods |
|---|---|---|
| `SaveDataLimit` | Object | ToPrefValue, FromPrefValue, SetLimitToPref |
| `SaveDataLimitExtensions` | Object | TryGetSaveDataLimitType, GetRegionSizeLimit, CalculateTotalSize |
| `SaveDataLimitUIHelper` | Object | SetCurrentValue, AddComboBoxInternal, Load |
| `SaveDataMergedPlatformSaveGameIOProvider` | Object | CreateCachedManagedPathRegex, InitEnsureSameCacheUser, InitMoveToCache |
| `SaveGameIOProvider` | Object | ManagedFileWrite, ManagedFileRead, ManagedDirectoryInfoEnumerateFiles |
| `SaveGameIOProviderFixedRoot` | SaveGameIOProvider | GetPath |
| `SaveGameProvider` | SaveGameIOProviderFixedRoot | UpdateSizes, ShouldLimitSize, add_Initialized |
| `SaveGameProviderHelper` | Object | GetManagedPathFromBaseAndSubPath, GetManagedPathsFromBaseAndSubPaths |

## Changelog

- **2026-12-21 (V3.5.0 b16 retarget):** no record version moved; all versions
  through `main.ttw` 23, `.ttp` 62, inner 38/47, `TEFeatureDoor` 18 are
  unchanged (`il/full-v3.5.0/_global/WorldState.il.txt:1397-1398`,
  `il/full-v3.5.0/_global/PlayerDataFile.il.txt:1044`, `:1545`, `:1645`,
  `:1767`). `WorldState.SaveLoad(Stream)` IL=922 (from 926): catch log becomes
  `Log.Exception(ex, message, "Engine.Terrain", 200100)` and version > 14 load
  literals become 1,3,50,16 (ignored by the reader); no serialization order
  change (`il/full-v3.5.0/_global/WorldState.il.txt:276-291`, `:1007-1018`,
  `il/full-v3.5.0/_global/PooledBinaryReader.il.txt:1235-1238`). `Chunk.read`
  IL=767 (from 779) and the other error-path bodies change logging only
  (`il/full-v3.5.0/_global/Chunk.il.txt:1515-1590`,
  `il/full-v3.5.0/_global/ChunkSnapshotUtil.il.txt:104-165`,
  `il/full-v3.5.0/_global/World.il.txt:11629-12944`). PlayerDataFile method
  bodies are unchanged (`il/full-v3.5.0/_global/PlayerDataFile.il.txt:1031`,
  `:1690`).
- **2026-10-24 (V3.3.0 b18 retarget):** §0 format-version registry added. The
  `PooledBinaryReader`/`PooledBinaryWriter` migration is byte-neutral: normalized
  IL diff over 7297 dump files leaves 108 changed serialization methods, and the
  `PooledBinaryWriter` IL is identical between builds (`PooledBinaryReader` only
  gained `ReadExact(Span<byte>)`). Real record bumps: `EntityCreationData` 37 -> 38
  (bag as a length-prefixed blob via new `StreamUtils.ReadBlob`/`WriteBlob`),
  `TEFeatureStorage` 18 -> 20 (`ItemStackGrid` v2 record), `Bag` 1 -> 2,
  `Equipment` 4 -> 6, `Quest.FileVersion` 8 -> 9 (`QuestUniqueId`), `.ttp` header
  59 -> 62 (inventory/bag/equipment moved into three blobs). Unchanged: WorldState
  23, chunk 47, `SupportedSaveVersion` 32, `.7rg` container (all `RegionFile*` IL
  identical). IL re-pins: `Chunk.write` 605, `Chunk.read` 779,
  `PlayerDataFile` Save 130 / Load 225 / Read 657 / Write 325,
  `GameManager.SaveAndCleanupWorld` 502 / `SaveLocalPlayerData` 46,
  `RegionFileManager` 66 fields / 72 methods / 5290 IL with `DoSaveChunks` 308,
  new `AssertSafeToCallMultiBlockManager` and the deferred
  `MultiBlockManager.CullChunklessData()` cull (b18); `resetVolumeDataForChunks`
  removed (inlined). Live: a fresh b18 save's whole WorldState parses 470/470
  (version 23, `V 3.3.0 (b18)`, VI (1,3,30,18), providerId 7 FlatWorld for Empty);
  a b10 save loads on b18 with only the version-skew warning. New b18 sign save
  stores (`deletedSigns.dat`, `*.signs`) recorded as `not decoded`. Corpus tool
  note: `make save-roundtrip` has no save discovery, so it exits 2 on a machine
  without probe saves; run `tools/save_roundtrip_check.py <save-dir>` with an
  explicit directory (a fresh region-less save reports only
  `Region/: no region files (MISSING)` as FAIL, with the whole WorldState passing).
- **2026-08-12:** main.ttw full-file round-trip: the tool now parses the entire WorldState to EOF byte-exactly on 4 probe saves. Tail pins: SpawnPointList.Read starts with a version byte + i32 count (per-point Vector3+heading+team+mode, +u16 only when list version 2); weather size prefix counts itself (N = 4 + payload); volume blobs carry version-23 save-version i32 + len; dynamicSpawner 2 B, aiDirector 77 B, weather 208 B consistent across saves; nextEntityID 243-494; saveDataLimit -1; trailing 32-char Guid.
- **2026-08-12:** Full chunk-body round-trip added (`tools/save_roundtrip_check.py`
  parses every decompressed `Chunk.save` body byte-exactly: layers, maps, all 6
  channels, volumes, insideDevices). New pins in §2: `PooledBinaryWriter.Write(Byte[])`
  (IL=14) writes maps **raw with no length prefix**; exact map sizes 256/256/32/256/1536
  (topsoil 32 for version > 41, biome intensities 1536) from `Chunk.read` IL=779;
  `ChunkBlockLayer.Write` IL=36 and `ChunkBlockChannel.Write` IL=120 serialization
  shapes (1 flag byte per band, bpv table light/density/stability 1, damage/water 2,
  textures 6); `SavedInWorldTicks` set *after* write (first save carries 0). ~1390
  chunks across three probe saves parse byte-exactly; TE/entity chunks honestly
  marked (subclass bodies are the known annotation backlog).
- **2026-08-12:** Save format round-trip live-verified (`tools/save_roundtrip_check.py`). V2 on-disk layout corrected: location table at **4096**, timestamp at **8192** (V2 ctor IL=89 Seek(4096)+Read), payload sectors from 12288 (the earlier 4/4100 layout is V1-only). V2 payload framing pinned: Int32 length + **12-byte gap** (WriteData/ReadData Seek(+12)) + data; data = `"ttc\0"` + Chunk.CurrentSaveVersion u32 (47) as Int64 + raw Noemax deflate (level 3, no header) of the Chunk.save body (RegionFileChunkSnapshot.Update IL=111, WriteStreamCompressed IL=48). Negative-coordinate slot wrap documented (chunk -32 sits at slot 31 of region -1). 620+ real slots across three probe saves round-trip, m_X/m_Y/m_Z map back via GetOffsetFromXz; main.ttw header re-confirmed on each (waterLevel 62.88, chunkSize 16).
- **2026-08-11:** WaterLevel pinned: WorldConstants.WaterLevel = Block.cWaterLevel = 62.88 (Block cctor ldc.r4 62.88).
- **2026-08-11:** Channel/SmartArray IL re-verified: ctor IL=27, calcOffset IL=12, getData IL=39, GetSet IL=79, getSetData IL=49, checkSameValue IL=49, CheckSameValue IL=17, GetByte IL=31, Get IL=44, SmartArray get IL=46 / set IL=71 / clear IL=19 / copyFrom IL=7 / GetUsedMem IL=5 / write IL=5 / read IL=7, TileEntity write IL=19 / read IL=37 / UpdateTick IL=1 / CopyFrom IL=3 / OnLoad/OnReadComplete/OnUnload IL=1, InstantiateFromRead IL=88, TryReadLegacyType IL=81 (exact).
- **2026-08-11:** Region-file IL re-verified: ProtectedPositionCache ctor IL=30, GetChunkReadAccess IL=6, GetChunkWriteAccess IL=5/6, ScopedChunkReadAccess.Dispose IL=8, MergeOrCreateGroup IL=100, ThreadInfo.WaitForEnd IL=47, RegionItemData.Update IL=10/15, RegionFileChunkSnapshot.Update IL=111, WriteStreamCompressed IL=48, readIntoLoadStream IL=123, RegionFileAccessMultipleChunks.Write IL=20, RegionFileRaw.WriteData IL=229 / ReadData IL=96 / FindBestFreeSpace IL=77, ChunkMemoryStreamReader.Close IL=7, ChunkMemoryStreamWriter.Init IL=22 / Close IL=17 (exact).
- **2026-08-11:** WorldState IL re-verified: SaveWorldState IL=16, SetFrom IL=203, Save(path) IL=21, SaveLoad(Stream) IL=926, get_Guid IL=9, CalculatePlayerMapSize IL=28 (exact).
- **2026-08-11:** PlayerDataFile IL re-verified: Save IL=129, Load IL=223, Write IL=372, Read IL=564, FromPlayer IL=300, ToPlayer IL=463, WriteNetwork IL=8, Exists IL=25, ToggleWaypointHiddenStatus IL=12, PlayerMetaInfo Write(path) IL=43 / TryRead IL=133 / Write(BW) IL=38 / FromStream IL=30, ChunkBlockChannel.Write IL=120 / Read IL=151 (exact).
- **2026-08-11:** Region codec re-verified: RegionFileRaw.WriteData IL=229, sectorsStartOffset ldc.i4 779 at ReadData/WriteData/InitUsedSectors (exact).
- **2026-08-10:** Save IL re-verified: World.get_Guid IL=9, CalculatePlayerMapSize IL=28 (exact).
- **2026-08-10:** WorldState IL sizes re-verified: SetFrom IL=203, Save(String) IL=21 (exact).
- **2026-08-08:** Round-trip symmetry IL-verified: `WorldState.SaveLoad(Stream)` is a
  unified `IBinaryReaderOrWriter` codec (one path writes and reads, so write/read
  can't diverge); the documented field order (version, gameVersionString,
  VersionInformation, activeGameMode, water/chunk geometry incl. the Y/Z swap,
  chunkCount, providerId, seed, worldTime, timeInTicks, SpawnPointList, nextEntityID,
  saveDataLimit, dynamicSpawner/AIDirector blobs) matches the IL sequence exactly.
  `PlayerDataFile.Write`/`Read`: all 44 serialized fields appear on both sides;
  the 5 read-only references are runtime helpers (Save, WriteNetwork, metadata,
  bModifiedSinceLastSave, rentalEndTime), not serialized state.

- **2026-08-08:** WorldChunkCache.NotifyOnChunkBeforeSave (IL=19):
  IChunkCallback fan-out before chunk snapshot.

- **2026-08-08:** Dropped-backpack tracking (4): AddDroppedBackpack (IL=69)
  3-backpack cap with oldest eviction + 192 broadcast, RefreshSortedBackpacksList
  (IL=44), TryRemoveDroppedBackpack (IL=14), ProtectedBackpack record.

- **2026-08-08:** PlayerMetaInfo: XML Write/TryRead (IL=43/133) attribute set +
  hard-fail vs warn split; network Write/FromStream (IL=38/30) presence-bool
  prefixes.
- **2026-08-08:** PlayerDataFile read/apply: Read (IL=564) mirrors Write with
  version gates (bag/locked-slots v53/55/57/58, legacy equipment v54, rental
  u64/u32 v38, blobs, ownedEntities v44/46/47, modded flag); ToPlayer (IL=463)
  full apply incl. dummy-slot overflow drop + waypoint nav objects +
  progression/buffs/stealth blobs + born-at clamp; Save (IL=129) .bak/.tmp
  promote + meta sidecar; Exists (IL=25); ToggleWaypointHiddenStatus (IL=12).
- **2026-08-08:** Chunk buffered IO leaves: ChunkMemoryStreamReader (512000
  buffer, Close = Seek 0); ChunkMemoryStreamWriter Init stores target, Close
  flushes RegionFileAccessMultipleChunks.Write(dir, x, z, ext, buffer, pos).
- **2026-08-08:** SaveDataLimitUtils.CalculatePlayerMapSize (IL=28): area/256 *
  516 bytes per chunk, capped 270532608 (258 MiB), ArgumentException on
  non-positive area.
- **2026-08-08:** ChunkBlockChannel.Get IL=44 64-bit read (compressed
  getSameValue else getData) - the Chunk.GetWater accessor.
- **2026-08-08:** ChunkBlockChannel storage model: 64*bytesPerVal layers +
  sameValue compression, bandStart = (y>>2)*bytesPerVal, cellOffs =
  z*16+x+(y&3)*256 (1024 cells), getData/getSameValue byte assembly,
  GetSet IL=79 no-op/prefill/write, checkSameValue + CheckSameValue
  re-compression sweep, pooled CBCLayer alloc/free, ctor IL=27.
- **2026-08-08:** TileEntity preamble + registry: base write IL=19 (u16 v19,
  Vector3i chunkPos, u64 heapMapUpdateTime) / read IL=37 (v<=18 legacy i32
  discard, heapMapLastTime = time - AIDirector delay); InstantiateFromRead
  IL=88 type switch (12 concrete ctors, unknown dropped); TryReadLegacyType
  IL=81 legacy types 4/5/10/11/13/22 -> TileEntityComposite, gore discarded;
  base virtuals stubs.
- **2026-08-07:** WorldBlockTicker execute type-match gate; AddScheduled replace;
  Chunk.UpdateTick TE-only TeTick.
- **2026-08-07:** Save entry points table (SaveWorld / SaveAll / players.xml).
- **2026-08-07:** Sector `7rg` open path + V1 header layout (magic+version byte +
  4096+4096 tables); Raw 11-byte header (`7rr` + version:i32 + paddingBytes:i32).
- **2026-08-06:** §3.5 location/timestamp header packing closed (Raw i32 pairs + on-disk
  11/512/256/779 layout; sector LE u16 + unused byte + u8 length; ToShort/FromShort).

- **2026-08-02:** V3.1.0 SaveLoad Stream IL=926; CurrentSaveVersion=23; volume save-version ints + weather blob gates.

- **2026-07-28:** RegionFileV1/V2 WriteData (4096 sectors, header sizes 8196/12288, free alloc).

- **2026-07-28:** RegionFileRaw.FindBestFreeSpace best-fit / exact-fit algorithm.

- **2026-07-28:** PlayerDataFile ttp\0 magic, version 59, WriteNetwork = Write+meta.

- **2026-07-28:** main.ttw magic ttw\0; SaveLoad version gate; Load backup cascade (.bak / .ext.bak).

- **2026-07-28:** Region runtime path (DoSaveChunks/GetChunkSync), snapshot magic `ttc\0`+v47, Deflate writer/reader, WorldBlockTicker dual path + entry wire.
- **2026-07-18:** Save state machine + see also.  
- **2026-07-18:** Save/region narrative from loop-complete + realearth-surfaces + dedi-complete dumps.
