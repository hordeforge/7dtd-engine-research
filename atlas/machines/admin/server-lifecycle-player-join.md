# Player join and persistence

Generated from [`data/admin/server-lifecycle-player-join.json`](../../data/admin/server-lifecycle-player-join.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

A joining client authenticates, loads or creates player data, gets an entity spawned and enters active ticking, with periodic saves and a final save plus persistent list update on disconnect.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/server-lifecycle-player-join)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 12 | 13 |  |

![Player join and persistence](../../svg/admin/server-lifecycle-player-join.svg)

```mermaid
stateDiagram-v2
    state "Connecting" as s0
    state "Authenticated" as s1
    state "Load player data" as s2
    state "Backup or fresh profile" as s3
    state "Data loaded" as s4
    state "Entity created" as s5
    state "Player id sent" as s6
    state "Spawned" as s7
    state "Active" as s8
    state "Saving player" as s9
    state "Disconnected" as s10
    state "Player lifecycle complete" as s11
    [*] --> s0
    s0 --> s1: login-accepted
    s1 --> s2
    s2 --> s4: load-ok
    s2 --> s3: load-failed
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s8
    s8 --> s9
    s9 --> s8: save-periodic
    s8 --> s10: player-leaves
    s10 --> s11
    s11 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Connecting |  | initial | A client is connecting and the server has not yet accepted its player login. |  |
| Authenticated |  | normal | PlayerLogin was accepted through the platform authorizer chain and login is done. |  |
| Load player data |  | normal | The server tries to load the player profile from disk with PlayerDataFile.Load. |  |
| Backup or fresh profile |  | normal | Primary load failed so the server falls back to a backup or creates a fresh profile. |  |
| Data loaded |  | normal | Player data is loaded and ready to create the player entity for joining. |  |
| Entity created |  | normal | RequestToSpawnPlayer creates the entity and converts it to a player. |  |
| Player id sent |  | normal | The server sends NetPackagePlayerId and SpawnEntityInWorld for the new player. |  |
| Spawned |  | normal | NetPackagePlayerSpawnedInWorld arrives and PlayerSpawnedInWorld marks the player present. |  |
| Active |  | normal | The spawned player entity ticks under the entity AI and simulation systems. |  |
| Saving player |  | normal | FromPlayer converts the entity to PlayerDataFile and Save writes the player file. |  |
| Disconnected |  | normal | The player left, the final save ran and PersistentPlayerList was updated. |  |
| Player lifecycle complete |  | final | The player join and persistence flow reaches its terminal disconnected state. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Connecting | login-accepted |  | Authenticated | PlayerLogin accepted through the platform authorizer chain authenticates the client. |  |  | [`docs/admin/server-lifecycle.md:311`](../../../docs/admin/server-lifecycle.md#L311) |
| 1 | Authenticated | automatic |  | Load player data | After authentication the server loads the player profile with PlayerDataFile.Load. |  |  | [`docs/admin/server-lifecycle.md:313`](../../../docs/admin/server-lifecycle.md#L313) |
| 2 | Load player data | load-ok |  | Data loaded | When the primary player file loads, the data is ready. |  |  | [`docs/admin/server-lifecycle.md:314`](../../../docs/admin/server-lifecycle.md#L314) |
| 3 | Load player data | load-failed |  | Backup or fresh profile | When the primary load fails, the server tries a backup or a fresh profile. |  |  | [`docs/admin/server-lifecycle.md:315`](../../../docs/admin/server-lifecycle.md#L315) |
| 4 | Backup or fresh profile | automatic |  | Data loaded | The backup or fresh profile path reaches data loaded. |  |  | [`docs/admin/server-lifecycle.md:316`](../../../docs/admin/server-lifecycle.md#L316) |
| 5 | Data loaded | automatic |  | Entity created | RequestToSpawnPlayer creates the entity and converts it to a player. |  |  | [`docs/admin/server-lifecycle.md:317`](../../../docs/admin/server-lifecycle.md#L317) |
| 6 | Entity created | automatic |  | Player id sent | The server sends NetPackagePlayerId and SpawnEntityInWorld. |  |  | [`docs/admin/server-lifecycle.md:318`](../../../docs/admin/server-lifecycle.md#L318) |
| 7 | Player id sent | automatic |  | Spawned | NetPackagePlayerSpawnedInWorld triggers PlayerSpawnedInWorld to complete spawn. |  |  | [`docs/admin/server-lifecycle.md:319`](../../../docs/admin/server-lifecycle.md#L319) |
| 8 | Spawned | automatic |  | Active | After spawning, the entity enters active ticking. |  |  | [`docs/admin/server-lifecycle.md:320`](../../../docs/admin/server-lifecycle.md#L320) |
| 9 | Active | automatic |  | Saving player | Active player state converts to PlayerDataFile and saves on the periodic or change path. |  |  | [`docs/admin/server-lifecycle.md:321`](../../../docs/admin/server-lifecycle.md#L321) |
| 10 | Saving player | save-periodic |  | Active | After a periodic or on-change save, the player returns to active. |  |  | [`docs/admin/server-lifecycle.md:322`](../../../docs/admin/server-lifecycle.md#L322) |
| 11 | Active | player-leaves |  | Disconnected | When the player leaves, a final save runs and PersistentPlayerList updates. |  |  | [`docs/admin/server-lifecycle.md:323`](../../../docs/admin/server-lifecycle.md#L323) |
| 12 | Disconnected | automatic |  | Player lifecycle complete | The disconnected player reaches the end of the join and persistence flow. |  |  | [`docs/admin/server-lifecycle.md:324`](../../../docs/admin/server-lifecycle.md#L324) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `login-accepted` | PlayerLogin accepted | The authorizer chain accepts the player login and the join advances to player data loading. |
| `load-ok` | Primary player file loads | PlayerDataFile.Load reads the primary player profile successfully. |
| `load-failed` | Primary load fails | The primary player file load fails, so the flow uses a backup or a fresh profile. |
| `save-periodic` | Periodic or on-change save | The active player is saved periodically or when player state changes, then returns to active. |
| `player-leaves` | Player leaves | The player leaves the server, triggering a final save and PersistentPlayerList update. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::RequestToSpawnPlayer` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `GameManager::PlayerSpawnedInWorld` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `PlayerDataFile::Load` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `PlayerDataFile::Save` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `PersistentPlayerList::SavePersistentPlayerData` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- PersistentPlayerList.SpawnPointRemoved clears matching bedrolls and AutoFixNameCollisions assigns collision suffixes to duplicate names.

## Notes

- PlayerSpawnedInWorld emits ModEvents.PlayerSpawnedInWorld and broadcasts a joined-game message for EnterMultiplayer and JoinMultiplayer respawn reasons.
