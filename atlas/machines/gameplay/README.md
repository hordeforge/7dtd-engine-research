# gameplay state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

25 machines, 162 states, 241 transitions. 14 of 14 corpus documents ruled on.

## Hierarchy

- [Gameplay slice dispatcher](gameplay-overview.md) (dispatcher, level 1, 25 states)
  - [AutoTurret sleep, awake and overheated machine](vehicles-drones-turrets-autoturret.md) (fsm, level 2, 3 states)
  - [Buff instance lifecycle](buffs-lifecycle.md) (lifecycle, level 2, 6 states)
  - [Chunk-heat scouts and screamer hordes](spawning-chunk-heat-horde.md) (fsm, level 2, 9 states)
  - [Craft lifecycle](crafting-craft-lifecycle.md) (lifecycle, level 2, 7 states)
  - [Damage response application flow](combat-damage-application.md) (sequence, level 2, 11 states)
  - [Death and kill flow](combat-damage-death.md) (lifecycle, level 2, 9 states)
  - [Drone follow, sentry, attack and heal state machine](vehicles-drones-turrets-drone-state-machine.md) (fsm, level 2, 7 states)
  - [From spawn decision to entity to client](spawning-entity-replication.md) (lifecycle, level 2, 8 states)
  - [Holding and using an item (equip and switch)](items-hand-mode.md) (fsm, level 2, 5 states)
  - [Holding and using an item (primary action)](items-use-action.md) (sequence, level 2, 8 states)
  - [Loot container generation lifecycle](loot-economy-loot-container-lifecycle.md) (lifecycle, level 2, 6 states)
  - [Per-biome storm state machine](weather-environment-storm-lifecycle.md) (lifecycle, level 2, 4 states)
  - [Per-chunk spawn budget accounting](spawning-chunk-budget.md) (dispatcher, level 2, 5 states)
  - [Perk purchase](progression-perk-purchase.md) (fsm, level 2, 5 states)
  - [Power source on/off and distribution cycle](tile-entities-power-source-on-off.md) (fsm, level 2, 5 states)
  - [Power trigger delay, duration and cooldown](tile-entities-power-trigger-lifecycle.md) (fsm, level 2, 5 states)
  - [Powered trap armed, firing and cooldown](tile-entities-power-powered-trap.md) (fsm, level 2, 5 states)
  - [Recipe unlock progression](crafting-recipe-unlock.md) (fsm, level 2, 2 states)
  - [Trader inventory restock](loot-economy-trader-inventory-restock.md) (fsm, level 2, 4 states)
  - [Trader open hours and physical area](loot-economy-trader-open-hours.md) (fsm, level 2, 3 states)
  - [Vehicle park, mount and drive lifecycle](vehicles-drones-turrets-vehicle-mount-drive.md) (lifecycle, level 2, 5 states)
  - [Vending machine rental lifecycle](loot-economy-vending-machine-rental.md) (lifecycle, level 2, 4 states)
  - [Workstation recipe queue and craft timer](tile-entities-power-recipe-queue.md) (fsm, level 2, 6 states)
  - [XP and level-up](progression-xp-level.md) (lifecycle, level 2, 5 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [AutoTurret sleep, awake and overheated machine](vehicles-drones-turrets-autoturret.md) | fsm | 2 | 3 | 6 | source | AutoTurretFireController.Update runs a TurretState machine: it sleeps with no target, wakes when findTarget acquires an enemy and tracks and fires while aligned and cool, overheats under sustained fire until cooldown vents heat and returns it to sleep, and returns home on power off. |
| [Buff instance lifecycle](buffs-lifecycle.md) | lifecycle | 2 | 6 | 8 | source | EntityBuffs.AddBuff creates or refreshes a BuffValue per entity; EntityBuffs.Tick starts effects, counts duration down each tick, and drains marked or expired instances through onSelfBuffFinish and onSelfBuffRemove. |
| [Chunk-heat scouts and screamer hordes](spawning-chunk-heat-horde.md) | fsm | 2 | 9 | 12 | source | AIDirectorChunkEventComponent decays region heat every 5 seconds; crossing activity 25 with horde stats enabled picks a chunk event, starts cooldowns and neighbors, spawns a gamestage-scaled scout party, and optionally turns reaching scouts into a horde before cleanup. |
| [Craft lifecycle](crafting-craft-lifecycle.md) | lifecycle | 2 | 7 | 7 | source | A craft request is validated by CanCraft, queued as a RecipeQueueItem, accumulates craft time, and completes by consuming ingredients, producing tiered output and granting crafting XP, or is rejected or cancelled. |
| [Damage response application flow](combat-damage-application.md) | sequence | 2 | 11 | 11 | source | An incoming damage hit is rejected for dead or invulnerable targets, otherwise resolves the body part and equipment slot, applies armor and buff modifiers, subtracts health, and runs ProcessDamageResponse to decide survive or death. |
| [Death and kill flow](combat-damage-death.md) | lifecycle | 2 | 9 | 10 | source | When health reaches zero the entity dies, runs OnEntityDeath to award kill XP, remove death buffs and drop loot, then goes to despawn for zombies and animals or respawn for players. |
| [Drone follow, sentry, attack and heal state machine](vehicles-drones-turrets-drone-state-machine.md) | fsm | 2 | 7 | 16 | source | EntityDrone.updateState dispatches on a staged State value among Idle, Follow, Sentry, Heal and Attack based on owner distance, sensor enemies, ally medical need and player orders, and moves to Shutdown when unowned or powered off before performShutdown ends it. |
| [From spawn decision to entity to client](spawning-entity-replication.md) | lifecycle | 2 | 8 | 9 | source | A decided spawn is created by EntityFactory, registered in world entity lists, tracked when a player is in interest range, replicated to the client, can become untracked when the player leaves range, and finally removed with biome budget accounting. |
| [Gameplay slice dispatcher](gameplay-overview.md) | dispatcher | 1 | 25 | 48 | source | Slice dispatcher for gameplay: routes from idle into each gameplay state machine and returns to idle when that machine completes. |
| [Holding and using an item (equip and switch)](items-hand-mode.md) | fsm | 2 | 5 | 8 | source | The Hand holding mode selects which inventory instance is held: no slot, Current toolbelt slot, Bare hand, or Transient external item, and a slot switch runs Unequip and TransitionRoutine before reconciling and equipping. |
| [Holding and using an item (primary action)](items-use-action.md) | sequence | 2 | 8 | 11 | source | The hand draws a selected toolbelt item, accepts Execute press and release around per-tick updates, resolves the action to hit, fire, or consume, applies cooldown, and returns to ready or holsters on a switch. |
| [Loot container generation lifecycle](loot-economy-loot-container-lifecycle.md) | lifecycle | 2 | 6 | 10 | source | A world-placed loot container starts unlooted, rolls its contents once on the first server open through LootContainerOpened and LootContainer.Spawn, empties when a player takes the items, and re-arms after LootRespawnDays unless a quest reset clears it first. |
| [Per-biome storm state machine](weather-environment-storm-lifecycle.md) | lifecycle | 2 | 4 | 6 | source | BiomeWeather.ServerTimeUpdate schedules the next storm off GameRandom, switches to the stormbuild weather during Building, enters Storming when the build window elapses, and resets to Clear after stormWorldTime plus stormDuration; StormFrequency zero disables storms by pinning stormWorldTime to int.MaxValue. |
| [Per-chunk spawn budget accounting](spawning-chunk-budget.md) | dispatcher | 2 | 5 | 6 | source | When a biome-sourced entity unloads, OnEntityUnloaded classifies the removal reason: unloaded keeps the reserved slot, despawn frees only count, and kill or capture decrements both count and maxCount for attrition until respawn restores it. |
| [Perk purchase](progression-perk-purchase.md) | fsm | 2 | 5 | 6 | source | A player spends skill points on a progression name; CanPurchase checks prerequisites, cost, and max level, then the level rises, points decrease, and RefreshPerks recomputes effects before returning to the ready state. |
| [Power source on/off and distribution cycle](tile-entities-power-source-on-off.md) | fsm | 2 | 5 | 7 | source | A power source turns on when switched, generates while CurrentPower is below MaxPower, offers min(MaxOutput, CurrentPower) to children and drains LastPowerUsed, and turns off either automatically when a generator runs out of fuel or directly when the player switches it off. |
| [Power trigger delay, duration and cooldown](tile-entities-power-trigger-lifecycle.md) | fsm | 2 | 5 | 6 | source | A PowerTrigger driven by PowerManager.CachedUpdateCall records lastPowerTime when motion, a pressure plate or a tripwire triggers it, waits out delayStartTime, holds power for powerTime while parentTriggered is active, disconnects children in cooldown, and permanently disables if the trigger is single-use. |
| [Powered trap armed, firing and cooldown](tile-entities-power-powered-trap.md) | fsm | 2 | 5 | 8 | source | A powered trap arms when HandlePowerReceived supplies the full RequiredPower, fires at targets in range and matching its mask, consumes ranged ammo per shot, recovers into cooldown and re-arms after the attack interval, stops on empty ammo until reloaded, and drops to unpowered when power is cut. |
| [Recipe unlock progression](crafting-recipe-unlock.md) | fsm | 2 | 2 | 3 | source | A learnable recipe starts locked by skill, perk, or schematic requirements and becomes unlocked when the player meets the requirement; while locked it blocks CanCraft regardless of ingredients. |
| [Trader inventory restock](loot-economy-trader-inventory-restock.md) | fsm | 2 | 4 | 6 | source | Trader stock restocks lazily when a player opens the trader: TraderInventoryRequested checks ResetInterval and elapsed world ticks, then either returns unchanged or snaps lastInventoryUpdate to a boundary, runs HandleFullReset and rebuilds the tier item groups. |
| [Trader open hours and physical area](loot-economy-trader-open-hours.md) | fsm | 2 | 3 | 5 | source | EntityTrader.OnUpdateLive samples TraderInfo.IsOpen and IsWarningTime against worldTime mod 24000 and drives TraderArea warning and closed states, teleporting players out when the close time arrives and reopening at open time. |
| [Vehicle park, mount and drive lifecycle](vehicles-drones-turrets-vehicle-mount-drive.md) | lifecycle | 2 | 5 | 9 | source | An EntityVehicle parks under PhysicsFixedUpdate, mounts a rider through AttachEntityToSelf, enters Driving when the rider is in seat 0, returns to Mounted when input stops, parks on DriverRemoved, unloads when its chunk unloads and materializes again through VehicleManager.Update, or is destroyed. |
| [Vending machine rental lifecycle](loot-economy-vending-machine-rental.md) | lifecycle | 2 | 4 | 6 | source | A TileEntityVendingMachine starts unowned, becomes rented for 30 in-game days when a player pays RentCost, can be renewed and stocked by its owner, expires when the rental term ends, and returns to unowned through ClearVendingMachine or ClearOwner. |
| [Workstation recipe queue and craft timer](tile-entities-power-recipe-queue.md) | fsm | 2 | 6 | 10 | source | TileEntityWorkstation.HandleRecipeQueue advances the active recipe queue slot while burning: it decrements CraftingTimeLeft, emits each finished item through AddCraftComplete and Multiplier, calls cycleRecipeQueue at Multiplier zero to start the next recipe or return to idle, and pauses when fuel runs out or the station is beside water. |
| [XP and level-up](progression-xp-level.md) | lifecycle | 2 | 5 | 7 | source | AddLevelExp applies XP bonuses and accumulates XP; crossing the next-level threshold increments player level and skill points, and recursive level-ups continue while XP remains above the next threshold. |
