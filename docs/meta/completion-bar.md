# What "100% documented" means for this corpus

**Owns:** the honest definition of completion for stock dedicated RE, and how to
drive unaccounted → 0 after each game patch or doc edit.
**Not:** a claim that every IL instruction is prose-narrated.
**Hub:** [`INDEX.md`](../INDEX.md). **Coverage tool:** [`coverage.md`](../meta/coverage.md),
[`../inventories/coverage-report.md`](../inventories/coverage-report.md).

---

## 1. Completion is tiered (do not collapse to one %)

| Tier | Meaning | Done when |
|---|---|---|
| **A. Managed map closed** | Every **reached game type** is narrated, catalogued, or classified OOS | `Coverage.exe` **unaccounted = 0** |
| **B. Dedi-critical behaviour closed** | Families 1-11 in [coverage.md](../meta/coverage.md): loop, wire, entities, world, save, net, managers, light/mesh/water, ModEvents | Status **Closed** + residual only non-IL |
| **C. Optional annotation depth** | Per-flag package framing, every console command prose, every TE subclass tick | Never "required" for interop; backlog only |
| **D. Non-IL residuals** | EAC wire, A* library, content XML, client UI (Unity order + LiteNet event dispatch closed 2026-08-09/10) | Listed in [residuals.md](../meta/residuals.md); **cannot** be closed by more managed RE |

**"100% of dedicated managed behaviour"** in this project means **A + B**.  
It does **not** mean C (infinite), and does **not** mean D (impossible from IL alone).

Narrating the **3748 game-type surface** (of 7585 all types incl. nested =
~49.4%) is the achieved, healthy end state: the larger base over-includes
client UI and under-includes reflection; the remaining reached types are
correctly **classified OOS**, not unaccounted (unaccounted = 0).

---

## 2. After every game update or large doc edit

```bash
ASM="$HOME/.local/share/Steam/steamapps/common/7 Days to Die Dedicated Server/7DaysToDieServer_Data/Managed/Assembly-CSharp.dll"
cd tools && ./build.sh --skip-legacy
cd ..
make stock-sync          # pin JSON + sibling gates
MONO_PATH=tools/bin mono tools/bin/Coverage.exe "$ASM" docs docs/inventories/coverage-report.md
# read "Top undocumented" table; drive unaccounted to 0
```

For each unaccounted type:

1. Dump IL (`DumpType` / `DumpMethod` / `Xref`).
2. If dedi sim/wire: **narrate** in a family doc (backtick the type name).
3. If inventory-only leaf: add to the right `docs/inventories/*` with backticks.
4. If client/telemetry/third-party: add to [out-of-scope-surface.md](../meta/out-of-scope-surface.md).
5. Re-run Coverage until unaccounted = 0.

---

## 3. Current pin status (V3.5.0 b16)

| Check | How | Result |
|---|---|---|
| stock_facts vs live ASM | `make stock-check` | exit 0 (V 3.5.0 b16) |
| Unaccounted reached types | `Coverage.exe` | **100%** accounted (3748 game types; narrated 3743 / catalogued 0 / classified 5 / unaccounted 0); whole-assembly unreached gap 0 |
| Families 1-11 | coverage.md Status column | Closed |
| Non-IL residuals | residuals.md §1 | Honest permanent list only |
| Tier A+B | this doc | **Met** for V3.5.0 b16 managed dedi bar |

Optional depth (C) still open by design: rare NetPackage per-flag framing,
full console-command prose beyond the catalog, TE subclass tick minutiae.

**Last cleanup that hit unaccounted=0:** V3.5.0 b16 narration of the analytics
payload and GameLog DTOs, Kraken identity/ticket providers, EOS server-list
grouping helpers, sign editor/client command, `SkinToneTable`,
`ItemValueExtensions`, `EnumBoxCache`, `AssetHandle`/`IAssetManager`,
`MinEventActionDamage` and the remaining whole-assembly gap types.

### Tier-C depth progress (ongoing, never complete)

Closed in recent sessions (still optional, not required for A+B):

| Topic | Doc |
|---|---|
| Cull group clustering + workstation config + action data records | save-region §3.1 / tile-entities-power §4 / items §4.2 |
| World records (WorldCreationData pin, BackedArrays, POI map) | chunk-providers §2 / world-generation §3.5 |
| NetPackage per-type pool record | network §3a |
| TE subclass `UpdateTick` bodies (all 13 overrides, IL sizes + behavior) | tile-entities-power §1.4 |
| Rare per-flag package framing: `SharedQuestData.write` (questEvent switch), `GameEventRequest.write` (u8-capped variables); QuestEvent/PartyActions/WireToolActions/QuestGotoPoint/TurretSpawn confirmed already covered | quests-challenges §8 / protocol-packages §6.18 / §6.21 |
| Dynamic-mesh pipeline records | dynamic-mesh §3/§4 |
| Static-data XML loaders (sounds/weather/materials/music/biome) | dedicated-misc-systems |
| Network leaves (unknown-package decode, NTP probe) | network §1.2 |
| Save-region leaves (protection cache, chunk scopes) | save-region §3.1 |
| EntityFlying base move; mesh helpers; fire spawn; HitLocation | entity-ai D15 / light-mesh-water §3 / dedicated-misc / minevents §7.0a |
| Drone family depth (systems/pathing/mods/sync/commands/frame) | vehicles-drones-turrets §5 |
| Vehicle rescue + EntityItem mesh/cache + EntityHuman leaves | vehicles-drones-turrets §4.3 / loot-economy §6b / weather-environment / entity-ai |
| Twitch server slice (vote queue, manager update, player gates) | twitch-integration §2 |
| EntityAlive/Player leaf hooks + TaskManager + infra records | entity-ai §5.1b / parties-factions / items / dedicated-misc-systems |
| ModEvents payload structs (S- carriers) + SNetPackageInfo | dedicated-misc-systems |
| Requirement framework + the sequence leaves (37 in the catalog) | minevents §7.0a / [sequence-requirements.md](../inventories/sequence-requirements.md) |
| Power block wrappers (block to TE identity) | tile-entities-power §3.7 |
| Block behavior leaves (cactus/hay AABB, sibling remove, forge/sign) | blocks §8 |
| ItemAction leaves (Melee/Cancel/ExchangeItem/DisconnectPower/UseOther/TextureBlock) | items §4.2 |
| Spawn-turret/vehicle preview lifecycle | vehicles-drones-turrets §7.1 |
| EntityPlayer leaves (trader stage, alive reset, quest events) | loot-economy §8 / entity-ai / quests-challenges |
| ASP FindPaths FIFO + `ldc.i4.8` drain | entity-ai §D3.7 |
| Interest exit = `NetPackageEntityRemove` / Unloaded | network §2.2 |
| `Chunk.NeedsSaving` predicate | world-chunks |
| BodyAnimator `defaultCullingMode` vs live cull | entity-ai addendum |
| Raw + sector region headers (`7rr` / `7rg`) | save-region §3.4-3.5 |
| `BuffManager` registry | buffs §1.1 |
| `ClientPowerData` stream modes | tile-entities-power §2.1 |
| Audio/Light/TreeFade/DroneParticle wire fields | protocol-packages §6.21 |
| Explosion Initiate/Client full field lists | protocol-packages §6.14-6.15 (already) |
| PowerItem subtype tick table + power.dat tails | tile-entities-power §3.4-3.5 |
| WireActions SetParent/RemoveParent/SendWires process | tile-entities-power §3.6 |
| Corrected toggle gate (not PowerChildren) | tile-entities-power §3.3 |
| EntitySpawnResponse ToClient process; EntityLookAt | protocol-packages §5.2 |
| SleeperVolume.Tick / UpdateSpawn / Despawn / PlayerTouched | entity-ai §D8.1-D8.4 |
| Workstation/Forge UpdateTick fuel+recipe IL | tile-entities-power §4 |
| Vending rental expiry; Composite feature tick | tile-entities-power §4.5 |
| Package process paths (Collect/Attach/ItemDrop/...) | protocol-packages §6.21.1-2 |
| EmitSmell ProcessPackage no-op | protocol-packages §6.21 |
| Broad §6.21 ProcessPackage authority table | protocol-packages §6.21.2 |
| MinEvent AddBuff/ModifyCVar/Explode Execute | minevents §7.1 |
| Collector/Light/trap TE write tails | tile-entities-power §4.6 |
| SpawnUpdate distance bands re-pin | entity-ai §D3.6 / spawning §2 |
| DamageEntity local early outs; AliveFlags process | protocol-packages §6.11 / §5.5.6 |
| StatChanged/StatsBuff/PlayerStats process IL | protocol-packages §6.16 |
| High-value console Execute IL table | console-commands §2.1 |
| UAIBase chooseAction/updateAction | entity-ai §5.3 |
| Workstation/PoweredTrigger write modes | tile-entities-power §4.6 |
| Quest/Party/GameEvent process IL re-pins | protocol-packages §6.17-6.18 |
| SetBlock + InventoryData hash cache process | protocol-packages §6.1 / §6.13 |
| PlayerInventory -> latestPlayerData | protocol-packages §5.4 |
| LandClaim/Sleeper/Deco/Sign/AddExp/Auth process | protocol-packages §6.19 / §2 / §6.21 |
| NetPackageChunk Process overwrite/add | protocol-packages §3.1 |
| TEFeature composite wire tails | tile-entities-power §4.7 |
| More MinEvent action leaves | minevents §7.1 |
| DamageEntity IL=236 gate order | combat-damage §2 |
| UAI Move/Wander/Attack task leaves | entity-ai §5.3 |
| OnUpdateTick order re-pin | loop §3.2 |
| OnUpdateEntity / OnUpdateLive phase order | entity-ai §2.0 |
| fireShot / DynamicMelee Execute re-pin | items §4.2 |
| EntityStats waitTicks phase machine | entity-stats §1.1 |
| EntityBuffs.Tick IL=179 | buffs §2 |
| BloodMoonComponent.Tick parties | spawning blood-moon section |
| ItemActionEat.consume IL=163 | items §4.2 |
| TickEntities slice formula exact | loop-gmupdate §5.1 |
| ServerConsoleCommand 6-step path | console-commands §2 |
| AddLevelExp IL=161 order | progression §2 |
| Manager Update behaviour re-pins | managers §1 / §1.1 |
| EAI leaf Update/CanExecute IL table | entity-ai §D2 |
| More package Process (chat/quest/score/kill/skill) | protocol-packages §6.21 / §2 |
| TickEntity + path apply helpers | entity-ai §7 |
| ChangeBlocks / SetBlocksOnClients | world-chunks §5.1 |
| Join Authorize/RequestToSpawn/SpawnEntity | server-lifecycle join path |
| GetDamageEntity/Block EffectManager tags | items §4.2 |
| CommandAllowedFor level compare | console-commands §2 |
| DisconnectClient / SavePlayerData order | network §1.3-1.4 |
| OnEntityDeath / dropItemOnDeath | combat-damage §3.1 |
| ItemDropServer 50/chunk cap | loot-economy §6b |
| InventoryTransaction.Apply hash/ops | items inventory section |
| Party AcceptInvite / CreateParty | parties-factions |
| AIDirector CreateComponents order | spawning / loop |
| AwardKill / SetDead | combat-damage §3.1 |
| SleeperVolume.OnTriggered | entity-ai §D8.2b |
| FireEvent fan-out order | minevents §3 |
| SetAttackTarget / SeeCache | entity-ai §5.1b |
| ExplosionServer/Client | protocol-packages §6.14-6.15 |
| LetBlocksFall create path | entity-ai §8 |
| BuffValue.DurationTick | buffs §2 |
| PlayerId / PlayerSpawnedInWorld packages | server-lifecycle join |
| CheckDespawn / player OnUpdateLive | entity-ai §5.1b |
| Explosion AttackBlocks/Entities | protocol-packages §6.14 |
| SaveWorld entry chain | save-region |
| canDespawn / unloadEntity | entity-ai §5.1b |
| AwardKill / AddScoreServer chain | combat-damage §3.1 |
| SimpleRPC holding activate/reset | protocol-packages §6.21 |
| ChatMessageServer / GameMessage | [chat.md](../social/chat.md) |
| SendPackage client filters | network §1.5 |
| GameTimer.updateTimer formula | entity-ai §D6 |
| ThreadManager main-thread drain | loop-gmupdate |
| Astar UpdateGraphs merge size 76 | [loop.md](../loop/loop.md) |
| damageEntityLocal + ProcessDamageResponse | combat-damage §2.1-2.3 |
| EffectManager.GetValue stack | minevents §7.0 |
| ItemValue.FireEvent recursion | items §8 / minevents §7 |
| Sleeper TickSpawnCount + CheckSpawnPos | entity-ai §D8.1-D8.2 |
| Workstation HandleFuel re-pin | tile-entities-power §4.2 |
| EntityStatChanged / StatsBuff Process | entity-stats §5.1-5.2 |
| NetPackageTileEntity Process teBlockId | tile-entities-power §2 |
| QuestObjectiveUpdate event types | protocol-packages |
| UAI all 5 concrete task Start+Update | entity-ai §5.3 |
| More MinEvent leaves (exp/loot/rage/jam) | minevents §7.1 |
| GetLandClaimOwner self/ally/other + offline | server-lifecycle §3.1 |
| EntityTrader.OnUpdateLive open/greet/unload | loot-economy |
| LockRequestServer 5-target cap + maps | dedicated-leftovers §2.2 |
| ServerConsoleCommand 300-char reject | console-commands §2 |
| EntityAliveFlags process bit table | protocol-packages §5.5.6 |
| AddKillXP / SharedKillServer party XP | parties-factions §2.3 |
| EntityItem OnUpdateEntity lifetime | loot-economy §6b |
| DropItemsOnEvent harvest table | blocks §3 |
| PartyQuestChange HandlePlayer | parties-factions §2.3 |
| EAIApproachAndAttackTarget Update phases | entity-ai §D2 |
| EAI Break/Wander/RunAway/Ranged leaves | entity-ai §D2 |
| updateTasks freeze + GroupFallingBlocks | entity-ai §5.1b / §8 |
| FallingBlock crush damage + land drops | entity-ai §8 |
| Stability queueStabilityAvail cap 200 | [stability.md](../world/stability.md) |
| getMaxStabilityAround + ChangeStability | [stability.md](../world/stability.md) |
| TurretTracker 120s save; vehicle attach | vehicles-drones-turrets |
| World.CanPlaceBlockAt claim/trader/bounds | blocks §6 |
| IsLandProtectedBlock + bounds soft edge | server-lifecycle §3.1 |
| Chunk.SetBlockRaw silent write path | world-chunks §5.0 |
| DecoManager.UpdateTick thread queues | managers §1.1b |
| PlantGrowing + TorchHeatMap + WBT execute | blocks §7 / save-region §3.6 |
| NotifyActivity + CheckToSpawn 25/20% | aidirector.md |
| BlockLiquidv2 Emissions/ChangeToAir | light-mesh-water.md |
| ChangeThis pack + SpawnScouts bands | light-mesh-water / aidirector |
| Chunk activity AddEvent/Decay/240s | aidirector.md |
| Liquid Evap/Flow damage packing | light-mesh-water.md |
| Scout horde SpawnUpdate/UpdateHorde | aidirector.md |
| Drone idle/follow/sentry + turret findTarget | vehicles-drones-turrets |
| Turret shouldIgnoreTarget + Fire ammo | vehicles-drones-turrets |
| spawnHordeNear CreateHorde counts | aidirector.md |
| trackTarget/canHitEntity + FindScoutStartPos | vehicles / aidirector |
| Investigate pos + neighbor cooldown delays | entity-ai §D3.8 / aidirector |
| GetGroupPositions / DoMoveIntoFollowPos repath | vehicles-drones-turrets |
| TickActiveSpawns drain + heal medical 0.67 | aidirector / vehicles |
| Scout Update finish + Horde.Tick + CanAttack | aidirector / vehicles |
| AIHordeSpawner.Tick radii + Weapon cooldown | aidirector / vehicles |
| MachineGun/Stun/Heal Fire + PartySpawner Tick | vehicles / aidirector |
| SetupGroup duration*1000 + heal type priority | aidirector / vehicles |
| CanSpawn cap + SetPartyLevel gsScaling + teleport | aidirector / vehicles |
| CalcPartyLevel diminishing + setState transitions | aidirector / vehicles |
| get_gameStage formula + GameStage static defaults | progression / aidirector |
| GetLootStage POI/biome + passives 159/160 | loot-economy.md |
| Party GetHighestLootStage wrappers | loot-economy.md |
| getProbability passive 79 + SpawnLootItemsFromList | loot-economy.md |
| GetSandboxProb + RandomSpawnCount ±0.49 | loot-economy.md |
| RandomCountFromSandboxTags category table | loot-economy.md |
| GetCountMultiplier enum + BM weather storm defer | loot / weather |
| dropItemOnDeath passive 80 + BlockDestroyed 500 m | combat / quests |
| DropBagServer lootDrops vs bag paths | combat-damage.md |
| LootDropPick weighted + OnBlockStartsToFall Air | combat / stability |
| AttackEntites body mult + DamageRecord apply | protocol-packages §6.14 |
| explode ExplodeGroup delay=3 + FrameUpdate budget | protocol-packages §6.14 |
| Interest enter package order (Speeds/Velocity) | [network.md](../network/network.md) §2.1 |
| EntityBuffs.Tick MinEvent 0/1/2/3 order | buffs.md |
| BuffClass.FireEvent canRun + StartSequence | buffs / game-events |
| SeekTarget kill distances + OnEntityUnload | aidirector / entity-ai |
| CalcSpawnPos + unloadEntity teardown pipeline | aidirector / entity-ai |
| CheckDespawn band table + horde canDespawn | entity-ai.md |
| AddBuff BuffStatus 0..5 + ResetDespawnTime | buffs / entity-ai |
| HasImmunity passive 197 + CanSee caches | buffs / entity-ai |
| FriendlyFireCheck PvP modes + CanEntityBeSeen LOS | buffs / entity-ai |
| GetSeeDistance/DetectUsScale + volume touch | entity-ai.md |
| CalcSenseScale FeralSense + CheckTouching pads | entity-ai.md |
| TouchGroup/Touch wake + GetClosestPlayerSeen | entity-ai.md |
| Sleeper wake/passive net + crouch detect | entity-ai.md |
| PlayerStealth.TickServer + PrefabTriggerData | entity-ai.md |
| CalcVolume/NoiseCleanup + GetStealthLightLevel | entity-ai.md |
| NotifyNoise heat/sleeper + AddNoise sort | entity-ai / aidirector |
| CheckSleeperVolumeNoise + Attract/Smell ticks | entity-ai.md |
| SmellUpdateItemsAndBlood wet/shelter path | entity-ai.md |
| SmellCountItems/ToRadius + EntityStealth bits | entity-ai.md |
| SpawnPointIsHidden rays + SetClientLevels | entity-ai.md |
| FindFathestSpawn + ResetSpawnsAvailable | entity-ai.md |
| Chunk.CanSleeperSpawn + CalcGameStageAround 100 m | entity-ai.md |
| SleeperVolume.Spawn async + SetSleeper | entity-ai.md |
| UpdatePlayerTouched mult + TriggerSleeperPose | entity-ai.md |
| SpawnZombie vulture / bonus loot path | aidirector.md |
| SeekTarget 1200 attack + Reset fields | aidirector.md / entity-ai.md |
| IsPlayerATarget Level/BM-dead + FindPartyTarget | aidirector.md |
| MinScript.Run interpreter start | entity-ai.md |
| MinScript.Tick opcode table + CalcBestDir | entity-ai.md / aidirector.md |
| GetAliveCount + BM Tick 1.8 / SetScaling | entity-ai.md / aidirector.md |
| isBestTask MutexBits + OnUpdateEntity buff path | entity-ai.md |
| CheckDespawn source bands + IsAttackValid | entity-ai.md |
| CanSee ray/stealth + Attack target-now | entity-ai.md |
| UseHoldingItem + AStar/ASP FindPath enqueue | entity-ai.md |
| SetRevengeTarget 500 + AwardKill magnum flag | combat-damage.md |
| ClientKill + OnDeathUpdate + FireEvent fan-out | combat-damage.md |
| EntityDied ClearedUpdate pref 88 + AddScore weights | entity-ai.md / combat-damage.md |
| EntityActivityUpdate top-N clamp + cloth radii | entity-ai.md |
| EAISetAsTargetIfHurt + Approach CanExecute | entity-ai.md |
| EAITarget.check + Wander/Ranged CanExecute | entity-ai.md |
| BreakBlock AttackBlock delay + FindEnemy | entity-ai.md |
| DestroyArea/ApproachSpot/Dodge CanExecute | entity-ai.md |
| EAILeap + SetMoveTo + RandomPositionGenerator | entity-ai.md |
| CheckPath + moveSpeed passives 133-135 + SetPath | entity-ai.md |
| pathFollow radii + ImprovePath + hasHome | entity-ai.md |
| DamageEntity consecutive 30 + passives 161/40 | combat-damage.md |
| SpawnEntityInWorld registration + BuffValue.Tick | [spawning.md](../gameplay/spawning.md) / [buffs.md](../gameplay/buffs.md) |
| NetEntityDistribution SEnts distances + Remove | [network.md](../network/network.md) |
| AIDirector AddPlayer + BM party join 80 m | aidirector.md |
| CreateNewParty + RemovePlayer/AddMember | aidirector.md |
| BloodMoonComponent.Tick party round-robin | aidirector.md |
| Start/EndBloodMoon + KillPartyZombies | aidirector.md |
| ClearParties + CalcNextDay frequency/range | aidirector.md |
| Wandering TickNextTime + MoveHelper early gates | aidirector.md / entity-ai.md |
| DigStart/DigUpdate + StartJump + stuck clear | entity-ai.md |
| DigStop + CalcMoveDist + BuffClass.Tick | entity-ai.md / buffs.md |
| StartJumpMotion + DurationInSeconds /20 | entity-ai.md / buffs.md |
| UpdateJump states + fallHitGround damage | entity-ai.md |
| ChooseFallBehavior + FallHitGround destroy | entity-ai.md |
| OnUpdatePosition step/speed + ExecuteFall stub | entity-ai.md |
| SetMovementState + MoveEntityHeaded/Default | entity-ai.md |
| JumpMove + MaxVelocity 5 + speed passives | entity-ai.md |
| entityCollision + Move accel + crouch/climb | entity-ai.md |
| UpdateFall + set_Crouching + aabb clip | entity-ai.md |
| updateCurrentBlockPosAndValue biome/walk | entity-ai.md |
| CalcIfInElevator + onNewBiomeEntered | entity-ai.md |
| CheckDismember crawler/cripple + CalcDamage | combat-damage.md |
| GetDismemberChance + armor 41/163 + ExecuteDismember | combat-damage.md |
| SetupCrawler walkType 21 + HeadshotMode | combat-damage.md |
| EntityHuman/AvatarHuman TurnIntoCrawler + SpawnParticle | combat-damage.md, entity-ai.md |
| Trader eject teleport + dynamic ragdoll flags | loot-economy.md, entity-ai.md |
| StartJumpSwimMotion + IsWalkTypeACrawl + KillLootContainer | entity-ai.md, combat-damage.md |
| DigUpdate digActionTicks 18/4/14 + organic Hit | entity-ai.md |
| CopyPropertiesFromEntityClass IL=1128 full config copy | entity-ai.md D8.6 |
| updatePauseState save-on-pause + pause apply | loop-gmupdate.md Phase A2 |
| PlayerDisconnected path + MemoryPools.Cleanup + reason 2 | [server-lifecycle.md](../admin/server-lifecycle.md) §3.2 |
| Spawn-near-friend InForest biome gate = Forest/PineForest only | protocol.md post-spawn |
| EAIManager.CopyPropertiesFromEntityClass IL=199 + ParseTasks IL=111 | entity-ai.md D8.7 |
| GetRandomSpawnPositionMinMaxToPosition IL=240 ring/disc sampler | [spawning.md](../gameplay/spawning.md) §6.1 |
| GetSpawnWalkType IL=9 + GameUtils.GetViewDistance IL=10 | entity-ai.md D8.6 / server-lifecycle |
| SetupEntityCreationData ECD builder + CreateEntity wrapper | [spawning.md](../gameplay/spawning.md) §7 |
| ChunkManager.AddChunkObserver IL=15 + GetPlayerDataFromEntityID IL=10 | world-chunks §4.0 / spawning §6.1 |
|  IL=244 custom commands + EntityPlayerLocal | entity-ai.md D8.6a |
| PlayerSpawnedInWorld IL=127 full body (Died SetAlive, JoinedGame msg, waypoints) | [server-lifecycle.md](../admin/server-lifecycle.md) §3 |
| EntityClass cctor prop-name table + GetActivationCommands IL=51 | inventories/entityclass-props.md / entity-ai D8.6a |
| DynamicProperties.ParseData IL=75 + ParseKeyData IL=29 (k=v; pairs) | entity-ai.md D8.7 |
| SendChunksToClients IL=216 body (cap 3/tick, reverse reloads, map pkgs) | [world-chunks.md](../world/world-chunks.md) §4.0a |
| GameStats/GamePrefs index tables (82 + 317 rows) | inventories/gamestats-gameprefs.md |
| Activation command defaults/reorder (grab, storage-after-heal/horn) | entity-ai.md D8.6a |
| EntityVulture.updateTasks IL=1344 flight AI state machine | entity-ai.md D15 |
| EntityVulture helper leaves (reposition, strike, FindTarget, course, home) | entity-ai.md D15 |
| Air-drop family: CreateFlightPaths/Plane/Tick/crate landing (IL 355/74/193/103) | spawning.md spawn leaves |
| EntityClass.FromString GetHashCode + ItemStack.FromString + SetAttackTargetClient | entity-ai.md D8.6 / §5.1b |
| Chunk load/unload lifecycle (OnLoad/OnUnload/OnLoadedFromCache/layer cb) | world-chunks.md §4.0b |
| ChunkCustomData expiry + UnloadEntities skip rules | world-chunks.md §4.0b |
| GameStateManager.InitGame + GameMode.StartRound + Init GameStats bootstrap | server-lifecycle.md §2.1 |
| EntityClass.Init IL=1465 config source + tier calc + flags parse | entity-ai.md D8.6b |
| ItemClass.GetItem resolver + Constants pins (see distance 48, port 26900) | entity-ai.md D8.6 / CHANGELOG |

Remaining catalogued-only mass is mostly console commands (catalog rows), residual
MinEvent presentation leaves, client-shared helpers. Further UAI is only
considerations / action scoring XML, not more task subclasses (only 5 exist).
Promote only when a clone or optim lever needs the behaviour.

---

## 4. Why literal "every behaviour" is impossible

| Surface | Why IL cannot finish it |
|---|---|
| Unity MB execution order | Prefab/project settings, not CIL |
| Entity GO `enabled` on pure dedi | Runtime observation |
| LiteNet event dispatch (managed) | Closed 2026-08-10 ([network.md](../network/network.md) §4.0); EAC wire | Native / anti-cheat black box |
| A* Pathfinding Project internals | Third-party library |
| XML content (blocks, loot, buffs) | Data files, not loop IL |
| ModEvents who registers | Content/mod dependent |

These stay in [residuals.md](../meta/residuals.md). Closing them is product/ops/runtime
work, not more narrative RE.

---

## Related docs

| Doc | Role |
|---|---|
| [coverage.md](../meta/coverage.md) | The census tiers this bar defines |
| [residuals.md](../meta/residuals.md) | What stays open regardless of narration |
| [INDEX.md](../INDEX.md) | Hub |

## Changelog

- **2026-09-28:** Section 3 re-pinned to V3.2.0 b10 (3692 game types, narrated 3688,
  classified 4, unaccounted 0), matching `inventories/coverage-report.md` and
  `tools/data/stock_facts.json`. The 2026-08-08 counts below are superseded.
- **2026-08-08:** Census pin refreshed to 1841 narrated / 0 unaccounted (corrected AC-only game base 3574).
- **2026-08-07:** Initial completion-bar definition after Coverage unaccounted=4 cleanup drive.
