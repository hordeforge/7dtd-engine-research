# Dedicated server boot to first tick

Generated from [`data/meta/architecture-map-boot.json`](../../data/meta/architecture-map-boot.json). Do not edit.

[Atlas](../../README.md) / [meta](README.md) / [7 Days to Die dedicated server](dedicated-server.md) / [Meta slice dispatcher](meta-overview.md)

Whole-system boot path from GameManager.StartGame through the EAC advisory, XML and mod config loading, world load, server advertisement and game state init, then the frame loop until shutdown saves and cleans up.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/architecture-map-boot)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 10 | 10 |  |

![Dedicated server boot to first tick](../../svg/meta/architecture-map-boot.svg)

```mermaid
stateDiagram-v2
    state "Boot" as s0
    state "EAC advisory" as s1
    state "StartAsServer" as s2
    state "Config" as s3
    state "World load" as s4
    state "Advertise" as s5
    state "Started" as s6
    state "Frame loop" as s7
    state "Shutdown" as s8
    state "Boot complete" as s9
    [*] --> s0
    s0 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s7: join-or-tick
    s7 --> s8: quit-requested
    s8 --> s9
    s9 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Boot |  | initial | Process boot begins with GameManager.StartGame offline and AssetManagers.Initialize. |  |
| EAC advisory |  | normal | startGameCo reads GameServerInfo.EACEnabled and logs an advisory only. |  |
| StartAsServer |  | normal | The dedicated server enters StartAsServer to load configuration and the world. |  |
| Config |  | normal | XML config, the two-pass ModManager mod load and sandbox options are loaded. |  |
| World load |  | normal | createWorld runs and ChunkCluster.Init picks the provider, using GenerateWorldFromRaw on dedicated. |  |
| Advertise |  | normal | PrepareLocalServerInfo runs then TCP plus Steam, EOS and LAN announcement. |  |
| Started |  | normal | GameStateManager.InitGame(server) marks the server game as started. |  |
| Frame loop |  | normal | The Unity frame loop drives gmUpdate while players join and simulation ticks run. |  |
| Shutdown |  | normal | Shutdown saves and cleans up the world through SaveAndCleanupWorld. |  |
| Boot complete |  | final | The dedicated server boot and run lifecycle reaches its terminal shut down end. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Boot | automatic |  | EAC advisory | startGameCo reads GameServerInfo.EACEnabled and logs an advisory. |  |  | [`docs/meta/architecture-map.md:90`](../../../docs/meta/architecture-map.md#L90) |
| 1 | EAC advisory | automatic |  | StartAsServer | Boot continues from the EAC advisory to StartAsServer. |  |  | [`docs/meta/architecture-map.md:91`](../../../docs/meta/architecture-map.md#L91) |
| 2 | StartAsServer | automatic |  | Config | StartAsServer loads XML config, the two-pass mod load and sandbox options. |  |  | [`docs/meta/architecture-map.md:92`](../../../docs/meta/architecture-map.md#L92) |
| 3 | Config | automatic |  | World load | Config loading leads to createWorld and ChunkCluster provider selection. |  |  | [`docs/meta/architecture-map.md:93`](../../../docs/meta/architecture-map.md#L93) |
| 4 | World load | automatic |  | Advertise | After world load, PrepareLocalServerInfo and server announcements run. |  |  | [`docs/meta/architecture-map.md:94`](../../../docs/meta/architecture-map.md#L94) |
| 5 | Advertise | automatic |  | Started | After advertising, GameStateManager.InitGame(server) starts the game. |  |  | [`docs/meta/architecture-map.md:95`](../../../docs/meta/architecture-map.md#L95) |
| 6 | Started | automatic |  | Frame loop | The started game enters the frame loop that drives gmUpdate. |  |  | [`docs/meta/architecture-map.md:96`](../../../docs/meta/architecture-map.md#L96) |
| 7 | Frame loop | join-or-tick |  | Frame loop | The frame loop continues through player joins and simulation ticks. |  |  | [`docs/meta/architecture-map.md:97`](../../../docs/meta/architecture-map.md#L97) |
| 8 | Frame loop | quit-requested |  | Shutdown | A quit request leaves the frame loop and enters shutdown. |  |  | [`docs/meta/architecture-map.md:98`](../../../docs/meta/architecture-map.md#L98) |
| 9 | Shutdown | automatic |  | Boot complete | SaveAndCleanupWorld finishes the process shutdown. |  |  | [`docs/meta/architecture-map.md:99`](../../../docs/meta/architecture-map.md#L99) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `join-or-tick` | Players join or simulation ticks | The frame loop continues while players join and simulation ticks run. |
| `quit-requested` | Quit requested | A quit request moves the server from the frame loop into shutdown. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::StartGame` | source | [`docs/meta/architecture-map.md`](../../../docs/meta/architecture-map.md) |
| `AssetManagers::Initialize` | source | [`docs/meta/architecture-map.md`](../../../docs/meta/architecture-map.md) |
| `GameManager::startGameCo` | source | [`docs/meta/architecture-map.md`](../../../docs/meta/architecture-map.md) |
| `GameManager::createWorld` | source | [`docs/meta/architecture-map.md`](../../../docs/meta/architecture-map.md) |
| `GameStateManager::InitGame` | source | [`docs/meta/architecture-map.md`](../../../docs/meta/architecture-map.md) |
| `GameManager::SaveAndCleanupWorld` | source | [`docs/meta/architecture-map.md`](../../../docs/meta/architecture-map.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The dedicated server uses GenerateWorldFromRaw as its chunk provider and relies on the two-pass ModManager load during the config stage.

## Notes

- There is no managed EAC integrity gate on the boot path; the integrity violation UI exists only in a client-only gmUpdate branch.
