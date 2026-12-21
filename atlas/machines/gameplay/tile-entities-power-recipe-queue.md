# Workstation recipe queue and craft timer

Generated from [`data/gameplay/tile-entities-power-recipe-queue.json`](../../data/gameplay/tile-entities-power-recipe-queue.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

TileEntityWorkstation.HandleRecipeQueue advances the active recipe queue slot while burning: it decrements CraftingTimeLeft, emits each finished item through AddCraftComplete and Multiplier, calls cycleRecipeQueue at Multiplier zero to start the next recipe or return to idle, and pauses when fuel runs out or the station is beside water.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/tile-entities-power-recipe-queue)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 6 | 10 |  |

![Workstation recipe queue and craft timer](../../svg/gameplay/tile-entities-power-recipe-queue.svg)

```mermaid
stateDiagram-v2
    state "Idle" as s0
    state "Queued" as s1
    state "Burning" as s2
    state "Item done" as s3
    state "Advance queue" as s4
    state "Paused" as s5
    [*] --> s0
    s0 --> s1: recipe-added
    s1 --> s2: fuel-ready
    s2 --> s2: tick
    s2 --> s3: timer-elapsed
    s3 --> s2: more-items
    s3 --> s4: multiplier-zero
    s4 --> s2: queue-next
    s4 --> s0: queue-empty
    s2 --> s5: fuel-out-or-water
    s5 --> s2: fuel-restored
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | No recipe is burning; the queue may be empty or waiting for the fuel gate. |  |
| Queued |  | normal | A recipe is in the queue with Multiplier and CraftingTimeLeft set, waiting for the fuel gate. |  |
| Burning |  | normal | The active queue slot is crafting and CraftingTimeLeft counts down by timePassed. |  |
| Item done |  | normal | One item finished; it is added to output, AddCraftComplete fires and Multiplier determines the next state. |  |
| Advance queue |  | normal | Multiplier reached zero and cycleRecipeQueue decides whether a next recipe starts or the station idles. |  |
| Paused |  | normal | Crafting is paused because fuel is exhausted or the workstation is beside water. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | recipe-added |  | Queued | A recipe is added to the queue with its Multiplier and CraftingTimeLeft set to OneItemCraftTime. |  |  | [`docs/gameplay/tile-entities-power.md:929`](../../../docs/gameplay/tile-entities-power.md#L929) |
| 1 | Queued | fuel-ready |  | Burning | The queue starts when the fuel module is off or isBurning is already true. |  |  | [`docs/gameplay/tile-entities-power.md:930`](../../../docs/gameplay/tile-entities-power.md#L930) |
| 2 | Burning | tick |  | Burning | HandleRecipeQueue decrements CraftingTimeLeft by timePassed while the craft is active. |  | `TileEntityWorkstation::HandleRecipeQueue` | [`docs/gameplay/tile-entities-power.md:931`](../../../docs/gameplay/tile-entities-power.md#L931) |
| 3 | Burning | timer-elapsed |  | Item done | CraftingTimeLeft reaches zero or below and one item is ready to deliver. |  |  | [`docs/gameplay/tile-entities-power.md:932`](../../../docs/gameplay/tile-entities-power.md#L932) |
| 4 | Item done | more-items |  | Burning | The output stack is added, AddCraftComplete fires, Multiplier decrements and the timer resets for the next item. | `multiplier = multiplier - 1` | `TileEntityWorkstation::AddCraftComplete` | [`docs/gameplay/tile-entities-power.md:933`](../../../docs/gameplay/tile-entities-power.md#L933) |
| 5 | Item done | multiplier-zero |  | Advance queue | Multiplier reaches zero and the queue must advance. |  |  | [`docs/gameplay/tile-entities-power.md:934`](../../../docs/gameplay/tile-entities-power.md#L934) |
| 6 | Advance queue | queue-next |  | Burning | cycleRecipeQueue shifts the queue down and marks the next recipe as crafting when it has a multiplier and recipe. |  | `TileEntityWorkstation::cycleRecipeQueue` | [`docs/gameplay/tile-entities-power.md:935`](../../../docs/gameplay/tile-entities-power.md#L935) |
| 7 | Advance queue | queue-empty |  | Idle | cycleRecipeQueue finds the queue empty and the workstation returns to idle. |  | `TileEntityWorkstation::cycleRecipeQueue` | [`docs/gameplay/tile-entities-power.md:936`](../../../docs/gameplay/tile-entities-power.md#L936) |
| 8 | Burning | fuel-out-or-water |  | Paused | Fuel is exhausted or the workstation is beside water and crafting pauses. |  |  | [`docs/gameplay/tile-entities-power.md:937`](../../../docs/gameplay/tile-entities-power.md#L937) |
| 9 | Paused | fuel-restored |  | Burning | Fuel is replenished and the burning craft resumes. |  |  | [`docs/gameplay/tile-entities-power.md:938`](../../../docs/gameplay/tile-entities-power.md#L938) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `recipe-added` | Recipe added to queue | A recipe enters the queue with its Multiplier and CraftingTimeLeft set to OneItemCraftTime. |
| `fuel-ready` | Fuel gate satisfied | The fuel module is off or isBurning is already true, so the queued recipe can start burning. |
| `tick` | HandleRecipeQueue tick | HandleRecipeQueue runs for the active slot while not accessed by a user. |
| `timer-elapsed` | CraftingTimeLeft reaches zero | CraftingTimeLeft becomes zero or below and one item is ready to deliver. |
| `more-items` | Multiplier still above zero | The finished item is delivered and Multiplier is still above zero, so the timer resets for another item. |
| `multiplier-zero` | Multiplier reaches zero | The queued recipe count is exhausted and the queue must advance. |
| `queue-next` | Next recipe present | cycleRecipeQueue shifts the queue down and starts the next recipe that has a multiplier and recipe. |
| `queue-empty` | Queue is empty | cycleRecipeQueue finds no next recipe and the workstation returns to idle. |
| `fuel-out-or-water` | Fuel exhausted or beside water | Fuel runs out or the workstation is beside water and the burning craft pauses. |
| `fuel-restored` | Fuel replenished | Fuel is restored and the paused craft resumes burning. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `multiplier` | internal | int | 0 |  | Queued craft count for the active recipe; AddCraftComplete decrements it and zero triggers cycleRecipeQueue. |
| `craftingTimeLeft` | internal | int | 0 |  | Remaining craft time for one item; it starts at OneItemCraftTime, counts down by timePassed and resets per output. |
| `isBurning` | internal | bool | 0 |  | Fuel burn flag; with the fuel module off it satisfies the queue start gate and keeps the craft burning. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `TileEntityWorkstation::HandleRecipeQueue` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `TileEntityWorkstation::cycleRecipeQueue` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `TileEntityWorkstation::AddCraftComplete` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The diagram start gate matches get_IsCrafting: hasRecipeInQueue() && (isModuleUsed[3] ? isBurning : true), so a workstation without the fuel module crafts regardless of fuel.

## Notes

- HandleRecipeQueue is a no-op while bUserAccessing; the active slot is the last non-empty queue entry.
- CheckForCraftComplete delivers finished crafts, cosmetic unlocks and XP to the owner when the workstation UI next opens.
