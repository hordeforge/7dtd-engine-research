# Light propagation

Generated from [`data/world/light-mesh-water-light-propagation.json`](../../data/world/light-mesh-water-light-propagation.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

A chunk needing light runs light spreading and the stock 255 downward sunlight walk, then becomes ready until a block change dirties it again.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/light-mesh-water-light-propagation)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 4 | 5 |  |

![Light propagation](../../svg/world/light-mesh-water-light-propagation.svg)

```mermaid
stateDiagram-v2
    state "NeedsLight" as s0
    state "Spreading" as s1
    state "SunColumn" as s2
    state "Ready" as s3
    [*] --> s0
    s0 --> s1: spread-request
    s1 --> s2: sun-refresh
    s2 --> s3
    s1 --> s3
    s3 --> s0: set-block-dirty
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| NeedsLight |  | initial | The chunk has NeedsLightCalculation set and waits for a light pass. |  |
| Spreading |  | normal | SpreadLight or RefreshLightAtLocalPos is propagating light through the chunk. |  |
| SunColumn |  | normal | RefreshSunlight walks the sunlight column from the stock y=255 ceiling downward. |  |
| Ready |  | normal | Light calculation is finished for the chunk and its light values can be queried. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | NeedsLight | spread-request |  | Spreading | SpreadLight or RefreshLightAtLocalPos starts the light pass in the chunk. |  | `LightProcessor::SpreadLight` `LightProcessor::RefreshLightAtLocalPos` | [`docs/world/light-mesh-water.md:24`](../../../docs/world/light-mesh-water.md#L24) |
| 1 | Spreading | sun-refresh |  | SunColumn | RefreshSunlight walks the y column starting at the stock ceiling 255. |  | `Chunk::RefreshSunlight` | [`docs/world/light-mesh-water.md:25`](../../../docs/world/light-mesh-water.md#L25) |
| 2 | SunColumn | automatic |  | Ready | The sunlight column walk completes and the chunk becomes ready. |  |  | [`docs/world/light-mesh-water.md:26`](../../../docs/world/light-mesh-water.md#L26) |
| 3 | Spreading | automatic |  | Ready | Spreading completes without a sunlight column walk and the chunk becomes ready. |  |  | [`docs/world/light-mesh-water.md:27`](../../../docs/world/light-mesh-water.md#L27) |
| 4 | Ready | set-block-dirty |  | NeedsLight | SetBlock or an injected dirty flags the ready chunk as needing light again. |  | `ChunkCluster::SetBlock` | [`docs/world/light-mesh-water.md:28`](../../../docs/world/light-mesh-water.md#L28) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `spread-request` | SpreadLight / RefreshLightAtLocalPos | A chunk in NeedsLight receives a spread or local refresh request. |
| `sun-refresh` | RefreshSunlight y walk stock from 255 | Light spreading triggers the sunlight column walk from y=255 downward. |
| `set-block-dirty` | SetBlock / inject dirties | A block change or injected dirty marks the ready chunk as needing light again. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `LightProcessor::LightChunk` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |
| `LightProcessor::SpreadLight` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |
| `LightProcessor::RefreshLightAtLocalPos` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |
| `LightProcessor::RefreshSunlightAtLocalPos` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |
| `Chunk::RefreshSunlight` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Chunk.RefreshSunlight starts its y walk at the hardcoded stock ceiling 255, and LightProcessor refresh and spread helpers use 255 or 256 (docs/world/light-mesh-water.md lines 99-107).
- MeshGeneratorMC2.calcLights calls into LightProcessor for mesh lighting, but mesh generation is client-side surface and is skipped on a headless dedicated server (docs/world/light-mesh-water.md lines 14-18 and 129-155).

## Notes

- NeedsLightCalculation is cleared when neighbor chunks are lit; IsNeighbourChunksLit fails if any non-null neighbor still has the flag (docs/world/light-mesh-water.md lines 86-91).
- Server-side light queries read the chunk chnLight channel; a missing chunk falls back to 0 for GetBlockLightValue or the ambient day or night constant for GetLightBrightness (docs/world/light-mesh-water.md lines 49-75).
- LightManager.CreateServer lazily creates the server light oracle used by stealth and sleeper disturbance queries (docs/world/light-mesh-water.md lines 35-39).
