# Cross-package selection in chooseAction

Generated from [`data/entities/uai-choose-action.json`](../../data/entities/uai-choose-action.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

UAIBase.Update gates action choice behind the 0.2 second updateTimer, gathers entity and waypoint candidates, scores every package and action, then keeps or switches the running action before driving the current task.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/uai-choose-action)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 7 | 9 | `Context.updateTimer and ActionData` |

![Cross-package selection in chooseAction](../../svg/entities/uai-choose-action.svg)

```mermaid
stateDiagram-v2
    state "Wait for AI pulse" as s0
    state "Pulse" as s1
    state "Drive action" as s2
    state "Gather candidates" as s3
    state "Score packages" as s4
    state "Keep current action" as s5
    state "Switch action" as s6
    [*] --> s0
    s0 --> s1: ai-pulse
    s1 --> s2: timer-running
    s1 --> s3: timer-expired
    s3 --> s4: candidates-gathered
    s4 --> s5: no-positive-or-same
    s4 --> s6: positive-different
    s6 --> s2: action-swapped
    s5 --> s2
    s2 --> s0: pulse-finished
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Wait for AI pulse |  | initial | UAIBase.Update has not been reached on this tick. |  |
| Pulse |  | normal | UAIBase.Update runs and checks the decision timer. |  |
| Drive action |  | normal | updateAction runs the current task on this pulse. |  |
| Gather candidates |  | normal | Candidate lists are cleared and entity targets are collected and sorted. |  |
| Score packages |  | normal | Every package and action is scored against the gathered candidates. |  |
| Keep current action |  | normal | The running action stays in place and its task chain continues. |  |
| Switch action |  | normal | The old task stops and resets and the new action is installed with TaskIndex 0. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Wait for AI pulse | ai-pulse |  | Pulse | The updateTasks aiActiveDelay gate fires and calls UAIBase.Update. |  |  | [`docs/entities/uai.md:168`](../../../docs/entities/uai.md#L168) |
| 1 | Pulse | timer-running |  | Drive action | With updateTimer above zero, chooseAction is skipped and the current task is driven. |  |  | [`docs/entities/uai.md:169`](../../../docs/entities/uai.md#L169) |
| 2 | Pulse | timer-expired |  | Gather candidates | With updateTimer at or below zero, the timer resets to 0.2 and chooseAction runs. |  |  | [`docs/entities/uai.md:170`](../../../docs/entities/uai.md#L170) |
| 3 | Gather candidates | candidates-gathered |  | Score packages | chooseAction clears both candidate lists, adds the revenge target and entities in bounds, and sorts. |  |  | [`docs/entities/uai.md:171`](../../../docs/entities/uai.md#L171) |
| 4 | Score packages | no-positive-or-same |  | Keep current action | No package scores above zero, or the same action instance is chosen, so the current action stays. |  |  | [`docs/entities/uai.md:172`](../../../docs/entities/uai.md#L172) |
| 5 | Score packages | positive-different |  | Switch action | A weighted score is above zero and the chosen action differs, so the action switches. |  |  | [`docs/entities/uai.md:173`](../../../docs/entities/uai.md#L173) |
| 6 | Switch action | action-swapped |  | Drive action | The old task is stopped and reset, then Action, Target, and TaskIndex 0 are set. |  |  | [`docs/entities/uai.md:174`](../../../docs/entities/uai.md#L174) |
| 7 | Keep current action | automatic |  | Drive action | Keeping the current action continues into updateAction for this pulse. |  |  | [`docs/entities/uai.md:175`](../../../docs/entities/uai.md#L175) |
| 8 | Drive action | pulse-finished |  | Wait for AI pulse | updateAction runs, updateTimer decreases by deltaTime, and the driver waits for the next pulse. |  |  | [`docs/entities/uai.md:176`](../../../docs/entities/uai.md#L176) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `ai-pulse` | aiActiveDelay gate fires | An AI pulse reaches UAIBase.Update after the updateTasks aiActiveDelay gate fires. |
| `timer-running` | updateTimer > 0 | The decision timer is still positive, so chooseAction is skipped. |
| `timer-expired` | updateTimer <= 0 | The decision timer expired, so it resets to 0.2 and chooseAction runs. |
| `candidates-gathered` | Gather candidate targets | chooseAction clears both candidate lists, adds the revenge target and entities in bounds, then sorts them. |
| `no-positive-or-same` | No positive package or same action | No package scores above zero, or the selected action is the same instance already running. |
| `positive-different` | Positive score with a different action | A weighted package score is above zero and its chosen action differs from the stored action. |
| `action-swapped` | Swap running action | The old task is stopped and reset, then Action, Target, and TaskIndex 0 are set. |
| `pulse-finished` | Drive current task and tick timer | updateAction drives the current task, updateTimer decreases by deltaTime, and the driver waits for the next pulse. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `UAI.UAIBase::Update` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAIBase::chooseAction` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAIPackage::DecideAction` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAIAction::GetScore` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAIBase::addEntityTargetsToConsider` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |
| `UAI.UAIBase::addWaypointTargetsToConsider` | source | [`docs/entities/uai.md`](../../../docs/entities/uai.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The package selection local best is initialized to 0 and never reassigned, so the comparison is weighted score above zero and the last positive package wins each decision pulse.
- UAIAction.GetScore computes compensation with integer division, making the factor 0 for one consideration and 1 for two or more.

## Notes

- Stock V3.0.1 has no entity using UseAIPackages, so the UAI subsystem is dormant content until an entity class declares AIPackages.
- If both candidate lists are empty, no scoring happens and the current action persists.
