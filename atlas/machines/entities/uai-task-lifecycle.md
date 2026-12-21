# updateAction and the ActionData flags

Generated from [`data/entities/uai-task-lifecycle.json`](../../data/entities/uai-task-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

UAIBase.updateAction drives an action task list through Init, Start, per-pulse Update, Stop, and Reset, advancing TaskIndex one task per finished step until the last task clears Action or chooseAction preempts it.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/uai-task-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 7 | 10 | `ActionData flags and TaskIndex` |

![updateAction and the ActionData flags](../../svg/entities/uai-task-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "No action" as s0
    state "Selected" as s1
    state "Initialized" as s2
    state "Executing" as s3
    state "Stopped" as s4
    state "Next task" as s5
    state "Preempted" as s6
    [*] --> s0
    s0 --> s1: action-chosen
    s1 --> s2: pulse-init
    s2 --> s3: start-task
    s3 --> s3: update-pulse
    s3 --> s4: task-stops
    s4 --> s5: task-reset
    s5 --> s2: next-task-exists
    s4 --> s0: last-task-done
    s3 --> s6: action-switched
    s6 --> s1: new-action-selected
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| No action |  | initial | Action is null and the entity idles until chooseAction selects one. |  |
| Selected |  | normal | chooseAction stored Action, Target, and TaskIndex 0. |  |
| Initialized |  | normal | task.Init ran once and cleared Started and Executing. |  |
| Executing |  | normal | Started and Executing are set and task.Update runs each pulse. |  |
| Stopped |  | normal | The task called Stop, clearing Executing until the next pulse resets it. |  |
| Next task |  | normal | TaskIndex advanced within the task list and the next task is pending. |  |
| Preempted |  | normal | chooseAction switched actions and stopped and reset the old task. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | No action | action-chosen |  | Selected | chooseAction stores Action, Target, and TaskIndex 0 in ActionData. |  |  | [`docs/entities/uai.md:235`](../../../docs/entities/uai.md#L235) |
| 1 | Selected | pulse-init |  | Initialized | On the next pulse Init runs once to initialize task parameters. |  |  | [`docs/entities/uai.md:236`](../../../docs/entities/uai.md#L236) |
| 2 | Initialized | start-task |  | Executing | Start sets Started and Executing before updates begin. |  |  | [`docs/entities/uai.md:237`](../../../docs/entities/uai.md#L237) |
| 3 | Executing | update-pulse |  | Executing | Executing tasks run task.Update for one behavior step each pulse. |  |  | [`docs/entities/uai.md:238`](../../../docs/entities/uai.md#L238) |
| 4 | Executing | task-stops |  | Stopped | The task calls Stop when the goal is reached, no path exists, or the target is invalid. |  |  | [`docs/entities/uai.md:239`](../../../docs/entities/uai.md#L239) |
| 5 | Stopped | task-reset |  | Next task | On the next pulse Reset clears flags and TaskIndex increments within the task list. |  |  | [`docs/entities/uai.md:240`](../../../docs/entities/uai.md#L240) |
| 6 | Next task | next-task-exists |  | Initialized | When a next task exists, it moves to initialization. |  |  | [`docs/entities/uai.md:241`](../../../docs/entities/uai.md#L241) |
| 7 | Stopped | last-task-done |  | No action | When the last task finishes, Action becomes null and the entity returns to idle. |  |  | [`docs/entities/uai.md:242`](../../../docs/entities/uai.md#L242) |
| 8 | Executing | action-switched |  | Preempted | chooseAction switches to another action and preempts the executing task. |  |  | [`docs/entities/uai.md:243`](../../../docs/entities/uai.md#L243) |
| 9 | Preempted | new-action-selected |  | Selected | Stop and Reset run on the old task and the new Action starts at TaskIndex 0. |  |  | [`docs/entities/uai.md:244`](../../../docs/entities/uai.md#L244) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `action-chosen` | chooseAction stores action | chooseAction stores Action, Target, and TaskIndex 0 in ActionData. |
| `pulse-init` | Pulse runs Init | The next pulse sees Initialized false and calls task.Init once. |
| `start-task` | Start task | Start sets Started and Executing so the task begins updating each pulse. |
| `update-pulse` | Update each pulse | Each pulse executes one behavior step of the running task. |
| `task-stops` | Task calls Stop | The task calls Stop on goal reached, no path, or invalid target. |
| `task-reset` | Reset and advance task index | Reset clears the flags and TaskIndex increments within the task list. |
| `next-task-exists` | Next task exists | A next task exists in the action and begins initialization on the next pulse. |
| `last-task-done` | Last task done | The last task finished and Action becomes null. |
| `action-switched` | chooseAction switches action | chooseAction selects a different action and preempts the executing task. |
| `new-action-selected` | Stop and Reset old task | The old task stops and resets, and the new Action is selected with TaskIndex 0. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `UAI.UAIBase::updateAction` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAIBase::chooseAction` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAITaskBase::Init` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAITaskBase::Start` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAITaskBase::Update` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAITaskBase::Stop` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAITaskBase::Reset` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- A task signals completion through Stop on one pulse and the next pulse resets it and advances the task cursor, so tasks execute sequentially one at a time.

## Notes

- The Stopped to NextTask line in the diagram documents the reset and task index advance, while the following pulse performs the actual Init for the next task.
- Failed is written only by UAITaskFleeFromTarget.Start and never read; Finished, TaskStartTimeStamp, and Data are touched only by ClearData.
