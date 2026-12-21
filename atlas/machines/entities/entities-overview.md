# Entities slice dispatcher

Generated from [`data/entities/entities-overview.json`](../../data/entities/entities-overview.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md)

Slice dispatcher for entities: routes from idle into each entities state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/entities-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 10 | 18 |  |

![Entities slice dispatcher](../../svg/entities/entities-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "Net interest package selection" as s1
    state "Path request lifecycle" as s2
    state "OnUpdateEntity then OnUpdateLive AI gate" as s3
    state "Survival over-time loop" as s4
    state "The drone state machine" as s5
    state "Smell and attraction" as s6
    state "Stealth and detection" as s7
    state "Cross-package selection in chooseAction" as s8
    state "updateAction and the ActionData flags" as s9
    [*] --> s0
    s0 --> s1: to-closed-gaps-net-interest
    s1 --> s0: done
    s0 --> s2: to-entity-ai-path-request
    s2 --> s0: done
    s0 --> s3: to-entity-ai-update-chain
    s3 --> s0: done
    s0 --> s4: to-entity-stats-survival-loop
    s4 --> s0: done
    s0 --> s5: to-raycast-pathing-drone-state
    s5 --> s0: done
    s0 --> s6: to-stealth-smell-smell-attraction
    s6 --> s0: done
    s0 --> s7: to-stealth-smell-stealth-detection
    s7 --> s0: done
    s0 --> s8: to-uai-choose-action
    s8 --> s0: done
    s0 --> s9: to-uai-task-lifecycle
    s9 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| Net interest package selection |  | normal | NetEntityDistributionEntry.updatePlayerList selects one replication package per tracked entity from encoded position and motion deltas, branching from delta evaluation to teleport, absolute pos/rot, relative movement,. | [Net interest package selection](closed-gaps-net-interest.md) |
| Path request lifecycle |  | normal | An entity path request moves from NoPath through the ASPPathFinderThread queue to a computed path, or fails, then PathNavigate installs it and pathFollow advances the entity until arrival or noPath. | [Path request lifecycle](entity-ai-path-request.md) |
| OnUpdateEntity then OnUpdateLive AI gate |  | normal | EntityAlive.OnUpdateLive applies the AI gates before updateTasks; passing gates enters the LOD decision subgraph, where distance picks FullAI, MidAI, or FarAI and path follow runs every update. | [OnUpdateEntity then OnUpdateLive AI gate](entity-ai-update-chain.md) |
| Survival over-time loop |  | normal | PlayerEntityStats tick methods drain food and water over time, move through starving and health damage, and recover through eating, drinking, and well-fed health regeneration until death. | [Survival over-time loop](entity-stats-survival-loop.md) |
| The drone state machine |  | normal | EntityDrone.SetState drives the junk drone through Idle, Follow, Sentry, Heal, Attack, Teleport, NoClip, and Shutdown on the updateState cadence, with Idle as the hub for orders and interrupts. | [The drone state machine](raycast-pathing-drone-state.md) |
| Smell and attraction |  | normal | PlayerStealth.SmellTickServer grows a smell radius from carried items, bleeding, eating, and wetness, eases it toward a target, attracts nearby zombies, and fades the scent away when dropped or sheltered. | [Smell and attraction](stealth-smell-smell-attraction.md) |
| Stealth and detection |  | normal | PlayerStealth.TickServer turns light level and decaying noise events into a stealth value, moving the player from Hidden through Noticeable and Detected to Alert as sleeper and zombie sensing reacts. | [Stealth and detection](stealth-smell-stealth-detection.md) |
| Cross-package selection in chooseAction |  | normal | UAIBase.Update gates action choice behind the 0.2 second updateTimer, gathers entity and waypoint candidates, scores every package and action, then keeps or switches the running action before driving the current task. | [Cross-package selection in chooseAction](uai-choose-action.md) |
| updateAction and the ActionData flags |  | normal | UAIBase.updateAction drives an action task list through Init, Start, per-pulse Update, Stop, and Reset, advancing TaskIndex one task per finished step until the last task clears Action or chooseAction preempts it. | [updateAction and the ActionData flags](uai-task-lifecycle.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-closed-gaps-net-interest |  | Net interest package selection | Route from idle into the closed-gaps-net-interest machine. |  |  | [`docs/entities/closed-gaps.md:92`](../../../docs/entities/closed-gaps.md#L92) |
| 1 | Net interest package selection | done |  | Idle | The closed-gaps-net-interest machine completes and returns control to idle. |  |  | [`docs/entities/closed-gaps.md:92`](../../../docs/entities/closed-gaps.md#L92) |
| 2 | Idle | to-entity-ai-path-request |  | Path request lifecycle | Route from idle into the entity-ai-path-request machine. |  |  | [`docs/entities/entity-ai.md:47`](../../../docs/entities/entity-ai.md#L47) |
| 3 | Path request lifecycle | done |  | Idle | The entity-ai-path-request machine completes and returns control to idle. |  |  | [`docs/entities/entity-ai.md:47`](../../../docs/entities/entity-ai.md#L47) |
| 4 | Idle | to-entity-ai-update-chain |  | OnUpdateEntity then OnUpdateLive AI gate | Route from idle into the entity-ai-update-chain machine. |  |  | [`docs/entities/entity-ai.md:263`](../../../docs/entities/entity-ai.md#L263) |
| 5 | OnUpdateEntity then OnUpdateLive AI gate | done |  | Idle | The entity-ai-update-chain machine completes and returns control to idle. |  |  | [`docs/entities/entity-ai.md:263`](../../../docs/entities/entity-ai.md#L263) |
| 6 | Idle | to-entity-stats-survival-loop |  | Survival over-time loop | Route from idle into the entity-stats-survival-loop machine. |  |  | [`docs/entities/entity-stats.md:123`](../../../docs/entities/entity-stats.md#L123) |
| 7 | Survival over-time loop | done |  | Idle | The entity-stats-survival-loop machine completes and returns control to idle. |  |  | [`docs/entities/entity-stats.md:123`](../../../docs/entities/entity-stats.md#L123) |
| 8 | Idle | to-raycast-pathing-drone-state |  | The drone state machine | Route from idle into the raycast-pathing-drone-state machine. |  |  | [`docs/entities/raycast-pathing.md:484`](../../../docs/entities/raycast-pathing.md#L484) |
| 9 | The drone state machine | done |  | Idle | The raycast-pathing-drone-state machine completes and returns control to idle. |  |  | [`docs/entities/raycast-pathing.md:484`](../../../docs/entities/raycast-pathing.md#L484) |
| 10 | Idle | to-stealth-smell-smell-attraction |  | Smell and attraction | Route from idle into the stealth-smell-smell-attraction machine. |  |  | [`docs/entities/stealth-smell.md:146`](../../../docs/entities/stealth-smell.md#L146) |
| 11 | Smell and attraction | done |  | Idle | The stealth-smell-smell-attraction machine completes and returns control to idle. |  |  | [`docs/entities/stealth-smell.md:146`](../../../docs/entities/stealth-smell.md#L146) |
| 12 | Idle | to-stealth-smell-stealth-detection |  | Stealth and detection | Route from idle into the stealth-smell-stealth-detection machine. |  |  | [`docs/entities/stealth-smell.md:53`](../../../docs/entities/stealth-smell.md#L53) |
| 13 | Stealth and detection | done |  | Idle | The stealth-smell-stealth-detection machine completes and returns control to idle. |  |  | [`docs/entities/stealth-smell.md:53`](../../../docs/entities/stealth-smell.md#L53) |
| 14 | Idle | to-uai-choose-action |  | Cross-package selection in chooseAction | Route from idle into the uai-choose-action machine. |  |  | [`docs/entities/uai.md:168`](../../../docs/entities/uai.md#L168) |
| 15 | Cross-package selection in chooseAction | done |  | Idle | The uai-choose-action machine completes and returns control to idle. |  |  | [`docs/entities/uai.md:168`](../../../docs/entities/uai.md#L168) |
| 16 | Idle | to-uai-task-lifecycle |  | updateAction and the ActionData flags | Route from idle into the uai-task-lifecycle machine. |  |  | [`docs/entities/uai.md:235`](../../../docs/entities/uai.md#L235) |
| 17 | updateAction and the ActionData flags | done |  | Idle | The uai-task-lifecycle machine completes and returns control to idle. |  |  | [`docs/entities/uai.md:235`](../../../docs/entities/uai.md#L235) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-closed-gaps-net-interest` | Start Net interest package selection | The dispatcher routes into the closed-gaps-net-interest state machine. |
| `to-entity-ai-path-request` | Start Path request lifecycle | The dispatcher routes into the entity-ai-path-request state machine. |
| `to-entity-ai-update-chain` | Start OnUpdateEntity then OnUpdateLive AI gate | The dispatcher routes into the entity-ai-update-chain state machine. |
| `to-entity-stats-survival-loop` | Start Survival over-time loop | The dispatcher routes into the entity-stats-survival-loop state machine. |
| `to-raycast-pathing-drone-state` | Start The drone state machine | The dispatcher routes into the raycast-pathing-drone-state state machine. |
| `to-stealth-smell-smell-attraction` | Start Smell and attraction | The dispatcher routes into the stealth-smell-smell-attraction state machine. |
| `to-stealth-smell-stealth-detection` | Start Stealth and detection | The dispatcher routes into the stealth-smell-stealth-detection state machine. |
| `to-uai-choose-action` | Start Cross-package selection in chooseAction | The dispatcher routes into the uai-choose-action state machine. |
| `to-uai-task-lifecycle` | Start updateAction and the ActionData flags | The dispatcher routes into the uai-task-lifecycle state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `NetEntityDistributionEntry::updatePlayerList` | source | [`docs/entities/closed-gaps.md`](../../../docs/entities/closed-gaps.md) |

## Sub-machines

- [Cross-package selection in chooseAction](uai-choose-action.md) · UAIBase.Update gates action choice behind the 0.2 second updateTimer, gathers entity and waypoint candidates, scores every package and action, then keeps or switches the running action before driving the current task.
- [Net interest package selection](closed-gaps-net-interest.md) · NetEntityDistributionEntry.updatePlayerList selects one replication package per tracked entity from encoded position and motion deltas, branching from delta evaluation to teleport, absolute pos/rot, relative movement, or velocity.
- [OnUpdateEntity then OnUpdateLive AI gate](entity-ai-update-chain.md) · EntityAlive.OnUpdateLive applies the AI gates before updateTasks; passing gates enters the LOD decision subgraph, where distance picks FullAI, MidAI, or FarAI and path follow runs every update.
- [Path request lifecycle](entity-ai-path-request.md) · An entity path request moves from NoPath through the ASPPathFinderThread queue to a computed path, or fails, then PathNavigate installs it and pathFollow advances the entity until arrival or noPath.
- [Smell and attraction](stealth-smell-smell-attraction.md) · PlayerStealth.SmellTickServer grows a smell radius from carried items, bleeding, eating, and wetness, eases it toward a target, attracts nearby zombies, and fades the scent away when dropped or sheltered.
- [Stealth and detection](stealth-smell-stealth-detection.md) · PlayerStealth.TickServer turns light level and decaying noise events into a stealth value, moving the player from Hidden through Noticeable and Detected to Alert as sleeper and zombie sensing reacts.
- [Survival over-time loop](entity-stats-survival-loop.md) · PlayerEntityStats tick methods drain food and water over time, move through starving and health damage, and recover through eating, drinking, and well-fed health regeneration until death.
- [The drone state machine](raycast-pathing-drone-state.md) · EntityDrone.SetState drives the junk drone through Idle, Follow, Sentry, Heal, Attack, Teleport, NoClip, and Shutdown on the updateState cadence, with Idle as the hub for orders and interrupts.
- [updateAction and the ActionData flags](uai-task-lifecycle.md) · UAIBase.updateAction drives an action task list through Init, Start, per-pulse Update, Stop, and Reset, advancing TaskIndex one task per finished step until the last task clears Action or chooseAction preempts it.
