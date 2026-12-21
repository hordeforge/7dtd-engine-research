# Quest objective progress model

Generated from [`data/content/quests-challenges-objective-progress.json`](../../data/content/quests-challenges-objective-progress.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Content slice dispatcher](content-overview.md)

Update-loop quest objectives switch on currentValue as a mini state machine throttled to 1 Hz: they need setup, wait for server confirmation on authoritative objectives, update distance or timer conditions, and deregister when complete. Hook objectives report completion through ChangeStatus instead of ticking.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/quests-challenges-objective-progress)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 4 | 4 | `BaseObjective.currentValue` |

![Quest objective progress model](../../svg/content/quests-challenges-objective-progress.svg)

```mermaid
stateDiagram-v2
    state "Need setup" as s0
    state "Waiting for server" as s1
    state "Updating" as s2
    state "Completed value" as s3
    [*] --> s0
    s0 --> s1: setup-requested
    s1 --> s2: server-confirmed
    s2 --> s2: update-tick
    s2 --> s3: condition-met
    s3 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Need setup |  | initial | currentValue is 0; the objective has not requested its server-side setup yet. |  |
| Waiting for server |  | normal | Server-authoritative objectives such as goto POI, fetch container, or rally wait for the server setup round-trip. |  |
| Updating |  | normal | The objective checks its distance or timer condition at 1 Hz while in the quest's current phase. |  |
| Completed value |  | final | currentValue reached 3; UpdateState_Completed deregisters the objective from the update list. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Need setup | setup-requested |  | Waiting for server | UpdateState_NeedSetup requests setup for server-authoritative objectives and waits for confirmation. |  |  | [`docs/content/quests-challenges.md:210`](../../../docs/content/quests-challenges.md#L210) |
| 1 | Waiting for server | server-confirmed |  | Updating | The server confirms position or container placement, so UpdateState_WaitingForServer advances. |  |  | [`docs/content/quests-challenges.md:211`](../../../docs/content/quests-challenges.md#L211) |
| 2 | Updating | update-tick |  | Updating | UpdateState_Update runs the distance or timer check at 1 Hz while the condition is unmet. |  |  | [`docs/content/quests-challenges.md:212`](../../../docs/content/quests-challenges.md#L212) |
| 3 | Updating | condition-met |  | Completed value | The condition is met and currentValue becomes 3. |  |  | [`docs/content/quests-challenges.md:213`](../../../docs/content/quests-challenges.md#L213) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `setup-requested` | Setup requested in UpdateState_NeedSetup | The objective requests its server-authoritative setup and leaves currentValue 0. |
| `server-confirmed` | Server confirms setup | The server round-trip returns position or container placement and UpdateState_WaitingForServer completes. |
| `update-tick` | 1 Hz UpdateState_Update check | The self-throttled 1 Hz update runs a distance or timer condition check. |
| `condition-met` | Condition met, currentValue 3 | The distance, timer, or rally condition is satisfied and currentValue reaches 3. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `BaseObjective::Update` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `BaseObjective::ChangeStatus` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `BaseObjective::HandleAddHooks` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `QuestEventManager::Update` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |

## Notes

- ChangeStatus is the terminal shortcut for any objective outside the mini state machine: success sets ObjectiveState Complete and calls RefreshQuestCompletion; failure sets Failed and calls Quest.CloseQuest(Failed).
- The ObjectiveStates enum is NotStarted 0, InProgress 1, Warning 2, Complete 3, Failed 4; currentValue drives the update-loop variant.
