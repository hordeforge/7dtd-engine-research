# social state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

6 machines, 33 states, 49 transitions. 3 of 3 corpus documents ruled on.

## Hierarchy

- [Social slice dispatcher](social-overview.md) (dispatcher, level 1, 6 states)
  - [Ally request handshake](parties-factions-ally-handshake.md) (fsm, level 2, 4 states)
  - [Chat server routing](chat-server-routing.md) (fsm, level 2, 5 states)
  - [Faction standing and relationship tiers](parties-factions-faction-relationship.md) (fsm, level 2, 6 states)
  - [Party membership lifecycle](parties-factions-membership-lifecycle.md) (fsm, level 2, 5 states)
  - [Twitch voting and action execution](twitch-integration-voting.md) (fsm, level 2, 7 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [Ally request handshake](parties-factions-ally-handshake.md) | fsm | 2 | 4 | 8 | source | AllyStore.ComputeTransition turns a client AllyUpdateRequest or server ProcessAllyRequest into a new symmetric ally status and per-side AllyEvent notifications. A not-allied pair moves to outgoing or incoming invite, an invite is accepted into Allies or cancelled back to NotAllied, and AddAlly requests are idempotent while already allied or inviting. |
| [Chat server routing](chat-server-routing.md) | fsm | 2 | 5 | 4 | source | GameManager.ChatMessageServer handles an incoming NetPackageChat by escaping BB codes, running the interruptible ModEvents.ChatMessage hook, logging, and fanning out. A consuming mod handler drops the message; otherwise the sender-supplied recipientEntityIds list decides between targeted delivery and broadcast, while EChatType is only carried through for display. |
| [Faction standing and relationship tiers](parties-factions-faction-relationship.md) | fsm | 2 | 6 | 9 | source | Each faction stores a continuous 0 to 1000 float standing toward every other faction, initialized to 400 Neutral. Relationship tiers are named thresholds on that value, and ModifyRelationship or SetAlly moves a cell up or down across Hate, Dislike, Neutral, Like, Love, and Leader. |
| [Party membership lifecycle](parties-factions-membership-lifecycle.md) | fsm | 2 | 5 | 10 | source | A player moves between no party, invited, member, and leader through PartyActions commands handled on the server. Accepting an invite or auto-joining creates or adds to a party, leaving, kicking, or disconnecting removes the player, and removing the second-to-last member leaves a lone member who triggers the party disband. |
| [Social slice dispatcher](social-overview.md) | dispatcher | 1 | 6 | 10 | source | Slice dispatcher for social: routes from idle into each social state machine and returns to idle when that machine completes. |
| [Twitch voting and action execution](twitch-integration-voting.md) | fsm | 2 | 7 | 8 | source | For voting integrations the server schedules a vote window, viewers vote through the streamer client, the winning TwitchAction is executed through GameEventManager.HandleAction, its effect runs on the server, and a cooldown gate returns to idle. A direct non-vote redemption skips the vote phases and goes straight to execution. |
