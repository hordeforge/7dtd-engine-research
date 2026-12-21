# Twitch voting and action execution

Generated from [`data/social/twitch-integration-voting.json`](../../data/social/twitch-integration-voting.json). Do not edit.

[Atlas](../../README.md) / [social](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Social slice dispatcher](social-overview.md)

For voting integrations the server schedules a vote window, viewers vote through the streamer client, the winning TwitchAction is executed through GameEventManager.HandleAction, its effect runs on the server, and a cooldown gate returns to idle. A direct non-vote redemption skips the vote phases and goes straight to execution.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/twitch-integration-voting)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 7 | 8 |  |

![Twitch voting and action execution](../../svg/social/twitch-integration-voting.svg)

```mermaid
stateDiagram-v2
    state "Idle" as s0
    state "Scheduled" as s1
    state "Voting" as s2
    state "Resolved" as s3
    state "Execute" as s4
    state "Effect" as s5
    state "Cooldown" as s6
    [*] --> s0
    s0 --> s1: schedule-vote
    s1 --> s2: viewer-vote
    s2 --> s3: window-closes
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s0
    s0 --> s4: direct-redemption
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | No vote window or action is running; the scheduler waits for the next participant or direct redemption. |  |
| Scheduled |  | normal | The server scheduled a vote window through NetPackageTwitchVoteScheduling. |  |
| Voting |  | normal | Viewers vote through the client TwitchVotingManager while the vote window is open. |  |
| Resolved |  | normal | The window closed and the winning TwitchAction has been chosen. |  |
| Execute |  | normal | GameEventManager.HandleAction receives the winning or directly redeemed TwitchAction. |  |
| Effect |  | normal | The action effect runs on the server through the game-event systems for spawning, buffs, items, or weather. |  |
| Cooldown |  | normal | ActionCooldownModifier gates the next action until the cooldown returns the machine to Idle. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | schedule-vote |  | Scheduled | The server schedules a vote window through NetPackageTwitchVoteScheduling. |  | `NetPackageTwitchVoteScheduling.ProcessPackage` | [`docs/social/twitch-integration.md:53`](../../../docs/social/twitch-integration.md#L53) |
| 1 | Scheduled | viewer-vote |  | Voting | Viewers vote through the client TwitchVotingManager during the scheduled window. |  |  | [`docs/social/twitch-integration.md:54`](../../../docs/social/twitch-integration.md#L54) |
| 2 | Voting | window-closes |  | Resolved | The vote window closes and the winning TwitchAction is chosen. |  |  | [`docs/social/twitch-integration.md:55`](../../../docs/social/twitch-integration.md#L55) |
| 3 | Resolved | automatic |  | Execute | The winning TwitchAction is passed to GameEventManager.HandleAction. |  | `GameEventManager.HandleAction` | [`docs/social/twitch-integration.md:56`](../../../docs/social/twitch-integration.md#L56) |
| 4 | Execute | automatic |  | Effect | The action applies its spawn, buff, item, or weather effect on the server. |  |  | [`docs/social/twitch-integration.md:57`](../../../docs/social/twitch-integration.md#L57) |
| 5 | Effect | automatic |  | Cooldown | ActionCooldownModifier gates the next action after the effect runs. |  | `Twitch.TwitchActionPreset.HandleCooldowns` | [`docs/social/twitch-integration.md:58`](../../../docs/social/twitch-integration.md#L58) |
| 6 | Cooldown | automatic |  | Idle | The cooldown finishes and the machine returns to Idle for the next vote or redemption. |  |  | [`docs/social/twitch-integration.md:59`](../../../docs/social/twitch-integration.md#L59) |
| 7 | Idle | direct-redemption |  | Execute | A direct non-vote redemption calls GameEventManager.HandleAction without a vote window. |  | `GameEventManager.HandleAction` | [`docs/social/twitch-integration.md:60`](../../../docs/social/twitch-integration.md#L60) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `schedule-vote` | Server schedules a vote window | The server schedules a vote through NetPackageTwitchVoteScheduling and the TwitchVoteScheduler participant queue. |
| `viewer-vote` | Viewers vote via client | Viewers cast votes through TwitchVotingManager on the client while the window is open. |
| `window-closes` | Vote window closes | The vote window closes and the winning TwitchAction is chosen. |
| `direct-redemption` | Direct non-vote redemption | A viewer triggers a direct redemption without a vote and calls GameEventManager.HandleAction. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `NetPackageTwitchVoteScheduling::ProcessPackage` | source | [`docs/social/twitch-integration.md`](../../../docs/social/twitch-integration.md) |
| `Twitch.TwitchVoteScheduler::Update` | source | [`docs/social/twitch-integration.md`](../../../docs/social/twitch-integration.md) |
| `Twitch.TwitchVoteScheduler::AddParticipant` | source | [`docs/social/twitch-integration.md`](../../../docs/social/twitch-integration.md) |
| `Twitch.TwitchManager::Update` | source | [`docs/social/twitch-integration.md`](../../../docs/social/twitch-integration.md) |
| `Twitch.TwitchActionPreset::HandleCooldowns` | source | [`docs/social/twitch-integration.md`](../../../docs/social/twitch-integration.md) |
| `GameEventManager::HandleAction` | source | [`docs/social/twitch-integration.md`](../../../docs/social/twitch-integration.md) |

## Notes

- The Twitch connection (IRC, PubSub, OAuth) and Extension surface are client-hosted residuals; the server validates and executes actions and schedules votes.
- AllowActions, ActionCooldownModifier, UseProgression, HighestGameStage, and IntegrationSetting tune what viewers may do and how strong the effect is.
- The vote scheduler spaces windows 3 seconds apart and registers participants through AddParticipant; its server singleton is Twitch.TwitchVoteScheduler.
