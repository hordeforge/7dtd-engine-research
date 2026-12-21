# Buff instance lifecycle

Generated from [`data/gameplay/buffs-lifecycle.json`](../../data/gameplay/buffs-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

EntityBuffs.AddBuff creates or refreshes a BuffValue per entity; EntityBuffs.Tick starts effects, counts duration down each tick, and drains marked or expired instances through onSelfBuffFinish and onSelfBuffRemove.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/buffs-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 6 | 8 |  |

![Buff instance lifecycle](../../svg/gameplay/buffs-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Added" as s0
    state "Active" as s1
    state "Refreshed" as s2
    state "Expired" as s3
    state "Marked for removal" as s4
    state "Removed" as s5
    [*] --> s0
    s0 --> s1: new-buff
    s0 --> s2: existing-buff
    s2 --> s1
    s1 --> s1: tick
    s1 --> s3: duration-reached
    s1 --> s4: remove-requested
    s3 --> s4
    s4 --> s5
    s5 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Added |  | initial | AddBuff was called and the request is being resolved against active buffs. |  |
| Active |  | normal | BuffValue is active on the entity; effects applied and duration counts down each tick. |  |
| Refreshed |  | normal | Existing same-name buff had its duration or stack state refreshed before becoming active again. |  |
| Expired |  | normal | Buff duration is exhausted and the instance is marked for removal. |  |
| Marked for removal |  | normal | Remove flag is set on the BuffValue; EntityBuffs.Tick will drain it on the next pass. |  |
| Removed |  | final | EntityBuffs.Tick dropped the entry and fired EntityBuffRemoved for player stats fan-out. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Added | new-buff |  | Active | New buff path creates the BuffValue and applies its effects on the next tick. |  |  | [`docs/gameplay/buffs.md:227`](../../../docs/gameplay/buffs.md#L227) |
| 1 | Added | existing-buff |  | Refreshed | Existing same-name buff refreshes its duration or stack multiplier and fires stack events. |  |  | [`docs/gameplay/buffs.md:228`](../../../docs/gameplay/buffs.md#L228) |
| 2 | Refreshed | automatic |  | Active | The refreshed buff returns to the active set with its updated duration or stack. |  |  | [`docs/gameplay/buffs.md:229`](../../../docs/gameplay/buffs.md#L229) |
| 3 | Active | tick |  | Active | Each tick calls DurationTick to advance elapsed duration and periodic update counters. |  |  | [`docs/gameplay/buffs.md:230`](../../../docs/gameplay/buffs.md#L230) |
| 4 | Active | duration-reached |  | Expired | The buff duration reaches its end and BuffClass.Tick sets Finished. |  |  | [`docs/gameplay/buffs.md:231`](../../../docs/gameplay/buffs.md#L231) |
| 5 | Active | remove-requested |  | Marked for removal | RemoveBuff, RemoveBuffsByTag, or RemoveDeathBuffs sets the Remove flag on the active buff. |  |  | [`docs/gameplay/buffs.md:232`](../../../docs/gameplay/buffs.md#L232) |
| 6 | Expired | automatic |  | Marked for removal | Expiry sets Remove so the next EntityBuffs.Tick drain removes the buff. |  |  | [`docs/gameplay/buffs.md:233`](../../../docs/gameplay/buffs.md#L233) |
| 7 | Marked for removal | automatic |  | Removed | EntityBuffs.Tick removes the entry and fires onSelfBuffRemove and EntityBuffRemoved. |  |  | [`docs/gameplay/buffs.md:234`](../../../docs/gameplay/buffs.md#L234) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `new-buff` | New buff | AddBuff found no same-name buff and created a BuffValue with effects applied. |
| `existing-buff` | Buff already present | AddBuff found a same-name active buff and refreshes duration or stack state. |
| `tick` | Buff tick | EntityBuffs.Tick advances the active BuffValue and runs DurationTick. |
| `duration-reached` | Duration reached | DurationInTicks reaches zero so the BuffValue is expired. |
| `remove-requested` | Removal requested | RemoveBuff, RemoveBuffsByTag, or RemoveDeathBuffs marks the active buff for removal. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityBuffs::AddBuff` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |
| `EntityBuffs::RemoveBuff` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |
| `EntityBuffs::RemoveBuffsByTag` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |
| `EntityBuffs::RemoveDeathBuffs` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |
| `EntityBuffs::Tick` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |
| `BuffValue::Tick` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |
| `BuffClass::Tick` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |
| `BuffValue::DurationTick` | source | [`docs/gameplay/buffs.md`](../../../docs/gameplay/buffs.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The diagram label says remaining duration decreases to zero, but BuffValue.DurationTick increments durationTicks and BuffClass.Tick compares DurationInSeconds against DurationMax (buffs.md:145-155).

## Notes

- The diagram shows an Added state for both new and refreshed buffs; the prose says AddBuff merges into the existing BuffValue on the same-name path.
- Start effects land on the next Tick through the Started flag rather than inside AddBuff.
