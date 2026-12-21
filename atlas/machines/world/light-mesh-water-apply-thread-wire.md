# Apply thread and wire

Generated from [`data/world/light-mesh-water-apply-thread-wire.json`](../../data/world/light-mesh-water-apply-thread-wire.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

The water apply worker thread waits for changes, writes changed voxels into chunks, sends NetPackageWaterSimChunkUpdate, and clears InProgressWaterSim.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/light-mesh-water-apply-thread-wire)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| sequence | 2 (Feature) | 7 | 7 |  |

![Apply thread and wire](../../svg/world/light-mesh-water-apply-thread-wire.svg)

```mermaid
stateDiagram-v2
    state "WaitWork" as s0
    state "Apply" as s1
    state "WriteChunk" as s2
    state "NetSend" as s3
    state "ClearFlag" as s4
    state "Sleep" as s5
    state "Terminated" as s6
    [*] --> s0
    s0 --> s1: change-found
    s0 --> s5: no-work
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s0
    s0 --> s6: termination-requested
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| WaitWork |  | initial | The apply worker waits for TryFindChangeToApply to return a pending chunk change. |  |
| Apply |  | normal | ApplyChanges processes the chunk change and prepares its send package. |  |
| WriteChunk |  | normal | Chunk.SetWaterSimUpdate writes each changed voxel into the chunk water channel. |  |
| NetSend |  | normal | NetPackageWaterSimChunkUpdate carries the changed voxels to nearby clients. |  |
| ClearFlag |  | normal | InProgressWaterSim is cleared for the chunk after the update is handled. |  |
| Sleep |  | normal | The worker has no work and returns 15 milliseconds from ThreadLoop. |  |
| Terminated |  | final | TerminationRequested ended the water apply worker thread. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | WaitWork | change-found |  | Apply | TryFindChangeToApply finds a pending change and ApplyChanges begins processing it. |  | `WaterSimulationApplyChanges::TryFindChangeToApply` `WaterSimulationApplyChanges::ApplyChanges` | [`docs/world/light-mesh-water.md:334`](../../../docs/world/light-mesh-water.md#L334) |
| 1 | WaitWork | no-work |  | Sleep | With no work found, ThreadLoop returns 15 milliseconds to sleep. |  |  | [`docs/world/light-mesh-water.md:335`](../../../docs/world/light-mesh-water.md#L335) |
| 2 | Apply | automatic |  | WriteChunk | ApplyChanges writes each changed voxel through Chunk.SetWaterSimUpdate. |  | `Chunk::SetWaterSimUpdate` | [`docs/world/light-mesh-water.md:336`](../../../docs/world/light-mesh-water.md#L336) |
| 3 | WriteChunk | automatic |  | NetSend | The written voxel changes are collected into NetPackageWaterSimChunkUpdate and sent. |  | `WaterSimulationApplyChanges::SendUpdateToClients` | [`docs/world/light-mesh-water.md:337`](../../../docs/world/light-mesh-water.md#L337) |
| 4 | NetSend | automatic |  | ClearFlag | After the network update, InProgressWaterSim is set false for the chunk. |  |  | [`docs/world/light-mesh-water.md:338`](../../../docs/world/light-mesh-water.md#L338) |
| 5 | ClearFlag | automatic |  | WaitWork | The worker clears the flag and returns to waiting for the next change. |  |  | [`docs/world/light-mesh-water.md:339`](../../../docs/world/light-mesh-water.md#L339) |
| 6 | WaitWork | termination-requested |  | Terminated | The worker checks TerminationRequested and exits the loop to end the thread. |  |  | [`docs/world/light-mesh-water.md:340`](../../../docs/world/light-mesh-water.md#L340) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `change-found` | TryFindChangeToApply | The apply worker finds a queued water change and enters the apply stage. |
| `no-work` | no work (return 15) | The worker finds no queued water change and returns 15 milliseconds to sleep. |
| `termination-requested` | TerminationRequested | The worker thread sees TerminationRequested and leaves the apply loop. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `WaterSimulationApplyChanges::ThreadLoop` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |
| `WaterSimulationApplyChanges::ApplyChanges` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |
| `WaterSimulationApplyChanges::TryFindChangeToApply` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |
| `WaterSimulationApplyChanges::SendUpdateToClients` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |
| `Chunk::SetWaterSimUpdate` | source | [`docs/world/light-mesh-water.md`](../../../docs/world/light-mesh-water.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The diagram has no outgoing edge from Sleep; the worker returns 15 milliseconds from ThreadLoop and would re-enter WaitWork on the next loop pass, which the drawn diagram omits (docs/world/light-mesh-water.md lines 332-341).
- Chunk.SetWaterSimUpdate refuses flow into non-flow-through blocks and fires HandleWaterLevelChanged when the water mass changes (docs/world/light-mesh-water.md lines 343-351).

## Notes

- ApplyChanges also marks the chunk and its four neighbors NeedsRegenerationOrBits and adds a NetPackageMeasure sample after FinalizeSend and SendUpdateToClients (docs/world/light-mesh-water.md lines 343-349).
- The client and listen path re-enters the same GetChangeWriter and RecordChange queue through NetPackageWaterSimChunkUpdate.ProcessPackage, so remote updates merge into this apply queue (docs/world/light-mesh-water.md line 364).
- Evaporation is separate: WaterEvaporationManager schedules block updates that change water through the normal ticker rather than calling WaterSimulationNative jobs directly (docs/world/light-mesh-water.md lines 386-393).
