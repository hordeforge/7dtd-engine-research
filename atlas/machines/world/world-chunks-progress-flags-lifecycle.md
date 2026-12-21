# Chunk progress flags

Generated from [`data/world/world-chunks-progress-flags-lifecycle.json`](../../data/world/world-chunks-progress-flags-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

A conceptual chunk lifecycle walks queue to ready, dirty relight or restab, save, network send, and unload across stock InProgress progress flags.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/world-chunks-progress-flags-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| flags | 2 (Feature) | 11 | 15 |  |

![Chunk progress flags](../../svg/world/world-chunks-progress-flags-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Needed" as s0
    state "Loading" as s1
    state "Generating" as s2
    state "Decorating" as s3
    state "Lighting" as s4
    state "Stability" as s5
    state "Ready" as s6
    state "Dirty" as s7
    state "Saving" as s8
    state "Networking" as s9
    state "Unloading" as s10
    [*] --> s0
    s0 --> s1: load-chunk
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7: block-set
    s7 --> s4: relight
    s7 --> s5: restab
    s7 --> s6: regenerate
    s6 --> s8: save-snapshot
    s8 --> s6
    s6 --> s10: out-of-range-cull
    s6 --> s9: send-chunks
    s9 --> s6
    s10 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Needed |  | initial | The chunk is required for streaming and is waiting to be loaded. |  |
| Loading |  | normal | DetermineChunksToLoad and the region read are loading chunk data. |  |
| Generating |  | normal | generateTerrain is building the base terrain for the chunk. |  |
| Decorating |  | normal | POI and biome decorators are filling the generated chunk. |  |
| Lighting |  | normal | LightChunk is computing light for the decorating or dirty chunk. |  |
| Stability |  | normal | CalcStability is computing structural stability for the chunk. |  |
| Ready |  | normal | The chunk finished initial lighting and stability and is usable for mutation and streaming. |  |
| Dirty |  | normal | The ready chunk has a block change or needs regeneration of some layers. |  |
| Saving |  | normal | The ready chunk is being snapshotted by SaveRandomChunks or an unload flush. |  |
| Networking |  | normal | SendChunksToClients is streaming the chunk to clients. |  |
| Unloading |  | final | The chunk was culled out of range and unloaded from the live cluster. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Needed | load-chunk |  | Loading | DetermineChunksToLoad selects the chunk and a region read loads its data. |  | `ChunkManager::DetermineChunksToLoad` | [`docs/world/world-chunks.md:663`](../../../docs/world/world-chunks.md#L663) |
| 1 | Loading | automatic |  | Generating | generateTerrain builds the chunk terrain when it is not loaded from the region. |  | `ChunkProviderGenerateWorld::generateTerrain` | [`docs/world/world-chunks.md:664`](../../../docs/world/world-chunks.md#L664) |
| 2 | Generating | automatic |  | Decorating | POI and biome decorators run on the generated terrain. |  |  | [`docs/world/world-chunks.md:665`](../../../docs/world/world-chunks.md#L665) |
| 3 | Decorating | automatic |  | Lighting | LightChunk computes lighting for the decorated chunk. |  | `ChunkCluster::LightChunk` | [`docs/world/world-chunks.md:666`](../../../docs/world/world-chunks.md#L666) |
| 4 | Lighting | automatic |  | Stability | CalcStability computes stability after the chunk is lit. |  | `ChunkCluster::CalcStability` | [`docs/world/world-chunks.md:667`](../../../docs/world/world-chunks.md#L667) |
| 5 | Stability | automatic |  | Ready | Mesh regeneration runs when needed and the chunk becomes ready. |  | `ChunkCluster::RegenerateChunk` | [`docs/world/world-chunks.md:668`](../../../docs/world/world-chunks.md#L668) |
| 6 | Ready | block-set |  | Dirty | SetBlock or NeedsRegeneration marks the ready chunk dirty. |  | `Chunk::SetBlock` | [`docs/world/world-chunks.md:669`](../../../docs/world/world-chunks.md#L669) |
| 7 | Dirty | relight |  | Lighting | A dirty chunk can take the relight path back to LightChunk. |  |  | [`docs/world/world-chunks.md:670`](../../../docs/world/world-chunks.md#L670) |
| 8 | Dirty | restab |  | Stability | A dirty chunk can take the restab path back to CalcStability. |  |  | [`docs/world/world-chunks.md:671`](../../../docs/world/world-chunks.md#L671) |
| 9 | Dirty | regenerate |  | Ready | RegenerateChunk rebuilds the dirty chunk and returns it to ready. |  | `ChunkCluster::RegenerateChunk` | [`docs/world/world-chunks.md:672`](../../../docs/world/world-chunks.md#L672) |
| 10 | Ready | save-snapshot |  | Saving | SaveRandomChunks or an unload flush takes a snapshot of the ready chunk. |  | `ChunkProviderGenerateWorld::SaveRandomChunks` | [`docs/world/world-chunks.md:673`](../../../docs/world/world-chunks.md#L673) |
| 11 | Saving | automatic |  | Ready | The save snapshot completes and the chunk returns to ready. |  |  | [`docs/world/world-chunks.md:674`](../../../docs/world/world-chunks.md#L674) |
| 12 | Ready | out-of-range-cull |  | Unloading | The chunk is culled out of range and unloaded from the cluster. |  | `Chunk::OnUnload` | [`docs/world/world-chunks.md:675`](../../../docs/world/world-chunks.md#L675) |
| 13 | Ready | send-chunks |  | Networking | SendChunksToClients streams the ready chunk to observing clients. |  | `ChunkManager::SendChunksToClients` | [`docs/world/world-chunks.md:677`](../../../docs/world/world-chunks.md#L677) |
| 14 | Networking | automatic |  | Ready | Chunk streaming finishes and the chunk returns to ready. |  |  | [`docs/world/world-chunks.md:678`](../../../docs/world/world-chunks.md#L678) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `load-chunk` | DetermineChunksToLoad / region read | DetermineChunksToLoad selects the chunk and the region read loads it. |
| `block-set` | SetBlock / NeedsRegeneration | A block change or NeedsRegeneration marks the ready chunk dirty. |
| `relight` | relight | A dirty chunk takes the relight branch through LightChunk. |
| `restab` | restab | A dirty chunk takes the restab branch through CalcStability. |
| `regenerate` | RegenerateChunk | A dirty chunk skips light and stability and runs RegenerateChunk directly. |
| `save-snapshot` | SaveRandomChunks / unload flush | SaveRandomChunks or an unload flush snapshots the ready chunk. |
| `out-of-range-cull` | out of range cull | The ready chunk falls out of range and enters unloading. |
| `send-chunks` | SendChunksToClients | The ready chunk streams its data to observing clients. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `ChunkManager::DetermineChunksToLoad` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `ChunkCluster::LightChunk` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `ChunkCluster::CalcStability` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `ChunkCluster::RegenerateChunk` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `ChunkManager::SendChunksToClients` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `Chunk::OnLoadedFromCache` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |
| `Chunk::OnUnload` | source | [`docs/world/world-chunks.md`](../../../docs/world/world-chunks.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The regeneration diagnostics rewrite is logging only: mesh-layer selection and NeedsRegenerationAt clearing are unchanged, and the old dedicated early return is removed so dedicated now pays the monitor and UtcNow per state transition (docs/world/world-chunks.md lines 745-759).
- LogCurrentChunkRegenerationState reads the single cell under the same lock and no longer reports per-chunk time since selection because the state history dictionary is gone (docs/world/world-chunks.md lines 764-772).

## Notes

- Stock InProgressCopying, Decorating, Lighting, Regeneration, Unloading, Saving, and Networking are independent volatiles; they can overlap and are not a single exclusive enum (docs/world/world-chunks.md line 658).
- The V3.5.0 b16 diagnostics rework replaces ChunkCluster.ChunkState and UpdateRegenerationState with the nested ChunkRegenerationState enum (Start 0, FindingMeshLayer 1, GeneratingMeshLayer 2, AddingMeshLayer 3, Complete 4) and one per-cluster state and timestamp cell under regenerationThreadDiagnosticLock; RegenerateChunk calls UpdateRegenerationDiagnostic five times (docs/world/world-chunks.md lines 734-763).
