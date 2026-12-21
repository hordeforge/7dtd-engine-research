# Content slice dispatcher

Generated from [`data/content/content-overview.json`](../../data/content/content-overview.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md)

Slice dispatcher for content: routes from idle into each content state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/content-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 9 | 16 |  |

![Content slice dispatcher](../../svg/content/content-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "GameEvent action node lifecycle" as s1
    state "GameEvent decisions and loops control flow" as s2
    state "GameEvent sequence lifecycle" as s3
    state "ActionBaseSpawn three-state spawn machine" as s4
    state "Challenge lifecycle" as s5
    state "Challenge stages, groups, and daily rotation" as s6
    state "Quest objective progress model" as s7
    state "Quest lifecycle" as s8
    [*] --> s0
    s0 --> s1: to-game-events-action-lifecycle
    s1 --> s0: done
    s0 --> s2: to-game-events-decisions-loops
    s2 --> s0: done
    s0 --> s3: to-game-events-sequence-lifecycle
    s3 --> s0: done
    s0 --> s4: to-game-events-spawn-action
    s4 --> s0: done
    s0 --> s5: to-quests-challenges-challenge-lifecycle
    s5 --> s0: done
    s0 --> s6: to-quests-challenges-challenge-stages
    s6 --> s0: done
    s0 --> s7: to-quests-challenges-objective-progress
    s7 --> s0: done
    s0 --> s8: to-quests-challenges-quest-lifecycle
    s8 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| GameEvent action node lifecycle |  | normal | BaseAction is the single action node contract inside a sequence. Each tick an armed action in the current phase is gated by its requirements, runs OnPerformAction, and returns one of four ActionCompleteStates values. | [GameEvent action node lifecycle](game-events-action-lifecycle.md) |
| GameEvent decisions and loops control flow |  | normal | BaseDecision and BaseLoop are BaseActions that contain a child action phase machine, giving the event interpreter nested control flow. DecisionIf runs its child once when the latched condition is true, LoopWhile. | [GameEvent decisions and loops control flow](game-events-decisions-loops.md) |
| GameEvent sequence lifecycle |  | normal | One GameEventActionSequence instance runs from XML template to a result: HandleAction approves or denies it, a tick clones and queues it, StartSequence stamps its start time, and Update walks its phase machine until. | [GameEvent sequence lifecycle](game-events-sequence-lifecycle.md) |
| ActionBaseSpawn three-state spawn machine |  | normal | ActionBaseSpawn picks entity entries, finds a valid spawn position with raycast and ground checks, then spawns one entity per tick into the world and tracking groups until the requested count is reached. Its CanPerform. | [ActionBaseSpawn three-state spawn machine](game-events-spawn-action.md) |
| Challenge lifecycle |  | normal | A challenge clones from its ChallengeClass into a journal, tracks objective counts while Active, and completes when every objective is complete. Completed challenges redeem their reward through. | [Challenge lifecycle](quests-challenges-challenge-lifecycle.md) |
| Challenge stages, groups, and daily rotation |  | normal | A staged challenge holds a BaseRequirementObjectiveGroup with an ordered PhaseList and currentIndex. HandleCheckStatus advances currentIndex as each phase's objectives complete, so earlier phases are marked IsComplete. | [Challenge stages, groups, and daily rotation](quests-challenges-challenge-stages.md) |
| Quest objective progress model |  | normal | Update-loop quest objectives switch on currentValue as a mini state machine throttled to 1 Hz: they need setup, wait for server confirmation on authoritative objectives, update distance or timer conditions, and. | [Quest objective progress model](quests-challenges-objective-progress.md) |
| Quest lifecycle |  | normal | A quest clones from its QuestClass into a QuestJournal with state NotStarted, starts when requirements pass, advances phase by phase as objectives complete, and ends Completed or Failed. TurnIn completion waits in. | [Quest lifecycle](quests-challenges-quest-lifecycle.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-game-events-action-lifecycle |  | GameEvent action node lifecycle | Route from idle into the game-events-action-lifecycle machine. |  |  | [`docs/content/game-events.md:203`](../../../docs/content/game-events.md#L203) |
| 1 | GameEvent action node lifecycle | done |  | Idle | The game-events-action-lifecycle machine completes and returns control to idle. |  |  | [`docs/content/game-events.md:203`](../../../docs/content/game-events.md#L203) |
| 2 | Idle | to-game-events-decisions-loops |  | GameEvent decisions and loops control flow | Route from idle into the game-events-decisions-loops machine. |  |  | [`docs/content/game-events.md:297`](../../../docs/content/game-events.md#L297) |
| 3 | GameEvent decisions and loops control flow | done |  | Idle | The game-events-decisions-loops machine completes and returns control to idle. |  |  | [`docs/content/game-events.md:297`](../../../docs/content/game-events.md#L297) |
| 4 | Idle | to-game-events-sequence-lifecycle |  | GameEvent sequence lifecycle | Route from idle into the game-events-sequence-lifecycle machine. |  |  | [`docs/content/game-events.md:129`](../../../docs/content/game-events.md#L129) |
| 5 | GameEvent sequence lifecycle | done |  | Idle | The game-events-sequence-lifecycle machine completes and returns control to idle. |  |  | [`docs/content/game-events.md:129`](../../../docs/content/game-events.md#L129) |
| 6 | Idle | to-game-events-spawn-action |  | ActionBaseSpawn three-state spawn machine | Route from idle into the game-events-spawn-action machine. |  |  | [`docs/content/game-events.md:382`](../../../docs/content/game-events.md#L382) |
| 7 | ActionBaseSpawn three-state spawn machine | done |  | Idle | The game-events-spawn-action machine completes and returns control to idle. |  |  | [`docs/content/game-events.md:382`](../../../docs/content/game-events.md#L382) |
| 8 | Idle | to-quests-challenges-challenge-lifecycle |  | Challenge lifecycle | Route from idle into the quests-challenges-challenge-lifecycle machine. |  |  | [`docs/content/quests-challenges.md:546`](../../../docs/content/quests-challenges.md#L546) |
| 9 | Challenge lifecycle | done |  | Idle | The quests-challenges-challenge-lifecycle machine completes and returns control to idle. |  |  | [`docs/content/quests-challenges.md:546`](../../../docs/content/quests-challenges.md#L546) |
| 10 | Idle | to-quests-challenges-challenge-stages |  | Challenge stages, groups, and daily rotation | Route from idle into the quests-challenges-challenge-stages machine. |  |  | [`docs/content/quests-challenges.md:578`](../../../docs/content/quests-challenges.md#L578) |
| 11 | Challenge stages, groups, and daily rotation | done |  | Idle | The quests-challenges-challenge-stages machine completes and returns control to idle. |  |  | [`docs/content/quests-challenges.md:578`](../../../docs/content/quests-challenges.md#L578) |
| 12 | Idle | to-quests-challenges-objective-progress |  | Quest objective progress model | Route from idle into the quests-challenges-objective-progress machine. |  |  | [`docs/content/quests-challenges.md:210`](../../../docs/content/quests-challenges.md#L210) |
| 13 | Quest objective progress model | done |  | Idle | The quests-challenges-objective-progress machine completes and returns control to idle. |  |  | [`docs/content/quests-challenges.md:210`](../../../docs/content/quests-challenges.md#L210) |
| 14 | Idle | to-quests-challenges-quest-lifecycle |  | Quest lifecycle | Route from idle into the quests-challenges-quest-lifecycle machine. |  |  | [`docs/content/quests-challenges.md:171`](../../../docs/content/quests-challenges.md#L171) |
| 15 | Quest lifecycle | done |  | Idle | The quests-challenges-quest-lifecycle machine completes and returns control to idle. |  |  | [`docs/content/quests-challenges.md:171`](../../../docs/content/quests-challenges.md#L171) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-game-events-action-lifecycle` | Start GameEvent action node lifecycle | The dispatcher routes into the game-events-action-lifecycle state machine. |
| `to-game-events-decisions-loops` | Start GameEvent decisions and loops control flow | The dispatcher routes into the game-events-decisions-loops state machine. |
| `to-game-events-sequence-lifecycle` | Start GameEvent sequence lifecycle | The dispatcher routes into the game-events-sequence-lifecycle state machine. |
| `to-game-events-spawn-action` | Start ActionBaseSpawn three-state spawn machine | The dispatcher routes into the game-events-spawn-action state machine. |
| `to-quests-challenges-challenge-lifecycle` | Start Challenge lifecycle | The dispatcher routes into the quests-challenges-challenge-lifecycle state machine. |
| `to-quests-challenges-challenge-stages` | Start Challenge stages, groups, and daily rotation | The dispatcher routes into the quests-challenges-challenge-stages state machine. |
| `to-quests-challenges-objective-progress` | Start Quest objective progress model | The dispatcher routes into the quests-challenges-objective-progress state machine. |
| `to-quests-challenges-quest-lifecycle` | Start Quest lifecycle | The dispatcher routes into the quests-challenges-quest-lifecycle state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameEvent.SequenceActions.BaseAction::PerformAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |

## Sub-machines

- [ActionBaseSpawn three-state spawn machine](game-events-spawn-action.md) · ActionBaseSpawn picks entity entries, finds a valid spawn position with raycast and ground checks, then spawns one entity per tick into the world and tracking groups until the requested count is reached. Its CanPerform gate enforces the MaxSpawnCount budget before any sequence is cloned.
- [Challenge lifecycle](quests-challenges-challenge-lifecycle.md) · A challenge clones from its ChallengeClass into a journal, tracks objective counts while Active, and completes when every objective is complete. Completed challenges redeem their reward through GameEventManager.HandleAction, either on player claim or automatically for RedeemAlways groups.
- [Challenge stages, groups, and daily rotation](quests-challenges-challenge-stages.md) · A staged challenge holds a BaseRequirementObjectiveGroup with an ordered PhaseList and currentIndex. HandleCheckStatus advances currentIndex as each phase's objectives complete, so earlier phases are marked IsComplete and only the current phase tracks, until every phase completes and satisfies the challenge objective.
- [GameEvent action node lifecycle](game-events-action-lifecycle.md) · BaseAction is the single action node contract inside a sequence. Each tick an armed action in the current phase is gated by its requirements, runs OnPerformAction, and returns one of four ActionCompleteStates values that decides completion, phase jumps, Twitch refund propagation, or re-arming on reset.
- [GameEvent decisions and loops control flow](game-events-decisions-loops.md) · BaseDecision and BaseLoop are BaseActions that contain a child action phase machine, giving the event interpreter nested control flow. DecisionIf runs its child once when the latched condition is true, LoopWhile rechecks and resets children, and LoopFor counts iterations until loopCount is reached before returning Complete.
- [GameEvent sequence lifecycle](game-events-sequence-lifecycle.md) · One GameEventActionSequence instance runs from XML template to a result: HandleAction approves or denies it, a tick clones and queues it, StartSequence stamps its start time, and Update walks its phase machine until completion, Twitch refund, or abort when the target is lost. A reaper pass releases the ReservedCount budget.
- [Quest lifecycle](quests-challenges-quest-lifecycle.md) · A quest clones from its QuestClass into a QuestJournal with state NotStarted, starts when requirements pass, advances phase by phase as objectives complete, and ends Completed or Failed. TurnIn completion waits in ReadyForTurnIn until the player hands the quest in and reward items fit.
- [Quest objective progress model](quests-challenges-objective-progress.md) · Update-loop quest objectives switch on currentValue as a mini state machine throttled to 1 Hz: they need setup, wait for server confirmation on authoritative objectives, update distance or timer conditions, and deregister when complete. Hook objectives report completion through ChangeStatus instead of ticking.
