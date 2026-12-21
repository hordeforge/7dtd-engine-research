# Curiosities

Generated from [`curiosities.json`](curiosities.json). Do not edit.

Strange, dead or broken things found in the dedicated server while building the atlas, with evidence for each entry.

## Bugs (6)

### Trailing buff instigator string breaks mixed-version peers

NetPackageAddRemoveBuff gained a trailing instigatorItemName string in V3.5.0, but the server has no field-level negotiation for it. A V3.4.0 reader stops after six fields and a V3.5.0 reader expects a final string, so a mixed pair fails the NetConnectionSimple declared-length check and disconnects even if the version gate is bypassed.

[Buff instance lifecycle](machines/gameplay/buffs-lifecycle.md) · `docs/network/protocol-packages.md:202-288` · stated in the corpus documentation

### lcg reports start chunk X/Z on the end-chunk line

LogCurrentChunkGeneration extracts X/Z from lastGenerationStartChunk once and then calls extractXZ(lastGenerationEndChunk) while discarding the result. The end-chunk log line therefore reuses the start chunk's X/Z, though generation, decoration, and region-load decisions are unchanged.

[Chunk provider lifecycle](machines/world/chunk-providers-lifecycle.md) · `docs/world/chunk-providers.md:236-245` · stated in the corpus documentation

### UAI chooseAction lets the last positive package win

In chooseAction the local best score starts at 0 and is never reassigned, so the check reduces to weighted score above zero and the last positive package in the entity's list wins each decision pulse. UAIAction.GetScore also uses integer division for 1 minus 1 over n, making the compensation factor 0 for one consideration and 1 for two or more.

[Cross-package selection in chooseAction](machines/entities/uai-choose-action.md) · `docs/entities/uai.md:124-163` · stated in the corpus documentation

### Block placeholder no-op replacement removes the block

BlockPlaceholderMap.Replace collapses a replacement equal to its input into BlockValue.Air. In that case a placeholder substitution that picks the same block removes the block instead of leaving it alone.

[Damage, upgrade, and downgrade lifecycle](machines/world/blocks-damage-upgrade-downgrade-lifecycle.md) · `docs/world/blocks.md:745-747` · stated in the corpus documentation

### LiteNetLib join-churn race drops connections

NetworkCommonLiteNetLib.InitConfig enables UnsyncedEvents, so ConnectionRequestCheck enumerates ConnectionManager.Clients on the socket-receive thread while the main thread mutates the list. Under more than 12 bot join churn this throws Collection was modified and causes RemoteConnectionClose bursts, with 302 drops in one 28-bot run. Staggering joins with 24 bots at 3 s produced zero drops.

[Join sequence server responsibilities](machines/network/protocol-join-sequence.md), [Entity replication from UpdateTick](machines/network/network-entity-replication.md) · `docs/meta/engine-limitations.md:200-208`, `docs/network/network.md` · seen in a recorded server run

### NetPackageMinEventFire write throws on null itemValue

The ItemEvent branch of NetPackageMinEventFire.write calls ItemValue.Write with no null guard at IL_0048. EntityZombieCop explosions pass a null itemValue, which triggers a serialize-thread NRE and drops the MinEvent package while the connection survives, with 108 lost events measured in one run.

[Entity replication from UpdateTick](machines/network/network-entity-replication.md) · `docs/meta/engine-limitations.md:200-208`, `docs/network/protocol-packages.md` · seen in a recorded server run

## Dead code and content (5)

### Dynamic mesh subsystem is compiled but inert on dedicated

V3.4.0 b10 deleted the twelve server call sites that dirtied, saved, and tore down dynamic mesh geometry, and removed the world-start pref load and Init call. The manager bodies, background thread, disk cache, and both wire packages remain, but no stock server path starts or feeds them.

[Builder processor lifecycle](machines/world/dynamic-mesh-builder-processor-lifecycle.md), [The server send loop](machines/world/dynamic-mesh-server-send-loop.md) · `docs/world/dynamic-mesh.md:21-37`, `docs/world/dynamic-mesh.md:450-485` · stated in the corpus documentation

### Drone recovery actionId is read but ignored

NetPackageDroneRecoveryRequest carries playerId and an actionId string, but ProcessPackage reads only playerId and attaches no server decision to actionId. The client triggers recovery through the drone_commands_unstuck dialog action, and the server scans active, unloaded, then ownerless drone lists with no automatic sweep.

[Drone follow, sentry, attack and heal state machine](machines/gameplay/vehicles-drones-turrets-drone-state-machine.md) · `docs/gameplay/vehicles-drones-turrets.md:829-905` · stated in the corpus documentation

### SaveDataManager_Minimal has no callers

The dedicated save path runs SaveDataUtils with the placeholder manager and SaveDataPrefsUnity, not the real SaveDataManager. SaveDataManager_Minimal has no callers at all in the assembly.

[SaveDataUtils lifecycle: manager and prefs selection](machines/world/save-persistence-savedatautils-lifecycle.md) · `docs/world/save-persistence.md:405-416` · stated in the corpus documentation

### Spawned-entity aggressive flag is dropped, leaving re-aggro dead

RegisterSpawnedEntity accepts isAggressive but stores only four fields, and nothing in the assembly writes SpawnEntry.IsAggressive even though all five callers pass a value. The 500 m re-aggro branch of SpawnEntry.HandleUpdate is therefore structurally dead, and its SetAttackTarget reaction time is never used.

[ActionBaseSpawn three-state spawn machine](machines/content/game-events-spawn-action.md) · `docs/content/game-events.md:495-515` · stated in the corpus documentation

### NetPackageSleeperPose is dead code

No GetPackage for NetPackageSleeperPose exists anywhere in the V3.2.0 b9 dump. Sleeper pose data travels in the EntitySpawn flags instead of a dedicated pose package.

[Entity replication from UpdateTick](machines/network/network-entity-replication.md) · `docs/network/protocol-packages.md:2730-2732` · stated in the corpus documentation

## Oddities (12)

### Carry capacity is flattened to 96 across V3.4.0 sources

Four flat CarryCapacity sources that b18 set to 27, 45, 48, and 50 all set 96 in V3.4.0, matching the buffDrugSteroids base_set of 96 and the two item displays. The player class still seeds capacity from a 32 carryCapacityBase, and the bag cap MaxBagSize 96 is a separate value.

[Buff instance lifecycle](machines/gameplay/buffs-lifecycle.md) · `docs/gameplay/progression.md:280-305`, `docs/gameplay/items.md:1766-1771` · stated in the corpus documentation

### Dedicated server still creates TraderDoorController

A dedicated server calls ChunkManager.CopyChunksToUnity and reaches Chunk.OnDisplayBlockEntities, which sets bHasTransform and calls TEFeatureDoor.SetBlockEntityData. That registers a TraderDoorController through AddTraderDoorController even though the horn interaction itself is a client path.

[Vehicle park, mount and drive lifecycle](machines/gameplay/vehicles-drones-turrets-vehicle-mount-drive.md) · `docs/gameplay/tile-entities-power.md:1246-1265`, `docs/releases/release-v3.5.0.md` · stated in the corpus documentation

### Ally standing tops out at 1000 while Leader requires 1001

ModifyRelationship clamps a standing to the range 0 through 1000 and SetAlly pins a cell to 1000, yet GetRelationshipTier assigns Leader only at 1001 or above. The state diagram shows Love reaching Leader when SetAlly sets 1000, so the documented cutoffs are inconsistent.

[Faction standing and relationship tiers](machines/social/parties-factions-faction-relationship.md) · `docs/social/parties-factions.md:295-330` · stated in the corpus documentation

### Challenge stage diagram and prose disagree on method name

The challenge stages section prose says HandleCheckStatus walks the phases and advances currentIndex, while its state diagram labels the same advance CheckPhaseStatus. Both methods exist in the baseline inventory, so this reads as documentation drift rather than a missing method.

[Challenge stages, groups, and daily rotation](machines/content/quests-challenges-challenge-stages.md) · `docs/content/quests-challenges.md:564-584` · stated in the corpus documentation

### Chunk regeneration diagnostics dropped the dedicated early return

V3.5.0 replaced the per-chunk timestamp dictionaries and ChunkState history with a per-cluster ChunkRegenerationState cell and timestamp under a monitor. Removing the old dedicated early return means the dedicated server now takes the lock and calls UtcNow on every state transition of each regenerated chunk layer, while mesh decisions are unchanged.

[Chunk progress flags](machines/world/world-chunks-progress-flags-lifecycle.md), [Chunk provider lifecycle](machines/world/chunk-providers-lifecycle.md) · `docs/world/world-chunks.md:745-760`, `docs/releases/changelog-3.5.0.md:124-148` · stated in the corpus documentation

### ftw command survives only as an lcg subcommand

ConsoleCmdLogFellThroughWorldDebugInfo (ftw, fellthroughworld) is gone in V3.5.0 and ConsoleCmdLogChunkGenerationDebugInfo (lcg, logChunkGenerationState) replaces it. The ftw and fellthroughworld names still work as lcg subcommands, and lcg is client-executable so a remote admin's invocation routes to the admin's client. The command registry still has 190 rows and no permission level changed.

[Console command dispatch](machines/admin/console-commands-dispatch.md) · `docs/admin/console-commands.md:66-80`, `docs/admin/console-commands.md:185` · stated in the corpus documentation

### Vehicle horn opens only the nearest admissible door and refcounts triggers

V3.5.0 EntityVehicle tracks per-controller trigger counts in hornTriggerCounts and picks the nearest controller whose CanActivate(driver) returns true at honk time. Permission is evaluated per driver through TEFeatureDoor.CanHonkOpen instead of being precomputed when the block entity loads, and trigger exits refcount so overlapping triggers do not clear each other.

[Power trigger delay, duration and cooldown](machines/gameplay/tile-entities-power-trigger-lifecycle.md), [Vehicle park, mount and drive lifecycle](machines/gameplay/vehicles-drones-turrets-vehicle-mount-drive.md) · `docs/gameplay/vehicles-drones-turrets.md:316-360`, `docs/gameplay/tile-entities-power.md:1211-1225` · stated in the corpus documentation

### Dedicated EAC check is an advisory log

On a dedicated server startGameCo reads GameServerInfo.EACEnabled and logs an eacWarning, then proceeds with no managed abort. The eacIntegrityViolation and eacUnableToPlayOnProtected strings live only in a client-only gmUpdate block, so managed EAC on dedicated is the native anticheat plus the advisory.

[Dedicated server boot sequence](machines/admin/server-lifecycle-boot.md) · `docs/admin/server-lifecycle.md:38-52` · stated in the corpus documentation

### Mod loading runs in two separate passes

ModManager.LoadMods first loads every mod's assemblies, then runs a second pass calling InitModCode on all mods, so InitMod can reference types from other mods' already loaded assemblies. Content patching through LoadPatchStuff, UI atlases, and localization is not part of LoadMods; it runs later from GameManager.Awake or startGameCo.

[Mod load pipeline](machines/admin/mod-loading-load-state.md), [ModEvents lifecycle hooks](machines/loop/managers-modevents.md) · `docs/admin/mod-loading.md:17-45` · stated in the corpus documentation

### Web sessions are bound to the client IP

The web server keys its session dictionary by a sid cookie and validates each request against the client IP through IsLoggedIn(sessionId, ip). A valid sid from a different client IP drops the request back to anonymous re-authentication, and the sid cookie is set HttpOnly with path /.

[Web authentication and session](machines/admin/webserver-auth-session.md) · `docs/admin/webserver.md:94-124` · stated in the corpus documentation

### World load falls back through primary, .bak, then .ext.bak

WorldState.Load tries the primary main.ttw, copies a failed file to .loadFailed, then tries .bak and finally .ext.bak. The .ext.bak file is written after a successful load and holds the previous session's file, while the regular .bak is the save-time rotation copy.

[World save state machine (managed)](machines/world/save-region-world-save-lifecycle.md) · `docs/world/save-region.md:290-308` · seen in a recorded server run

### Quest faction credit needs a ReturnToNPC completion stamp

QuestProgressDay starts at int.MinValue and is stamped only by HandleQuestCompleteToday, whose one caller is ObjectiveReturnToNPC.OnStart. A quest that completes in the field or through InteractWithNPC never stamps the day and credits no faction points, while the daily limit defaults to four credited completions.

[Quest lifecycle](machines/content/quests-challenges-quest-lifecycle.md) · `docs/content/quests-challenges.md:708-724` · stated in the corpus documentation
