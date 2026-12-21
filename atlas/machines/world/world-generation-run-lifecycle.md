# Coroutine driver and worker task

Generated from [`data/world/world-generation-run-lifecycle.json`](../../data/world/world-generation-run-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

WorldBuilder.GenerateFromServer drives RWG init, the worker GenerateTask poll loop, serialization, save writing, cleanup, and the faulted or canceled paths.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/world-generation-run-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 8 | 12 |  |

![Coroutine driver and worker task](../../svg/world/world-generation-run-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Init" as s0
    state "Generating" as s1
    state "Faulted" as s2
    state "Canceled" as s3
    state "Serializing" as s4
    state "Saving" as s5
    state "CleaningUp" as s6
    state "Finished" as s7
    [*] --> s0
    s0 --> s1: task-start
    s1 --> s1: poll
    s1 --> s2: task-faulted
    s1 --> s3: cancel-requested
    s1 --> s4: task-completed
    s4 --> s4: serialize-buffer
    s4 --> s5: buffers-done
    s5 --> s5: write-task
    s5 --> s6: save-logged
    s2 --> s6
    s3 --> s6
    s6 --> s7: cleanup-complete
    s7 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Init |  | initial | GenerateFromServer enters GenerateData and runs Init, stamp loading, and seed setup. |  |
| Generating |  | normal | The GenerateTask worker runs the pipeline while the driver polls and forwards messages. |  |
| Faulted |  | normal | The worker task faulted; the failure is logged and IsCanceled is set. |  |
| Canceled |  | normal | The UI cancel path set IsCanceled; the worker returns at the next stage boundary. |  |
| Serializing |  | normal | SerializeData runs one task per output buffer to produce generated world artifacts. |  |
| Saving |  | normal | SaveData creates the world directory and writes the output files. |  |
| CleaningUp |  | normal | Cleanup disposes buffers, calls Data.Cleanup, clears stamps, and sets IsFinished to true. |  |
| Finished |  | final | IsFinished is true and the GameWorld preference is set for the server world load. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Init | task-start |  | Generating | GenerateData creates and starts Task(GenerateTask) after Init finishes. |  | `WorldGenerationEngineFinal.WorldBuilder::GenerateTask` | [`docs/world/world-generation.md:1601`](../../../docs/world/world-generation.md#L1601) |
| 1 | Generating | poll |  | Generating | The driver waits 0.1 seconds and runs TaskMessageUpdate while the worker task runs. |  |  | [`docs/world/world-generation.md:1602`](../../../docs/world/world-generation.md#L1602) |
| 2 | Generating | task-faulted |  | Faulted | When task.IsFaulted is true, the driver logs the failure and sets IsCanceled. |  |  | [`docs/world/world-generation.md:1603`](../../../docs/world/world-generation.md#L1603) |
| 3 | Generating | cancel-requested |  | Canceled | IsCanceled enters the UI cancel path, which never occurs on a dedicated server. |  |  | [`docs/world/world-generation.md:1604`](../../../docs/world/world-generation.md#L1604) |
| 4 | Generating | task-completed |  | Serializing | When task.IsCompleted is true, the driver collects garbage and yields SerializeData. |  | `WorldGenerationEngineFinal.WorldBuilder::SerializeData` | [`docs/world/world-generation.md:1605`](../../../docs/world/world-generation.md#L1605) |
| 5 | Serializing | serialize-buffer |  | Serializing | Serialization runs one Task per output buffer and messages list pending outputs. |  |  | [`docs/world/world-generation.md:1606`](../../../docs/world/world-generation.md#L1606) |
| 6 | Serializing | buffers-done |  | Saving | When all buffers are done, the driver yields SaveData. |  | `WorldGenerationEngineFinal.WorldBuilder::SaveData` | [`docs/world/world-generation.md:1607`](../../../docs/world/world-generation.md#L1607) |
| 7 | Saving | write-task |  | Saving | SaveData creates the output directory and runs per-file write tasks. |  |  | [`docs/world/world-generation.md:1608`](../../../docs/world/world-generation.md#L1608) |
| 8 | Saving | save-logged |  | CleaningUp | The save pass logs RWG SaveData in {s} and moves on to cleanup. |  |  | [`docs/world/world-generation.md:1609`](../../../docs/world/world-generation.md#L1609) |
| 9 | Faulted | automatic |  | CleaningUp | After a fault, the driver still runs the shared cleanup path. |  |  | [`docs/world/world-generation.md:1610`](../../../docs/world/world-generation.md#L1610) |
| 10 | Canceled | automatic |  | CleaningUp | After cancellation, the worker exits at a stage boundary and cleanup runs. |  |  | [`docs/world/world-generation.md:1611`](../../../docs/world/world-generation.md#L1611) |
| 11 | CleaningUp | cleanup-complete |  | Finished | Cleanup disposes buffers, calls Data.Cleanup, clears stamps, and sets IsFinished true. |  | `WorldGenerationEngineFinal.WorldBuilder::Cleanup` | [`docs/world/world-generation.md:1612`](../../../docs/world/world-generation.md#L1612) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `task-start` | Task(GenerateTask).Start() | GenerateData starts the GenerateTask worker on a thread-pool task after Init. |
| `poll` | poll 0.1 s + TaskMessageUpdate | The driver yields WaitForSeconds 0.1 and pushes the worker taskMessage through TaskMessageUpdate. |
| `task-faulted` | task.IsFaulted -> log + IsCanceled | The worker task faults, so the driver logs the failure and sets IsCanceled. |
| `cancel-requested` | IsCanceled (UI cancel, server never) | Cancellation was requested; this is the UI cancel path and never happens on a server. |
| `task-completed` | task.IsCompleted -> GC collect | The worker task completes and the driver runs GCUtils.UnloadAndCollectCo. |
| `serialize-buffer` | one Task per output buffer, message lists pending outputs | SerializeData runs one Task per output buffer while messages list pending outputs. |
| `buffers-done` | all buffers done -> SaveData | All output buffers finish serializing and the driver yields SaveData. |
| `write-task` | CreateDirectory + write tasks | SaveData creates the output directory and runs per-file write tasks. |
| `save-logged` | RWG SaveData in {s} logged | The save pass logs RWG SaveData in {s} and moves to cleanup. |
| `cleanup-complete` | Cleanup: dispose buffers, Data.Cleanup, ClearStamps, IsFinished = true | Cleanup disposes buffers, calls Data.Cleanup, clears stamps, and sets IsFinished true. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `WorldGenerationEngineFinal.WorldBuilder::GenerateFromServer` | source | [`docs/world/world-generation.md`](../../../docs/world/world-generation.md) |
| `WorldGenerationEngineFinal.WorldBuilder::GenerateData` | source | [`docs/world/world-generation.md`](../../../docs/world/world-generation.md) |
| `WorldGenerationEngineFinal.WorldBuilder::GenerateTask` | source | [`docs/world/world-generation.md`](../../../docs/world/world-generation.md) |
| `WorldGenerationEngineFinal.WorldBuilder::SerializeData` | source | [`docs/world/world-generation.md`](../../../docs/world/world-generation.md) |
| `WorldGenerationEngineFinal.WorldBuilder::SaveData` | source | [`docs/world/world-generation.md`](../../../docs/world/world-generation.md) |
| `WorldGenerationEngineFinal.WorldBuilder::Cleanup` | source | [`docs/world/world-generation.md`](../../../docs/world/world-generation.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Canceled is the UI cancel path only; a dedicated server never cancels RWG generation (docs/world/world-generation.md line 1604).
- The V3.5.0 b16 known runtime chunk-decoration NRE remains in the shipped server DLL with no RWG or decoration control-flow change; a fresh Navezgane run with observers did not reproduce it (docs/world/world-generation.md lines 1893-1917).

## Notes

- GenerateFromServer is a Unity coroutine on the main thread that starts totalMS, yields GenerateData, yields SaveData with promptMode Off, and then calls Cleanup (docs/world/world-generation.md lines 1563-1565).
- On a dedicated server the worker progress messages are dropped because SetMessage logs only when logToConsole is true, while progress messages still drive the client preview window (docs/world/world-generation.md lines 1587-1595).
- Fault propagation from nested tasks goes through ThrowIfTaskFaulted, which rethrows on the worker and the driver converts to Faulted (docs/world/world-generation.md lines 1625-1626).
