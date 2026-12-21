# Powered trap armed, firing and cooldown

Generated from [`data/gameplay/tile-entities-power-powered-trap.json`](../../data/gameplay/tile-entities-power-powered-trap.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A powered trap arms when HandlePowerReceived supplies the full RequiredPower, fires at targets in range and matching its mask, consumes ranged ammo per shot, recovers into cooldown and re-arms after the attack interval, stops on empty ammo until reloaded, and drops to unpowered when power is cut.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/tile-entities-power-powered-trap)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 8 |  |

![Powered trap armed, firing and cooldown](../../svg/gameplay/tile-entities-power-powered-trap.svg)

```mermaid
stateDiagram-v2
    state "Unpowered" as s0
    state "Armed" as s1
    state "Firing" as s2
    state "Cooldown" as s3
    state "Out of ammo" as s4
    [*] --> s0
    s0 --> s1: full-power
    s1 --> s2: target-in-range
    s2 --> s3
    s3 --> s1: interval-elapsed
    s2 --> s4: ammo-empty
    s4 --> s1: reloaded
    s1 --> s0: power-cut
    s2 --> s0: power-cut
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Unpowered |  | initial | The trap lacks full RequiredPower and cannot fire. |  |
| Armed |  | normal | The trap has full power and waits for a valid target in range. |  |
| Firing |  | normal | The trap fires a shot consuming ammo or sweeps its blade at a valid target. |  |
| Cooldown |  | normal | The trap recovered from a shot or swing and waits out the attack interval. |  |
| Out of ammo |  | normal | The ranged trap has no ammo left and stays out of ammo until reloaded. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Unpowered | full-power |  | Armed | HandlePowerReceived supplies the full RequiredPower and sets isPowered true. | `isPowered = 1` | `PowerItem::HandlePowerReceived` | [`docs/gameplay/tile-entities-power.md:1360`](../../../docs/gameplay/tile-entities-power.md#L1360) |
| 1 | Armed | target-in-range |  | Firing | A target enters range and matches the trap target mask. |  |  | [`docs/gameplay/tile-entities-power.md:1361`](../../../docs/gameplay/tile-entities-power.md#L1361) |
| 2 | Firing | automatic |  | Cooldown | A shot fires and DecrementAmmo consumes ranged ammo, or a blade swing finishes. |  | `TileEntityPoweredRangedTrap::DecrementAmmo` | [`docs/gameplay/tile-entities-power.md:1362`](../../../docs/gameplay/tile-entities-power.md#L1362) |
| 3 | Cooldown | interval-elapsed |  | Armed | The attack interval elapses while the trap stays powered. |  |  | [`docs/gameplay/tile-entities-power.md:1363`](../../../docs/gameplay/tile-entities-power.md#L1363) |
| 4 | Firing | ammo-empty |  | Out of ammo | A ranged trap has no ammo left after firing and stops firing. |  |  | [`docs/gameplay/tile-entities-power.md:1364`](../../../docs/gameplay/tile-entities-power.md#L1364) |
| 5 | Out of ammo | reloaded |  | Armed | Ammo is reloaded and the trap returns to armed. |  |  | [`docs/gameplay/tile-entities-power.md:1365`](../../../docs/gameplay/tile-entities-power.md#L1365) |
| 6 | Armed | power-cut |  | Unpowered | Trigger inactive or source off cuts power and isPowered clears. | `isPowered = 0` | `PowerTrigger::HandlePowerUpdate` | [`docs/gameplay/tile-entities-power.md:1366`](../../../docs/gameplay/tile-entities-power.md#L1366) |
| 7 | Firing | power-cut |  | Unpowered | Power is cut mid-fire and the trap returns to unpowered. | `isPowered = 0` |  | [`docs/gameplay/tile-entities-power.md:1367`](../../../docs/gameplay/tile-entities-power.md#L1367) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `full-power` | Full RequiredPower received | HandlePowerReceived gives the trap its full RequiredPower and sets isPowered true. |
| `target-in-range` | Target in range | A target is in range and matches the trap target mask. |
| `interval-elapsed` | Attack interval elapsed | The attack interval elapses while the trap remains powered. |
| `ammo-empty` | Ranged trap out of ammo | A ranged trap's ammo runs out after firing. |
| `reloaded` | Trap reloaded | Ammo is reloaded into the out-of-ammo trap. |
| `power-cut` | Power cut | The trigger becomes inactive or the source turns off, cutting power to the trap. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `isPowered` | internal | bool | 0 |  | True only when HandlePowerReceived supplies the full RequiredPower; partial power leaves the trap unpowered. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `PowerItem::HandlePowerReceived` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `PowerTrigger::HandlePowerUpdate` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `TileEntityPoweredRangedTrap::DecrementAmmo` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |

## Notes

- Victim filtering uses TargetSelf, TargetAllies, TargetStrangers and TargetZombies masks on the ranged trap.
- TileEntityPowered.read stores wireDataList, parent position, PowerItemType and isPlayerPlaced, and in network mode the live isPowered bit.
