# Glossary

Generated from [`glossary.json`](glossary.json). Do not edit.

Terms used in the 7 Days to Die dedicated-server corpus and its state machines.

| Term | Meaning |
| --- | --- |
| authority | The side that owns a decision or state. On the dedicated server, simulation, saves, factions, buffs, and entity behavior are server-authoritative, while clients own input, rendering, and their local view. |
| basis | The verification basis recorded on an atlas entry. `source` means the claim comes from the corpus doc and managed IL, `observed` means a live server or runtime measurement, and `native` means native engine code outside managed IL. |
| chunk | A 16 by 16 block column of world up to 256 blocks tall, addressed by a packed chunk key and generated, stored, streamed, or saved as one unit. |
| chunk heat | Per-region activity accumulated from noise, digging, combat, and other AIDirector events in AIDirectorChunkData. Sustained heat drives a scout and horde response. |
| chunk provider | The class that supplies world chunks to the world cache. The dedicated server uses ChunkProviderGenerateWorld to generate or load chunks, while RWG world creation is a separate pipeline. |
| chunk regeneration | The ChunkRegeneration background thread's rebuild of chunk mesh layers and related state after change flags are set. In V3.5.0 its diagnostic state is a per-cluster cell updated under a monitor. |
| coverage ledger | The atlas ledger with one verdict per corpus document under docs/, stored in atlas/coverage/<slice>.json. It records document classification, not code coverage. |
| coverage tier | One bucket in the programmatic coverage report: narrated, catalogued only, classified out-of-scope, or unaccounted. The report keeps the tiers separate and does not sum them into a headline percentage. |
| dedicated server | The stock headless 7 Days to Die server process studied here, pinned to V3.5.0 b16 unless a document says otherwise, driven by managed Assembly-CSharp.dll plus native Unity and platform code. |
| EAC (Easy Anti-Cheat) | The anti-cheat integration. On a dedicated server EAC runs native and the managed boot path only logs an eacWarning advisory; code mods are skipped when EAC is enabled. |
| EAI (EntityAI) | The classic entity AI stack, EAIManager and EAITaskList, selected when an entity class does not use AI packages. Entities with UseAIPackages run UAI instead. |
| event | A named external stimulus in a state machine model, such as a player request, a tick, or a condition becoming true. Firing an event selects matching transitions; transitions without an event run automatically. |
| GameEvent | The server-side scripted event engine driven by XML action sequences, with sequence, phase, action, decision, requirement, and loop interpreters. It is fired by triggers such as quests, Twitch integration, and world actions. |
| gmUpdate | GameManager.gmUpdate, the per-frame orchestration method called from GameManager.Update. It runs ordered phases from A to J and calls UpdateTick in phase G. |
| guard | A C-style integer expression on a transition in an atlas machine. The simulator takes the first matching transition whose event and guard are true. |
| IL (CIL) | Common Intermediate Language, the managed bytecode in Assembly-CSharp.dll read directly with Mono.Cecil. Documents cite IL instruction counts and offsets as evidence instead of decompiled C#. |
| ledger verdict | The classification of one corpus document in the atlas: machine (owns a modeled machine), part-of (contributes evidence), lookup (generated catalog), or stateless (no machine). |
| ModEvents | The static managed event hook surface a mod can subscribe to from IModApi.InitMod, including GameAwake, GameStartDone, PlayerSpawnedInWorld, EntityKilled, ChatMessage, and GameShutdown. |
| NetPackage | A registered network message class with a numeric id and read/write body sent over connection channels. V3.5.0 has 194 NetPackage types and 190 registered ids. |
| prefab | A reusable structure or POI definition placed into the world as a PrefabInstance. Prefabs are decorated into chunks and tracked by DynamicPrefabDecorator. |
| region | An on-disk grouping of saved chunk data in .7rg region files, managed by RegionFileManager separately from the live chunk cache. |
| RWG | Random world generation, the WorldGenerationEngineFinal pipeline that builds a new world at create time and never runs again for that world. |
| SaveDataUtils | The save-data helper layer that selects the manager and prefs implementation, detects managed paths, and maps backup and restore paths such as the .bup suffix. |
| server-authoritative | Behavior whose decisions run on the server. On a dedicated server entity behavior, drones, turrets, factions, and saves are server-authoritative, while remote vehicle motion is client-authoritative. |
| state machine kind | The atlas kind field: fsm for persistent state, sequence for ordered phases, dispatcher for routing, lifecycle for resource ownership, protocol for exchanges, and flags for independent toggles. |
| stateVar | The optional machine field naming the game variable or enum that holds the current state, such as GameEventActionSequence.CurrentPhase or EntityDrone.State. |
| TEFeature | A modular tile entity feature class that plugs into TileEntityComposite, such as TEFeatureDoor, TEFeatureStorage, or TEFeatureLandClaim. |
| tile entity | A block-owned persistent object such as a door, container, workstation, or forge, stored in the chunk and serialized per feature. Older tile entities are now feature modules on TileEntityComposite type 25. |
| transition | An edge in a state machine model with source state, target state, document citation, and optional event, guard, actions, calls, or returns. A wildcard from or to has special simulator meaning. |
| UAI (Utility AI) | The data-driven utility AI namespace selected when an entity class sets AIPackages. UAIBase.Update chooses a package and action by weighted consideration scores and then runs its tasks. |
| UpdateTick | GameManager.UpdateTick, the simulation core called from gmUpdate phase G. On a full tick it flushes, runs World.OnUpdateTick, ticks entities, lets blocks fall, replicates entities to clients, and sends chunks. |
| world chunk | The live chunk object in the world cache, carrying block data, tile entities, lighting, stability, mesh, and progress flags. World chunk keys are packed X/Z coordinates. |
| WorldState | The world header serialized to main.ttw, holding version, world time, seed, chunk geometry, and related manager state. Its current save version is 23 in V3.5.0 b16. |
