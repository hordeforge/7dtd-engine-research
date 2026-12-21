# Network slice dispatcher

Generated from [`data/network/network-overview.json`](../../data/network/network-overview.json). Do not edit.

[Atlas](../../README.md) / [network](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md)

Slice dispatcher for network: routes from idle into each network state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/network-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 3 | 4 |  |

![Network slice dispatcher](../../svg/network/network-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "Entity replication from UpdateTick" as s1
    state "Join sequence server responsibilities" as s2
    [*] --> s0
    s0 --> s1: to-network-entity-replication
    s1 --> s0: done
    s0 --> s2: to-protocol-join-sequence
    s2 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| Entity replication from UpdateTick |  | normal | OnUpdateEntities and updatePlayerList run after TickEntities in UpdateTick, check interest distance, and select teleport, absolute pos and rot, relative movement, velocity, or idle per encoded delta and motion. | [Entity replication from UpdateTick](network-entity-replication.md) |
| Join sequence server responsibilities |  | normal | A joining client passes the LiteNet accept, raw 0xCA challenge echo, PackageIds delivery, and PlayerLogin decision, then receives PlayerId and spawn data before RequestToSpawnPlayer leads to PlayerSpawnedInWorld and. | [Join sequence server responsibilities](protocol-join-sequence.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-network-entity-replication |  | Entity replication from UpdateTick | Route from idle into the network-entity-replication machine. |  |  | [`docs/network/network.md:191`](../../../docs/network/network.md#L191) |
| 1 | Entity replication from UpdateTick | done |  | Idle | The network-entity-replication machine completes and returns control to idle. |  |  | [`docs/network/network.md:191`](../../../docs/network/network.md#L191) |
| 2 | Idle | to-protocol-join-sequence |  | Join sequence server responsibilities | Route from idle into the protocol-join-sequence machine. |  |  | [`docs/network/protocol.md:214`](../../../docs/network/protocol.md#L214) |
| 3 | Join sequence server responsibilities | done |  | Idle | The protocol-join-sequence machine completes and returns control to idle. |  |  | [`docs/network/protocol.md:214`](../../../docs/network/protocol.md#L214) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-network-entity-replication` | Start Entity replication from UpdateTick | The dispatcher routes into the network-entity-replication state machine. |
| `to-protocol-join-sequence` | Start Join sequence server responsibilities | The dispatcher routes into the protocol-join-sequence state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `NetEntityDistribution::OnUpdateEntities` | source | [`docs/network/network.md`](../../../docs/network/network.md) |

## Sub-machines

- [Entity replication from UpdateTick](network-entity-replication.md) · OnUpdateEntities and updatePlayerList run after TickEntities in UpdateTick, check interest distance, and select teleport, absolute pos and rot, relative movement, velocity, or idle per encoded delta and motion.
- [Join sequence server responsibilities](protocol-join-sequence.md) · A joining client passes the LiteNet accept, raw 0xCA challenge echo, PackageIds delivery, and PlayerLogin decision, then receives PlayerId and spawn data before RequestToSpawnPlayer leads to PlayerSpawnedInWorld and in-world streaming.
