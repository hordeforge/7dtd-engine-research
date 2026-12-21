# Per-chunk spawn budget accounting

Generated from [`data/gameplay/spawning-chunk-budget.json`](../../data/gameplay/spawning-chunk-budget.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

When a biome-sourced entity unloads, OnEntityUnloaded classifies the removal reason: unloaded keeps the reserved slot, despawn frees only count, and kill or capture decrements both count and maxCount for attrition until respawn restores it.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/spawning-chunk-budget)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 2 (Feature) | 5 | 6 |  |

![Per-chunk spawn budget accounting](../../svg/gameplay/spawning-chunk-budget.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Removal reason received" as s0
    state "Ignored" as s1
    state "Decrement count only" as s2
    state "Human killed" as s3
    state "Count and maxCount decremented" as s4
    [*] --> s0
    s0 --> s1: unloaded-or-undef
    s0 --> s2: despawned
    s0 --> s3: killed-human
    s0 --> s4: killed-nonhuman-or-captured
    s3 --> s2: old-age
    s3 --> s4: violent-death
    s1 --> [*]
    s2 --> [*]
    s4 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Removal reason received |  | initial | OnEntityUnloaded receives a Biome-sourced entity removal reason and begins classification. |  |
| Ignored |  | final | Budget is untouched and the slot stays reserved so the entity can respawn. |  |
| Decrement count only |  | final | count is decremented while maxCount is preserved so the slot is free to refill. |  |
| Human killed |  | normal | A killed EntityHuman is classified by comparing removal time to timeToDie. |  |
| Count and maxCount decremented |  | final | count and maxCount both decrement so the chunk group thins out until respawn resets it. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Removal reason received | unloaded-or-undef |  | Ignored | Undef or Unloaded removal ignores accounting and leaves the chunk budget untouched. |  |  | [`docs/gameplay/spawning.md:285`](../../../docs/gameplay/spawning.md#L285) |
| 1 | Removal reason received | despawned |  | Decrement count only | Despawned reason calls DecCount with killed false to decrement count only. |  |  | [`docs/gameplay/spawning.md:286`](../../../docs/gameplay/spawning.md#L286) |
| 2 | Removal reason received | killed-human |  | Human killed | Killed reason on an EntityHuman enters the human death timing check. |  |  | [`docs/gameplay/spawning.md:287`](../../../docs/gameplay/spawning.md#L287) |
| 3 | Removal reason received | killed-nonhuman-or-captured |  | Count and maxCount decremented | Killed non-human or Captured reason calls DecCount with killed true. |  |  | [`docs/gameplay/spawning.md:288`](../../../docs/gameplay/spawning.md#L288) |
| 4 | Human killed | old-age |  | Decrement count only | Human removal past timeToDie counts as old age and decrements count only. |  |  | [`docs/gameplay/spawning.md:289`](../../../docs/gameplay/spawning.md#L289) |
| 5 | Human killed | violent-death |  | Count and maxCount decremented | Human removal before timeToDie counts as violent and applies attrition. |  |  | [`docs/gameplay/spawning.md:290`](../../../docs/gameplay/spawning.md#L290) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `unloaded-or-undef` | Undef or Unloaded reason | Removal reason is Undef 0 or Unloaded 1; the chunk budget is left untouched. |
| `despawned` | Despawned reason | Removal reason is Despawned 3 and DecCount runs with killed false. |
| `killed-human` | Killed EntityHuman | Removal reason is Killed 2 for an EntityHuman and death timing decides the branch. |
| `killed-nonhuman-or-captured` | Killed non-human or Captured | Reason is Killed 2 for a non-human or Captured 4 or later; DecCount runs with killed true. |
| `old-age` | Past timeToDie | Human entity removal occurs past timeToDie as old age. |
| `violent-death` | Before timeToDie | Human entity removal occurs before timeToDie as a violent death. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `SpawnManagerBiomes::OnEntityUnloaded` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `ChunkAreaBiomeSpawnData::DecCount` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `ChunkAreaBiomeSpawnData::ResetRespawn` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `ChunkAreaBiomeSpawnData::DelayAllEnemySpawningUntil` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |

## Notes

- A killed entity lowers the group maxCount for that chunk until the respawn delay elapses and ResetRespawn restores it.
- Count and maxCount are clamped to a byte in the persisted chunk custom data blob.
