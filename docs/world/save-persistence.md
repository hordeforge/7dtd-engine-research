# Save/persistence orchestration: managed paths, slots, save info (dedicated V3.5.0)

**Owns:** the save-data orchestration layer under the world/region byte formats:
`SaveDataManagedPath` (Slot/Type/relative-path model), `SaveDataSlot`, `SaveDataType`,
`SaveDataUtils` (manager/prefs selection, managed-path detection, backup/restore path
mapping), `ISaveDataManager` and its three implementations, `ISaveDataPrefs` and its
three implementations, `SaveDataSizes`, `SaveInfoProvider` (+ nested `WorldEntryInfo`,
`SaveEntryInfo`, `PlayerEntryInfo`, `SaveSizeInfo`), `UserDataStorageType`.
**Not:** the on-disk byte formats of WorldState/chunks/regions
([save-region.md](../world/save-region.md)); when saves are triggered during boot/shutdown
([server-lifecycle.md](../admin/server-lifecycle.md)); player-file contents
([server-lifecycle.md](../admin/server-lifecycle.md) §3).
**Evidence:** `SaveDataUtils`, `SaveDataManagedPath`, `SaveDataSlot`,
`SaveDataTypeExtensions`, `SaveDataManager`/`SaveDataManagerBase`/`SaveDataManager_Placeholder`,
`SaveInfoProvider`, `SdFile`/`SdDirectory`, `GameIO` IL (dump locally with
`tools/src/DumpMethod`, git-ignored). **Hub:** [`INDEX.md`](../INDEX.md).
**Method:** [`re-methodology.md`](../meta/re-methodology.md).

This layer exists so console builds can route save I/O through a platform save-game
provider (quota, commit, backup). On the dedicated server every abstraction is present
but resolves to plain `System.IO` pass-through; understanding it explains the
`[SaveDataUtils]` boot log lines, the `.bup` files, and why `sdminfo` reports a
placeholder manager.

**V3.3.0 b18 re-check:** whole-file IL comparison of every type this doc owns
(`SaveDataManagedPath`, `SaveDataSlot`, `SaveDataType`/`Extensions`, `SaveDataUtils`,
`SaveDataManager*`, `SaveDataPrefs*`, `SaveDataSizes`, `SaveDataLimit*`,
`SaveInfoProvider`, `Sd*`, `GameIO`, `PlayerMetaInfo`) is empty between b10 and b18.
The b18 `PooledBinary*` migration does not reach this layer, and no file-format
claim in this doc moves (the byte formats it sits under are in
[save-region.md](../world/save-region.md), which does record b18 bumps).

**V3.4.0 b10 re-check (save path):** no record version moved. `WorldState` still
sets `CurrentSaveVersion` to 23 (`ldc.i4.s 23; stsfld`,
`il/full-v3.4.0/_global/WorldState.il.txt:1401`-`:1403`), the `.ttp` writer still
emits the `t`,`t`,`p`,0,62 header (`PlayerDataFile.Save`,
`il/full-v3.4.0/_global/PlayerDataFile.il.txt:1755`-`:1767`) and the reader still
gates on 62 (`:1044`). Every nested record version the b18 corpus pinned is unchanged
(`EntityCreationData`, `Bag`, `Equipment`, `TEFeatureStorage`, chunk preamble);
do not re-derive field lists here, the format owner is
[save-region.md](../world/save-region.md) §0. The b18 downgrade rule still
applies: b18 cannot read a newer record, which is why the versions have not
moved. A V3.4.0 reader accepts a b18 record; a b18 reader throws on the new
1000-range `Equipment` cosmetic ids, because b18 indexes `CosmeticMappingIDString`
directly (`il/full-v3.3.0/_global/Equipment.il.txt:2129`-`:2136`) where V3.4.0
guards with `TryGetValue` and clears the slot
(`il/full-v3.4.0/_global/Equipment.il.txt:2124`-`:2175`). A cross-build equipment
record is therefore not merely lossy in the newer-to-older direction.

**V3.5.0 b16 re-check (save path):** no record version moved. `WorldState`
still sets `CurrentSaveVersion` to 23
(`il/full-v3.5.0/_global/WorldState.il.txt:1397-1398`), the `.ttp` writer still
emits the `t`,`t`,`p`,0,62 header
(`il/full-v3.5.0/_global/PlayerDataFile.il.txt:1767`) and the reader still
gates on 62 (`:1044`); inner versions 38 and 47 are unchanged (`:1545`,
`:1645`). `WorldState.SaveLoad(Stream)` is IL=922 (from 926 on V3.4.0 b10):
its catch handler became one
`Log.Exception(ex, message, "Engine.Terrain", 200100)` call
(`il/full-v3.5.0/_global/WorldState.il.txt:1007-1018`), and the version > 14
load literals moved from 1,3,40,10 to 1,3,50,16 (`:276-291`), which the reader
ignores (`il/full-v3.5.0/_global/PooledBinaryReader.il.txt:1235-1238`). The
inner record bodies (`PlayerDataFile`, `Bag`, `Equipment`, `TEFeatureStorage`,
chunk read, `TEFeatureDoor` write) are unchanged; a b10 save loads on b16 and
only the embedded game version changes. Error logs on these paths move to the
coded log call; formats and field layouts do not move.

---

## 1. Layer overview

```mermaid
flowchart TD
  CALLERS[World.Save / RegionFileManager / GamePrefs.Save / PlayerDataFile ...]
  CALLERS --> SD[SdFile / SdDirectory / SdFileInfo facade]
  SD --> TGM{SaveDataUtils.TryGetManagedPath}
  TGM -->|managed| MGR[ISaveDataManager Managed* ops]
  TGM -->|not managed| IO[System.IO File/Directory]
  MGR --> REAL[SaveDataManager: platform provider, cache, commit]
  MGR --> PH[SaveDataManager_Placeholder: System.IO pass-through]
  REAL --> PROV[IPlatformSaveGameProvider native, console only]
```

Every `SdFile.Open/Exists/Delete/...` overload first calls
`SaveDataUtils.TryGetManagedPath(path, out managedPath)` (IL=47). If the path is inside
the managed root it dispatches to `ISaveDataManager.ManagedFileOpen` etc.; otherwise it
falls through to the matching `System.IO.File`/`Directory` call. `SdFileInfo` /
`SdDirectoryInfo` carry an optional `ManagedPath` so enumeration results stay managed.

**`SdFile` leaf shapes (all IL-verified):** the `Managed*` twins route to
`ISaveDataManager`: `ManagedReadAllBytes(path)` (IL=29) pools a
`PooledExpandableMemoryStream`, `ManagedOpen`s the file
(FileMode.Open / Read / ReadShare), `CopyTo`s and `ToArray`s it;
`ManagedExists` (IL=4) is `SaveDataManager.ManagedFileExists`;
`ManagedGetLastWriteTimeUtc` (IL=4) is the manager call and
`ManagedGetLastWriteTime` (IL=6) converts it `ToLocalTime()`.
The copy trio `ManagedToManagedCopy` / `ManagedToUnmanagedCopy` /
`UnmanagedToManagedCopy` (IL=33 each) open the source (Read/ReadShare) and
the destination (FileMode.Create when `overwrite` else OpenOrCreate,
Write/ReadShare) and `StreamUtils.StreamCopy` between them.
`SdDirectory` is the same routing for directories: `EnumerateDirectories` /
`EnumerateFiles` / `EnumerateFileSystemEntries` (IL=22-24 each) go through
`SaveDataUtils.TryGetManagedPath` and, for managed paths, `Select` the
`SaveDataManager.ManagedDirectoryEnumerate*` results back to strings (plain
`System.IO.Directory.Enumerate*` otherwise); `GetDirectories` /
`GetFileSystemEntries` (IL=4-6) are the `ToArray` wrappers;
`ManagedDelete` (IL=5) is `SaveDataManager.ManagedDirectoryDelete`;
`GetCurrentDirectory` (IL=2) stays plain. `SdDirectoryInfo` mirrors this
with `WrapFileSystemInfo`-selected `Enumerate*` variants.

**Dedicated reality:** `SaveDataUtils.s_isManagementEnabled` is set to
`MultiPlatform.SaveGameProvider != null` during init (§3). No code in the dedicated
`Assembly-CSharp` ever assigns `AbsPlatform.SaveGameProvider` (the only
`set_SaveGameProvider` call site is `AbsPlatform.Destroy`, which nulls it; the Steam /
EOS / LAN / Local / XBL factories in this build set none). So on the dedicated server
the flag stays false, `TryGetManagedPath` always returns false, and all save I/O is
plain `System.IO` under the user-data directory.

---

## 2. Path model: `SaveDataManagedPath`, `SaveDataSlot`, `SaveDataType`

### 2.1 Root and types

The managed namespace is rooted at `GameIO.GetUserGameDataDir()` (the dedicated
user-data dir, `UserDataFolder` launch pref / serverconfig). `SaveDataType` +
`SaveDataTypeExtensions` (IL: `GetPathRaw`=26, `GetSlotPathDepth`=19) define four
subtrees:

| SaveDataType | Root-relative path | Slot path depth | Meaning |
|---|---|---:|---|
| `User` = 0 | `` (root) | 0 | everything else under user data |
| `Saves` = 1 | `Saves` | **2** | `Saves/<World>/<SaveGame>` |
| `SavesLocal` = 2 | `SavesLocal` | 1 | per-server local saves on clients (GUID dirs) |
| `GeneratedWorlds` = 3 | `GeneratedWorlds` | 1 | RWG world folders |

`GameIO` mirrors this: `GetSaveGameRootDir` = user data + `Saves`,
`GetSaveGameLocalRootDir` = + `SavesLocal`, and the active dedicated save dir is
`Saves/<GameWorld>/<GameName>` from `GamePrefs` 33/31 with storage from pref 294
(`GameSaveStorageType`), measured in `GameIO.GetSaveGameDir()` IL=8.

**GameIO path/helper leaves (all IL-verified):** `GetDefaultPersistentDataPath()`
(IL=8) is `GetDocumentPath() + "/7 Days To Die"`;
`GetDefaultUserGameDataPath(folder)` (IL=18) falls back to
`GetCachedUserDataPath(0, folder)` with a log error when the native platform
is not yet initialized; `GetRoamingUserGameDataDir()` /
`GetDeviceLocalUserGameDataDir()` (IL=4 each) are `GetUserGameDataPath(1/0, "")`
(roaming vs device-local storage); `GetPlayerDataDir()` /
`GetPlayerDataLocalDir()` (IL=4 each) are `GetSaveGameDir()/Player` and
`GetSaveGameLocalDir()/Player` (the `Player` subtree in each save).
`GetPlayerSaves(foundSave, includeArchived)` (IL=26, with the
`<GetPlayerSaves>g__SearchSaveDir` scan IL=132) walks the roaming (when
`SaveRoamingEnabled`) and local `GetSaveGameRootDir` trees, and for each
`<World>/<SaveGame>` dir (names containing `#` skipped) skips archived saves
unless requested (`archived.flag`), reads the `main.ttw` header into a
`WorldState`, and invokes the `FoundSave` callback
(`storage, worldName, saveName, lastWriteTime, state, archived`), warning
`Error reading header of level '{0}'. Ignoring. Msg:{1}` on a bad header.
`IsWorldGenerated(worldName, storage)` (IL=7) is the existence of
`GetUserGameDataDir(storage)/GeneratedWorlds/<worldName>`;
`SetSaveGameLocalGuid(guid)` (IL=28) stores GamePref 159 and picks the save
storage pref 294 (0 when the local GUID dir exists, 1 otherwise, honoring
`SaveRoamingEnabled`).
Path helpers: `GetNormalizedPath` (IL=5) is `Path.GetFullPath` + trim;
`GetOsStylePath` (IL=16) flips `\` to `/` on Windows;
`IsAbsolutePath` (IL=92) switches on the runtime platform (drive-letter /
root rules); `MakeAbsolutePath(path)` (IL=10) prefixes `GetGamePath() + "/"`
for relative inputs; `GetFilenameFromPath` / `GetDirectoryFromPath`
(IL=19/18) split on the last resource separator;
`GetFileExtension` / `RemoveFileExtension` (IL=17/18) split on the last dot
for names longer than 4; `IsRunningAsSnap()` (IL=21) is Linux + `SNAP_NAME`;
`IsRunningInSteamRuntime()` (IL=65) probes `/etc/os-release` on Linux;
`GetGameExecutableName` (IL=80) returns the platform executable name.

### 2.2 `SaveDataManagedPath` construction

The constructor (`.ctor(String,Boolean)` IL=64) normalizes then precomputes everything:

```mermaid
flowchart TD
  IN[input path relative to root] --> FMT[TryFormatPath IL=106: trim spaces and slashes, backslash to slash, collapse duplicate separators]
  FMT --> ROOTCHK{Path.IsPathRooted?}
  ROOTCHK -->|yes| THROW[ArgumentException 'Path should not be rooted.']
  ROOTCHK -->|no| TYPE[GetSaveDataType IL=50: first segment vs type paths, ordinal-ignore-case + '/' boundary]
  TYPE --> SLOTR[GetSlotPathRange IL=77: walk slot-depth '/' separators]
  SLOTR --> RELR[GetPathRelativeToSlotRange IL=54]
  RELR --> SLOT[new SaveDataSlot of this path]
```

Derived members: `Type`, `SlotPath` (e.g. `Saves/Navezgane/MyGame`),
`PathRelativeToSlot` (remainder, e.g. `Region/r.0.0.7rg`), `IsParentOf`/`GetChildPath`/
`TryGetParentPath` (string-segment operations on the normalized form; `IsParentOf`
itself is IL=6, the 42 belongs to its compiler-generated local helper), and
`GetOriginalPath()` IL=6 = `Path.Combine(s_saveDataRootPathPrefix, PathRelativeToRoot)`
normalized, which converts back to an absolute OS path. Comparison operators order by
the relative string, so paths are usable as sorted dictionary keys.

`SaveDataSlot` (struct) wraps a `SaveDataManagedPath` whose relative-to-slot part is the
sentinel child `d`: the `(SaveDataType, slotPath)` ctor (IL=54) builds
`<typePath>/<slotPath>/d` so that `Slot.Type`/`Slot.SlotPath` reuse the path parsing;
`GetSimpleSlot()` re-canonicalizes. `ToString()` prints `Saves[Navezgane/MyGame]`.

### 2.3 Managed-path detection (`SaveDataUtils`)

`UpdatePaths()` (IL=61) builds two compiled regexes anchored on the escaped normalized
user-data dir: one with capture groups (`(?:$|[\\/](?<2>.*)$)`, group 2 = relative
path) used by `TryGetManagedPath`, one without groups used by `IsManaged` (IL=16).
Options value 536 = Compiled | Singleline | CultureInvariant. Both helpers return false
immediately when `s_isManagementEnabled` is false, which is the permanent dedicated
state, so on the server they are two predictable branch instructions per file op.

---

## 3. `SaveDataUtils` lifecycle: manager and prefs selection

`GameEntrypoint.EntrypointCoroutineInternal` (the shared boot path, before
`GameManager.StartGame`; see [server-lifecycle.md](../admin/server-lifecycle.md) §1) yields
`SaveDataUtils.InitStaticCoroutine()`. Its state machine (`<InitStaticCoroutine>d__17.MoveNext` IL=96):

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> UpdatePaths: InitStatic Begin (once, s_initStatic guard)
  UpdatePaths --> Probe: provider = MultiPlatform.SaveGameProvider
  Probe --> WaitProvider: provider != null (console)
  WaitProvider --> WaitProvider: yield until Status.IsTerminal
  WaitProvider --> RealManager: new SaveDataManager(provider)
  Probe --> Placeholder: provider == null (dedicated PC path)
  Placeholder --> ManagerInit: SaveDataManager_Placeholder.Instance
  RealManager --> ManagerInit
  ManagerInit --> PrefsFile: LaunchPrefs.PlayerPrefsFile true
  ManagerInit --> PrefsUnity: false (dedicated default)
  PrefsFile --> Done: SaveDataPrefsFile prefs.cfg
  PrefsUnity --> Done: SaveDataPrefsUnity
  Done --> [*]: InitStatic Complete
```

- `s_isManagementEnabled = (provider != null)`; the manager becomes either
  `new SaveDataManager(provider)` or the `SaveDataManager_Placeholder` singleton, then
  `Init()` runs and `SdDirectory.CreateDirectory(GetUserGameDataDir())` ensures the root.
- Prefs: `LaunchPrefs.PlayerPrefsFile` defaults to `DeviceFlags.IsCurrent(24)`
  (XBoxSeriesS|X only), so the dedicated server defaults to `SaveDataPrefsUnity`
  (Unity `PlayerPrefs`) unless launched with `-PlayerPrefsFile`; the file variant is
  `SaveDataPrefsFile("<userdata>/prefs.cfg")`, an escaped key/value text store.
- `SaveDataPrefsUninitialized` is the pre-init sentinel installed by the `.cctor`.
- Overrides: `SetSaveDataManagerOverride` / `SetSaveDataPrefsOverride` (+ `Clear*`)
  swap the active instances with guard logging. **No caller exists in the dedicated
  assembly**; they are test/automation hooks (and a modding seam).
- `Destroy()` (called from `PlatformApplicationManager.RestartProcess`) flushes
  `SdPlayerPrefs`, `Cleanup()`s the manager, resets prefs to uninitialized, and destroys
  the native provider if present.

`ISaveDataPrefs` (interface, three default-arg convenience overloads with bodies) is
implemented by `SaveDataPrefsFile`, `SaveDataPrefsUnity`, `SaveDataPrefsUninitialized`.

---

## 4. `ISaveDataManager` and implementations

Member surface (from all call sites): `Init`, `Cleanup`, `CommitAsync`, `CommitSync`,
`CommitCoroutine`, `IsCommitPending(token)`, `GetWriteMode`/`SetWriteMode`
(`SaveDataWriteMode` None=0 / Immediate=1 / Deferred=2), `GetSizes`, `UpdateSizes`,
`ShouldLimitSize`, `AppliesSaveSizeLimit`, `Register/DeregisterRegionFileManager`,
`CommitStarted`/`CommitFinished` events, and the `Managed*` file/directory mirror of
`System.IO`.

| Implementation | Backing | Dedicated use |
|---|---|---|
| `SaveDataManagerBase` | abstract; no-op defaults (limit=false, sizes=0, commit token 0) plus the commit-event pump (`QueueOnCommitTask` posts to main thread via `ThreadManager.AddSingleTaskMainThread`, IL=28) | base of all three |
| `SaveDataManager` | `IPlatformSaveGameProvider` + merged IO provider, cached streams, write thread | **never instantiated on dedicated** (provider null) |
| `SaveDataManager_Placeholder` | direct `System.IO` pass-through on `GetOriginalPath()` (e.g. `ManagedFileOpen` IL=7 is `File.Open`) | the singleton the dedicated server runs with |
| `SaveDataManager_Minimal` | per-path lock + concurrent-open detection around `FileStream` | present, **no in-assembly callers** (unused on this build) |

### 4.1 The real `SaveDataManager` (console codepath, documented for completeness)

- `Init()` (IL=8): `SetWriteMode(Deferred)`, `InitRestoreBackups()`,
  `InitFileSizeTracking()`.
- **Backup/restore mapping** lives in `SaveDataUtils`:
  `GetBackupPath(p)` (IL=6) appends the literal suffix `.bup` to the relative path;
  `GetRestorePath(p)` (IL=24) strips it (throws if the suffix is missing). Writers
  (`SaveDataManager.`CachedStream`..ctor`) create the `.bup` sibling before overwriting
  when `provider.ShouldBackup()`; `InitRestoreBackups` (IL=67) scans `SaveDataType.User`
  recursively for `*.bup`, deletes the half-written original and moves the backup back
  (crash-safe write-then-swap). `ManagedFileDelete` also removes the paired `.bup`.
- **Size tracking:** `InitFileSizeTracking` (IL=70) folds every file into
  `fileSizesBySlot: Dictionary<SaveDataSlot, `SlotSizeData`>`;
  `TryGetTrackedSize` answers per-file size plus an `isPriorityFile` flag.
  `IsPriorityFilePath` (IL=17): type is `Saves` and `PathRelativeToSlot` starts with
  `Region`, i.e. region files ([save-region.md](../world/save-region.md) §3) are the priority
  class the commit scheduler and the slot's largest-priority-file accounting favor.
- **Commit:** `CommitAsync` (IL=17) just bumps `explicitCommitNeeded` when Deferred;
  a `SaveDataManager_WriterThread` (`ThreadManager.StartThread` in `SetWriteMode`
  IL=71) drains cached streams (`TryGetNextStreamToCommit`, `CommitPendingChanges`) and
  flushes to the provider. `CommitSync`/`CommitCoroutine` wait on the returned token via
  `IsCommitPending`.
- `ShouldLimitSize`/`GetSizes`/`UpdateSizes` delegate to the provider;
  `AppliesSaveSizeLimit` is hardcoded true (placeholder/base: false).
- `RegionFileManager` registers itself in its ctor and deregisters in `Cleanup`, so the
  manager can coordinate commits with the region save thread.

`SaveDataSizes` is a trivial struct: `(total, remaining)` with `Used = total - remaining`.

`UserDataStorageType` is `DeviceLocal = 0` / `Roaming = 1`, and
`UserDataStorageTypeExtensions.UsesDataLimit` (IL=4) is exactly `storage == Roaming`.
The dedicated server always runs `DeviceLocal` (roaming needs platform
`IUserDataRoaming` support), so no data-limit math ever binds.

---

## 5. `SaveInfoProvider`: enumerating worlds and saves

Lazy singleton (`Instance` IL=6) with a dirty-flag cache: every public getter calls
`RefreshIfDirty()` (IL=194); `SetDirty()`/`ClearResources()` invalidate. Refresh
pipeline:

```mermaid
flowchart TD
  RD[RefreshIfDirty] --> LW[ProcessLocalWorlds: PathAbstractions.WorldsSearchPaths]
  RD --> LS[ProcessLocalWorldSaves x storage: Saves root]
  RD --> RS[ProcessRemoteWorldSaves x storage: SavesLocal root]
  LS --> PSE[ProcessSaveEntry per save dir]
  PSE --> PPE[ProcessPlayerEntries per Player dir]
  RD --> SUM[totalUsedBytes = worldsSum + localSavesSum + remoteSavesSum]
  SUM --> LIM{manager.ShouldLimitSize?}
  LIM -->|yes| ALLOW[totalAllowanceBytes = provider Total - 5242880 reserve]
  LIM -->|no| NOLIM[totalAllowanceBytes = -1]
```

- **Worlds** (`ProcessLocalWorlds` IL=136): every `AbstractedLocation` from the worlds
  search paths becomes a `WorldEntryInfo`; the type label is localized
  mod/built-in/generated (`EAbstractedLocationType` Mods=3 / GameData=4 / else
  UserDataPath=2), `WorldDataSize` = `GameIO.GetDirectorySize`, version and world size
  from `WorldInfo.LoadWorldInfo`, and `HideIfEmpty` for the `Empty`/`Playtesting`
  stock worlds. Key = `name.ToLowerInvariant() + "_" + normalizedFullPath`.
- **Local saves** (`ProcessLocalWorldSaves(UserDataStorageType)` IL=254): walks
  `Saves/<World>/<Save>`; deletes world folders that contain no saves at all
  (`SdDirectory.Delete` on empty); classifies each save's world as normal,
  **conflicted** (same world name matched more than one location, synthetic
  `WorldEntryInfo` keyed with a localized `xuiDmConflicted` suffix) or **deleted**
  (no world of that name exists any more, `xuiDmDeleted`), then `ProcessSaveEntry`.
  Roaming is only scanned when `IUserDataRoaming.SaveRoamingEnabled`.
- **`ProcessSaveEntry`** (IL=182): reads the `main.ttw` **WorldState header**
  ([save-region.md](../world/save-region.md) §1) to get `gameVersion` and `saveDataLimit`;
  fills `SaveSizeInfo { BytesOnDisk (GetDirectorySize), BytesReserved (saveDataLimit),
  IsArchived (archived.flag file, only when data limit enabled), StorageType }`; logs
  when disk size exceeds the serialized limit; warns on missing `main.ttw` (except
  `WorldEditor`/`PrefabEditor` saves); accumulates into the world entry
  (`SaveDataCount`, `SaveDataSizeTotal`, `SaveDataSizeForLimit`) and `localSavesSum`.
  Save key = `"{world}/{save}_{storage}".ToLowerInvariant()`.
- **`ProcessPlayerEntries`** (IL=206): scans `<save>/Player`, groups files by user id
  stem, builds `PlayerEntryInfo { Id, PrimaryUserId (TryFromCombinedString), Size,
  LastPlayed }` and enriches from `.meta` files (`PlayerMetaInfo`: NativeId, cached
  name, level, distance walked). Platform display names resolve asynchronously via
  `PlayerEntryInfoPlatformDataResolver`.
- **Remote saves** (`ProcessRemoteWorldSaves` IL=276): walks `SavesLocal/<guid>` dirs,
  reading `RemoteWorldInfo.xml` and `PathAbstractions.`Contextual`.FindDownloadedRemoteWorld`.
  This is the **client-side** store for worlds joined on servers (the dedicated server
  is the origin of that data, not a consumer); orphaned entries surface under a
  localized `[Remote Worlds]` group.

### 5.1 Size math and data-limit protection

- `SaveSizeInfo.ReportedSize` = `max(BytesOnDisk, BytesReserved)` when the storage uses
  the data limit and the save is not archived, else `BytesOnDisk`;
  `Archivable` = data-limited and `BytesReserved >= BytesOnDisk`.
- `UsesDataLimit` everywhere reduces to `StorageType == Roaming`, so on dedicated all
  entries report raw disk bytes and `DataLimitEnabled`
  (= `manager.ShouldLimitSize()`) is false.
- `TotalAllowanceBytes`: provider `GetSizes().Total` minus
  `GetPlatformReservedSizeBytes` (constant 5242880 = 5 MiB), or -1 when no limit;
  `TotalAvailableBytes = allowance - used`. `RefreshIfDirty` also assigns
  `BarStartOffset`s for the storage-bar UI (worlds sorted by key ordinal-ignore-case,
  saves newest-first via `LastSaved` CompareTo, players walked backwards).
- `SetDirectoryProtected`/`IsDirectoryProtected` keep an in-memory `HashSet<string>` of
  `Path.GetFullPath`-normalized dirs. Only `XUiC_SaveSpaceNeeded` (protect the active
  save while freeing space) and `XUiC_DataManagement` consult it: **client/console UI
  only**, not a dedicated protection mechanism.

---

## 6. Who calls this on the dedicated server (FindCallers)

(`FindCallers` is since retired for `Xref`; this table stands as recorded
evidence from the tool that produced it.)

| Caller | What it uses | Dedicated? |
|---|---|---|
| `GameEntrypoint` boot coroutine | `SaveDataUtils.InitStaticCoroutine` | yes (boot) |
| `World.Save` | `SaveDataManager.CommitAsync` after WorldState write | yes (no-op commit) |
| `RegionFileManager` ctor / `Cleanup` / `DoSaveChunks` | register/deregister, `AppliesSaveSizeLimit` | yes (limit false) |
| `GamePrefs.Save` | `CommitAsync` | yes |
| `GameManager.Cleanup` | `ISaveDataManager.Cleanup` | yes (shutdown) |
| `GameManager.startGameCo` | `SaveInfoProvider.Instance.ClearResources()` | yes (boot invalidation) |
| `WorldGenerationEngineFinal.WorldBuilder.SaveData` | commit coroutine + `SaveInfoProvider` sizes | yes when RWG generates |
| `ConsoleCmdSaveDataManagerInfo` (`sdminfo`) | dumps manager + provider state | yes (diagnostic) |
| `SdFile`/`SdDirectory` (everywhere: regions, player data, dynamic mesh, Twitch, prefs) | `TryGetManagedPath` per op | yes (always unmanaged branch) |
| `GameManager.worldInfoCo` (via `NetPackageWorldInfo`) | remote save entries, allowance | **client-only** (join handshake receiver) |
| `XUiC_DataManagement`, `XUiC_SaveSpaceNeeded`, `XUiC_ContinueGame`, `XUiC_NewGame`, `XUiC_DM*` lists, `XUiC_BugReport*` | full `SaveInfoProvider` surface, directory protection | client/console-only UI |
| `UserDataManagement` (WorldMove/GameSaveMove/GameSaveCopy) | entry enumeration, `ShouldBeMovedWithSave` | client/console-only (storage migration) |

`WorldEntryInfo.ShouldBeMovedWithSave(target)` (IL=16): move the world folder together
with a save only when the target storage is data-limited, the world is `Moveable`
(user-data generated worlds), and it currently sits in a different storage: pure
roaming-migration logic, inert on dedicated.

### Dedicated-relevance verdict for the scoped types

- **Dedicated-active (trivially):** `SaveDataManagedPath`, `SaveDataSlot`,
  `SaveDataUtils`, `ISaveDataManager` (as `SaveDataManager_Placeholder`),
  `ISaveDataPrefs` (as `SaveDataPrefsUnity`), `UserDataStorageType` (always
  `DeviceLocal`), `SaveInfoProvider.ClearResources` on boot.
- **Client/console-only in practice:** the real `SaveDataManager` (needs a platform
  save-game provider absent from this build), `SaveDataSizes` beyond the zero struct,
  the data-limit/allowance/protection math and `WorldEntryInfo`/`SaveEntryInfo`/
  `PlayerEntryInfo` consumers (all UI or client join), remote-save (`SavesLocal`)
  scanning. `SaveDataManager_Minimal` has **no callers at all** in this assembly.

### GamePrefs.Save: two persistence paths (IL=78 / IL=29 / IL=92)

`GamePrefs.Save()` (parameterless, IL=78) is the dedicated-server write path
(`GameManager.SaveAndCleanupWorld` IL_06B0, `ConsoleCmdGfx`, `ConsoleCmdSetTempUnit`,
and `GameManager.Awake`). It walks `s_propertyList`, writes every
`IsPersistent` decl into `SdPlayerPrefs` keyed by the cached enum name, then
`SdPlayerPrefs.Save()` + `SaveDataManager.CommitAsync()` and logs
`Persistent GamePrefs saved`. The per-type mapping (switch on
`PropertyDecl.type`, `EnumType`): `Int` → `SetInt`, `Float` → `SetFloat`,
`String` → `SetString`, `Bool` → `SetInt(name, 1/0)` (bools are stored as 0/1
ints), `Binary` → `SetString(name, Utils.ToBase64(str))` (a string blob
base64-encoded before it touches the prefs store).

`Save(sdfFileName)` (IL=29) is a thin wrapper that collects every enum name and
delegates to `Save(sdfFileName, List<EnumGamePrefs>)` (IL=92). That overload
opens `SDF.SdfFile(file)` (created + `Load()`ed), writes each pref present in
the caller-supplied list through the typed `SdfFile.Set` overloads
(`Set(name, float/int/string/bool)`, `Binary` → `Set(name, str, true)`), then
`Save()`, with errors caught and logged via `Log.Error`. Callers are the
client/console option menus only (`XUiC_OptionsDialogBase.saveChanges`,
`XUiC_NewContinueGameSettings.SaveGameOptions`) - the SDF variant is not part
of the dedicated shutdown chain.

---

## Related docs

| Doc | Why |
|---|---|
| [save-region.md](../world/save-region.md) | WorldState/`main.ttw` header this layer reads; region files this layer prioritizes |
| [server-lifecycle.md](../admin/server-lifecycle.md) | boot/shutdown points where init, save, and cleanup fire |
| [world-chunks.md](../world/world-chunks.md) | RegionFileManager that registers with the manager |
| [managers.md](../loop/managers.md) | where these singletons sit among the other managers |
| [console-commands.md](../admin/console-commands.md) | `sdminfo` diagnostic command |

## Changelog

- **2026-12-21 (V3.5.0 b16 retarget):** save-path layer unchanged; no record
  version moved (`WorldState.CurrentSaveVersion` still 23,
  `il/full-v3.5.0/_global/WorldState.il.txt:1397`; `.ttp` header still 62,
  `il/full-v3.5.0/_global/PlayerDataFile.il.txt:1767`). `WorldState.SaveLoad(Stream)`
  IL=922 (from 926) loses 4 instructions from the catch-log rewrite and moves
  the version literals to 1,3,50,16 without changing bytes. A b10 save loads on
  b16; error log text and sink change on the paths listed in
  [save-region.md](../world/save-region.md) §2.
- **2026-11-05 (V3.4.0 b10 retarget):** save-path layer untouched again; no
  record version moved (`WorldState.CurrentSaveVersion` still 23,
  `il/full-v3.4.0/_global/WorldState.il.txt:1401`; `.ttp` header still 62,
  `il/full-v3.4.0/_global/PlayerDataFile.il.txt:1755`). The b18 downgrade rule
  still applies; the only cross-build hazard is the V3.4.0 `Equipment` cosmetic-id
  range, which b18's reader does not guard.
- **2026-10-24 (V3.3.0 b18 retarget):** every type this doc owns is IL-identical
  between b10 and b18, so the managed-path/slot/manager/prefs claims carry over
  unchanged. The b18 record-version bumps (`EntityCreationData` 38, `Bag` 2,
  `Equipment` 6, `.ttp` 62, ...) are one layer down and documented in
  [save-region.md](../world/save-region.md) §0.
- **2026-08-11:** Save-path IL re-verified: TryGetManagedPath IL=47, ManagedReadAllBytes IL=29, ManagedExists IL=4, ManagedGetLastWriteTimeUtc IL=4 / LastWriteTime IL=6, UnmanagedToManagedCopy IL=33, EnumerateFiles/Entries IL=22-24, GetFileSystemEntries IL=4-6, ManagedDirectoryDelete IL=5, GetCurrentDirectory IL=2, GetSaveGameDir() IL=8, GetDefaultUserGameDataPath IL=18, GetDeviceLocalUserGameDataDir IL=4, GetPlayerDataLocalDir IL=4, GetPlayerSaves IL=26 + SearchSaveDir IL=132, IsWorldGenerated IL=7, SetSaveGameLocalGuid IL=28, GetNormalizedPath IL=5 (exact).
- **2026-08-10:** SdFile managed-path IL re-verified: ManagedExists IL=4, ManagedGetLastWriteTime IL=6, ManagedGetLastWriteTimeUtc IL=4 (exact).
- **2026-08-10:** Save-path IL sizes re-verified: TryGetManagedPath IL=47, SdFile.ManagedReadAllBytes IL=29 (exact).
- **2026-08-07:** GamePrefs.Save overloads (IL=78 / 29 / 92): parameterless
  SdPlayerPrefs path (persistent prefs, bool to 0/1 int, Binary to base64) is
  the dedicated shutdown path; SDF-file variant is client-menu only.
- **2026-07-24:** Initial doc: managed path/slot model, SaveDataUtils init + backup/restore mapping, manager implementations, SaveInfoProvider enumeration and size math, dedicated-vs-client call map from FindCallers.
