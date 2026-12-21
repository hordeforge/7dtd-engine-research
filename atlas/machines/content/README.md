# content state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

9 machines, 56 states, 81 transitions. 5 of 5 corpus documents ruled on.

## Hierarchy

- [Content slice dispatcher](content-overview.md) (dispatcher, level 1, 9 states)
  - [ActionBaseSpawn three-state spawn machine](game-events-spawn-action.md) (fsm, level 2, 3 states)
  - [Challenge lifecycle](quests-challenges-challenge-lifecycle.md) (fsm, level 2, 3 states)
  - [Challenge stages, groups, and daily rotation](quests-challenges-challenge-stages.md) (fsm, level 2, 4 states)
  - [GameEvent action node lifecycle](game-events-action-lifecycle.md) (fsm, level 2, 10 states)
  - [GameEvent decisions and loops control flow](game-events-decisions-loops.md) (fsm, level 2, 10 states)
  - [GameEvent sequence lifecycle](game-events-sequence-lifecycle.md) (fsm, level 2, 8 states)
  - [Quest lifecycle](quests-challenges-quest-lifecycle.md) (fsm, level 2, 5 states)
  - [Quest objective progress model](quests-challenges-objective-progress.md) (fsm, level 2, 4 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [ActionBaseSpawn three-state spawn machine](game-events-spawn-action.md) | fsm | 2 | 3 | 4 | source | ActionBaseSpawn picks entity entries, finds a valid spawn position with raycast and ground checks, then spawns one entity per tick into the world and tracking groups until the requested count is reached. Its CanPerform gate enforces the MaxSpawnCount budget before any sequence is cloned. |
| [Challenge lifecycle](quests-challenges-challenge-lifecycle.md) | fsm | 2 | 3 | 4 | source | A challenge clones from its ChallengeClass into a journal, tracks objective counts while Active, and completes when every objective is complete. Completed challenges redeem their reward through GameEventManager.HandleAction, either on player claim or automatically for RedeemAlways groups. |
| [Challenge stages, groups, and daily rotation](quests-challenges-challenge-stages.md) | fsm | 2 | 4 | 5 | source | A staged challenge holds a BaseRequirementObjectiveGroup with an ordered PhaseList and currentIndex. HandleCheckStatus advances currentIndex as each phase's objectives complete, so earlier phases are marked IsComplete and only the current phase tracks, until every phase completes and satisfies the challenge objective. |
| [Content slice dispatcher](content-overview.md) | dispatcher | 1 | 9 | 16 | source | Slice dispatcher for content: routes from idle into each content state machine and returns to idle when that machine completes. |
| [GameEvent action node lifecycle](game-events-action-lifecycle.md) | fsm | 2 | 10 | 16 | source | BaseAction is the single action node contract inside a sequence. Each tick an armed action in the current phase is gated by its requirements, runs OnPerformAction, and returns one of four ActionCompleteStates values that decides completion, phase jumps, Twitch refund propagation, or re-arming on reset. |
| [GameEvent decisions and loops control flow](game-events-decisions-loops.md) | fsm | 2 | 10 | 15 | source | BaseDecision and BaseLoop are BaseActions that contain a child action phase machine, giving the event interpreter nested control flow. DecisionIf runs its child once when the latched condition is true, LoopWhile rechecks and resets children, and LoopFor counts iterations until loopCount is reached before returning Complete. |
| [GameEvent sequence lifecycle](game-events-sequence-lifecycle.md) | fsm | 2 | 8 | 10 | source | One GameEventActionSequence instance runs from XML template to a result: HandleAction approves or denies it, a tick clones and queues it, StartSequence stamps its start time, and Update walks its phase machine until completion, Twitch refund, or abort when the target is lost. A reaper pass releases the ReservedCount budget. |
| [Quest lifecycle](quests-challenges-quest-lifecycle.md) | fsm | 2 | 5 | 7 | source | A quest clones from its QuestClass into a QuestJournal with state NotStarted, starts when requirements pass, advances phase by phase as objectives complete, and ends Completed or Failed. TurnIn completion waits in ReadyForTurnIn until the player hands the quest in and reward items fit. |
| [Quest objective progress model](quests-challenges-objective-progress.md) | fsm | 2 | 4 | 4 | source | Update-loop quest objectives switch on currentValue as a mini state machine throttled to 1 Hz: they need setup, wait for server confirmation on authoritative objectives, update distance or timer conditions, and deregister when complete. Hook objectives report completion through ChangeStatus instead of ticking. |
