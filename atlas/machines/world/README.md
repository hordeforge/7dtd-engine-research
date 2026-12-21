# world state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

13 machines, 104 states, 143 transitions. 16 of 16 corpus documents ruled on.

## Hierarchy

- [World slice dispatcher](world-overview.md) (dispatcher, level 1, 13 states)
  - [Apply thread and wire](light-mesh-water-apply-thread-wire.md) (sequence, level 2, 7 states)
  - [Block trigger firing](block-shapes-trigger-firing.md) (fsm, level 2, 3 states)
  - [Builder processor lifecycle](dynamic-mesh-builder-processor-lifecycle.md) (lifecycle, level 2, 10 states)
  - [Chunk dirty and mesh regeneration cycle](world-chunks-dirty-mesh-cycle.md) (lifecycle, level 2, 5 states)
  - [Chunk progress flags](world-chunks-progress-flags-lifecycle.md) (flags, level 2, 11 states)
  - [Chunk provider lifecycle](chunk-providers-lifecycle.md) (lifecycle, level 2, 8 states)
  - [Coroutine driver and worker task](world-generation-run-lifecycle.md) (lifecycle, level 2, 8 states)
  - [Damage, upgrade, and downgrade lifecycle](blocks-damage-upgrade-downgrade-lifecycle.md) (fsm, level 2, 9 states)
  - [Light propagation](light-mesh-water-light-propagation.md) (fsm, level 2, 4 states)
  - [SaveDataUtils lifecycle: manager and prefs selection](save-persistence-savedatautils-lifecycle.md) (lifecycle, level 2, 10 states)
  - [The server send loop](dynamic-mesh-server-send-loop.md) (protocol, level 2, 9 states)
  - [World save state machine (managed)](save-region-world-save-lifecycle.md) (fsm, level 2, 7 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [Apply thread and wire](light-mesh-water-apply-thread-wire.md) | sequence | 2 | 7 | 7 | source | The water apply worker thread waits for changes, writes changed voxels into chunks, sends NetPackageWaterSimChunkUpdate, and clears InProgressWaterSim. |
| [Block trigger firing](block-shapes-trigger-firing.md) | fsm | 2 | 3 | 3 | source | BlockTrigger.OnTriggered latches the pulsed channel, evaluates the OR or AND channel combination, and fires the block callback when the combination is satisfied. |
| [Builder processor lifecycle](dynamic-mesh-builder-processor-lifecycle.md) | lifecycle | 2 | 10 | 13 | source | A DynamicMeshChunkProcessor starts from Ready into one of four jobs, runs the build on its thread, and completes, previews, errors, or stops. |
| [Chunk dirty and mesh regeneration cycle](world-chunks-dirty-mesh-cycle.md) | lifecycle | 2 | 5 | 7 | source | A clean chunk becomes dirty on SetBlock, branches through lighting or stability into mesh regeneration, or returns clean on a raw write. |
| [Chunk progress flags](world-chunks-progress-flags-lifecycle.md) | flags | 2 | 11 | 15 | source | A conceptual chunk lifecycle walks queue to ready, dirty relight or restab, save, network send, and unload across stock InProgress progress flags. |
| [Chunk provider lifecycle](chunk-providers-lifecycle.md) | lifecycle | 2 | 8 | 12 | source | A chunk moves from queue or region load through generation, decoration, and live use, then saves, parks in RegionFileManager, and is eventually culled. |
| [Coroutine driver and worker task](world-generation-run-lifecycle.md) | lifecycle | 2 | 8 | 12 | source | WorldBuilder.GenerateFromServer drives RWG init, the worker GenerateTask poll loop, serialization, save writing, cleanup, and the faulted or canceled paths. |
| [Damage, upgrade, and downgrade lifecycle](blocks-damage-upgrade-downgrade-lifecycle.md) | fsm | 2 | 9 | 13 | source | OnBlockDamaged applies damage or repair to a block voxel and branches on the new damage total, upgrading, keeping, downgrading, or destroying the block. |
| [Light propagation](light-mesh-water-light-propagation.md) | fsm | 2 | 4 | 5 | source | A chunk needing light runs light spreading and the stock 255 downward sunlight walk, then becomes ready until a block change dirties it again. |
| [SaveDataUtils lifecycle: manager and prefs selection](save-persistence-savedatautils-lifecycle.md) | lifecycle | 2 | 10 | 12 | source | The SaveDataUtils InitStatic coroutine selects the save manager from the platform provider and then picks the file or Unity prefs implementation. |
| [The server send loop](dynamic-mesh-server-send-loop.md) | protocol | 2 | 9 | 10 | source | A changed dynamic mesh item is queued, built by the processor pool, collected on the main thread, and streamed to clients through acked sync requests. |
| [World save state machine (managed)](save-region-world-save-lifecycle.md) | fsm | 2 | 7 | 10 | source | WorldState save and load run through SetFrom or load setup, a locked SaveLoad stream, and a running or failed outcome on the dedicated server. |
| [World slice dispatcher](world-overview.md) | dispatcher | 1 | 13 | 24 | source | Slice dispatcher for world: routes from idle into each world state machine and returns to idle when that machine completes. |
