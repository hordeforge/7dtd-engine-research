# Power trigger delay, duration and cooldown

Generated from [`data/gameplay/tile-entities-power-trigger-lifecycle.json`](../../data/gameplay/tile-entities-power-trigger-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A PowerTrigger driven by PowerManager.CachedUpdateCall records lastPowerTime when motion, a pressure plate or a tripwire triggers it, waits out delayStartTime, holds power for powerTime while parentTriggered is active, disconnects children in cooldown, and permanently disables if the trigger is single-use.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/tile-entities-power-trigger-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 6 |  |

![Power trigger delay, duration and cooldown](../../svg/gameplay/tile-entities-power-trigger-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Idle" as s0
    state "Armed" as s1
    state "Active" as s2
    state "Cooldown" as s3
    state "Single-use disabled" as s4
    [*] --> s0
    s0 --> s1: triggered
    s1 --> s2: delay-elapsed
    s2 --> s2: still-triggered
    s2 --> s3: power-time-elapsed
    s3 --> s0
    s2 --> s4: single-use-consumed
    s4 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The trigger is inactive and gates power off to its subtree. |  |
| Armed |  | normal | The trigger recorded lastPowerTime and is waiting out delayStartTime before activating. |  |
| Active |  | normal | isActive is true, the duration timer runs and the source power can reach downstream traps. |  |
| Cooldown |  | normal | The active duration ended; isActive clears and child power is disconnected. |  |
| Single-use disabled |  | final | A consumed single-use trigger is disabled and does not return to idle. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | triggered |  | Armed | A motion, plate or wire trigger records lastPowerTime and starts the delay timer. |  | `PowerTrigger::CachedUpdateCall` | [`docs/gameplay/tile-entities-power.md:1339`](../../../docs/gameplay/tile-entities-power.md#L1339) |
| 1 | Armed | delay-elapsed |  | Active | Time.time minus lastPowerTime reaches delayStartTime, isActive becomes true and SetupDurationTime starts the duration. | `isActive = 1` | `PowerTrigger::SetupDurationTime` | [`docs/gameplay/tile-entities-power.md:1340`](../../../docs/gameplay/tile-entities-power.md#L1340) |
| 2 | Active | still-triggered |  | Active | A still-triggered parentTriggered signal holds the trigger active. |  |  | [`docs/gameplay/tile-entities-power.md:1341`](../../../docs/gameplay/tile-entities-power.md#L1341) |
| 3 | Active | power-time-elapsed |  | Cooldown | The duration elapses with no hold and the trigger enters cooldown. |  |  | [`docs/gameplay/tile-entities-power.md:1342`](../../../docs/gameplay/tile-entities-power.md#L1342) |
| 4 | Cooldown | automatic |  | Idle | isActive clears, HandleDisconnectChildren cuts downstream power and the trigger returns to idle. | `isActive = 0` | `PowerTrigger::HandleDisconnectChildren` | [`docs/gameplay/tile-entities-power.md:1343`](../../../docs/gameplay/tile-entities-power.md#L1343) |
| 5 | Active | single-use-consumed |  | Single-use disabled | A single-use trigger is consumed and disables itself permanently. |  |  | [`docs/gameplay/tile-entities-power.md:1344`](../../../docs/gameplay/tile-entities-power.md#L1344) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `triggered` | Trigger input fires | A motion sensor, pressure plate or tripwire input reports a trigger to the PowerTrigger. |
| `delay-elapsed` | Arm delay elapsed | Time.time minus lastPowerTime reaches delayStartTime and the trigger becomes active. |
| `still-triggered` | Still triggered | A parentTriggered hold keeps the trigger active across its powerTime. |
| `power-time-elapsed` | Power time elapsed | The active duration ends with no parent hold and the trigger enters cooldown. |
| `single-use-consumed` | Single use consumed | A single-use trigger fires once and disables itself permanently. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `isActive` | internal | bool | 0 |  | True while the trigger is inside its active duration and passing power downstream. |
| `triggerType` | input | int | 0 | 0 = Switch, 1 = PressurePlate, 2 = TimerRelay, 3 = Motion, 4 = TripWire | PowerTrigger.TriggerType value that selects the sensing model: switch, pressure plate, timer relay, motion or tripwire. |
| `lastPowerTime` | internal | int | 0 |  | Timestamp recorded when the trigger fires; the delay check compares Time.time minus lastPowerTime to delayStartTime. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `PowerTrigger::CachedUpdateCall` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `PowerTrigger::HandlePowerUpdate` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `PowerTrigger::SetupDurationTime` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `PowerTrigger::HandleDisconnectChildren` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |

## Notes

- TriggerType values map 0 Switch, 1 PressurePlate, 2 TimerRelay, 3 Motion and 4 TripWire; only types 1 and 3 to 4 use the trigger edge-detect band in CachedUpdateCall.
- The SingleUseDisable edge to the diagram end state is modeled as the final state; the doc gives no further transition from it.
