# ModEvents lifecycle hooks

Generated from [`data/loop/managers-modevents.json`](../../data/loop/managers-modevents.json). Do not edit.

[Atlas](../../README.md) / [loop](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Loop slice dispatcher](loop-overview.md)

The ModEvents static hook surface traces server startup through game start, world creation and running, with per-frame update hooks, player join and disconnect hooks, and the shutdown sequence.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/managers-modevents)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 16 | 17 |  |

![ModEvents lifecycle hooks](../../svg/loop/managers-modevents.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Process start" as s0
    state "GameAwake" as s1
    state "GameStarting" as s2
    state "GameStartDone" as s3
    state "CreateWorldDone" as s4
    state "Running" as s5
    state "UnityUpdate hook" as s6
    state "GameUpdate hook" as s7
    state "PlayerLogin" as s8
    state "PlayerJoinedGame" as s9
    state "PlayerSpawning" as s10
    state "PlayerSpawnedInWorld" as s11
    state "PlayerDisconnected" as s12
    state "WorldShuttingDown" as s13
    state "GameShutdown" as s14
    state "Hook sequence complete" as s15
    [*] --> s0
    s0 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6: unity-update
    s5 --> s7: game-update
    s5 --> s8: player-login
    s8 --> s9
    s9 --> s10
    s10 --> s11
    s11 --> s5
    s5 --> s12: player-disconnected
    s12 --> s5
    s5 --> s13: world-shutting-down
    s13 --> s14
    s14 --> s15
    s15 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Process start |  | initial | Server process has started and before GameAwake. |  |
| GameAwake |  | normal | Startup hook fired when the game awakens on the dedicated process. |  |
| GameStarting |  | normal | Startup hook fired while the game is starting. |  |
| GameStartDone |  | normal | Startup hook fired after game start completes. |  |
| CreateWorldDone |  | normal | Hook fired after the world has been created. |  |
| Running |  | normal | Server is running and can fire frame, player and shutdown hooks. |  |
| UnityUpdate hook |  | normal | Per-frame hook fired from the gmUpdate prologue. |  |
| GameUpdate hook |  | normal | Per-frame hook fired from the gmUpdate epilogue. |  |
| PlayerLogin |  | normal | Interruptible hook fired on the auth path when a client connects. |  |
| PlayerJoinedGame |  | normal | Hook fired after a player joins the game. |  |
| PlayerSpawning |  | normal | Hook fired while a player is being spawned into the world. |  |
| PlayerSpawnedInWorld |  | normal | Hook fired after the player is spawned in the world. |  |
| PlayerDisconnected |  | normal | Hook fired when a player disconnects from the server. |  |
| WorldShuttingDown |  | normal | Hook fired when the world is shutting down. |  |
| GameShutdown |  | normal | Final hook fired when the game shuts down. |  |
| Hook sequence complete |  | final | The ModEvents lifecycle reaches the shutdown end point. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Process start | automatic |  | GameAwake | Startup advances from process start to the GameAwake hook. |  |  | [`docs/loop/managers.md:89`](../../../docs/loop/managers.md#L89) |
| 1 | GameAwake | automatic |  | GameStarting | After GameAwake, startup advances to GameStarting. |  |  | [`docs/loop/managers.md:90`](../../../docs/loop/managers.md#L90) |
| 2 | GameStarting | automatic |  | GameStartDone | After GameStarting, startup advances to GameStartDone. |  |  | [`docs/loop/managers.md:91`](../../../docs/loop/managers.md#L91) |
| 3 | GameStartDone | automatic |  | CreateWorldDone | After GameStartDone, startup advances to CreateWorldDone. |  |  | [`docs/loop/managers.md:92`](../../../docs/loop/managers.md#L92) |
| 4 | CreateWorldDone | automatic |  | Running | After CreateWorldDone, the server is running and can fire runtime hooks. |  |  | [`docs/loop/managers.md:93`](../../../docs/loop/managers.md#L93) |
| 5 | Running | unity-update |  | UnityUpdate hook | Each frame the gmUpdate prologue fires UnityUpdate. |  |  | [`docs/loop/managers.md:94`](../../../docs/loop/managers.md#L94) |
| 6 | Running | game-update |  | GameUpdate hook | Each frame the gmUpdate epilogue fires GameUpdate. |  |  | [`docs/loop/managers.md:95`](../../../docs/loop/managers.md#L95) |
| 7 | Running | player-login |  | PlayerLogin | A client connect triggers PlayerLogin on the auth path. |  |  | [`docs/loop/managers.md:96`](../../../docs/loop/managers.md#L96) |
| 8 | PlayerLogin | automatic |  | PlayerJoinedGame | After PlayerLogin, a successful join fires PlayerJoinedGame. |  |  | [`docs/loop/managers.md:97`](../../../docs/loop/managers.md#L97) |
| 9 | PlayerJoinedGame | automatic |  | PlayerSpawning | After PlayerJoinedGame, the join sequence fires PlayerSpawning. |  |  | [`docs/loop/managers.md:98`](../../../docs/loop/managers.md#L98) |
| 10 | PlayerSpawning | automatic |  | PlayerSpawnedInWorld | After PlayerSpawning, the join sequence fires PlayerSpawnedInWorld. |  |  | [`docs/loop/managers.md:99`](../../../docs/loop/managers.md#L99) |
| 11 | PlayerSpawnedInWorld | automatic |  | Running | After PlayerSpawnedInWorld, the server returns to running. |  |  | [`docs/loop/managers.md:100`](../../../docs/loop/managers.md#L100) |
| 12 | Running | player-disconnected |  | PlayerDisconnected | A connected player leaving fires PlayerDisconnected. |  |  | [`docs/loop/managers.md:101`](../../../docs/loop/managers.md#L101) |
| 13 | PlayerDisconnected | automatic |  | Running | After PlayerDisconnected, the server returns to running. |  |  | [`docs/loop/managers.md:102`](../../../docs/loop/managers.md#L102) |
| 14 | Running | world-shutting-down |  | WorldShuttingDown | When the world shuts down, the server fires WorldShuttingDown. |  |  | [`docs/loop/managers.md:103`](../../../docs/loop/managers.md#L103) |
| 15 | WorldShuttingDown | automatic |  | GameShutdown | After WorldShuttingDown, the server fires GameShutdown. |  |  | [`docs/loop/managers.md:104`](../../../docs/loop/managers.md#L104) |
| 16 | GameShutdown | automatic |  | Hook sequence complete | GameShutdown ends the ModEvents lifecycle sequence. |  |  | [`docs/loop/managers.md:105`](../../../docs/loop/managers.md#L105) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `unity-update` | UnityUpdate per frame prologue | Fired on each frame from the gmUpdate prologue through the SUnityUpdate mod event. |
| `game-update` | GameUpdate per frame epilogue | Fired on each frame from the gmUpdate epilogue through the SGameUpdate mod event. |
| `player-login` | Client connect | A client connects and enters the PlayerLogin hook on the auth path. |
| `player-disconnected` | Player disconnected | A connected player disconnects and fires the PlayerDisconnected hook before returning to running. |
| `world-shutting-down` | World shutting down | The world begins shutdown, firing WorldShuttingDown before GameShutdown. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `ModEvents::.cctor` | source | [`docs/loop/managers.md`](../../../docs/loop/managers.md) |
| `GameManager::gmUpdate` | source | [`docs/loop/managers.md`](../../../docs/loop/managers.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Stock V3.1.0 had 15 of 22 ModEvents events subscribed by GameCore, and the EfficientServer plus APM bridge stack added one anonymous GameStartDone handler.

## Notes

- ModEvents subscribe sets are content and mod dependent; only the hook field names are closed from the assembly.
