# Dedicated wire protocol (V3.5.0 pin; V3.1.0/V3.0.1-era goldens still cited)

**Current game pin:** V **3.5.0 (b16)**. Framing/join and most package bodies are stable from the V3.0.1 corpus. The TE outer wire and the PackageIds VersionInformation are in [protocol-packages.md](../network/protocol-packages.md); the latest live PackageIds head is the V3.5.0 b16 one (minor=50 build=16, map count 190, §3 and §4 below), measured on 2026-12-21 from a stock client that Steam auto-updated to V3.5.0 b16 (build `27246757`, client `Assembly-CSharp.dll` sha256 `fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f`, 12038144 bytes). Its id table is identical to the V3.4.0 measured table (0 added, 0 removed, 0 moved; 52 ids observed on the wire, [protocol-packages.md](../network/protocol-packages.md) §1.6.1). The b18 head (minor=30 build=18, 188) is kept as history, and the last hex capture is the b9 one (minor=20 build=9). The package-set delta is [protocol-packages.md](../network/protocol-packages.md) §1.5.0. Loadgen dual fixtures cover both heads.


**Owns:** LiteNet framing, pre-auth challenge, PackageIds, join sequence, post-login enter-game package batch, `NetPackageRequestToSpawnPlayer` / RequestToSpawnPlayer/PlayerId/PlayerSpawnedInWorld, golden package body layouts.  
**Not:** the exhaustive per-package body catalog + protocol-wide metadata census (that is [`protocol-packages.md`](../network/protocol-packages.md)); LiteNet event dispatch internals (closed 2026-08-10, [network.md](../network/network.md) §4.0); EAC wire (residual).  
**Hub:** [INDEX.md](../INDEX.md).  
**Visual frames (RFC bars + Mermaid):** [`protocol-frames.md`](../network/protocol-frames.md).  
**Full package bodies + census (channels, compress, pre-auth, encryption handshake):** [`protocol-packages.md`](../network/protocol-packages.md).  
**Clone use:** [ZIG_CLONE.md](../../../zdtd-server/docs/ZIG_CLONE.md) · implementation [`../../zdtd-server/`](../../../zdtd-server).  
**Replication policy:** [network.md](../network/network.md).  
**Evidence:** `7dtd-loadgen` `PackageCodec.cs` / `JoinStateMachine.cs` / `GameJoinClient.cs` (live joins); `il/dedi-complete-v3.2.0/` NetPackage census; ConnectionManager dumps.

**Endianness:** little-endian (BinaryWriter / .NET). Strings: length-prefixed UTF-8 as .NET `BinaryWriter.Write(string)`.

> **Byte diagrams:** every golden package has an offset table + Mermaid field strip in  
> **[protocol-frames.md](../network/protocol-frames.md)** (challenge, envelope, PackageIds, Login, PosAndRot, RelPos, AliveFlags, DamageEntity, …).

---

## 1. Ports and transport

| Item | Observed / stock |
|---|---|
| Game / Steam “connect” port | Often **ServerPort** (e.g. 26900) |
| LiteNetLib data port | **ServerPort + 2** (e.g. **26902**) on this install |
| Transport | UDP via **LiteNetLib** |
| Delivery for game pkgs | Reliable ordered (loadgen uses delivery **2**) |
| Password | serverconfig; encryption packages exist (path incomplete) |
| EAC | Off for bots and C# mods; `NetPackageEAC` residual |

Loadgen and RealEarth docs use 26902 for bots. Clone should bind the LiteNet listen port clients actually dial.

```mermaid
flowchart LR
  CLI[Stock client / loadgen]
  UDP[UDP LiteNet]
  CH[Challenge 0xCA]
  GP[Game packages channel 0]
  CLI --> UDP --> CH --> GP
```

---

## 2. Pre-auth challenge

Before normal packages, server sends **raw** 17 bytes (not the channel envelope).  
**Frame diagram:** [protocol-frames.md §1](../network/protocol-frames.md#1-challenge-raw-before-game-envelope).

```text
[0]    = 0xCA   // PackageCodec.ChallengeChannelMarker = 202
[1..16] = Guid  // 16 bytes
```

Client **echoes** the same 17 bytes. Constants: `ChallengeSize = 17`.

The 17-byte frame and both LiteNetLib auth wrappers are unchanged in V3.5.0:
the server allocates 17 bytes, sets byte 0 to 202 and writes the 16-byte Guid
at offset 1
(`il/full-v3.5.0/_global/NetworkServerLiteNetLib_LiteNetLibAuthWrapperServer.il.txt:238-249`),
requires 17 bytes and marker 202 back (same file lines 363, 388), and the
client echoes when `PeekByte() == 202`
(`il/full-v3.5.0/_global/NetworkClientLiteNetLib_LiteNetLibAuthWrapperClient.il.txt:30-55`).

---

## 3. Game message envelope (after challenge)

**Frame diagram:** [protocol-frames.md §2](../network/protocol-frames.md#2-game-channel-envelope--package-stream).

From `NetConnectionSimple` / `NetworkServerLiteNetLib` RE (loadgen comments + golden assert):

```text
LiteNetLib payload (reservedHeaderBytes = 1):

offset 0: channel:u8              // game channel 0 for most packages
offset 1: payloadSize:i32         // bytes after this envelope header
offset 5: compressed:u8           // 0 = uncompressed path used by bots
offset 6: encrypted:u8            // 0 when unencrypted
offset 7: pkgCount:u16            // number of inner packages
offset 9: payload begins
  for each package:
    contentLen:i32                // size of (pkgId + body) ONLY
    pkgId:u16
    body: contentLen-2 bytes
```

**Rule:** `contentLen = 2 + body.Length` (excludes the contentLen field).  
Stock write: `length = end - start - 4` in WriteToStream.

Outer size check:

```text
framed.Length == 1 + 8 + payloadSize
```

Constants:

| Name | Value |
|---|---:|
| ReservedHeaderBytes | 1 |
| OuterEnvelopeAfterChannel | 8 |
| Uncompressed / unencrypted | 0 / 0 |

### Live capture head (PackageIds, channel 0)

V3.5.0 b16 was captured live on 2026-12-21 from a real stock client joining a
stock dedicated server (evidence and hashes:
[protocol-packages.md](../network/protocol-packages.md) §1.6.1). The client was
the Steam Windows build auto-updated to V3.5.0 b16; its triple is release=1
major=3 minor=50 (0x32) build=16 (0x10) and its map count is **190** (0xBE).
`Constants..cctor` constructs `VersionInformation(1, 3, 50, 16)`
(`il/full-v3.5.0/_global/Constants.il.txt:13-22`), matching the captured bytes.
The payload is the same packing as the older heads below, which are kept as
captured history; the v350 and v340 heads are not reprinted as hex because that
block is the bytes of those older captures.

V3.4.0 b10 was captured live on 2026-11-05 from a real stock client joining a
stock dedicated server (evidence and hashes:
[protocol-packages.md](../network/protocol-packages.md) §1.6.2). Its triple is
release=1 major=3 minor=40 (0x28) build=10 (0x0A) and its map count is **190**
(0xBE).

V3.3.0 b18 was captured live on 2026-11-05 the same way (evidence
[protocol-packages.md](../network/protocol-packages.md) §1.6.3). Its triple is
release=1 major=3 minor=30 (0x1E) build=18 (0x12) and its map count is **188**
(0xBC):

```text
V3.3.0 live:  00 8A 12 00 00  00 00  01 00  86 12 00 00  00 00  01 03 00 00 00  1E 00 00 00  12 00 00 00  BC 00 00 00  14 ...
V3.1.0 live:  00 BC 12 00 00  00 00  01 00  B8 12 00 00  00 00  01 03 00 00 00  0A 00 00 00  0E 00 00 00  BD 00 00 00  14 ...
V3.0.1 era:  00 BC 12 00 00  00 00  01 00  B8 12 00 00  00 00  01 03 00 00 00  01 00 00 00  04 00 00 00  BD 00 00 00  ...
ch payload=0x128A  c e  cnt=1  content=0x1286  pkgId=0
version (V3.3.0): release=1 major=3 minor=30 build=18
version (V3.1.0): release=1 major=3 minor=10 build=14
version (V3.0.1): release=1 major=3 minor=1 build=4
map count: 0xBC = 188   first name: len 0x14 "NetPackagePackageIds"
```

Display version packing: `VersionLongString` → **`V 3.5.0`** for Minor=50 Build=16,
which splits as Minor/10 and Minor%10 (the V3.4.0 pin was Minor=40 Build=10 →
"V 3.4.0"; the V3.3.0 pin was Minor=30 Build=18 → "V 3.3.0"; the V3.2.0 pin was
Minor=20 Build=9 → "V 3.2.0"; see loadgen; `Constants.cVersion*`).

---

## 4. Dynamic package ID map

`NetPackageManager` maps **type name string → u16 id** at runtime.

Server → client: **`NetPackagePackageIds`** body:

```text
Version (release:u8, major:i32, minor:i32, build:i32)
count:i32
count × string  // type names in id order (index = id)
serverUseEac:bool
hasHostUserAndToken:bool (+ optional platform user blobs)
```

Client must use **server-advertised** ids for all later packages. Do not hard-code ids across game versions.

Current DLL census (`tools/bin/Census.exe`, `netpackage_top_level_count` in
`tools/data/stock_facts.json`): **194** `NetPackage*` top-level types (the census
excludes `NetPackageManager`). The latest live V3.5.0 b16 join advertised **190**
ids, 0..189, with the same names and order as V3.4.0; 52 of those ids were
carried as envelope traffic by that join. The V3.4.0 join advertised the same
**190** ids and the b18 join advertised **188**, 0..187 (all measured, §3 and
[protocol-packages.md](../network/protocol-packages.md) §1.6.1-§1.6.3). The
count reconciles as 194 top-level minus the **8** prefix types that never
register (the abstract base `NetPackage`, the abstract intermediate
`NetPackageEntityTargeted`, the abstract helper `NetPackageLogger`, the
`NetPackageDirection` enum, and the plain helpers `NetPackageEntry`,
`NetPackageInfo`, `NetPackageMeasure`, `NetPackageMetrics`) plus **4** nested
packages the census misses because it walks top-level types only:
`NetPackageDroneParticleEffect`, `NetPackageDroneDataSync`,
`NetPackageTreeFade` and `NetPackageLight`, which register under their short
names: 194 - 8 + 4 = 190 (b18: 192 - 8 + 4 = 188). The census count 194 includes
`Audio.NetPackageAudio`, non-nested but in the `Audio` namespace; it registers
and is id 189. The V3.2.0 195 / 187 and V3.0.1 194 / 189 pairs are
census/inference counts; the other live maps are V3.3.0 b18 at 188 and V3.1.0
b14 at 189 (§3). The V3.5.0 registration walk and dictionary files are
byte-identical to V3.4.0, metadata order is identical, and the live id-0 payload
confirms the same 190 ids. The current wire delta is
[protocol-packages.md](../network/protocol-packages.md) §1.5.0.

### Family counts (census)

| Family | Approx count |
|---|---:|
| Entity* | 32 |
| Player* | 16 |
| Quest/Party* | 12 |
| Chunk* | 8 |
| World/Tile* | 9 |
| Auth/Crypto* | 6 |
| Inventory* | 3 |
| Other | ~106 |

Largest maxIL (complexity signal, not wire size; V3.2.0): Metrics (501), SharedQuest (371), QuestEvent (368), QuestGotoPoint (312), WireToolActions (254), PartyData (243), DamageEntity (235 — grew from 176 in V3.1.0), RangeCheckDamageEntity (216), GameEventRequest (211), TurretSpawn (207), Audio (206), DynamicMesh (192), …

Full name list: `il/dedi-complete-v3.3.0/DEDI_COMPLETE_auto.md` §3 (the
`il/netpackages-v3.3.0/META.md` table carries the per-package channel/compress
flags).

---

## 5. Join sequence (server responsibilities)

```mermaid
stateDiagram-v2
  [*] --> AcceptLiteNet
  AcceptLiteNet --> SendChallenge
  SendChallenge --> WaitEcho
  WaitEcho --> SendPackageIds
  SendPackageIds --> WaitLogin
  WaitLogin --> Auth: PlayerLogin
  Auth --> Answer: PlayerLoginAnswer allowed
  Auth --> Deny: PlayerDenied
  Answer --> AssignId: PlayerId / spawn data
  AssignId --> WaitSpawnReq
  WaitSpawnReq --> Spawn: RequestToSpawnPlayer
  Spawn --> InWorld: PlayerSpawnedInWorld + chunks
  InWorld --> InWorld: entity + chunk stream
```

Client stages (loadgen enum):  
`UdpOpen → LiteNetConnected → ChallengeReceived → ChallengeReplied → PackageIdsReceived → LoginSent → LoginAnswered → PlayerIdReceived → SpawnedInWorld → Joined`.

### Login body (PlayerLogin)

```text
playerName:string
platformUser + token   // PlatformUserIdentifier stream
crossplatform user + token
versionLong:string     // e.g. "V 3.0.1"
compVersionLong:string
discordUserId:u64
```

Platform user stream (loadgen): `0` if null; else `1,1,platform:string,id:string`.

### RequestToSpawnPlayer

```text
chunkViewDim:i16
PlayerProfile v5:
  version:i32 = 5
  archetype:string
  isMale:bool
  race:string
  variant:u8
  hair, hairColor, mustache, chops, beard, eyeColor: strings
nearEntityId:i32
```

### Empty bodies

| Package | Body |
|---|---|
| AuthConfirmation | empty (id only) |
| RequestToEnterGame | empty |

### Post-login: `RequestToEnterGame` server sequence (IL=248)

Client sends empty `NetPackageRequestToEnterGame` after accepting
`PlayerLoginAnswer`. Server entry is a thin coroutine wrapper
(`GameManager.RequestToEnterGame` IL=9 -> `MoveNext` IL=**248**). Ordered work
(verified call sequence):

1. `ModEvents` `SPlayerJoinedGameData` (mod hook).
2. Yield `PlatformUserManager.ResolveUserBlockedCoroutine` for the player.
3. If platform-blocked: `NetPackagePlayerDenied` with
   `EKickReason.ManualKick` (**10**), empty custom reason; stop.
4. If `persistentPlayerCount + 1 > **100**`: `PlayerDenied` with
   `EKickReason.PersistentPlayerDataExceeded` (**31**); stop.
5. `PersistentPlayerList.NetworkCloneRelevantForPlayer`.
6. Two `NetPackageIdMapping` sends (`"blocks"`, `"items"` string keys + byte maps).
7. Yield `NetPackageLocalization.StartSendingPacketsToClient`.
8. `WorldStaticData.SendXmlsToClient` (config S2C; [mod-loading.md](../admin/mod-loading.md) section 5.6).
9. `NetPackageWorldInfo` (world name/seed/guid + relevant PPL + time bits).
10. `NetPackageChunkClusterInfo` for the primary `ChunkCluster`
    (`ProcessPackage` IL=13 -> `GameManager.ChunkClusterInfo`).
11. `NetPackageWorldSpawnPoints` (`GameManager.GetSpawnPointList`).
12. `NetPackageWorldAreas` (`World.TraderAreas`).
13. `NetPackageGameStats` (`GameStats.Instance`).

After this batch the client proceeds to `RequestToSpawnPlayer` / in-world
streaming (state machine above). Auth terminal steps that precede this request
are in [platform-auth.md](../admin/platform-auth.md) section 3 (`playerAllowed`).

**Measured order (V3.5.0 b16 live, 2026-12-21):** ids are the live map
([protocol-packages.md](../network/protocol-packages.md) §1.6.1). One client,
loopback, captured from connect to spawn and about 25 seconds of in-world
traffic:

```text
S2C 0 PackageIds -> C2S 119 PlayerLogin -> S2C 21 AuthState (x2), 20
AuthConfirmation -> C2S 20 AuthConfirmation -> S2C 21 AuthState, 120
PlayerLoginAnswer (compressed) -> C2S 136 RequestToEnterGame -> S2C 5
DiscordIdMappings, 90 IdMapping (x2), 97 Localization, 35 ConfigFile (x43),
178 WorldInfo, 43 DecoUpdate (x3), 30 ChunkClusterInfo, 181 WorldSpawnPoints,
176 WorldAreas, 87 GameStats -> S2C 185 PersistentPlayerPositions, repeating
-> C2S 147 SignDataRequest -> S2C 148 SignDataResponse (x3) -> C2S 127
POIMetadataRequest, 180 WorldInitInfoRequest -> S2C 128 POIMetadataResponse,
179 WorldInitInfo -> C2S 138 RequestToSpawnPlayer -> S2C 115 PlayerId, 186
PersistentPlayerState, 6 DiscordLobbySecret, 26 BloodmoonMusic, 140 SetBlock
(x15), 29 Chunk (channel 1, compressed), 33 ClientInfo, then the in-world
stream -> C2S 123 PlayerSpawnedInWorld -> live entity/stat traffic (1, 2, 3,
4, 5, 27, 60, 61, 70, 74, 76, 80, 84, 85, 111, 114, 116, 124, 182, 188, 189,
with 29 Chunk, 43 DecoUpdate and 140 SetBlock interleaved)
```

The full 52-id observed set, with per-id counts and directions, is in
[`netpackage-ids-v3.5.0.json`](../../workspace/outputs/wire/netpackage-ids-v3.5.0.json)
(`observed_on_wire`); the other 138 registered ids were not exercised by this
join, which is not a claim that they are absent from a V3.5.0 server.

**Measured order (V3.4.0 b10 live, 2026-11-05, history):** the same join method
with the same 190 ids as V3.5.0
([protocol-packages.md](../network/protocol-packages.md) §1.6.2):

```text
S2C 0 PackageIds -> C2S 119 PlayerLogin -> S2C 21 AuthState (x2), 20
AuthConfirmation -> C2S 20 AuthConfirmation -> S2C 21 AuthState, 120
PlayerLoginAnswer (compressed) -> C2S 136 RequestToEnterGame -> S2C 5
DiscordIdMappings, 90 IdMapping (x2), 97 Localization, 35 ConfigFile (x43),
178 WorldInfo, 43 DecoUpdate (x3), 30 ChunkClusterInfo, 181 WorldSpawnPoints,
176 WorldAreas, 87 GameStats -> S2C 185 PersistentPlayerPositions, repeating
-> C2S 147 SignDataRequest -> S2C 148 SignDataResponse (x3) -> C2S 127
POIMetadataRequest, 180 WorldInitInfoRequest -> S2C 128 POIMetadataResponse,
179 WorldInitInfo -> C2S 138 RequestToSpawnPlayer -> S2C 115 PlayerId, 186
PersistentPlayerState, 6 DiscordLobbySecret, 26 BloodmoonMusic, 29 Chunk
(channel 1, compressed), then the in-world stream -> C2S 123
PlayerSpawnedInWorld -> live entity/stat traffic (1, 2, 3, 4, 5, 27, 33, 60,
61, 64, 74, 76, 80, 84, 85, 111, 114, 124, 182, 188, 189, with 29 Chunk and
43 DecoUpdate interleaved)
```

The full 50-id observed set for that capture, with per-id counts and
directions, is in
[`netpackage-ids-v3.4.0.json`](../../workspace/outputs/wire/netpackage-ids-v3.4.0.json).

**Measured order (b18 live, 2026-11-05, history):** the same join method against
b18, with the b18 ids from
[protocol-packages.md](../network/protocol-packages.md) §1.6.3:

```text
S2C 0 PackageIds -> C2S 117 PlayerLogin -> S2C 21 AuthState (x3), 20
AuthConfirmation -> C2S 20 AuthConfirmation -> S2C 118 PlayerLoginAnswer ->
C2S 134 RequestToEnterGame -> S2C 5 DiscordIdMappings, 88 IdMapping (x2),
95 Localization, 35 ConfigFile (x43), 176 WorldInfo, 43 DecoUpdate (x3),
30 ChunkClusterInfo, 179 WorldSpawnPoints, 174 WorldAreas, 85 GameStats
-> S2C 183 PersistentPlayerPositions, repeating -> C2S 145 SignDataRequest
-> S2C 146 SignDataResponse -> C2S 125 POIMetadataRequest, 178
WorldInitInfoRequest -> S2C 126 POIMetadataResponse, 177 WorldInitInfo ->
C2S 136 RequestToSpawnPlayer -> S2C 113 PlayerId, 184 PersistentPlayerState,
6 DiscordLobbySecret, 26 BloodmoonMusic, 180 WorldTime, 186 Weather, 138
SetBlock, 29 Chunk (channel 1, compressed) -> C2S 121 PlayerSpawnedInWorld
-> live entity/stat traffic (1, 2, 3, 33, 58, 59, 74, 109, 112, 114, 122,
187, 4, 78, 82, 83, 27, 68, 72, 8, 7)
```

The full 54-id observed set for that capture is in
[`netpackage-ids-b18.json`](../../workspace/outputs/wire/netpackage-ids-b18.json).

```mermaid
flowchart TD
  PLA[PlayerLoginAnswer allowed] --> RTEG[RequestToEnterGame empty]
  RTEG --> Block{platform blocked?}
  Block -->|yes| Deny1[PlayerDenied ManualKick=10]
  Block -->|no| Cap{PPL count > 100?}
  Cap -->|yes| Deny2[PlayerDenied PersistentPlayerDataExceeded=31]
  Cap -->|no| Maps[IdMapping blocks+items]
  Maps --> Loc[Localization packets]
  Loc --> Xml[SendXmlsToClient]
  Xml --> WI[WorldInfo]
  WI --> CC[ChunkClusterInfo]
  CC --> SP[SpawnPoints]
  SP --> Areas[WorldAreas traders]
  Areas --> GS[GameStats]
  GS --> SpawnReq[RequestToSpawnPlayer]
```

### `PlayerLoginAnswer` body (server write, IL=46)

| Order | Field |
|---|---|
| 1 | base package header |
| 2 | `bAllowed` : bool |
| 3 | `data` : string (`LocalServerInfo.ToString()` when allowed) |
| 4 | `platformLobbyId` : `PlatformLobbyId.Write` |
| 5 | platform user : `PlatformUserIdentifier.ToStream` + ticket string |
| 6 | crossplatform user : same |

On the client, `ProcessPackage` calls `ConnectionManager.PlayerAllowed(...)` when
`bAllowed`, else `PlayerDenied(data)`.

### Post-spawn request: `RequestToSpawnPlayer` (server, IL=496)

Client sends after the enter-game batch. Package process is a thin forwarder to
`GameManager.RequestToSpawnPlayer(cInfo, chunkViewDim, playerProfile, nearEntityId)`.

**Wire (C2S):**

| Order | Field |
|---|---|
| 1 | base header |
| 2 | `chunkViewDim` : i16 |
| 3 | `PlayerProfile.Write` (v5 layout, see above) |
| 4 | `nearEntityId` : i32 |

**Server work (verified):**

1. Clamp `chunkViewDim` to `[max(4, pref190), min(12, pref190)]` where pref190 is
   `GamePrefs.GetInt(190)` itself clamped to 4..12, then clamp the client value into that range.
2. `PlayerDataFile.Load` under `getPersistentPlayerID` / `CombinedString`; clear
   `lastSpawnPosition` to `Undef`.
3. Entity id: reuse `PlayerDataFile.id` if loaded and not `-1` and free; else
   allocate `EntityFactory.nextEntityID` (and reallocate if that id is already live).
4. Spawn position selection (first success wins):
   - If `GameStats` bool **25** (`IsSpawnNearOtherPlayer`): for each player with
     `TeamNumber == 0`, try `FindRandomSpawnPointNearPlayer(..., radius 15, ...)`.
     The IL's `teamNumber` local is written exactly once with **0**, so the scan
     matches unteamed players only (the joining team is not restored here;
     `NetPackagePlayerId.Setup` also passes team **0**).
   - Else if `nearEntityId != -1` and spawn-near-friend mode != 0:
     up to 15 tries of `GetRandomSpawnPositionMinMaxToPosition` (min **40**, max **150**,
     land-claim aware); mode **2** (`AllowSpawnNearFriend.InForest`) keeps the
     candidate only when the biome is `BiomeType` **2..3 = Forest / PineForest**
     (other biomes rejected).
   - Else if still undef: `SpawnPointList.GetRandomSpawnPosition`.
5. Build `EntityCreationData` (class from profile, id, team, pos/rot); copy saved
   `entityData` stream when `bLoaded`.
6. `EntityFactory.CreateEntity` -> `EntityPlayer`; `isEntityRemote = true`.
7. `Respawn(EnterMultiplayer=4)` if new file, else `Respawn(JoinMultiplayer=5)`.
8. `PlayerDataFile.ToPlayer`.
9. Persistent player: get or `CreatePlayerData` / `Update`, set `LastLogin` +
   `EntityId`, `MapPlayer`, `SavePersistentPlayerData`.
10. `ConnectionManager.SetClientEntityId` + **`NetPackagePlayerId`** to the client
    (`id`, `teamNumber` i16, `PlayerDataFile.WriteNetwork`, `chunkViewDim`).
11. `AIDirectorAirDropComponent.RefreshCrates(entityId)`.
12. `World.SpawnEntityInWorld(player)`.
13. `ChunkManager.AddChunkObserver(pos, false, chunkViewDim, entityId)` on the player.
14. `IMapChunkDatabase.TryCreateOrLoad` for the player's map DB.
15. `DispatchPlayerEvent` + broadcast `NetPackagePersistentPlayerState` (reason **0** new / **1** update).
16. `ModEvents.PlayerSpawning` (`SPlayerSpawningData`).

**Note:** `GameManager.PlayerSpawnedInWorld` is **not** called from this method.
Chunk terrain for the new observer is **not** sent inside this method either:
steady `UpdateTick` -> `SendChunksToClients` streams `NetPackageChunk` on channel 1
([world-chunks.md](../world/world-chunks.md) section 4.0).
It runs later when the client (or local controller) sends
`NetPackagePlayerSpawnedInWorld` (server validates `ValidEntityIdForSender`,
runs `PlayerSpawnedInWorld`, rebroadcasts the package).

```mermaid
flowchart TD
  Req[RequestToSpawnPlayer] --> Load[PlayerDataFile.Load]
  Load --> Id[allocate or reuse entity id]
  Id --> Pos[spawn position selection]
  Pos --> Create[CreateEntity EntityPlayer remote]
  Create --> Respawn[Respawn Enter/Join Multiplayer]
  Respawn --> ToP[PlayerDataFile.ToPlayer]
  ToP --> PPL[PersistentPlayerList map/save]
  PPL --> Pid[NetPackagePlayerId]
  Pid --> World[SpawnEntityInWorld]
  World --> Obs[AddChunkObserver + map DB]
  Obs --> Hook[ModEvents.PlayerSpawning]
  Hook --> Later[later: PlayerSpawnedInWorld package]
```

### `NetPackagePlayerId` body (S2C write, IL=21)

| Order | Field |
|---|---|
| 1 | base header |
| 2 | `id` : i32 |
| 3 | `teamNumber` : i16 |
| 4 | `PlayerDataFile.WriteNetwork` |
| 5 | `chunkViewDim` : i32 |

Client `ProcessPackage` -> `GameManager.PlayerId(...)`.

### `NetPackagePlayerSpawnedInWorld` body (IL=16)

| Order | Field |
|---|---|
| 1 | base header |
| 2 | `respawnReason` : i32 (`RespawnType`) |
| 3 | `position` : `Vector3i` via `StreamUtils.Write` |
| 4 | `entityId` : i32 |

`RespawnType`: 0 NewGame, 1 LoadedGame, 2 Died, 3 Teleport, 4 EnterMultiplayer,
5 JoinMultiplayer, 6 Unknown.

Server `PlayerSpawnedInWorld` (IL=127): require live `EntityPlayer`; on
`Died`+remote call `SetAlive`; join/enter multiplayer may
`DisplayGameMessage`; `PlayerInteractions.PlayerSpawnedInMultiplayerServer`;
on server for join/enter/new/loaded paths refresh vehicle/drone waypoints and
`SpawnFollowingDronesForPLayer`; fire `ModEvents.PlayerSpawnedInWorld`;
`OnClientSpawned` action; log.

---

## 6. Entity motion packages (golden sizes)

**Visual layouts (RFC + Mermaid):** [protocol-frames.md §7-§12](../network/protocol-frames.md#7-entityposandrot-body-buseq--30-bytes).

### 6.1 NetPackageEntityPosAndRot (!bUseQRotation)

| Field | Type |
|---|---|
| entityId | i32 |
| x,y,z | f32 ×3 |
| bUseQRotation | bool = false |
| rotX,Y,Z | f32 ×3 |
| onGround | bool |

**Body size = 30** bytes.

### 6.2 NetPackageEntityRelPosAndRot (!bUseQ)

Inherits targeted + rotation branch:

| Field | Type | Notes |
|---|---|---|
| entityId | i32 | |
| bUseQRotation | bool false | if true: 4×f32 quat instead of rot i16 |
| rotX,Y,Z | i16 ×3 | packed: deg/360×256 clamped 0..255 |
| dx,dy,dz | i16 ×3 | relative position |
| onGround | bool | |
| updateSteps | i16 | |

**Body size = 20**; contentLen with pkgId = **22**.  
When bUseQ=true, body = **30**.

Stock selection thresholds (server outbound): [network.md](../network/network.md) §2.

### 6.3 NetPackageEntityAliveFlags

| Field | Type |
|---|---|
| entityId | i32 |
| flags | u16 |

**Body size = 6.**

Flag bits (literals from live DLL, loadgen):

| Bit | Name |
|---:|---|
| 1 | ApproachingEnemy |
| 2 | ApproachingPlayer |
| 4 | AimingGun |
| 8 | Spawned |
| 16 | Jumping |
| 32 | BreakingBlocks |
| 64 | IsAlert |
| 128 | FlashlightOn |
| 256 | GodMode |
| 512 | Crouching |

### 6.4 NetPackageEntityLookAt

```text
entityId:i32
lookX,Y,Z:i32   // floats cast to int on write
```

### 6.5 NetPackageDamageEntity (write order)

Used for suicide / drown / external kill bots. Order from IL (V3.2.0 b9,
`write` IL=144; the V3.1.0 layout wrote ten separate booleans and a
`bIsDamageTransfer` field that no longer exists):

```text
entityId:i32
flags:u32          // packed bitfield, see below (V3.2.0 new; replaces 10 bools)
damageSource:u8      // 0 External, 1 Internal
damageType:u8        // 3 Bashing, 16 Suffocation, 26 Suicide, …
strength:u16
hitDirection:u8
hitBodyPart:i16
movementState:u8
attackerEntityId:i32
dirV: 3×f32
blockPos: 3×i32
hitTransformName:string
hitTransformPosition: 3×f32
uvHit: 2×f32
KillXPScale:f32    // V3.2.0 new (DamageSource.KillXPScale)
damageMultiplier:f32
random:f32
bonusDamageType:u8
StunType:u8
StunDuration:f32
ArmorSlot:u8
ArmorSlotGroup:u8
ArmorDamage:u16
attackingItem present:bool (+ item if true)
```

`flags` bit assignments (from `Setup` IL, inline `or` constants; also exposed
as `cFlags*` static fields used by `read`):

| Bit | Mask | Meaning (source field) |
|---|---|---|
| 0 | 0x001 | canHitSpecialBodyParts (`DamageSource.canHitSpecialBodyParts`) |
| 1 | 0x002 | CrippleLegs (`DamageResponse.CrippleLegs`) |
| 2 | 0x004 | Critical (`DamageResponse.Critical`) |
| 3 | 0x008 | Dismember (`DamageResponse.Dismember`) |
| 4 | 0x010 | Fatal (`DamageResponse.Fatal`) |
| 5 | 0x020 | FromBuff (`DamageSource.BuffClass != null`) |
| 6 | 0x040 | IgnoreConsecutiveDamages (`DamageSource.IsIgnoreConsecutiveDamages()`) |
| 7 | 0x080 | IgnorePartyShare (`DamageSource.bIgnorePartyShare`) |
| 8 | 0x100 | PainHit (`DamageResponse.PainHit`) |
| 9 | 0x200 | TurnIntoCrawler (`DamageResponse.TurnIntoCrawler`) |
| 10 | 0x400 | TrapKillXP (`DamageSource.bTrapKillXP`, V3.2.0 new) |

V3.1.0 wire compat: the old layout interleaved `bFatal`/`bCritical` after
`movementState` and wrote `bIgnoreConsecutiveDamages`, `bIsDamageTransfer`,
`bDismember`, `bCrippleLegs`, `bTurnIntoCrawler`, `bPainHit`, `bFromBuff`,
`bIgnorePartyShare` as individual bools near the tail, with `attackerEntityId`
after `bCritical` and `damageMultiplier` before `random`. The 3.2.0 build packs
all but `bIsDamageTransfer` into `flags`, moves `attackerEntityId` up, and adds
`KillXPScale` (f32) before `damageMultiplier`. This is a **wire-breaking
change**: a V3.1.0 peer cannot parse a V3.2.0 `DamageEntity` body.


### 6.6 NetPackageExplosionInitiate (dynamite)

worldPos 3xf32, blockPos Vector3i, rotation quat, nested `ExplosionData.ToByteArray` (u16 len + bytes), entityId, delay, removeBlock flag, optional ItemValue.
Full layout: [protocol-packages.md](../network/protocol-packages.md) sections 6.14-6.15.

---

## 7. Server send API shapes (managed)

`ConnectionManager.SendPackage` (overload):

```text
SendPackage(NetPackage, bool, int, int, int, Vector3?, int, bool)
SendPackage(List<NetPackage>, ...)  // batch
```

`ClientInfo.SendPackage`, `FlushClientSendQueues`, `ProcessPackages(INetConnection, NetPackageDirection, ClientInfo)`.

`NetPackageManager.ParsePackage(PooledBinaryReader, ClientInfo)`, `GetPackage<T>()` pooling, `IdMappingsReceived(string[])`.

Replication path: [network.md](../network/network.md) §4b (per-player rebuild vs broadcast).

---

## 8. Compression / encryption

| Flag | Bot path | Full server |
|---|---|---|
| compressed | 0 | Set per-package: **8 packages** force `get_Compress = 1` (bulk terrain/map/config), see [protocol-packages.md](../network/protocol-packages.md) §1.2 |
| encrypted | 0 | Public-key handshake decoded: [protocol-packages.md](../network/protocol-packages.md) §2 |

Clone M1: uncompressed, unencrypted only. The join handshake packets are
uncompressed, but chunk/map/config packages are LZ-compressed even on the bot
path (they set `get_Compress` themselves). The encryption handshake
(`EncryptionRequest -> EncryptionPublicKey -> EncryptionSharedKey ->
KeyExchangeComplete`) is now mapped; the cipher/KDF primitives remain native
(residual).

**Live-observed pre-auth order (2026-08-11 in-session capture, bot):**
`PackageIds` → client `PlayerLogin` → `AuthState` `authstate_nativeplatform`
→ `AuthState` `authstate_encryption` → `AuthConfirmation` (empty body) →
`AuthState` `authstate_authenticated` → traffic switches to encrypted
(channel framing `enc=1`), then `PlayerLoginAnswer` + the chunk/map stream.
The `AuthState.stateKey` values are stage strings; all three observed values
match the documented agreement flow. `DiscordIdMappings` arrives right after
`PlayerLoginAnswer` (body 5 bytes = `entityId:u32` + `remove:bool` shape when
`entityId > 0`).

**V3.5.0 b16 (current, live join 2026-12-21 and IL-derived):** the PackageIds
triple is `1 3.50.16`
(`il/full-v3.5.0/_global/Constants.il.txt:13-22`, written by
`VersionInformation.Write` at `il/full-v3.5.0/_global/VersionInformation.il.txt:560-578`);
the GSI/server-browser `ServerVersion` (key 9) is `V.3.50.16` from
`Constants.cVersionInformation.SerializableString`
(`il/full-v3.5.0/_global/GameServerInfo.il.txt:1809-1813`); the login sends
`V 3.5.0` for both `version` and `compVersion` from
`Constants.cVersionInformation.LongStringNoBuild`
(`il/full-v3.5.0/_global/ConnectionManager.il.txt:1955-1965`).
`VersionAuthorizer` compares that string with the client's
`compatibilityVersion` case-insensitively and kicks on mismatch
(`il/full-v3.5.0/_global/VersionAuthorizer.il.txt:17-36`), and
`NetPackagePackageIds.ProcessPackage` requires `EqualsMinor` and disconnects on
mismatch (`il/full-v3.5.0/_global/NetPackagePackageIds.il.txt:189-212`), so a
V3.4.0 peer with minor 40 is rejected by both gates. The 17-byte `0xCA`
pre-auth challenge and the **10** pre-auth packages are unchanged (§2;
[protocol-packages.md](../network/protocol-packages.md) §1.4).
`GameInfoString.SessionId = 20` was added
(`il/full-v3.5.0/_global/GameInfoString.il.txt:3`), but no reference to it
appears in the dumped IL and `BuildGameServerInfo` does not set it. The live
join measured the same stage order as V3.4.0: `PackageIds` (id 0, triple
`1 3.50.16`) -> `PlayerLogin` 119 (captured body carries `V 3.5.0` for both
`version` and `compVersion`) -> `AuthState` 21 three times (twice before
`AuthConfirmation`, once after) with `AuthConfirmation` 20 both ways ->
`PlayerLoginAnswer` 120 (compressed), with 0 encrypted envelopes and
`VersionCheck authorization successful` in the server log
([protocol-packages.md](../network/protocol-packages.md) §1.6.1).

**V3.4.0 b10 (2026-11-05, real client, EAC off):** the same stage order
(`PackageIds` -> `PlayerLogin` 119 -> `AuthState` 21 three times with
`authstate_nativeplatform`, `authstate_encryption`, `authstate_authenticated`
-> `AuthConfirmation` 20 both ways -> `PlayerLoginAnswer` 120). No
`NetPackageEncryptionRequest` (14), `EncryptionPublicKey` (15),
`EncryptionSharedKey` (16) or `KeyExchangeComplete` (17) appeared, and every
one of the 158 captured game envelopes carried `encrypted=0`. The server's
`VersionCheck authorization` passed for the `V 3.4.0` client, so the login gate
is unchanged in form.

**V3.3.0 b18 (2026-11-05, real client, EAC off, history):** the same stage order
(`PackageIds` -> `PlayerLogin` 117 -> `AuthState` 21 x3 with
`authstate_nativeplatform`, `authstate_encryption`, `authstate_authenticated`
-> `AuthConfirmation` 20 both ways -> `PlayerLoginAnswer` 118). No
`NetPackageEncryptionRequest` (14), `EncryptionPublicKey` (15),
`EncryptionSharedKey` (16) or `KeyExchangeComplete` (17) appeared, and every
one of the 260 captured game envelopes carried `encrypted=0`. The bot capture
that logged `enc=1` (2026-08-11) therefore exercised a key exchange the EAC-off
stock pair did not; the stage string alone does not imply encrypted traffic.

---

## 9. Channels

Loadgen uses **channel 0** for game packages. Challenge is **outside** the envelope (raw 0xCA).

Most packages inherit **channel 0**, but exactly **5 override to channel 1**
(V3.5.0, unchanged since V3.2.0; was 6 before `NetPackagePOIAround` was
removed): `NetPackageChunk`,
`NetPackageChunkRemove`, `NetPackageMapChunks`, `NetPackageDynamicMesh`,
`NetPackageWorldFolder`. These carry the heaviest bodies and several are
compressed (`get_Compress = 1`). A clone must route both channels. Full census
and per-package channel/compress/direction/auth: [`protocol-packages.md`](../network/protocol-packages.md) §1.

---

## 10. Validation tools

```bash
# From 7dtd-loadgen (after build)
./src/LoadGen/bin/Release/net8.0/7dtd-loadgen --golden-wire
# Live join against stock or clone on 26902
make join
```

**Live-validated 2026-08-11** (stock V3.1.0 dedicated): the loadgen codec parsed
a real join end-to-end (challenge → PackageIds → auth stages → PlayerLoginAnswer
→ spawn), and the captured PackageIds bytes match the golden layouts above. The
`RECV` hex logs in a join run are the wire evidence; decode them against
§3 and §8.

**Codec-vs-corpus cross-check (2026-08-11):** the loadgen `PackageCodec`'s
`BuildPlayerLogin` (8 fields), `BuildPlayerLoginAnswer` (7 fields), and the
empty-body `BuildAuthConfirmation`/`BuildRequestToEnterGame` layouts equal the
IL-derived bodies in
[`../inventories/netpackage-bodies.md`](../inventories/netpackage-bodies.md) exactly -
the reference implementation and the RE corpus agree on the login handshake
packages.

Any Zig clone should pass the same golden sizes for PosAndRot / RelPos / AliveFlags / envelope, then accept loadgen probe.

---

## 11. RE backlog (protocol)

Status refreshed 2026-08-10 (rows re-verified against the current
[`protocol-packages.md`](../network/protocol-packages.md) sections):

| Priority | Item | Why | Status |
|---:|---|---|---|
| P0 | NetPackageChunk body | Client terrain | **Done** ([protocol-packages.md](../network/protocol-packages.md) §3.1) |
| P0 | EntitySpawn / SpawnResponse | Visible zombies/players | **Done** (§5.1-5.2: header + entityClass-switched middle incl. shared-count trap + tail) |
| P0 | WorldInfo / WorldTime / WorldInit* | Client world ready | WorldInfo/WorldTime **done**; WorldInitInfo **done** (§4.3 + WorldFolder §6.22) |
| P1 | SetBlock / SetBlockResponse | Building | **Done** (§6) |
| P1 | PlayerInventory / HoldingItem | Play loop | **Done** (§5.3-5.4) |
| P1 | ChunkRemove* | Unload | **Done** (§3.2) |
| P2 | Encryption handshake | Public servers | **Done** (§2); cipher/KDF native (residual) |
| P2 | TileEntity / vehicles | Features | **Done** (§6.12, §6.21) |
| P3 | Quest/Party/Twitch | Completeness | Quest/Party **done** (§6.17-6.18); Twitch server slice in twitch-integration.md |
| residual | EAC | Out of scope | Residual |
| residual | LiteNet event dispatch | Closed 2026-08-10 ([network.md](../network/network.md) §4.0) | Closed |

---

## Related docs

| Doc | Role |
|---|---|
| **[protocol-frames.md](../network/protocol-frames.md)** | **Visual frame catalog (RFC + Mermaid)** |
| **[protocol-packages.md](../network/protocol-packages.md)** | **Per-package body catalog + metadata census + encryption handshake** |
| [re-methodology.md](../meta/re-methodology.md) | How the bodies were derived from IL |
| [ZIG_CLONE.md](../../../zdtd-server/docs/ZIG_CLONE.md) | Clone architecture |
| [network.md](../network/network.md) | Interest + scale |
| [closed-gaps.md](../entities/closed-gaps.md) | Package band thresholds |
| [engine-limitations.md](../meta/engine-limitations.md) | Net ceilings |
| [../inventories/netpackages.md](../inventories/netpackages.md) | All type names |
| DEDI_COMPLETE auto §3 | Full package name list |
| loadgen PackageCodec | Golden implementations |

## Changelog

- **2026-12-21:** V3.5.0 b16 retarget. PackageIds triple `1 3.50.16`, GSI `V.3.50.16`, login long strings `V 3.5.0`, VersionAuthorizer rejects minor 40; 17-byte `0xCA` challenge and 10 pre-auth packages unchanged; `GameInfoString.SessionId` (= 20) added but not set by `BuildGameServerInfo`. Registered id map **measured** from a live V3.5.0 b16 join: 190 ids, identical names and order to V3.4.0, 52 ids observed on the wire; client auto-updated to V3.5.0 b16 (build `27246757`, DLL sha256 `fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f`, 12038144 bytes). V3.4.0 live join order kept as history.
- **2026-11-05:** V3.4.0 b10 retarget. Live V3.4.0 PackageIds head measured: triple `1 3.40.10`, map count **190**; join order re-recorded with the shifted ids (PlayerLogin 119, RequestToEnterGame 136, SignDataRequest 147, RequestToSpawnPlayer 138, PlayerId 115, PersistentPlayerState 186). b18 head and join order kept as history. Channel-1 set unchanged.
- **2026-08-28:** V3.2.0 pin: version display V 3.2.0; §6.5 NetPackageDamageEntity rewritten (packed flags table + KillXPScale; V3.1.0 bool layout retained as compat note).
- **2026-08-11:** Join IL re-verified: RequestToEnterGame IL=9 + <RequestToEnterGame>d__195.MoveNext IL=248, ChunkClusterInfo.ProcessPackage IL=13, NetPackagePlayerLoginAnswer.write IL=46,  IL=22, NetPackagePlayerSpawnedInWorld.write IL=16, PlayerSpawnedInWorld IL=127 (exact). (re-verified on b18; b10 was 21)
- **2026-08-10:** RE-backlog table refreshed: TileEntity/vehicles + Quest/Party
  rows closed (were "Open", covered by §6.12/§6.21/§6.17-6.18).
- **2026-08-08:** Live wire verification: booted the native Linux dedicated server (V3.1.0) and ran the `7dtd-loadgen` client (built from these wire docs) through a full join against both the modded and the stock server (`challengesOk=1`, `logins=1`, `joined entity=102`); the golden layouts match observed traffic end-to-end. Server bound TCP+UDP 26900/26902.
- **2026-08-08:** NetPackageDamageEntity wire: added bIgnorePartyShare:bool (between bFromBuff and ArmorSlot).
- **2026-07-28:** `RequestToSpawnPlayer` server path, `PlayerId`/`PlayerSpawnedInWorld` bodies, RespawnType.

- **2026-07-28:** `RequestToEnterGame` package sequence, deny reasons 10/31, `PlayerLoginAnswer` write fields.

- **2026-07-23:** §11 backlog status updated after the protocol-packages.md body pass.
- **2026-07-20:** Link visual protocol-frames catalog (RFC bars + Mermaid block-beta).
- **2026-07-20:** Initial protocol narrative from loadgen golden wire + dedi-complete census.
