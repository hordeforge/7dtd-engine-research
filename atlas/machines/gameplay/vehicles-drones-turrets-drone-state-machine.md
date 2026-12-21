# Drone follow, sentry, attack and heal state machine

Generated from [`data/gameplay/vehicles-drones-turrets-drone-state-machine.json`](../../data/gameplay/vehicles-drones-turrets-drone-state-machine.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

EntityDrone.updateState dispatches on a staged State value among Idle, Follow, Sentry, Heal and Attack based on owner distance, sensor enemies, ally medical need and player orders, and moves to Shutdown when unowned or powered off before performShutdown ends it.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/vehicles-drones-turrets-drone-state-machine)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 7 | 16 | `state` |

![Drone follow, sentry, attack and heal state machine](../../svg/gameplay/vehicles-drones-turrets-drone-state-machine.svg)

```mermaid
stateDiagram-v2
    state "Idle" as s0
    state "Follow" as s1
    state "Attack" as s2
    state "Heal" as s3
    state "Sentry" as s4
    state "Shutdown" as s5
    state "Stopped" as s6
    [*] --> s0
    s0 --> s1: follow-needed
    s0 --> s2: enemy-detected
    s1 --> s0: in-range-no-enemy
    s1 --> s2: enemy-acquired
    s2 --> s1: target-lost
    s0 --> s3: ally-needs-medical
    s1 --> s3: ally-needs-medical
    s3 --> s1: heal-done
    s0 --> s4: order-stay
    s1 --> s4: order-stay
    s4 --> s1: order-follow
    s4 --> s4: pushed-away
    s1 --> s1: owner-teleports
    s0 --> s5: shutdown-requested
    s4 --> s5: shutdown-requested
    s5 --> s6
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The drone hovers near its owner, watches for enemies and checks distance, healing and orders. |  |
| Follow |  | normal | The drone steers toward an owner group slot using flood-fill or raycast pathing. |  |
| Attack |  | normal | The drone engages currentTarget with its installed weapon. |  |
| Heal |  | normal | The drone aims a heal beam at an allied target; the server performs the heal. |  |
| Sentry |  | normal | The drone holds SentryPos and returns when pushed more than five meters. |  |
| Shutdown |  | normal | The drone is powered down or picked up; State 5 has no tick handler. |  |
| Stopped |  | final | performShutdown finished and the drone has left the state machine. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | follow-needed |  | Follow | Owner is beyond FollowDistance plus two or an enemy is in range, so idleState requests Follow. |  | `EntityDrone::idleState` | [`docs/gameplay/vehicles-drones-turrets.md:700`](../../../docs/gameplay/vehicles-drones-turrets.md#L700) |
| 1 | Idle | enemy-detected |  | Attack | Drone sensors report an enemy in range and idleState moves to Attack. |  | `EntityDrone::idleState` | [`docs/gameplay/vehicles-drones-turrets.md:701`](../../../docs/gameplay/vehicles-drones-turrets.md#L701) |
| 2 | Follow | in-range-no-enemy |  | Idle | Within follow distance and with no enemy, followState returns the drone to Idle. |  | `EntityDrone::followState` | [`docs/gameplay/vehicles-drones-turrets.md:702`](../../../docs/gameplay/vehicles-drones-turrets.md#L702) |
| 3 | Follow | enemy-acquired |  | Attack | CanAttack confirms an acquired enemy and Follow moves to Attack. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:703`](../../../docs/gameplay/vehicles-drones-turrets.md#L703) |
| 4 | Attack | target-lost |  | Follow | The target is dead or lost and exitAttackState returns the drone to Follow. |  | `EntityDrone::exitAttackState` | [`docs/gameplay/vehicles-drones-turrets.md:704`](../../../docs/gameplay/vehicles-drones-turrets.md#L704) |
| 5 | Idle | ally-needs-medical |  | Heal | Heal mode is on and an ally needs medical attention. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:705`](../../../docs/gameplay/vehicles-drones-turrets.md#L705) |
| 6 | Follow | ally-needs-medical |  | Heal | While following, an ally needs medical attention and Heal begins. |  | `EntityDrone::healState` | [`docs/gameplay/vehicles-drones-turrets.md:706`](../../../docs/gameplay/vehicles-drones-turrets.md#L706) |
| 7 | Heal | heal-done |  | Follow | onHealDone fires when the heal beam finishes and the drone returns to Follow. |  | `EntityDrone::healState` | [`docs/gameplay/vehicles-drones-turrets.md:707`](../../../docs/gameplay/vehicles-drones-turrets.md#L707) |
| 8 | Idle | order-stay |  | Sentry | The player orders Stay and SentryMode records SentryPos and the owner position. |  | `EntityDrone::sentryState` | [`docs/gameplay/vehicles-drones-turrets.md:708`](../../../docs/gameplay/vehicles-drones-turrets.md#L708) |
| 9 | Follow | order-stay |  | Sentry | The player orders Stay while following and the drone takes up Sentry. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:709`](../../../docs/gameplay/vehicles-drones-turrets.md#L709) |
| 10 | Sentry | order-follow |  | Follow | The player orders Follow and FollowMode returns the drone to Follow. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:710`](../../../docs/gameplay/vehicles-drones-turrets.md#L710) |
| 11 | Sentry | pushed-away |  | Sentry | The drone is pushed more than five meters and DoMoveIntoFollowPos returns it to SentryPos. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:711`](../../../docs/gameplay/vehicles-drones-turrets.md#L711) |
| 12 | Follow | owner-teleports |  | Follow | The owner teleports and TeleportIfFollowing repositions the follower. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:712`](../../../docs/gameplay/vehicles-drones-turrets.md#L712) |
| 13 | Idle | shutdown-requested |  | Shutdown | No owner or powered off sends the drone toward Shutdown. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:713`](../../../docs/gameplay/vehicles-drones-turrets.md#L713) |
| 14 | Sentry | shutdown-requested |  | Shutdown | No owner or powered off while in Sentry sends the drone toward Shutdown. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:714`](../../../docs/gameplay/vehicles-drones-turrets.md#L714) |
| 15 | Shutdown | automatic |  | Stopped | performShutdown completes the shutdown; the Shutdown state itself has no tick handler. |  | `EntityDrone::performShutdown` | [`docs/gameplay/vehicles-drones-turrets.md:715`](../../../docs/gameplay/vehicles-drones-turrets.md#L715) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `follow-needed` | Owner far or enemy near | The owner is beyond FollowDistance plus two or an enemy is in range, so Idle requests Follow. |
| `enemy-detected` | Sensors report enemy | Drone sensors report an enemy in range and Idle requests Attack. |
| `in-range-no-enemy` | Within follow distance | The drone is within follow distance and no enemy is present. |
| `enemy-acquired` | Enemy acquired | CanAttack confirms an acquired enemy while following. |
| `target-lost` | Target dead or lost | The attack target dies or is lost and exitAttackState returns the drone to Follow. |
| `ally-needs-medical` | Ally needs medical help | Heal mode is on and an allied target needs medical attention. |
| `heal-done` | Heal completed | onHealDone fires when the heal beam finishes and the drone returns to Follow. |
| `order-stay` | Player orders Stay | The player switches to SentryMode and the drone takes a Sentry position. |
| `order-follow` | Player orders Follow | The player switches to FollowMode and the drone leaves Sentry for Follow. |
| `pushed-away` | Pushed more than 5 m | The Sentry drone is pushed more than 5 m and DoMoveIntoFollowPos returns it to SentryPos. |
| `owner-teleports` | Owner teleports | The owner teleports while followed and TeleportIfFollowing repositions the drone. |
| `shutdown-requested` | No owner or powered off | The drone has no owner or is powered off and requests Shutdown. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `state` | internal | int | 0 | 0 = Idle, 1 = Sentry, 2 = Follow, 3 = Heal, 4 = Attack, 5 = Shutdown | Current EntityDrone.State value dispatched by updateState each 0.05 step. |
| `transitionState` | internal | int | 8 |  | Pending transition request; sentinel 8 means none and updateTransitionState commits the staged value first each OnUpdateEntity. |
| `orders` | input | int | 0 | 0 = Follow, 1 = Sentry | Player-facing order mode toggled by ToggleOrderState: Follow or Sentry. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityDrone::updateState` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityDrone::idleState` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityDrone::followState` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityDrone::attackState` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityDrone::healState` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityDrone::sentryState` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityDrone::updateTransitionState` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityDrone::performShutdown` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityDrone::exitAttackState` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The State table maps Idle 0, Sentry 1, Follow 2, Heal 3, Attack 4 and Shutdown 5.

## Notes

- Transitions are staged: a request writes transitionState and updateTransitionState commits it first each OnUpdateEntity, refreshing weapon cooldowns when entering Heal or Attack and setting isShutdownPending for Shutdown.
- Mode changes replicate with SendSyncData and NetPackageDroneDataSync; Follow and return use the drone's own flood-fill and raycast pathing.
