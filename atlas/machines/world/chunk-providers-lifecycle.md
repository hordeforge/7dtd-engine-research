# Chunk provider lifecycle

Generated from [`data/world/chunk-providers-lifecycle.json`](../../data/world/chunk-providers-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

A chunk moves from queue or region load through generation, decoration, and live use, then saves, parks in RegionFileManager, and is eventually culled.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/chunk-providers-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 8 | 12 |  |

![Chunk provider lifecycle](../../svg/world/chunk-providers-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Queued" as s0
    state "Loaded" as s1
    state "Generated" as s2
    state "Decorated" as s3
    state "Live" as s4
    state "Saved" as s5
    state "Parked" as s6
    state "Written and culled" as s7
    [*] --> s0
    s0 --> s1: region-has-chunk
    s0 --> s2: generate-new
    s2 --> s3: neighbors-present
    s1 --> s4: add-to-cluster
    s2 --> s4: add-pending-decoration
    s3 --> s4: decoration-complete
    s4 --> s4: rebuild
    s4 --> s5: save-snapshot
    s5 --> s4
    s4 --> s6: unload
    s6 --> s1: re-requested
    s6 --> s7: region-write-cull
    s7 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Queued |  | initial | ChunkManager bucket or RequestChunk has queued the chunk key for processing. |  |
| Loaded |  | normal | The chunk came from RegionFileManager and is ready to enter the live cluster. |  |
| Generated |  | normal | Pool allocation, generateTerrain, and prefab parts produced the base chunk. |  |
| Decorated |  | normal | Decorators ran once the +X, +Z, and +XZ neighbors were present. |  |
| Live |  | normal | The chunk is in the live cluster serving loads, mutation, saves, rebuilds, and streaming. |  |
| Saved |  | normal | The chunk was snapshotted by SaveRandomChunks or SaveAll. |  |
| Parked |  | normal | UnloadChunk moved the chunk into RegionFileManager awaiting write and cull. |  |
| Written and culled |  | final | The parked chunk was written to its region file and culled from the manager. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Queued | region-has-chunk |  | Loaded | RegionFileManager already holds the chunk, so GenerateSingleChunk takes that instance instead of generating. |  |  | [`docs/world/chunk-providers.md:596`](../../../docs/world/chunk-providers.md#L596) |
| 1 | Queued | generate-new |  | Generated | Pool allocation, generateTerrain, and prefab parts create the chunk when no parked copy exists. |  | `ChunkProviderGenerateWorld::generateTerrain` | [`docs/world/chunk-providers.md:597`](../../../docs/world/chunk-providers.md#L597) |
| 2 | Generated | neighbors-present |  | Decorated | Decorators run when the +X, +Z, and +XZ neighbors are present. |  | `ChunkProviderGenerateWorld::decorate` | [`docs/world/chunk-providers.md:598`](../../../docs/world/chunk-providers.md#L598) |
| 3 | Loaded | add-to-cluster |  | Live | A region-loaded chunk enters the live cluster through AddChunkSync. |  | `ChunkCluster::AddChunkSync` | [`docs/world/chunk-providers.md:599`](../../../docs/world/chunk-providers.md#L599) |
| 4 | Generated | add-pending-decoration |  | Live | A generated chunk joins the live cluster with NeedsDecoration still pending. |  | `ChunkCluster::AddChunkSync` | [`docs/world/chunk-providers.md:600`](../../../docs/world/chunk-providers.md#L600) |
| 5 | Decorated | decoration-complete |  | Live | Decoration completes with OnDecorated and the water simulation registration. |  | `Chunk::OnDecorated` `ChunkProviderGenerateWorld::OnChunkSyncedAndDecorated` | [`docs/world/chunk-providers.md:601`](../../../docs/world/chunk-providers.md#L601) |
| 6 | Live | rebuild |  | Live | RebuildTerrain or forced GenerateSingleChunk regenerates a live chunk in place. |  | `ChunkProviderGenerateWorld::RebuildTerrain` | [`docs/world/chunk-providers.md:602`](../../../docs/world/chunk-providers.md#L602) |
| 7 | Live | save-snapshot |  | Saved | SaveRandomChunks or SaveAll snapshots the live chunk to the region file. |  | `ChunkProviderGenerateWorld::SaveRandomChunks` `ChunkProviderGenerateWorld::SaveAll` | [`docs/world/chunk-providers.md:603`](../../../docs/world/chunk-providers.md#L603) |
| 8 | Saved | automatic |  | Live | After the snapshot completes the chunk returns to the live state. |  |  | [`docs/world/chunk-providers.md:604`](../../../docs/world/chunk-providers.md#L604) |
| 9 | Live | unload |  | Parked | UnloadChunk parks the chunk in RegionFileManager on the server. |  | `ChunkProviderGenerateWorld::UnloadChunk` | [`docs/world/chunk-providers.md:605`](../../../docs/world/chunk-providers.md#L605) |
| 10 | Parked | re-requested |  | Loaded | A parked chunk that is requested again returns to the loaded path. |  |  | [`docs/world/chunk-providers.md:606`](../../../docs/world/chunk-providers.md#L606) |
| 11 | Parked | region-write-cull |  | Written and culled | RegionFileManager writes the parked chunk and culls it from the cache. |  |  | [`docs/world/chunk-providers.md:607`](../../../docs/world/chunk-providers.md#L607) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `region-has-chunk` | RegionFileManager has chunk | The chunk key is already parked in RegionFileManager and is loaded instead of generated. |
| `generate-new` | pool alloc + generateTerrain + prefab parts | No parked chunk exists, so a pooled chunk is allocated and generated from terrain and prefabs. |
| `neighbors-present` | decorate when +X +Z +XZ present | Decoration runs once the +X, +Z, and +XZ neighbor chunks are present. |
| `add-to-cluster` | AddChunkSync | The loaded or generated chunk joins the live cluster through AddChunkSync. |
| `add-pending-decoration` | AddChunkSync (NeedsDecoration pending) | A generated chunk joins the live cluster while decoration is still pending. |
| `decoration-complete` | OnDecorated + water sim init | Decoration completes, OnDecorated runs, and the chunk registers with the water simulation. |
| `rebuild` | RebuildTerrain / GenerateSingleChunk(force) | A live chunk is regenerated in place on a chunk reset or forced rebuild. |
| `save-snapshot` | SaveRandomChunks / SaveAll snapshot | The live chunk is snapshotted to the region file by a save pass. |
| `unload` | UnloadChunk into RegionFileManager | The chunk leaves the live cluster and is parked in RegionFileManager for saving. |
| `re-requested` | re-requested | A parked chunk is requested again and returns to the loaded path. |
| `region-write-cull` | region write + cull | The parked chunk is written to its region file and culled to end its lifecycle. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `ChunkProviderGenerateWorld::RequestChunk` | source | [`docs/world/chunk-providers.md`](../../../docs/world/chunk-providers.md) |
| `ChunkProviderGenerateWorld::GenerateSingleChunk` | source | [`docs/world/chunk-providers.md`](../../../docs/world/chunk-providers.md) |
| `ChunkProviderGenerateWorld::tryToDecorate` | source | [`docs/world/chunk-providers.md`](../../../docs/world/chunk-providers.md) |
| `ChunkProviderGenerateWorld::decorate` | source | [`docs/world/chunk-providers.md`](../../../docs/world/chunk-providers.md) |
| `ChunkProviderGenerateWorld::UnloadChunk` | source | [`docs/world/chunk-providers.md`](../../../docs/world/chunk-providers.md) |
| `ChunkProviderGenerateWorld::SaveRandomChunks` | source | [`docs/world/chunk-providers.md`](../../../docs/world/chunk-providers.md) |
| `ChunkProviderGenerateWorld::RebuildTerrain` | source | [`docs/world/chunk-providers.md`](../../../docs/world/chunk-providers.md) |
| `ChunkProviderGenerateWorld::OnChunkSyncedAndDecorated` | source | [`docs/world/chunk-providers.md`](../../../docs/world/chunk-providers.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- LogCurrentChunkGeneration computes extractXZ(lastGenerationStartChunk) once and discards the end-chunk extraction, so the end-chunk log line reuses the start chunk X/Z; no generation, decoration, or region-load decision changed (docs/world/chunk-providers.md lines 236-245).
- The diagnostics wrapping runs only when bClientMode is false, so the dedicated generation thread pays two monitor pairs, two UtcNow calls, and four field writes per generated chunk (docs/world/chunk-providers.md lines 223-232).

## Notes

- RequestChunk only enqueues a key and almost nothing calls it; the real demand signal is player-position streaming through ChunkManager.GetNextChunkToProvide (docs/world/chunk-providers.md lines 191-196).
- The V3.5.0 b16 diagnostics rewrite wraps GenerateSingleChunk with DiagnosticGenerationStart and DiagnosticGenerationEnd inside GenerateChunksThread on the dedicated generation thread; decoration control flow is unchanged, so the known chunk-decoration NRE remains (docs/world/chunk-providers.md lines 211-245).
