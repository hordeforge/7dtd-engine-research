# Perk purchase

Generated from [`data/gameplay/progression-perk-purchase.json`](../../data/gameplay/progression-perk-purchase.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A player spends skill points on a progression name; CanPurchase checks prerequisites, cost, and max level, then the level rises, points decrease, and RefreshPerks recomputes effects before returning to the ready state.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/progression-perk-purchase)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 6 |  |

![Perk purchase](../../svg/gameplay/progression-perk-purchase.svg)

```mermaid
stateDiagram-v2
    state "Has points" as s0
    state "Check purchase" as s1
    state "Denied" as s2
    state "Purchased" as s3
    state "Refresh perks" as s4
    [*] --> s0
    s0 --> s1: spend-requested
    s1 --> s2: can-purchase-false
    s1 --> s3: requirements-met
    s3 --> s4
    s4 --> s0
    s2 --> s0
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Has points |  | initial | Player has unspent skill points and awaits a purchase request. |  |
| Check purchase |  | normal | SpendSkillPoints checks CanPurchase for prerequisites, cost, and max level. |  |
| Denied |  | normal | CanPurchase was false so the request is denied without changing the perk. |  |
| Purchased |  | normal | ProgressionValue.Level incremented by one and skill points decreased by cost. |  |
| Refresh perks |  | normal | RefreshPerks recomputes the effects granted by the new perk or attribute level. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Has points | spend-requested |  | Check purchase | SpendSkillPoints is called with a progression name to spend unspent points. |  |  | [`docs/gameplay/progression.md:101`](../../../docs/gameplay/progression.md#L101) |
| 1 | Check purchase | can-purchase-false |  | Denied | CanPurchase false denies the purchase on prerequisite, cost, or max level failure. |  |  | [`docs/gameplay/progression.md:102`](../../../docs/gameplay/progression.md#L102) |
| 2 | Check purchase | requirements-met |  | Purchased | Requirements met raises ProgressionValue.Level and subtracts the cost from points. |  |  | [`docs/gameplay/progression.md:103`](../../../docs/gameplay/progression.md#L103) |
| 3 | Purchased | automatic |  | Refresh perks | A successful purchase calls RefreshPerks for the attribute. |  |  | [`docs/gameplay/progression.md:104`](../../../docs/gameplay/progression.md#L104) |
| 4 | Refresh perks | automatic |  | Has points | Effects are applied, including unlocked recipes and modified stats, then the flow restarts. |  |  | [`docs/gameplay/progression.md:105`](../../../docs/gameplay/progression.md#L105) |
| 5 | Denied | automatic |  | Has points | Denied purchase returns to the state with points still unspent. |  |  | [`docs/gameplay/progression.md:106`](../../../docs/gameplay/progression.md#L106) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `spend-requested` | SpendSkillPoints requested | Server receives SpendSkillPoints with a progression name and unspent points. |
| `can-purchase-false` | CanPurchase false | Prerequisites, cost, or max level fails CanPurchase and the purchase is denied. |
| `requirements-met` | Requirements met | CanPurchase confirms requirements and the ProgressionValue level rises with points spent. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Progression::SpendSkillPoints` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |
| `ProgressionValue::CanPurchase` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |
| `Progression::RefreshPerks` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |
| `Progression::addProgressionCurrency` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The prose says SpendSkillPoints raises a ProgressionValue.Level after CanPurchase, while the leaf section describes addProgressionCurrency spending currency per cost and raising the level when cost reaches zero (progression.md:78-83).

## Notes

- The server validates every purchase; the client only requests it.
- ResetProgression is a separate respec path that clears chosen categories and refunds points.
