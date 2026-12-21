# World slice dispatcher

Generated from [`data/world/world-overview.json`](../../data/world/world-overview.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md)

Slice dispatcher for world: routes from idle into each world state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/world-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 13 | 24 |  |

![World slice dispatcher](../../svg/world/world-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "Block trigger firing" as s1
    state "Damage, upgrade, and downgrade lifecycle" as s2
    state "Chunk provider lifecycle" as s3
    state "Builder processor lifecycle" as s4
    state "The server send loop" as s5
    state "Apply thread and wire" as s6
    state "Light propagation" as s7
    state "SaveDataUtils lifecycle∶ manager and prefs selection" as s8
    state "World save state machine (managed)" as s9
    state "Chunk dirty and mesh regeneration cycle" as s10
    state "Chunk progress flags" as s11
    state "Coroutine driver and worker task" as s12
    [*] --> s0
    s0 --> s1: to-block-shapes-trigger-firing
    s1 --> s0: done
    s0 --> s2: to-blocks-damage-upgrade-downgrade-lifecycle
    s2 --> s0: done
    s0 --> s3: to-chunk-providers-lifecycle
    s3 --> s0: done
    s0 --> s4: to-dynamic-mesh-builder-processor-lifecycle
    s4 --> s0: done
    s0 --> s5: to-dynamic-mesh-server-send-loop
    s5 --> s0: done
    s0 --> s6: to-light-mesh-water-apply-thread-wire
    s6 --> s0: done
    s0 --> s7: to-light-mesh-water-light-propagation
    s7 --> s0: done
    s0 --> s8: to-save-persistence-savedatautils-lifecycle
    s8 --> s0: done
    s0 --> s9: to-save-region-world-save-lifecycle
    s9 --> s0: done
    s0 --> s10: to-world-chunks-dirty-mesh-cycle
    s10 --> s0: done
    s0 --> s11: to-world-chunks-progress-flags-lifecycle
    s11 --> s0: done
    s0 --> s12: to-world-generation-run-lifecycle
    s12 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| Block trigger firing |  | normal | BlockTrigger.OnTriggered latches the pulsed channel, evaluates the OR or AND channel combination, and fires the block callback when the combination is satisfied. | [Block trigger firing](block-shapes-trigger-firing.md) |
| Damage, upgrade, and downgrade lifecycle |  | normal | OnBlockDamaged applies damage or repair to a block voxel and branches on the new damage total, upgrading, keeping, downgrading, or destroying the block. | [Damage, upgrade, and downgrade lifecycle](blocks-damage-upgrade-downgrade-lifecycle.md) |
| Chunk provider lifecycle |  | normal | A chunk moves from queue or region load through generation, decoration, and live use, then saves, parks in RegionFileManager, and is eventually culled. | [Chunk provider lifecycle](chunk-providers-lifecycle.md) |
| Builder processor lifecycle |  | normal | A DynamicMeshChunkProcessor starts from Ready into one of four jobs, runs the build on its thread, and completes, previews, errors, or stops. | [Builder processor lifecycle](dynamic-mesh-builder-processor-lifecycle.md) |
| The server send loop |  | normal | A changed dynamic mesh item is queued, built by the processor pool, collected on the main thread, and streamed to clients through acked sync requests. | [The server send loop](dynamic-mesh-server-send-loop.md) |
| Apply thread and wire |  | normal | The water apply worker thread waits for changes, writes changed voxels into chunks, sends NetPackageWaterSimChunkUpdate, and clears InProgressWaterSim. | [Apply thread and wire](light-mesh-water-apply-thread-wire.md) |
| Light propagation |  | normal | A chunk needing light runs light spreading and the stock 255 downward sunlight walk, then becomes ready until a block change dirties it again. | [Light propagation](light-mesh-water-light-propagation.md) |
| SaveDataUtils lifecycle: manager and prefs selection |  | normal | The SaveDataUtils InitStatic coroutine selects the save manager from the platform provider and then picks the file or Unity prefs implementation. | [SaveDataUtils lifecycle: manager and prefs selection](save-persistence-savedatautils-lifecycle.md) |
| World save state machine (managed) |  | normal | WorldState save and load run through SetFrom or load setup, a locked SaveLoad stream, and a running or failed outcome on the dedicated server. | [World save state machine (managed)](save-region-world-save-lifecycle.md) |
| Chunk dirty and mesh regeneration cycle |  | normal | A clean chunk becomes dirty on SetBlock, branches through lighting or stability into mesh regeneration, or returns clean on a raw write. | [Chunk dirty and mesh regeneration cycle](world-chunks-dirty-mesh-cycle.md) |
| Chunk progress flags |  | normal | A conceptual chunk lifecycle walks queue to ready, dirty relight or restab, save, network send, and unload across stock InProgress progress flags. | [Chunk progress flags](world-chunks-progress-flags-lifecycle.md) |
| Coroutine driver and worker task |  | normal | WorldBuilder.GenerateFromServer drives RWG init, the worker GenerateTask poll loop, serialization, save writing, cleanup, and the faulted or canceled paths. | [Coroutine driver and worker task](world-generation-run-lifecycle.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-block-shapes-trigger-firing |  | Block trigger firing | Route from idle into the block-shapes-trigger-firing machine. |  |  | [`docs/world/block-shapes.md:874`](../../../docs/world/block-shapes.md#L874) |
| 1 | Block trigger firing | done |  | Idle | The block-shapes-trigger-firing machine completes and returns control to idle. |  |  | [`docs/world/block-shapes.md:874`](../../../docs/world/block-shapes.md#L874) |
| 2 | Idle | to-blocks-damage-upgrade-downgrade-lifecycle |  | Damage, upgrade, and downgrade lifecycle | Route from idle into the blocks-damage-upgrade-downgrade-lifecycle machine. |  |  | [`docs/world/blocks.md:765`](../../../docs/world/blocks.md#L765) |
| 3 | Damage, upgrade, and downgrade lifecycle | done |  | Idle | The blocks-damage-upgrade-downgrade-lifecycle machine completes and returns control to idle. |  |  | [`docs/world/blocks.md:765`](../../../docs/world/blocks.md#L765) |
| 4 | Idle | to-chunk-providers-lifecycle |  | Chunk provider lifecycle | Route from idle into the chunk-providers-lifecycle machine. |  |  | [`docs/world/chunk-providers.md:596`](../../../docs/world/chunk-providers.md#L596) |
| 5 | Chunk provider lifecycle | done |  | Idle | The chunk-providers-lifecycle machine completes and returns control to idle. |  |  | [`docs/world/chunk-providers.md:596`](../../../docs/world/chunk-providers.md#L596) |
| 6 | Idle | to-dynamic-mesh-builder-processor-lifecycle |  | Builder processor lifecycle | Route from idle into the dynamic-mesh-builder-processor-lifecycle machine. |  |  | [`docs/world/dynamic-mesh.md:198`](../../../docs/world/dynamic-mesh.md#L198) |
| 7 | Builder processor lifecycle | done |  | Idle | The dynamic-mesh-builder-processor-lifecycle machine completes and returns control to idle. |  |  | [`docs/world/dynamic-mesh.md:198`](../../../docs/world/dynamic-mesh.md#L198) |
| 8 | Idle | to-dynamic-mesh-server-send-loop |  | The server send loop | Route from idle into the dynamic-mesh-server-send-loop machine. |  |  | [`docs/world/dynamic-mesh.md:410`](../../../docs/world/dynamic-mesh.md#L410) |
| 9 | The server send loop | done |  | Idle | The dynamic-mesh-server-send-loop machine completes and returns control to idle. |  |  | [`docs/world/dynamic-mesh.md:410`](../../../docs/world/dynamic-mesh.md#L410) |
| 10 | Idle | to-light-mesh-water-apply-thread-wire |  | Apply thread and wire | Route from idle into the light-mesh-water-apply-thread-wire machine. |  |  | [`docs/world/light-mesh-water.md:334`](../../../docs/world/light-mesh-water.md#L334) |
| 11 | Apply thread and wire | done |  | Idle | The light-mesh-water-apply-thread-wire machine completes and returns control to idle. |  |  | [`docs/world/light-mesh-water.md:334`](../../../docs/world/light-mesh-water.md#L334) |
| 12 | Idle | to-light-mesh-water-light-propagation |  | Light propagation | Route from idle into the light-mesh-water-light-propagation machine. |  |  | [`docs/world/light-mesh-water.md:24`](../../../docs/world/light-mesh-water.md#L24) |
| 13 | Light propagation | done |  | Idle | The light-mesh-water-light-propagation machine completes and returns control to idle. |  |  | [`docs/world/light-mesh-water.md:24`](../../../docs/world/light-mesh-water.md#L24) |
| 14 | Idle | to-save-persistence-savedatautils-lifecycle |  | SaveDataUtils lifecycle: manager and prefs selection | Route from idle into the save-persistence-savedatautils-lifecycle machine. |  |  | [`docs/world/save-persistence.md:222`](../../../docs/world/save-persistence.md#L222) |
| 15 | SaveDataUtils lifecycle: manager and prefs selection | done |  | Idle | The save-persistence-savedatautils-lifecycle machine completes and returns control to idle. |  |  | [`docs/world/save-persistence.md:222`](../../../docs/world/save-persistence.md#L222) |
| 16 | Idle | to-save-region-world-save-lifecycle |  | World save state machine (managed) | Route from idle into the save-region-world-save-lifecycle machine. |  |  | [`docs/world/save-region.md:89`](../../../docs/world/save-region.md#L89) |
| 17 | World save state machine (managed) | done |  | Idle | The save-region-world-save-lifecycle machine completes and returns control to idle. |  |  | [`docs/world/save-region.md:89`](../../../docs/world/save-region.md#L89) |
| 18 | Idle | to-world-chunks-dirty-mesh-cycle |  | Chunk dirty and mesh regeneration cycle | Route from idle into the world-chunks-dirty-mesh-cycle machine. |  |  | [`docs/world/world-chunks.md:1048`](../../../docs/world/world-chunks.md#L1048) |
| 19 | Chunk dirty and mesh regeneration cycle | done |  | Idle | The world-chunks-dirty-mesh-cycle machine completes and returns control to idle. |  |  | [`docs/world/world-chunks.md:1048`](../../../docs/world/world-chunks.md#L1048) |
| 20 | Idle | to-world-chunks-progress-flags-lifecycle |  | Chunk progress flags | Route from idle into the world-chunks-progress-flags-lifecycle machine. |  |  | [`docs/world/world-chunks.md:663`](../../../docs/world/world-chunks.md#L663) |
| 21 | Chunk progress flags | done |  | Idle | The world-chunks-progress-flags-lifecycle machine completes and returns control to idle. |  |  | [`docs/world/world-chunks.md:663`](../../../docs/world/world-chunks.md#L663) |
| 22 | Idle | to-world-generation-run-lifecycle |  | Coroutine driver and worker task | Route from idle into the world-generation-run-lifecycle machine. |  |  | [`docs/world/world-generation.md:1601`](../../../docs/world/world-generation.md#L1601) |
| 23 | Coroutine driver and worker task | done |  | Idle | The world-generation-run-lifecycle machine completes and returns control to idle. |  |  | [`docs/world/world-generation.md:1601`](../../../docs/world/world-generation.md#L1601) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-block-shapes-trigger-firing` | Start Block trigger firing | The dispatcher routes into the block-shapes-trigger-firing state machine. |
| `to-blocks-damage-upgrade-downgrade-lifecycle` | Start Damage, upgrade, and downgrade lifecycle | The dispatcher routes into the blocks-damage-upgrade-downgrade-lifecycle state machine. |
| `to-chunk-providers-lifecycle` | Start Chunk provider lifecycle | The dispatcher routes into the chunk-providers-lifecycle state machine. |
| `to-dynamic-mesh-builder-processor-lifecycle` | Start Builder processor lifecycle | The dispatcher routes into the dynamic-mesh-builder-processor-lifecycle state machine. |
| `to-dynamic-mesh-server-send-loop` | Start The server send loop | The dispatcher routes into the dynamic-mesh-server-send-loop state machine. |
| `to-light-mesh-water-apply-thread-wire` | Start Apply thread and wire | The dispatcher routes into the light-mesh-water-apply-thread-wire state machine. |
| `to-light-mesh-water-light-propagation` | Start Light propagation | The dispatcher routes into the light-mesh-water-light-propagation state machine. |
| `to-save-persistence-savedatautils-lifecycle` | Start SaveDataUtils lifecycle: manager and prefs selection | The dispatcher routes into the save-persistence-savedatautils-lifecycle state machine. |
| `to-save-region-world-save-lifecycle` | Start World save state machine (managed) | The dispatcher routes into the save-region-world-save-lifecycle state machine. |
| `to-world-chunks-dirty-mesh-cycle` | Start Chunk dirty and mesh regeneration cycle | The dispatcher routes into the world-chunks-dirty-mesh-cycle state machine. |
| `to-world-chunks-progress-flags-lifecycle` | Start Chunk progress flags | The dispatcher routes into the world-chunks-progress-flags-lifecycle state machine. |
| `to-world-generation-run-lifecycle` | Start Coroutine driver and worker task | The dispatcher routes into the world-generation-run-lifecycle state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `BlockTrigger::OnTriggered` | source | [`docs/world/block-shapes.md`](../../../docs/world/block-shapes.md) |

## Sub-machines

- [Apply thread and wire](light-mesh-water-apply-thread-wire.md) · The water apply worker thread waits for changes, writes changed voxels into chunks, sends NetPackageWaterSimChunkUpdate, and clears InProgressWaterSim.
- [Block trigger firing](block-shapes-trigger-firing.md) · BlockTrigger.OnTriggered latches the pulsed channel, evaluates the OR or AND channel combination, and fires the block callback when the combination is satisfied.
- [Builder processor lifecycle](dynamic-mesh-builder-processor-lifecycle.md) · A DynamicMeshChunkProcessor starts from Ready into one of four jobs, runs the build on its thread, and completes, previews, errors, or stops.
- [Chunk dirty and mesh regeneration cycle](world-chunks-dirty-mesh-cycle.md) · A clean chunk becomes dirty on SetBlock, branches through lighting or stability into mesh regeneration, or returns clean on a raw write.
- [Chunk progress flags](world-chunks-progress-flags-lifecycle.md) · A conceptual chunk lifecycle walks queue to ready, dirty relight or restab, save, network send, and unload across stock InProgress progress flags.
- [Chunk provider lifecycle](chunk-providers-lifecycle.md) · A chunk moves from queue or region load through generation, decoration, and live use, then saves, parks in RegionFileManager, and is eventually culled.
- [Coroutine driver and worker task](world-generation-run-lifecycle.md) · WorldBuilder.GenerateFromServer drives RWG init, the worker GenerateTask poll loop, serialization, save writing, cleanup, and the faulted or canceled paths.
- [Damage, upgrade, and downgrade lifecycle](blocks-damage-upgrade-downgrade-lifecycle.md) · OnBlockDamaged applies damage or repair to a block voxel and branches on the new damage total, upgrading, keeping, downgrading, or destroying the block.
- [Light propagation](light-mesh-water-light-propagation.md) · A chunk needing light runs light spreading and the stock 255 downward sunlight walk, then becomes ready until a block change dirties it again.
- [SaveDataUtils lifecycle: manager and prefs selection](save-persistence-savedatautils-lifecycle.md) · The SaveDataUtils InitStatic coroutine selects the save manager from the platform provider and then picks the file or Unity prefs implementation.
- [The server send loop](dynamic-mesh-server-send-loop.md) · A changed dynamic mesh item is queued, built by the processor pool, collected on the main thread, and streamed to clients through acked sync requests.
- [World save state machine (managed)](save-region-world-save-lifecycle.md) · WorldState save and load run through SetFrom or load setup, a locked SaveLoad stream, and a running or failed outcome on the dedicated server.
