# Ally request handshake

Generated from [`data/social/parties-factions-ally-handshake.json`](../../data/social/parties-factions-ally-handshake.json). Do not edit.

[Atlas](../../README.md) / [social](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Social slice dispatcher](social-overview.md)

AllyStore.ComputeTransition turns a client AllyUpdateRequest or server ProcessAllyRequest into a new symmetric ally status and per-side AllyEvent notifications. A not-allied pair moves to outgoing or incoming invite, an invite is accepted into Allies or cancelled back to NotAllied, and AddAlly requests are idempotent while already allied or inviting.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/parties-factions-ally-handshake)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 4 | 8 | `AllyStore.AllyStatus` |

![Ally request handshake](../../svg/social/parties-factions-ally-handshake.svg)

```mermaid
stateDiagram-v2
    state "NotAllied" as s0
    state "OutgoingInvite" as s1
    state "IncomingInvite" as s2
    state "Allies" as s3
    [*] --> s0
    s0 --> s1: send-invite
    s0 --> s2: peer-invite
    s1 --> s0: cancel-invite
    s2 --> s3: accept-invite
    s2 --> s0: decline-invite
    s3 --> s0: remove-ally
    s1 --> s1: repeat-invite
    s3 --> s3: repeat-ally
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| NotAllied |  | initial | AllyStatus 0 for the pair; no alliance and no pending invite. |  |
| OutgoingInvite |  | normal | AllyStatus 2; the source sent an invite and the target mirror stores IncomingInvite. |  |
| IncomingInvite |  | normal | AllyStatus 3 on the mirror side; the peer's invite is pending for this player. |  |
| Allies |  | normal | AllyStatus 1 in both directions; the two players are allies and IsAlly returns true. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | NotAllied | send-invite |  | OutgoingInvite | addAlly true sends an invite; source sees OutgoingSent and target sees IncomingReceived. |  |  | [`docs/social/parties-factions.md:394`](../../../docs/social/parties-factions.md#L394) |
| 1 | NotAllied | peer-invite |  | IncomingInvite | The mirror side receives the peer's invite and shows IncomingInvite. |  |  | [`docs/social/parties-factions.md:395`](../../../docs/social/parties-factions.md#L395) |
| 2 | OutgoingInvite | cancel-invite |  | NotAllied | addAlly false cancels the invite; source sees OutgoingCanceled and target sees IncomingCanceled. |  |  | [`docs/social/parties-factions.md:396`](../../../docs/social/parties-factions.md#L396) |
| 3 | IncomingInvite | accept-invite |  | Allies | addAlly true accepts the incoming invite; source sees IncomingAccepted and target sees OutgoingAccepted. |  |  | [`docs/social/parties-factions.md:397`](../../../docs/social/parties-factions.md#L397) |
| 4 | IncomingInvite | decline-invite |  | NotAllied | addAlly false declines the invite; source sees IncomingDeclined and target sees OutgoingDeclined. |  |  | [`docs/social/parties-factions.md:398`](../../../docs/social/parties-factions.md#L398) |
| 5 | Allies | remove-ally |  | NotAllied | addAlly false removes the alliance; source sees AllyRemoved and target sees RemovedByAlly. |  |  | [`docs/social/parties-factions.md:399`](../../../docs/social/parties-factions.md#L399) |
| 6 | OutgoingInvite | repeat-invite |  | OutgoingInvite | Another addAlly true request while an invite is already outgoing is a no-op. |  |  | [`docs/social/parties-factions.md:400`](../../../docs/social/parties-factions.md#L400) |
| 7 | Allies | repeat-ally |  | Allies | An addAlly true request while already allied is a no-op. |  |  | [`docs/social/parties-factions.md:401`](../../../docs/social/parties-factions.md#L401) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `send-invite` | addAlly true while NotAllied | A request with addAlly true from NotAllied sends an invite: source OutgoingSent, target IncomingReceived. |
| `peer-invite` | Peer sent an invite on the mirror side | The other side receives the invite so the mirror status becomes IncomingInvite. |
| `cancel-invite` | addAlly false while OutgoingInvite | A request with addAlly false cancels the outgoing invite: source OutgoingCanceled, target IncomingCanceled. |
| `accept-invite` | addAlly true while IncomingInvite | A request with addAlly true accepts the incoming invite: source IncomingAccepted, target OutgoingAccepted, status Allies. |
| `decline-invite` | addAlly false while IncomingInvite | A request with addAlly false declines the incoming invite: source IncomingDeclined, target OutgoingDeclined. |
| `remove-ally` | addAlly false while Allies | A request with addAlly false removes the alliance: source AllyRemoved, target RemovedByAlly. |
| `repeat-invite` | addAlly true while OutgoingInvite | Sending another invite while one is already outgoing is a no-op. |
| `repeat-ally` | addAlly true while already Allies | An addAlly true request while the pair is already Allies is a no-op. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `AllyStore::ComputeTransition` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `AllyStore::ProcessAllyRequest` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `AllyStore::AllyUpdateRequest` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `AllyStore::SetStatus` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `AllyStore::GetStatus` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |

## Notes

- SetStatus writes both directions with complementary statuses: Allies both sides, OutgoingInvite on source paired with IncomingInvite on target, and status 0 clears the pair.
- ProcessAllyRequest is server-only and runs ComputeTransition then sends NetPackageAllyResponse; AllyUpdateResponse applies the status and fires OnAllyChangeEvent on each side.
- NotAllied has a terminal exit in the diagram for a pair that is simply not allied; it has outgoing transitions so it is not marked final.
