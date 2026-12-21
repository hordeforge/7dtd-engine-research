# Quest lifecycle

Generated from [`data/content/quests-challenges-quest-lifecycle.json`](../../data/content/quests-challenges-quest-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Content slice dispatcher](content-overview.md)

A quest clones from its QuestClass into a QuestJournal with state NotStarted, starts when requirements pass, advances phase by phase as objectives complete, and ends Completed or Failed. TurnIn completion waits in ReadyForTurnIn until the player hands the quest in and reward items fit.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/quests-challenges-quest-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 7 | `Quest.CurrentState` |

![Quest lifecycle](../../svg/content/quests-challenges-quest-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "NotStarted" as s0
    state "InProgress" as s1
    state "ReadyForTurnIn" as s2
    state "Completed" as s3
    state "Failed" as s4
    [*] --> s0
    s0 --> s1: start-quest
    s1 --> s1: objective-completed
    s1 --> s1: phase-completed
    s1 --> s3: auto-complete
    s1 --> s2: turn-in-required
    s2 --> s3: turn-in
    s1 --> s4: objective-failed
    s3 --> [*]
    s4 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| NotStarted |  | initial | The quest instance was cloned into a QuestJournal and has not started yet. |  |
| InProgress |  | normal | The quest is active; current-phase objectives are hooked and refreshQuestCompletion advances phases or ends the quest. |  |
| ReadyForTurnIn |  | normal | The final phase is done but CompletionType is TurnIn; the quest waits for the player to hand it in at the giver. |  |
| Completed |  | final | CloseQuest finalized the quest as Completed, firing QuestCompleted, giving completion rewards, and untracking. |  |
| Failed |  | final | CloseQuest finalized the quest as Failed; the quest is untracked and gives no completion rewards. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | NotStarted | start-quest |  | InProgress | StartQuest passes requirements, hooks phase-0 objectives, and gives rewards scheduled at QuestStart. |  | `Quest.StartQuest` | [`docs/content/quests-challenges.md:171`](../../../docs/content/quests-challenges.md#L171) |
| 1 | InProgress | objective-completed |  | InProgress | An objective completes and refreshQuestCompletion re-evaluates current-phase completion. |  | `Quest.refreshQuestCompletion` | [`docs/content/quests-challenges.md:172`](../../../docs/content/quests-challenges.md#L172) |
| 2 | InProgress | phase-completed |  | InProgress | The phase is done while CurrentPhase is below HighestPhase; AdvancePhase runs phase actions and rehooks the next phase. |  | `Quest.AdvancePhase` | [`docs/content/quests-challenges.md:173`](../../../docs/content/quests-challenges.md#L173) |
| 3 | InProgress | auto-complete |  | Completed | The last phase is done and CompletionType is AutoComplete, so CloseQuest runs immediately with Completed. |  | `Quest.CloseQuest` | [`docs/content/quests-challenges.md:174`](../../../docs/content/quests-challenges.md#L174) |
| 4 | InProgress | turn-in-required |  | ReadyForTurnIn | The last phase is done and CompletionType is TurnIn, so the quest waits for hand-in at the giver NPC. |  |  | [`docs/content/quests-challenges.md:175`](../../../docs/content/quests-challenges.md#L175) |
| 5 | ReadyForTurnIn | turn-in |  | Completed | Reward items fit and the player hands in the quest; CloseQuest finalizes it as Completed. |  | `Quest.CanTurnInQuest` `Quest.CloseQuest` | [`docs/content/quests-challenges.md:176`](../../../docs/content/quests-challenges.md#L176) |
| 6 | InProgress | objective-failed |  | Failed | An objective ChangeStatus(false) or a lost rally calls CloseQuest(Failed). |  | `Quest.CloseQuest` | [`docs/content/quests-challenges.md:177`](../../../docs/content/quests-challenges.md#L177) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `start-quest` | StartQuest with requirements passing | StartQuest runs with CheckRequirements passing and sets state InProgress, hooking phase-0 objectives and paying QuestStart rewards. |
| `objective-completed` | Objective completes | An objective changes status and triggers refreshQuestCompletion while the quest is InProgress. |
| `phase-completed` | Phase done and CurrentPhase below HighestPhase | Every non-optional objective in the current phase is complete and another phase remains, so AdvancePhase rehooks the next phase. |
| `auto-complete` | Last phase done with AutoComplete | The final phase is finished and QuestClass.CompletionType is AutoComplete, so CloseQuest runs with Completed. |
| `turn-in-required` | Last phase done with TurnIn | The final phase is finished and CompletionType is TurnIn, so the quest enters ReadyForTurnIn and waits for the player. |
| `turn-in` | CanTurnInQuest and hand in at giver | Reward items fit and the player hands the quest in at the giver NPC, allowing CloseQuest(Completed). |
| `objective-failed` | Objective ChangeStatus false or rally lost | A failed objective or lost rally calls CloseQuest(Failed), ending the quest without completion rewards. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Quest::StartQuest` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Quest::refreshQuestCompletion` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Quest::CloseQuest` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Quest::AdvancePhase` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Quest::CanTurnInQuest` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `QuestJournal::AddQuest` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |

## Notes

- Completed and Failed terminal paths run the completion event, rewards, POI unlock, chain unlock, and untracking described in the paragraph following the diagram.
- QuestState enum values are NotStarted 0, InProgress 1, ReadyForTurnIn 2, Completed 3, Failed 4.
