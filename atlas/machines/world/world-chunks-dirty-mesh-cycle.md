# Chunk dirty and mesh regeneration cycle

Generated from [`data/world/world-chunks-dirty-mesh-cycle.json`](../../data/world/world-chunks-dirty-mesh-cycle.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

A clean chunk becomes dirty on SetBlock, branches through lighting or stability into mesh regeneration, or returns clean on a raw write.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/world-chunks-dirty-mesh-cycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 5 | 7 |  |

![Chunk dirty and mesh regeneration cycle](../../svg/world/world-chunks-dirty-mesh-cycle.svg)

```mermaid
stateDiagram-v2
    state "Clean" as s0
    state "Dirty" as s1
    state "Lighting" as s2
    state "Stability" as s3
    state "MeshRegen" as s4
    [*] --> s0
    s0 --> s1: set-block-inject
    s1 --> s2: light-chunk
    s1 --> s3: calc-stability
    s2 --> s4: regenerate-chunk
    s3 --> s4
    s4 --> s0
    s1 --> s0: set-block-raw-only
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Clean |  | initial | The chunk has no pending block changes, relight, stability, or mesh regeneration work. |  |
| Dirty |  | normal | A block change marked the chunk dirty and the needed fallout path is selected. |  |
| Lighting |  | normal | The chunk is taking the lighting fallout path. |  |
| Stability |  | normal | The chunk is taking the stability fallout path. |  |
| MeshRegen |  | normal | RegenerateChunk is rebuilding the mesh for the light or stability fallout. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Clean | set-block-inject |  | Dirty | SetBlock or an injected write marks the clean chunk dirty. |  | `ChunkCluster::SetBlock` | [`docs/world/world-chunks.md:1048`](../../../docs/world/world-chunks.md#L1048) |
| 1 | Dirty | light-chunk |  | Lighting | The dirty chunk runs LightChunk as its fallout path. |  | `ChunkCluster::LightChunk` | [`docs/world/world-chunks.md:1049`](../../../docs/world/world-chunks.md#L1049) |
| 2 | Dirty | calc-stability |  | Stability | The dirty chunk runs CalcStability as its fallout path. |  | `ChunkCluster::CalcStability` | [`docs/world/world-chunks.md:1050`](../../../docs/world/world-chunks.md#L1050) |
| 3 | Lighting | regenerate-chunk |  | MeshRegen | Lighting finishes into RegenerateChunk for mesh regeneration. |  | `ChunkCluster::RegenerateChunk` | [`docs/world/world-chunks.md:1051`](../../../docs/world/world-chunks.md#L1051) |
| 4 | Stability | automatic |  | MeshRegen | Stability finishes and proceeds to RegenerateChunk for mesh regeneration. |  |  | [`docs/world/world-chunks.md:1052`](../../../docs/world/world-chunks.md#L1052) |
| 5 | MeshRegen | automatic |  | Clean | Mesh regeneration completes and the chunk is clean again. |  |  | [`docs/world/world-chunks.md:1053`](../../../docs/world/world-chunks.md#L1053) |
| 6 | Dirty | set-block-raw-only |  | Clean | A SetBlockRaw write with no mesh path risk returns the dirty chunk to clean. |  | `Chunk::SetBlockRaw` | [`docs/world/world-chunks.md:1054`](../../../docs/world/world-chunks.md#L1054) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `set-block-inject` | SetBlock / inject | SetBlock or an injected write marks the clean chunk dirty. |
| `light-chunk` | LightChunk | The dirty chunk takes the lighting branch through LightChunk. |
| `calc-stability` | CalcStability | The dirty chunk takes the stability branch through CalcStability. |
| `regenerate-chunk` | RegenerateChunk | Lighting completes and the chunk proceeds to mesh regeneration. |
| `set-block-raw-only` | SetBlockRaw only no mesh path risk | A raw write with no mesh path risk returns the dirty chunk directly to clean. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Chunk::SetBlockRaw` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `ChunkCluster::SetBlock` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `ChunkCluster::LightChunk` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `ChunkCluster::CalcStability` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `ChunkCluster::RegenerateChunk` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `Chunk::write` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- This state diagram appears inside section 5.2 Network-mode Chunk.write body layout, but it models the chunk dirty, lighting, stability, and mesh regeneration cycle rather than the Chunk.write byte layout described in that section (docs/world/world-chunks.md lines 967-1055).
- The raw-write shortcut returns a dirty chunk to clean without passing through lighting, stability, or mesh regeneration, which is the no-mesh-path-risk case of SetBlockRaw (docs/world/world-chunks.md line 1054).

## Notes

- The prose directly before this diagram describes delayed and batched regeneration: ChunkPosNeedsRegeneration_DelayedStart and ChunkPosNeedsRegeneration_DelayedStop accumulate 16-block Y-slice masks and flush them through Chunk.NeedsRegenerationOrBits when the delayed count returns to zero (docs/world/world-chunks.md lines 721-732 and 1038-1043).
- SetBlockRaw is the silent in-chunk write used by load, falling, inject, and some tile entity paths; prefer SetBlock when the mesh must update (docs/world/world-chunks.md lines 713-719).
