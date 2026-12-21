# Survival over-time loop

Generated from [`data/entities/entity-stats-survival-loop.json`](../../data/entities/entity-stats-survival-loop.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

PlayerEntityStats tick methods drain food and water over time, move through starving and health damage, and recover through eating, drinking, and well-fed health regeneration until death.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/entity-stats-survival-loop)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 7 | 9 | `food, water, and health stat values` |

![Survival over-time loop](../../svg/entities/entity-stats-survival-loop.svg)

```mermaid
stateDiagram-v2
    state "Healthy" as s0
    state "Depleting" as s1
    state "Fed" as s2
    state "Starving" as s3
    state "Health damage" as s4
    state "Regen" as s5
    state "Dead" as s6
    [*] --> s0
    s0 --> s1: drain-over-time
    s1 --> s2: eat-or-drink
    s2 --> s0: threshold-restored
    s1 --> s3: food-or-water-empty
    s3 --> s4: over-time-damage
    s4 --> s2: eat-or-drink-stop-damage
    s4 --> s6: health-zero
    s2 --> s5: well-fed-regen
    s5 --> s0
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Healthy |  | initial | The player has food, water, and health in the normal range. |  |
| Depleting |  | normal | Food and water drain over time through the over-time update methods. |  |
| Fed |  | normal | Food and water were restored by eating or drinking. |  |
| Starving |  | normal | Food or water is empty and starvation damage is pending. |  |
| Health damage |  | normal | UpdatePlayerHealthOT applies over-time damage from starvation or dehydration. |  |
| Regen |  | normal | UpdatePlayerHealthOT regenerates health while the player is well-fed. |  |
| Dead |  | final | Health reached zero and the EntityAlive death path runs. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Healthy | drain-over-time |  | Depleting | UpdatePlayerFoodOT and UpdatePlayerWaterOT drain food and water over time. |  |  | [`docs/entities/entity-stats.md:123`](../../../docs/entities/entity-stats.md#L123) |
| 1 | Depleting | eat-or-drink |  | Fed | Eating or drinking restores food and water. |  |  | [`docs/entities/entity-stats.md:124`](../../../docs/entities/entity-stats.md#L124) |
| 2 | Fed | threshold-restored |  | Healthy | Food and water are above the threshold and the player returns to Healthy. |  |  | [`docs/entities/entity-stats.md:125`](../../../docs/entities/entity-stats.md#L125) |
| 3 | Depleting | food-or-water-empty |  | Starving | Food or water reaches zero, entering Starving. |  |  | [`docs/entities/entity-stats.md:126`](../../../docs/entities/entity-stats.md#L126) |
| 4 | Starving | over-time-damage |  | Health damage | UpdatePlayerHealthOT applies over-time damage while starving. |  |  | [`docs/entities/entity-stats.md:127`](../../../docs/entities/entity-stats.md#L127) |
| 5 | Health damage | eat-or-drink-stop-damage |  | Fed | Eating or drinking stops the over-time damage and returns to Fed. |  |  | [`docs/entities/entity-stats.md:128`](../../../docs/entities/entity-stats.md#L128) |
| 6 | Health damage | health-zero |  | Dead | Health reaches zero and EntityAlive death runs. |  |  | [`docs/entities/entity-stats.md:129`](../../../docs/entities/entity-stats.md#L129) |
| 7 | Fed | well-fed-regen |  | Regen | UpdatePlayerHealthOT regenerates health when the player is well-fed. |  |  | [`docs/entities/entity-stats.md:130`](../../../docs/entities/entity-stats.md#L130) |
| 8 | Regen | automatic |  | Healthy | Health regeneration completes and the player returns to Healthy. |  |  | [`docs/entities/entity-stats.md:131`](../../../docs/entities/entity-stats.md#L131) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `drain-over-time` | Food and water drain over time | UpdatePlayerFoodOT and UpdatePlayerWaterOT drain food and water over time. |
| `eat-or-drink` | Eat or drink | Consumables restore food and water. |
| `threshold-restored` | Food and water above threshold | Food and water are above the threshold and the player returns to Healthy. |
| `food-or-water-empty` | Food or water reaches 0 | Either food or water bottoms out and the player enters Starving. |
| `over-time-damage` | Over-time damage | UpdatePlayerHealthOT applies over-time damage while starving. |
| `eat-or-drink-stop-damage` | Eat or drink to stop damage | Eating or drinking stops the over-time damage and returns to Fed. |
| `health-zero` | Health reaches 0 | Health reaches zero and EntityAlive death runs. |
| `well-fed-regen` | Regenerate when well-fed | UpdatePlayerHealthOT regenerates health when the player is fed and hydrated. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `PlayerEntityStats::TickWait` | source | [`docs/entities/entity-stats.md`](../../../docs/entities/entity-stats.md) |
| `PlayerEntityStats::UpdatePlayerFoodOT` | source | [`docs/entities/entity-stats.md`](../../../docs/entities/entity-stats.md) |
| `PlayerEntityStats::UpdatePlayerWaterOT` | source | [`docs/entities/entity-stats.md`](../../../docs/entities/entity-stats.md) |
| `PlayerEntityStats::UpdatePlayerStaminaOT` | source | [`docs/entities/entity-stats.md`](../../../docs/entities/entity-stats.md) |
| `PlayerEntityStats::UpdatePlayerHealthOT` | source | [`docs/entities/entity-stats.md`](../../../docs/entities/entity-stats.md) |

## Notes

- Stamina drains on exertion and regenerates when idle, but the diagram folds it into prose rather than separate states.
- UpdateNPCStatsOverTime is the lighter non-player path without the full survival set.
