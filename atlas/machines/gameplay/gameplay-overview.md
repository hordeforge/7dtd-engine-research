# Gameplay slice dispatcher

Generated from [`data/gameplay/gameplay-overview.json`](../../data/gameplay/gameplay-overview.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md)

Slice dispatcher for gameplay: routes from idle into each gameplay state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/gameplay-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 25 | 48 |  |

![Gameplay slice dispatcher](../../svg/gameplay/gameplay-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "Buff instance lifecycle" as s1
    state "Damage response application flow" as s2
    state "Death and kill flow" as s3
    state "Craft lifecycle" as s4
    state "Recipe unlock progression" as s5
    state "Holding and using an item (equip and switch)" as s6
    state "Holding and using an item (primary action)" as s7
    state "Loot container generation lifecycle" as s8
    state "Trader inventory restock" as s9
    state "Trader open hours and physical area" as s10
    state "Vending machine rental lifecycle" as s11
    state "Perk purchase" as s12
    state "XP and level-up" as s13
    state "Per-chunk spawn budget accounting" as s14
    state "Chunk-heat scouts and screamer hordes" as s15
    state "From spawn decision to entity to client" as s16
    state "Powered trap armed, firing and cooldown" as s17
    state "Workstation recipe queue and craft timer" as s18
    state "Power source on/off and distribution cycle" as s19
    state "Power trigger delay, duration and cooldown" as s20
    state "AutoTurret sleep, awake and overheated machine" as s21
    state "Drone follow, sentry, attack and heal state machine" as s22
    state "Vehicle park, mount and drive lifecycle" as s23
    state "Per-biome storm state machine" as s24
    [*] --> s0
    s0 --> s1: to-buffs-lifecycle
    s1 --> s0: done
    s0 --> s2: to-combat-damage-application
    s2 --> s0: done
    s0 --> s3: to-combat-damage-death
    s3 --> s0: done
    s0 --> s4: to-crafting-craft-lifecycle
    s4 --> s0: done
    s0 --> s5: to-crafting-recipe-unlock
    s5 --> s0: done
    s0 --> s6: to-items-hand-mode
    s6 --> s0: done
    s0 --> s7: to-items-use-action
    s7 --> s0: done
    s0 --> s8: to-loot-economy-loot-container-lifecycle
    s8 --> s0: done
    s0 --> s9: to-loot-economy-trader-inventory-restock
    s9 --> s0: done
    s0 --> s10: to-loot-economy-trader-open-hours
    s10 --> s0: done
    s0 --> s11: to-loot-economy-vending-machine-rental
    s11 --> s0: done
    s0 --> s12: to-progression-perk-purchase
    s12 --> s0: done
    s0 --> s13: to-progression-xp-level
    s13 --> s0: done
    s0 --> s14: to-spawning-chunk-budget
    s14 --> s0: done
    s0 --> s15: to-spawning-chunk-heat-horde
    s15 --> s0: done
    s0 --> s16: to-spawning-entity-replication
    s16 --> s0: done
    s0 --> s17: to-tile-entities-power-powered-trap
    s17 --> s0: done
    s0 --> s18: to-tile-entities-power-recipe-queue
    s18 --> s0: done
    s0 --> s19: to-tile-entities-power-source-on-off
    s19 --> s0: done
    s0 --> s20: to-tile-entities-power-trigger-lifecycle
    s20 --> s0: done
    s0 --> s21: to-vehicles-drones-turrets-autoturret
    s21 --> s0: done
    s0 --> s22: to-vehicles-drones-turrets-drone-state-machine
    s22 --> s0: done
    s0 --> s23: to-vehicles-drones-turrets-vehicle-mount-drive
    s23 --> s0: done
    s0 --> s24: to-weather-environment-storm-lifecycle
    s24 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| Buff instance lifecycle |  | normal | EntityBuffs.AddBuff creates or refreshes a BuffValue per entity; EntityBuffs.Tick starts effects, counts duration down each tick, and drains marked or expired instances through onSelfBuffFinish and onSelfBuffRemove. | [Buff instance lifecycle](buffs-lifecycle.md) |
| Damage response application flow |  | normal | An incoming damage hit is rejected for dead or invulnerable targets, otherwise resolves the body part and equipment slot, applies armor and buff modifiers, subtracts health, and runs ProcessDamageResponse to decide. | [Damage response application flow](combat-damage-application.md) |
| Death and kill flow |  | normal | When health reaches zero the entity dies, runs OnEntityDeath to award kill XP, remove death buffs and drop loot, then goes to despawn for zombies and animals or respawn for players. | [Death and kill flow](combat-damage-death.md) |
| Craft lifecycle |  | normal | A craft request is validated by CanCraft, queued as a RecipeQueueItem, accumulates craft time, and completes by consuming ingredients, producing tiered output and granting crafting XP, or is rejected or cancelled. | [Craft lifecycle](crafting-craft-lifecycle.md) |
| Recipe unlock progression |  | normal | A learnable recipe starts locked by skill, perk, or schematic requirements and becomes unlocked when the player meets the requirement; while locked it blocks CanCraft regardless of ingredients. | [Recipe unlock progression](crafting-recipe-unlock.md) |
| Holding and using an item (equip and switch) |  | normal | The Hand holding mode selects which inventory instance is held: no slot, Current toolbelt slot, Bare hand, or Transient external item, and a slot switch runs Unequip and TransitionRoutine before reconciling and. | [Holding and using an item (equip and switch)](items-hand-mode.md) |
| Holding and using an item (primary action) |  | normal | The hand draws a selected toolbelt item, accepts Execute press and release around per-tick updates, resolves the action to hit, fire, or consume, applies cooldown, and returns to ready or holsters on a switch. | [Holding and using an item (primary action)](items-use-action.md) |
| Loot container generation lifecycle |  | normal | A world-placed loot container starts unlooted, rolls its contents once on the first server open through LootContainerOpened and LootContainer.Spawn, empties when a player takes the items, and re-arms after. | [Loot container generation lifecycle](loot-economy-loot-container-lifecycle.md) |
| Trader inventory restock |  | normal | Trader stock restocks lazily when a player opens the trader: TraderInventoryRequested checks ResetInterval and elapsed world ticks, then either returns unchanged or snaps lastInventoryUpdate to a boundary, runs. | [Trader inventory restock](loot-economy-trader-inventory-restock.md) |
| Trader open hours and physical area |  | normal | EntityTrader.OnUpdateLive samples TraderInfo.IsOpen and IsWarningTime against worldTime mod 24000 and drives TraderArea warning and closed states, teleporting players out when the close time arrives and reopening at. | [Trader open hours and physical area](loot-economy-trader-open-hours.md) |
| Vending machine rental lifecycle |  | normal | A TileEntityVendingMachine starts unowned, becomes rented for 30 in-game days when a player pays RentCost, can be renewed and stocked by its owner, expires when the rental term ends, and returns to unowned through. | [Vending machine rental lifecycle](loot-economy-vending-machine-rental.md) |
| Perk purchase |  | normal | A player spends skill points on a progression name; CanPurchase checks prerequisites, cost, and max level, then the level rises, points decrease, and RefreshPerks recomputes effects before returning to the ready state. | [Perk purchase](progression-perk-purchase.md) |
| XP and level-up |  | normal | AddLevelExp applies XP bonuses and accumulates XP; crossing the next-level threshold increments player level and skill points, and recursive level-ups continue while XP remains above the next threshold. | [XP and level-up](progression-xp-level.md) |
| Per-chunk spawn budget accounting |  | normal | When a biome-sourced entity unloads, OnEntityUnloaded classifies the removal reason: unloaded keeps the reserved slot, despawn frees only count, and kill or capture decrements both count and maxCount for attrition until. | [Per-chunk spawn budget accounting](spawning-chunk-budget.md) |
| Chunk-heat scouts and screamer hordes |  | normal | AIDirectorChunkEventComponent decays region heat every 5 seconds; crossing activity 25 with horde stats enabled picks a chunk event, starts cooldowns and neighbors, spawns a gamestage-scaled scout party, and optionally. | [Chunk-heat scouts and screamer hordes](spawning-chunk-heat-horde.md) |
| From spawn decision to entity to client |  | normal | A decided spawn is created by EntityFactory, registered in world entity lists, tracked when a player is in interest range, replicated to the client, can become untracked when the player leaves range, and finally removed. | [From spawn decision to entity to client](spawning-entity-replication.md) |
| Powered trap armed, firing and cooldown |  | normal | A powered trap arms when HandlePowerReceived supplies the full RequiredPower, fires at targets in range and matching its mask, consumes ranged ammo per shot, recovers into cooldown and re-arms after the attack interval,. | [Powered trap armed, firing and cooldown](tile-entities-power-powered-trap.md) |
| Workstation recipe queue and craft timer |  | normal | TileEntityWorkstation.HandleRecipeQueue advances the active recipe queue slot while burning: it decrements CraftingTimeLeft, emits each finished item through AddCraftComplete and Multiplier, calls cycleRecipeQueue at. | [Workstation recipe queue and craft timer](tile-entities-power-recipe-queue.md) |
| Power source on/off and distribution cycle |  | normal | A power source turns on when switched, generates while CurrentPower is below MaxPower, offers min(MaxOutput, CurrentPower) to children and drains LastPowerUsed, and turns off either automatically when a generator runs. | [Power source on/off and distribution cycle](tile-entities-power-source-on-off.md) |
| Power trigger delay, duration and cooldown |  | normal | A PowerTrigger driven by PowerManager.CachedUpdateCall records lastPowerTime when motion, a pressure plate or a tripwire triggers it, waits out delayStartTime, holds power for powerTime while parentTriggered is active,. | [Power trigger delay, duration and cooldown](tile-entities-power-trigger-lifecycle.md) |
| AutoTurret sleep, awake and overheated machine |  | normal | AutoTurretFireController.Update runs a TurretState machine: it sleeps with no target, wakes when findTarget acquires an enemy and tracks and fires while aligned and cool, overheats under sustained fire until cooldown. | [AutoTurret sleep, awake and overheated machine](vehicles-drones-turrets-autoturret.md) |
| Drone follow, sentry, attack and heal state machine |  | normal | EntityDrone.updateState dispatches on a staged State value among Idle, Follow, Sentry, Heal and Attack based on owner distance, sensor enemies, ally medical need and player orders, and moves to Shutdown when unowned or. | [Drone follow, sentry, attack and heal state machine](vehicles-drones-turrets-drone-state-machine.md) |
| Vehicle park, mount and drive lifecycle |  | normal | An EntityVehicle parks under PhysicsFixedUpdate, mounts a rider through AttachEntityToSelf, enters Driving when the rider is in seat 0, returns to Mounted when input stops, parks on DriverRemoved, unloads when its chunk. | [Vehicle park, mount and drive lifecycle](vehicles-drones-turrets-vehicle-mount-drive.md) |
| Per-biome storm state machine |  | normal | BiomeWeather.ServerTimeUpdate schedules the next storm off GameRandom, switches to the stormbuild weather during Building, enters Storming when the build window elapses, and resets to Clear after stormWorldTime plus. | [Per-biome storm state machine](weather-environment-storm-lifecycle.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-buffs-lifecycle |  | Buff instance lifecycle | Route from idle into the buffs-lifecycle machine. |  |  | [`docs/gameplay/buffs.md:227`](../../../docs/gameplay/buffs.md#L227) |
| 1 | Buff instance lifecycle | done |  | Idle | The buffs-lifecycle machine completes and returns control to idle. |  |  | [`docs/gameplay/buffs.md:227`](../../../docs/gameplay/buffs.md#L227) |
| 2 | Idle | to-combat-damage-application |  | Damage response application flow | Route from idle into the combat-damage-application machine. |  |  | [`docs/gameplay/combat-damage.md:315`](../../../docs/gameplay/combat-damage.md#L315) |
| 3 | Damage response application flow | done |  | Idle | The combat-damage-application machine completes and returns control to idle. |  |  | [`docs/gameplay/combat-damage.md:315`](../../../docs/gameplay/combat-damage.md#L315) |
| 4 | Idle | to-combat-damage-death |  | Death and kill flow | Route from idle into the combat-damage-death machine. |  |  | [`docs/gameplay/combat-damage.md:474`](../../../docs/gameplay/combat-damage.md#L474) |
| 5 | Death and kill flow | done |  | Idle | The combat-damage-death machine completes and returns control to idle. |  |  | [`docs/gameplay/combat-damage.md:474`](../../../docs/gameplay/combat-damage.md#L474) |
| 6 | Idle | to-crafting-craft-lifecycle |  | Craft lifecycle | Route from idle into the crafting-craft-lifecycle machine. |  |  | [`docs/gameplay/crafting-recipes.md:135`](../../../docs/gameplay/crafting-recipes.md#L135) |
| 7 | Craft lifecycle | done |  | Idle | The crafting-craft-lifecycle machine completes and returns control to idle. |  |  | [`docs/gameplay/crafting-recipes.md:135`](../../../docs/gameplay/crafting-recipes.md#L135) |
| 8 | Idle | to-crafting-recipe-unlock |  | Recipe unlock progression | Route from idle into the crafting-recipe-unlock machine. |  |  | [`docs/gameplay/crafting-recipes.md:262`](../../../docs/gameplay/crafting-recipes.md#L262) |
| 9 | Recipe unlock progression | done |  | Idle | The crafting-recipe-unlock machine completes and returns control to idle. |  |  | [`docs/gameplay/crafting-recipes.md:262`](../../../docs/gameplay/crafting-recipes.md#L262) |
| 10 | Idle | to-items-hand-mode |  | Holding and using an item (equip and switch) | Route from idle into the items-hand-mode machine. |  |  | [`docs/gameplay/items.md:1555`](../../../docs/gameplay/items.md#L1555) |
| 11 | Holding and using an item (equip and switch) | done |  | Idle | The items-hand-mode machine completes and returns control to idle. |  |  | [`docs/gameplay/items.md:1555`](../../../docs/gameplay/items.md#L1555) |
| 12 | Idle | to-items-use-action |  | Holding and using an item (primary action) | Route from idle into the items-use-action machine. |  |  | [`docs/gameplay/items.md:1537`](../../../docs/gameplay/items.md#L1537) |
| 13 | Holding and using an item (primary action) | done |  | Idle | The items-use-action machine completes and returns control to idle. |  |  | [`docs/gameplay/items.md:1537`](../../../docs/gameplay/items.md#L1537) |
| 14 | Idle | to-loot-economy-loot-container-lifecycle |  | Loot container generation lifecycle | Route from idle into the loot-economy-loot-container-lifecycle machine. |  |  | [`docs/gameplay/loot-economy.md:64`](../../../docs/gameplay/loot-economy.md#L64) |
| 15 | Loot container generation lifecycle | done |  | Idle | The loot-economy-loot-container-lifecycle machine completes and returns control to idle. |  |  | [`docs/gameplay/loot-economy.md:64`](../../../docs/gameplay/loot-economy.md#L64) |
| 16 | Idle | to-loot-economy-trader-inventory-restock |  | Trader inventory restock | Route from idle into the loot-economy-trader-inventory-restock machine. |  |  | [`docs/gameplay/loot-economy.md:149`](../../../docs/gameplay/loot-economy.md#L149) |
| 17 | Trader inventory restock | done |  | Idle | The loot-economy-trader-inventory-restock machine completes and returns control to idle. |  |  | [`docs/gameplay/loot-economy.md:149`](../../../docs/gameplay/loot-economy.md#L149) |
| 18 | Idle | to-loot-economy-trader-open-hours |  | Trader open hours and physical area | Route from idle into the loot-economy-trader-open-hours machine. |  |  | [`docs/gameplay/loot-economy.md:223`](../../../docs/gameplay/loot-economy.md#L223) |
| 19 | Trader open hours and physical area | done |  | Idle | The loot-economy-trader-open-hours machine completes and returns control to idle. |  |  | [`docs/gameplay/loot-economy.md:223`](../../../docs/gameplay/loot-economy.md#L223) |
| 20 | Idle | to-loot-economy-vending-machine-rental |  | Vending machine rental lifecycle | Route from idle into the loot-economy-vending-machine-rental machine. |  |  | [`docs/gameplay/loot-economy.md:341`](../../../docs/gameplay/loot-economy.md#L341) |
| 21 | Vending machine rental lifecycle | done |  | Idle | The loot-economy-vending-machine-rental machine completes and returns control to idle. |  |  | [`docs/gameplay/loot-economy.md:341`](../../../docs/gameplay/loot-economy.md#L341) |
| 22 | Idle | to-progression-perk-purchase |  | Perk purchase | Route from idle into the progression-perk-purchase machine. |  |  | [`docs/gameplay/progression.md:101`](../../../docs/gameplay/progression.md#L101) |
| 23 | Perk purchase | done |  | Idle | The progression-perk-purchase machine completes and returns control to idle. |  |  | [`docs/gameplay/progression.md:101`](../../../docs/gameplay/progression.md#L101) |
| 24 | Idle | to-progression-xp-level |  | XP and level-up | Route from idle into the progression-xp-level machine. |  |  | [`docs/gameplay/progression.md:60`](../../../docs/gameplay/progression.md#L60) |
| 25 | XP and level-up | done |  | Idle | The progression-xp-level machine completes and returns control to idle. |  |  | [`docs/gameplay/progression.md:60`](../../../docs/gameplay/progression.md#L60) |
| 26 | Idle | to-spawning-chunk-budget |  | Per-chunk spawn budget accounting | Route from idle into the spawning-chunk-budget machine. |  |  | [`docs/gameplay/spawning.md:285`](../../../docs/gameplay/spawning.md#L285) |
| 27 | Per-chunk spawn budget accounting | done |  | Idle | The spawning-chunk-budget machine completes and returns control to idle. |  |  | [`docs/gameplay/spawning.md:285`](../../../docs/gameplay/spawning.md#L285) |
| 28 | Idle | to-spawning-chunk-heat-horde |  | Chunk-heat scouts and screamer hordes | Route from idle into the spawning-chunk-heat-horde machine. |  |  | [`docs/gameplay/spawning.md:502`](../../../docs/gameplay/spawning.md#L502) |
| 29 | Chunk-heat scouts and screamer hordes | done |  | Idle | The spawning-chunk-heat-horde machine completes and returns control to idle. |  |  | [`docs/gameplay/spawning.md:502`](../../../docs/gameplay/spawning.md#L502) |
| 30 | Idle | to-spawning-entity-replication |  | From spawn decision to entity to client | Route from idle into the spawning-entity-replication machine. |  |  | [`docs/gameplay/spawning.md:684`](../../../docs/gameplay/spawning.md#L684) |
| 31 | From spawn decision to entity to client | done |  | Idle | The spawning-entity-replication machine completes and returns control to idle. |  |  | [`docs/gameplay/spawning.md:684`](../../../docs/gameplay/spawning.md#L684) |
| 32 | Idle | to-tile-entities-power-powered-trap |  | Powered trap armed, firing and cooldown | Route from idle into the tile-entities-power-powered-trap machine. |  |  | [`docs/gameplay/tile-entities-power.md:1359`](../../../docs/gameplay/tile-entities-power.md#L1359) |
| 33 | Powered trap armed, firing and cooldown | done |  | Idle | The tile-entities-power-powered-trap machine completes and returns control to idle. |  |  | [`docs/gameplay/tile-entities-power.md:1359`](../../../docs/gameplay/tile-entities-power.md#L1359) |
| 34 | Idle | to-tile-entities-power-recipe-queue |  | Workstation recipe queue and craft timer | Route from idle into the tile-entities-power-recipe-queue machine. |  |  | [`docs/gameplay/tile-entities-power.md:929`](../../../docs/gameplay/tile-entities-power.md#L929) |
| 35 | Workstation recipe queue and craft timer | done |  | Idle | The tile-entities-power-recipe-queue machine completes and returns control to idle. |  |  | [`docs/gameplay/tile-entities-power.md:929`](../../../docs/gameplay/tile-entities-power.md#L929) |
| 36 | Idle | to-tile-entities-power-source-on-off |  | Power source on/off and distribution cycle | Route from idle into the tile-entities-power-source-on-off machine. |  |  | [`docs/gameplay/tile-entities-power.md:460`](../../../docs/gameplay/tile-entities-power.md#L460) |
| 37 | Power source on/off and distribution cycle | done |  | Idle | The tile-entities-power-source-on-off machine completes and returns control to idle. |  |  | [`docs/gameplay/tile-entities-power.md:460`](../../../docs/gameplay/tile-entities-power.md#L460) |
| 38 | Idle | to-tile-entities-power-trigger-lifecycle |  | Power trigger delay, duration and cooldown | Route from idle into the tile-entities-power-trigger-lifecycle machine. |  |  | [`docs/gameplay/tile-entities-power.md:1338`](../../../docs/gameplay/tile-entities-power.md#L1338) |
| 39 | Power trigger delay, duration and cooldown | done |  | Idle | The tile-entities-power-trigger-lifecycle machine completes and returns control to idle. |  |  | [`docs/gameplay/tile-entities-power.md:1338`](../../../docs/gameplay/tile-entities-power.md#L1338) |
| 40 | Idle | to-vehicles-drones-turrets-autoturret |  | AutoTurret sleep, awake and overheated machine | Route from idle into the vehicles-drones-turrets-autoturret machine. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:1329`](../../../docs/gameplay/vehicles-drones-turrets.md#L1329) |
| 41 | AutoTurret sleep, awake and overheated machine | done |  | Idle | The vehicles-drones-turrets-autoturret machine completes and returns control to idle. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:1329`](../../../docs/gameplay/vehicles-drones-turrets.md#L1329) |
| 42 | Idle | to-vehicles-drones-turrets-drone-state-machine |  | Drone follow, sentry, attack and heal state machine | Route from idle into the vehicles-drones-turrets-drone-state-machine machine. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:698`](../../../docs/gameplay/vehicles-drones-turrets.md#L698) |
| 43 | Drone follow, sentry, attack and heal state machine | done |  | Idle | The vehicles-drones-turrets-drone-state-machine machine completes and returns control to idle. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:698`](../../../docs/gameplay/vehicles-drones-turrets.md#L698) |
| 44 | Idle | to-vehicles-drones-turrets-vehicle-mount-drive |  | Vehicle park, mount and drive lifecycle | Route from idle into the vehicles-drones-turrets-vehicle-mount-drive machine. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:215`](../../../docs/gameplay/vehicles-drones-turrets.md#L215) |
| 45 | Vehicle park, mount and drive lifecycle | done |  | Idle | The vehicles-drones-turrets-vehicle-mount-drive machine completes and returns control to idle. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:215`](../../../docs/gameplay/vehicles-drones-turrets.md#L215) |
| 46 | Idle | to-weather-environment-storm-lifecycle |  | Per-biome storm state machine | Route from idle into the weather-environment-storm-lifecycle machine. |  |  | [`docs/gameplay/weather-environment.md:151`](../../../docs/gameplay/weather-environment.md#L151) |
| 47 | Per-biome storm state machine | done |  | Idle | The weather-environment-storm-lifecycle machine completes and returns control to idle. |  |  | [`docs/gameplay/weather-environment.md:151`](../../../docs/gameplay/weather-environment.md#L151) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-buffs-lifecycle` | Start Buff instance lifecycle | The dispatcher routes into the buffs-lifecycle state machine. |
| `to-combat-damage-application` | Start Damage response application flow | The dispatcher routes into the combat-damage-application state machine. |
| `to-combat-damage-death` | Start Death and kill flow | The dispatcher routes into the combat-damage-death state machine. |
| `to-crafting-craft-lifecycle` | Start Craft lifecycle | The dispatcher routes into the crafting-craft-lifecycle state machine. |
| `to-crafting-recipe-unlock` | Start Recipe unlock progression | The dispatcher routes into the crafting-recipe-unlock state machine. |
| `to-items-hand-mode` | Start Holding and using an item (equip and switch) | The dispatcher routes into the items-hand-mode state machine. |
| `to-items-use-action` | Start Holding and using an item (primary action) | The dispatcher routes into the items-use-action state machine. |
| `to-loot-economy-loot-container-lifecycle` | Start Loot container generation lifecycle | The dispatcher routes into the loot-economy-loot-container-lifecycle state machine. |
| `to-loot-economy-trader-inventory-restock` | Start Trader inventory restock | The dispatcher routes into the loot-economy-trader-inventory-restock state machine. |
| `to-loot-economy-trader-open-hours` | Start Trader open hours and physical area | The dispatcher routes into the loot-economy-trader-open-hours state machine. |
| `to-loot-economy-vending-machine-rental` | Start Vending machine rental lifecycle | The dispatcher routes into the loot-economy-vending-machine-rental state machine. |
| `to-progression-perk-purchase` | Start Perk purchase | The dispatcher routes into the progression-perk-purchase state machine. |
| `to-progression-xp-level` | Start XP and level-up | The dispatcher routes into the progression-xp-level state machine. |
| `to-spawning-chunk-budget` | Start Per-chunk spawn budget accounting | The dispatcher routes into the spawning-chunk-budget state machine. |
| `to-spawning-chunk-heat-horde` | Start Chunk-heat scouts and screamer hordes | The dispatcher routes into the spawning-chunk-heat-horde state machine. |
| `to-spawning-entity-replication` | Start From spawn decision to entity to client | The dispatcher routes into the spawning-entity-replication state machine. |
| `to-tile-entities-power-powered-trap` | Start Powered trap armed, firing and cooldown | The dispatcher routes into the tile-entities-power-powered-trap state machine. |
| `to-tile-entities-power-recipe-queue` | Start Workstation recipe queue and craft timer | The dispatcher routes into the tile-entities-power-recipe-queue state machine. |
| `to-tile-entities-power-source-on-off` | Start Power source on/off and distribution cycle | The dispatcher routes into the tile-entities-power-source-on-off state machine. |
| `to-tile-entities-power-trigger-lifecycle` | Start Power trigger delay, duration and cooldown | The dispatcher routes into the tile-entities-power-trigger-lifecycle state machine. |
| `to-vehicles-drones-turrets-autoturret` | Start AutoTurret sleep, awake and overheated machine | The dispatcher routes into the vehicles-drones-turrets-autoturret state machine. |
| `to-vehicles-drones-turrets-drone-state-machine` | Start Drone follow, sentry, attack and heal state machine | The dispatcher routes into the vehicles-drones-turrets-drone-state-machine state machine. |
| `to-vehicles-drones-turrets-vehicle-mount-drive` | Start Vehicle park, mount and drive lifecycle | The dispatcher routes into the vehicles-drones-turrets-vehicle-mount-drive state machine. |
| `to-weather-environment-storm-lifecycle` | Start Per-biome storm state machine | The dispatcher routes into the weather-environment-storm-lifecycle state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityBuffs::AddBuff` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |

## Sub-machines

- [AutoTurret sleep, awake and overheated machine](vehicles-drones-turrets-autoturret.md) · AutoTurretFireController.Update runs a TurretState machine: it sleeps with no target, wakes when findTarget acquires an enemy and tracks and fires while aligned and cool, overheats under sustained fire until cooldown vents heat and returns it to sleep, and returns home on power off.
- [Buff instance lifecycle](buffs-lifecycle.md) · EntityBuffs.AddBuff creates or refreshes a BuffValue per entity; EntityBuffs.Tick starts effects, counts duration down each tick, and drains marked or expired instances through onSelfBuffFinish and onSelfBuffRemove.
- [Chunk-heat scouts and screamer hordes](spawning-chunk-heat-horde.md) · AIDirectorChunkEventComponent decays region heat every 5 seconds; crossing activity 25 with horde stats enabled picks a chunk event, starts cooldowns and neighbors, spawns a gamestage-scaled scout party, and optionally turns reaching scouts into a horde before cleanup.
- [Craft lifecycle](crafting-craft-lifecycle.md) · A craft request is validated by CanCraft, queued as a RecipeQueueItem, accumulates craft time, and completes by consuming ingredients, producing tiered output and granting crafting XP, or is rejected or cancelled.
- [Damage response application flow](combat-damage-application.md) · An incoming damage hit is rejected for dead or invulnerable targets, otherwise resolves the body part and equipment slot, applies armor and buff modifiers, subtracts health, and runs ProcessDamageResponse to decide survive or death.
- [Death and kill flow](combat-damage-death.md) · When health reaches zero the entity dies, runs OnEntityDeath to award kill XP, remove death buffs and drop loot, then goes to despawn for zombies and animals or respawn for players.
- [Drone follow, sentry, attack and heal state machine](vehicles-drones-turrets-drone-state-machine.md) · EntityDrone.updateState dispatches on a staged State value among Idle, Follow, Sentry, Heal and Attack based on owner distance, sensor enemies, ally medical need and player orders, and moves to Shutdown when unowned or powered off before performShutdown ends it.
- [From spawn decision to entity to client](spawning-entity-replication.md) · A decided spawn is created by EntityFactory, registered in world entity lists, tracked when a player is in interest range, replicated to the client, can become untracked when the player leaves range, and finally removed with biome budget accounting.
- [Holding and using an item (equip and switch)](items-hand-mode.md) · The Hand holding mode selects which inventory instance is held: no slot, Current toolbelt slot, Bare hand, or Transient external item, and a slot switch runs Unequip and TransitionRoutine before reconciling and equipping.
- [Holding and using an item (primary action)](items-use-action.md) · The hand draws a selected toolbelt item, accepts Execute press and release around per-tick updates, resolves the action to hit, fire, or consume, applies cooldown, and returns to ready or holsters on a switch.
- [Loot container generation lifecycle](loot-economy-loot-container-lifecycle.md) · A world-placed loot container starts unlooted, rolls its contents once on the first server open through LootContainerOpened and LootContainer.Spawn, empties when a player takes the items, and re-arms after LootRespawnDays unless a quest reset clears it first.
- [Per-biome storm state machine](weather-environment-storm-lifecycle.md) · BiomeWeather.ServerTimeUpdate schedules the next storm off GameRandom, switches to the stormbuild weather during Building, enters Storming when the build window elapses, and resets to Clear after stormWorldTime plus stormDuration; StormFrequency zero disables storms by pinning stormWorldTime to int.MaxValue.
- [Per-chunk spawn budget accounting](spawning-chunk-budget.md) · When a biome-sourced entity unloads, OnEntityUnloaded classifies the removal reason: unloaded keeps the reserved slot, despawn frees only count, and kill or capture decrements both count and maxCount for attrition until respawn restores it.
- [Perk purchase](progression-perk-purchase.md) · A player spends skill points on a progression name; CanPurchase checks prerequisites, cost, and max level, then the level rises, points decrease, and RefreshPerks recomputes effects before returning to the ready state.
- [Power source on/off and distribution cycle](tile-entities-power-source-on-off.md) · A power source turns on when switched, generates while CurrentPower is below MaxPower, offers min(MaxOutput, CurrentPower) to children and drains LastPowerUsed, and turns off either automatically when a generator runs out of fuel or directly when the player switches it off.
- [Power trigger delay, duration and cooldown](tile-entities-power-trigger-lifecycle.md) · A PowerTrigger driven by PowerManager.CachedUpdateCall records lastPowerTime when motion, a pressure plate or a tripwire triggers it, waits out delayStartTime, holds power for powerTime while parentTriggered is active, disconnects children in cooldown, and permanently disables if the trigger is single-use.
- [Powered trap armed, firing and cooldown](tile-entities-power-powered-trap.md) · A powered trap arms when HandlePowerReceived supplies the full RequiredPower, fires at targets in range and matching its mask, consumes ranged ammo per shot, recovers into cooldown and re-arms after the attack interval, stops on empty ammo until reloaded, and drops to unpowered when power is cut.
- [Recipe unlock progression](crafting-recipe-unlock.md) · A learnable recipe starts locked by skill, perk, or schematic requirements and becomes unlocked when the player meets the requirement; while locked it blocks CanCraft regardless of ingredients.
- [Trader inventory restock](loot-economy-trader-inventory-restock.md) · Trader stock restocks lazily when a player opens the trader: TraderInventoryRequested checks ResetInterval and elapsed world ticks, then either returns unchanged or snaps lastInventoryUpdate to a boundary, runs HandleFullReset and rebuilds the tier item groups.
- [Trader open hours and physical area](loot-economy-trader-open-hours.md) · EntityTrader.OnUpdateLive samples TraderInfo.IsOpen and IsWarningTime against worldTime mod 24000 and drives TraderArea warning and closed states, teleporting players out when the close time arrives and reopening at open time.
- [Vehicle park, mount and drive lifecycle](vehicles-drones-turrets-vehicle-mount-drive.md) · An EntityVehicle parks under PhysicsFixedUpdate, mounts a rider through AttachEntityToSelf, enters Driving when the rider is in seat 0, returns to Mounted when input stops, parks on DriverRemoved, unloads when its chunk unloads and materializes again through VehicleManager.Update, or is destroyed.
- [Vending machine rental lifecycle](loot-economy-vending-machine-rental.md) · A TileEntityVendingMachine starts unowned, becomes rented for 30 in-game days when a player pays RentCost, can be renewed and stocked by its owner, expires when the rental term ends, and returns to unowned through ClearVendingMachine or ClearOwner.
- [Workstation recipe queue and craft timer](tile-entities-power-recipe-queue.md) · TileEntityWorkstation.HandleRecipeQueue advances the active recipe queue slot while burning: it decrements CraftingTimeLeft, emits each finished item through AddCraftComplete and Multiplier, calls cycleRecipeQueue at Multiplier zero to start the next recipe or return to idle, and pauses when fuel runs out or the station is beside water.
- [XP and level-up](progression-xp-level.md) · AddLevelExp applies XP bonuses and accumulates XP; crossing the next-level threshold increments player level and skill points, and recursive level-ups continue while XP remains above the next threshold.
