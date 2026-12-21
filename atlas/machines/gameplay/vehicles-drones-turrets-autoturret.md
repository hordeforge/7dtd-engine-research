# AutoTurret sleep, awake and overheated machine

Generated from [`data/gameplay/vehicles-drones-turrets-autoturret.json`](../../data/gameplay/vehicles-drones-turrets-autoturret.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

AutoTurretFireController.Update runs a TurretState machine: it sleeps with no target, wakes when findTarget acquires an enemy and tracks and fires while aligned and cool, overheats under sustained fire until cooldown vents heat and returns it to sleep, and returns home on power off.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/vehicles-drones-turrets-autoturret)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 3 | 6 |  |

![AutoTurret sleep, awake and overheated machine](../../svg/gameplay/vehicles-drones-turrets-autoturret.svg)

```mermaid
stateDiagram-v2
    state "Asleep" as s0
    state "Awake" as s1
    state "Overheated" as s2
    [*] --> s0
    s0 --> s1: target-acquired
    s1 --> s1: track-and-fire
    s1 --> s2: heat-cap
    s2 --> s0: cooldown-elapsed
    s1 --> s0: target-lost
    s0 --> s0: powered-off
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Asleep |  | initial | The turret is powered with no target and does not track or fire. |  |
| Awake |  | normal | The turret tracks its target and fires when aligned and cool. |  |
| Overheated |  | normal | Sustained fire reached the heat cap and the turret vents heat before sleeping. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Asleep | target-acquired |  | Awake | findTarget acquires an enemy in range and wakes the turret. |  | `AutoTurretFireController::findTarget` | [`docs/gameplay/vehicles-drones-turrets.md:1331`](../../../docs/gameplay/vehicles-drones-turrets.md#L1331) |
| 1 | Awake | track-and-fire |  | Awake | trackTarget aims at the enemy and Fire shoots while the turret is aligned and cool. |  | `AutoTurretFireController::trackTarget` `AutoTurretFireController::Fire` | [`docs/gameplay/vehicles-drones-turrets.md:1332`](../../../docs/gameplay/vehicles-drones-turrets.md#L1332) |
| 2 | Awake | heat-cap |  | Overheated | Sustained fire drives the turret to its heat cap and Overheated begins. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:1333`](../../../docs/gameplay/vehicles-drones-turrets.md#L1333) |
| 3 | Overheated | cooldown-elapsed |  | Asleep | The cooldown elapses, heat vents and the turret returns to Asleep. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:1334`](../../../docs/gameplay/vehicles-drones-turrets.md#L1334) |
| 4 | Awake | target-lost |  | Asleep | The target is lost or out of range and the turret sleeps again. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:1335`](../../../docs/gameplay/vehicles-drones-turrets.md#L1335) |
| 5 | Asleep | powered-off |  | Asleep | Power off runs OnPoweredOff and returns the turret home while it stays asleep. |  | `AutoTurretFireController::OnPoweredOff` | [`docs/gameplay/vehicles-drones-turrets.md:1336`](../../../docs/gameplay/vehicles-drones-turrets.md#L1336) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `target-acquired` | findTarget acquires an enemy | findTarget finds an enemy in range and wakes the turret from Asleep. |
| `track-and-fire` | Track and fire tick | trackTarget aims at the target and Fire shoots while the turret is aligned and cool. |
| `heat-cap` | Heat cap reached | Sustained fire drives the turret to its heat cap and it enters Overheated. |
| `cooldown-elapsed` | Overheat cooldown elapsed | The overheat cooldown elapses, heat vents and the turret returns to Asleep. |
| `target-lost` | Target lost or out of range | The target is lost or moves out of range and the turret sleeps again. |
| `powered-off` | Turret powered off | The turret loses power and OnPoweredOff returns it home. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `turretState` | internal | int | 0 |  | Current AutoTurret TurretState value: Asleep, Awake or Overheated. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `AutoTurretFireController::Update` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `AutoTurretFireController::findTarget` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `AutoTurretFireController::trackTarget` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `AutoTurretFireController::Fire` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `AutoTurretFireController::OnPoweredOff` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |

## Notes

- Update skips the state machine while a player accesses the turret UI through UserAccessingId.
- Fire is server-gated by ConnectionManager.IsServer and runs only when the tile entity is locked (placed and powered); client aim follows synced state.
