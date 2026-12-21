# Challenge lifecycle

Generated from [`data/content/quests-challenges-challenge-lifecycle.json`](../../data/content/quests-challenges-challenge-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Content slice dispatcher](content-overview.md)

A challenge clones from its ChallengeClass into a journal, tracks objective counts while Active, and completes when every objective is complete. Completed challenges redeem their reward through GameEventManager.HandleAction, either on player claim or automatically for RedeemAlways groups.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/quests-challenges-challenge-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 3 | 4 | `Challenges.Challenge.ChallengeState` |

![Challenge lifecycle](../../svg/content/quests-challenges-challenge-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Active" as s0
    state "Completed" as s1
    state "Redeemed" as s2
    [*] --> s0
    s0 --> s0: objective-progress
    s0 --> s1: all-objectives-complete
    s1 --> s2: redeem
    s1 --> s2: redeem-always
    s2 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Active |  | initial | Challenge is cloned and StartChallenge auto-completed qualifying objectives and added hooks to the rest. |  |
| Completed |  | normal | All objectives are complete; EndChallenge removed hooks and ChallengeCompleted fired, awaiting redeem. |  |
| Redeemed |  | final | RewardEvent was delivered through the game-event engine and the journal recorded the redeemed challenge. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Active | objective-progress |  | Active | A hook increments current and CheckObjectiveComplete checks whether the objective reached MaxCount. |  |  | [`docs/content/quests-challenges.md:546`](../../../docs/content/quests-challenges.md#L546) |
| 1 | Active | all-objectives-complete |  | Completed | All objectives are complete; HandleComplete sets Completed, calls EndChallenge, and fires ChallengeCompleted. |  | `Challenges.Challenge.HandleComplete` `Challenges.Challenge.EndChallenge` `QuestEventManager.ChallengeCompleted` | [`docs/content/quests-challenges.md:547`](../../../docs/content/quests-challenges.md#L547) |
| 2 | Completed | redeem |  | Redeemed | Redeem delivers the reward by firing the class RewardEvent through HandleAction and records it in the journal. |  | `Challenges.Challenge.Redeem` `GameEventManager.HandleAction` `ChallengeJournal.HandleChallengeRedeemed` | [`docs/content/quests-challenges.md:548`](../../../docs/content/quests-challenges.md#L548) |
| 3 | Completed | redeem-always |  | Redeemed | A RedeemAlways group redeems the challenge automatically when it completes. |  |  | [`docs/content/quests-challenges.md:549`](../../../docs/content/quests-challenges.md#L549) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `objective-progress` | Hook increments current and checks objective | A tracked objective hook increments current and CheckObjectiveComplete runs while the challenge is Active. |
| `all-objectives-complete` | All objectives complete | Every objective reaches its MaxCount, so HandleComplete runs EndChallenge and fires ChallengeCompleted. |
| `redeem` | Player redeems the completed challenge | Redeem fires the class RewardEvent through GameEventManager.HandleAction and updates the journal through HandleChallengeRedeemed. |
| `redeem-always` | RedeemAlways auto redeem | A group marked RedeemAlways redeems a completed challenge without waiting for the player to claim it. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Challenges.Challenge::StartChallenge` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Challenges.Challenge::HandleComplete` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Challenges.Challenge::Redeem` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Challenges.Challenge::EndChallenge` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `ChallengeJournal::HandleChallengeRedeemed` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |
| `Challenges.BaseChallengeObjective::CheckObjectiveComplete` | source | [`docs/content/quests-challenges.md`](../../../docs/content/quests-challenges.md) |

## Notes

- ChallengeStates byte enum values are Active 0, Completed 1, Redeemed 2; get_ReadyToComplete is Completed or RedeemAlways with Active.
- StartChallenge gates on the class resource requirement, auto-completes qualifying objectives, and flips an auto-completed challenge straight to Redeemed.
