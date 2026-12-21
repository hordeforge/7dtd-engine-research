# Challenge stages, groups, and daily rotation

Generated from [`data/content/quests-challenges-challenge-stages.json`](../../data/content/quests-challenges-challenge-stages.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Content slice dispatcher](content-overview.md)

A staged challenge holds a BaseRequirementObjectiveGroup with an ordered PhaseList and currentIndex. HandleCheckStatus advances currentIndex as each phase's objectives complete, so earlier phases are marked IsComplete and only the current phase tracks, until every phase completes and satisfies the challenge objective.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/quests-challenges-challenge-stages)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 4 | 5 | `Challenges.BaseRequirementObjectiveGroup.currentIndex` |

![Challenge stages, groups, and daily rotation](../../svg/content/quests-challenges-challenge-stages.svg)

```mermaid
stateDiagram-v2
    state "Phase0" as s0
    state "Phase1" as s1
    state "PhaseN" as s2
    state "Done" as s3
    [*] --> s0
    s0 --> s0: phase-0-hook
    s0 --> s1: phase-0-complete
    s1 --> s1: phase-1-hook
    s1 --> s2: phase-advance
    s2 --> s3: all-phases-complete
    s3 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Phase0 |  | initial | CreateRequirements and ResetObjectives initialized the group with the first RequirementGroupPhase active. |  |
| Phase1 |  | normal | Phase 0 is complete and currentIndex points at the second phase, whose objectives now track. |  |
| PhaseN |  | normal | A later phase is current after HandleCheckStatus advanced currentIndex; earlier phases are marked IsComplete. |  |
| Done |  | final | All phases are IsComplete and the staged challenge objective is satisfied. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Phase0 | phase-0-hook |  | Phase0 | Phase-0 objectives track through their hooks while the group watches phase status. |  |  | [`docs/content/quests-challenges.md:578`](../../../docs/content/quests-challenges.md#L578) |
| 1 | Phase0 | phase-0-complete |  | Phase1 | CheckPhaseStatus(0) is complete, marks the phase IsComplete, and sets currentIndex to 1. |  | `Challenges.BaseRequirementObjectiveGroup.CheckPhaseStatus` | [`docs/content/quests-challenges.md:579`](../../../docs/content/quests-challenges.md#L579) |
| 2 | Phase1 | phase-1-hook |  | Phase1 | Phase-1 objectives track through their hooks after the phase becomes current. |  |  | [`docs/content/quests-challenges.md:580`](../../../docs/content/quests-challenges.md#L580) |
| 3 | Phase1 | phase-advance |  | PhaseN | CheckPhaseStatus completes the current phase and advances currentIndex to a later phase. |  |  | [`docs/content/quests-challenges.md:581`](../../../docs/content/quests-challenges.md#L581) |
| 4 | PhaseN | all-phases-complete |  | Done | All phases are IsComplete and the challenge objective is satisfied. |  |  | [`docs/content/quests-challenges.md:582`](../../../docs/content/quests-challenges.md#L582) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `phase-0-hook` | Phase 0 objectives track through hooks | The current phase-0 objectives remain hooked and update their progress. |
| `phase-0-complete` | CheckPhaseStatus 0 complete | Phase 0 objectives are satisfied, so it is marked IsComplete and currentIndex advances to 1. |
| `phase-1-hook` | Phase 1 objectives track through hooks | The current phase-1 objectives remain hooked and update their progress while earlier phases stay complete. |
| `phase-advance` | CheckPhaseStatus advances currentIndex | The current middle phase completes and currentIndex advances toward the final phase. |
| `all-phases-complete` | All phases IsComplete | Every phase in the PhaseList is complete, satisfying the staged challenge objective. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Challenges.BaseRequirementObjectiveGroup::HandleCheckStatus` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Challenges.BaseRequirementObjectiveGroup::CheckPhaseStatus` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Challenges.BaseRequirementObjectiveGroup::ResetObjectives` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Challenges.RequirementGroupPhase::AddHooks` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Challenges.BaseChallengeObjective::CheckObjectiveComplete` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The diagram names CheckPhaseStatus while the section prose also names HandleCheckStatus; both methods exist in methods.txt and both are cited.

## Notes

- The example chain is RequirementObjectiveGroupGatherIngredients, RequirementObjectiveGroupCraft, then RequirementObjectiveGroupPlace.
- ChallengeGroup also handles daily rotation through GetChallengeClassesForCreate and tier chaining through NextChallenge, which are documented in the same section without additional states.
