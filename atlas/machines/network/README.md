# network state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

3 machines, 23 states, 24 transitions. 4 of 4 corpus documents ruled on.

## Hierarchy

- [Network slice dispatcher](network-overview.md) (dispatcher, level 1, 3 states)
  - [Entity replication from UpdateTick](network-entity-replication.md) (fsm, level 2, 8 states)
  - [Join sequence server responsibilities](protocol-join-sequence.md) (protocol, level 2, 12 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [Entity replication from UpdateTick](network-entity-replication.md) | fsm | 2 | 8 | 8 | source | OnUpdateEntities and updatePlayerList run after TickEntities in UpdateTick, check interest distance, and select teleport, absolute pos and rot, relative movement, velocity, or idle per encoded delta and motion. |
| [Join sequence server responsibilities](protocol-join-sequence.md) | protocol | 2 | 12 | 12 | source | A joining client passes the LiteNet accept, raw 0xCA challenge echo, PackageIds delivery, and PlayerLogin decision, then receives PlayerId and spawn data before RequestToSpawnPlayer leads to PlayerSpawnedInWorld and in-world streaming. |
| [Network slice dispatcher](network-overview.md) | dispatcher | 1 | 3 | 4 | source | Slice dispatcher for network: routes from idle into each network state machine and returns to idle when that machine completes. |
