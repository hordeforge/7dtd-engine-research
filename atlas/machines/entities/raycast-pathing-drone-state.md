# The drone state machine

Generated from [`data/entities/raycast-pathing-drone-state.json`](../../data/entities/raycast-pathing-drone-state.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

EntityDrone.SetState drives the junk drone through Idle, Follow, Sentry, Heal, Attack, Teleport, NoClip, and Shutdown on the updateState cadence, with Idle as the hub for orders and interrupts.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/raycast-pathing-drone-state)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 8 | 17 | `EntityDrone.state` |

![The drone state machine](../../svg/entities/raycast-pathing-drone-state.svg)

```mermaid
stateDiagram-v2
    state "Idle" as s0
    state "Sentry" as s1
    state "Follow" as s2
    state "Heal" as s3
    state "Attack" as s4
    state "Shutdown" as s5
    state "NoClip" as s6
    state "Teleport" as s7
    [*] --> s0
    s0 --> s2: follow-mode
    s0 --> s1: sentry-mode
    s2 --> s0: follow-arrived
    s1 --> s2: order-follow
    s2 --> s4: target-acquired
    s1 --> s4: target-acquired
    s4 --> s2: target-lost
    s0 --> s3: ally-needs-heal
    s3 --> s0: heal-finished
    s2 --> s7: travel-failed
    s7 --> s0: teleport-done
    s0 --> s6: reposition
    s6 --> s0: reposition-done
    s0 --> s5: shutdown
    s2 --> s5: shutdown
    s1 --> s5: shutdown
    s5 --> s0: power-on
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle | `0` | initial | Parked near the owner with an area scan on the areaScanTimer cadence. |  |
| Sentry | `1` | normal | Holding a guard post under SentryMode. |  |
| Follow | `2` | normal | Traveling to the owner's follow position under FollowMode. |  |
| Heal | `3` | normal | Running AllyHealMode HealAllies to heal an ally. |  |
| Attack | `4` | normal | Engaging a target under EAIDroneItemTask. |  |
| Shutdown | `5` | normal | Powered down through setShutdown; the diagram also shows a terminal exit to [*]. |  |
| NoClip | `6` | normal | Collision-free reposition mode. |  |
| Teleport | `7` | normal | Recovery hop in teleportState when travel fails. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | follow-mode |  | Follow | FollowMode runs when the owner moves out of seek range. |  |  | [`docs/entities/raycast-pathing.md:484`](../../../docs/entities/raycast-pathing.md#L484) |
| 1 | Idle | sentry-mode |  | Sentry | SentryMode runs when the player issues a stay order. |  |  | [`docs/entities/raycast-pathing.md:485`](../../../docs/entities/raycast-pathing.md#L485) |
| 2 | Follow | follow-arrived |  | Idle | followState returns the drone to Idle after arriving within range. |  |  | [`docs/entities/raycast-pathing.md:486`](../../../docs/entities/raycast-pathing.md#L486) |
| 3 | Sentry | order-follow |  | Follow | The order changes to Follow while the drone is holding a guard post. |  |  | [`docs/entities/raycast-pathing.md:487`](../../../docs/entities/raycast-pathing.md#L487) |
| 4 | Follow | target-acquired |  | Attack | EAIDroneItemTask acquires a target while following. |  |  | [`docs/entities/raycast-pathing.md:488`](../../../docs/entities/raycast-pathing.md#L488) |
| 5 | Sentry | target-acquired |  | Attack | EAIDroneItemTask acquires a target while on sentry. |  |  | [`docs/entities/raycast-pathing.md:489`](../../../docs/entities/raycast-pathing.md#L489) |
| 6 | Attack | target-lost |  | Follow | The target is lost or dead and Attack returns to Follow. |  |  | [`docs/entities/raycast-pathing.md:490`](../../../docs/entities/raycast-pathing.md#L490) |
| 7 | Idle | ally-needs-heal |  | Heal | AllyHealMode HealAllies runs when an ally needs healing. |  |  | [`docs/entities/raycast-pathing.md:491`](../../../docs/entities/raycast-pathing.md#L491) |
| 8 | Heal | heal-finished |  | Idle | Healing finishes and the drone returns to Idle. |  |  | [`docs/entities/raycast-pathing.md:492`](../../../docs/entities/raycast-pathing.md#L492) |
| 9 | Follow | travel-failed |  | Teleport | teleportState runs when the path is blocked or the owner is unreachable. |  |  | [`docs/entities/raycast-pathing.md:493`](../../../docs/entities/raycast-pathing.md#L493) |
| 10 | Teleport | teleport-done |  | Idle | teleportState completes the recovery hop and returns to Idle. |  |  | [`docs/entities/raycast-pathing.md:494`](../../../docs/entities/raycast-pathing.md#L494) |
| 11 | Idle | reposition |  | NoClip | The drone leaves Idle for a collision-free reposition. |  |  | [`docs/entities/raycast-pathing.md:495`](../../../docs/entities/raycast-pathing.md#L495) |
| 12 | NoClip | reposition-done |  | Idle | The collision-free reposition finishes and returns to Idle. |  |  | [`docs/entities/raycast-pathing.md:496`](../../../docs/entities/raycast-pathing.md#L496) |
| 13 | Idle | shutdown |  | Shutdown | setShutdown powers down or destroys the drone from Idle. |  |  | [`docs/entities/raycast-pathing.md:497`](../../../docs/entities/raycast-pathing.md#L497) |
| 14 | Follow | shutdown |  | Shutdown | setShutdown powers down the drone while following. |  |  | [`docs/entities/raycast-pathing.md:498`](../../../docs/entities/raycast-pathing.md#L498) |
| 15 | Sentry | shutdown |  | Shutdown | setShutdown powers down the drone while on sentry. |  |  | [`docs/entities/raycast-pathing.md:499`](../../../docs/entities/raycast-pathing.md#L499) |
| 16 | Shutdown | power-on |  | Idle | The drone is powered back on and returns to Idle. |  |  | [`docs/entities/raycast-pathing.md:500`](../../../docs/entities/raycast-pathing.md#L500) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `follow-mode` | FollowMode | The owner moves out of seek range and FollowMode selects Follow. |
| `sentry-mode` | SentryMode | The player issues a stay order and SentryMode selects Sentry. |
| `follow-arrived` | followState arrived | followState detects arrival within range and returns the drone to Idle. |
| `order-follow` | Order changed to Follow | The player order changes from stay to Follow while the drone is in Sentry. |
| `target-acquired` | EAIDroneItemTask acquires target | The drone attack task acquires a target and selects Attack. |
| `target-lost` | Target lost or dead | The attack target is lost or dead and Attack returns to Follow. |
| `ally-needs-heal` | Ally needs healing | AllyHealMode HealAllies runs because an ally needs healing. |
| `heal-finished` | Heal finished | The ally heal behavior finishes and the drone returns to Idle. |
| `travel-failed` | Path blocked or owner unreachable | teleportState runs when travel fails because the path is blocked or the owner is unreachable. |
| `teleport-done` | Teleport completes | teleportState completes the recovery hop and returns the drone to Idle. |
| `reposition` | Collision-free reposition | The drone leaves Idle for a collision-free reposition in NoClip. |
| `reposition-done` | Reposition done | The NoClip reposition finishes and the drone returns to Idle. |
| `shutdown` | setShutdown | setShutdown powers down or destroys the drone from Idle, Follow, or Sentry. |
| `power-on` | Powered back on | The drone is powered back on and Shutdown returns to Idle. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityDrone::SetState` | source | [`docs/entities/raycast-pathing.md`](../../../docs/entities/raycast-pathing.md) |
| `EntityDrone::updateState` | source | [`docs/entities/raycast-pathing.md`](../../../docs/entities/raycast-pathing.md) |
| `EntityDrone::FollowMode` | source | [`docs/entities/raycast-pathing.md`](../../../docs/entities/raycast-pathing.md) |
| `EntityDrone::SentryMode` | source | [`docs/entities/raycast-pathing.md`](../../../docs/entities/raycast-pathing.md) |
| `EntityDrone::followState` | source | [`docs/entities/raycast-pathing.md`](../../../docs/entities/raycast-pathing.md) |
| `EntityDrone::teleportState` | source | [`docs/entities/raycast-pathing.md`](../../../docs/entities/raycast-pathing.md) |
| `EntityDrone::setShutdown` | source | [`docs/entities/raycast-pathing.md`](../../../docs/entities/raycast-pathing.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- SetState is the single state mutator, and updateState runs on a 0.05 second cadence while advancing stateTime.

## Notes

- The diagram also draws Shutdown to [*], but Shutdown has a powered-back-on edge to Idle, so it is kept non-final here rather than as a terminal state.
- Edges are named for the method that performs SetState, not exhaustive guards; onInterruptState and updateTransitionState can return several states to Idle.
