# Power source on/off and distribution cycle

Generated from [`data/gameplay/tile-entities-power-source-on-off.json`](../../data/gameplay/tile-entities-power-source-on-off.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A power source turns on when switched, generates while CurrentPower is below MaxPower, offers min(MaxOutput, CurrentPower) to children and drains LastPowerUsed, and turns off either automatically when a generator runs out of fuel or directly when the player switches it off.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/tile-entities-power-source-on-off)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 7 |  |

![Power source on/off and distribution cycle](../../svg/gameplay/tile-entities-power-source-on-off.svg)

```mermaid
stateDiagram-v2
    state "Off" as s0
    state "On" as s1
    state "Generating" as s2
    state "Distributing" as s3
    state "Auto off" as s4
    [*] --> s0
    s0 --> s1: switch-on
    s1 --> s2: power-below-max
    s2 --> s3
    s3 --> s1
    s1 --> s4: should-auto-turn-off
    s4 --> s0
    s1 --> s0: switch-off
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Off |  | initial | The source is off; HandleSendPower returns early and no power is offered to children. |  |
| On |  | normal | The source is on and ready to generate or distribute during Update. |  |
| Generating |  | normal | TickPowerGeneration adds power while CurrentPower is below MaxPower and clamps at the maximum. |  |
| Distributing |  | normal | The source offers min(MaxOutput, CurrentPower) to its children and accumulates LastPowerUsed. |  |
| Auto off |  | normal | ShouldAutoTurnOff requested shutdown; the source zeroes power and clears IsOn. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Off | switch-on |  | On | Player switches the source on and sets IsOn true so HandleSendPower can run. | `isOn = 1` |  | [`docs/gameplay/tile-entities-power.md:460`](../../../docs/gameplay/tile-entities-power.md#L460) |
| 1 | On | power-below-max |  | Generating | When CurrentPower is below MaxPower the virtual TickPowerGeneration runs and clamps at the maximum. |  | `PowerGenerator::TickPowerGeneration` | [`docs/gameplay/tile-entities-power.md:461`](../../../docs/gameplay/tile-entities-power.md#L461) |
| 2 | Generating | automatic |  | Distributing | The source offers min(MaxOutput, CurrentPower) to each child through HandlePowerReceived and accumulates LastPowerUsed. |  | `PowerItem::HandlePowerReceived` | [`docs/gameplay/tile-entities-power.md:462`](../../../docs/gameplay/tile-entities-power.md#L462) |
| 3 | Distributing | automatic |  | On | LastPowerUsed is drained from CurrentPower and the source returns to its on state. | `currentPower -= lastPowerUsed` |  | [`docs/gameplay/tile-entities-power.md:463`](../../../docs/gameplay/tile-entities-power.md#L463) |
| 4 | On | should-auto-turn-off |  | Auto off | ShouldAutoTurnOff returns true, for example when a generator has no fuel, and moves the source toward auto-off. |  | `PowerGenerator::ShouldAutoTurnOff` | [`docs/gameplay/tile-entities-power.md:464`](../../../docs/gameplay/tile-entities-power.md#L464) |
| 5 | Auto off | automatic |  | Off | CurrentPower zeroes and IsOn becomes false, completing the automatic shutdown. | `currentPower = 0`<br>`isOn = 0` |  | [`docs/gameplay/tile-entities-power.md:465`](../../../docs/gameplay/tile-entities-power.md#L465) |
| 6 | On | switch-off |  | Off | The player switches the source off directly. | `isOn = 0` |  | [`docs/gameplay/tile-entities-power.md:466`](../../../docs/gameplay/tile-entities-power.md#L466) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `switch-on` | Player switches source on | The player switches the source on and sets IsOn true. |
| `power-below-max` | CurrentPower below MaxPower | HandleSendPower calls TickPowerGeneration while CurrentPower is below MaxPower. |
| `should-auto-turn-off` | Auto turn-off condition | ShouldAutoTurnOff returns true, which happens for a PowerGenerator with no fuel left. |
| `switch-off` | Player switches source off | The player switches the source off directly. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `currentPower` | internal | int | 0 |  | Stored power of the source; generation adds to it and distribution subtracts LastPowerUsed. |
| `maxPower` | input | int | 0 |  | Maximum stored power of the source from block data; TickPowerGeneration runs only below this value. |
| `isOn` | internal | bool | 0 |  | Source on/off flag; off blocks HandleSendPower and AutoOff clears it. |
| `lastPowerUsed` | internal | int | 0 |  | Power requested by children during the last distribution pass and drained from CurrentPower. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `PowerSource::Update` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `PowerSource::HandleSendPower` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `PowerGenerator::TickPowerGeneration` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `PowerGenerator::ShouldAutoTurnOff` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |
| `PowerSolarPanel::HandleSendPower` | source | [`docs/gameplay/tile-entities-power.md`](../../../docs/gameplay/tile-entities-power.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Base PowerSource.ShouldAutoTurnOff is always false; only PowerGenerator turns off at CurrentFuel zero, while PowerSolarPanel gates daylight inside its own HandleSendPower override.

## Notes

- PowerSource.Update calls HandleSendPower, then pushes HandlePowerUpdate(IsOn) to each child when hasChangesLocal is set.
- The subtype tick table covers generators, solar panels, battery banks, consumers, toggles, single consumers, triggers, timer relays and traps.
