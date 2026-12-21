# Party membership lifecycle

Generated from [`data/social/parties-factions-membership-lifecycle.json`](../../data/social/parties-factions-membership-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [social](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Social slice dispatcher](social-overview.md)

A player moves between no party, invited, member, and leader through PartyActions commands handled on the server. Accepting an invite or auto-joining creates or adds to a party, leaving, kicking, or disconnecting removes the player, and removing the second-to-last member leaves a lone member who triggers the party disband.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/parties-factions-membership-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 10 | `EntityPlayer.Party` |

![Party membership lifecycle](../../svg/social/parties-factions-membership-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "NoParty" as s0
    state "Invited" as s1
    state "Member" as s2
    state "Leader" as s3
    state "Disbanded" as s4
    [*] --> s0
    s0 --> s1: send-invite
    s1 --> s2: accept-invite
    s0 --> s2: join-auto-party
    s1 --> s0: invite-lapsed
    s2 --> s3: change-lead
    s3 --> s2: lead-reassigned
    s2 --> s0: leave-party
    s2 --> s0: kick-from-party
    s2 --> s0: disconnected
    s2 --> s4: second-to-last-removed
    s4 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| NoParty |  | initial | EntityPlayer.Party is null; the player belongs to no party. |  |
| Invited |  | normal | A pending party invite is recorded for the player through AddPartyInvite. |  |
| Member |  | normal | The player is in a party and is not the current leader. |  |
| Leader |  | normal | The player is in a party and Party.Leader is this player. |  |
| Disbanded |  | final | The disbandParty flag causes Party.Disband followed by PartyManager.RemoveParty. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | NoParty | send-invite |  | Invited | SendInvite records a pending invite and shows the party invite received tooltip. |  |  | [`docs/social/parties-factions.md:106`](../../../docs/social/parties-factions.md#L106) |
| 1 | Invited | accept-invite |  | Member | AcceptInvite reaches ServerHandleAcceptInvite, creating a party if needed and adding players. |  | `Party.ServerHandleAcceptInvite` `Party.AddPlayer` | [`docs/social/parties-factions.md:107`](../../../docs/social/parties-factions.md#L107) |
| 2 | NoParty | join-auto-party |  | Member | JoinAutoParty joins or creates party id 1 when the AutoParty world stat is on. |  | `Party.ServerHandleAutoJoinParty` | [`docs/social/parties-factions.md:108`](../../../docs/social/parties-factions.md#L108) |
| 3 | Invited | invite-lapsed |  | NoParty | The pending invite lapses and is removed through RemoveAllPartyInvites. |  |  | [`docs/social/parties-factions.md:109`](../../../docs/social/parties-factions.md#L109) |
| 4 | Member | change-lead |  | Leader | ChangeLead calls ServerHandleChangeLead, which sets LeaderIndex to the new host's index. |  | `Party.ServerHandleChangeLead` `Party.SetLeader` | [`docs/social/parties-factions.md:110`](../../../docs/social/parties-factions.md#L110) |
| 5 | Leader | lead-reassigned |  | Member | The lead is reassigned to another member, so this player is a member again. |  |  | [`docs/social/parties-factions.md:111`](../../../docs/social/parties-factions.md#L111) |
| 6 | Member | leave-party |  | NoParty | LeaveParty calls ServerHandleLeaveParty, which removes the player from the party. |  | `Party.ServerHandleLeaveParty` `Party.RemovePlayer` | [`docs/social/parties-factions.md:112`](../../../docs/social/parties-factions.md#L112) |
| 7 | Member | kick-from-party |  | NoParty | KickFromParty calls ServerHandleKickParty, which removes the kicked player. |  | `Party.ServerHandleKickParty` `Party.KickPlayer` | [`docs/social/parties-factions.md:113`](../../../docs/social/parties-factions.md#L113) |
| 8 | Member | disconnected |  | NoParty | A disconnect triggers ServerHandleDisconnectParty, removing the player from the party. |  | `Party.ServerHandleDisconnectParty` `Party.RemovePlayer` | [`docs/social/parties-factions.md:114`](../../../docs/social/parties-factions.md#L114) |
| 9 | Member | second-to-last-removed |  | Disbanded | Removing the second-to-last member leaves one member whose LeaveParty triggers the disband flag and Party.Disband. |  | `Party.Disband` | [`docs/social/parties-factions.md:115`](../../../docs/social/parties-factions.md#L115) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `send-invite` | SendInvite adds a pending invite | A party invite is recorded with AddPartyInvite and the target receives the ttPartyInviteReceived tooltip. |
| `accept-invite` | AcceptInvite reaches ServerHandleAcceptInvite | The invited player accepts; the server creates a party if the inviter has none and adds both players. |
| `join-auto-party` | JoinAutoParty with AutoParty world stat | The server auto-joins the player to party id 1 or creates it when the AutoParty world stat is enabled. |
| `invite-lapsed` | Pending invite lapses | Pending party invites are cleared through RemoveAllPartyInvites, returning the player to no party. |
| `change-lead` | ChangeLead selects a new leader | The server calls SetLeader with the new host, setting LeaderIndex to that member's index. |
| `lead-reassigned` | Lead reassigned to another member | The leader role moves to another member, so the former leader is a regular member again. |
| `leave-party` | LeaveParty leaves the party | ServerHandleLeaveParty removes the player with RemovePlayer and drops shared quests. |
| `kick-from-party` | KickFromParty kicks a member | ServerHandleKickParty calls KickPlayer and drops shared quests. |
| `disconnected` | Player disconnects | ServerHandleDisconnectParty removes the player from the party on disconnect. |
| `second-to-last-removed` | Second-to-last member removed leaving one | When removal leaves exactly one member, that last member is auto removed and the party is marked disbanded. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Party::ServerHandleAcceptInvite` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::AddPlayer` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::ServerHandleAutoJoinParty` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::ServerHandleLeaveParty` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::ServerHandleKickParty` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::ServerHandleChangeLead` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::ServerHandleDisconnectParty` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::SetLeader` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::RemovePlayer` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::KickPlayer` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Party::Disband` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `PartyManager::CreateParty` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |

## Notes

- NoParty has a terminal exit in the diagram when a player is gone; because it also has outgoing transitions it is not marked final.
- Party capacity is capped at 8 members; AddPlayer refuses duplicates and full parties, and a party of one is not kept except under the AutoParty world stat where the primary player is retained.
- The leader's leave, kick, or disconnect resets LeaderIndex to 0 or promotes the prior leader.
