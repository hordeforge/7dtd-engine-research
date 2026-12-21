# Wire package body catalog (V3.5.0 pin; IL-derived)

**Owns:** per-`NetPackage` wire metadata (channel/compress/direction/auth) and
hand-annotated `read`/`write` byte layouts beyond the join-critical set in
[`protocol.md`](../network/protocol.md).
**Hub:** [`INDEX.md`](../INDEX.md).  
**Pin:** dedicated V **3.5.0 (b16)**; census refreshed against
`il/netpackages-v3.5.0/`, and the id map is **measured** from a live V3.5.0
join (§1.6.1). The Steam client on this host auto-updated to V3.5.0 b16 (build
`27246757`) and joined the V3.5.0 dedicated server on 2026-12-21; the id-0
payload carried the same 190 ids in the same order as V3.4.0 (§1.5.0, §1.6.1).
The earlier `il/netpackages-v3.4.0/` set stays as the previous build.
**Not:** framing/join/challenge (that is [`protocol.md`](../network/protocol.md)); visual
frames ([`protocol-frames.md`](../network/protocol-frames.md)).
**Evidence:** dumped from the live `Assembly-CSharp.dll` with
[`../tools/`](../../tools) (`DumpNetPackages`, `NetProtocolCensus`, `DumpType`);
raw output under `il/` (git-ignored). Every field below traces to a
specific `BinaryWriter::Write`/`BinaryReader::Read` in the method body.
**Method:** [`re-methodology.md`](../meta/re-methodology.md) §4-5.

All widths little-endian. `string` = .NET 7-bit length prefix + UTF-8. `bool` =
1 byte. Length-prefixed `byte[]` = `Int32` length then bytes (`Read(buf,0,len)`).

---

## 1. Protocol-wide metadata census

Full table: `il/netpackages-v3.5.0/META.md` (194 packages). Regenerate with
`mono bin/NetProtocolCensus.exe "$ASM" ../il/netpackages-v3.5.0/META.md`.

**Per-package wire bodies:** this doc hand-annotates the load-bearing packages; the
**complete** ordered `write()` field sequence for every package (184 packages
with an extractable body, regenerated from the V3.5.0 assembly) is auto-extracted in
[`../inventories/netpackage-bodies.md`](../inventories/netpackage-bodies.md)
(`tools/src/WireBodies`).

### 1.1 Channels (correction to the "channel 0 only" assumption)

Most packages inherit the base **channel 0**. Exactly **5 override to
channel 1** (the bulk / terrain / map band; was 6 before `NetPackagePOIAround`
was removed in V3.2.0 — its replacements `POIMetadataRequest/Response` are
channel 0):

| Channel-1 package | Role |
|---|---|
| `NetPackageChunk` | full chunk terrain push |
| `NetPackageChunkRemove` | chunk unload |
| `NetPackageMapChunks` | compressed map (minimap) tiles |
| `NetPackageDynamicMesh` | dynamic mesh (destroyed-block geometry) |
| `NetPackageWorldFolder` | world-folder file transfer |

**`NetPackageWorldFolder.prepareWorldFolderData` (IL=3 async stub;
`<prepareWorldFolderData>d__31::MoveNext` IL=387) is the server-side
sender.** After a `WaitForSeconds` on `GamePrefs` 189 it logs `Preparing
World chunks for clients` and streams the world folder through a
`MemoryStream` + `DeflateOutputStream` (compression level 3): the file list
comes from `GameUtils.GetWorldFilesToTransmitToClient` (the `_processed` /
`GenerationInfo` / `Version.txt` / `checksums.txt` / `.bak` filter), each
entry is written as `"/name"` + `length:i64` then copied in 4096-byte
buffers, frame-budgeted by `get_MaxTimePerFrame`; `dtm.raw` is special-cased
through the `writeDtmDelta` coroutine (delta-compressed heightmap). After
the copy the zip is flushed and the compressed payload is split into
**65536-byte (64 KiB) parts** (`totalParts = length / 65536`, with the
remainder as the final shorter part), each shipped as a
`NetPackageWorldFolder(seqNr, totalParts, part)` - the wire body the client
reassembles in order.

**`NetPackageWorldInfo.PrepareWorldHashes` (IL=83)** is the companion
validation blob: from `ChunkProviderGenerateWorldFromRaw.worldFileCrcs`
(null when the provider is not the raw generator, making `worldDataSize` 0
and the list empty) it filters the CRC keys through the same
`GetWorldFilesToTransmitToClient` and serializes
`count:i32` + per file `name:string` + `crc:u32` into the static
`worldHashesData` byte array the `WorldInfo` package ships, so the client
can verify its local world files match the server's.

**The world-folder receive side (client):** `sendPacketsToClient(cInfo)`
(IL=6, coroutine `<sendPacketsToClient>d__33` MoveNext IL=84) waits for the
static `CompressedWorldDataChunks` list, logs `Starting to send world to
{cInfo}...`, and per 64 KiB chunk ships
`NetPackageWorldFolder.Setup(chunk, i, count)` through
`ClientInfo.SendPackage`, pacing with `WaitForSeconds(PACKET_SEND_DELAY)`,
then logs `Sending world to {cInfo} done`.
`TestWorldValid(locationPath, hashes, callback)` (IL=12, `<TestWorldValid>d__17`
MoveNext IL=129) verifies the client's local world against the
`PrepareWorldHashes` blob: per `(file, crc)` entry a missing file logs
`World file {0} does not exist` and fails, else `IOUtils.CalcCrcCoroutine`
(15 ms budget, 8192-byte buffer) checks the crc against the expected value,
and the callback gets `true` only when every entry matches.
`uncompressWorld()` (IL=3, `<uncompressWorld>d__19` MoveNext IL=321) unpacks
the received blob into `{save}/World`: it rewinds `ReceiveStream` through a
`DeflateInputStream`, reads `fileCount:i32`, then per file the name
(`string`) and size (`i64`); a name with a leading dot or a path separator
is rejected (`Received world files contains file with parent path specifier
or path separator: {name}`) and drained, `dtm*.raw` files are delta-decoded
through the `readDtmDelta` coroutine (IL=15, `<readDtmDelta>d__20` MoveNext
IL=165: `w = h = sqrt(fileSize / 2)`, ushort-per-pixel rows with a running
delta sum, `Current out of range:` logged outside 0..65535, frame-budgeted
by `get_MaxTimePerFrame`), and every other file is stream-copied in
4096-byte pooled chunks; finally it writes an empty `{worldFolder}/completed`
marker and sets `WorldReceivedAndUncompressed = true`.

**`NetPackageLocalization`** (the patched-localization download, join-phase
twin of the world folder): `prepareDataPackets(patchedData)` (IL=107) sets
`PACKET_SEND_DELAY = WaitForSeconds(131072 / (pref 189 * 1024))` when the
bandwidth pref is positive, logs `Preparing Localization chunks for clients`,
splits the blob into **128 KiB** chunks (log `Localization size: {0} B, chunk
count: {1}`) into the static `dataChunks`, and caches `cachedDataSize`;
`Setup(data, seqNr, totalParts)` (IL=11) stores the three body fields; the
`sendPacketsToClient(cInfo)` coroutine (`<sendPacketsToClient>d__21` MoveNext
IL=84) is the Localization twin of the WorldFolder sender (same wait, per-
chunk `Setup` + `SendPackage`, `PACKET_SEND_DELAY` pacing, `Sending
Localization to {cInfo} done`).

**`NetPackageDynamicClientArrive`** (client-side dynamic-mesh region list,
one of the 8 `get_Compress = 1` bodies): `BuildData()` (IL=34) walks
`DynamicMeshManager.Instance.ItemsDictionary` values, mapping each
`DynamicMeshItem` through `FromPool` (IL=10) into
`RegionItemData(worldPosition.x, worldPosition.z, item.UpdateTime)` appended
to `Items`, logging `Client package items: {count}`.

`protocol.md` previously said game packages use channel 0 and treated other
channels as "later". Channel 1 is the real second band and it carries the
heaviest bodies. A clone must bind/route both channels.

### 1.2 Compressed packages

**8 packages set `get_Compress = 1`** (payload deflate-compressed regardless of
the envelope bot path): `NetPackageChunk`, `NetPackageMapChunks`,
`NetPackageDynamicMesh`, `NetPackagePOIMetadataResponse`, `NetPackageConfigFile`,
`NetPackageDynamicClientArrive`, `NetPackageIdMapping`,
`NetPackageSignDataResponse`. So bulk terrain/map/config is compressed on the
wire even though the join handshake packets are not. This nuances
[`protocol.md`](../network/protocol.md) §8 ("bots use uncompressed path"): true for the
join set, false for these bulk packages. The set is unchanged at V3.5.0.

### 1.3 Direction tally

`NetPackageDirection`: `0 = Both`, `1 = ToServer`, `2 = ToClient`.
Of 194 packages: **66 ToClient, 32 ToServer, 7 Both (explicit), 89 inherit**
(base default = Both). The two V3.4.0 additions are one `ToServer` and one
`ToClient`, and both inherit channel 0, compression off, reliable delivery and
post-auth gating, so the V3.3.0 b18 tally of 192 with 65/31/7/89 moves by one
in each direction. The V3.2.0 set was 195 with 68/34/7/86: the six removed
packages were three ToClient + three ToServer pairs, and the three added ones
inherit `Both`. The V3.5.0 tally is unchanged: 66/32/7/89 of 194.

### 1.4 Pre-auth surface (`AllowedBeforeAuth = 1`)

Exactly **10 packages** may cross the wire before authentication, unchanged at
V3.5.0. This is the complete attack/handshake surface a server must accept
pre-auth:

`NetPackagePackageIds`, `NetPackagePlayerLogin`, `NetPackagePlayerDenied`,
`NetPackageAuthConfirmation`, `NetPackageAuthState`, `NetPackageEAC`,
`NetPackageEncryptionRequest`, `NetPackageEncryptionPublicKey`,
`NetPackageEncryptionSharedKey`, `NetPackageKeyExchangeComplete`. All ten
classes and their `AllowedBeforeAuth` overrides are unchanged from V3.4.0.

---

## 1.5 Per-build wire deltas

Three transitions are recorded. §1.5.0 is the current one, V3.4.0 (b10) to
V3.5.0 (b16). §1.5.0.1 keeps the V3.3.0 (b18) to V3.4.0 (b10) delta, and
§1.5.1 to §1.5.8 record the earlier b10 to b18 transition as history.

### 1.5.0 V3.4.0 (b10) -> V3.5.0 (b16) wire delta

The registry did not move. Top-level `NetPackage*` types are **194** in both
builds (`il/netpackages-v3.4.0/INDEX.md:2`, `il/netpackages-v3.5.0/INDEX.md:2`)
and the registered count is **190** in both (194 - 8 + 4, §1.6.1).
`NetPackageManager` fills `knownPackageTypes` with every concrete `NetPackage`
subclass through
`ReflectionHelpers.FindTypesImplementingBase(..., false)`
(`il/full-v3.5.0/_global/NetPackageManager.il.txt:5-20`), keys by `type.Name`
(`il/full-v3.5.0/_global/NetPackageManager___c.il.txt:15-20`), pins
`NetPackagePackageIds` at id 0 and numbers the dictionary enumeration from 1
(`il/full-v3.5.0/_global/NetPackageManager.il.txt:62-109`); the manager and
callback files are byte-identical to V3.4.0. Metadata order is unchanged: the
type dump lists 244 matching `NetPackage` / `Audio.NetPackageAudio` entries in
identical order in both builds. A reflection probe over each DLL returns 190
ids; the V3.4.0 probe output equals the measured V3.4.0 table exactly, and the
V3.5.0 probe output is byte-identical to the V3.4.0 probe output (both sha256
`aa6d8e54deac3da0824433c77aab4c58c0119665e6590bcabc29115b82a02b22`). The live
V3.5.0 join measured the same **190** ids in the same order (§1.6.1), so the
inference is confirmed by the wire table on this build; the V3.4.0 history in
§1.6.2 is identical.

The parity snapshots hold 191 package keys in each build, with an identical key
set and zero keys added or removed; exactly one package changed its wire
surface, `NetPackageAddRemoveBuff`
([`v3.4.0-to-v3.5.0-20261221.md`](../../workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md) §7).

| Change | ids | wire metadata |
|---|---|---|
| `NetPackageAddRemoveBuff` gained trailing `instigatorItemName:string` | 3 | `Both`, channel 0, uncompressed, reliable, post-auth, unchanged |
| packages added | none | 0 |
| packages removed | none | 0 |
| every other body | unchanged | write/read parity identical |

#### `NetPackageAddRemoveBuff` (id 3, body changed, trailing string)

Body after the `u16` package id (V3.5.0, 7 fields):

```text
entityId : i32
buffName : string
duration : f32
adding : bool
instigatorId : i32
instigatorPos : Vector3i (StreamUtils.Write / ReadVector3i)
instigatorItemName : string   // V3.5.0, trailing
```

`read` (IL=29) ends with `ReadString()` into `instigatorItemName`
(`il/full-v3.5.0/_global/NetPackageAddRemoveBuff.il.txt:55-58`,
IL_0048-IL_004F); `write` (IL=36) writes it after `instigatorPos`
(`il/full-v3.5.0/_global/NetPackageAddRemoveBuff.il.txt:89-96`,
IL_004F-IL_0064), substituting `String.Empty` when the field is null (lines
92-96). `Setup` takes the seventh `_instigatorItemName` parameter and stores it
(lines 5, 24-26). The V3.4.0 body had six fields and stopped after
`instigatorPos` (`il/full-v3.4.0/_global/NetPackageAddRemoveBuff.il.txt:3`,
read lines 48-52, write lines 78-82).

`instigatorItemName` is the item's internal name
(`XMLData.Item.ItemData.Name`) of the item associated with the buff trigger,
not a display name and not the buff name. `ProcessPackage` (IL=82) rebuilds and
rebroadcasts the package including the field on the server
(`il/full-v3.5.0/_global/NetPackageAddRemoveBuff.il.txt:106-136`); on the local
entity, the add path converts an empty string to null and passes it to
`EntityBuffs.AddBuff(... String)` (lines 160-170), while the remove path
ignores it (lines 173-180).

`EntityBuffs.AddBuff` stores the parameter into `BuffValue.InstigatorItemName`
for a new buff and refreshes it on an existing buff
(`il/full-v3.5.0/_global/EntityBuffs.il.txt:421`, `:558`); `BuffValue` declares
the field (`il/full-v3.5.0/_global/BuffValue.il.txt:3`). On the network path
`EntityBuffs.AddBuffNetwork` passes `_instigatorItemName` into
`NetPackageAddRemoveBuff.Setup`
(`il/full-v3.5.0/_global/EntityBuffs.il.txt:589-600`) and
`RemoveBuffNetwork` passes `ldnull`
(`il/full-v3.5.0/_global/EntityBuffs.il.txt:684-695`). The only non-null source
call sites in the dump are the two `MinEventActionAddBuff.Execute` branches,
which read `_params.ItemValue`
(`il/full-v3.5.0/_global/MinEventActionAddBuff.il.txt:32`) and pass
`itemValue.ItemClass.ItemData.Name` (`:197-198`, `:222-223`); all other
`EntityBuffs.AddBuff` call sites pass `ldnull`. That is the observed source
set, not a claim that every buff can carry an item name. `EntityPlayer.Kill`
falls back to `BuffValue.InstigatorItemName` for
`PlayerDeathEventData.CauseOfDeathItemId` when the damage source has no item
class (`il/full-v3.5.0/_global/EntityPlayer.il.txt:3102-3125`). The string is
not written by `BuffValue.Write`
(`il/full-v3.5.0/_global/BuffValue.il.txt:350-379`), so it is not part of the
`NetPackageEntityStatsBuff` buff blob; only this package carries it.

Compatibility. The trailing string is a wire-layout break.
`NetConnectionSimple` reads packages sequentially from one stream, records the
declared content length, parses the package, then requires consumed size to
equal that length; a mismatch throws `InvalidDataException` and the catch
disconnects the peer
(`il/full-v3.5.0/_global/NetConnectionSimple.il.txt:673-721`, `:833-863`). A
V3.5.0 reader handed a V3.4.0 body has no final string, so `ReadString`
consumes following stream bytes or hits end of stream; a V3.4.0 reader handed a
V3.5.0 body stops after six fields and leaves the string bytes unconsumed. Both
fail the length check and disconnect. Cross-build peers are already rejected
before that: `NetPackagePackageIds` writes `Constants.cVersionInformation` as
its compat version
(`il/full-v3.5.0/_global/NetPackagePackageIds.il.txt:129-131`), the client
requires `EqualsMinor` and disconnects on mismatch
(`il/full-v3.5.0/_global/NetPackagePackageIds.il.txt:189-212`), and
`VersionAuthorizer` compares `LongStringNoBuild` with the client's
`compatibilityVersion` case-insensitively and kicks on mismatch
(`il/full-v3.5.0/_global/VersionAuthorizer.il.txt:17-36`). A V3.4.0 peer cannot
join a V3.5.0 server; a mixed pair that bypassed auth would desynchronize on
the first `NetPackageAddRemoveBuff`.

No stock middleware or rewrite layer exists for this package. A proxy that
rewrites buff packets must preserve both the declared content length and the
new trailing `instigatorItemName` string; forwarding a V3.4.0 six-field body
to a V3.5.0 reader (or the reverse) fails the same
`NetConnectionSimple` length check even when the version gate is bypassed.
The server has no field-level negotiation for `instigatorItemName`.

### 1.5.0.1 V3.3.0 (b18) -> V3.4.0 (b10) wire delta (history)

The V3.4.0 registry holds **190** ids (0..189), measured from a live join
(§1.6.2). Two packages were added, none removed, and no package's `read` or
`write` byte layout changed: the parity tool reports `added (2)`,
`removed (0)`, `changed wire (0)`
([`b18-to-v3.4.0-20261105.md`](../../workspace/outputs/diffs/b18-to-v3.4.0-20261105.md) §7).
Two shared bodies change outside that comparison without changing the bytes on
the wire. `NetPackageSetBlock::ProcessPackage` (IL=34) no longer runs the
`DynamicMeshManager.CONTENT_ENABLED` loop that called
`DynamicMeshManager.ChunkChanged` per change. The `ItemValue` payload helper
calls `ResetFields()` before `Read` and `NotifyChanged()` after it, while
`ItemValue::Write` stays byte-identical.

| Change | ids | wire metadata |
|---|---|---|
| `NetPackageDroneRecoveryRequest` added | **45** | `ToServer` (1), channel 0, uncompressed, reliable, post-auth; body `playerId:i32`, `actionId:string` |
| `NetPackageDroneRecoveryResponse` added | **46** | `ToClient` (2), channel 0, uncompressed, reliable, post-auth; body `playerId:i32`, `droneId:i32` |
| `NetPackageDropItemsContainer` and every later package shifted | 47..189 (b18 45..187) | wire metadata and bodies unchanged |
| `NetPackageLight` moved | 185 -> **187** | nested registration, unchanged metadata |

Both new classes are non-nested, derive from `NetPackage`, and are absent from
the b18 assembly. Neither has an explicit registration call. The registry is
still filled by reflection: `NetPackageManager..cctor` calls
`ReflectionHelpers.FindTypesImplementingBase(NetPackage, callback, false)`
(`il/full-v3.4.0/_global/NetPackageManager.il.txt:5`), the callback keys each
`type.Name` (`il/full-v3.4.0/_global/NetPackageManager___c.il.txt:17`), and
`StartServer` numbers that dictionary from 1 after pinning
`NetPackagePackageIds` at 0
(`il/full-v3.4.0/_global/NetPackageManager.il.txt:76`). Their ids are read from
the id-0 payload, not inferred; the metadata order agrees, with the two classes
sitting between `NetPackageDeleteChunkData` and `NetPackageDropItemsContainer`.
Every other wire attribute is inherited from the base getters: channel 0
(`il/full-v3.4.0/_global/NetPackage.il.txt:5`), compress 0 (`:9`), reliable 1
(`:42`), allowed before auth 0 (`:21`).

Direction is enforced when packages are drained: `ProcessPackages` rejects a
package whose `get_PackageDirection()` equals the disallowed direction
(`il/full-v3.4.0/_global/ConnectionManager.il.txt:1484`), so a Request is only
processed server-side and a Response only client-side.

#### `NetPackageDroneRecoveryRequest` (id 45, added, `ToServer`)

Body after the `u16` package id: `playerId:i32`, then `actionId:string`.
`read` (IL=9) is `ReadInt32` then `ReadString`; `write` (IL=12) calls the base
`NetPackage::write` then writes the two fields
([`../inventories/netpackage-bodies.md`](../inventories/netpackage-bodies.md)).

The sender is client-side `DialogActionTrader.PerformAction` for the
`drone_commands_unstuck` dialog action: it takes
`GetPackage<NetPackageDroneRecoveryRequest>()`, calls
`Setup(player.entityId, action.ID)`, and sends it with `SendToServer`
(`il/full-v3.4.0/_global/DialogActionTrader.il.txt:78`). On the server,
`ProcessPackage` (IL=42) resolves `playerId` in `World` to an `EntityPlayer`,
calls `DroneManager.RecoverDroneForPlayer`, and answers with a Response carrying
`droneId` or `-1` (IL_0035-0056). `actionId` is read and never used, and
`ProcessPackage` never reads `Sender`, so the target `playerId` is not checked
against the sending client.

Two behaviors are readings of that IL, not live observation. The handler sends
the Response through `SendPackage(response, false, -1, -1, -1, null, 192,
false)`; with no entity selector and no position, `range=192` is inert and the
selection reduces to "every logged-in client"
(`il/full-v3.4.0/_global/ConnectionManager.il.txt:1080`), so the Response is a
broadcast, not a reply to the requester. With one captured client this cannot be
distinguished from a unicast by observation.

#### `NetPackageDroneRecoveryResponse` (id 46, added, `ToClient`)

Body after the `u16` package id: `playerId:i32`, `droneId:i32`. `read` (IL=9)
is two `ReadInt32`; `write` (IL=12) calls the base write then writes both
fields. `ProcessPackage` (IL=29) returns when `droneId == -1`; otherwise it
resolves `playerId` to an `EntityPlayer` and `droneId` to an `EntityDrone`, then
calls `EntityAlive.AddOwnedEntity(drone)` on the player
(`il/full-v3.4.0/_global/NetPackageDroneRecoveryResponse.il.txt:40`).

Neither package was ever sent as envelope traffic in the captured join (§1.6.2):
a join does not run the dialog action. Their ids and names are measured from the
id-0 payload, which is the server's authoritative list; their bodies, direction
and process paths are IL-derived only.

The subsections from §1.5.1 record the b10 to b18 transition as history. The b18
registry holds **188** ids (0..187), measured from a live join (§1.6.3);
the b10 count of 187 is inferred from metadata order and has not been captured.
Three packages added, six removed, four bodies changed. Evidence:
`il/netpackages-v3.2.0/` vs `il/netpackages-v3.3.0/`, the parity snapshots, the
live capture (§1.6.3), and the dossiers below.

### 1.5.1 `NetPackageLockTarget` (id 96, added, direction `Both`)

One package carries both the lock request and the lock response. The body is an
opaque length-prefixed payload; `LockManager` owns the layout:

```text
payloadLen : i32              // write: (i32)payload.Length, then payload bytes
payload    : payloadLen bytes // LockManager request or response, below
```

`read` (IL=17): alloc a pooled stream, `ReadInt32`, then
`StreamUtils.StreamCopy(reader.BaseStream, payload, len, null, true)`.
`write` (IL=15): `Int32 payload.Length` then `MemoryStream.WriteTo`.
`ProcessPackage` (IL=46): on the server `LockManager.ProcessRequest(payloadReader,
Sender.entityId)`, otherwise `LockManager.ProcessResponse(payloadReader)`.

Request payload (`LockManager.LockRequestLocal` IL=117, client -> server):

```text
isLock      : bool (1)
channel     : u16                 // LockChannel
targetCount : i32                 // server enforces 1..5, else logs and drops
targetCount x WorldAddress
targetCount x ILockTarget.OnLockRequestLocal(pbw, channel)   // per-target context
```

An unlock request is `isLock = false` and nothing else (`UnlockRequestLocal`
IL=38). Response payload (`LockManager.LockRequestServer` IL=297):

```text
isLock      : bool (1)
success     : bool
error       : string              // String.Empty when null
channel     : u16
targetCount : i32
targetCount x WorldAddress
targetCount x ILockTarget.OnLockResponseServer(pbw, channel) // per-target context
```

The unlock response (`UnlockResponseLocal` IL=43) is `isLock=false`, `success:
bool`, `error: string`, `closeWindows: bool`.

`WorldAddress.Write` (IL=35) / `Read` (IL=44):

```text
type : u8                       // WorldAddress/WorldObjectType
// None=0     : nothing
// TileEntity=1 : pos Vector3i (3 x i32)
// TEFeature=2  : pos Vector3i, featureName string (null-coalesced to "")
// Entity=3     : entityId i32
```

`LockTargetType` (TileEntity/TEFeature/Entity/TransactionalInventory) is gone;
`WorldObjectType` under `WorldAddress` replaces it, and the tag is now the first
byte of every target.

**Server-authoritative lock.** `LockManager.ProcessRequest` (IL=19) rejects the
client role outright (`[LockManager] Clients must only request a lock by using
LockRequestLocal`). State lives on the server in `singleLocks` /
`sharedLocks` keyed by player id; a grant is refused with
`[LockManager] Failed to lock {target} on channel {channel}. It is already
locked by another player.`, the target can also refuse
(`ILockTarget.OnLockRequestServer` -> false), and only then is the response
dispatched (`DispatchResponse`, `SendPackage` targeted by `_attachedToEntityId`, `_range` 192). Clients
apply nothing until the response arrives.

`LockChannel` is a per-owner nested enum: `EntityTrader/LockChannel {Interaction
= 0, Trade = 1}` (unchanged) and the new `EntityVehicle/LockChannel {Interaction
= 0, Collect = 1}`. `ILockTarget.IsSharedLock(channel)` decides the map: trader
`Interaction` is a shared lock, trader `Trade` is exclusive, everything else
(`TileEntity`, default `Entity`) is exclusive. The `Collect` channel is the
vehicle pickup/collect gate: `EntityVehicle.OnLockRequestServer` (IL=35) refuses
`Collect` while the bag is non-empty or a driver is aboard, and its
`OnLockResponseServer` streams the bag grid (`ItemStackGrid.Write(pbw,
ToClient)`) to the locker.

### 1.5.2 `NetPackageSingleSignData` (id 147, added, direction `Both`)

```text
libraryId   : string
signBlobLen : i32
signBlob    : signBlobLen bytes   // SignData.Write payload, no compression
```

`read` (IL=24): negative/zero length -> null blob. `ProcessPackage` (IL=34):
null blob logs `[NetPackageSingleSignData] Received an empty sign blob for
library '{0}'; ignoring.`, otherwise
`SignDataManager.ProcessSignReceived(libraryId, signBlob)`; the server then
rebroadcasts to every client except the sender
(`SendPackage(pkg, false, -1, Sender.entityId, -1, null, _range: 192, false)`).
Sent by `SignDataManager.SyncSignData` (IL=37) from
`MarkSignDirty` when the sign's library is not a local library. There is no
sender validation on this path: `ProcessPackage` runs no
`ValidUserIdForSender` / `ValidEntityIdForSender` check and
`ProcessSignReceived` never reads `Sender`; the blob names only the target
library.

### 1.5.3 `NetPackageSignDelete` (id 148, added, direction `Both`)

```text
signId : GlobalSignId     // string libraryId, then 16 raw Guid bytes
```

`GlobalSignId.ToStream` (IL=22) / `FromStream` (IL=24) are unchanged from the
previous build apart from the pooled reader/writer types. `ProcessPackage`
(IL=122) validates and then calls
`SignDataManager.ProcessSignDeleteReceived(signId)`, then (server only)
rebroadcasting to every client except the sender with the same argument shape
as `SingleSignData`. Server-side refusals, all logged and dropped:

- invalid id (`GlobalSignId.IsValid` false);
- `libraryId == "[D]"` (default library);
- `libraryId` in `SignDataManager.localLibraryIds`;
- a player library where `libraryId != Sender.InternalId.CombinedString`
  (ownership check);
- a prefab library while `PrefabEditModeManager.IsActive()` is false.

Sent by `SignDataManager.SyncSignDelete` (IL=25) from `TryDeleteSign` when the
library is not a local library.

### 1.5.4 `NetPackagePlayerInventory` (id 114, body changed)

Previous body (per-field): `toolbelt:bool + ItemStack[]`, `bag:bool + Bag.Read`,
`equipment:bool + ItemValue[] + cosmetic i32 list + unlocked list`,
`dragAndDropItem:bool + ItemStack[]`. New body (IL=38 read / IL=61 write):

```text
inventoryPresent : bool  + blob   // Inventory.Write(pbw, Persistency=0)
bagPresent       : bool  + blob   // Bag.Write(pbw, Persistency=0)
equipmentPresent : bool  + blob   // Equipment.Write(pbw, Persistency=0)
dragPresent      : bool  + GameUtils.WriteItemStack(1 x dragAndDropItem)
```

Blob framing is `StreamUtils.WriteBlob` (IL=16): `i32 length` then the raw
bytes; `ReadBlob` (IL=21) returns an empty stream for `length <= 0`. No
compression at this layer. Blob contents:

- `Inventory.Write(pbw, mode)` (IL=14): `u8 version = 1`,
  `ItemStackGrid.Write(pbw, mode)`, `u8 selectedSlot`.
- `Bag.Write(pbw, mode)` (IL=9): `u8 version = 2`,
  `ItemStackGrid.Write(pbw, mode)`.
- `Equipment.Write(pbw, mode)` (IL=63): `u8 version = 6`,
  `ItemStackGrid.Write(pbw, mode)`, then per cosmetic slot `i32` (0 when the
  slot is empty, else the cosmetic mapping id), then `i32` unlocked-cosmetic
  count and that many `i32`.
- `ItemStackGrid.Write` (IL=70): `u16 version = 2`, container size
  `Vector2i` (2 x i32), `i16` slot count, that many `ItemStack.Write`
  (`u16` count capped 65535, then `ItemValue.Write` only when count != 0),
  `bool` slot-lock array present (+`PackedBoolArray.Write`),
  `bool` preferences present (+`PreferenceTracker.Write`),
  `u64 worldTimeTouched`, `bool playerOwned`.

`ProcessPackage` stores the blobs straight into
`Sender.latestPlayerData` (`PlayerDataFile.inventoryData` / `bagData` /
`equipmentData`, plus `dragAndDropItem`) and sets `bModifiedSinceLastSave`.
The previous build wrote the fields themselves; the b10 and b18 bodies are not
mutually readable. The payloads now use the same versioned serializers as the
save file (`StreamModeWrite` 0), so the packet is save-shaped, not a bespoke
enumeration.

### 1.5.5 `NetPackagePlayerEquipment` (id 112, body changed)

```text
entityId : i32                    // NetPackageEntityTargeted
blobLen  : i32                    // StreamUtils.WriteBlob, unconditional
blob     : Equipment.Write(pbw, mode)
```

`mode` is `StreamModeWrite.ToClient` (2) on the server and `ToServer` (1) on a
client (`NetPackagePlayerEquipment/<>c__DisplayClass1_0::<Setup>b__0`). The
client applies it with `Equipment.ReadInto(pbr, mode)` inside
`StreamUtils.FromBlob`, then the server rebroadcasts its own copy. The
previous body was `Equipment.Write(BinaryWriter)` with no length prefix.

### 1.5.6 `NetPackageItemActionEffects` (id 90, field width changed)

`slotIdx` changed from `Byte` to `SByte`. Same one byte on the wire in both
directions (`ReadSByte` at read IL_000E, `Write(SByte)` at write IL_0015); a
negative slot index is now representable. `Setup` converts with `conv.i1`
instead of `conv.u1`. No layout change.

### 1.5.7 `NetPackageSignDataResponse` (id 146, reader changed, wire unchanged)

The byte layout is identical: `isLastBatch:bool`, `dataLen:i32`, then
`dataLen` bytes. Only the reader changed from `ReadBytes(len)` to
`newarr` + `PooledBinaryReader.ReadExact(Span<byte>)`, and `GetLength()` was
dropped. The batch payload is `[i32 size marker][ (string libraryId,
SignData.Read) x N ]`; `SignDataManager.SendSignDataToClient` (IL=144) fills it
in 1 MiB batches from `EnumeratePublicSignLibraries`.

`SignData.Write` (IL=70) now carries its own version head and sharing byte:
`i32 version = 3`, `Guid` (16 raw bytes), `string name`, `i64 UTC ticks`,
`i32 nextPolyId`, `i32 nextTextId`, `i32 nextNoiseId`, `i32 nextGroupId`,
`u8 sharing` (`SignData/SignSharing`: Private=0, Selectable=1, Copyable=2),
`i32 layerCount`, layers. The previous build had neither the version head nor
the sharing byte.

`SignSharing` gates the gallery/info UI through
`SignDataManager.GetEffectiveSharing` (IL=10, returns `SignData.sharing`, or
Private when the sign is unknown) in `XUiC_SignGalleryWindow` /
`XUiC_SignInfoWindow`. Delete authorization on the server is library ownership,
not the sharing value (see 1.5.3).

### 1.5.8 Removed packages (6)

| Removed (b10 id) | What replaced the path |
|---|---|
| `NetPackageInventoryDataRequest` (86) / `NetPackageInventoryDataResponse` (87) | gone with the transactional-inventory subsystem; container contents now travel as `ItemStackGrid`/`Inventory` blobs (§1.5.4) |
| `NetPackageInventoryTransactionRequest` (89) / `...Response` (90) | same; `InventoryTransaction`, `TransactionalInventory` and `InventoryManager` are also removed |
| `NetPackageLockRequest` (97) / `NetPackageLockResponse` (98) | `NetPackageLockTarget` (§1.5.1); `ILockContext` and `LockTargetType` are removed, the per-target payload is now `ILockTarget.OnLockRequestLocal` / `OnLockResponseServer` |

The old lock pair wrote `locking:bool`, `channel:u16`, `targets` count +
`ILockTarget.WriteIdentifyingInfo` each, then `context` (type-name string +
`ILockContext.Write`); the response added `success:bool` and `error:string`
before the same target set. Both are unreadable by V3.3.0 and vice versa.

**Ids.** Ids are assigned at startup, never stored, so they are not a stable
contract: `NetPackagePackageIds` is always 0, and the rest follow the order
`knownPackageTypes` is filled (see [`network.md`](../network/network.md) §3).
The measured b18 values for the packages in this section, with their inferred
V3.2.0 values, are: `ItemActionEffects` 90 (was 91), `LockTarget` 96 (new; the
old `LockRequest` 97 / `LockResponse` 98 slots shifted out), `PlayerEquipment`
112 (was 114), `PlayerInventory` 114 (was 116), `SignDataRequest` 145 (was
147), `SignDataResponse` 146 (was 148), `SingleSignData` 147 (new),
`SignDelete` 148 (new). The b18 live value is 3 higher than the inferred one for
every package in this section, because three nested subclasses enter the fill
order before the alphabetically inferred slots (§1.6.3). At V3.4.0 every one of
these ids moves +2 from b18 (§1.5.0.1, §1.6.2): `ItemActionEffects` 92,
`LockTarget` 98, `PlayerEquipment` 114, `PlayerInventory` 116,
`SignDataRequest` 147, `SignDataResponse` 148, `SingleSignData` 149,
`SignDelete` 150; all of these ids are unchanged at V3.5.0 (§1.5.0). The earlier piecewise
b10 -> b18 arithmetic (ids 0..85 unchanged, b10 88 -> -2, b10 91..96 -> -4,
b10 99..148 -> -5, b10 149..186 -> -3) is superseded: it was derived from the
same wrong order. The b18 column was what the b18 wire carried (§1.6.3); at
V3.4.0 it is +2. The b10 column remains inferred because no b10 join was
captured. Anything that hardcodes ids across builds is wrong by
construction.


## 1.6 Measured id maps (live joins)

Package ids are assigned at startup and never stored, so each build's map has to
be measured. §1.6.1 is the current V3.5.0 map, taken from the id-0 payload of a
real V3.5.0 join; §1.6.2 is the V3.4.0 history, whose 190 names and id order are
identical, and §1.6.3 keeps the b18 map as history. Registration order and
observed traffic are marked separately: every name in a table is one the server
advertised and the client adopted, while the `wire` column marks only the ids
that join actually carried.

### 1.6.1 V3.5.0 b16 measured id map (190 ids, 2026-12-21)

A stock V3.5.0 b16 client (Windows build under Proton, EAC off, `Local`
platform) joined a stock V3.5.0 b16 dedicated server over loopback once. The
Steam client on this host auto-updated to V3.5.0 b16 before the capture: client
build id `27246757`, client `Assembly-CSharp.dll` sha256
`fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f` (12038144
bytes); server build id `27247313`, server DLL sha256
`1c29d6724fb11d904658e9b3a866243f160f1810b9e2a4d4d861612a48fe667a` (11809792
bytes). Server and client share the version tuple while their build ids differ.
The server's `NetPackagePackageIds` body (id 0) listed **190** names in id order;
that list, not metadata order, is the V3.5.0 wire table, and the client adopts
it. Machine-readable copy with `observed_on_wire` per id:
[`netpackage-ids-v3.5.0.json`](../../workspace/outputs/wire/netpackage-ids-v3.5.0.json).

The table is identical to the V3.4.0 measured map (§1.6.2): 0 packages added,
0 removed, 0 moved, and every name occupies the same id. The single package
layout change in this build, `NetPackageAddRemoveBuff`'s trailing
`instigatorItemName` string, does not move its id (3). The V3.5.0 reflection
probe output matches the V3.4.0 probe output (§1.5.0), and the live id-0 payload
confirms it.

The capture is 3,958 packets, 220 game envelopes (178 S2C, 42 C2S), 111
compressed, 0 encrypted and 0 unparsed. It rides **server port + 2** (the server
was configured on 26980 and the session ran on 26982), the same port pair the
earlier captures show. The capture ran under an unprivileged user network
namespace so `tcpdump` could capture loopback without root.

Evidence (git-ignored under `.scratch/v350/livejoin/`):

| File | Bytes | SHA-256 |
|---|---:|---|
| `join-v350.pcap` (loopback, 3958 packets) | 3569012 | `702bb1088a8bd98463e7fb737a2ddb7131683a8139a4a3f0ce76b05ce692da07` |
| `server_stdout.log` | 121522 | `d9826c81404dc3004c841010eb3246a60f1c898e18cd32f5ad39445806311b2a` |
| `client_output.log` | 50423 | `4bb69514cf8510f61680de826b2c6a26cb4101a0b201db6416dbecbd6d93a8c6` |
| `parse_join.json` (decoded envelopes + id-0 payload) | 58817 | `a9098dc34e2655f06019b6fd6497ef1349a3eeea57b7af464cc75bd9292ab0d5` |

The payload layout is the b18 one: package id `0`, `VersionInformation` (`u8`
release, `i32` major, `i32` minor, `i32` build), `i32` count, `count` .NET
strings in id order, then the two trailing booleans (`serverUseEAC`,
`hasHostUserAndToken`). Decoded here: `ver=1 3.50.16 count=190 trailing=2B`
(`il/full-v3.5.0/_global/NetPackagePackageIds.il.txt:125`, read at `:75`).
Server log anchors for the join (player identity scrubbed): `PlayerLogin:
<V 3.5.0>`, `[Auth] VersionCheck authorization successful`, and
`PlayerSpawnedInWorld`; the client log reports `Version: V 3.5.0 (b16)`,
`Connect by IP 127.0.0.1:26980 ver=V.3.50.16`, and `Found own player entity`.

The count reconciles as **194 - 8 + 4 = 190**. The 194 is the top-level
`NetPackage*` census, and it includes `Audio.NetPackageAudio`, which is
non-nested but lives in the `Audio` namespace and still registers through the
reflection walk (it is id 189). The eight prefix types that never register are
unchanged: the abstract base `NetPackage`, the abstract intermediate
`NetPackageEntityTargeted`, the abstract logger `NetPackageLogger`, the
`NetPackageDirection` enum, and the plain helpers `NetPackageEntry`,
`NetPackageInfo`, `NetPackageMeasure`, `NetPackageMetrics`. The four nested
registrations are `NetPackageDroneParticleEffect` (10),
`NetPackageDroneDataSync` (11), `NetPackageTreeFade` (12) and
`NetPackageLight` (187).

Measured offset against the naive inference (top-level names minus the eight
non-registered ones, `PackageIds` pinned at 0), identical to V3.4.0; the V3.4.0
and V3.3.0 offsets are in §1.6.2:

| measured ids | V3.5.0 offset |
|---|---|
| 0..9 | +0 |
| 13..186 | +3 |
| 188..189 | +4 |

Delta from the V3.4.0 table (§1.6.2):

| V3.5.0 id | V3.4.0 id | change |
|---|---|---|
| 0..189 | 0..189 | unchanged |

The `wire` column marks ids this join saw as envelope traffic. Registration
order is not traffic: every name below was advertised by the server (and
adopted by the client), while **52** of the 190 ids were carried by this join.
The other 138 were not exercised, which is not a claim that they are absent
from a V3.5.0 server. Relative to the V3.4.0 capture's 50 ids, this join
additionally carried 70 (`NetPackageEntityRelPosAndRot`), 116
(`NetPackagePlayerInventory`) and 140 (`NetPackageSetBlock`), and did not carry
64 (`NetPackageEntityPhysics`); that is traffic variation, not a map change.
Ids 45 and 46 are registered but were never sent, because a join does not run
the `drone_commands_unstuck` dialog action; their ids and names rest on the
id-0 payload and their bodies on IL (§1.5.0.1).

| id | package | wire |
|---:|---|---|
| 0 | `NetPackagePackageIds` | yes |
| 1 | `NetPackageEntityStatChanged` | yes |
| 2 | `NetPackageEntityStatsBuff` | yes |
| 3 | `NetPackageAddRemoveBuff` | yes |
| 4 | `NetPackageModifyCVar` | yes |
| 5 | `NetPackageDiscordIdMappings` | yes |
| 6 | `NetPackageDiscordLobbySecret` | yes |
| 7 | `NetPackageRegionMetaData` |  |
| 8 | `NetPackageDynamicClientArrive` |  |
| 9 | `NetPackageDynamicMesh` |  |
| 10 | `NetPackageDroneParticleEffect` |  |
| 11 | `NetPackageDroneDataSync` |  |
| 12 | `NetPackageTreeFade` |  |
| 13 | `NetPackageAnimateBlock` |  |
| 14 | `NetPackageEncryptionRequest` |  |
| 15 | `NetPackageEncryptionPublicKey` |  |
| 16 | `NetPackageEncryptionSharedKey` |  |
| 17 | `NetPackageKeyExchangeComplete` |  |
| 18 | `NetPackageLandClaimRepair` |  |
| 19 | `NetPackageAudioPlayInHead` |  |
| 20 | `NetPackageAuthConfirmation` | yes |
| 21 | `NetPackageAuthState` | yes |
| 22 | `NetPackageBag` |  |
| 23 | `NetPackageBiomeIntensity` |  |
| 24 | `NetPackageBlockLimitTracking` |  |
| 25 | `NetPackageBlockTrigger` |  |
| 26 | `NetPackageBloodmoonMusic` | yes |
| 27 | `NetPackageBossEvent` | yes |
| 28 | `NetPackageChat` |  |
| 29 | `NetPackageChunk` | yes |
| 30 | `NetPackageChunkClusterInfo` | yes |
| 31 | `NetPackageChunkRemove` |  |
| 32 | `NetPackageChunkRemoveAll` |  |
| 33 | `NetPackageClientInfo` | yes |
| 34 | `NetPackageCloseAllWindows` |  |
| 35 | `NetPackageConfigFile` | yes |
| 36 | `NetPackageConfirmSpawnEntity` |  |
| 37 | `NetPackageConsoleCmdClient` |  |
| 38 | `NetPackageConsoleCmdServer` |  |
| 39 | `NetPackageDamageEntity` |  |
| 40 | `NetPackageDebug` |  |
| 41 | `NetPackageDecoResetWorldChunk` |  |
| 42 | `NetPackageDecoResetWorldRect` |  |
| 43 | `NetPackageDecoUpdate` | yes |
| 44 | `NetPackageDeleteChunkData` |  |
| 45 | `NetPackageDroneRecoveryRequest` |  |
| 46 | `NetPackageDroneRecoveryResponse` |  |
| 47 | `NetPackageDropItemsContainer` |  |
| 48 | `NetPackageEAC` |  |
| 49 | `NetPackageEditorAddVolumeFromClient` |  |
| 50 | `NetPackageEditorPrefabInstance` |  |
| 51 | `NetPackageEditorUpdateVolume` |  |
| 52 | `NetPackageEmitSmell` |  |
| 53 | `NetPackageEntityAddExpClient` |  |
| 54 | `NetPackageEntitySetSkillLevelClient` |  |
| 55 | `NetPackageEntityAddExpServer` |  |
| 56 | `NetPackageEntitySetSkillLevelServer` |  |
| 57 | `NetPackageEntityAddScoreClient` |  |
| 58 | `NetPackageEntityAddScoreServer` |  |
| 59 | `NetPackageEntityAddVelocity` |  |
| 60 | `NetPackageEntityAliveFlags` | yes |
| 61 | `NetPackageEntityAnimationData` | yes |
| 62 | `NetPackageEntityAwardKillServer` |  |
| 63 | `NetPackageEntityCollect` |  |
| 64 | `NetPackageEntityLookAt` |  |
| 65 | `NetPackageEntityMapMarkerRemove` |  |
| 66 | `NetPackageEntityPhysics` |  |
| 67 | `NetPackageEntityPosAndRot` |  |
| 68 | `NetPackageEntityPrimeDetonator` |  |
| 69 | `NetPackageEntityRagdoll` |  |
| 70 | `NetPackageEntityRelPosAndRot` | yes |
| 71 | `NetPackageEntityRemove` |  |
| 72 | `NetPackageEntityRotation` |  |
| 73 | `NetPackageEntitySetPartActive` |  |
| 74 | `NetPackageEntitySpawn` | yes |
| 75 | `NetPackageEntitySpawnResponse` |  |
| 76 | `NetPackageEntitySpeeds` | yes |
| 77 | `NetPackageEntityStealth` |  |
| 78 | `NetPackageEntityTeleport` |  |
| 79 | `NetPackageEntityVelocity` |  |
| 80 | `NetPackageEntityWaypointList` | yes |
| 81 | `NetPackageEventPrefab` |  |
| 82 | `NetPackageExplosionClient` |  |
| 83 | `NetPackageExplosionInitiate` |  |
| 84 | `NetPackageGameEventRequest` | yes |
| 85 | `NetPackageGameEventResponse` | yes |
| 86 | `NetPackageGameMessage` |  |
| 87 | `NetPackageGameStats` | yes |
| 88 | `NetPackageHoldingItem` |  |
| 89 | `NetPackageHordeEvent` |  |
| 90 | `NetPackageIdMapping` | yes |
| 91 | `NetPackageInventoryKeepOpen` |  |
| 92 | `NetPackageItemActionEffects` |  |
| 93 | `NetPackageItemDrop` |  |
| 94 | `NetPackageItemReload` |  |
| 95 | `NetPackageLobbyJoin` |  |
| 96 | `NetPackageLobbyRegisterClient` |  |
| 97 | `NetPackageLocalization` | yes |
| 98 | `NetPackageLockTarget` |  |
| 99 | `NetPackageMapChunks` |  |
| 100 | `NetPackageMapPosition` |  |
| 101 | `NetPackageMinEventFire` |  |
| 102 | `NetPackageNavObject` |  |
| 103 | `NetPackageNetMetrics` |  |
| 104 | `NetPackageNPCQuestList` |  |
| 105 | `NetPackageOwnedEntitySync` |  |
| 106 | `NetPackageParticleEffect` |  |
| 107 | `NetPackagePartyActions` |  |
| 108 | `NetPackagePartyData` |  |
| 109 | `NetPackagePartyQuestChange` |  |
| 110 | `NetPackagePickupBlock` |  |
| 111 | `NetPackagePlayerData` | yes |
| 112 | `NetPackagePlayerDenied` |  |
| 113 | `NetPackagePlayerDisconnect` |  |
| 114 | `NetPackagePlayerEquipment` | yes |
| 115 | `NetPackagePlayerId` | yes |
| 116 | `NetPackagePlayerInventory` | yes |
| 117 | `NetPackagePlayerInventoryForAI` |  |
| 118 | `NetPackagePlayerLaserSight` |  |
| 119 | `NetPackagePlayerLogin` | yes |
| 120 | `NetPackagePlayerLoginAnswer` | yes |
| 121 | `NetPackagePlayerQuestPositions` |  |
| 122 | `NetPackagePlayerSetBackpackPosition` |  |
| 123 | `NetPackagePlayerSpawnedInWorld` | yes |
| 124 | `NetPackagePlayerStats` | yes |
| 125 | `NetPackagePlayerTwitchStats` |  |
| 126 | `NetPackagePlayerVendingMachine` |  |
| 127 | `NetPackagePOIMetadataRequest` | yes |
| 128 | `NetPackagePOIMetadataResponse` | yes |
| 129 | `NetPackagePOIWaypoint` |  |
| 130 | `NetPackageQuestEntitySpawn` |  |
| 131 | `NetPackageQuestEvent` |  |
| 132 | `NetPackageQuestGotoPoint` |  |
| 133 | `NetPackageQuestObjectiveUpdate` |  |
| 134 | `NetPackageQuestTreasurePoint` |  |
| 135 | `NetPackageRangeCheckDamageEntity` |  |
| 136 | `NetPackageRequestToEnterGame` | yes |
| 137 | `NetPackageRequestToSpawnEntity` |  |
| 138 | `NetPackageRequestToSpawnPlayer` | yes |
| 139 | `NetPackageSetAttackTarget` |  |
| 140 | `NetPackageSetBlock` | yes |
| 141 | `NetPackageSetBlockResponse` |  |
| 142 | `NetPackageSetBlockTexture` |  |
| 143 | `NetPackageSetProp` |  |
| 144 | `NetPackageSharedPartyKill` |  |
| 145 | `NetPackageSharedQuest` |  |
| 146 | `NetPackageShowToolbeltMessage` |  |
| 147 | `NetPackageSignDataRequest` | yes |
| 148 | `NetPackageSignDataResponse` | yes |
| 149 | `NetPackageSingleSignData` |  |
| 150 | `NetPackageSignDelete` |  |
| 151 | `NetPackageSimpleChat` |  |
| 152 | `NetPackageSimpleRPC` |  |
| 153 | `NetPackageSleeperPassiveChange` |  |
| 154 | `NetPackageSleeperPose` |  |
| 155 | `NetPackageSleeperWakeup` |  |
| 156 | `NetPackageSoundAtPosition` |  |
| 157 | `NetPackageTeleportPlayer` |  |
| 158 | `NetPackageTileEntity` |  |
| 159 | `NetPackageTraderData` |  |
| 160 | `NetPackageTurretSpawn` |  |
| 161 | `NetPackageTurretSync` |  |
| 162 | `NetPackageTwitchAccess` |  |
| 163 | `NetPackageTwitchVoteScheduling` |  |
| 164 | `NetPackageVehicleCount` |  |
| 165 | `NetPackageVehicleDataSync` |  |
| 166 | `NetPackageEntityAttach` |  |
| 167 | `NetPackageVehiclePositions` |  |
| 168 | `NetPackageVehicleSpawn` |  |
| 169 | `NetPackageWallVolume` |  |
| 170 | `NetPackageWallVolumeRemove` |  |
| 171 | `NetPackageWaterSet` |  |
| 172 | `NetPackageWaterSimChunkUpdate` |  |
| 173 | `NetPackageWaypoint` |  |
| 174 | `NetPackageWireActions` |  |
| 175 | `NetPackageWireToolActions` |  |
| 176 | `NetPackageWorldAreas` | yes |
| 177 | `NetPackageWorldFolder` |  |
| 178 | `NetPackageWorldInfo` | yes |
| 179 | `NetPackageWorldInitInfo` | yes |
| 180 | `NetPackageWorldInitInfoRequest` | yes |
| 181 | `NetPackageWorldSpawnPoints` | yes |
| 182 | `NetPackageWorldTime` | yes |
| 183 | `NetPackageAllyRequest` |  |
| 184 | `NetPackageAllyResponse` |  |
| 185 | `NetPackagePersistentPlayerPositions` | yes |
| 186 | `NetPackagePersistentPlayerState` | yes |
| 187 | `NetPackageLight` |  |
| 188 | `NetPackageWeather` | yes |
| 189 | `NetPackageAudio` | yes |

Instances in this join: each name is registered whether or not the join used
it. 52 of the 190 ids appear in the capture; the other 138 were not exercised
and are recorded as unobserved, not as absent from a V3.5.0 server.

### 1.6.2 V3.4.0 b10 measured id map (history, 190 ids, 2026-11-05)

A stock V3.4.0 b10 client (Windows build under Proton, EAC off, `Local`
platform) joined a stock V3.4.0 b10 dedicated server over loopback once. The
client was the Steam Windows build auto-updated to V3.4.0 b10; server and client
share the version tuple while their build ids differ (`26310339` server,
`26309840` client). The server's `NetPackagePackageIds` body (id 0) listed
**190** names in id order; that list, not metadata order, is the V3.4.0 wire
table, and the client adopts it. The names and id order are identical to the
V3.5.0 table in §1.6.1; V3.4.0's own wire traffic marked 50 ids.
Machine-readable copy with `observed_on_wire` per id:
[`netpackage-ids-v3.4.0.json`](../../workspace/outputs/wire/netpackage-ids-v3.4.0.json).

The capture is 4,069 packets, 158 game envelopes (127 S2C, 31 C2S), 79
compressed, 0 encrypted and 0 unparsed. It rides **server port + 2**, the same
port pair the b18 capture shows.

Evidence (git-ignored under `.scratch/livejoin-v340/`):

| File | Bytes | SHA-256 |
|---|---:|---|
| `join-v340.pcap` (loopback, 4069 packets) | 3634039 | `12e621c2918582d63d0808b6f0ae9797c05f473a165d958b67cfc6d97355c6e2` |
| `server_stdout.log` | 112631 | `b45563e35856774d5b6a5c67bcd839b160d846dc5aa7b58bc97b81c3d239c5ce` |
| `client_output.log` | 48013 | `ab0793c2205978742b20bf11fd0fac9f19d1f539b986f152397085a8c42f8988` |
| `parse_join.json` (decoded envelopes + id-0 payload) | 50211 | `78ed09347f7ca24064cce0da80d2778afcb94e815dbbe096f4d211e9b28821b6` |

The payload layout is the b18 one: package id `0`, `VersionInformation` (`u8`
release, `i32` major, `i32` minor, `i32` build), `i32` count, `count` .NET
strings in id order, then the two trailing booleans (`serverUseEAC`,
`hasHostUserAndToken`). Decoded here: `ver=1 3.40.10 count=190 trailing=2B`
(`il/full-v3.4.0/_global/NetPackagePackageIds.il.txt:125`, read at `:75`).

The count reconciles as **194 - 8 + 4 = 190**. The four nested registrations
are `NetPackageDroneParticleEffect` (10), `NetPackageDroneDataSync` (11),
`NetPackageTreeFade` (12) and `NetPackageLight` (187).

Measured offset against the naive inference (top-level names minus the eight
non-registered ones, `PackageIds` pinned at 0), from the offset run in
`.scratch/livejoin-v340/`:

| measured ids | V3.4.0 offset | V3.3.0 offset |
|---|---|---|
| 0..9 | +0 | +0 |
| 13..186 | +3 | +3 (13..184) |
| 188..189 | +4 | +4 (186..187) |

Delta from the b18 table (§1.6.3):

| V3.4.0 id | b18 id | change |
|---|---|---|
| 0..44 | 0..44 | unchanged |
| 45 | n/a | `NetPackageDroneRecoveryRequest` added |
| 46 | n/a | `NetPackageDroneRecoveryResponse` added |
| 47..189 | 45..187 | every id shifted +2 |

Ids 45 and 46 are registered but were never sent, because a join does not run
the `drone_commands_unstuck` dialog action; their ids and names rest on the
id-0 payload and their bodies on IL (§1.5.0.1).

### 1.6.3 V3.3.0 b18 measured id map (history, 2026-11-05)

A stock b18 client (Windows build under Proton, EAC off, `Local` platform)
joined a stock b18 dedicated server over loopback once. The server's
`NetPackagePackageIds` body (id 0) listed **188** names in id order; that list,
not metadata order, is the b18 wire table. Machine-readable copy and the
observed join subset: [`netpackage-ids-b18.json`](../../workspace/outputs/wire/netpackage-ids-b18.json).
This table is kept as the previous measured build; the current map is §1.6.1.

Evidence (git-ignored under `.scratch/livejoin/`):

| File | Bytes | SHA-256 |
|---|---:|---|
| `join-live3.pcap` (loopback, 4114 packets) | 3583041 | `31f2407fab49eb380c0c7a74d7c7b6adefe039d5a167f862952277138fb08bcc` |
| `server_output.log` | 115729 | `df879eb8f0839326c9d444cd701233e523149acb55fe5e1f54c360be50a3e720` |
| `client_output.log` | 49127 | `9f739792a4170d9b0eb3182db60178fa085f306e509394683d3961ae9012375c` |

Both assemblies are the pinned stock bytes (`Assembly-CSharp.dll` sha256
`e16ff9d5...` server, `fceec273...` client; build id `25661908`). The client
carried the HordeForge `7dtd-fastconnect` client mod, which only selects the
stock "Connect to IP" path; the package codec is the stock one. The capture
records no player name, account id or platform ticket beyond the `Local_*`
identity the test server issued, and none is reproduced here.

The count is 188, not the 184 the metadata-order inference gave. The 192-name
census enumerates top-level types only and misses four nested `NetPackage`
subclasses that register under their short names
(`NetPackageDroneParticleEffect`, `NetPackageDroneDataSync`,
`NetPackageTreeFade`, `NetPackageLight`); it also carries the eight prefix types
that never enter the map (the abstract base, the abstract intermediate, the
abstract logger, the `NetPackageDirection` enum, and the plain helpers
`NetPackageEntry`, `NetPackageInfo`, `NetPackageMeasure`, `NetPackageMetrics`).
192 - 8 + 4 = 188. Three of the nested packages sit early in the fill order,
which is why every inferred id published for this release was 3 low; the
fourth, `NetPackageLight`, is at id 185 and accounts for the remaining one.

| id | package |
|---:|---|
| 0 | `NetPackagePackageIds` |
| 1 | `NetPackageEntityStatChanged` |
| 2 | `NetPackageEntityStatsBuff` |
| 3 | `NetPackageAddRemoveBuff` |
| 4 | `NetPackageModifyCVar` |
| 5 | `NetPackageDiscordIdMappings` |
| 6 | `NetPackageDiscordLobbySecret` |
| 7 | `NetPackageRegionMetaData` |
| 8 | `NetPackageDynamicClientArrive` |
| 9 | `NetPackageDynamicMesh` |
| 10 | `NetPackageDroneParticleEffect` |
| 11 | `NetPackageDroneDataSync` |
| 12 | `NetPackageTreeFade` |
| 13 | `NetPackageAnimateBlock` |
| 14 | `NetPackageEncryptionRequest` |
| 15 | `NetPackageEncryptionPublicKey` |
| 16 | `NetPackageEncryptionSharedKey` |
| 17 | `NetPackageKeyExchangeComplete` |
| 18 | `NetPackageLandClaimRepair` |
| 19 | `NetPackageAudioPlayInHead` |
| 20 | `NetPackageAuthConfirmation` |
| 21 | `NetPackageAuthState` |
| 22 | `NetPackageBag` |
| 23 | `NetPackageBiomeIntensity` |
| 24 | `NetPackageBlockLimitTracking` |
| 25 | `NetPackageBlockTrigger` |
| 26 | `NetPackageBloodmoonMusic` |
| 27 | `NetPackageBossEvent` |
| 28 | `NetPackageChat` |
| 29 | `NetPackageChunk` |
| 30 | `NetPackageChunkClusterInfo` |
| 31 | `NetPackageChunkRemove` |
| 32 | `NetPackageChunkRemoveAll` |
| 33 | `NetPackageClientInfo` |
| 34 | `NetPackageCloseAllWindows` |
| 35 | `NetPackageConfigFile` |
| 36 | `NetPackageConfirmSpawnEntity` |
| 37 | `NetPackageConsoleCmdClient` |
| 38 | `NetPackageConsoleCmdServer` |
| 39 | `NetPackageDamageEntity` |
| 40 | `NetPackageDebug` |
| 41 | `NetPackageDecoResetWorldChunk` |
| 42 | `NetPackageDecoResetWorldRect` |
| 43 | `NetPackageDecoUpdate` |
| 44 | `NetPackageDeleteChunkData` |
| 45 | `NetPackageDropItemsContainer` |
| 46 | `NetPackageEAC` |
| 47 | `NetPackageEditorAddVolumeFromClient` |
| 48 | `NetPackageEditorPrefabInstance` |
| 49 | `NetPackageEditorUpdateVolume` |
| 50 | `NetPackageEmitSmell` |
| 51 | `NetPackageEntityAddExpClient` |
| 52 | `NetPackageEntitySetSkillLevelClient` |
| 53 | `NetPackageEntityAddExpServer` |
| 54 | `NetPackageEntitySetSkillLevelServer` |
| 55 | `NetPackageEntityAddScoreClient` |
| 56 | `NetPackageEntityAddScoreServer` |
| 57 | `NetPackageEntityAddVelocity` |
| 58 | `NetPackageEntityAliveFlags` |
| 59 | `NetPackageEntityAnimationData` |
| 60 | `NetPackageEntityAwardKillServer` |
| 61 | `NetPackageEntityCollect` |
| 62 | `NetPackageEntityLookAt` |
| 63 | `NetPackageEntityMapMarkerRemove` |
| 64 | `NetPackageEntityPhysics` |
| 65 | `NetPackageEntityPosAndRot` |
| 66 | `NetPackageEntityPrimeDetonator` |
| 67 | `NetPackageEntityRagdoll` |
| 68 | `NetPackageEntityRelPosAndRot` |
| 69 | `NetPackageEntityRemove` |
| 70 | `NetPackageEntityRotation` |
| 71 | `NetPackageEntitySetPartActive` |
| 72 | `NetPackageEntitySpawn` |
| 73 | `NetPackageEntitySpawnResponse` |
| 74 | `NetPackageEntitySpeeds` |
| 75 | `NetPackageEntityStealth` |
| 76 | `NetPackageEntityTeleport` |
| 77 | `NetPackageEntityVelocity` |
| 78 | `NetPackageEntityWaypointList` |
| 79 | `NetPackageEventPrefab` |
| 80 | `NetPackageExplosionClient` |
| 81 | `NetPackageExplosionInitiate` |
| 82 | `NetPackageGameEventRequest` |
| 83 | `NetPackageGameEventResponse` |
| 84 | `NetPackageGameMessage` |
| 85 | `NetPackageGameStats` |
| 86 | `NetPackageHoldingItem` |
| 87 | `NetPackageHordeEvent` |
| 88 | `NetPackageIdMapping` |
| 89 | `NetPackageInventoryKeepOpen` |
| 90 | `NetPackageItemActionEffects` |
| 91 | `NetPackageItemDrop` |
| 92 | `NetPackageItemReload` |
| 93 | `NetPackageLobbyJoin` |
| 94 | `NetPackageLobbyRegisterClient` |
| 95 | `NetPackageLocalization` |
| 96 | `NetPackageLockTarget` |
| 97 | `NetPackageMapChunks` |
| 98 | `NetPackageMapPosition` |
| 99 | `NetPackageMinEventFire` |
| 100 | `NetPackageNavObject` |
| 101 | `NetPackageNetMetrics` |
| 102 | `NetPackageNPCQuestList` |
| 103 | `NetPackageOwnedEntitySync` |
| 104 | `NetPackageParticleEffect` |
| 105 | `NetPackagePartyActions` |
| 106 | `NetPackagePartyData` |
| 107 | `NetPackagePartyQuestChange` |
| 108 | `NetPackagePickupBlock` |
| 109 | `NetPackagePlayerData` |
| 110 | `NetPackagePlayerDenied` |
| 111 | `NetPackagePlayerDisconnect` |
| 112 | `NetPackagePlayerEquipment` |
| 113 | `NetPackagePlayerId` |
| 114 | `NetPackagePlayerInventory` |
| 115 | `NetPackagePlayerInventoryForAI` |
| 116 | `NetPackagePlayerLaserSight` |
| 117 | `NetPackagePlayerLogin` |
| 118 | `NetPackagePlayerLoginAnswer` |
| 119 | `NetPackagePlayerQuestPositions` |
| 120 | `NetPackagePlayerSetBackpackPosition` |
| 121 | `NetPackagePlayerSpawnedInWorld` |
| 122 | `NetPackagePlayerStats` |
| 123 | `NetPackagePlayerTwitchStats` |
| 124 | `NetPackagePlayerVendingMachine` |
| 125 | `NetPackagePOIMetadataRequest` |
| 126 | `NetPackagePOIMetadataResponse` |
| 127 | `NetPackagePOIWaypoint` |
| 128 | `NetPackageQuestEntitySpawn` |
| 129 | `NetPackageQuestEvent` |
| 130 | `NetPackageQuestGotoPoint` |
| 131 | `NetPackageQuestObjectiveUpdate` |
| 132 | `NetPackageQuestTreasurePoint` |
| 133 | `NetPackageRangeCheckDamageEntity` |
| 134 | `NetPackageRequestToEnterGame` |
| 135 | `NetPackageRequestToSpawnEntity` |
| 136 | `NetPackageRequestToSpawnPlayer` |
| 137 | `NetPackageSetAttackTarget` |
| 138 | `NetPackageSetBlock` |
| 139 | `NetPackageSetBlockResponse` |
| 140 | `NetPackageSetBlockTexture` |
| 141 | `NetPackageSetProp` |
| 142 | `NetPackageSharedPartyKill` |
| 143 | `NetPackageSharedQuest` |
| 144 | `NetPackageShowToolbeltMessage` |
| 145 | `NetPackageSignDataRequest` |
| 146 | `NetPackageSignDataResponse` |
| 147 | `NetPackageSingleSignData` |
| 148 | `NetPackageSignDelete` |
| 149 | `NetPackageSimpleChat` |
| 150 | `NetPackageSimpleRPC` |
| 151 | `NetPackageSleeperPassiveChange` |
| 152 | `NetPackageSleeperPose` |
| 153 | `NetPackageSleeperWakeup` |
| 154 | `NetPackageSoundAtPosition` |
| 155 | `NetPackageTeleportPlayer` |
| 156 | `NetPackageTileEntity` |
| 157 | `NetPackageTraderData` |
| 158 | `NetPackageTurretSpawn` |
| 159 | `NetPackageTurretSync` |
| 160 | `NetPackageTwitchAccess` |
| 161 | `NetPackageTwitchVoteScheduling` |
| 162 | `NetPackageVehicleCount` |
| 163 | `NetPackageVehicleDataSync` |
| 164 | `NetPackageEntityAttach` |
| 165 | `NetPackageVehiclePositions` |
| 166 | `NetPackageVehicleSpawn` |
| 167 | `NetPackageWallVolume` |
| 168 | `NetPackageWallVolumeRemove` |
| 169 | `NetPackageWaterSet` |
| 170 | `NetPackageWaterSimChunkUpdate` |
| 171 | `NetPackageWaypoint` |
| 172 | `NetPackageWireActions` |
| 173 | `NetPackageWireToolActions` |
| 174 | `NetPackageWorldAreas` |
| 175 | `NetPackageWorldFolder` |
| 176 | `NetPackageWorldInfo` |
| 177 | `NetPackageWorldInitInfo` |
| 178 | `NetPackageWorldInitInfoRequest` |
| 179 | `NetPackageWorldSpawnPoints` |
| 180 | `NetPackageWorldTime` |
| 181 | `NetPackageAllyRequest` |
| 182 | `NetPackageAllyResponse` |
| 183 | `NetPackagePersistentPlayerPositions` |
| 184 | `NetPackagePersistentPlayerState` |
| 185 | `NetPackageLight` |
| 186 | `NetPackageWeather` |
| 187 | `NetPackageAudio` |

Instances in this join: each name is registered whether or not the join used
it. 54 of the 188 ids appear in the capture; the other 134 were not exercised
and are recorded as unobserved, not as absent from a b18 server.

---

## 2. Encryption handshake (closes the `residuals.md` "encryption wire path")

All four packages are `AllowedBeforeAuth`. This is a public-key agreement that
establishes a symmetric session key + separate integrity key.

```mermaid
sequenceDiagram
  participant S as Server
  participant C as Client
  S->>C: NetPackageEncryptionRequest (empty)
  C->>S: NetPackageEncryptionPublicKey (params XML + hash + signed hash)
  Note over S,C: server verifies signature, derives shared secret
  S->>C: NetPackageEncryptionSharedKey (EncryptionKey, IntegrityKey)
  C->>S: NetPackageKeyExchangeComplete (wasSuccessful)
```

Bodies (from `write`):

**NetPackageEncryptionRequest** - empty body (id only). Server -> client trigger.
Process **IL=4**: `AntiCheatEncryptionAuthClient.StartKeyExchange()`.

**NetPackageAuthConfirmation** Process **IL=17**: server
`AuthFinalizer.ReplyReceived(Sender)`; client `SendToServer` empty Setup ack.

**NetPackageEncryptionPublicKey**
```text
ExchangePublicKeyParamsXml : string    // .NET public-key params as XML
Hash        : i32 len + byte[len]      // length-prefixed
SignedHash  : i32 len + byte[len]      // signature over Hash
```

**NetPackageEncryptionSharedKey**
```text
EncryptionKey : i32 len + byte[len]    // symmetric session key material
IntegrityKey  : i32 len + byte[len]    // separate MAC/integrity key
```

**NetPackageKeyExchangeComplete** Process **IL=8**:
`AntiCheatEncryptionAuthServer.CompleteKeyExchange(Sender, wasSuccessful)`.

**Also thin join helpers:** `NetPackageConfigFile` Process IL=6 ->
`WorldStaticData.ReceivedConfigFile(name, bytes)`;
`NetPackageWorldSpawnPoints` Process IL=5 -> `GameManager.SetSpawnPointList`.

**`NetPackageWorldSpawnPoints` body** (`SpawnPointList.Write` IL=25): version
byte **2** (`SpawnPointList.CurrentSaveVersion`, cctor) + count i32 + per point
26 B: `u16 0` (`SpawnPosition.Write` IL=23 writes it unconditionally) +
`Vector3` 3xf32 + heading f32 + team i32 + activeInGameMode i32.
**Divergence from the on-disk form** (save-region.md §1.1b): the WorldState
`main.ttw` save path writes the same list with a **hardcoded version byte 0**
(`SpawnPointList.Read(IBinaryReaderOrWriter)` IL=33 feeds `ldc.i4.0` into
`ReadWrite(Byte)`), so disk per-point records omit the u16 (24 B). A reader
must not assume the two serializers agree on the version byte or the u16.

**NetPackageKeyExchangeComplete**
```text
wasSuccessful : bool
```

Failure is surfaced through `EKickReason` (see §6): `EncryptionFailure(19)`,
`EncryptionAgreementInvalidSignature(33)`, `EncryptionAgreementError(34)`. The
signed-hash + separate integrity-key shape indicates signature-verified key
agreement followed by authenticated symmetric encryption; the exact cipher and
KDF are in native/crypto library calls, not the package bodies (residual).

---

## 3. Terrain / chunk band (channel 1)

### 3.1 NetPackageChunk (ToClient, channel 1, compressed)

`write` order:
```text
bOverwriteExisting : bool
if bOverwriteExisting:
    chunkX : i16    // conv.i2 from Chunk.X
    chunkY : i16    // Chunk.Y
    chunkZ : i16    // Chunk.Z
dataLen : i32       // == serializedData.Length
data    : dataLen bytes   // Chunk.write() blob (same codec as save), then StreamCopy
```
The `data` blob is produced in `Setup()` by `Chunk::write(PooledBinaryWriter)` -
the 1-arg wrapper (IL=5) forwards to `write(stream, bNetworkWrite=true)`, so the
wire blob is the **network variant** of the shared codec, not the save variant
([`save-region.md`](../world/save-region.md) §2): stability channel skipped, custom-data
count network-filtered, tile entities written in `StreamModeWrite 2`,
sleeper/trigger volumes skipped while **wall volumes are always written**, and
a trailing `false` network flag. `GetLength` = 14 + serializedData.Length.

**ProcessPackage (IL=126):**

1. If world null: log `Received chunk while world is not set up`; free pooled
   chunk if present; ret.
2. Key = overwrite ? `MakeChunkKey(X,Z)` : `chunk.Key`.
3. If cache already has chunk and **not** overwrite: log error `chunk already
   loaded`; ret.
4. If overwrite: `MultiBlockManager.DeregisterTrackedBlockDatas(AABB)`.
5. If **not** overwrite: `AddChunkSync(chunk)`; `NeedsRegeneration=true`; clear
   package chunk ref; ret.
6. If overwrite and existing chunk present: unload (`OnUnload`),
   `RemoveChunkSync`, `Reset`, `Chunk.read(data, u32=-1)`, `AddChunkSync` again.

### 3.2 NetPackageChunkRemove (ToClient, channel 1)
```text
chunkKey : i64      // WorldChunkCache key (packed x,z)
```

Process **IL=8**: `GameManager.RemoveChunk(chunkKey)`. Related
`NetPackageChunkRemoveAll` Process IL=8: `ChunkManager.RemoveAllChunks()`.


### 3.3 NetPackageMapChunks (ToClient, channel 1, compressed)

Minimap color tiles, not terrain. Produced by
`IMapChunkDatabase.GetMapChunkPackagesToSend` and appended in
`SendChunksToClients` when the observer has a `mapDatabase`
([world-chunks.md](../world/world-chunks.md) section 4.0).

**Metadata:** channel **1**, `Compress=true`, direction **ToClient** (2).

**`write` order (IL=109):**
```text
entityId     : i32
count        : u16   // number of map pieces that will follow
// per piece (only pieces whose UInt16[] length == 256 are written):
  chunkDbKey : i32   // IMapChunkDatabase.ToChunkDBKey
  colors     : u16 x 256
```

If any piece has length != 256, the writer logs a warning, decrements the planned
count, and **rewinds** the stream to rewrite the `u16` count after the loop
(so a bad piece is omitted without leaving a stale count).

**ProcessPackage (IL=26):** resolve player entity; `IMapChunkDatabase.Add(keys,
color arrays)` for minimap DB.

**`GetLength` (IL=24):** `4 + 8*chunkCount + 512*pieceCount` (entityId +
per-chunk key+pad estimate + 256 u16 colors). Not an exact wire length after
invalid-piece filtering.

**`Setup(entityId, List<int> chunks, List<ushort[]> mapPieces)`** copies both
lists.

**`ProcessPackage` (client, IL=26):** resolve `entityId` to `EntityPlayer`; if
that player has `ChunkObserver.mapDatabase`, call
`mapDatabase.Add(chunks, mapPieces)`.

**Producer (`MapChunkDatabase.GetMapChunkPackagesToSend`, IL=96):**

1. No-op (`null`) unless `bClientMapMiddlePositionUpdated` (set by map-position
   C2S path); then clear the flag.
2. Clear send lists. Convert `clientMapMiddlePosition` via `toChunkXZ`.
3. Scan a **17x17** window: offsets `dx,dz in [-8..+8]` (literal radius **8**).
4. For each key not yet in `chunksSent` and present in the fixed datastore:
   add db key + `UInt16[256]` colors; mark sent.
5. If any queued, `NetPackageMapChunks.Setup(playerId, toSendList, mapPiecesList)`.

`MapChunkDatabaseByRegion` (IL=123) is the same window under `m_regionsLock`,
looking up region+offset storage instead of the fixed DS.

**Related C2S:** `NetPackageMapPosition` (direction ToServer) carries
`entityId` + `mapMiddlePosition` and drives the middle-position update that
arms the next map send.


---

## 4. World state band

### 4.1 NetPackageWorldTime (ToClient)

**V3.5.0 b16:** `ProcessPackage` grows 9 to 12 IL
(`il/full-v3.5.0/_global/NetPackageWorldTime.il.txt:29`) and sets
`GameManager.clientReceivedWorldTimeFromServer = true` after applying the world
time; `GameManager.StartAsClient` resets the flag (IL 54 to 57,
`il/full-v3.5.0/_global/GameManager.il.txt:3011`). The wire fields are unchanged.

```text
worldTime : u64
```

### 4.2 NetPackageWorldInfo (join world descriptor)
`write` order:
```text
gameMode   : string
levelName  : string
gameName   : string
guid       : string
ppList present : bool
ppList     : PersistentPlayerList.Write (if present)
ticks      : u64
fixedSizeCC: bool
firstTimeJoin : bool
worldHashes : i32 count + count x { filename:string, hash:u32 }  // NOT a byte-length blob
worldDataSize   : i64
```

The leading `i32` on `worldHashes` is an **entry count**, not a byte length: the
`read` IL parses `count` then a `{ string filename, u32 hash }` pair per entry into
a `Dictionary<string,uint>`, then `worldDataSize:i64`. (The `write` side emits the
already-serialized dictionary bytes via `BinaryWriter.Write(byte[])`, but the count
prefix is inside that blob, so on the wire it reads as count + entries.) A clone that
treats the `i32` as a byte length desyncs the stream and misparses `worldDataSize`.

#### `fixedSizeCC` and client chunk provider (critical for terrain textures)

`fixedSizeCC` is applied to `ChunkCluster.IsFixedSize`. On the **client**
(`ChunkCluster/<Init>d__45`, provider id `NetworkClient=3`):

| `fixedSizeCC` | Client `IChunkProvider` | Local world data |
|---|---|---|
| **true** | `ChunkProviderDummy` | **No** DTM/splat load; chunks only from net |
| **false** | `ChunkProviderGenerateWorldFromRaw(bClientMode=true)` | Loads `dtm.raw`, `biomes.png`, **`splat*.png`** from local `Data/Worlds/<levelName>` |

**MicroSplat terrain floor:** when `World.IsSplatMapAvailable` (levelName not
empty/`Playtesting`), `VoxelMeshTerrain.ConfigureTerrainMaterial` binds
`_CustomControl0/1` from `FromRaw.splats[]`. With **Dummy**, those textures stay
null and the whole terrain mesh samples empty controls → **uniform grey clay**,
even when block type ids and density are correct.

**Spawn overlay (`XUiC_SpawnSelectionWindow.updateLoadState`):**

- `fixedSizeCC=true` → required CGO threshold **0** (overlay closes immediately).
- `fixedSizeCC=false` → required CGO ≥ `viewDist² − 10` (e.g. viewDist 7 → **39**).

Only **displayed** chunk game objects count (`GetDisplayedChunkGameObjectsCount`),
not chunks merely received. Mesh needs a ~2-chunk neighbor halo, so a stream
radius of 4 yields at most an inner **5×5 = 25** CGO and wedges the overlay at
25/39. Stream radius must be **≥6** (prefer match client viewDim, cap 8) so the
meshable core clears the gate.

**Clone guidance (Navezgane / stock maps with splats):** send `fixedSizeCC=false`
and stream a hole-free disk large enough for the CGO gate. Do **not** set
`fixedSizeCC=true` only to dodge the overlay: that kills splat loading and greys
the floor.

### 4.3 NetPackageWorldInitInfo (ToClient)
`write` order (both lists are count-prefixed; verified against `write` IL=57 /
`read` IL=58):
```text
eventPrefabs count : i32
  per entry        : PrefabInstance.Serializable.Write   // repeated count times
wallVolumes  count : i32
  per entry        : i32 (tuple Item1) + WallVolume.Write // repeated count times
```
There is **no separate trailing `dataLength`** (an earlier note listed one; the
read side reads only the two counts and their entries). `PrefabInstance.Serializable`
and `WallVolume` own their own field layout (dump locally with `tools/src/DumpType`).
The request form `NetPackageWorldInitInfoRequest` has an empty body (`write` IL=4).

---

## 5. Entity + gameplay band

### 5.0 NetPackageRequestToSpawnEntity (ToServer)

Client-authored spawn request (vehicle/turret/item place, falling tree, etc.).

```text
// body is only:
EntityCreationData.write(_bw, networkWrite=true)   // same codec as 5.1
```

- Direction **ToServer** (1). Channel base **0**.
- `Setup` stores `ecd`; `ProcessPackage` calls
  `IGameManager.RequestToSpawnEntityServer(ecd)` when world non-null.

**`GameManager.RequestToSpawnEntityServer` (IL=37):**

1. If **not** server: re-wrap as this package and `SendToServer` (host client
   path).
2. If `entityClass` hash equals `"fallingTree"`: scan live entities for an
   existing `EntityFallingTree` at the same `blockPos`; **return without spawn**
   if found (dedupe).
3. `EntityFactory.CreateEntity(ecd)`.
4. If result is `EntityBackpack`: find matching `PersistentPlayerData` by
   `RefPlayerId`, `AddDroppedBackpack(entityId, pos, worldMinutes)`.
5. `World.SpawnEntityInWorld(entity)` (registers + NetEntityDistribution tracks;
   clients later get `NetPackageEntitySpawn` via interest).

This is the **C2S place/create** path. The S2C visual/create for remote clients
is still `NetPackageEntitySpawn` (5.1), not a direct echo of this package.

### 5.1 NetPackageEntitySpawn (ToClient)
Body is a single `EntityCreationData.write(writer, networkWrite=true)`. The body is
**three ordered sections**: an unconditional header, an `entityClass`-switched
middle, and a convergence tail. The middle switch is the part a clone gets wrong
most easily (verified against the `write` IL branch structure, not the flat
catalog).

**(1) Unconditional header (every entity, ends at `spawnerSource`):**
```text
readFileVersion : byte
entityClass     : i32
id              : i32
lifetime        : f32
pos.x, pos.y, pos.z : f32 x3
rot.x, rot.y, rot.z : f32 x3
onGround        : bool
BodyDamage.Write
stats present   : bool  (+ EntityStats.Write if present)
deathTime       : i16
bag present     : bool  (+ Bag.Write if present)
homePosition.x,y,z : i32 x3
homeRange       : i16
spawnerSource   : byte   // EnumSpawnerSource 0..4  <- header ENDS here
```

**(2) `entityClass`-switched middle (mutually exclusive; a plain zombie/NPC/animal
writes NONE of these).** The switch compares `entityClass` (an int, the
`EntityClass.list` hash) against static class ids:

| If `entityClass ==` | Writes | Note |
|---|---|---|
| `EntityClass.itemClass` | `belongsPlayerId:i32`, `clientEntityId:i32`, `itemStack.Write`, `sbyte(0)` | dropped-item entity, then **jumps straight to the tail** (skips all rows below) |
| `EntityClass.fallingBlockClass` | `blockValues[0].rawData:u32`, `textureFullArrays[0].Write` | single falling block |
| `EntityClass.fallingBlocksClass` | `blockValues.Length:i32`, then `count x rawData:u32`, then `count x Vector3i`, then `count x TextureFullArray` | multi-block, see the shared-count note below |
| `EntityClass.fallingTreeClass` | `blockPos:Vector3i` (`StreamUtils.Write`), `fallTreeDir:Vector3` (`StreamUtils.Write`) | falling tree |
| `EntityClass.playerMaleClass` or `playerFemaleClass` | `holdingItem` (`ItemValue.Write`), `teamNumber:u8`, `entityName:string`, `skinTexture:string`, `playerProfile` present:`bool` (+ `PlayerProfile.Write`) | player character |
| anything else (zombie, animal, NPC, vehicle, ...) | nothing | goes straight to the tail |

**Shared-count trap (fallingBlocks).** The multi-block branch writes **one**
`i32` length and then **three** arrays: `blockValues` (`u32` each),
`blockPositions` (`Vector3i` = 3x `i32` each), and `textureFullArrays`
(`TextureFullArray.Write` = exactly one `i64` each, its loop bound is the literal
1). No second length is emitted, and `EntityCreationData.read` allocates all three
arrays from that same value without reading another `Int32`. A clone must treat the
three arrays as the same length; writing a length before the positions or textures
desyncs the stream. The single-block `fallingBlockClass` branch has no count at all:
it is just `rawData:u32` then one `i64`.

**(3) Convergence tail (every entity):**
```text
entityData    : u16 length + bytes[]     // serialized extra blob (usually empty)
traderData present : bool  (+ TraderData.Write)
if networkWrite:                          // true for NetPackageEntitySpawn
    sleeperPose : byte
    isSleeper   : bool
    spawnById   : i32
    spawnByName : string
    spawnByAllowShare : bool
    headState   : byte
    overrideSize / overrideHeadSize : f32 x2
    isDancing   : bool
    if isSleeper:                         // ONLY when isSleeper is true
        isSleeperPassive : bool
// the junk-drone extras are OUTSIDE the networkWrite guard:
if entityClass == EntityClass.junkDroneClass:
    belongsPlayerId : i32
    orderState      : i32
// FINAL, every entity (after the junk-drone block, no guard):
stressAmount : f32
// (write always emits it; read only consumes it when readFileVersion >= 36)
// V3.2.0 tail additions (after stressAmount):
requestedBy : i64       // write always emits (Int32 field, conv.i8 before Write(Int64)); read consumes only when readFileVersion >= 37
requestKey : bytes[16]  // Guid.ToByteArray(); read consumes only when readFileVersion >= 37
```

The `requestedBy`/`requestKey` pair (V3.2.0 new) correlates a server-side
requested spawn with the client: `GameManager.SpawnEntityServer(ecd)` /
`RequestToSpawnEntityServer` set them, and the server confirms the created
entity with `NetPackageConfirmSpawnEntity` (see §5.1b), which the client routes
to `EntityPlayerLocal.HandleRequestedEntitySpawn(key, entity)`.

Two gating details a clone must honour (both cost stream sync if missed):
`isSleeperPassive` is written **only when `isSleeper` is true** (`brfalse` at
IL_03B2 skips it), and the trailing `belongsPlayerId` + `orderState` pair is
**junk-drone-only and sits after the `networkWrite` block**, not inside it (the
`networkWrite` guard at IL_033F jumps to the same junk-drone test at IL_03C5).
Writing `isSleeperPassive` unconditionally adds a phantom byte to every non-sleeper
spawn; writing `belongsPlayerId` for every entity adds four, and omitting
`orderState` truncates drone spawns.

So `belongsPlayerId`/`clientEntityId`/`itemStack` are **item-entity fields, not
header fields**; a zombie spawn writes header + tail with the middle empty. The flat
per-write sequence in
[`../inventories/netpackage-bodies.md`](../inventories/netpackage-bodies.md) is the union
of all branches; use the switch above for the real per-class body. (Cross-checked
against the [zdtd](../../../zdtd-server/docs/) clone's zombie spawn, which correctly writes the
empty middle.)

### 5.1.1 Wire envelope and client process

`NetPackageEntitySpawn` extends `NetPackageEntityTargeted`:

```text
// NetPackageEntityTargeted.write then ECD:
entityId : i32     // Setup copies EntityCreationData.id
// then EntityCreationData.write(_bw, networkWrite=true)  // full body in 5.1
```

- Direction **ToClient** (2). Channel inherits base **0** (not channel 1).
- `Setup(EntityCreationData)`: `NetPackageEntityTargeted.Setup(es.id)` + store `es`.
- Sole Setup caller: `NetEntityDistributionEntry.getSpawnPacket` (entity
  replication first-seen path).

**`ProcessPackage` (IL=60):**

1. No-op if world null.
2. If **not** server and `es.clientEntityId != 0`: for each local player whose
   `entityId == es.belongsPlayerId`, call
   `World.ChangeClientEntityIdToServer(clientEntityId, es.id)` and **return**
   (id remap only; no second create).
3. Else: `world.entityAsyncManager.StartCreateEntity(es, callback)` (async
   factory; callback owned by a display-class closure).

So S2C spawn is **async create**, not a synchronous `EntityFactory.CreateEntity`
on the package thread. The ECD body layout remains the clone-critical surface
(section 5.1 header/middle/tail).

### 5.1.2 NetPackageConfirmSpawnEntity (ToClient, V3.2.0 new)

Server→client ack for the requested-spawn path (paired with
`EntityCreationData.requestedBy`/`requestKey`, §5.1 tail). Direction **ToClient**
(2). Write IL=14 / read IL=19 / Process IL=24 / GetLength=20.

```text
createdEntityId : i64     // Int32 field, conv.i8 before Write(Int64)
key : bytes[16]           // Guid.ToByteArray()
```

**Client `ProcessPackage`:** null world → ret; resolve primary local player and
`world.GetEntity(createdEntityId)`; if both non-null call
`EntityPlayerLocal.HandleRequestedEntitySpawn(key, entity)` (V3.2.0 new), which
correlates the pending client-side spawn request with the created entity.

### 5.2 NetPackageEntitySpawnResponse (ToClient)

Does **not** override `get_PackageDirection` (inherits base); body is a pure
**client inventory ack** after server accepted/rejected a place-spawn. Write IL=12.

```text
success   : bool
itemValue : ItemValue.Write
```

**Client `ProcessPackage` (IL=153)** (local primary player only): classifies the
item by tags `vehicle` / `drone` / `turretRanged|turretMelee`. On **success**:
clear matching `ItemActionSpawnVehicle` / `ItemActionSpawnTurret` preview when
the holding item matches, `Inventory.DecItem` by 1, play `placeblock`. On
**failure**: tooltip `uiCannotAddVehicle` / `uiCannotAddDrone` /
`uiCannotAddTurret`. Server authority for the place still lives on the
placement / `RequestToSpawnEntity` path; this package never mutates world state
on dedicated (no server Process branch).

### 5.2.1 NetPackageEntityLookAt (ToClient)

Write IL=22 / Process IL=31 / direction **ToClient** (`ldc.i4.2`).

```text
// NetPackageEntityTargeted base:
entityId : i32
// then int-truncated look-at world position:
lookAt.x : i32   // (int)Vector3.x
lookAt.y : i32
lookAt.z : i32
```

Sender (**`EntityAlive::SetLookPosition`**, IL=30, re-verified 2026-08-21):
stores the new look and returns unless it moved past the **0.0016 sqr-delta
gate** (0.04 blocks), then
`World.entityDistributer.SendPacketToTrackedPlayers(entityId, primaryPlayerId,
pkg, false)` - a broadcast to tracking players, not a full-server broadcast.
Called by the AI when an entity acquires/keeps a target, so combat zombies
track the player's head. Process: resolve `EntityAlive` by id; if
`emodel.avatarController` present, `AvatarController.SetLookPosition
(lookAtPosition)`. Cosmetic aim/look only; no sim authority.

### 5.3 NetPackageHoldingItem (ToClient)
```text
entityId         : i32
holdingItemStack : ItemStack.Write
holdingItemIndex : byte
```

Server-side carrier for the same three fields (not a NetPackage): 
`EntityNetworkHoldingData` holds `m_HoldingItemStack` + `m_HoldingItemIndex` on the
entity before `NetPackageHoldingItem.Setup` fans them to observers.

### 5.4 NetPackagePlayerInventory
```text
inventoryPresent : bool (+ Inventory blob)
bagPresent       : bool (+ Bag blob)
equipmentPresent : bool (+ Equipment blob)
dragPresent      : bool (+ ItemStack.Write)
```

Blob framing and per-blob contents: §1.5.4. Each present flag guards one
length-prefixed blob; the drag-and-drop item is still a single
`GameUtils.WriteItemStack` element.

**ProcessPackage (IL=36):** stores the blobs into `Sender.latestPlayerData`
(`PlayerDataFile.inventoryData` / `bagData` / `equipmentData` and
`dragAndDropItem`) and sets `bModifiedSinceLastSave = true` (server-side
inventory snapshot for save, not live entity mutate).

Also related: `NetPackagePlayerInventoryForAI` Process IL=23 ->
`AIDirector.UpdatePlayerInventory(entityId, bag/belt lists)` for smell/threat.


### 5.5 Entity motion package family (ToClient / Both)

Selection thresholds live in [network.md](../network/network.md) section 2 (encoded
`EncodePos` space). Inheritance:

```text
NetPackageEntityTargeted
  NetPackageEntityPosAndRot          // absolute float pos/rot
    NetPackageEntityTeleport         // same wire; different ProcessPackage
  NetPackageEntityRotation           // encoded rot or quaternion
    NetPackageEntityRelPosAndRot     // rotation + i16 dPos + onGround + steps
  NetPackageEntityVelocity           // bAdd + motion f32x3
  NetPackageEntityAliveFlags         // u16 bitfield
```

#### 5.5.1 `NetPackageEntityPosAndRot` (write IL=76)

```text
entityId : i32          // EntityTargeted
pos.x,y,z : f32 x3      // absolute world position
bUseQRotation : bool
if !bUseQRotation:
  rot.x,y,z : f32 x3    // euler degrees
else:
  qrot.x,y,z,w : f32 x4
onGround : bool
```

`Setup(Entity)` copies `position`, `rotation`, `qrotation`, `onGround`,
`IsQRotationUsed()`.

`ProcessPackage` (IL=61): `ValidEntityIdForSender`; skip if attached main entity
is local primary player; set `entity.serverPos = EncodePos(pos)`;
`SetPosAndRotFromNetwork` / `SetPosAndQRotFromNetwork` with **3** update steps;
set `onGround`.

#### 5.5.2 `NetPackageEntityTeleport` (extends PosAndRot)

- **No own `write`**: inherits PosAndRot body (`Setup` calls base Setup).
- `GetLength` returns literal **20** (hint only; actual length follows PosAndRot).
- `ProcessPackage` (IL=60): same id checks; `serverPos = EncodePos(pos)`;
  `SetPosAndRotFromNetwork(pos, rot, steps=0)`; then hard
  `SetPosition(pos,true)`, `SetRotation(rot)`, `SetLastTickPos(pos)`,
  `onGround`. Missing entity logs `Discarding ... for entity Id=`.

Use for large encoded jumps (±256+); client snaps rather than interpolates.

#### 5.5.3 `NetPackageEntityRotation` (write IL=54)

```text
entityId : i32
bUseQRotation : bool
if !bUseQRotation:
  rot.x,y,z : i16 x3    // EncodeRot units (rot*256/360)
else:
  qrot.x,y,z,w : f32 x4
```

#### 5.5.4 `NetPackageEntityRelPosAndRot` (write IL=30)

Extends Rotation write, then:

```text
// after Rotation body:
dPos.x,y,z : i16 x3     // encoded delta (1/32 block)
onGround : bool
updateSteps : i16
```

`ProcessPackage` (IL=94): `serverPos += dPos`; world pos = `serverPos / 32`;
decode rot as `(rot_i * 360) / 256`; apply with `updateSteps` via
`SetPosAndRotFromNetwork` / Q variant; set `onGround`. Same attached-primary skip.

#### 5.5.5 `NetPackageEntityVelocity` (write IL=23)

```text
entityId : i32
bAdd : bool
motion.x,y,z : f32 x3   // Setup clamps each axis to [-8, 8]
```

Sender (re-verified 2026-08-21): `NetEntityDistributionEntry` sends it to
tracking players when `shouldSendMotionUpdates` is set - the entity's current
`motion` with `bAdd=false` (the package replaces, not adds). zdtd streams the
vertical component for falling/jumping zombies, delta-gated.

#### 5.5.6 `NetPackageEntityAliveFlags` (write IL=8)

```text
entityId : i32
flags : u16
```

Bit packing from `Setup` (IL=91), OR into flags:

| Bit | Value | Source |
|---:|---:|---|
| 2 | 4 | `AimingGun` |
| 3 | 8 | `Spawned` |
| 4 | 16 | `Jumping` |
| 5 | 32 | `IsBreakingBlocks` |
| 6 | 64 | `IsAlert` |
| 7 | 128 | inventory flashlight on |
| 8 | 256 | `IsGodMode` |
| 9 | 512 | `IsCrouching` |

**ProcessPackage (IL=109):** `ValidEntityIdForSender(entityId)`; resolve
`EntityAlive`; apply bits:

| Bit | Setter |
|---:|---|
| 4 | `AimingGun` |
| 8 | `Spawned` |
| 16 | `Jumping` |
| 32 | `IsBreakingBlocks` |
| 256 | `IsGodMode.Value` (DataItem) |
| 512 | `Crouching` |
| 64 | `bReplicatedAlertFlag` **only if** `isEntityRemote` |
| 128 | `Inventory.SetFlashlight` |

On **server**, rebroadcast `Setup(entity)` (`_range` **192**, sender excluded).

### 5.6 `NetPackagePlayerData` (ToServer)

Periodic client save of local player blob (not the join ECD).

```text
// body:
PlayerDataFile.WriteNetwork(writer)   // full player file network codec
```

- Direction **ToServer** (1).
- `Setup(EntityPlayer)`: `new PlayerDataFile().FromPlayer(player)`.
- `ProcessPackage`: `ValidEntityIdForSender(playerDataFile.id)`; then
  `GameManager.SavePlayerData(Sender, playerDataFile)`.

Disk layout of `PlayerDataFile` (`ttp\0` + version **59**) is in
[save-region.md](../world/save-region.md) section 1.3; this package is the C2S transport
only (`WriteNetwork` = `Write` + `PlayerMetaInfo`).

### 5.7 NetPackageWaypoint (ToClient / ToServer, party waypoint invites)

`write` IL=17, `read` IL=17 (both call `Waypoint.Read(_br, version=7)`), body:

```text
Waypoint (version 7, all version-gated fields present) :
  pos                  : Vector3i (3 x i32)     // StreamUtils.Write
  icon                 : string                 // "" when null
  name                 : AuthoredText           // bool present; if true:
                                                //   string text
                                                //   PlatformUserIdentifierAbs.ToStream(,false)
  bTracked             : bool
  hiddenOnCompass      : bool                   // version > 2
  ownerId              : PlatformUserIdentifierAbs.ToStream(,false)   // version > 1
  lastKnownPositionEntityId : i32               // version > 1
  bIsAutoWaypoint      : bool                   // version > 3
  bUsingLocalizationId : bool                   // version > 3
  inviterEntityId      : i32                    // version > 4
  hiddenOnMap          : bool                   // version > 5
  lastKnownPositionEntityType : i32             // version > 6
                                                    // eLastKnownPositionEntityType
                                                    //   None=0/Vehicle=1/Drone=2/Animal=3
inviteMode             : u8                     // EnumWaypointInviteMode Friends=0/Everyone=1
inviterEntityId        : i32
```

`AuthoredText.ToStream` (IL=22): `bool present`; when present `string text` then
`PlatformUserIdentifierAbs.ToStream(author, false)`; a null instance writes a
lone 0 byte. `Waypoint.Read` version gates match every field above for 7.

**ProcessPackage (IL=29):** `ValidEntityIdForSender(inviterEntityId)`; on the
server, `GameManager.WaypointInviteServer(waypoint, inviteMode, inviterEntityId)`
(IL=164): clones the waypoint and clears `bTracked`, then for
`inviteMode == Friends` (0) iterates every world player and relays to those
whose `PersistentPlayerData.IsAlly` (AllyStore on primary ids) matches the
inviter, skipping the inviter; for `Everyone` (1) relays to all players.
The relay sends `NetPackageWaypoint.Setup(waypoint, inviteMode,
inviterEntityId)` (which sets the waypoint's `inviterEntityId` too) via
`SendPackage(..., onlyClientsAttachedToAnEntity=false, -1, -1, -1, null,
range=192, false)` - the 192 is a range filter with no anchor, i.e. an
unfiltered per-target send. The client applies the invite locally
(`WaypointInviteClient`); local waypoint creation never hits the server
(waypoints are client-local; only invites do).

### 5.8 NetPackageGameMessage (ToClient / ToServer, game announcements)

`write` IL=17, `read` IL=13, body:

```text
msgType          : u8      // EnumGameMessages
                          //   PlainTextLocal=0, EntityWasKilled=1,
                          //   JoinedGame=2, LeftGame=3, ChangedTeam=4, Chat=5
mainEntityId     : i32
secondaryEntityId: i32
```

Client senders (GameManager.GameMessage, IL=61): EntityAlive.OnEntityDeath
when `isGameMessageOnDeath` (EntityWasKilled, main = the dead entity,
secondary = entityThatKilledMe if an EntityPlayer), EntityAlive.set_TeamNumber
(ChangedTeam), ConnectionManager.DisconnectClient (LeftGame), plus the
JoinedGame/Chat forms.

**Server relay (GameManager.GameMessageServer IL=51 ->
FinishGameMessageServer IL=69):** resolves the main entity's display name
(player display name, else localized entity name, else `xuiChatServer`),
fires the interruptible `ModEvents.GameMessage` hook, and unless a mod
handled it broadcasts `NetPackageWaypoint`-style unfiltered `SendPackage` of
`NetPackageGameMessage.Setup(msgType, mainEntityId, secondaryEntityId)` to
every client - including the sender, whose client displays it via
`ProcessPackage -> DisplayGameMessage` (the local send displays nothing).
A verbatim relay of the 9-byte body is byte-identical to the stock rebuild.

### 5.9 NetPackageSoundAtPosition (ToClient / ToServer, positional audio)

`write` IL=25, `read` IL=21, body:

```text
pos          : Vector3 (3 x f32)   // StreamUtils.Write
audioClipName: string
mode         : u8                  // UnityEngine.AudioRolloffMode
                                   //   Logarithmic=0, Linear=1, Custom=2
distance     : i32
entityId     : i32
```

`volumeScale` is a **Setup-only** field and never crosses the wire: both
`write` (IL=25, stops after entityId) and `read` (IL=21, stops after
entityId) omit it, so a client-side receiver sees the field default 0.0
(the wire-body extractor agrees: 5 wire fields). Pinned 2026-08-27.

`ProcessPackage` (IL=36): server side calls
`GameManager.PlaySoundAtPositionServer(pos, clip, mode, distance, entityId,
volumeScale)` (IL=60). The dedicated-server branch re-broadcasts
`NetPackageSoundAtPosition.Setup(...)` via `SendPackage(pkg, false, -1,
entityId, -1, null, 192, false)` - `allButAttachedToEntityId = entityId`, so
**every client except the owning player** hears the sound (the owner already
played it locally through `PlaySoundAtPositionClient`). The `distance` field
drives the receiving client's rolloff (`Audio.Manager.Play(pos, clip,
distance, ...)`), not the fan-out. On non-dedicated hosts the method also
plays locally and feeds `AIDirector.NotifyNoise`; on a dedicated server the
C2S relay does not add AI noise (pinned 2026-08-26: `PlaySoundAtPositionServer`
IL=60's `IsDedicatedServer` branch skips BroadcastPlay + NotifyNoise; the
dedi evaluates noise only for sounds it plays itself: explosions, mines,
animals, minibike via `Audio.Manager.SignalAI` / `GameManager.explode`, see
entity-ai.md "Dedicated-server emission map"). A verbatim relay excluding
that entity's client is byte-identical to the stock rebuild.

### 5.10 NetPackageEntityAwardKillServer (ToServer, kill-credit report)

`write` IL=12, `read` IL=9, body:

```text
killerEntityId : i32
killedEntityId : i32
```

Sender: `GameManager.AwardKill(killer, killedEntity)` (IL=27), called from
`EntityAlive.OnEntityDeath` (IL=146) when `isGameMessageOnDeath` and the
killer is the local player. `ProcessPackage` (IL=24) on the server:
`World.GetEntity(killerEntityId) is EntityPlayerLocal` and
`GetEntity(killedEntityId) is EntityAlive`, then
`QuestEventManager.EntityKilled(killer, killed)`.

**Stock credit flow:** the server's kill credit is routed through the client -
the server sends `SharedKillClient` to the killer, whose client displays the
XP tooltip, calls `QuestEventManager.EntityKilled` locally for the journal,
and reports the kill back via this package so the server journal credits it.
A server that credits kill objectives authoritatively at the death path must
treat this package as a redundant echo (applying it double-credits); the
deduplicated server-side credit makes it a validated no-op.

### 5.11 NetPackageParticleEffect (ToClient / ToServer, particle relay)

`write` IL=20, `read` IL=20, body:

```text
ParticleEffect.Write            // ParticleEffect::Write IL=47
  ParticleId            : i32
  pos                   : Vector3 (3 x f32)
  rot                   : Quaternion (4 x f32)
  color                 : Color32 (4 bytes)
  soundName             : string            // "" when null
  additionalHitSoundName: string            // "" when null
  volumeScale           : f32
entityThatCausedIt      : i32
forceCreation           : bool
worldSpawn              : bool
```

`ProcessPackage` (IL=30) on the server calls
`GameManager.SpawnParticleEffectServer(pe, entityId, forceCreation,
worldSpawn)` (IL=41). The dedicated branch re-broadcasts
`NetPackageParticleEffect.Setup(...)` via `SendPackage(pkg, false, -1,
entityId, -1, null, 192, false)` - `allButAttachedToEntityId = entityId`,
so every client except the causing entity's owner sees the effect (the
owner already spawned it locally). A verbatim relay excluding that
entity's client is byte-identical to the stock rebuild.

### 5.12 NetPackageEntityStealth (ToServer, stealth report)

`read` IL=9, body:

```text
id               : i32
cFIsCrouching    : u16
cFIsSmellData    : u16
cFIsEating       : u16
cFIsSheltered    : u16
cFIsAlert        : u16
data             : u16
cSmellRadiusMin  : i32
```

The client reports its stealth state for AI detection.
`ProcessPackage` (IL=92): `ValidEntityIdForSender(id)`, resolves the
entity (discards when not an EntityPlayer), and on the server applies
`PlayerStealth.SetSmellRadiusTarget(...)` from the packed flags. A server
that computes stealth authoritatively (crouch from movement frames, smell
from buffs) can treat the report as a redundant echo.

### 5.13 NetPackageQuestGotoPoint / NetPackageQuestTreasurePoint (ToServer)

`QuestGotoPoint` (`read` IL=43): traderId i32, playerId i32, questCode i32,
questTags (FastTags), position Vector2, size Vector3, difficulty u8,
GotoType u8, biomeFilterType u8, biomeFilter string. The client reports
reaching the goto marker; `ProcessPackage` (IL=312) validates the player is
at the point and completes the objective. A server that completes goto
objectives by proximity (each tick, radius^2 check against the quest
target/POI) can treat the report as a redundant echo.

`QuestTreasurePoint` (`read` IL=54): playerId i32, distance f32, offset
i32, treasureRadius f32, questCode i32, position Vector3i, useNearby bool,
treasureOffset Vector3, blocksPerReduction i32, ActionType u8. The client
reports treasure-dig progress (`QuestPointActions` SetTreasureContainerPosition
etc.); the fetch/treasure objectives complete through the client's
`QuestObjectiveUpdate` treasure_complete event on the same server. A server
that advances the fetch phase from that event can treat this package as a
redundant echo.

### 5.14 NetPackageEntityPhysics (ToServer, physics-master report)

`read` IL=74, body:

```text
cFlagIsMaster    : u16
cFlagIsCollided  : u16
cFlagOnGround    : u16
EntityId         : i32
Pos              : Vector3 (3 x f32)
QRot             : Quaternion (4 x f32)
Velocity         : Vector3 (3 x f32)
AngularVelocity  : Vector3 (3 x f32)
Flags            : u16
```

`ProcessPackage` (IL=87): resolves the entity, drops when it is not the
sender's physics master (`isPhysicsMaster`), and mirrors the reported
pos/rot/velocity. A server with authoritative movement, falling-block and
vehicle sims (broadcast PosAndRot / VehiclePositions / EntityVelocity) can
treat the report as a redundant echo.

**Remaining client-sent names without handlers, by scope (V3.2.0 b9):
mod API surface** (ModifyCVar, SetProp, SimpleRPC, Debug),
**EAC/encryption waivers** (EAC, EncryptionPublicKey, KeyExchangeComplete),
**creative/editor** (EditorUpdateVolume, WorldFolder),
**Twitch integration** (PlayerTwitchStats, TwitchAccess,
TwitchVoteScheduling, PlayerLaserSight),
**headless mesh** (DynamicMesh), and
**deferred cosmetic/depth** (DroneDataSync, DroneParticleEffect - junk-drone
companion state).

### 5.15 NetPackageEntityRagdoll (ToClient / ToServer, ragdoll impulse)

`write` IL=59, body:

```text
entityId    : i32
flags       : u8
if flags & 1:
  duration  : f32
  bodyPart  : i16      // EnumBodyPartHit
  forceVec  : Vector3 (3 x f32)
  forceWorldPos : Vector3 (3 x f32)
  hipPos    : Vector3 (3 x f32)
if flags & 2: mode     : u8    // EModelBase.RagdollMode
if flags & 4: state    : u8
```

Sender: the entity's owner client forces the local ragdoll
(`EModelBase.DoRagdoll`, IL=170; `EntityBuffs` buff triggers).
`ProcessPackage` (IL=56): resolves the entity, discards when not an
EntityAlive, then applies `DoRagdoll` / `SetRagdollState` server-side and
re-broadcasts via `NetEntityDistribution.SendPacketToTrackedPlayersAndTrackedEntity`
so observers see the impulse. A verbatim relay to the other clients (the
owner already ragdolled locally) matches the intent.


---

## 6. Building band

### 6.1 NetPackageSetBlock (ToServer/ToClient)
```text
persistentPlayerId present : bool (=0 in golden) (+ PlatformUserIdentifierAbs if 1)
blockChanges count : i16
blockChanges[count] : BlockChangeInfo.Write each
localPlayerThatChanged : i32
```

**BlockChangeInfo.Write** order:
```text
BlockValueRef.Write          // packed world block position + ref
changedByEntityId : i32
flags : byte                 // bit-packed: bChangeBlockValue, bChangeDensity,
                             //   bForceDensity, bUpdateLight, bChangeDamage, bChangeTexture
if bChangeBlockValue: BlockValue.Write
if bChangeDensity:    density : sbyte
if bChangeTexture:    TextureFullArray.Write
```

**ProcessPackage (IL=59):** `ValidUserIdForSender(persistentPlayerId)` +
`ValidEntityIdForSender(localPlayerThatChanged)`; if **server**,
`GameManager.SetBlocksOnClients(localPlayer, this)` (fan-out); if
`DynamicMeshManager.CONTENT_ENABLED`, per-change `ChunkChanged`; then always
`GameManager.ChangeBlocks(persistentPlayerId, blockChanges)`.

### 6.2 NetPackageSetBlockResponse (ToClient)
```text
response : u16    // eSetBlockResponse: 0 Success, 1 PowerBlockLimitExceeded,
                  //                    2 StorageBlockLimitExceeded
```

**ProcessPackage (IL=28):** client tooltips only: response **1** ->
`uicannotaddpowerblock`; **2** -> `uicannotaddstorageblock`; success is no-op.

---

### 6.9 NetPackageWaterSimChunkUpdate (ToClient)

Jobified water sim stream ([light-mesh-water.md](../world/light-mesh-water.md) section 4).
Direction **ToClient** (2).

**Outer wire (`write` IL=15):**
```text
sendLength : i32
sendBytes  : sendLength bytes   // prebuilt payload
```

**Inner payload** (built by Setup/AddChange/Finalize, then copied to `sendBytes`):
```text
chunkX : i32
chunkZ : i32
count  : i32                    // rewritten in FinalizeSend at lengthStreamPos
// count times:
  voxelIndex : u16              // local packed index
  mass       : u16              // WaterValue.Write = mass only
```

Pipeline:

1. `SetupForSend(Chunk)`: pool stream+writer; write X/Z; reserve count=0.
2. `AddChange(u16, WaterValue)`: write index + mass; `numVoxelUpdates++`.
3. `FinalizeSend`: seek to count slot, write `numVoxelUpdates`; copy stream to
   pooled `sendBytes`; free writer/stream.
4. `ProcessPackage` (client): read X/Z/count from pooled stream; for each entry
   `changeApplier.GetChangeWriter(key).RecordChange(index, WaterValue)`.

### 6.10 NetPackageWaterSet

Manual/console multi-cell set (not the continuous sim stream).

```text
senderEntityId : i32
count          : u16
// count times WaterSetInfo:
  worldPos     : Vector3i (via WaterSetInfo.Write)
  waterData    : WaterValue (mass u16)
```

**`ProcessPackage` (IL=29):** if server, rebroadcast package with bulk flags
**192** excluding sender (`SendPackage` entity exclude = senderEntityId); then
`ApplyChanges(ChunkCache)`: delayed regen start, per cell
`ChunkCluster.SetWater` + `World.HandleWaterLevelChanged`, delayed regen stop.

---

### 6.11 NetPackageDamageEntity

Authoritative damage event for clients (and some C2S external paths). Full field
order also in [protocol.md](../network/protocol.md) section 6.5; V3.2.0 b9 `write` IL=144
(V3.1.0 was IL=176).

```text
entityId : i32
flags : u32          // packed bitfield (V3.2.0; replaces 10 bools)
damageSrc : u8          // EnumDamageSource
damageTyp : u8          // EnumDamageTypes
strength : u16
hitDirection : u8
hitBodyPart : i16
movementState : u8
attackerEntityId : i32
dirV : f32 x3
blockPos : Vector3i
hitTransformName : string
hitTransformPosition : f32 x3
uvHit : f32 x2
KillXPScale : f32     // V3.2.0 new
damageMultiplier : f32
random : f32
bonusDamageType : u8
StunType : u8
StunDuration : f32
ArmorSlot : u8
ArmorSlotGroup : u8
ArmorDamage : u16
attackingItem present : bool (+ ItemValue.Write if true)
```

`flags` bit layout, from the `cFlags*` const fields on `NetPackageDamageEntity`
(each bit replaces the like-named V3.1.0 bool; `bIsDamageTransfer` was dropped
with no replacement bit):

| Bit | Mask | Value | Const | V3.1.0 bool |
|---:|---|---:|---|---|
| 0 | 0x001 | 1 | `cFlagsCanHitSpecialBodyParts` | `bCanHitSpecialBodyParts` |
| 1 | 0x002 | 2 | `cFlagsCrippleLegs` | `bCrippleLegs` |
| 2 | 0x004 | 4 | `cFlagsCritical` | `bCritical` |
| 3 | 0x008 | 8 | `cFlagsDismember` | `bDismember` |
| 4 | 0x010 | 16 | `cFlagsFatal` | `bFatal` |
| 5 | 0x020 | 32 | `cFlagsFromBuff` | `bFromBuff` |
| 6 | 0x040 | 64 | `cFlagsIgnoreConsecutiveDamages` | `bIgnoreConsecutiveDamages` |
| 7 | 0x080 | 128 | `cFlagsIgnorePartyShare` | `bIgnorePartyShare` |
| 8 | 0x100 | 256 | `cFlagsPainHit` | `bPainHit` |
| 9 | 0x200 | 512 | `cFlagsTurnIntoCrawler` | `bTurnIntoCrawler` |
| 10 | 0x400 | 1024 | `cFlagsTrapKillXP` | new in V3.2.0 |


`flags` bits: 0 canHitSpecialBodyParts, 1 CrippleLegs, 2 Critical, 3 Dismember,
4 Fatal, 5 FromBuff, 6 IgnoreConsecutiveDamages, 7 IgnorePartyShare, 8 PainHit,
9 TurnIntoCrawler, 10 TrapKillXP (new). Removed vs V3.1.0: `bIsDamageTransfer`
(bool). Wire-breaking between 3.1.0 and 3.2.0 peers.

`Setup(targetId, DamageResponse)` (IL=235 on V3.2.0, was 141) flattens
`DamageResponse` + nested `DamageSource` into those fields (including the new
`flags` packing and `KillXPScale`). `ProcessPackage` (**IL=226**, was 172):

1. Null world -> ret.
2. **Local-player early outs** (when primary local player exists and
   `entityId == primary.entityId`):
   - if `damageTyp == 15` -> ret (discard);
   - if `damageSrc == 0` and (`damageTyp == 1` or `damageTyp == 25`) and
     `attackerEntityId == -1` -> ret (discard self/ambient spam on local).
3. Resolve target entity; rebuild `DamageSource` (src/type/attacker/dir/
   hitTransform/uv/ignoreConsecutive/multiplier/bonus/item/blockPos/
   ignorePartyShare) and `DamageResponse` (strength/movement/hitDir/bodyPart/
   pain/fatal/critical/random/cripple/dismember/...).
4. `Entity.FireAttackedEvents(dr)` then `Entity.ProcessDamageResponse(dr)`.

Apply path owned by [combat-damage.md](../gameplay/combat-damage.md).

### 6.12 NetPackageTileEntity (V3.2.0 wire)

Live TE replication (not the chunk-blob type+body list).

**V3.1.0 change (from 3.0.1; unchanged on V3.2.0 b9):** added
`teBlockId:i32` after world pos; payload length widened from **u16** to **i32**
so TE blobs can exceed 64 KiB. Fields `MaxPackageSize`, `teBlockId` on the
package type. Verified IL write=27 / read=24 on live 3.1.0 and re-checked
against the 3.2.0 dump (identical).

```text
handle : u8             // Setup default 255 when omitted
teWorldPos : Vector3i
teBlockId : i32         // NEW in V3.1.0 (was absent)
payloadLen : i32        // V3.1.0 (was u16 on V3.0.1)
payload : payloadLen bytes   // TileEntity.write(network stream mode)
```

`Setup(te, streamMode[, handle])`: `te.ToWorldPos()`, write TE into pooled
stream via `TileEntity.write(writer, streamMode)`.

`ProcessPackage` (IL=103):

1. `World.GetTileEntity(teWorldPos)`; no-op if missing.
2. `SetHandle(handle)`.
3. Under lock on package stream: `te.read(reader, StreamModeRead)` with mode
   **2** if not remote world else **1**.
4. `NotifyListeners()`.
5. If server: `SetChunkModified()`; rebroadcast `NetPackageTileEntity.Setup(te,
   StreamModeWrite=2, handle)` with `_range` **192** and optional world-center
   position for interest.

Base TE network write omits disk-only heat-map time; see
[tile-entities-power.md](../gameplay/tile-entities-power.md) section 2.

### 6.13 Inventory transaction packages (removed in V3.3.0)

The whole server-authoritative container-transaction wire is gone in V3.3.0.
Removed together with the four packages: the `InventoryManager`,
`InventoryTransaction` and `TransactionalInventory` types, plus the
`ILockContext` / `LockTargetType` lock-context pair (§1.5.8). The previous
build's layout is preserved in `il/netpackages-v3.2.0/` and in the earlier
revision of this doc, not in the shipped V3.3.0 assembly.

What carries container contents now: the versioned `ItemStackGrid` serializer,
either inside a `NetPackagePlayerInventory` blob (§1.5.4) or in a tile-entity
stream. The old open question (who populated the `TransactionalInventory`
registry, and how the client learned a container's Guid key) is closed by
removal rather than by a decoded replacement path.

### 6.14 NetPackageExplosionInitiate (ToServer)

Client/server-placed explosives. `ProcessPackage` → `IGameManager.ExplosionServer(...)`.

**`GameManager.ExplosionServer` (IL=50):** optional air block at expl pos;
client forwards `NetPackageExplosionInitiate`; server if `_delay <= 0` calls
`explode(...)` else `StartCoroutine(explodeLater(...))`.

**`GameManager.explode` (IL=194):** `new Explosion` → `AttackBlocks` +
`AttackEntites`; copy `ChangedBlockPositions` into temp list; build
`ExplodeGroup` with `pos`, `radius=BlockRadius`, **`delay=3`**; for each change
that is air in the change list but still solid and `IsExplosionAffected` in
world, append `Falling{pos,bv}` to the group; if any fallings, push group onto
`explodeFallingGroups`. Local `ExplosionClient` (prefab + force + ChangeBlocks);
if Duration &gt; 0 set TemporaryObject life; wire `ExplosionDamageArea` buffs +
initiator; if AIDirector and not `IgnoreHeatMap`, `OnSoundPlayedAtPosition`
from AudioPlayer; if clients present, send `NetPackageExplosionClient`.

**`ExplosionData` struct (the blob behind these; Write IL=88 / Read IL=82):**

| Field | Wire | Note |
|---|---|---|
| `ParticleIndex` | i16 | the explosion particle effect id |
| `Duration` | i16 | float x10 on write, /10 on read |
| `BlockRadius` | i16 | float x20 on write, /20 (0.05) on read |
| `EntityRadius` | i16 | |
| `BlastPower` | i16 | |
| `BlockDamage` | f32 | |
| `EntityDamage` | f32 | |
| `BlockTags` | string | |
| `IgnoreHeatMap` | bool | skips the AI heat-map sound feed |
| `DamageType` | i16 | `EnumDamageTypes` |
| `damageMultiplier` | `DamageMultiplier` | nested Read/Write |
| `BuffActions` | u8 count + strings | null -> 0 |

`ToByteArray()` (IL=21) serializes through a pooled `PooledBinaryWriter`
over a `MemoryStream` - this is the blob stored in
`EntityClass.explosionData` and carried by the explosion packages, and the
`new ExplosionData(DynamicProperties, MinEffectController)` ctor builds it
from the block/item/entity XML (e.g. `ItemActionProjectile.Explosion`).

**`Explosion.AttackBlocks` damage model (IL=553):** the causer resolves to
an `EntityAlive` (for `PersistentPlayerData` + `GetBlockDamageScale`). The
effective radius is
`CeilToInt(max(0.01, GetValue(passive 21, itemValue, BlockRadius, causer,
explosionTag | itemClass.ItemTags)))`; when the center cell is terrain with a
non-terrain block above, `blockPos.y += 1` (the blast rises out of the
ground). The damage loop sweeps the **cubic** volume `[-radius, radius]^3`
around `blockPos.ToVector3Center()`; per cell it marches a ray toward the
cell (`dir = offset / |offset| * 0.51`), skipping air/water,
`StabilityIgnore` blocks, and cells already in `damagedBlockPositions`
(except the center once). Per damaged block:
`damage = max(1, GetValue(passive 19, itemValue, BlockDamage, causer, tags |
block.Tags))`, scaled by `causer.GetBlockDamageScale(block.isTerrain) + 0.5`
when a causer exists, with linear falloff
`damage * (1 - dist/radius) / (2*radius + 1)` where
`dist = max(0, |blockCenter - worldPos| - 0.5)` - blocks at the edge take a
fraction, the center takes the full scaled amount, and the `BlockTags` set
filters which blocks are touched.

**`Explosion.AttackEntites` model (IL=680):** `entityDamage` and
`EntityRadius` come from passives **20** / **21** over the source item; the
scan is `Physics.OverlapSphere(worldPos, radius, -538480653)`. Two target
classes: an **`Item`-tagged** collider resolves to an `EntityItem` (via
`RootTransformRefEntity` when needed) and, unless dead, is added to
`hitEntities` with an empty `DamageRecord`, `OnDamagedByExplosion()` and
`SetDead()` - the blast destroys item drops. An **`E_BP_`-tagged** collider
resolves through `GetHitRootTransform` to an `EntityAlive`, wakes it
(`ConditionalTriggerSleeperWakeUp`), and is gated by **line of sight**:
`Voxel.Raycast(world, ray(worldPos, dir), dist, 65536, 66, 0)` hitting a
block cancels the damage. The hit part picks an entity-class multiplier
(`Arms/Legs/Head/ChestExplosionDamageMultiplier` by the `E_BP_LArm/RArm/
LLeg/RLeg/Head` tags), and
`damage = entityDamage * partMult * (1 - dist/radius)` (linear falloff),
further scaled by passive **22** and gated at `>= 3`. Per-entity
`DamageRecord`s accumulate the part hits before the damage/buff application
in the tail of the method.

**`ExplodeGroupFrameUpdate` (IL=220):** reverse-iterate groups; each frame
`delay--`; when delay hits 0, process up to budget
`max(1, min(count, 20 * 0.73^count))` fallings: raycast down for ground;
`DropItemsOnEvent` prob **0.5**; if `ShowModelOnFall` spawn `fallingBlock` with
start velocity (horizontal clamp **0.6*18**, vertical random **-0.2..6** scale,
spin **2..15**); remove finished groups.

**`Explosion.AttackBlocks` (IL=553):** EffectManager-scaled `BlockRadius` (passive
21); optional BlockTags filter; walk blocks in radius; terrain Y adjust; damage
via block damage path into `ChangedBlockPositions`.

**`Explosion.AttackEntites` (IL=681):** EffectManager-scaled entity damage
(passive **20**) and radius (passive **21**); Physics overlap layer mask
`-538480653`; per hit transform tag → body-part multiplier
(`Legs`/`Head`/`ChestExplosionDamageMultiplier`, else 1); passive **22** scales
that mult; accumulate into `DamageRecord` dict (sum damage, union parts).

Apply pass: if `damage >= maxHealth * 0.1` or health already low path, build
`DamageSourceEntity` with `DismemberChance=0.5`, bodyParts from record;
`DamageEntity(src, (int)damage, false, 1)`. Near-center (`sqrMagnitude < 0.67`)
and random bands **0.6/0.85** feed stun/disorient flags (types **31** / **11**).

```text
worldPos : Vector3          // StreamUtils
blockPos : Vector3i
rotation : Quaternion       // StreamUtils
explosionBlobLen : u16
explosionBlob : bytes       // ExplosionData.ToByteArray()
entityId : i32
delay : f32
bRemoveBlockAtExplPosition : bool
item present : bool (+ ItemValue.Write)
```

Also summarized in [protocol.md](../network/protocol.md) section 6.6.

### 6.15 NetPackageExplosionClient (ToClient)

Authoritative blast FX + block change list for clients.

```text
center : Vector3
rotation : Quaternion
expType : i16
blastPower : u16
blastRadius : u16
blockDamage : u16
entityId : i32
changeCount : u16
// changeCount x BlockChangeInfo.Write
```

`ProcessPackage` → `IGameManager.ExplosionClient(...)`.

**`GameManager.ExplosionClient` (IL=51):** instantiate explosion prefab by index;
`ApplyExplosionForce.Explode`; if change list non-empty `ChangeBlocks`;
`QuestEventManager.DetectedExplosion`.

### 6.16 Stat / buff sync packages

#### `NetPackageEntityStatChanged` (extends EntityTargeted)

```text
entityId : i32
instigatorId : i32
enumStat : u8
value : f32
baseMax : f32
maxModifier : f32
```

`ProcessPackage` (**IL=88**): if target is primary local player and instigator
path fails validation, ret; `ValidEntityIdForSender` on entity; apply
`Stat.set_BaseMax/MaxModifier/Value` + `Changed`; if health-related fire
`EntityAlive.FireEvent`; when **remote world**, rebuild package and
`NetEntityDistribution.SendPacketToTrackedPlayersAndTrackedEntity`.

#### `NetPackageEntityStatsBuff`

```text
entityId : i32
dataLen : i32
data : dataLen bytes     // EntityBuffs.Write / Read blob
```

`Setup` can serialize live buffs if data null. `ProcessPackage` (**IL=76**):
pooled stream -> `EntityBuffs.Read`; on **server** rebroadcast Setup (`_range` **192**).

#### `NetPackageAddRemoveBuff` (id 3, V3.5.0 layout)

```text
entityId : i32
buffName : string
duration : f32
adding : bool
instigatorId : i32
instigatorPos : Vector3i (StreamUtils.Write / ReadVector3i)
instigatorItemName : string   // V3.5.0, trailing; null writes as String.Empty
```

Full delta, writer/consumer evidence and the mixed-build disconnect are in
§1.5.0. `read` (IL=29) and `write` (IL=36) add the trailing `ReadString` /
`Write` after `instigatorPos`
(`il/full-v3.5.0/_global/NetPackageAddRemoveBuff.il.txt:55-58`, `:89-96`).
`ProcessPackage` (IL=82) rebroadcasts the field on the server and converts an
empty string to null on the add path before `EntityBuffs.AddBuff` (lines
106-136, 160-170); the remove path ignores it (lines 173-180). The string is
stored in `BuffValue.InstigatorItemName` and is carried only by this package;
`BuffValue.Write` does not serialize it
(`il/full-v3.5.0/_global/BuffValue.il.txt:350-379`). It names the internal item
name (`XMLData.Item.ItemData.Name`) of the buff trigger's item, is set only by
`MinEventActionAddBuff` (`il/full-v3.5.0/_global/MinEventActionAddBuff.il.txt:197-198`,
`:222-223`), and supplies `PlayerDeathEventData.CauseOfDeathItemId` when
`EntityPlayer.Kill` has no item class on the damage source
(`il/full-v3.5.0/_global/EntityPlayer.il.txt:3102-3125`).

#### `NetPackagePlayerStats` (extends EntityTargeted)

```text
entityId : i32
EntityNetworkStats.write(...)
```

`Setup` fills `EntityNetworkStats` from entity. `ProcessPackage` (**IL=70**):
`ValidEntityIdForSender`; if not `EntityAlive` log discard; on server may stamp
sender name into network stats; `ToEntity` + `EnqueueNetworkStats`; server
rebroadcast Setup (`_range` **192**).

### 6.17 Social / admin / lock / quest spawn packages

Cross-links to family docs; wire verified this pass.

#### `NetPackageChat`

```text
chatType : u8
senderEntityId : i32
msg : string
msgSender : u8
bbMode : u8
recipientCount : i32
// recipientCount x i32 entity ids
```

Server `ProcessPackage` → `ChatMessageServer`; client → `ChatMessageClient`.
Routing is recipient-list based ([chat.md](../social/chat.md)).

#### `NetPackageConsoleCmdServer` / `Client`

See [console-commands.md](../admin/console-commands.md) section 3: server carries a single
`cmd` string; client carries `lineCount` strings + `bExecute`.

#### `NetPackageLockTarget` (V3.3.0, replaces `NetPackageLockRequest` / `Response`)

One package for both directions, opaque length-prefixed `LockManager` payload;
full layout in §1.5.1. `ILockContext` and `LockTargetType` are removed: each
target is `WorldAddress` (u8 tag + type-specific fields) plus a per-target
context written by `ILockTarget.OnLockRequestLocal` / `OnLockResponseServer`.

#### `NetPackagePartyActions` / `PartyData`

Already in [parties-factions.md](../social/parties-factions.md) section 3. Re-verified:
Actions write is `op:u8, invitedBy:i32, invited:i32, voiceLobbyId:string` (no
member array). Data write includes member id array.

**Process re-pin (2026-08-07):**

- `PartyActions` Process **IL=176**: switch on action enum (invite/accept/kick/
  leave/...); server uses `Party.ServerHandleAcceptInvite`, `AddPartyInvite`,
  client may `SendToServer` follow-ups; rebroadcast patterns that exclude the sender use `_allButAttachedToEntityId` and `_range` **192**.
- `PartyData` Process **IL=243**: server `PartyManager.GetParty`; client
  `CreateClientParty` / `UpdateMemberList`; join/leave audio + localization.

#### `NetPackageQuestEntitySpawn` (ToServer)

```text
entityType : i32          // -1 means resolve from gamestageGroup
gamestageGroup : string
entityIDQuestHolder : i32
```

`ProcessPackage` (**IL=37**): if `entityType == -1`, resolve random class from
`GameStageDefinition.GetStage(holder.PartyGameStage).GetSpawnGroup(0)` via
`EntityGroups.GetRandomFromGroup`; then
`QuestActionSpawnEnemy.SpawnQuestEntity(type, holderId, player)`.

### 6.18 Trader / quest packages

#### `NetPackageTraderData` (ToServer)

```text
isEntity : bool
if isEntity: entityId : i32 else tePosition : Vector3i
hasTraderData : bool (+ TraderData.Write)
```

`ProcessPackage` (**IL=50**): if server and `entityId != -1`,
`EntityTrader.TraderData.CopyFrom`; else resolve `TileEntityVendingMachine` at
`tePosition` and `CopyFrom` + `NotifyListeners` ([loot-economy.md](../gameplay/loot-economy.md)).

#### `NetPackageQuestObjectiveUpdate`

```text
senderEntityID : i32
questCode : i32
eventType : u8
blockPos : Vector3i
```

`ProcessPackage` (**IL=180**) switch on `QuestObjectiveEventTypes` (3 cases):

| eventType | Server | Client / local |
|---|---|---|
| 0 | Fan to each party member (HandlePlayer if local, else rebroadcast Setup with `_range` **192**) | `HandlePlayer` for primary |
| 1 | `QuestEventManager.FinishTreasureQuest(questCode, sender)` | (server-only path) |
| 2 | Fan party members with Setup that includes `blockPos` | `HandlePlayer` |

`HandlePlayer` (**IL=108**): find active quest by `questCode`; require distance
`<= 15` to sender; for incomplete treasure objectives call
`ObjectiveTreasureChest.AddToDestroyCount()`.

**Mirror semantics (verified 2026-08-22):** the client reports its own quest
progress events via this package (event 1 = the treasure container closed and
the objective completed, event 2 = a block was activated), the server applies
the event to the sender's journal AND fans it to the sender's party members
(events 0 and 2 rebroadcast the Setup; event 1 runs
`FinishTreasureQuest`), so a party's shared quest advances for every member.
A server with an authoritative journal that already applies the event to the
sender applies the same fan-out to members and re-sends the package to each
member's client for their local quest object.

#### `NetPackageQuestEvent`

```text
entityID : i32
prefabPos : Vector3
eventType : u8
// + type-dependent tail (write IL=205 / Process IL=368)
```

`ProcessPackage` (**IL=368**): large switch on `QuestEventTypes` (17 cases). Server
case 0 path: `QuestEventManager.CheckForPOILockouts` then rebroadcast Setup with
lockout reason mapping. Other cases touch quest holder entity / POI / shared
quest state (full case table: [quests-challenges.md](../content/quests-challenges.md) §8).

#### `NetPackageNPCQuestList`

```text
npcEntityID : i32
playerEntityID : i32
eventType : u8
// type-dependent: FetchList entries / removeIndex / POI vectors
```

`ProcessPackage` (**IL=180**): server populates `EntityTrader.activeQuests` via
`QuestEventManager.GetQuestList` / `PopulateActiveQuests` / `SetupQuestList`, then
`SendQuestPacketsToPlayer`. Client applies journal POI trader data.

Detail: [quests-challenges.md](../content/quests-challenges.md) section 8,
[npc-dialog.md](../content/npc-dialog.md).

#### `NetPackageGameEventRequest` / `Response` / `BossEvent`

- **Request wire** (`write` IL=83): `eventName:string`, `entityID:i32`,
  `extraData:string`, `tag:string`, `isTwitchEvent:bool`, `crateShare:bool`,
  `allowRefunds:bool`, `sequenceLink:string`, then `variables count:u8`
  (capped at **255** from the list length) + `count x (name:string,
  value:string)` tuples.
- **Request** Process **IL=211**: resolve target/requester entities; party
  membership check; `GameEventManager.HandleAction(...)`; reply
  `NetPackageGameEventResponse` (`_range` **192**).
- **Response** Process **IL=135**: switch on `ResponseTypes` ->
  `HandleGameEventDenied/Approved`, twitch party/refund, entity spawn/despawn/kill,
  blocks added, etc.
- **BossEvent** Process **IL=55**: switch -> `SendBossGroups`,
  `SetupClientBossGroup`, `UpdateBossGroupType`, `RemoveClientBossGroup`,
  `RemoveEntityFromBossGroup`, `RequestBossGroupStatRefresh`.

#### `NetPackageEntityWaypointList`

Process **IL=22**: primary local player only; sets vehicle + drone waypoints on
`WaypointCollection` from manager lists.

#### Ally packages

Already in [parties-factions.md](../social/parties-factions.md) section 5.2 (platform ids +
status/events).

### 6.19 Land claim, persistent players, sleeper, bloodmoon, GameStats

#### `NetPackageLandClaimRepair`

```text
blockPos.x,y,z : i64 x3
beginRepair : bool
```

`ProcessPackage` (**IL=33**): `GetTileEntity` → `TEFeatureAreaRepair` (null →
return). If `beginRepair`: **server only** `RepairAll(world, blockPos,
sender.entityId)`. Else (end repair): if TE owner equals local platform user,
`IsRepairing=false`. Detail: [server-lifecycle.md](../admin/server-lifecycle.md) section 6.

#### `NetPackagePersistentPlayerState` / `Positions`

State: `reason:u8` + `PersistentPlayerData.Write`. Positions: count + platform id
+ Vector3i map.

`ProcessPackage` (**IL=5**): `GameManager.PersistentPlayerLogin(ppData)`.

#### `NetPackageSleeperWakeup` / `Pose` / `PassiveChange`

Bodies (write IL sizes in parens; all ToClient, channel 0 default):

```text
NetPackageSleeperWakeup (IL=8):        entityId : i32
NetPackageSleeperPose (IL=12):         entityId : i32, pose : u8
NetPackageSleeperPassiveChange (IL=8): entityId : i32   (via NetPackageEntityTargeted base)
```

Send-side semantics (server, re-verified 2026-08-21 from
`EntityAlive.il.txt` / `SleeperVolume.il.txt` / `EntityZombieSleeper`):

- **Spawn** (`SleeperVolume::AddEnemyToWorld` IL=47): the volume's zombie
  spawns with `IsSleeperPassive = true`, `SetSleeper()`, and a client-side
  `TriggerSleeperPose(pose, false)`; the passive flag rides the EntitySpawn
  `EntityCreationData` so the client renders the sleeper lying down. Sleeper
  spawns are staggered by the volume's MinScript (max `TickSpawnCount` 2/tick,
  `SleeperVolume::Tick` IL=137).
- **Wake** (`EntityAlive::ConditionalTriggerSleeperWakeUp` IL=55): plays the
  wake pose, calls `EAIManager.SleeperWokeUp()`, and broadcasts
  `NetPackageSleeperWakeup(entityId)` (unreliable, toEntityId=-1). Fired by:
  volume Touch on player detection (`PlayerStealth.CanSleeperAttackDetect`,
  `SleeperVolume::Touch` IL=112), the wandering-countdown expiry (trigger 4),
  `EAISetNearestEntityAsTarget`, explosions (`Explosion` IL), vultures, and -
  critically - **any damage** (`EntityAlive::ProcessDamageResponseLocal`
  IL=903: `ConditionalTriggerSleeperWakeUp()` unconditionally, plus
  `World.CheckSleeperVolumeNoise` while still passive).
- **Stand-up** (`EntityAlive::SetSleeperActive` IL=26): clears
  `IsSleeperPassive` and broadcasts `NetPackageSleeperPassiveChange(entityId)`.
  `SleeperVolume::Touch` calls it for volume zombies that do NOT wake on
  trigger (the player is not detectable yet): they stand idle, then wake via
  the countdown. A zombie that wakes via `ConditionalTriggerSleeperWakeUp`
  keeps `IsSleeperPassive` set.
- **`NetPackageSleeperPose` is dead code in V3.2.0 b9**: no
  `GetPackage<NetPackageSleeperPose>` call exists anywhere in the dump; the
  sleep pose is carried by the EntitySpawn flags, not a pose package.

Client process: Wakeup Process (**IL=20**) resolves the entity and calls
`EntityAlive.ConditionalTriggerSleeperWakeUp()` (wake pose + `SleeperWokeUp`);
PassiveChange Process (**IL=21**) clears `IsSleeperPassive`.

#### `NetPackageBloodmoonMusic`

```text
IsBloodMoonMusicEligible : bool
```

Process **IL=14**: client music path via world fields (presentation).

#### `NetPackageGameStats`

```text
payloadLen : i16
payload : GameStats.Write of bPersistent PropertyDecls only
```

Process **IL=5**: starts `readStatsCo` coroutine to apply persistent stats.

#### QuestEvent type tails

Full 0..16 table: [quests-challenges.md](../content/quests-challenges.md) section 8.

### 6.20 Map, sign, deco, weather packages

#### `NetPackageWeather` (ToClient, write IL=53)

No count prefix. Both sides size the array from
`WeatherManager.biomeWeather.Count`. Per entry:

```text
biomeId : u8
groupIndex : u8
remainingSeconds : u8
param[0..n) : f32     // WeatherPackage.param length (5 finals on server path)
```

`ProcessPackage` is empty on dedicated (`ret`). Detail:
[weather-environment.md](../gameplay/weather-environment.md) section 3.

#### `NetPackageEntityMapMarkerRemove` (ToClient, write IL=24)

```text
removeByType : i32       // 0=by entityId, else by position
if removeByType==0: entityId : i32
else: position : Vector3
mapObjectType : i32      // EnumMapObjectType
```

`ProcessPackage` → `World.ObjectOnMapRemove` by id or position
([map-objects.md](../gameplay/map-objects.md)).

#### `NetPackagePOIWaypoint` (ToClient, write IL=31)

```text
operation : u8           // 0 Set, 1 Remove, 2 ClearAll
entityId : i32
// op 0: prefabInstanceId:i32, hiddenOnCompass:bool
// op 1: prefabInstanceId:i32
// op 2: (none)
```

#### `NetPackageSignDataRequest` / `Response` (bulk download, V3.3.0 unchanged bytes)

Request body empty (write IL=4). Request Process **IL=5**:
`SignDataManager.SendSignDataToClient(Sender)`. Response:

```text
isLastBatch : bool
dataLen : i32
data : dataLen bytes     // [i32 size marker][ (string libraryId, SignData.Read) x N ]
```

`ProcessPackage` → `SignDataManager.ProcessSignDataBatchReceived`
([signs.md](../gameplay/signs.md) section 4). Response is compressed
(`get_Compress` = 1). The byte layout is the same as V3.2.0; the V3.3.0 reader
uses `ReadExact(Span<byte>)`, and each `SignData` entry gained the version head
and sharing byte (§1.5.7).

#### `NetPackageSingleSignData` / `NetPackageSignDelete` (V3.3.0, single-sign edits)

Both are `Both`-direction and answer one sign at a time:
`SingleSignData` carries `libraryId:string` + `signBlobLen:i32` + the
`SignData.Write` blob, `SignDelete` carries `GlobalSignId` (libraryId string +
16 raw Guid bytes). Full layouts, server-side authorization gates and the
`SignSharing` field are in §1.5.2, §1.5.3 and §1.5.7. Bulk sync still uses the
`SignDataResponse` batch above.

#### `NetPackageDecoUpdate` (ToClient, write IL=19)

```text
firstPackage : bool
payloadLen : i32
payload : bytes          // DecoManager.Read stream
```

Client applies under lock via `DecoManager.Read(reader, int.MaxValue, firstPackage)`.
Process **IL=39**: pooled reader + `Monitor.Enter` on deco lock, then
`DecoManager.Read`.

### 6.21 Remaining wire packages (bulk residual close)

All packages below were missing from narrative docs while present in the
193-package census / [../inventories/netpackage-bodies.md](../inventories/netpackage-bodies.md).
Fields verified from `write` IL this pass unless noted. Direction uses
`NetPackageDirection` (0 Both, 1 ToServer, 2 ToClient) where re-checked.

#### Join spawn (name pin)

`NetPackageRequestToSpawnPlayer` (write IL=17): `chunkViewDim` i16 + `PlayerProfile.Write`.
Process path already in [protocol.md](../network/protocol.md) section 5 / RequestToSpawnPlayer narrative.

#### Entity lifecycle / motion extras

| Package | IL write | Wire (after base) | Process / notes |
|---|---:|---|---|
| `NetPackageEntityRemove` | 8 | `reason` (EnumRemoveEntityReason) | Process IL=24: log if missing; `World.RemoveEntity(id, reason)` |
| `NetPackageEntityCollect` | 12 | `entityId`, `playerId` | Process IL=51: `ValidEntityIdForSender(playerId)`; server rebroadcast (`_range` **192**) then `Entity.OnCollectServer(playerId)`; client `OnCollectLocal` |
| `NetPackageEntityPhysics` | 77 | flags + entityId + pos f32x3 + quat f32x4 + vel f32x3 + angVel f32x3 | Physics master broadcast |
| `NetPackageTeleportPlayer` | 56 | pos f32x3, rot f32x3, `onlyIfNotFlying` | Local player `TeleportToPosition` |
| `NetPackageEntityAttach` | 21 | `attachType:u8`, `riderId:i32`, `vehicleId:i32`, `slot:i16` | Process IL=104; `AttachType`: 0 AttachServer, 1 AttachClient, 2 DetachServer, 3 DetachClient (see §6.21.1) |
| `NetPackageEntityRagdoll` | 59 | entityId, flags, duration, bodyPart, forceVec, forceWorldPos, hipPos, mode/state | Process IL=56: `EModelBase.DoRagdoll` / `SetRagdollState` |
| `NetPackageEntityAddVelocity` | 12 | entityId, addVelocity Vector3 | Process IL=11: `IGameManager.AddVelocityToEntityServer` (`Entity.AddVelocity` IL=10: `motion += vel`, `SetAirBorne(true)`) |
| `NetPackageEntitySpeeds` | 17 | movementState, speedForward, speedStrafe | Process IL=37: if remote, `NetEntityDistribution.SendPacketToTrackedPlayers` |
| `NetPackageEntityStealth` | 12 | id, data | Process IL=92: server path + `EntityAlive.set_Crouching` |
| `NetPackageEntityAnimationData` | 29 | animationParameterData | Process IL=64: server rebroadcast + `AvatarController.SetAnimParameters` |
| `NetPackageEntitySetPartActive` | 20 | id, active, partName | Process IL=38: `Entity.SetTransformActive` |
| `NetPackageEntityPrimeDetonator` | 8 | id | Process IL=23: cast `EntityZombieCop` else log Discarding; `PrimeDetonator()` |
| `NetPackageSetAttackTarget` | 8 | m_targetId | Process IL=24: both entities as EntityAlive; `SetAttackTargetClient(target)` (cosmetic/AI client) |
| `NetPackageOwnedEntitySync` | 20 | ownerId, entityId, entityClassId, syncType | Process IL=34: `EntityAlive.AddOwnedEntity` / `RemoveOwnedEntity` |

#### Player / inventory / items

| Package | IL write | Wire | Notes |
|---|---:|---|---|
| `NetPackagePlayerEquipment` | 8 | `i32` blobLen + `Equipment` blob (`StreamModeWrite` 2 server / 1 client, §1.5.5) | Process IL=61: `Equipment.ReadInto` in `FromBlob` + server rebroadcast |
| `NetPackagePlayerSetBackpackPosition` | 39 | playerId, positions list | `SetDroppedBackpackPositions` |
| `NetPackagePlayerQuestPositions` | 30 | entityId, questPositions | C2S Process IL=24: sender-gated `QuestPositions.Clear() + AddRange` into the PPD cache; S2C via `Setup(entityId, ppd)` re-broadcast |
| `NetPackagePlayerTwitchStats` | 26 | twitchEnabled, twitchSafe, twitchVoteLock, twitchVisionDisabled, twitchActionsEnabled | Twitch integration flags |
| `NetPackagePlayerVendingMachine` | 28 | userId, x,y,z, removing | Vending access |
| `NetPackagePlayerLaserSight` | 19 | entityId, laserSightActive, laserSightPosition | Cosmetic aim |
| `NetPackageItemDrop` | 37 | itemStack, dropPos, initialMotion, randomPosAdd, lifetime, entityId, clientInstanceId, bDropPosIsRelativeToHead | Process IL=23: always `IGameManager.ItemDropServer(...)` (server apply path) |
| `NetPackageDropItemsContainer` | 42 | droppedByID, containerEntity, worldPos, items | Process IL=19: `DropContentInLootContainerServer` |
| `NetPackageItemActionEffects` | 52 | entityId, slotIdx (`SByte` in V3.3.0, was `Byte`), actionIdx, firingState, startPos, direction, userData | Process IL=42: server/client `ItemActionEffectsServer/Client` |
| `NetPackageItemReload` | 8 | entityId | Process IL=18: `ItemReloadServer` / `ItemReloadClient` |
| `NetPackageModifyCVar` | 21 | m_entityId, cvarName, value, operation | Process IL=26: server `EntityBuffs.SetCustomVar` |
| `NetPackageEntityAddExpClient` | 30 | entityId, xp, xpType, usedItem | Process IL=36: `Progression.AddLevelExp` with `_xpFromKill` / `_xpOther` tags |
| `NetPackageEntityAddExpServer` | (inherit) | same | Process IL=31: server `AddLevelExp` `_xpOther` path |
| `NetPackageEntitySetSkillLevelClient` | 16 | entityId, skill, level | Process IL=22: `ProgressionValue.set_Level` |
| `NetPackageEntitySetSkillLevelServer` | (inherit) | same | Process IL=26: server set_Level |
| `NetPackageEntityAwardKillServer` | 12 | EntityId, KilledEntityId | Process IL=24: `QuestEventManager.EntityKilled(killer, victim)` |
| `NetPackageEntityAddScoreClient` | 27 | entityId, zombieKills i16, playerKills i16, otherTeamNumber i16, conditions i32 | Process IL=25: `EntityAlive.AddScore(...)` |
| `NetPackageEntityAddScoreServer` | (inherit client fields) | same fields | Process IL=17: `IGameManager.AddScoreServer` |

#### World / blocks / volumes / power wires

| Package | IL write | Wire | Notes |
|---|---:|---|---|
| `NetPackageSetBlockTexture` | 24 | blockPos, blockFace, idx, playerIdThatChanged, channel | Process IL=46: always `SetBlockTextureClient`; server also rebroadcast Setup excluding sender (`_range` **192**) |
| `NetPackageAnimateBlock` | 24 | blockPosition, animParamater, animType, animationInteger, animationBool | Process IL=33 (client block animator) |
| `NetPackagePickupBlock` | 22 | blockPos, rawData, playerId, persistentPlayerId | Process IL=41: `ValidEntityIdForSender` + `ValidUserIdForSender`; server `PickupBlockServer`, remote `PickupBlockClient` |
| `NetPackageWallVolume` | 12 | id, wallVolume | Process IL=16: client `World.AddWallVolumeAt` / remove |
| `NetPackageWallVolumeRemove` | 8 | index | Process IL=11: client `World.RemoveWallVolumeAt` |
| `NetPackageChunkRemoveAll` | 4 | (base only) | Clear all streamed chunks on client |
| `NetPackageBiomeIntensity` | 8 | (base / small payload) | Biome intensity |
| `NetPackageWireActions` | 45 | `op:u8` (`WireActions`: SetParent=0, RemoveParent=1, SendWires=2), `tileEntityPosition`, `childCount:u8` + Vector3i list, `wiringEntityID:i32` (skip if SendWires) | Server: SetParent / RemoveParent on `PowerManager`; client SendWires -> `IPowered.SetWireData` (Process IL=163). Full path: [tile-entities-power.md](../gameplay/tile-entities-power.md) §3.6 |
| `NetPackageWireToolActions` | 17 | currentOperation, tileEntityPosition, entityID | Wire tool |
| `NetPackageSetProp` | 37 | m_persistentPlayerId, m_propChanges, m_localPlayerThatChanged | Prop/land edits |
| `NetPackageRegionMetaData` | 43 | X, Z, ChunksWithData pairs | Dynamic mesh region meta |
| `NetPackageHordeEvent` | 31 | m_event, m_maxDist (+ pos on package) | Process IL=30: local player only if `sqrMagnitude <= maxDist^2` -> `HandleHordeEvent` |

#### Chat / UI / audio / FX / misc

| Package | IL write | Wire | Notes |
|---|---:|---|---|
| `NetPackageSimpleRPC` | 12 | entityId, type (SimpleRPCType) | Process IL=17: `ValidEntityIdForSender`; `GameManager.SimpleRPC(id, type, true, world.IsRemote)` |

**`GameManager.SimpleRPC` (IL=59):** if `_bExeLocal` and entity alive: type 0 →
`ItemClass.OnHoldingItemActivated`; type 1 → `OnHoldingReset`. If not
`_bOnlyLocal`: remote world `SendToServer` package; server
`SendPacketToTrackedPlayers` (exclude self).
| `NetPackageSimpleChat` | 44 | msg, recipientEntityIds | Process IL=116: remote UI chat; server fans to recipient ClientInfos |
| `NetPackageSharedQuest` | (large) | SharedQuestData | Process IL=371: server `QuestShareServer` / client `QuestShareClient`; party journal remove/share |
| `NetPackageGameMessage` | 17 | msgType, mainEntityId, secondaryEntityId | Process IL=28: remote `GameMessageServer` else `DisplayGameMessage` |
| `NetPackageShowToolbeltMessage` | 12 | toolbeltMessage, sound | Process IL=18: local players HUD. **Sole sender `GameManager.ShowTooltipMP`** (IL=31): unicast (toEntityId=player) to a remote player, direct ShowTooltip for the local one; its only V3.2.0 b9 caller is the Homerun minigame event (HomerunData) - pickup notifications do NOT ride this package |
| `NetPackageCloseAllWindows` | 8 | _playerIdToClose | Process IL=21: server no-op path; client `CloseAllOpenModalWindows` |
| `NetPackageSoundAtPosition` | 25 | pos, audioClipName, mode, distance, entityId | Process IL=36: `PlaySoundAtPositionServer/Client` |
| `NetPackageParticleEffect` | 20 | pe, entityThatCausedIt, forceCreation, worldSpawn | Process IL=30: `SpawnParticleEffectServer/Client` |
| `NetPackageAudioPlayInHead` | 12 | `soundName:string`, `isUnique:bool` | Local head audio |
| `Audio.NetPackageAudio` | 53 | after EntityTargeted id: `soundGroupName:string` (empty if null), `play:bool`, `position:3xf32`, `playOnEntity:bool`, `occlusion:f32`, `volumeScale:f32`, `signalOnly:bool` | World/entity audio group |
| `LightManager/NetPackageLight` | 12 | `entityId:i32`, `lightLevel:f32` | Held/entity light level |
| `EntityFallingTree/NetPackageTreeFade` | 8 | `entityId:i32` | Tree fade/remove FX |
| `DroneWeapons/NetPackageDroneParticleEffect` | 12 | `ParticleEffect.Write` + `entityThatCausedIt:i32` | Drone beam/particle FX |
| `NetPackageEmitSmell` | 17 | EntityId, SmellName | Process IL=1: **empty ret** (wire residual / client stub) |
| `NetPackageQuestGotoPoint` | 52 | playerId, questCode, GotoType, x,y, size, difficulty, biomeFilterType, biomeFilter | Quest goto objective |
| `NetPackageDebug` | 34 | type, entityId, data | Debug channel |
| `NetPackageNetMetrics` | 28 | enable, duration, loop, content, csv | Net metrics capture |
| `NetPackageLobbyJoin` | 8 | serverLobbyId | Lobby join |
| `NetPackageLobbyRegisterClient` | 12 | lobbyId, overwriteExistingLobby | Lobby register |
| `NetPackageDiscordLobbySecret` | 12 | lobbyType, lobbySecret | Discord lobby (client social) |
| `NetPackageEditorAddVolumeFromClient` | 31 | addType, volumeType, startPos, size, prefabInstanceId, existingIndex | Prefab editor volume (editor) |

Packages with **empty or inherit-only** `write` on this assembly (body in base or
unused on dedi / thin process): `NetPackageEntityAddExpServer` (has Process IL=31),
`NetPackageEntitySetSkillLevelServer` (Process IL=26),
`NetPackageInventoryKeepOpen`, `NetPackagePlayerDisconnect` (Process IL=9: base
PlayerData then `GameManager.PlayerDisconnected`),
`NetPackageInfo`, `NetPackageMetrics`, `NetPackageLogger`, `NetPackageEntry`. Treat
inventory body dump as authoritative when present.

This section plus 5.x-6.20 closes the **narrative mention gap** for the remaining
census packages that matter on dedicated; exhaustive per-flag framing for every
conditional still lives in [../inventories/netpackage-bodies.md](../inventories/netpackage-bodies.md).

#### 6.21.1 `NetPackageEntityAttach` process (IL=104)

`AttachType` (u8): **0 AttachServer**, **1 AttachClient**, **2 DetachServer**,
**3 DetachClient**.

| Op | Behaviour |
|---|---|
| AttachServer (0) | Resolve rider + vehicle; if vehicle missing return; `FindAttachSlot` or `AttachToEntity(vehicle, slot)`; on success rebroadcast **AttachClient** (type 1) with resolved slot, `_range` **192** |
| AttachClient (1) | `rider.AttachToEntity(vehicle, slot)` local apply |
| DetachServer (2) | `rider.Detach()`; rebroadcast **DetachClient** (type 3) with vehicleId/slot = -1, exclude rider from fanout |
| DetachClient (3) | `rider.Detach()` |

#### 6.21.2 Process residuals closed this pass

| Package | Process IL | Authority note |
|---|---:|---|
| EntityCollect | 51 | Server `OnCollectServer` + rebroadcast; client local |
| ItemDrop | 23 | Always `ItemDropServer` |
| PickupBlock | 41 | Sender id + persistent user validation |
| SetBlockTexture | 46 | Client apply + server rebroadcast |
| SimpleRPC | 17 | Sender validation; `SimpleRPC(..., true, IsRemote)` |
| HordeEvent | 30 | Client range gate only |
| PrimeDetonator | 23 | `EntityZombieCop` only |
| SetAttackTarget | 24 | `SetAttackTargetClient` |
| EmitSmell | 1 | **No-op** on this assembly |
| EntityRagdoll | 56 | `DoRagdoll` / `SetRagdollState` |
| EntityAddVelocity | 11 | `AddVelocityToEntityServer` |
| EntitySpeeds | 37 | tracked-player rebroadcast when remote |
| EntityStealth | 92 | crouch + server path |
| EntityAnimationData | 64 | rebroadcast + `SetAnimParameters` |
| EntitySetPartActive | 38 | `SetTransformActive` |
| OwnedEntitySync | 34 | Add/RemoveOwnedEntity |
| PlayerEquipment | 56 | Apply + rebroadcast |
| PlayerQuestPositions | 24 | sender-gated Clear+AddRange into PPD marker cache; no sim consumer (client-rendered map markers) |
| ItemActionEffects / ItemReload | 42 / 18 | Server/Client split |
| ModifyCVar | 26 | server `SetCustomVar` |
| DropItemsContainer | 19 | `DropContentInLootContainerServer` |
| Sound/Particle/GameMessage | 36 / 30 / 28 | Server/Client presentation paths |
| WallVolume / Remove | 16 / 11 | client wall volume add/remove |
| AddScoreServer | 17 | `AddScoreServer` |
| CloseAllWindows | 21 | client modal close |

### 6.22 Dynamic mesh, POI around, nav, waypoints

#### `NetPackageDynamicMesh` (channel 1, compressed, Both)

Write IL=192 (extends DynamicMeshServerData):

```text
X : i32
Z : i32
UpdateTime : i32
// stream position reserved then:
PresumedLength : i32
bytes : PresumedLength          // mesh payload
// length cross-checks / debug logs in write body
```

Process (**IL=24**): if server, `DynamicMeshServer.ClientReadyForNextMesh` (ack).
If client and valid, `DynamicMeshManager.AddDataFromServer` then send empty ack package to
server. Detail: [dynamic-mesh.md](../world/dynamic-mesh.md).

#### `NetPackagePOIMetadataRequest` (C2S, V3.2.0)

Empty body (Setup/read IL=1, write only calls base). `get_PackageDirection` = 1.
Process (**IL=6**): `GameManager.GetDynamicPrefabDecorator().SendPOIMetadataToClient(Sender)`.
Replaces `NetPackagePOIAround` (removed in V3.2.0). Driven by
`DynamicPrefabDecorator.RequestWorldPOIMetadataFromServer()` on the client
(custom-POI metadata for LOD/trader rendering).
**Timing (live-observed 2026-08-28 against a zdtd server):** the client asks
during world creation, i.e. after `RequestToEnterGame` but before the
play-world phase; a server that drops the request in the pre-play phase can
stall a client that blocks on the response. A compliant server serves it
from the joined phase (like `SignDataRequest`) and answers with
`POIMetadataResponse` (compressed, channel 1).

#### `NetPackagePOIMetadataResponse` (S2C, V3.2.0)

`get_Compress` = 1, direction 2. Fields: `List<PrefabInstance.POIMetadata> metadatas`.

```text
count : i32
metadatas[count] : POIMetadata record
```

Each `POIMetadata` record (from `PrefabInstance.POIMetadata` read ctor IL=35):

```text
position : Vector3i (3×i32)   // boundingBoxPosition
size : Vector3i (3×i32)       // boundingBoxSize
rotation : u8
tier : u8                     // Prefab.DifficultyTier
traderArea : bool             // Prefab.bTraderArea
prefabName : string
tags : string                 // Prefab.Tags (Poi tag group)
questTags : string            // Prefab.GetQuestTags() (Global tag group)
```

Process on client feeds `DynamicPrefabDecorator.ProcessPOIMetadataReceived(...)`;
the server side populates it via `SendPOIMetadataToClient(ClientInfo)` from the
decorator's `poiPrefabs` + trader areas. Companion types added in V3.2.0:
`PrefabInstance.POIMetadata`, `World.GetTraderAreaOuterAt`,
`DynamicPrefabDecorator.GetTraderOuterAtPosition`.

#### `NetPackageNavObject`

```text
navObjectClass : string
name : string
position : Vector3
isAdd : bool
useOverrideColor : bool
overrideColor : Color32
usingLocalizationId : bool
entityId : i32
```

#### `NetPackageBossEvent`

```text
bossGroupID : i32
eventType : u8
bossGroupType : u8
entityID : i32
bossIcon1 : string
// SetupClient: minionCount + minionIDs
```

**`ProcessPackage` (IL=55)** switch on `eventType` → `GameEventManager`:

| eventType | action |
|---:|---|
| 0 | `SendBossGroups(sender.entityId)` |
| 1 | `SetupClientBossGroup(id, type, entityID, minionIDs, icon)` |
| 2 | `UpdateBossGroupType(id, type)` |
| 3 | `RemoveClientBossGroup(id)` |
| 4 | `RemoveEntityFromBossGroup(id, entityID)` |
| 5 | `RequestBossGroupStatRefresh(id, sender.entityId)` |

**`NetPackageBlockLimitTracking` Process (IL=11):** server logs discard; client
`BlockLimitTracker.UpdateClientAmounts(amounts)`.

**`NetPackageCloseAllWindows` Process (IL=21):** client-only; local player from
`_playerIdToClose` → `windowManager.CloseAllOpenModalWindows`.

**`NetPackageEmitSmell` Process (IL=1):** empty `ret` (no-op on this assembly).

#### `NetPackageEntityWaypointList`

```text
listType : i16
count : i32
// count x: entityOrKey:i32, position:Vector3
```

Used by vehicle/drone managers for multi-entity waypoint push.

#### `NetPackageWorldAreas` (trader-area push)

The trader protection areas are delivered to clients in one package
(`write` IL=31 / `read` IL=27):

```text
version : u8     // 1
count : i16
// count x: TraderArea.Write
```

`TraderArea.Write` (IL=111): `Position : Vector3i` (3 x i32), `PrefabSize :
Vector3i` (3 x i16), a protect-margin `Vector3i` (3 x sbyte), `u8`
teleport-volume count, then per volume 6 bytes (3 x sbyte position + 3 x u8
size); `GetReadWriteSize` (IL=10) = **21 + count*6**. `Setup(list)`
(IL=5) stores the list; `ProcessPackage` (IL=4) runs
`world.SetWorldAreas(list)` - the client replaces its trader-area set, which
is what the placement/repair/dump-water gates then consult.

### 6.23 Per-flag framing, conditional-heavy packages (write-IL verified)

All conditional-heavy packages from the census, with the exact branch framing
of their `write(PooledBinaryWriter)` body (IL offsets from
`il/full-v3.3.0/_global/`). **Verification status: all 35 rows
(16 conditional + 19 always-present).** The 2026-08-10 audit covered 37 rows
(18 conditional + 19 always-present); V3.3.0 removed three conditional rows
(`InventoryTransactionResponse`, `LockRequest`, `LockResponse`, all deleted
packages, §1.5.8) and added `NetPackagePlayerInventory` as a conditional row
(§1.5.4). The three added V3.3.0 packages and `NetPackagePlayerEquipment` are
not in either list: each writes one length-prefixed body with no branch
(§1.5.1, §1.5.2, §1.5.3, §1.5.5). Two
prior
confusions resolved: a `dup; brtrue;
pop; ldstr ""` pattern is **null-coalescing** (field always on the wire), not a
condition; and a conditional in `ProcessPackage` does not change the write
layout. Null-coalesced strings below are always-present.

**Genuinely conditional (field omitted from wire when condition false):**

| Package | write IL | Framing |
|---|---:|---|
| `NetPackageBossEvent` | 53 | `minionIDs` count + elements only when `eventType==1 (AddGroup)`; other eventTypes end after `bossIcon1` |
| `NetPackageConfigFile` | 25 | `name`; `dataLen:i32` (-1 when null); `data` bytes only when `data != null` |
| `NetPackageDiscordIdMappings` | 56 | flag `entityId > 0`: when true write `entityId`, `remove:bool`, `discordId:u64`; when false write `entityIds` count+list and `discordIds` list (exactly one shape present) |
| `NetPackageEntityMapMarkerRemove` | 24 | `RemoveByType==EntityID(0)`: write `entityId`; `==Position(1)`: write `position:Vector3` (mutually exclusive); `mapObjectType` always |
| `NetPackageEntityPosAndRot` | 76 | `bUseQRotation==false`: `rot:Vector3`; `==true`: `qrot:Quaternion` (mutually exclusive); `pos`, `bUseQRotation`, `onGround` always |
| `NetPackageEntityRotation` | 54 | same `bUseQRotation` split: `rot:Vector3i` (3x i16) vs `qrot:Quaternion` (mutually exclusive) |
| `NetPackageGameEventResponse` | 102 | `responseType==12 ClientSequenceAction`: `actionKey`; `==8 BlocksAdded`: `index`, `blockList` count + Vector3i list; `==9 BlocksRemoved`: `index`, `isDespawn`; `==11 BlockDamaged` (guard `==9\|\|==11`): `blockPos`; all other types: no tail fields |
| `NetPackageLocalization` | 30 | `seqNr`, `totalParts`; `dataLen:i32` (-1 when null); `data` bytes only when `data != null` |
| `NetPackageMinEventFire` | 35 | `eventPackageType==0 ItemEvent`: `itemValue`; `==1 BlockEvent`: `blockValue.rawData:u32` (mutually exclusive). **Stock defect (2026-08-10, unique among the 17 instance-callvirt writers):** the ItemEvent branch callvirt-dereferences the instance `ItemValue::Write(BinaryWriter)` (IL_0048) with no null guard - the static null-safe `Write(ItemValue,BinaryWriter)` (ItemValue IL=10, writes byte 0 for null) is bypassed - and entity explosions queue null: `EntityZombieCop` death -> `GameManager.ExplosionServer(..., itemValue=null)` (ldnull, EntityZombieCop IL_0156) -> `Explosion.AttackEntites` -> `NetPackageMinEventFire.Setup(remoteEntityId, ..., MinEventTypes=19, null)` -> serialize-thread NRE under churn (108 observed in one 28-bot run). **Audit (2026-08-10):** 16 other packages instance-callvirt-write reference fields (HoldingItem/ItemDrop ItemStack, VehicleSpawn ItemValue, PlayerData PlayerDataFile, RequestToSpawnPlayer PlayerProfile, Waypoint, etc.) but are safe by construction - their `Setup` callers pass non-null (e.g. `ItemActionSpawnVehicle` passes `inventory.get_holdingItemItemValue()`, always the held item) or their Write methods null-guard internally; MinEventFire is the only reachable null path. Failure is **graceful**: `NetConnectionSimple.WriteToStream` catches it, warns `Failed writing first package: ... remaining packages in queue`, calls `SendQueueHandled()` (NetPackage IL=7: decrement + free) and continues - the lost MinEvent is dropped, the connection survives (client drops came from the LiteNetLib receive-thread race, [network.md](../network/network.md) §4.0) |
| `NetPackageNPCQuestList` | 99 | `eventType==0 FetchList`: `tierLevel`, entries count + `QuestPacketEntry` list; `==1 RemoveQuest`: `tierLevel`, `removeIndex:u8`; `==3 AddUsedPOI`: `tierLevel`, `questGiverPos`, `prefabPos`; `==4 ClearUsedPOI`: `tierLevel`, `questGiverPos`; `==2 ResetQuests`: no tail fields |
| `NetPackagePlayerInventory` | 61 | four present-flags: `inventoryData`, `bagData`, `equipmentData` each `bool` + `i32 blobLen` + blob bytes only when true (`StreamUtils.WriteBlob`); `dragAndDropItem` `bool` + one `ItemStack.Write` only when true (blob contents §1.5.4) |
| `NetPackagePackageIds` | 62 | `compatVersion` (from `Constants::cVersionInformation`), mapping count + type names, `serverUseEAC`; `hasHostUserAndToken:bool`; when true: `hostUserAndToken` (ToStream + token string, null-coalesced) |
| `NetPackageQuestEvent` | 205 | 5 always: `entityID`, `prefabPos`, `eventType:u8`, `questTags`, `questCode`. Tail by `eventType`: `==3`: `extraData:u64`; `==7`: `questID`, `SharedWithList` count+ids; `==9`: `SubscribeTo:bool`; `==12`: `FetchModeType:u8`, `SharedWithList` count+ids; `==13`: `blockIndex`, `eventName`, `SharedWithList` count+ids, `activateList` count+Vector3i; `==16`: `factionPointOverride:i32`; 8/10/11/other: no tail |
| `NetPackageRangeCheckDamageEntity` | 216 | 38 scalar fields always; `buffActions` count:u8 always (0 when empty), string elements only when count > 0 |
| `NetPackageSignDataResponse` | 28 | `isLastBatch`; `dataLen:i32` (0 when null); `data` bytes only when length > 0. V3.3.0 bytes are unchanged; the reader switched to `ReadExact(Span<byte>)` (§1.5.7) |
| `NetPackageTraderData` | 38 | flag `entityId != -1`: when true `entityId:i32`; when false `tePosition:Vector3i` (mutually exclusive); then `traderData != null` flag + `traderData` payload only when non-null |

**Always-present framing (count-prefixed lists / fixed scalars only, no wire
condition):** `NetPackageAudio` (10 fields; `soundGroupName` null-coalesced),
`NetPackageBlockLimitTracking` (amounts count+list), `NetPackageChat`
(7 fields; `recipientEntityIds` count null-coalesced to 0), `NetPackageClientInfo`
(per-player triples), `NetPackageConsoleCmdClient`, `NetPackageDeleteChunkData`
(chunkKeys count+list), `NetPackageDynamicClientArrive`, `NetPackageEAC`
(len+bytes), `NetPackageEntityWaypointList`, `NetPackageGameEventRequest`
(11 fields; `varCount:u8` capped 255), `NetPackageNavObject` (8 fields),
`NetPackagePartyActions` (4 fields), `NetPackagePartyData` (8 fields),
`NetPackagePersistentPlayerPositions`, `NetPackagePlayerLogin` (8 fields),
`NetPackagePlayerLoginAnswer` (7 fields; the `bAllowed` branch is in
`ProcessPackage`, not `write`), `NetPackageVehiclePositions`,
`NetPackageWeather` (neither list length written - inferred by reader),
`NetPackageWorldAreas` (version:u8=1, count:i16).

#### `NetPackageTurretSync` (ToClient)

Body (read IL=20, re-verified 2026-08-21):

```text
entityId       : i32
targetEntityId : i32
isOn           : bool
itemValue      : ItemValue (null-safe write; byte 0 for None)
```

**Sender:** `EntityTurret` (re-broadcast to tracked players when
`TargetEntityId` / `IsOn` / `OriginalItemValue` change - the lastX/lastY
comparison in the entity update); the client aims the turret at the target
and plays the fire state. zdtd emits the item value as None (the sim turret
stats come from zdtd defaults, not a weapon item).

#### `NetPackagePlayerSetBackpackPosition` (ToClient)

Body (read IL=29, re-verified 2026-08-21):

```text
playerId : i32
count    : u8
// count x: Vector3i position (3 x i32)
```

**Senders:** `EntityBackpack` (broadcast on placement / position sync) and
`PersistentPlayerData` (backpack-cap cleanup, > 3 protected backpacks drops
the oldest and re-broadcasts the list); all unreliable broadcast, the client
shows the dropped-backpack markers. zdtd tracks three markers per player
(`max_tracked_backpacks`, oldest evicted like stock), broadcast on drop,
cleared on collect, persisted in the ZPV13 player record and re-sent in the
join bundle so a marker restored from disk reaches the clients.

#### `NetPackageClientInfo` (ToClient)

Body (write IL=41 / read IL=38, re-verified 2026-08-21):

```text
count : u16
// count x:
  entityId : i32
  pingTime : i16   // conv.i2 of the server-measured ping
  admin    : bool
```

`Setup(World, IList<ClientInfo>)` (IL=55) snapshots every connected client
(plus the local player in non-dedicated). **Sender:** `ConnectionManager.Update`
every **5 s** (`updateClientInfo` CountdownTimer = 5.0, auto-restart), after
`UpdatePings()`; broadcast to all clients (reliable=true, toEntityId=-1).
Drives the player-list UI and admin crowns.

#### `NetPackagePersistentPlayerPositions` (ToClient)

Body (write IL=38 / read IL=27, re-verified 2026-08-21):

```text
count : i32
// count x:
  platform id : PlatformUserIdentifierAbs.ToStream (bool present; null = lone 0 byte)
  position    : Vector3i (3 x i32)
```

`Setup(PersistentPlayerList)` (IL=39) snapshots every `PersistentPlayerData`
with `EntityId != -1` (online players), calling `UpdatePositionFromEntity()`
for the live position. **Sender:** `GameManager` update loop, broadcast to all
clients every **6 s** (`playerPositionsCountdownTimer = 6`, reset on expiry,
reliable=false, toEntityId=-1); the client's map shows the markers. The map
trio: [protocol-packages.md §3.3](../network/protocol-packages.md) MapChunks (terrain)
+ this package (player markers) + `NetPackageWorldAreas` (trader areas).

## 7. Reference enums (IL constants)

**NetPackageDirection:** 0 Both, 1 ToServer, 2 ToClient.

**eSetBlockResponse:** 0 Success, 1 PowerBlockLimitExceeded,
2 StorageBlockLimitExceeded.

**EnumSpawnerSource:** 0 Unknown, 1 Biome, 2 StaticSpawner, 3 Dynamic, 4 Delete.

**EKickReason** (35 values; deny reasons in `NetPackagePlayerDenied`). Notable:
4 VersionMismatch, 5 PlayerLimitExceeded, 6 Banned, 7 NotOnWhitelist,
11 EacViolation, 18 UnknownNetPackage, 19 EncryptionFailure,
10 ManualKick (also used for platform-blocked enter), 26 BadMTUPackets (ConnectionManager bad-packet threshold 3/s),
31 PersistentPlayerDataExceeded (PPL cap 100 on RequestToEnterGame),
33 EncryptionAgreementInvalidSignature, 34 EncryptionAgreementError. Full list in
`il/netpackages-v3.2.0/` enum dump.

**NetPackagePlayerDenied** body (`KickPlayerData`):
```text
reason          : i32   // EKickReason
apiResponseEnum : i32
banUntil        : i64   // DateTime ticks
customReason    : string
```

---

## 8. Still open (honest)

| Item | State |
|---|---|
| `EntityCreationData` class-conditional tail | fully extracted (**59** wire fields, per-class branches; V3.2.0 added the `requestedBy`/`requestKey` tail, was 57) in [../inventories/netpackage-bodies.md](../inventories/netpackage-bodies.md) + §5.1 table |
| Bulk-package compression codec | **Closed (2026-08-12):** the "LZ/native" reading was wrong - `NetConnectionSteam` fields + `NetConnectionAbs.Compress` (IL=59) / `Decompress` (IL=22) run the **managed `Noemax.GZip.DeflateOutputStream`** (level 3, raw deflate, no header) over the package stream, the same codec as the region payload ([save-region.md](../world/save-region.md) §3.4, byte-exact-verified). No native codec |
| Encryption cipher/KDF | handshake bodies decoded; crypto primitives native (residual) |
| Quest/Party process | re-pinned 2026-08-07 (§6.17-6.18); Twitch still low priority |
| `NetPackageDynamicMesh` | Process re-pinned (mesh ack IL=24). `NetPackagePOIAround` (removed V3.2.0; its Process IL=156 prefab dict fill is replaced by `NetPackagePOIMetadataRequest/Response`) |
| `NetPackageDroneRecovery` pair (45, 46) | ids and names measured from the id-0 payload, bodies and process paths IL-derived (§1.5.0.1); neither was observed as envelope traffic in the V3.4.0 join. Whether the Response is a broadcast or is addressed to the requester is unresolved: one captured client cannot distinguish them |
| V3.5.0 registered-id map | **measured** from a live V3.5.0 b16 join on 2026-12-21: 190 ids, identical names and order to V3.4.0, 52 ids observed as envelope traffic (§1.5.0, §1.6.1) |
| Per-flag conditional framing on every package | **closed 2026-08-10** in §6.23 (all 37 conditional-heavy write bodies verified from IL; always-present vs conditional distinguished) |

---

## Related docs

| Doc | Role |
|---|---|
| [protocol.md](../network/protocol.md) | Framing, challenge, join, golden motion bodies |
| [protocol-frames.md](../network/protocol-frames.md) | Visual byte frames |
| [re-methodology.md](../meta/re-methodology.md) | How these were derived |
| [network.md](../network/network.md) | Interest / replication / bands |
| [residuals.md](../meta/residuals.md) | Non-IL residuals |
| [../../tools/README.md](../../tools/README.md) | Dumpers that generated this |

### 4.4 NetPackageChunkClusterInfo (join world cluster descriptor)

`write` order (`write` IL=36, `read` IL=27, `Setup(ChunkCluster)` IL=24,
`GetLength` = 40):
```text
name       : string          // ChunkCluster.Name = GamePrefs GameWorld
cMinPos    : i32, i32        // WorldChunkCache.ChunkMinPos (x, z)
cMaxPos    : i32, i32        // WorldChunkCache.ChunkMaxPos (x, z)
bInfinite  : bool            // !ChunkCluster.IsFixedSize
pos        : f32, f32, f32   // ChunkCluster.Position
```

`ProcessPackage` (IL=13) forwards all five to `GameManager.ChunkClusterInfo`
which starts `chunkClusterInfoCo` (IL=129). The coroutine waits for
`worldCreated`, then:
1. Stores `pos` into `ChunkCluster.Position`, `cMin`/`cMax` into
   `WorldChunkCache.ChunkMinPos/ChunkMaxPos`.
2. Only when `bInfinite == false` (fixed world): if
   `World.m_WorldEnvironment != null`, calls `SetColliders(...)` with the box
   `((cMin.x+1)*16, (cMin.y+1)*16, (cMax.x-cMin.x-1)*16, (cMax.y-cMin.y-1)*16,
   Constants.cSizePlanesAround, 0)`, then `CreateLevelBorderBox(World)`, then
   sets `ChunkCluster.IsFixedSize = true`.
   **Both border methods are empty no-ops in V3.2.0 b9** (`IL=1: ret`), so on
   this build the border branch has no visible effect.
3. Sets `GameManager.chunkClusterLoaded = true` regardless of branch.

`name` is never read client-side (dropped in `ChunkClusterInfo`, unused in the
coroutine). Ordering matters: `setSpawnPointListCo` (the
`NetPackageWorldSpawnPoints` handler, IL=18/129) waits on `chunkClusterLoaded`
before applying spawn points, so ChunkClusterInfo must precede WorldSpawnPoints.

**Bounds sources:**
- `WorldChunkCache` ctor sets `ChunkMinPos = ChunkMaxPos = Vector2i.zero`; only
  `ChunkProviderDisc::Init` (`Init` d11 IL_0250/IL_028B) overwrites them, for
  fixed maps. With the centered map box min = `-half`, max = `+half` (blocks):
  ```
  ChunkMinPos = ((min-1)/16 - 3, (min-1)/16 - 6)   // (2,5) pad folded in
  ChunkMaxPos = (max/16 + 3,     max/16 + 3)        // (2,2) pad folded in
  ```
  truncating (toward-zero) division. Navezgane (6144², half 3072) →
  `(-195,-198)`/`(195,195)`; Pregen08k (8192², half 4096) →
  `(-259,-262)`/`(259,259)`.
- Infinite worlds (RWG): bounds stay `(0,0)`/`(0,0)`, `bInfinite = true`,
  `pos = (0,0,0)` (primary cluster `Position` default).

**Fixed-size engagement risk:** with `bInfinite=false` the client's
`AddChunkSync` schedules an `OnChunksFinishedLoading` delegate gated on all
in-bounds chunks, but no client code subscribes to it (grep across the full
dump: only `ChunkCluster` itself), and `IsOnBorder` is referenced only by
editor/prefab tooling. So sending `bInfinite=false` with disc-formula bounds
cannot wedge or visibly alter the b9 client.

## Changelog

- **2026-12-21:** V3.5.0 b16 retarget. Registry unchanged: 194 top-level `NetPackage*`, 190 registered ids, metadata order identical. The V3.5.0 id table is **measured** from a live V3.5.0 b16 join (190 ids, identical names and order to V3.4.0; 52 ids observed as envelope traffic; §1.6.1), confirming the reflection probe; the V3.4.0 map is kept as §1.6.2 history. One wire change: `NetPackageAddRemoveBuff` gains trailing `instigatorItemName:string` (write/read, `BuffValue.InstigatorItemName`, `MinEventActionAddBuff` writer, `EntityPlayer.Kill` `CauseOfDeathItemId`), a layout break that disconnects mixed builds. Direction tally, pre-auth set, channel-1 set and compressed set unchanged. §1.5.0 is the new delta; the b18 to b10 delta moves to §1.5.0.1.
- **2026-11-05:** V3.4.0 b10 retarget. Id map re-measured from a live join: **190** ids, `NetPackageDroneRecoveryRequest` 45 and `NetPackageDroneRecoveryResponse` 46 added, every id above 46 shifted +2, `NetPackageLight` 185 -> 187. No `read`/`write` byte layout changed; `NetPackageSetBlock::ProcessPackage` and the `ItemValue` helper changed body only. Direction tally 66/32/7/89 of 194; pre-auth set, channel-1 set and compressed set unchanged. b18 table kept as §1.6.3.
- **2026-08-28:** V3.2.0 wire diff: NetPackageDamageEntity packed `flags:u32` bitfield (10 bools folded, bit 10 TrapKillXP new, `bIsDamageTransfer` dropped) + `KillXPScale:f32` (write IL=144); NetPackagePOIAround removed -> NetPackagePOIMetadataRequest/Response (+ PrefabInstance.POIMetadata record); NetPackageConfirmSpawnEntity added (i64 + Guid, S2C); EntityCreationData requestedBy/requestKey tail (read gated >= 37); compress set POIAround -> POIMetadataResponse (still 8).
- **2026-08-22:** NetPackageQuestObjectiveUpdate mirror semantics pinned:
  the client reports its own objective events; the server applies them and
  fans to the sender's party (rebroadcast / FinishTreasureQuest), so a
  party's shared quest advances for every member.
- **2026-08-21:** NetPackageEntityRagdoll pinned: the flag-gated body
  (duration/bodyPart/three vectors + mode/state) and the owner-client
  sender with the tracked-player re-broadcast (verbatim relay excluding
  the owner matches stock).

- **2026-08-21:** NetPackageEntityPhysics pinned: the physics-master report
  body + isPhysicsMaster gate (redundant echo for authoritative sims); the
  remaining client-sent names are categorized by scope (mod API, EAC
  waivers, creative editor, Twitch, headless mesh, deferred cosmetic).

- **2026-08-21:** NetPackageQuestGotoPoint/QuestTreasurePoint pinned: the
  goto-marker report body + proximity-completion semantics, and the
  treasure-dig report (redundant echoes for servers that complete goto
  objectives by proximity and fetch phases from QuestObjectiveUpdate
  treasure_complete).

- **2026-08-21:** NetPackageParticleEffect pinned: ParticleEffect.Write body
  + entityThatCausedIt/forceCreation/worldSpawn, and the
  SpawnParticleEffectServer dedicated relay (allButAttachedToEntityId =
  entityId). NetPackageEntityStealth pinned: the 8-field stealth report and
  the SetSmellRadiusTarget apply (redundant echo for authoritative sims).
- **2026-08-21:** NetPackageEntityAwardKillServer pinned: 8-byte body
  (killerEntityId, killedEntityId), the OnEntityDeath -> AwardKill sender
  and the QuestEventManager.EntityKilled server credit; the stock credit
  flow routes through SharedKillClient -> client report, so an
  authoritative server-side credit makes this a validated no-op.
- **2026-08-21:** NetPackageSoundAtPosition pinned: body (pos Vector3, clip
  string, mode u8 AudioRolloffMode, distance, entityId, volumeScale) and the
  PlaySoundAtPositionServer dedicated relay (allButAttachedToEntityId =
  entityId - every client except the owner hears it; distance drives the
  receiver's rolloff, not the fan-out; no AI noise on a dedicated host).
- **2026-08-21:** NetPackageGameMessage pinned: 9-byte body (msgType u8
  EnumGameMessages, mainEntityId, secondaryEntityId), client senders
  (OnEntityDeath isGameMessageOnDeath, set_TeamNumber, DisconnectClient),
  and the FinishGameMessageServer unfiltered re-broadcast to every client
  including the sender (verbatim relay is byte-identical).
- **2026-08-21:** NetPackageWaypoint pinned: Waypoint v7 body (pos/icon/
  AuthoredText name/bools/ownerId platform stream/type enum) + inviteMode u8 +
  inviterEntityId, and WaypointInviteServer relay semantics (clone + clear
  bTracked, allies vs everyone, unfiltered per-target send; local waypoints
  never hit the server, only invites).

- **2026-08-21:** ChunkClusterInfo pinned: body (name, cMinPos, cMaxPos,
  bInfinite, pos), `chunkClusterInfoCo` client semantics (Position/bounds
  store, no-op border box in b9, `chunkClusterLoaded` gate), the
  ChunkProviderDisc bounds formula, and the infinite-world (0,0) defaults.

- **2026-08-21:** TurretSync pinned: body (entityId + targetEntityId + isOn +
  ItemValue) and the EntityTurret change-gated broadcast.
- **2026-08-21:** PlayerSetBackpackPosition pinned: body (playerId + count u8
  + Vector3i list), senders (EntityBackpack placement / PersistentPlayerData
  cleanup).
- **2026-08-21:** ClientInfo pinned: body (count u16 + entityId/ping i16/
  admin per player), the 5 s ConnectionManager.updateClientInfo broadcast
  cadence and UpdatePings interplay.
- **2026-08-21:** EntityVelocity sender pinned: NetEntityDistributionEntry,
  shouldSendMotionUpdates, bAdd=false (replace) with the entity's motion.
- **2026-08-21:** PersistentPlayerPositions pinned: body (count + platform
  id stream + Vector3i), the 6 s GameManager broadcast cadence, and the
  EntityId != -1 online-only filter.
- **2026-08-21:** EntityLookAt sender pinned: `EntityAlive::SetLookPosition`
  (0.0016 sqr-delta gate, `SendPacketToTrackedPlayers` - tracking broadcast,
  not server-wide). ShowToolbeltMessage corrected: sole sender
  `GameManager.ShowTooltipMP` (unicast), only called by the Homerun minigame
  in V3.2.0 b9 - pickup feedback does not ride this package.
- **2026-08-27:** C2S read pins for the drop-only validators:
  `NetPackageEntityStealth` read IL=9 is id i32 | data u16 (6 bytes, same
  two fields as write IL=12) and `NetPackageEntityPhysics` read IL=74 is
  Flags u16 | EntityId i32 | 14xf32 (62 bytes); zdtd's validated-no-op
  handlers use the true minimums now.
- **2026-08-27:** `NetPackageSoundAtPosition` wire re-pinned from
  `NetPackageSoundAtPosition.il.txt` (write IL=25 / read IL=21): the body is
  **5 fields** (pos, audioClipName, mode u8, distance, entityId);
  `volumeScale` is a Setup-only field that never crosses the wire (the
  wire-body extractor agrees). Section 5.9 corrected accordingly.
- **2026-08-27:** `NetPackagePlayerQuestPositions` C2S verified from
  `NetPackagePlayerQuestPositions.il.txt` (Process IL=24) and
  `PersistentPlayerData.il.txt`: sender-own-id gate
  (`ValidEntityIdForSender(entityId, allowSelf=false)`) then
  `PPD.QuestPositions.Clear() + AddRange(client list)`; the list persists via
  PPD binary Write/Read + XML Write/ReadXML and re-broadcasts S2C through
  `Setup(entityId, ppd)`; no server sim behavior consumes it (client-rendered
  quest map markers).
- **2026-08-21:** Sleeper trio re-verified from `EntityAlive.il.txt` /
  `SleeperVolume.il.txt`: exact bodies (Wakeup i32, Pose i32+u8, PassiveChange
  i32 via base), send semantics (`AddEnemyToWorld` spawns passive; wake =
  `ConditionalTriggerSleeperWakeUp` broadcast Wakeup - proximity, wandering
  countdown, target acquisition, explosion, damage; stand-up =
  `SetSleeperActive` broadcast PassiveChange), and the finding that
  **NetPackageSleeperPose is never emitted** in the V3.2.0 b9 dump (the sleep
  pose rides EntitySpawn flags, not a pose package).
- **2026-08-11:** Residual-table Process IL re-verified (28): RequestToSpawnPlayer write IL=17, EntityCollect IL=51, EntityAttach IL=104, EntityRagdoll IL=56, EntityAddVelocity IL=11, EntitySpeeds IL=37, EntityAnimationData IL=64, EntitySetPartActive IL=38, EntityPrimeDetonator IL=23, SetAttackTarget IL=24, OwnedEntitySync IL=34, PlayerEquipment IL=56, ItemDrop IL=23, DropItemsContainer IL=19, ItemActionEffects IL=42, ItemReload IL=18, ModifyCVar IL=26, EntityAddExpClient IL=36 / Server IL=31, EntitySetSkillLevelClient IL=22 / Server IL=26, EntityAwardKillServer IL=24, EntityAddScoreClient IL=25 / Server IL=17, SetBlockTexture IL=46, AnimateBlock IL=33, PickupBlock IL=41, WallVolume IL=16 (all exact).
- **2026-08-11:** Explosion detail IL re-verified: Explosion.AttackBlocks IL=553, AttackEntites IL=691, ExplosionData.ToByteArray IL=21, GameManager.ExplodeGroupFrameUpdate IL=220 / ExplosionClient IL=51 (exact).
- **2026-08-11:** Stats/party package IL re-verified: NetPackageEntityStatChanged.Process IL=88, EntityStatsBuff.Process IL=76, PlayerStats.Process IL=70, PartyActions.Process IL=176, PartyData.Process IL=243 (exact).
- **2026-08-11:** Quest/trader IL re-verified: QuestObjectiveUpdate.Process IL=180 + HandlePlayer IL=108, QuestEvent write IL=205 / Process IL=368, NPCQuestList.Process IL=180, TraderData.Process IL=50, GameEventRequest write IL=83 / Process IL=211, GameEventResponse.Process IL=135, BossEvent.Process IL=55, EntityWaypointList.Process IL=22 (exact).
- **2026-08-11:** Misc wire IL re-verified: PersistentPlayerState.Process IL=5, SleeperWakeup.Process IL=20, BloodmoonMusic.Process IL=14, GameStats.Process IL=5, Weather write IL=53, EntityMapMarkerRemove write IL=24, POIWaypoint write IL=31, SignDataRequest write IL=4 / Process IL=5, DecoUpdate write IL=19 / Process IL=39 (exact).
- **2026-08-11:** World-init/entity-spawn IL re-verified: NetPackageWorldInitInfo write IL=57 / read IL=58, WorldInitInfoRequest write IL=4, RequestToSpawnEntityServer IL=101, EntitySpawn.ProcessPackage IL=60, EntitySpawnResponse write IL=12 / ProcessPackage IL=153, EntityLookAt write IL=22 / Process IL=31, PlayerInventory.ProcessPackage IL=36 (exact).
- **2026-08-11:** Motion-family IL re-verified: PosAndRot write IL=76 / Process IL=61, Teleport.Process IL=60, Rotation write IL=54, RelPosAndRot write IL=30 / Process IL=94, Velocity write IL=23, AliveFlags write IL=8 / Setup IL=91 / Process IL=109 (exact).
- **2026-08-11:** Building/damage IL re-verified: SetBlock.Process IL=59, SetBlockResponse.Process IL=28, WaterSimChunkUpdate write IL=15, WaterSet.Process IL=29, DamageEntity write IL=176 / Setup IL=141 / Process IL=172, TileEntity.ProcessPackage corrected 90->103, InventoryTransactionRequest.Process IL=8 / Response.Process IL=1, InventoryTransaction.Write IL=75, TransactionRequestServer IL=46, InventoryDataRequest.Process IL=92 / Response.Process IL=30 (exact).
- **2026-08-11:** Explosion IL re-verified: GameManager.ExplosionServer IL=50, explode IL=194, ExplosionData Write IL=88 / Read IL=82 (exact).
- **2026-08-11:** World-folder IL re-verified: prepareWorldFolderData IL=3 stub + MoveNext IL=387 (corrected from stale IL=389), PrepareWorldHashes IL=83, TestWorldValid IL=12 + MoveNext IL=129, uncompressWorld IL=3 + MoveNext IL=321, readDtmDelta IL=15 + MoveNext IL=165, sendPacketsToClient IL=6 + MoveNext IL=84, Setup IL=11 (exact).
- **2026-08-11:** Dynamic-client-arrive IL re-verified: BuildData IL=34, FromPool IL=10; NetPackageLocalization.prepareDataPackets IL=107 (exact).
- **2026-08-11:** Auth/chunk package IL re-verified: EncryptionRequest.Process IL=4, AuthConfirmation IL=17, KeyExchangeComplete IL=8, ConfigFile IL=6, WorldSpawnPoints IL=5, NetPackageChunk.ProcessPackage IL=126, ChunkRemove IL=8, ChunkRemoveAll IL=8 (exact).
- **2026-08-11:** Map-chunk IL re-verified: write IL=109, ProcessPackage IL=26 (x2), GetLength IL=24, Setup IL=13, MapChunkDatabase.GetMapChunkPackagesToSend IL=96 (exact).
- **2026-08-11:** Verification: PartyData/Weather/EntityWaypointList writes re-checked (PartyData LeaderIndex u8, Weather no-outer-length inferred, WaypointList i16+count) - 6.23 exact; full 37-package set individually verified.
- **2026-08-10:** Verification: always-present package writes re-checked (GameEventRequest varCount 255-cap IL_007E, ClientInfo count+triples, Audio soundGroupName null-coalesce, NavObject 8 fields) - all 6.23 exact.
- **2026-08-10:** Verification: NetPackageRangeCheckDamageEntity write IL=216 (38 scalars + buffActions brfalse IL_021D null-guard) - 6.23 exact; all 18 conditionals now double-verified.
- **2026-08-10:** Verification complete: all 18 §6.23 conditional packages now individually IL-verified (final: InventoryTransactionResponse hasInventory guard, Localization data-null guard).
- **2026-08-10:** Verification: NetPackageTraderData write IL=38 (entityId xor tePosition IL_001C, traderData guard IL_004D); NetPackageSignDataResponse write IL=28 (data-length+bytes gate IL_0019) - both match 6.23.
- **2026-08-10:** Verification: NetPackageDiscordIdMappings write IL=56 (entityId>0 single-vs-list split, IL_0019 brfalse); NetPackageLockRequest write IL=62 (targets null-guard IL_003A, context gate) - both match 6.23.
- **2026-08-10:** Verification: NetPackagePlayerId write IL=21 (id:i32, teamNumber:i16, PlayerDataFile.WriteNetwork IL=8 - safe by construction post-login); NetPackageBossEvent write IL=53 (5 always + eventType==1 minionIDs tail, IL_004B-004C).
- **2026-08-26:** Verification: NetPackagePlayerSpawnedInWorld write IL=16 (respawnReason:i32, position Vector3i, entityId:i32); NetPackageRequestToSpawnPlayer read IL=13 (chunkViewDim:i16, PlayerProfile.Read, nearEntityId:i32) - the zdtd join reads the dim, skips the client profile blob (server owns the profile), and best-effort-reads nearEntityId.
- **2026-08-10:** Verification: `NetPackageSharedQuest.ProcessPackage` IL=371
  with `IsServer()` -> `QuestShareServer(SharedQuestData)` else
  `QuestShareClient(SharedQuestData, EntityPlayerLocal)` (exact, §6.21 row);
  `PlayerProfile.Write` v5 fields exact; `CalcPartyLevel` IL=35 weight
  accumulation confirmed.
- **2026-08-10:** §6.23 conditional spot-check round 5 (complete): 13 remaining
  conditional packages branch-verified (BossEvent eventType==1, ConfigFile/Localization
  data-null, DiscordIdMappings entityId>0 split, MapMarkerRemove type split,
  InventoryTransactionResponse hasInventory, LockRequest/Response targets-null,
  MinEventFire ItemEvent/BlockEvent, PackageIds host-token, SignDataResponse
  data-null, TraderData entityId-xor-tePosition). Combined with rounds 2-4, all
  18 conditional + 19 always-present claims are now IL-verified.
- **2026-08-10:** §6.23 inverse spot-check round 4: 10 always-present packages
  re-scanned for hidden branches (BlockLimitTracking/ConsoleCmdClient
  count-loops, GameEventRequest variables-null guard, NavObject/PartyActions
  null-coalesces, DynamicClientArrive/VehiclePositions/WorldAreas branch-free)
  - all match the table.
- **2026-08-10:** §6.23 conditional-dispatch spot-verification round 3:
  `NetPackageGameEventResponse` (6 always + responseType 12/8/9 tails exact,
  IL_0058/006E/00CE) matches the table. All three complex dispatches
  (NPCQuestList, QuestEvent, GameEventResponse) now IL-verified.
- **2026-08-10:** §6.23 conditional-dispatch spot-verification round 2:
  `NetPackageNPCQuestList` (eventType 0/1/3/4 tails exact, IL_0032/008B/00AD/00DB)
  and `NetPackageQuestEvent` (5 always-written + `==3`/`switch(7)`/`==16`
  dispatch exact, IL_0058/0060/0084) both match the table.
- **2026-08-10:** §6.23 spot-verification: 4 additional always-present claims
  re-checked against write IL (EAC len+loop, PartyData/PlayerLogin
  null-coalesced strings, Weather no-branch) - all exact.
- **2026-08-10:** §6.23 per-flag framing for all 37 conditional-heavy packages
  (write-IL verified): 18 genuinely conditional (BossEvent, ConfigFile,
  DiscordIdMappings, EntityMapMarkerRemove, EntityPosAndRot, EntityRotation,
  GameEventResponse, InventoryTransactionResponse, Localization, LockRequest,
  LockResponse, MinEventFire, NPCQuestList, PackageIds, QuestEvent,
  RangeCheckDamageEntity, SignDataResponse, TraderData), 19 always-present;
  null-coalescing strings and ProcessPackage-only branches explicitly excluded.
  Closes the "per-flag framing optional" row in §8.

- **2026-08-10:** NetPackageMinEventFire stock defect documented (§6.23):
  ItemEvent branch writes `itemValue` with no null guard; EntityZombieCop
  explosions pass null (ExplosionServer ldnull) -> serialize-thread NRE under
  churn (108 in one 28-bot run). Cross-refs [network.md](../network/network.md) §4.0.

- **2026-08-08:** NetPackageWorldInfo.PrepareWorldHashes (IL=83): filtered
  name+crc:u32 blob from ChunkProviderGenerateWorldFromRaw.worldFileCrcs,
  worldDataSize, worldHashesData for client validation.

- **2026-08-08:** NetPackageWorldFolder.prepareWorldFolderData (IL=389):
  GamePrefs 189 delay, DeflateOutputStream level 3, filtered file list,
  dtm.raw writeDtmDelta, 4096-byte frame-budgeted copy, 64 KiB part split
  (seqNr/totalParts).

- **2026-08-08:** NetPackageWorldAreas wire (write IL=31 / read IL=27):
  u8 version 1 + i16 count + TraderArea.Write each; TraderArea.Write IL=111
  layout + GetReadWriteSize 21+count*6; ProcessPackage -> SetWorldAreas.
- **2026-08-08:** Explosion.AttackEntites IL=691: passive 20/21
  entityDamage/radius, OverlapSphere scan, item-drop destruction
  (OnDamagedByExplosion + SetDead), E_BP_ root resolve + sleeper wake,
  Voxel.Raycast LOS gate (65536/66), part multipliers (arms/legs/head/
  chest), linear falloff, passive 22 scale, >=3 gate, DamageRecord
  accumulation.
- **2026-08-08:** Explosion.AttackBlocks IL=553 damage model: passive 21
  radius, terrain rise (blockPos.y+1), cubic sweep + occlusion ray march
  (dir*0.51), passive 19 block damage x GetBlockDamageScale+0.5, linear
  falloff (1-dist/radius)/(2r+1), BlockTags filter, damagedBlockPositions.
- **2026-08-08:** ExplosionData struct wire (Write IL=88 / Read IL=82):
  ParticleIndex/Duration x10/BlockRadius x20/EntityRadius/BlastPower i16,
  BlockDamage/EntityDamage f32, BlockTags string, IgnoreHeatMap bool,
  DamageType i16, DamageMultiplier nested, BuffActions u8+strings;
  ToByteArray IL=21 pooled writer; ctor from DynamicProperties+effects.
- **2026-08-07:** EntityAliveFlags Process bit setters (god/crouch/alert remote).
- **2026-08-07:** QuestObjectiveUpdate eventType 0/1/2 party fan + treasure
  FinishTreasureQuest / HandlePlayer distance 15 + AddToDestroyCount.
- **2026-08-07:** explode ExplodeGroup delay=3 + heat map sound; FrameUpdate
  fall budget 20*0.73^n and fallingBlock velocity.
- **2026-08-07:** AttackEntites body-part mult + passive 22 + DamageRecord apply
  (0.1 maxHP, DismemberChance 0.5, center 0.67).
- **2026-08-07:** AttackBlocks IL=553 / AttackEntites IL=691; explode IL=194;
  PlayerId/PlayerSpawnedInWorld; EntityRemove/SimpleChat/SharedQuest/etc.
- **2026-08-07:** NetPackageChunk Process IL=126 overwrite vs add paths.
- **2026-08-07:** LandClaim/SleeperWake/GameStats/Deco/Sign/DynamicMesh/AddExp
  process re-pins; AuthConfirmation/EncryptionRequest thin paths.
- **2026-08-07:** SetBlock/Response process; InventoryDataRequest hash cache;
  PlayerInventory latestPlayerData apply; login/world thin process re-pins.
- **2026-08-07:** Quest/Party/Trader/GameEvent/Boss process IL re-pins (§6.17-6.18).
- **2026-08-07:** DamageEntity Process IL=172 local-player early outs; AliveFlags
  Process IL=109 apply + server rebroadcast 192.
- **2026-08-07:** §6.21 process paths (Collect/Attach/ItemDrop/Pickup/Texture/
  SimpleRPC/Horde/Prime/AttackTarget); EmitSmell no-op; AttachType enum.
- **2026-08-07:** EntitySpawnResponse direction ToClient + process; EntityLookAt
  int-truncated lookAt; WireActions process pointer; Audio/Light/TreeFade/DroneParticle
  field widths; EntityNetworkHoldingData carrier.
- **2026-08-02:** NetPackageTileEntity V3.1.0 wire (teBlockId + i32 length).

- **2026-07-28:** DynamicMesh/POIAround/NavObject/EntityWaypointList package bodies.

- **2026-07-28:** Section 6.21 bulk residual package wire catalog (entity/player/item/world/FX).

- **2026-07-28:** Weather/map/POI/sign/deco package wire summaries.

- **2026-07-28:** LandClaimRepair, PersistentPlayer*, sleeper/bloodmoon/GameStats packages; QuestEvent tail table link.

- **2026-07-28:** TraderData / quest objective-event / NPCQuestList package summaries.

- **2026-07-28:** Chat/console/lock/quest-spawn package wire summaries; party re-verify.

- **2026-07-28:** Inventory transaction wire + server apply; explosion initiate/client; stat/buff/playerstats packages.

- **2026-07-28:** NetPackageDamageEntity full wire; NetPackageTileEntity handle/pos/payload + server rebroadcast.

- **2026-07-28:** Entity motion family (PosAndRot/Teleport/Rel/Rot/Velocity/AliveFlags); PlayerData C2S.

- **2026-07-28:** RequestToSpawnEntity server create; WaterSimChunkUpdate inner payload; WaterSet rebroadcast.

- **2026-07-28:** MapChunks + EntitySpawn process paths.
