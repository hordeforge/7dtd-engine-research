# Changelog 3.5.0: stock dedicated server, V3.4.0 b10 to V3.5.0 b16

**Hub:** [`INDEX.md`](../INDEX.md). **Pin:** V **3.5.0** b16
([`../../tools/data/stock_facts.json`](../../tools/data/stock_facts.json)).
**Diff report:** [`v3.4.0-to-v3.5.0-20261221.md`](../../workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md)
(eight lenses; the depot-manifest lens could not run because the V3.5.0 depot
manifest is not cached on this host, so the installed `Data/Config` trees were
diffed directly instead).
**Official notes:** The Fun Pimps' V3.5.0 Stable post (2026-12-09), saved at
`.scratch/v350/tfp-changelog-3.5.0.md`.
**Previous builds:** this build supersedes [`changelog-3.4.0.md`](changelog-3.4.0.md)
(V3.4.0 b10).

This is a bug-fix and platform release. On the dedicated server the assembly
surface grew modestly, one wire package gained a field (a breaking change for
mixed builds), chunk regeneration and generation diagnostics were rewritten,
the per-chunk timestamp writes were removed from the chunk-streaming tick path,
and the vehicle horn trigger model was reworked (client path). Twitch Drops
grants arrive through a new platform backend, `Kraken`, which the dedicated
server does not load.

## 1. Identity

| | V3.4.0 b10 | V3.5.0 b16 |
|---|---|---|
| Version tuple | `(3,40,10)` | `(3,50,16)` |
| Display / wire label | `V 3.4.0` / `V3.4.0 b10` | `V 3.5.0` / `V3.5.0 b16` |
| Steam build id (dedicated) | `26310339` | `27247313` |
| Depot 294422 manifest | `5022117301453546978` | `6598697385532241772` |
| `Assembly-CSharp.dll` sha256 | `00a962dbbb5ef1bb454368322221f9eb4148dc2d548ed2b77244f9bda5ecc167` | `1c29d6724fb11d904658e9b3a866243f160f1810b9e2a4d4d861612a48fe667a` |
| `Assembly-CSharp.dll` bytes | 11752960 | 11809792 |
| Client build id (app 251570) | `26309840` | `27246757` |
| Client `Assembly-CSharp.dll` sha256 | `cb54022ccc862aa673e0ee55dafe67d842b364c8` | `fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f` |
| Client `Assembly-CSharp.dll` bytes | 11980288 | 12038144 |

Steam's `public` branch and the `v3.5.0` branch both resolve to build
`27247313`; `v3.4.0` still resolves to `26310339`. An anonymous `app_update`
without `-beta` installs `V3.2.0` b10 on this host, so the version has to be
named.

## 2. Assembly surface

| Measure | b10 | b16 | Delta |
|---|--:|--:|--:|
| Top-level types | 4468 | 4487 | +19 |
| Methods with body (top-level) | 44747 | 44946 | +199 |
| All types (incl. nested) | 7549 | 7585 | +36 |
| All methods with body | 54064 | 54276 | +212 |
| IL instructions | 1754946 | 1760398 | +5452 |
| Top-level `NetPackage*` | 194 | 194 | 0 |

Changed bodies: 1724 (712 added, 520 changed, 492 removed). Signature changes:
314 (246 added, 14 changed, 54 removed). Enum changes: 33 (25 added, 1 changed,
7 removed). Type metadata changes: 446 (99 added, 273 changed, 74 removed).

## 3. Wire protocol

The registered package set did not move: 194 top-level `NetPackage*` classes
(including `Audio.NetPackageAudio`), 190 registered ids, metadata order
identical to V3.4.0, no package added or removed. The V3.5.0 id table is
**measured** from a live V3.5.0 b16 join on 2026-12-21: the server's id-0
payload carried the same 190 names in the same order as V3.4.0
(`workspace/outputs/wire/netpackage-ids-v3.5.0.json`; 52 ids observed as
envelope traffic; [protocol-packages.md](../network/protocol-packages.md)
§1.6.1). The Steam client auto-updated to V3.5.0 b16 (build `27246757`,
`Assembly-CSharp.dll` sha256 `fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f`,
12038144 bytes); client-only surface docs were not re-dumped.

One package's byte layout changed, and it is a breaking change for a peer on
the older build:

- **`NetPackageAddRemoveBuff`** gained a trailing `instigatorItemName` string
  after the existing vector. It is set only by `MinEventActionAddBuff` (from
  the applied item's XML name), stored in `BuffValue.InstigatorItemName`, and
  used to fill `CauseOfDeathItemId` when the buff kills the entity. Old and new
  readers disagree on the declared payload length, which surfaces as an
  `InvalidDataException` and a disconnect.

Handshake strings move with the tuple: package ids advertise `1 3.50.16`, GSI
sends `V.3.50.16`, the login long string sends `V 3.5.0` for both version and
compat version, and the version authorizer rejects a V3.4.0 minor (40) peer.
The 17-byte `0xCA` pre-auth challenge, the 10 pre-auth packages and the
`authstate_*` strings are unchanged. `GameInfoString.SessionId` (= 20) was
added but is not set by `BuildGameServerInfo`.

## 4. Save and on-disk formats

No record version moved: `Constants.CurrentSaveVersion` is still 23,
`PlayerDataFile` 62, its inner versions 38 and 47, `Bag`, `Equipment` and
`TEFeatureStorage` bodies are unchanged. `WorldState.SaveLoad(Stream)` shrank
from 926 to 922 IL in two places only: its catch handler was rewritten to the
new coded log call (4 fewer instructions), and the literals passed to the
version reader changed from `1,3,40,10` to `1,3,50,16` (ignored by the reader,
not part of the bytes). A b10 world loads on a b16 server.

## 5. Data and config

`Data/Config` is 60 files in both builds, 0 added, 0 removed, 5 changed:

- **`shapes.xml`** (+4876 B): `LightOpacity="0"` is set on 106 shapes, so light
  passes through windows and crops behind them grow. 49 shapes in the Windows
  category remain unset.
- **`progression.xml`** (+1254 B): the rank-5 Physician Euthanizer now rolls
  `.perkPhysicianEuthanizerRoll` once and applies the new victim buff
  `buffPhysicianEuthanized`.
- **`buffs.xml`** (+531 B): the Euthanizer kill became a self-only victim buff,
  the fall damage type changed from `break` to `falling`, `ModifyStats` gave
  way to `Damage`, and `buffLegSprained`/`buffArmSprained` joined the
  requirement lists that stop both at once.
- **`items.xml`** (+13637 B): 16 DLC cosmetic armor items added, no existing
  item property changed.
- **`Localization.csv`** (+9559 B): 26 rows added.

`xmlsToLoad` and every `behaviour` number in `stock_facts.json` are unchanged.
Twitch Drops are not a data change: the drop items and entitlement sets already
existed, and the grant arrives with the new `Platform.Kraken` backend
(`Platform.Kraken` and `BhvrKraken` DLLs added, `platform.cfg` gains
`backendplatform=Kraken`). The dedicated server skips Kraken in
`Factory.CreateInstances`. The full dedicated install also adds 36 icons and
one DLC bundle and drops two bundles.

## 6. Subsystems

### 6.1 Chunk regeneration diagnostics (server background thread)

The old per-chunk timestamp dictionaries and `ChunkCluster.ChunkState` history
are gone. `ChunkCluster.ChunkRegenerationState` (Start, FindingMeshLayer,
GeneratingMeshLayer, AddingMeshLayer, Complete) replaces them, and
`UpdateRegenerationDiagnostic` writes one per-cluster state cell and a
timestamp under a per-instance monitor. Because the old
`UpdateRegenerationState` returned immediately on a dedicated server, the
new code removes the "client only" early return and pays the monitor and
`UtcNow` on every state transition of each regenerated chunk layer, on the
`ChunkRegeneration` thread (started unconditionally by `ChunkManager.Init`).
Mesh-layer selection and regeneration decisions are unchanged.

Two related hot-path changes: `ChunkManager.DetermineChunksToLoad` no longer
writes `chunkGenerationTimestamps[key] = DateTime.UtcNow` into a static
concurrent dictionary for every chunk of every observer on each call (this is
the server streaming tick path), and `ChunkProviderGenerateWorld` gained
per-chunk `DiagnosticGenerationStart/End` monitor and timestamp writes on the
server generation thread while the per-call stopwatch restart left
`GenerateSingleChunk`. `LogCurrentChunkGeneration` now reports last start and
end chunk keys and elapsed time, and has a defect: it computes X/Z from the
end chunk and discards them, so the end line reuses the start chunk's X/Z.
`Chunk.FormatRegenerationLayers` was replaced by
`GetNeedsRegenerationDebugString` and `GetNeedsCopyingDebugString`.

### 6.2 Console commands

`ConsoleCmdLogFellThroughWorldDebugInfo` (aliases `ftw`, `fellthroughworld`)
is removed and `ConsoleCmdLogChunkGenerationDebugInfo` (`lcg`, alias
`logChunkGenerationState`) is added; `ftw` survives as an `lcg` subcommand.
The command registry has 190 rows in both builds and no permission level
changed. The new command is marked client-executable, so a remote admin's
invocation routes to the admin's client.

### 6.3 Vehicle horn triggers (client path)

`EntityVehicle` gained a per-controller trigger refcount dictionary and keeps
the nearest controller whose `CanActivate(driver)` is true, instead of the
single last-entered slot. `TraderDoorController` is keyed by Transform rather
than position, and the lifecycle cleanup (world unload, entity unload, chunk
transform pooling, block entity unload/remove/destroy) releases references.
This explains the TFP fixes: honk opens the nearest gate, the prompt survives
overlapping or multi-part vehicles, and honk keeps working after travel or
save load. Honk eligibility moved from a precomputed placement check at load
to `TEFeatureDoor.CanHonkOpen(player)` per honk. The server-side reach is
the shared cleanup calls in `World.UnloadWorld`, `EntityVehicle.OnEntityUnload`
and `Chunk.poolBlockEntityTransform`, plus controller construction during
dedicated collision-chunk copying; see
[vehicles-drones-turrets.md](../gameplay/vehicles-drones-turrets.md) §4.2.
The horn path is driven from the local player.

### 6.4 Log and error-code migration

Many changed bodies are the same rewrite: `Log.Error` plus `Log.Exception`
pairs become `Log.Exception(ex, message, subsystem, SdtdErrorCodes)`. Server
paths affected include `WorldState.SaveLoad` (`Engine.Terrain` 200100),
`EntityCreationData.ApplyToEntity` (`Entity` 500200), `ChunkSnapshotUtil.LoadChunk`,
`Chunk.read`, `World.Read*Volumes`, `SleeperVolume`, `EventPrefabs.Load`,
`Prefab`, `NetPackageVehicleDataSync`, `VehicleManager.Update` and
`Vehicle.SetupProperties`. No logic or format changed in these hunks, but log
text and the log sink changed.

### 6.5 Chunk decoration NRE (known issue)

TFP lists a possible NRE in chunk decoration generation on new games. No body
change matches it: `tryToDecorate`, `decorate`,
`updateDecosAllowedForChunk`, `updateDecorationsWherePossible` and
`OnChunkSyncedAndDecorated` hash the same in both builds, and `DecoManager`
has no changed bodies. A fresh V3.5.0 b16 Navezgane new game driven with
chunk observers at `0,0`, `190,-144` and `941,-1566` loaded 81 chunks and two
trader POI areas without a decoration NRE in the server log
(`.scratch/v350/deco-run/server.log`); the issue remains in the shipped server
DLL and the exact trigger was not found. The strongest unchanged-code
candidate is the unchecked `PrefabCache.GetPrefab` result before
`Prefab::CopyIntoLocal` in
`WorldDecoratorPOIFromImage.DecorateChunkOverlapping`
(`il/full-v3.5.0/_global/WorldDecoratorPOIFromImage.il.txt:626-636`); see
[chunk-providers.md](../world/chunk-providers.md) §3.3.

### 6.6 Official-note item ledger

Every item in the saved TFP notes
(`.scratch/v350/tfp-changelog-3.5.0.md`) is classified below. "Not located"
means no matching change exists in the dedicated `Assembly-CSharp.dll`,
`Data/Config`, prefab XML or dedicated install assets; those items are
client-only or outside the dedicated artifacts.

| Official item | Evidence and status | Owning doc |
|---|---|---|
| Past Twitch Drops granted to all linked players | No data grant row: drop items already at `Data/Config/items.xml:18562`, `:18582`, `:18642`, `:18730`, `:18748`; `twitch.xml` and `twitch_events.xml` unchanged; grant is external `Platform.Kraken` account side, skipped on dedicated by `Factory.CreateInstances` | [twitch-integration.md](../social/twitch-integration.md) §3 |
| Crops grow behind windows | 106 `<shape>` elements gain `LightOpacity="0"` (example `Data/Config/shapes.xml:15866`); 49 `Windows`-category shapes remain unset | [blocks.md](../world/blocks.md) § Light opacity |
| Honk opens nearest gate | `EntityVehicle.UpdateHornActivation(EntityPlayer)` scans `hornTriggerCounts` for the nearest `CanActivate` controller; `UseHorn` refreshes at IL=65 | [vehicles-drones-turrets.md](../gameplay/vehicles-drones-turrets.md) §4.2, [tile-entities-power.md](../gameplay/tile-entities-power.md) § TEFeatureDoor |
| Updated game mode icons | Not located: no changed Config, prefab, UI XML or IL reference in the dedicated install; client art asset | none |
| Server browser list totals add up | Client-only `Platform.EOS.SessionsClient` gains `SessionsResult`/`SessionsGroup`/`SessionGrouping`; `searchFinishedCallback` (IL=416) groups by IP+port (`GameInfoString` 7, `GameInfoInt` 0), sets `HasServerKey` and `SessionCount` (IL_03DD, `SessionsClient.il.txt:1252`) | [server-browser-prefabs.md](../admin/server-browser-prefabs.md) §5 |
| Stun baton no longer kills players it was not aimed at | `progression.xml:3220-3240` one roll, `AddBuff target="other" buffPhysicianEuthanized` with `IsAlive` and victim tag `zombie,animal,bandit`; old self buff kill removed | [progression.md](../gameplay/progression.md) § V3.5.0, [buffs.md](../gameplay/buffs.md) §1.3 |
| Euthanizer perk works properly | `buffs.xml:3445-3472` splits feedback-only `buffPhysicianEuthanizer` from hidden victim `buffPhysicianEuthanized` (Health `-25000`) | [buffs.md](../gameplay/buffs.md) §1.3 |
| Steam invites work on Linux | `JoinSessionGameInviteListener.Init` IL=25 adds `GameRichPresenceJoinRequested`; `Friends_RichPresenceJoinRequested` IL=33 parses `+connect_lobby <id>` via `tryParseConnectLobby` IL=36; `LobbyHost.LobbyCreated_Callback` IL=162 sets rich-presence connect string; `RichPresence.updateConnectRichPresence` IL=23 | none (platform/client path) |
| Arrows appear correctly with a bow equipped | `ItemActionLauncher.StartHolding` IL=26 finds missing `ProjectileJoint` on the model and calls `TryToAddProjectiles` IL=40; new `OnHoldingUpdate` IL=10 retries while `projectileTs.Count==0` and `Meta!=0`; `ItemActionCatapult.OnHoldingUpdate` IL=19 delegates | [items.md](../gameplay/items.md) § V3.5.0 b16 item code delta |
| White River quest shows its distance | Not located in dedicated artifacts: `quests.xml`, `gameevents.xml` and quest localization unchanged; `ObjectiveGoto`, `QuestClass`, `XUiC_QuestEntry` and quest window bodies identical | [quests-challenges.md](../content/quests-challenges.md) § V3.5.0 b16 |
| No broken and sprained arm at the same time | `buffs.xml:4646` leg trigger and `:5135` arm trigger add the matching sprained buff to the `!HasBuff` list | [buffs.md](../gameplay/buffs.md) §1.3 |
| Scrapping armor updates parts in real time | `ItemActionEntryScrap.OnActivated` IL=244 resolves `XUiC_ItemStack.Source` (IL=54) and writes `ItemStackGrid.SetItem` or `Inventory.SetItem` instead of controller-only `set_ItemStack` | [items.md](../gameplay/items.md) § V3.5.0 b16 armor scrapping and workstation/campfire consumption |
| Items consumed from campfire inventory | Campfire uses `BlockCampfire : BlockWorkstation` and `XUiC_WorkstationGrid` location 7; item-use coroutine IL=133 detects null source + location 7, builds a one-item `ItemStackGrid` and calls `Inventory.SimulateActionExecution`; `XUiC_ItemActionList` guards the workstation entry | [items.md](../gameplay/items.md) § V3.5.0 b16 armor scrapping and workstation/campfire consumption |
| Quest rally marker appears on Bert Englund Residence | `Data/Prefabs/POIs/house_old_gambrel_04.xml:119-121` adds `Rally` `20, 5, 5`, `:40` adds `AllowDecorations=True`; `Localization.csv:401` maps the prefab to Bert Englund Residence | [quests-challenges.md](../content/quests-challenges.md) § V3.5.0 b16 |
| Honk to open trader/gate doors keeps working after travel or save load | `EntityVehicle.OnEntityUnload` calls `ClearHornTriggers` IL=9427; `World.UnloadWorld` calls `TraderDoorController.OnWorldUnloaded` IL=384; `Chunk.poolBlockEntityTransform` calls `RemoveTraderDoorController` IL=9318 | [vehicles-drones-turrets.md](../gameplay/vehicles-drones-turrets.md) §4.2, [world-chunks.md](../world/world-chunks.md) |
| Honking no longer opens the wrong door | `TraderDoorController.ControllerDictionary` keyed by `Transform`; `Add` removes an existing entry first; `TEFeatureDoor.RemoveHonkController` removes only its own controller | [tile-entities-power.md](../gameplay/tile-entities-power.md) § TEFeatureDoor |
| Honk prompt survives overlapping gates and multi-part vehicles | `EntityVehicle.hornTriggerCounts` refcount per controller and `vehiclesInside` list; enter increments, exit decrements and removes at zero; activation keeps the nearest eligible controller | [vehicles-drones-turrets.md](../gameplay/vehicles-drones-turrets.md) §4.2 |
| Censored zombie Boe cap texture | Client asset delta: `Data/Addressables/Standalone/zombies_assets_entities/zombies/boe.bundle` sha256 `a0217167...` to `c70fe493...`; `Data/Bundles/Standalone/Entities/Entities` and `trees` plus manifests differ; `entityclasses.xml` and DLL code unchanged | none (client texture asset) |
| Rare error joining when friend and party invites arrived early | Not isolated. The only invite-path delta is the Steam rich-presence listener above; `InviteManager` and party invite code are unchanged; the `StartAsClient`/`NetPackageWorldTime` flag is analytics-only | none |
| Steam overlay still does not work on Linux | Not located: `Platform.Steam.User.GameOverlayActivated` IL=6 unchanged; no managed overlay path change; client/Steam runtime | none |
| Loot all while consuming item leaves a lootable empty container | No matching change in loot-all/container UI code or data; remains open in b16 | [items.md](../gameplay/items.md) (item framework) |
| Possible NRE when generating chunk decorations (new games only) | Decoration bodies unchanged; fresh Navezgane run with 81 chunks and trader POIs produced no NRE; candidate unchecked `PrefabCache.GetPrefab` result before `Prefab::CopyIntoLocal` in `WorldDecoratorPOIFromImage.DecorateChunkOverlapping` IL_0497/IL_04B4 | [chunk-providers.md](../world/chunk-providers.md) §3.3, [world-generation.md](../world/world-generation.md) |
| Cannot join p2p or server on Mac with French client language | Not located in dedicated DLL or data; no matching language/join/network body or config change | none |
| Changing Language options on macOS freezes the game with an exception | Not located: only `GameIO.OpenExplorerOnMac` and `ModManager.LoadLocalizations` change, both log/error-code only; client platform issue | none |

## 7. Where each fact lives

| Fact | Doc |
|---|---|
| Package ids, layout change, handshake strings | [`../network/protocol-packages.md`](../network/protocol-packages.md), [`../network/protocol.md`](../network/protocol.md) |
| Console command delta | [`../admin/console-commands.md`](../admin/console-commands.md) |
| Chunk regeneration state, streaming timestamps | [`../world/world-chunks.md`](../world/world-chunks.md), [`../world/chunk-providers.md`](../world/chunk-providers.md) |
| Save path | [`../world/save-region.md`](../world/save-region.md), [`../world/save-persistence.md`](../world/save-persistence.md) |
| Vehicle horn model | [`../gameplay/vehicles-drones-turrets.md`](../gameplay/vehicles-drones-turrets.md), [`../gameplay/tile-entities-power.md`](../gameplay/tile-entities-power.md) |
| Euthanizer, fall damage, sprained arms | [`../gameplay/buffs.md`](../gameplay/buffs.md), [`../gameplay/progression.md`](../gameplay/progression.md) |
| Shapes light opacity, DLC armor, localization | [`../world/blocks.md`](../world/blocks.md), [`../gameplay/items.md`](../gameplay/items.md) |
| Twitch Drops platform backend | [`../social/twitch-integration.md`](../social/twitch-integration.md) |
| Coverage and residuals | [`../meta/coverage.md`](../meta/coverage.md), [`../meta/residuals.md`](../meta/residuals.md) |
| Per-item delta ledger (all eight lenses, zero unclassified) | [`../inventories/v3.5.0-delta-ledger.md`](../inventories/v3.5.0-delta-ledger.md) |

## 8. Verified against the build

- Dedicated V3.5.0 b16 install fetched by `steamcmd -beta v3.5.0`, build
  `27247313`; a re-run `validate` passed. Both installs pinned by DLL sha256.
- Headless dedicated boot: `Version: V 3.5.0 (b16)` and `StartGame done` at
  25.2 s, clean `Shutdown handler: cleanup`.
- `Data/Config` trees compared directly (the V3.5.0 Steam depot manifest is not
  cached, so the manifest lens was skipped; the V3.4.0 install was verified
  against its cached manifest, 60/60 files).
- Registry and id order re-derived from the assembly and cross-checked against
  the V3.4.0 measured table.
- Live V3.5.0 b16 join: Steam client auto-updated to build `27246757`, joined
  the stock V3.5.0 dedicated server over loopback, `VersionCheck authorization
  successful`, `PlayerLogin: <V 3.5.0>`, id-0 payload `ver=1 3.50.16 count=190`
  with the same 190 names and order as V3.4.0, 52 ids observed on the wire
  ([protocol-packages.md](../network/protocol-packages.md) §1.6.1).
- Fresh Navezgane new-game runtime check: headless V3.5.0 b16 dedicated server
  with `chunkobserver` at `0,0`, `190,-144` and `941,-1566` loaded 81 chunks
  and two trader POI areas without a decoration NRE
  (`.scratch/v350/deco-run/server.log`,
  `.scratch/v350/deco-run/evidence.txt`).
- Client server-browser totals path verified in IL: new
  `SessionsResult`/`SessionsGroup`/`SessionGrouping` types and
  `SessionsClient.searchFinishedCallback` set `HasServerKey` and
  `SessionCount`; no dedicated entry point calls it
  ([server-browser-prefabs.md](../admin/server-browser-prefabs.md) §5).
- Dedicated `TraderDoorController` construction verified in IL:
  `GameManager.Update` calls `ChunkManager.CopyChunksToUnity` on dedicated,
  collision chunks reach `Chunk.OnDisplayBlockEntities`, `bHasTransform` is
  set, and `TEFeatureDoor.SetBlockEntityData` registers the controller
  ([vehicles-drones-turrets.md](../gameplay/vehicles-drones-turrets.md) §4.2).
- `LogCurrentChunkGeneration` end-chunk X/Z defect confirmed: the no-argument
  `lcg` command routes locally from telnet and server console, and the end
  line reuses the start chunk's X/Z (`IL_00E9`/`IL_00F8` rather than the
  discarded `extractXZ` result at `IL_00B4`).
- `NetPackageAddRemoveBuff` compatibility confirmed: the trailing string fails
  `NetConnectionSimple`'s declared-length check on a mixed peer, and the
  `VersionAuthorizer`/`EqualsMinor` gates reject a V3.4.0 peer before that;
  there is no field-level negotiation for a middleware rewrite.

## 9. Unknowns left open

- Where the chunk-decoration NRE is thrown: the decoration bodies did not
  change, and a fresh Navezgane run with 81 chunks and two trader POI areas
  did not reproduce it. The trigger needs another biome, POI or RWG world, or
  the failing stack trace; the unchecked `PrefabCache.GetPrefab` result before
  `Prefab::CopyIntoLocal` in `WorldDecoratorPOIFromImage.DecorateChunkOverlapping`
  is the leading candidate.
- Client-only TFP items not located in dedicated artifacts: updated game mode
  icons, White River quest distance, the rare early friend/party invite join
  error (only the Steam invite listener changed; no party or early-queue code
  changed), joining a p2p/server on Mac with French language, the macOS
  Language-options freeze, and Steam overlay on Linux. Client-only assets and
  UI were not re-dumped; the Boe cap fix exists only as a changed client asset
  bundle (`boe.bundle` and `Entities`/`trees`).
- The loot-all container bug remains open in b16: no matching loot-all or
  container UI body or data changed.
- Purpose of the new `GameInfoString.SessionId = 20`: no stock IL reader or
  writer was found in the dump, and `BuildGameServerInfo` does not publish it.
