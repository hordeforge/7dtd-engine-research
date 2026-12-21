# Join sequence server responsibilities

Generated from [`data/network/protocol-join-sequence.json`](../../data/network/protocol-join-sequence.json). Do not edit.

[Atlas](../../README.md) / [network](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Network slice dispatcher](network-overview.md)

A joining client passes the LiteNet accept, raw 0xCA challenge echo, PackageIds delivery, and PlayerLogin decision, then receives PlayerId and spawn data before RequestToSpawnPlayer leads to PlayerSpawnedInWorld and in-world streaming.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/protocol-join-sequence)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| protocol | 2 (Feature) | 12 | 12 | `join stage on the server connection` |

![Join sequence server responsibilities](../../svg/network/protocol-join-sequence.svg)

```mermaid
stateDiagram-v2
    state "Accept LiteNet" as s0
    state "Send challenge" as s1
    state "Wait echo" as s2
    state "Send PackageIds" as s3
    state "Wait login" as s4
    state "Authenticate login" as s5
    state "Login allowed" as s6
    state "Player denied" as s7
    state "Assign id" as s8
    state "Wait spawn request" as s9
    state "Spawn player" as s10
    state "In world" as s11
    [*] --> s0
    s0 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5: player-login
    s5 --> s6: login-allowed
    s5 --> s7: player-denied
    s6 --> s8: spawn-data-assigned
    s8 --> s9
    s9 --> s10: spawn-requested
    s10 --> s11: player-spawned
    s11 --> s11: stream-tick
    s7 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Accept LiteNet |  | initial | The LiteNet transport accepts the incoming connection. |  |
| Send challenge |  | normal | The server sends the raw 17 byte challenge with marker 0xCA and a Guid. |  |
| Wait echo |  | normal | The server waits for the client to echo the same 17 bytes. |  |
| Send PackageIds |  | normal | The server sends NetPackagePackageIds with the version and id map. |  |
| Wait login |  | normal | The server waits for PlayerLogin from the client. |  |
| Authenticate login |  | normal | The login is evaluated and either answered or denied. |  |
| Login allowed |  | normal | NetPackagePlayerLoginAnswer allows the client to continue. |  |
| Player denied |  | final | NetPackagePlayerDenied ends the join attempt. |  |
| Assign id |  | normal | The server sends PlayerId and spawn data to the client. |  |
| Wait spawn request |  | normal | The server waits for the client to request spawning. |  |
| Spawn player |  | normal | RequestToSpawnPlayer is processed and PlayerSpawnedInWorld plus chunks are sent. |  |
| In world |  | normal | The player is spawned and the server streams entities and chunks. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Accept LiteNet | automatic |  | Send challenge | The server accepts the LiteNet connection and sends the 17 byte challenge. |  |  | [`docs/network/protocol.md:214`](../../../docs/network/protocol.md#L214) |
| 1 | Send challenge | automatic |  | Wait echo | The server waits for the client to echo the challenge bytes. |  |  | [`docs/network/protocol.md:215`](../../../docs/network/protocol.md#L215) |
| 2 | Wait echo | automatic |  | Send PackageIds | After the echo is verified, the server sends PackageIds as the first package. |  |  | [`docs/network/protocol.md:216`](../../../docs/network/protocol.md#L216) |
| 3 | Send PackageIds | automatic |  | Wait login | PackageIds delivery is followed by waiting for PlayerLogin. |  |  | [`docs/network/protocol.md:217`](../../../docs/network/protocol.md#L217) |
| 4 | Wait login | player-login |  | Authenticate login | The client sends NetPackagePlayerLogin and authentication begins. |  |  | [`docs/network/protocol.md:218`](../../../docs/network/protocol.md#L218) |
| 5 | Authenticate login | login-allowed |  | Login allowed | The authorizer allows the login and PlayerLoginAnswer is sent. |  |  | [`docs/network/protocol.md:219`](../../../docs/network/protocol.md#L219) |
| 6 | Authenticate login | player-denied |  | Player denied | The server sends PlayerDenied and the join stops. |  |  | [`docs/network/protocol.md:220`](../../../docs/network/protocol.md#L220) |
| 7 | Login allowed | spawn-data-assigned |  | Assign id | The server assigns the PlayerId and sends spawn data to the client. |  |  | [`docs/network/protocol.md:221`](../../../docs/network/protocol.md#L221) |
| 8 | Assign id | automatic |  | Wait spawn request | The server waits for the client RequestToSpawnPlayer. |  |  | [`docs/network/protocol.md:222`](../../../docs/network/protocol.md#L222) |
| 9 | Wait spawn request | spawn-requested |  | Spawn player | The client sends RequestToSpawnPlayer and the server processes the spawn. |  |  | [`docs/network/protocol.md:223`](../../../docs/network/protocol.md#L223) |
| 10 | Spawn player | player-spawned |  | In world | PlayerSpawnedInWorld plus chunks enter the client into the world. |  |  | [`docs/network/protocol.md:224`](../../../docs/network/protocol.md#L224) |
| 11 | In world | stream-tick |  | In world | The server continues the entity and chunk stream while the player is in world. |  |  | [`docs/network/protocol.md:225`](../../../docs/network/protocol.md#L225) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `player-login` | PlayerLogin | The client sends NetPackagePlayerLogin with its name, platform identity, versions, and Discord id. |
| `login-allowed` | PlayerLoginAnswer allowed | The authorizer allows the login and PlayerLoginAnswer is returned. |
| `player-denied` | PlayerDenied | The server denies the login with NetPackagePlayerDenied and the join ends. |
| `spawn-data-assigned` | PlayerId and spawn data | The server assigns the PlayerId and sends the spawn data batch. |
| `spawn-requested` | RequestToSpawnPlayer | The client sends RequestToSpawnPlayer with chunk view dimension and PlayerProfile. |
| `player-spawned` | PlayerSpawnedInWorld plus chunks | PlayerSpawnedInWorld and chunk data move the client into the world. |
| `stream-tick` | Entity and chunk stream | After spawn, the server keeps sending the entity and chunk stream. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::RequestToEnterGame` | source | [`docs/network/protocol.md`](../../../docs/network/protocol.md) |
| `NetPackagePackageIds::ProcessPackage` | source | [`docs/network/protocol.md`](../../../docs/network/protocol.md) |
| `NetPackagePlayerLoginAnswer::write` | source | [`docs/network/protocol.md`](../../../docs/network/protocol.md) |
| `GameManager::RequestToSpawnPlayer` | source | [`docs/network/protocol.md`](../../../docs/network/protocol.md) |
| `GameManager::PlayerSpawnedInWorld` | source | [`docs/network/protocol.md`](../../../docs/network/protocol.md) |
| `NetPackagePlayerSpawnedInWorld::write` | source | [`docs/network/protocol.md`](../../../docs/network/protocol.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The PackageIds map is the first packet a joining client gets, after the raw challenge echo and before PlayerLogin.

## Notes

- The live join order sends PackageIds (id 0) before PlayerLogin and the auth/PlayerLoginAnswer exchange, and the client login stages mirror this sequence from UdpOpen through Joined.
