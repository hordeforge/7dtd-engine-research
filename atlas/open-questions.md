# Open questions

Generated. Do not edit.

Findings record verified differences and oddities. Notes record unresolved behavior and open questions.

## Findings

- [Console command dispatch](machines/admin/console-commands-dispatch.md) · The networked client path checks AdminTools.CommandAllowedFor before dispatching, while telnet and stdin skip per-command permission levels as a trusted local operator channel.
- [Dedicated server boot sequence](machines/admin/server-lifecycle-boot.md) · IsStartingGame and waitForGameStart gate work until the world is ready, and a non-null get_World is the readiness signal for other systems such as the web server.
- [Game state day and blood moon cycle](machines/admin/server-lifecycle-rounds.md) · Game modes are a thin registry that configures GamePrefs; they do not drive per-tick logic themselves.
- [Mod load pipeline](machines/admin/mod-loading-load-state.md) · ModManager.LoadMods uses two ordered passes so InitMod can reference types from other mods' already loaded assemblies.
- [Player join and persistence](machines/admin/server-lifecycle-player-join.md) · PersistentPlayerList.SpawnPointRemoved clears matching bedrolls and AutoFixNameCollisions assigns collision suffixes to duplicate names.
- [Server join authorizer chain](machines/admin/platform-auth-authorizer-chain.md) · Authorizers run ascending by Order from 20 through the Steam and EOS entries, with NativePlatformAuthorizer at 400 and CrossplatformAuthorizer at 490 async.
- [Challenge stages, groups, and daily rotation](machines/content/quests-challenges-challenge-stages.md) · The diagram names CheckPhaseStatus while the section prose also names HandleCheckStatus; both methods exist in methods.txt and both are cited.
- [GameEvent sequence lifecycle](machines/content/game-events-sequence-lifecycle.md) · HandleAction appears twice in methods.txt with different signatures, both matching the cited document context.
- [Cross-package selection in chooseAction](machines/entities/uai-choose-action.md) · The package selection local best is initialized to 0 and never reassigned, so the comparison is weighted score above zero and the last positive package wins each decision pulse.
- [Cross-package selection in chooseAction](machines/entities/uai-choose-action.md) · UAIAction.GetScore computes compensation with integer division, making the factor 0 for one consideration and 1 for two or more.
- [Net interest package selection](machines/entities/closed-gaps-net-interest.md) · Encoded position deltas use 1/32 block fixed point, so the 256 threshold is 8 blocks and 128 is 4 blocks.
- [OnUpdateEntity then OnUpdateLive AI gate](machines/entities/entity-ai-update-chain.md) · Stock LOD slows how often EAI or UAI re-decides, not how often an entity follows an existing path or updates move helpers when updateTasks is entered.
- [Path request lifecycle](machines/entities/entity-ai-path-request.md) · Path admission is capped at 8 queued requests drained per slice, and enqueue remains unbounded under demand.
- [Smell and attraction](machines/entities/stealth-smell-smell-attraction.md) · SmellCountToRadius treats the first 5 smell as free and then maps linearly from 10 m to 100 m, and shelter scales the radius target to 20 percent.
- [Stealth and detection](machines/entities/stealth-smell-stealth-detection.md) · NoiseCleanup removes an event once its tick count reaches 1, and CalcVolume weights events geometrically by 0.6^i so the loudest live event dominates.
- [The drone state machine](machines/entities/raycast-pathing-drone-state.md) · SetState is the single state mutator, and updateState runs on a 0.05 second cadence while advancing stateTime.
- [updateAction and the ActionData flags](machines/entities/uai-task-lifecycle.md) · A task signals completion through Stop on one pulse and the next pulse resets it and advances the task cursor, so tasks execute sequentially one at a time.
- [Buff instance lifecycle](machines/gameplay/buffs-lifecycle.md) · The diagram label says remaining duration decreases to zero, but BuffValue.DurationTick increments durationTicks and BuffClass.Tick compares DurationInSeconds against DurationMax (buffs.md:145-155).
- [Chunk-heat scouts and screamer hordes](machines/gameplay/spawning-chunk-heat-horde.md) · The diagram treats Cooldown and Scouts as sequential drawing steps, while the prose describes cooldown as an AIDirectorChunkData delay that can be raised by StartNeighborCooldown or SetLongDelay (spawning.md:488-492).
- [Death and kill flow](machines/gameplay/combat-damage-death.md) · OnEntityDeath ordering in the prose runs AwardKill before ModEvents.SEntityKilled and dropItemOnDeath, while the state diagram draws AwardKill, DeathBuffs, and DropLoot as separate sibling exits.
- [Drone follow, sentry, attack and heal state machine](machines/gameplay/vehicles-drones-turrets-drone-state-machine.md) · The State table maps Idle 0, Sentry 1, Follow 2, Heal 3, Attack 4 and Shutdown 5.
- [Loot container generation lifecycle](machines/gameplay/loot-economy-loot-container-lifecycle.md) · Player-placed storage reports bTouched true through bPlayerStorage and never enters the respawn cooldown.
- [Perk purchase](machines/gameplay/progression-perk-purchase.md) · The prose says SpendSkillPoints raises a ProgressionValue.Level after CanPurchase, while the leaf section describes addProgressionCurrency spending currency per cost and raising the level when cost reaches zero (progression.md:78-83).
- [Power source on/off and distribution cycle](machines/gameplay/tile-entities-power-source-on-off.md) · Base PowerSource.ShouldAutoTurnOff is always false; only PowerGenerator turns off at CurrentFuel zero, while PowerSolarPanel gates daylight inside its own HandleSendPower override.
- [Recipe unlock progression](machines/gameplay/crafting-recipe-unlock.md) · IsUnlocked short-circuits true when XUiM_Recipes.CraftingProgression is off or the recipe is not learnable, so those recipes bypass the locked state (crafting-recipes.md:270-275).
- [Vending machine rental lifecycle](machines/gameplay/loot-economy-vending-machine-rental.md) · UpdateTick clears a rented owner-set machine once rentalEndDay is less than or equal to WorldTimeToDays(worldTime), while the diagram labels the expiry edge currentDay greater than rentalEndDay.
- [Workstation recipe queue and craft timer](machines/gameplay/tile-entities-power-recipe-queue.md) · The diagram start gate matches get_IsCrafting: hasRecipeInQueue() && (isModuleUsed[3] ? isBurning : true), so a workstation without the fuel module crafts regardless of fuel.
- [gmUpdate phases (A to J)](machines/loop/loop-gmupdate-phases.md) · The gmUpdate prologue reports SUnityUpdate and the epilogue reports SGameUpdate through ModEvents.
- [ModEvents lifecycle hooks](machines/loop/managers-modevents.md) · Stock V3.1.0 had 15 of 22 ModEvents events subscribed by GameCore, and the EfficientServer plus APM bridge stack added one anonymous GameStartDone handler.
- [Dedicated server boot to first tick](machines/meta/architecture-map-boot.md) · The dedicated server uses GenerateWorldFromRaw as its chunk provider and relies on the two-pass ModManager load during the config stage.
- [Entity replication from UpdateTick](machines/network/network-entity-replication.md) · Thresholds are in encoded space at 1/32 block per unit, so plus or minus 256 is plus or minus 8 blocks.
- [Join sequence server responsibilities](machines/network/protocol-join-sequence.md) · The PackageIds map is the first packet a joining client gets, after the raw challenge echo and before PlayerLogin.
- [Chat server routing](machines/social/chat-server-routing.md) · The server does not resolve party or friends membership for chat; it trusts the sender-supplied recipientEntityIds list.
- [Faction standing and relationship tiers](machines/social/parties-factions-faction-relationship.md) · The diagram transitions Love to Leader when SetAlly sets 1000 and the value reaches 1001, but ModifyRelationship clamps to 0 through 1000 and SetAlly pins 1000 while GetRelationshipTier assigns Leader at 1001 or above; the observed cutoffs look inconsistent.
- [Apply thread and wire](machines/world/light-mesh-water-apply-thread-wire.md) · The diagram has no outgoing edge from Sleep; the worker returns 15 milliseconds from ThreadLoop and would re-enter WaitWork on the next loop pass, which the drawn diagram omits (docs/world/light-mesh-water.md lines 332-341).
- [Apply thread and wire](machines/world/light-mesh-water-apply-thread-wire.md) · Chunk.SetWaterSimUpdate refuses flow into non-flow-through blocks and fires HandleWaterLevelChanged when the water mass changes (docs/world/light-mesh-water.md lines 343-351).
- [Block trigger firing](machines/world/block-shapes-trigger-firing.md) · SetTriggeredValueFlag toggles rather than sets, so a second pulse on the same channel un-latches it (docs/world/block-shapes.md lines 880-881).
- [Block trigger firing](machines/world/block-shapes-trigger-firing.md) · Read literally, a single-channel OR trigger fires on the release toggle; the documented OR semantics are only sane for the multi-switch case the flag name implies (docs/world/block-shapes.md lines 882-889).
- [Block trigger firing](machines/world/block-shapes-trigger-firing.md) · All change infos collected from listeners are committed and replicated once per firing through World.SetBlocksRPC (docs/world/block-shapes.md lines 906-908).
- [Builder processor lifecycle](machines/world/dynamic-mesh-builder-processor-lifecycle.md) · On a dedicated server HandleResult caches produced DyMeshData bytes rather than instantiating a renderable Unity Mesh; the item key is surfaced to the main thread through ReadyForCollection for sending (docs/world/dynamic-mesh.md lines 213-216).
- [Builder processor lifecycle](machines/world/dynamic-mesh-builder-processor-lifecycle.md) · Three terminal diagram states (PreviewComplete, Error, Stopped) have no outgoing edge; Complete returns to Ready only because the processor is reused after HandleResult (docs/world/dynamic-mesh.md lines 206-211).
- [Chunk dirty and mesh regeneration cycle](machines/world/world-chunks-dirty-mesh-cycle.md) · This state diagram appears inside section 5.2 Network-mode Chunk.write body layout, but it models the chunk dirty, lighting, stability, and mesh regeneration cycle rather than the Chunk.write byte layout described in that section (docs/world/world-chunks.md lines 967-1055).
- [Chunk dirty and mesh regeneration cycle](machines/world/world-chunks-dirty-mesh-cycle.md) · The raw-write shortcut returns a dirty chunk to clean without passing through lighting, stability, or mesh regeneration, which is the no-mesh-path-risk case of SetBlockRaw (docs/world/world-chunks.md line 1054).
- [Chunk progress flags](machines/world/world-chunks-progress-flags-lifecycle.md) · The regeneration diagnostics rewrite is logging only: mesh-layer selection and NeedsRegenerationAt clearing are unchanged, and the old dedicated early return is removed so dedicated now pays the monitor and UtcNow per state transition (docs/world/world-chunks.md lines 745-759).
- [Chunk progress flags](machines/world/world-chunks-progress-flags-lifecycle.md) · LogCurrentChunkRegenerationState reads the single cell under the same lock and no longer reports per-chunk time since selection because the state history dictionary is gone (docs/world/world-chunks.md lines 764-772).
- [Chunk provider lifecycle](machines/world/chunk-providers-lifecycle.md) · LogCurrentChunkGeneration computes extractXZ(lastGenerationStartChunk) once and discards the end-chunk extraction, so the end-chunk log line reuses the start chunk X/Z; no generation, decoration, or region-load decision changed (docs/world/chunk-providers.md lines 236-245).
- [Chunk provider lifecycle](machines/world/chunk-providers-lifecycle.md) · The diagnostics wrapping runs only when bClientMode is false, so the dedicated generation thread pays two monitor pairs, two UtcNow calls, and four field writes per generated chunk (docs/world/chunk-providers.md lines 223-232).
- [Coroutine driver and worker task](machines/world/world-generation-run-lifecycle.md) · Canceled is the UI cancel path only; a dedicated server never cancels RWG generation (docs/world/world-generation.md line 1604).
- [Coroutine driver and worker task](machines/world/world-generation-run-lifecycle.md) · The V3.5.0 b16 known runtime chunk-decoration NRE remains in the shipped server DLL with no RWG or decoration control-flow change; a fresh Navezgane run with observers did not reproduce it (docs/world/world-generation.md lines 1893-1917).
- [Damage, upgrade, and downgrade lifecycle](machines/world/blocks-damage-upgrade-downgrade-lifecycle.md) · The base OnBlockDestroyedBy returns DestroyedResult.Downgrade; DestroyedResult is None=0, Keep=1, Downgrade=2, Remove=3 (docs/world/blocks.md lines 708-709).
- [Damage, upgrade, and downgrade lifecycle](machines/world/blocks-damage-upgrade-downgrade-lifecycle.md) · BlockPlaceholderMap.Replace collapses a replacement equal to its input to BlockValue.Air, so a no-op substitution removes the block (docs/world/blocks.md lines 745-746).
- [Damage, upgrade, and downgrade lifecycle](machines/world/blocks-damage-upgrade-downgrade-lifecycle.md) · Client-only meshing, particles, and rendering are skipped on a headless server; the server keeps block state and event dispatch only (docs/world/blocks.md lines 1129-1133).
- [Light propagation](machines/world/light-mesh-water-light-propagation.md) · Chunk.RefreshSunlight starts its y walk at the hardcoded stock ceiling 255, and LightProcessor refresh and spread helpers use 255 or 256 (docs/world/light-mesh-water.md lines 99-107).
- [Light propagation](machines/world/light-mesh-water-light-propagation.md) · MeshGeneratorMC2.calcLights calls into LightProcessor for mesh lighting, but mesh generation is client-side surface and is skipped on a headless dedicated server (docs/world/light-mesh-water.md lines 14-18 and 129-155).
- [SaveDataUtils lifecycle: manager and prefs selection](machines/world/save-persistence-savedatautils-lifecycle.md) · The dedicated default prefs implementation is SaveDataPrefsUnity, not the prefs.cfg file store, because PlayerPrefsFile is true only on XBoxSeriesS and X (docs/world/save-persistence.md lines 240-243).
- [SaveDataUtils lifecycle: manager and prefs selection](machines/world/save-persistence-savedatautils-lifecycle.md) · WaitProvider can loop on itself until the platform provider reaches Status.IsTerminal; the placeholder path never yields for provider status (docs/world/save-persistence.md lines 224-228).
- [The server send loop](machines/world/dynamic-mesh-server-send-loop.md) · NetPackageDynamicMesh rides channel 1 with compression on and direction Both, so the same package type carries mesh bytes server to client and the empty acknowledgement client to server (docs/world/dynamic-mesh.md lines 352-369).
- [The server send loop](machines/world/dynamic-mesh-server-send-loop.md) · Sending has two release transitions: SyncComplete or no clients calls SyncRelease, and an acknowledgement wait over 20 seconds drops the entry (docs/world/dynamic-mesh.md lines 418-419).
- [World save state machine (managed)](machines/world/save-region-world-save-lifecycle.md) · WorldState.CurrentSaveVersion stays 23 and the .ttp header stays 62 in V3.5.0 b16; the catch log becomes Log.Exception(ex, message, "Engine.Terrain", 200100) with no serialization change (docs/world/save-region.md lines 7-27).
- [World save state machine (managed)](machines/world/save-region-world-save-lifecycle.md) · SaveLoad is shared by save and load paths, so the same SaveLoad state has two different return events back to Running (docs/world/save-region.md lines 92-98).

## Notes and unverified parts

### [Console command dispatch](machines/admin/console-commands-dispatch.md)

- executeCommand itself does not check the permission level; the permission check lives upstream at the networked or web trust boundary.

### [Dedicated server boot sequence](machines/admin/server-lifecycle-boot.md)

- There is no managed integrity-violation abort on the dedicated boot path; the EAC integrity strings live in a client-only gmUpdate branch.

### [Game state day and blood moon cycle](machines/admin/server-lifecycle-rounds.md)

- GameStateManager.OnUpdateTick is server only and also advances time limit, day limit and frag limit round conditions.

### [Mod load pipeline](machines/admin/mod-loading-load-state.md)

- The diagram traces pipeline phases rather than the EModLoadState enum members one-to-one.
- XML-only mods skip assembly and init steps and still patch content under EAC.

### [Player join and persistence](machines/admin/server-lifecycle-player-join.md)

- PlayerSpawnedInWorld emits ModEvents.PlayerSpawnedInWorld and broadcasts a joined-game message for EnterMultiplayer and JoinMultiplayer respawn reasons.

### [Server join authorizer chain](machines/admin/platform-auth-authorizer-chain.md)

- playerAllowed is idempotent when ClientInfo.loginDone is already true and removes the client from clientsInAuthorization first.
- The kick path delays the actual disconnect by 0.5 seconds so the deny package reaches the client first.

### [Server-Sent Events lifecycle](machines/admin/webserver-sse-lifecycle.md)

- Shutdown drains the queue process thread and listener removal on ClientClosed manages per-event subscriptions.

### [Telnet connection lifecycle](machines/admin/console-commands-telnet.md)

- Login lockout is per endpoint through loginAttemptsPerIP and LoginAttempts, with AcceptClient refusing banned endpoints before creating a connection.

### [Web authentication and session](machines/admin/webserver-auth-session.md)

- The sid cookie is set HttpOnly with path / and session validation checks IsLoggedIn(sessionId, ip).
- Steam OpenID remote verification is external and remains a residual.

### [ActionBaseSpawn three-state spawn machine](machines/content/game-events-spawn-action.md)

- The diagram ends SpawnEntities with currentCount == count and returns Complete (3) to the parent sequence; the terminal [*] completion is not modelled as an extra state.
- CanPerform denies the whole event when CurrentCount + count exceeds MaxSpawnCount (20), when the target is dead, or when the area cannot accept blocks for non-safe spawns.

### [Challenge lifecycle](machines/content/quests-challenges-challenge-lifecycle.md)

- ChallengeStates byte enum values are Active 0, Completed 1, Redeemed 2; get_ReadyToComplete is Completed or RedeemAlways with Active.
- StartChallenge gates on the class resource requirement, auto-completes qualifying objectives, and flips an auto-completed challenge straight to Redeemed.

### [Challenge stages, groups, and daily rotation](machines/content/quests-challenges-challenge-stages.md)

- The example chain is RequirementObjectiveGroupGatherIngredients, RequirementObjectiveGroupCraft, then RequirementObjectiveGroupPlace.
- ChallengeGroup also handles daily rotation through GetChallengeClassesForCreate and tier chaining through NextChallenge, which are documented in the same section without additional states.

### [GameEvent action node lifecycle](machines/content/game-events-action-lifecycle.md)

- The diagram also shows Done returning to the terminal marker when the sequence ends; that end is the sequence reaping this action, so no separate final state is modelled.
- RequirementsNotMet (2), Complete (3), and InCompleteRefund (1) are the three nonzero values of BaseAction.ActionCompleteStates; InComplete (0) repeats.

### [GameEvent decisions and loops control flow](machines/content/game-events-decisions-loops.md)

- The composite ChildPhase state is flattened in this model: RunPhase runs the child actions and its completion feeds IterDone, matching the diagram exits from ChildPhase.
- Because a decision or loop returns InComplete while its children run, the parent sequence re-enters it every tick and nesting recurses into a tree-walking interpreter.
- WaitUntil, WaitWhile, and BaseWait are degenerate condition-holding loops documented in the same section but not drawn as separate states.

### [GameEvent sequence lifecycle](machines/content/game-events-sequence-lifecycle.md)

- The terminal states are implicit reaping points: Completed, Refunded, and Aborted have no outgoing transitions in the diagram; the manager reap pass removes IsComplete sequences and returns ReservedSpawnCount.
- The phase jump path resets actions with Phase at or above the new phase, so a backward jump re-runs them.
- HandleAction writes incoming variables into the template EventVariables before cloning, while Clone does not copy that reference; the doc records this as an observed quirk.

### [Quest lifecycle](machines/content/quests-challenges-quest-lifecycle.md)

- Completed and Failed terminal paths run the completion event, rewards, POI unlock, chain unlock, and untracking described in the paragraph following the diagram.
- QuestState enum values are NotStarted 0, InProgress 1, ReadyForTurnIn 2, Completed 3, Failed 4.

### [Quest objective progress model](machines/content/quests-challenges-objective-progress.md)

- ChangeStatus is the terminal shortcut for any objective outside the mini state machine: success sets ObjectiveState Complete and calls RefreshQuestCompletion; failure sets Failed and calls Quest.CloseQuest(Failed).
- The ObjectiveStates enum is NotStarted 0, InProgress 1, Warning 2, Complete 3, Failed 4; currentValue drives the update-loop variant.

### [Cross-package selection in chooseAction](machines/entities/uai-choose-action.md)

- Stock V3.0.1 has no entity using UseAIPackages, so the UAI subsystem is dormant content until an entity class declares AIPackages.
- If both candidate lists are empty, no scoring happens and the current action persists.

### [Net interest package selection](machines/entities/closed-gaps-net-interest.md)

- The diagram covers only position, rotation, and velocity package selection from updatePlayerList; the prose table also lists PhysicsMasterSetupBroadcast, alive flags, player stats, and priority counters beside it.

### [OnUpdateEntity then OnUpdateLive AI gate](machines/entities/entity-ai-update-chain.md)

- The diagram nests UpdateTasks as a composite state; the model flattens it through an update-tasks entry state.
- EfficientServer can still skip updateTasks through a Harmony patch for far non-alert entities, which is coarser than stock aiActiveScale.

### [Path request lifecycle](machines/entities/entity-ai-path-request.md)

- Production uses ASPPathFinderThread with the FindPaths coroutine driver; the base PathFinderThread is a stub and the older AStarPathFinderThread is not the live path.

### [Smell and attraction](machines/entities/stealth-smell-smell-attraction.md)

- SetSmellRadiusTarget sets the goal radius while the actual radius eases toward it, so stashing raw meat or getting indoors shrinks scent over time.

### [Stealth and detection](machines/entities/stealth-smell-stealth-detection.md)

- Sleeper wake and zombie sensing consume this stealth value through entity-ai.md; the HUD meter and bar color are client side.

### [Survival over-time loop](machines/entities/entity-stats-survival-loop.md)

- Stamina drains on exertion and regenerates when idle, but the diagram folds it into prose rather than separate states.
- UpdateNPCStatsOverTime is the lighter non-player path without the full survival set.

### [The drone state machine](machines/entities/raycast-pathing-drone-state.md)

- The diagram also draws Shutdown to [*], but Shutdown has a powered-back-on edge to Idle, so it is kept non-final here rather than as a terminal state.
- Edges are named for the method that performs SetState, not exhaustive guards; onInterruptState and updateTransitionState can return several states to Idle.

### [updateAction and the ActionData flags](machines/entities/uai-task-lifecycle.md)

- The Stopped to NextTask line in the diagram documents the reset and task index advance, while the following pulse performs the actual Init for the next task.
- Failed is written only by UAITaskFleeFromTarget.Start and never read; Finished, TaskStartTimeStamp, and Data are touched only by ClearData.

### [AutoTurret sleep, awake and overheated machine](machines/gameplay/vehicles-drones-turrets-autoturret.md)

- Update skips the state machine while a player accesses the turret UI through UserAccessingId.
- Fire is server-gated by ConnectionManager.IsServer and runs only when the tile entity is locked (placed and powered); client aim follows synced state.

### [Buff instance lifecycle](machines/gameplay/buffs-lifecycle.md)

- The diagram shows an Added state for both new and refreshed buffs; the prose says AddBuff merges into the existing BuffValue on the same-name path.
- Start effects land on the next Tick through the Started flag rather than inside AddBuff.

### [Chunk-heat scouts and screamer hordes](machines/gameplay/spawning-chunk-heat-horde.md)

- The screamer path uses AIHordeSpawner position radii of 45/55/45 m by day and 55/70/55 m by night; chunk-heat scouts use 0/8/10 without a day branch.
- Blood-moon and wandering hordes are separate director components owned by aidirector.md.

### [Craft lifecycle](machines/gameplay/crafting-craft-lifecycle.md)

- CanCraft checks ingredient stacks, recipe unlock state, and available crafting tier.
- Workstation crafting runs the same queue inside the workstation tile entity; backpack crafting runs it on the player.

### [Damage response application flow](machines/gameplay/combat-damage-application.md)

- The death state is a handoff to combat-damage-death; this machine ends after health and response resolution.
- Armor wear splits ArmorDamage across equipment pieces, and armor can be skipped through AffectedByArmor.

### [Death and kill flow](machines/gameplay/combat-damage-death.md)

- AwardKillXPServer returns early when the damage source is null or buff-sourced; PartyShareKillServer skips trap kills and non-unit KillXPScale.
- The diagram models the three OnEntityDeath branches as parallel exits, but the prose gives OnEntityDeath a sequential order.

### [Drone follow, sentry, attack and heal state machine](machines/gameplay/vehicles-drones-turrets-drone-state-machine.md)

- Transitions are staged: a request writes transitionState and updateTransitionState commits it first each OnUpdateEntity, refreshing weapon cooldowns when entering Heal or Attack and setting isShutdownPending for Shutdown.
- Mode changes replicate with SendSyncData and NetPackageDroneDataSync; Follow and return use the drone's own flood-fill and raycast pathing.

### [From spawn decision to entity to client](machines/gameplay/spawning-entity-replication.md)

- Client place requests arrive through NetPackageRequestToSpawnEntity and GameManager.RequestToSpawnEntityServer before EntityFactory creation.
- Only a biome-sourced entity reaches the budget accounting path; interest management decides who sees the entity.

### [Holding and using an item (equip and switch)](machines/gameplay/items-hand-mode.md)

- Remote entities call CompleteTransition directly instead of starting TransitionRoutine.
- HoldingMode values are Current 0, Bare 1, and Transient 2; Hand.get_Held resolves which instance is held.

### [Holding and using an item (primary action)](machines/gameplay/items-use-action.md)

- Hand.Execute gates on isSwitching and WaitForSecondaryRelease before calling ItemClass.ExecuteAction.
- The cancel paths name CancelAction and CancelReload; only their effect on the hand state is modeled.

### [Loot container generation lifecycle](machines/gameplay/loot-economy-loot-container-lifecycle.md)

- LootContainerOpened returns early unless ConnectionManager.IsServer and the world is not an editor; the client never rolls loot.
- Quest reset is the only path that can re-seed a filled or looted container outside the respawn timer.

### [Per-biome storm state machine](machines/gameplay/weather-environment-storm-lifecycle.md)

- stormState values are only 0, 1 and 2; Scheduled is a scheduling phase without its own stormState value in the doc prose.
- SetStorm stamps stormWorldTime and stormDuration directly on every BiomeWeather for an admin instant storm, bypassing the Scheduled delay.
- Independent of storms, nextRandWorldTime rerolls ordinary weather through BiomeDefinition.WeatherRandomize.

### [Per-chunk spawn budget accounting](machines/gameplay/spawning-chunk-budget.md)

- A killed entity lowers the group maxCount for that chunk until the respawn delay elapses and ResetRespawn restores it.
- Count and maxCount are clamped to a byte in the persisted chunk custom data blob.

### [Perk purchase](machines/gameplay/progression-perk-purchase.md)

- The server validates every purchase; the client only requests it.
- ResetProgression is a separate respec path that clears chosen categories and refunds points.

### [Power source on/off and distribution cycle](machines/gameplay/tile-entities-power-source-on-off.md)

- PowerSource.Update calls HandleSendPower, then pushes HandlePowerUpdate(IsOn) to each child when hasChangesLocal is set.
- The subtype tick table covers generators, solar panels, battery banks, consumers, toggles, single consumers, triggers, timer relays and traps.

### [Power trigger delay, duration and cooldown](machines/gameplay/tile-entities-power-trigger-lifecycle.md)

- TriggerType values map 0 Switch, 1 PressurePlate, 2 TimerRelay, 3 Motion and 4 TripWire; only types 1 and 3 to 4 use the trigger edge-detect band in CachedUpdateCall.
- The SingleUseDisable edge to the diagram end state is modeled as the final state; the doc gives no further transition from it.

### [Powered trap armed, firing and cooldown](machines/gameplay/tile-entities-power-powered-trap.md)

- Victim filtering uses TargetSelf, TargetAllies, TargetStrangers and TargetZombies masks on the ranged trap.
- TileEntityPowered.read stores wireDataList, parent position, PowerItemType and isPlayerPlaced, and in network mode the live isPowered bit.

### [Recipe unlock progression](machines/gameplay/crafting-recipe-unlock.md)

- Always-available recipes are not locked and are outside this machine; it models recipes that start locked.
- Unlock state is part of player progression and is saved with the player profile.

### [Trader inventory restock](machines/gameplay/loot-economy-trader-inventory-restock.md)

- NPC traders use GlobalResetInterval or the per-trader resetInterval; system vending machines use VendingResetInterval or the per-trader value; player-owned vending machines use -1.
- If ResetInterval is -1, HandleFullReset produces an empty inventory because the owner stocks the machine.

### [Trader open hours and physical area](machines/gameplay/loot-economy-trader-open-hours.md)

- The diagram note says the OnlyClosedOnBM preset is open every day except GameStats.BloodMoonDay; it adds no separate transition in the diagram.
- Per-player trade sessions use EntityTrader.TraderWindowState Dialog(0), Trade(1), QuestComplete(2), Close(3) independently of open hours.

### [Vehicle park, mount and drive lifecycle](machines/gameplay/vehicles-drones-turrets-vehicle-mount-drive.md)

- AttachEntityToSelf locks interaction when no free seats remain and seat 0 sets hasDriver, Vehicle.SetColors, FireEvent(0), SetVehicleDriven and TriggerUpdateEffects.
- DriverRemoved is also called from UpdateAttachment when the attached main entity vanished while hasDriver was true.

### [Vending machine rental lifecycle](machines/gameplay/loot-economy-vending-machine-rental.md)

- TryAutoBuy runs a simulated-customer restock driven by client open and a one-day re-entry; it is not drawn as a separate edge in the diagram.
- CanRent returns 0 when rentable, 1 for another owner, 2 for already renting a different machine, and 3 for insufficient currency.

### [Workstation recipe queue and craft timer](machines/gameplay/tile-entities-power-recipe-queue.md)

- HandleRecipeQueue is a no-op while bUserAccessing; the active slot is the last non-empty queue entry.
- CheckForCraftComplete delivers finished crafts, cosmetic unlocks and XP to the owner when the workstation UI next opens.

### [XP and level-up](machines/gameplay/progression-xp-level.md)

- AddLevelExpRecursive handles multi-level jumps in a single XP grant.
- XP amounts and bonus multipliers are server-authoritative; leftover XP and getLevelFloat expose progress.

### [gmUpdate phases (A to J)](machines/loop/loop-gmupdate-phases.md)

- Phase C body is skipped on a dedicated server, but the diagram keeps it on the main path.
- Measured live behavior confirms UpdateTick runs once per Unity frame while the full tick follows the internal 20 Hz game timer.

### [ModEvents lifecycle hooks](machines/loop/managers-modevents.md)

- ModEvents subscribe sets are content and mod dependent; only the hook field names are closed from the assembly.

### [UpdateTick branch and pipeline](machines/loop/loop-updatetick.md)

- The measured full tick runs at about 20 Hz on the internal game timer while UpdateTick is called once per Unity frame.

### [Dedicated server boot to first tick](machines/meta/architecture-map-boot.md)

- There is no managed EAC integrity gate on the boot path; the integrity violation UI exists only in a client-only gmUpdate branch.

### [Entity replication from UpdateTick](machines/network/network-entity-replication.md)

- Dirty flags for AliveFlags, PlayerStats, and equipment sit beside the diagram and can accompany the position package.

### [Join sequence server responsibilities](machines/network/protocol-join-sequence.md)

- The live join order sends PackageIds (id 0) before PlayerLogin and the auth/PlayerLoginAnswer exchange, and the client login stages mirror this sequence from UdpOpen through Joined.

### [Ally request handshake](machines/social/parties-factions-ally-handshake.md)

- SetStatus writes both directions with complementary statuses: Allies both sides, OutgoingInvite on source paired with IncomingInvite on target, and status 0 clears the pair.
- ProcessAllyRequest is server-only and runs ComputeTransition then sends NetPackageAllyResponse; AllyUpdateResponse applies the status and fires OnAllyChangeEvent on each side.
- NotAllied has a terminal exit in the diagram for a pair that is simply not allied; it has outgoing transitions so it is not marked final.

### [Chat server routing](machines/social/chat-server-routing.md)

- The routing decision is recipient-list based, not channel based: the sender client supplies recipient ids for party or whisper messages, and the server carries EChatType through for client display.
- Command handling for a slash-prefixed message and the Discord relay are separate paths outside ChatMessageServer; system notifications use EnumGameMessages through GameManager.GameMessage.

### [Faction standing and relationship tiers](machines/social/parties-factions-faction-relationship.md)

- GetRelationshipValue returns 400 Neutral when either entity is null, 800 Love when both share a factionId, and otherwise reads Faction[a.factionId].GetRelationship(b.factionId).
- Standing is a continuous float per faction pair; the states are tier buckets, not stored values, and Leader has no outgoing transition in the diagram.

### [Party membership lifecycle](machines/social/parties-factions-membership-lifecycle.md)

- NoParty has a terminal exit in the diagram when a player is gone; because it also has outgoing transitions it is not marked final.
- Party capacity is capped at 8 members; AddPlayer refuses duplicates and full parties, and a party of one is not kept except under the AutoParty world stat where the primary player is retained.
- The leader's leave, kick, or disconnect resets LeaderIndex to 0 or promotes the prior leader.

### [Twitch voting and action execution](machines/social/twitch-integration-voting.md)

- The Twitch connection (IRC, PubSub, OAuth) and Extension surface are client-hosted residuals; the server validates and executes actions and schedules votes.
- AllowActions, ActionCooldownModifier, UseProgression, HighestGameStage, and IntegrationSetting tune what viewers may do and how strong the effect is.
- The vote scheduler spaces windows 3 seconds apart and registers participants through AddParticipant; its server singleton is Twitch.TwitchVoteScheduler.

### [Apply thread and wire](machines/world/light-mesh-water-apply-thread-wire.md)

- ApplyChanges also marks the chunk and its four neighbors NeedsRegenerationOrBits and adds a NetPackageMeasure sample after FinalizeSend and SendUpdateToClients (docs/world/light-mesh-water.md lines 343-349).
- The client and listen path re-enters the same GetChangeWriter and RecordChange queue through NetPackageWaterSimChunkUpdate.ProcessPackage, so remote updates merge into this apply queue (docs/world/light-mesh-water.md line 364).
- Evaporation is separate: WaterEvaporationManager schedules block updates that change water through the normal ticker rather than calling WaterSimulationNative jobs directly (docs/world/light-mesh-water.md lines 386-393).

### [Block trigger firing](machines/world/block-shapes-trigger-firing.md)

- The initial Latched entry runs SetTriggeredValueFlag(channel), which toggles the channel bit in TriggeredValues when OnTriggered receives a pulse (docs/world/block-shapes.md lines 868-881).
- Triggers saved with NeedsTriggered=1 fire through the manager in the deferred path with a null player; TriggerManager.HandleNeedTriggers calls Trigger(null, blockTrigger) on a 3 second timer (docs/world/block-shapes.md lines 910-919).
- POI reset runs TriggerManager.RefreshTriggers, which resets NeedsTriggered states and re-runs Block.OnTriggerRefresh per trigger before processing deferred fires (docs/world/block-shapes.md lines 920-927).

### [Builder processor lifecycle](machines/world/dynamic-mesh-builder-processor-lifecycle.md)

- DynamicMeshChunkProcessor.Status is the DynamicMeshBuilderStatus enum; the generation thread advances a processor from Ready into one of four start states, waits while Running, and reacts to Complete, PreviewComplete, Stopped, and Error in CheckBuilders (docs/world/dynamic-mesh.md lines 187-193).
- The V3.4.0 b10 subsystem is inert: no world-start path calls DynamicMeshManager.Init, prefs 203-209 are no longer loaded at world start, and the manager starts only from the Dynamic mesh console command, the pref hook, or a possible scene Awake (docs/world/dynamic-mesh.md lines 456-554).

### [Chunk dirty and mesh regeneration cycle](machines/world/world-chunks-dirty-mesh-cycle.md)

- The prose directly before this diagram describes delayed and batched regeneration: ChunkPosNeedsRegeneration_DelayedStart and ChunkPosNeedsRegeneration_DelayedStop accumulate 16-block Y-slice masks and flush them through Chunk.NeedsRegenerationOrBits when the delayed count returns to zero (docs/world/world-chunks.md lines 721-732 and 1038-1043).
- SetBlockRaw is the silent in-chunk write used by load, falling, inject, and some tile entity paths; prefer SetBlock when the mesh must update (docs/world/world-chunks.md lines 713-719).

### [Chunk progress flags](machines/world/world-chunks-progress-flags-lifecycle.md)

- Stock InProgressCopying, Decorating, Lighting, Regeneration, Unloading, Saving, and Networking are independent volatiles; they can overlap and are not a single exclusive enum (docs/world/world-chunks.md line 658).
- The V3.5.0 b16 diagnostics rework replaces ChunkCluster.ChunkState and UpdateRegenerationState with the nested ChunkRegenerationState enum (Start 0, FindingMeshLayer 1, GeneratingMeshLayer 2, AddingMeshLayer 3, Complete 4) and one per-cluster state and timestamp cell under regenerationThreadDiagnosticLock; RegenerateChunk calls UpdateRegenerationDiagnostic five times (docs/world/world-chunks.md lines 734-763).

### [Chunk provider lifecycle](machines/world/chunk-providers-lifecycle.md)

- RequestChunk only enqueues a key and almost nothing calls it; the real demand signal is player-position streaming through ChunkManager.GetNextChunkToProvide (docs/world/chunk-providers.md lines 191-196).
- The V3.5.0 b16 diagnostics rewrite wraps GenerateSingleChunk with DiagnosticGenerationStart and DiagnosticGenerationEnd inside GenerateChunksThread on the dedicated generation thread; decoration control flow is unchanged, so the known chunk-decoration NRE remains (docs/world/chunk-providers.md lines 211-245).

### [Coroutine driver and worker task](machines/world/world-generation-run-lifecycle.md)

- GenerateFromServer is a Unity coroutine on the main thread that starts totalMS, yields GenerateData, yields SaveData with promptMode Off, and then calls Cleanup (docs/world/world-generation.md lines 1563-1565).
- On a dedicated server the worker progress messages are dropped because SetMessage logs only when logToConsole is true, while progress messages still drive the client preview window (docs/world/world-generation.md lines 1587-1595).
- Fault propagation from nested tasks goes through ThrowIfTaskFaulted, which rethrows on the worker and the driver converts to Faulted (docs/world/world-generation.md lines 1625-1626).

### [Damage, upgrade, and downgrade lifecycle](machines/world/blocks-damage-upgrade-downgrade-lifecycle.md)

- OnBlockDamaged is the whole engine; DamageBlock is a one-line forward with recursion depth 0 on the authority. V3.4.0 removed two dynamic-mesh ChunkChanged notifications, shrinking the body from IL 497 to IL 487 (docs/world/blocks.md lines 631-633).
- A hit on a multiblock child resolves the parent position and recurses so damage always lands on the parent record (docs/world/blocks.md lines 635-637).

### [Light propagation](machines/world/light-mesh-water-light-propagation.md)

- NeedsLightCalculation is cleared when neighbor chunks are lit; IsNeighbourChunksLit fails if any non-null neighbor still has the flag (docs/world/light-mesh-water.md lines 86-91).
- Server-side light queries read the chunk chnLight channel; a missing chunk falls back to 0 for GetBlockLightValue or the ambient day or night constant for GetLightBrightness (docs/world/light-mesh-water.md lines 49-75).
- LightManager.CreateServer lazily creates the server light oracle used by stealth and sleeper disturbance queries (docs/world/light-mesh-water.md lines 35-39).

### [SaveDataUtils lifecycle: manager and prefs selection](machines/world/save-persistence-savedatautils-lifecycle.md)

- LaunchPrefs.PlayerPrefsFile defaults to DeviceFlags.IsCurrent(24) (XBoxSeriesS or X only), so the dedicated server defaults to SaveDataPrefsUnity unless launched with -PlayerPrefsFile (docs/world/save-persistence.md lines 240-243).
- SaveDataManager (the real implementation) is never instantiated on the dedicated server because the provider is null; the dedicated server runs SaveDataManager_Placeholder (docs/world/save-persistence.md lines 266-271).
- SetSaveDataManagerOverride and SetSaveDataPrefsOverride are test or automation hooks with no dedicated caller; Destroy flushes SdPlayerPrefs, cleans up the manager, resets prefs, and destroys the native provider (docs/world/save-persistence.md lines 245-250).

### [The server send loop](machines/world/dynamic-mesh-server-send-loop.md)

- MaxActiveSyncs defaults to 10 and is console-settable; per-client ItemsToSend is keyed by region and the nearest region to the player is chosen first (docs/world/dynamic-mesh.md lines 381-400).
- The SendMessage flag flow control allows at most one outstanding mesh per client at a time; the client-to-server empty NetPackageDynamicMesh is the acknowledgement (docs/world/dynamic-mesh.md lines 402-405).
- The b10 send loop code exists and DynamicMeshServer.Update is still called from DynamicMeshManager.Update only while the manager ticks; a stock b10 server does not start the manager (docs/world/dynamic-mesh.md lines 338-343 and 539-545).

### [World save state machine (managed)](machines/world/save-region-world-save-lifecycle.md)

- The V3.5.0 b16 SaveLoad(Stream) body shrinks from IL 926 to IL 922 because of the catch-log rewrite; version literals above 14 load as 1,3,50,16 and are ignored by the reader with no serialization order change, and a b10 save loads on b16 (docs/world/save-region.md lines 8-20).
- WorldState.SetFrom snapshots water level, seed, time, entity id, sleeper, trigger, and wall volume streams, dynamic spawner state, AIDirector state, and chunk sizes (docs/world/save-region.md lines 122-123).
- The save call chain also allows an optional backup copy on Save(String) before SaveLoad (docs/world/save-region.md line 82).
