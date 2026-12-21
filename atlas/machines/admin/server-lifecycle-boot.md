# Dedicated server boot sequence

Generated from [`data/admin/server-lifecycle-boot.json`](../../data/admin/server-lifecycle-boot.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

The dedicated process boots through StartGame and startGameCo, reads the EAC advisory without a managed abort, creates or loads the world, initializes the game state and enters the running frame loop until shutdown saves and cleans up.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/server-lifecycle-boot)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 10 | 10 |  |

![Dedicated server boot sequence](../../svg/admin/server-lifecycle-boot.svg)

```mermaid
stateDiagram-v2
    state "Booting" as s0
    state "StartGame" as s1
    state "EAC advisory" as s2
    state "StartAsServer" as s3
    state "CreateWorld" as s4
    state "World loaded" as s5
    state "Game started" as s6
    state "Running" as s7
    state "Saving and cleanup" as s8
    state "Process complete" as s9
    [*] --> s0
    s0 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s7: players-or-ticks
    s7 --> s8: shutdown-requested
    s8 --> s9
    s9 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Booting |  | initial | Dedicated process startup before GameManager.StartGame is called. |  |
| StartGame |  | normal | GameManager.StartGame offline initializes asset managers and starts startGameCo. |  |
| EAC advisory |  | normal | startGameCo reads GameServerInfo.EACEnabled and logs the eacWarning advisory only. |  |
| StartAsServer |  | normal | The dedicated server routes through StartAsServer to create or load the game world. |  |
| CreateWorld |  | normal | createWorld runs with the level name, location and game name. |  |
| World loaded |  | normal | The chunk cluster and WorldState have loaded for the dedicated server. |  |
| Game started |  | normal | GameStateManager.InitGame(server) initializes game state and marks the game started. |  |
| Running |  | normal | The frame loop drives UpdateTick while players join and simulation ticks run. |  |
| Saving and cleanup |  | normal | SaveAndCleanupWorld saves world state, runs cleanup and quits the process. |  |
| Process complete |  | final | The dedicated server lifecycle reaches its terminal end after saving and cleanup. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Booting | automatic |  | StartGame | Boot reaches GameManager.StartGame(offline) to start the server boot coroutine. |  |  | [`docs/admin/server-lifecycle.md:56`](../../../docs/admin/server-lifecycle.md#L56) |
| 1 | StartGame | automatic |  | EAC advisory | On a dedicated server startGameCo reads GameServerInfo.EACEnabled and logs an advisory. |  |  | [`docs/admin/server-lifecycle.md:57`](../../../docs/admin/server-lifecycle.md#L57) |
| 2 | EAC advisory | automatic |  | StartAsServer | Boot proceeds after the EAC advisory with no managed abort. |  |  | [`docs/admin/server-lifecycle.md:58`](../../../docs/admin/server-lifecycle.md#L58) |
| 3 | StartAsServer | automatic |  | CreateWorld | StartAsServer calls createWorld with the level name, location and game name. |  |  | [`docs/admin/server-lifecycle.md:59`](../../../docs/admin/server-lifecycle.md#L59) |
| 4 | CreateWorld | automatic |  | World loaded | createWorld loads the chunk cluster and WorldState. |  |  | [`docs/admin/server-lifecycle.md:60`](../../../docs/admin/server-lifecycle.md#L60) |
| 5 | World loaded | automatic |  | Game started | GameStateManager.InitGame(server) initializes the game and marks it started. |  |  | [`docs/admin/server-lifecycle.md:61`](../../../docs/admin/server-lifecycle.md#L61) |
| 6 | Game started | automatic |  | Running | The frame loop begins driving UpdateTick once the game has started. |  |  | [`docs/admin/server-lifecycle.md:62`](../../../docs/admin/server-lifecycle.md#L62) |
| 7 | Running | players-or-ticks |  | Running | While running, the server continues through player joins and simulation ticks. |  |  | [`docs/admin/server-lifecycle.md:63`](../../../docs/admin/server-lifecycle.md#L63) |
| 8 | Running | shutdown-requested |  | Saving and cleanup | A shutdown request or OnApplicationQuit moves the server into saving. |  |  | [`docs/admin/server-lifecycle.md:64`](../../../docs/admin/server-lifecycle.md#L64) |
| 9 | Saving and cleanup | automatic |  | Process complete | SaveAndCleanupWorld runs cleanup and quits the process. |  |  | [`docs/admin/server-lifecycle.md:65`](../../../docs/admin/server-lifecycle.md#L65) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `players-or-ticks` | Players join or simulation ticks | While running, the server loops through player joins and simulation ticks. |
| `shutdown-requested` | Shutdown requested or application quit | A shutdown request or OnApplicationQuit moves the server from running to saving. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::StartGame` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `GameManager::startGameCo` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `GameManager::StartAsServer` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `GameManager::createWorld` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `GameStateManager::InitGame` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `GameManager::SaveAndCleanupWorld` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- IsStartingGame and waitForGameStart gate work until the world is ready, and a non-null get_World is the readiness signal for other systems such as the web server.

## Notes

- There is no managed integrity-violation abort on the dedicated boot path; the EAC integrity strings live in a client-only gmUpdate branch.
