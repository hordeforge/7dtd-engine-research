# Builder processor lifecycle

Generated from [`data/world/dynamic-mesh-builder-processor-lifecycle.json`](../../data/world/dynamic-mesh-builder-processor-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

A DynamicMeshChunkProcessor starts from Ready into one of four jobs, runs the build on its thread, and completes, previews, errors, or stops.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/dynamic-mesh-builder-processor-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 10 | 13 |  |

![Builder processor lifecycle](../../svg/world/dynamic-mesh-builder-processor-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Ready" as s0
    state "StartingExport" as s1
    state "StartingGeneration" as s2
    state "StartingRegionRegen" as s3
    state "StartingPreview" as s4
    state "Running" as s5
    state "Complete" as s6
    state "PreviewComplete" as s7
    state "Error" as s8
    state "Stopped" as s9
    [*] --> s0
    s0 --> s1: export-item
    s0 --> s2: regenerate-item
    s0 --> s3: regenerate-region
    s0 --> s4: preview-prefab
    s1 --> s5
    s2 --> s5
    s3 --> s5
    s4 --> s5
    s5 --> s6: mesh-built
    s5 --> s7: preview-built
    s5 --> s8: build-failed
    s6 --> s0: result-handled
    s5 --> s9: request-stop
    s7 --> [*]
    s8 --> [*]
    s9 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Ready |  | initial | The processor is idle and available for a new export, generation, region rebuild, or preview job. |  |
| StartingExport |  | normal | The generation thread has assigned an export item to disk bytes job. |  |
| StartingGeneration |  | normal | The generation thread has assigned a regenerate item mesh job. |  |
| StartingRegionRegen |  | normal | The generation thread has assigned a regenerate whole region job. |  |
| StartingPreview |  | normal | The generation thread has assigned a prefab preview job for the editor or client. |  |
| Running |  | normal | The processor thread is building the assigned job and the generation thread polls its status. |  |
| Complete |  | normal | The mesh bytes are built and CheckBuilders routes the result to HandleResult. |  |
| PreviewComplete |  | final | The preview mesh is built and CheckPreviews consumes the finished preview. |  |
| Error |  | final | The build failed; CleanUp runs and the processor is dropped from the pool. |  |
| Stopped |  | final | RequestStop ended the build; CleanUp runs and the processor is dropped from the pool. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Ready | export-item |  | StartingExport | The generation thread starts an export job that writes an item to disk bytes. |  |  | [`docs/world/dynamic-mesh.md:198`](../../../docs/world/dynamic-mesh.md#L198) |
| 1 | Ready | regenerate-item |  | StartingGeneration | The generation thread starts a job that regenerates one item mesh. |  |  | [`docs/world/dynamic-mesh.md:199`](../../../docs/world/dynamic-mesh.md#L199) |
| 2 | Ready | regenerate-region |  | StartingRegionRegen | The generation thread starts a job that regenerates a whole region. |  |  | [`docs/world/dynamic-mesh.md:200`](../../../docs/world/dynamic-mesh.md#L200) |
| 3 | Ready | preview-prefab |  | StartingPreview | The generation thread starts a prefab preview job for editor or client. |  |  | [`docs/world/dynamic-mesh.md:201`](../../../docs/world/dynamic-mesh.md#L201) |
| 4 | StartingExport | automatic |  | Running | The export job transitions into Running on the processor thread. |  |  | [`docs/world/dynamic-mesh.md:202`](../../../docs/world/dynamic-mesh.md#L202) |
| 5 | StartingGeneration | automatic |  | Running | The item mesh regeneration job transitions into Running on the processor thread. |  |  | [`docs/world/dynamic-mesh.md:203`](../../../docs/world/dynamic-mesh.md#L203) |
| 6 | StartingRegionRegen | automatic |  | Running | The region rebuild job transitions into Running on the processor thread. |  |  | [`docs/world/dynamic-mesh.md:204`](../../../docs/world/dynamic-mesh.md#L204) |
| 7 | StartingPreview | automatic |  | Running | The prefab preview job transitions into Running on the processor thread. |  |  | [`docs/world/dynamic-mesh.md:205`](../../../docs/world/dynamic-mesh.md#L205) |
| 8 | Running | mesh-built |  | Complete | Mesh bytes are built and CheckBuilders sees Complete, which triggers HandleResult. |  | `DynamicMeshBuilderManager::HandleResult` | [`docs/world/dynamic-mesh.md:206`](../../../docs/world/dynamic-mesh.md#L206) |
| 9 | Running | preview-built |  | PreviewComplete | The preview mesh is built and CheckPreviews consumes the PreviewComplete state. |  | `DynamicMeshBuilderManager::CheckPreviews` | [`docs/world/dynamic-mesh.md:207`](../../../docs/world/dynamic-mesh.md#L207) |
| 10 | Running | build-failed |  | Error | The build fails; CheckBuilders triggers CleanUp and removes the processor from the pool. |  | `DynamicMeshChunkProcessor::CleanUp` | [`docs/world/dynamic-mesh.md:208`](../../../docs/world/dynamic-mesh.md#L208) |
| 11 | Complete | result-handled |  | Ready | The completed result is handled and the processor is reused for later work. |  |  | [`docs/world/dynamic-mesh.md:209`](../../../docs/world/dynamic-mesh.md#L209) |
| 12 | Running | request-stop |  | Stopped | RequestStop aborts the running build; CleanUp runs and the processor is dropped from the pool. |  | `DynamicMeshChunkProcessor::RequestStop` `DynamicMeshChunkProcessor::CleanUp` | [`docs/world/dynamic-mesh.md:210`](../../../docs/world/dynamic-mesh.md#L210) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `export-item` | export item to disk bytes | The generation thread assigns an export job that writes an item to disk bytes. |
| `regenerate-item` | regenerate item mesh | The generation thread assigns a mesh regeneration job for one item. |
| `regenerate-region` | regenerate a whole region | The generation thread assigns a rebuild job for a whole region. |
| `preview-prefab` | prefab preview (editor/client) | The generation thread assigns a prefab preview job for editor or client use. |
| `mesh-built` | mesh bytes built -> HandleResult | The processor finishes building mesh bytes and CheckBuilders routes Complete to HandleResult. |
| `preview-built` | preview built -> CheckPreviews | The processor finishes building a preview and CheckPreviews collects it. |
| `build-failed` | build failed -> CleanUp + drop | The build fails and CheckBuilders calls CleanUp and drops the processor from the pool. |
| `request-stop` | RequestStop -> CleanUp + drop | RequestStop aborts the running build, and CleanUp drops the processor from the pool. |
| `result-handled` | result handled, processor reused | HandleResult finishes the completed build and the processor returns to Ready for reuse. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `DynamicMeshBuilderManager::CheckBuilders` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshBuilderManager::HandleResult` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshBuilderManager::CheckPreviews` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshChunkProcessor::RequestStop` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshChunkProcessor::CleanUp` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- On a dedicated server HandleResult caches produced DyMeshData bytes rather than instantiating a renderable Unity Mesh; the item key is surfaced to the main thread through ReadyForCollection for sending (docs/world/dynamic-mesh.md lines 213-216).
- Three terminal diagram states (PreviewComplete, Error, Stopped) have no outgoing edge; Complete returns to Ready only because the processor is reused after HandleResult (docs/world/dynamic-mesh.md lines 206-211).

## Notes

- DynamicMeshChunkProcessor.Status is the DynamicMeshBuilderStatus enum; the generation thread advances a processor from Ready into one of four start states, waits while Running, and reacts to Complete, PreviewComplete, Stopped, and Error in CheckBuilders (docs/world/dynamic-mesh.md lines 187-193).
- The V3.4.0 b10 subsystem is inert: no world-start path calls DynamicMeshManager.Init, prefs 203-209 are no longer loaded at world start, and the manager starts only from the Dynamic mesh console command, the pref hook, or a possible scene Awake (docs/world/dynamic-mesh.md lines 456-554).
