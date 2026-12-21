# Social slice dispatcher

Generated from [`data/social/social-overview.json`](../../data/social/social-overview.json). Do not edit.

[Atlas](../../README.md) / [social](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md)

Slice dispatcher for social: routes from idle into each social state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/social-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 6 | 10 |  |

![Social slice dispatcher](../../svg/social/social-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "Chat server routing" as s1
    state "Ally request handshake" as s2
    state "Faction standing and relationship tiers" as s3
    state "Party membership lifecycle" as s4
    state "Twitch voting and action execution" as s5
    [*] --> s0
    s0 --> s1: to-chat-server-routing
    s1 --> s0: done
    s0 --> s2: to-parties-factions-ally-handshake
    s2 --> s0: done
    s0 --> s3: to-parties-factions-faction-relationship
    s3 --> s0: done
    s0 --> s4: to-parties-factions-membership-lifecycle
    s4 --> s0: done
    s0 --> s5: to-twitch-integration-voting
    s5 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| Chat server routing |  | normal | GameManager.ChatMessageServer handles an incoming NetPackageChat by escaping BB codes, running the interruptible ModEvents.ChatMessage hook, logging, and fanning out. A consuming mod handler drops the message; otherwise. | [Chat server routing](chat-server-routing.md) |
| Ally request handshake |  | normal | AllyStore.ComputeTransition turns a client AllyUpdateRequest or server ProcessAllyRequest into a new symmetric ally status and per-side AllyEvent notifications. A not-allied pair moves to outgoing or incoming invite, an. | [Ally request handshake](parties-factions-ally-handshake.md) |
| Faction standing and relationship tiers |  | normal | Each faction stores a continuous 0 to 1000 float standing toward every other faction, initialized to 400 Neutral. Relationship tiers are named thresholds on that value, and ModifyRelationship or SetAlly moves a cell up. | [Faction standing and relationship tiers](parties-factions-faction-relationship.md) |
| Party membership lifecycle |  | normal | A player moves between no party, invited, member, and leader through PartyActions commands handled on the server. Accepting an invite or auto-joining creates or adds to a party, leaving, kicking, or disconnecting. | [Party membership lifecycle](parties-factions-membership-lifecycle.md) |
| Twitch voting and action execution |  | normal | For voting integrations the server schedules a vote window, viewers vote through the streamer client, the winning TwitchAction is executed through GameEventManager.HandleAction, its effect runs on the server, and a. | [Twitch voting and action execution](twitch-integration-voting.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-chat-server-routing |  | Chat server routing | Route from idle into the chat-server-routing machine. |  |  | [`docs/social/chat.md:55`](../../../docs/social/chat.md#L55) |
| 1 | Chat server routing | done |  | Idle | The chat-server-routing machine completes and returns control to idle. |  |  | [`docs/social/chat.md:55`](../../../docs/social/chat.md#L55) |
| 2 | Idle | to-parties-factions-ally-handshake |  | Ally request handshake | Route from idle into the parties-factions-ally-handshake machine. |  |  | [`docs/social/parties-factions.md:394`](../../../docs/social/parties-factions.md#L394) |
| 3 | Ally request handshake | done |  | Idle | The parties-factions-ally-handshake machine completes and returns control to idle. |  |  | [`docs/social/parties-factions.md:394`](../../../docs/social/parties-factions.md#L394) |
| 4 | Idle | to-parties-factions-faction-relationship |  | Faction standing and relationship tiers | Route from idle into the parties-factions-faction-relationship machine. |  |  | [`docs/social/parties-factions.md:309`](../../../docs/social/parties-factions.md#L309) |
| 5 | Faction standing and relationship tiers | done |  | Idle | The parties-factions-faction-relationship machine completes and returns control to idle. |  |  | [`docs/social/parties-factions.md:309`](../../../docs/social/parties-factions.md#L309) |
| 6 | Idle | to-parties-factions-membership-lifecycle |  | Party membership lifecycle | Route from idle into the parties-factions-membership-lifecycle machine. |  |  | [`docs/social/parties-factions.md:106`](../../../docs/social/parties-factions.md#L106) |
| 7 | Party membership lifecycle | done |  | Idle | The parties-factions-membership-lifecycle machine completes and returns control to idle. |  |  | [`docs/social/parties-factions.md:106`](../../../docs/social/parties-factions.md#L106) |
| 8 | Idle | to-twitch-integration-voting |  | Twitch voting and action execution | Route from idle into the twitch-integration-voting machine. |  |  | [`docs/social/twitch-integration.md:53`](../../../docs/social/twitch-integration.md#L53) |
| 9 | Twitch voting and action execution | done |  | Idle | The twitch-integration-voting machine completes and returns control to idle. |  |  | [`docs/social/twitch-integration.md:53`](../../../docs/social/twitch-integration.md#L53) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-chat-server-routing` | Start Chat server routing | The dispatcher routes into the chat-server-routing state machine. |
| `to-parties-factions-ally-handshake` | Start Ally request handshake | The dispatcher routes into the parties-factions-ally-handshake state machine. |
| `to-parties-factions-faction-relationship` | Start Faction standing and relationship tiers | The dispatcher routes into the parties-factions-faction-relationship state machine. |
| `to-parties-factions-membership-lifecycle` | Start Party membership lifecycle | The dispatcher routes into the parties-factions-membership-lifecycle state machine. |
| `to-twitch-integration-voting` | Start Twitch voting and action execution | The dispatcher routes into the twitch-integration-voting state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `NetPackageChat::ProcessPackage` | source | [`docs/social/chat.md`](../../../docs/social/chat.md) |

## Sub-machines

- [Ally request handshake](parties-factions-ally-handshake.md) · AllyStore.ComputeTransition turns a client AllyUpdateRequest or server ProcessAllyRequest into a new symmetric ally status and per-side AllyEvent notifications. A not-allied pair moves to outgoing or incoming invite, an invite is accepted into Allies or cancelled back to NotAllied, and AddAlly requests are idempotent while already allied or inviting.
- [Chat server routing](chat-server-routing.md) · GameManager.ChatMessageServer handles an incoming NetPackageChat by escaping BB codes, running the interruptible ModEvents.ChatMessage hook, logging, and fanning out. A consuming mod handler drops the message; otherwise the sender-supplied recipientEntityIds list decides between targeted delivery and broadcast, while EChatType is only carried through for display.
- [Faction standing and relationship tiers](parties-factions-faction-relationship.md) · Each faction stores a continuous 0 to 1000 float standing toward every other faction, initialized to 400 Neutral. Relationship tiers are named thresholds on that value, and ModifyRelationship or SetAlly moves a cell up or down across Hate, Dislike, Neutral, Like, Love, and Leader.
- [Party membership lifecycle](parties-factions-membership-lifecycle.md) · A player moves between no party, invited, member, and leader through PartyActions commands handled on the server. Accepting an invite or auto-joining creates or adds to a party, leaving, kicking, or disconnecting removes the player, and removing the second-to-last member leaves a lone member who triggers the party disband.
- [Twitch voting and action execution](twitch-integration-voting.md) · For voting integrations the server schedules a vote window, viewers vote through the streamer client, the winning TwitchAction is executed through GameEventManager.HandleAction, its effect runs on the server, and a cooldown gate returns to idle. A direct non-vote redemption skips the vote phases and goes straight to execution.
