# Admin slice dispatcher

Generated from [`data/admin/admin-overview.json`](../../data/admin/admin-overview.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md)

Slice dispatcher for admin: routes from idle into each admin state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/admin-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 10 | 18 |  |

![Admin slice dispatcher](../../svg/admin/admin-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "Console command dispatch" as s1
    state "Telnet connection lifecycle" as s2
    state "Mod load pipeline" as s3
    state "Server join authorizer chain" as s4
    state "Dedicated server boot sequence" as s5
    state "Player join and persistence" as s6
    state "Game state day and blood moon cycle" as s7
    state "Web authentication and session" as s8
    state "Server-Sent Events lifecycle" as s9
    [*] --> s0
    s0 --> s1: to-console-commands-dispatch
    s1 --> s0: done
    s0 --> s2: to-console-commands-telnet
    s2 --> s0: done
    s0 --> s3: to-mod-loading-load-state
    s3 --> s0: done
    s0 --> s4: to-platform-auth-authorizer-chain
    s4 --> s0: done
    s0 --> s5: to-server-lifecycle-boot
    s5 --> s0: done
    s0 --> s6: to-server-lifecycle-player-join
    s6 --> s0: done
    s0 --> s7: to-server-lifecycle-rounds
    s7 --> s0: done
    s0 --> s8: to-webserver-auth-session
    s8 --> s0: done
    s0 --> s9: to-webserver-sse-lifecycle
    s9 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| Console command dispatch |  | normal | Console input from networked clients, the web API, telnet, stdin or the local console is checked for permission when remote, tokenized, looked up, gated by device and menu rules, and executed or rejected with an outcome. | [Console command dispatch](console-commands-dispatch.md) |
| Telnet connection lifecycle |  | normal | Each accepted telnet client moves from connected through optional password authentication into the command loop, executes command lines asynchronously, and closes on exit, socket loss or too many failed logins. | [Telnet connection lifecycle](console-commands-telnet.md) |
| Mod load pipeline |  | normal | Mod discovery parses ModInfo.xml, then either skips EAC-incompatible code mods, loads assemblies, initializes IModApi code and patches content to reach loaded, or records a failure terminal state. | [Mod load pipeline](mod-loading-load-state.md) |
| Server join authorizer chain |  | normal | AuthorizationManager.Authorize walks ordered authorizers for a joining player, skipping inactive or platform-mismatched ones, waiting on async results, advancing on accepts and kicking on denials until the chain. | [Server join authorizer chain](platform-auth-authorizer-chain.md) |
| Dedicated server boot sequence |  | normal | The dedicated process boots through StartGame and startGameCo, reads the EAC advisory without a managed abort, creates or loads the world, initializes the game state and enters the running frame loop until shutdown. | [Dedicated server boot sequence](server-lifecycle-boot.md) |
| Player join and persistence |  | normal | A joining client authenticates, loads or creates player data, gets an entity spawned and enters active ticking, with periodic saves and a final save plus persistent list update on disconnect. | [Player join and persistence](server-lifecycle-player-join.md) |
| Game state day and blood moon cycle |  | normal | The GameStateManager world clock alternates day and night, and on a blood moon day enters the blood moon day and night states before returning to day on the next dawn and round advance. | [Game state day and blood moon cycle](server-lifecycle-rounds.md) |
| Web authentication and session |  | normal | Web requests are handled anonymously or through userpass, Steam OpenID or userId login routes, create an authenticated session with a sid cookie and matching IP, and drop back to anonymous on logout or sid or IP. | [Web authentication and session](webserver-auth-session.md) |
| Server-Sent Events lifecycle |  | normal | An SSE request validates the events query parameter and event name, subscribes an SseClient, streams enqueued events through the queue thread, and closes on client disconnect, handler failure or shutdown. | [Server-Sent Events lifecycle](webserver-sse-lifecycle.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-console-commands-dispatch |  | Console command dispatch | Route from idle into the console-commands-dispatch machine. |  |  | [`docs/admin/console-commands.md:132`](../../../docs/admin/console-commands.md#L132) |
| 1 | Console command dispatch | done |  | Idle | The console-commands-dispatch machine completes and returns control to idle. |  |  | [`docs/admin/console-commands.md:132`](../../../docs/admin/console-commands.md#L132) |
| 2 | Idle | to-console-commands-telnet |  | Telnet connection lifecycle | Route from idle into the console-commands-telnet machine. |  |  | [`docs/admin/console-commands.md:223`](../../../docs/admin/console-commands.md#L223) |
| 3 | Telnet connection lifecycle | done |  | Idle | The console-commands-telnet machine completes and returns control to idle. |  |  | [`docs/admin/console-commands.md:223`](../../../docs/admin/console-commands.md#L223) |
| 4 | Idle | to-mod-loading-load-state |  | Mod load pipeline | Route from idle into the mod-loading-load-state machine. |  |  | [`docs/admin/mod-loading.md:101`](../../../docs/admin/mod-loading.md#L101) |
| 5 | Mod load pipeline | done |  | Idle | The mod-loading-load-state machine completes and returns control to idle. |  |  | [`docs/admin/mod-loading.md:101`](../../../docs/admin/mod-loading.md#L101) |
| 6 | Idle | to-platform-auth-authorizer-chain |  | Server join authorizer chain | Route from idle into the platform-auth-authorizer-chain machine. |  |  | [`docs/admin/platform-auth.md:179`](../../../docs/admin/platform-auth.md#L179) |
| 7 | Server join authorizer chain | done |  | Idle | The platform-auth-authorizer-chain machine completes and returns control to idle. |  |  | [`docs/admin/platform-auth.md:179`](../../../docs/admin/platform-auth.md#L179) |
| 8 | Idle | to-server-lifecycle-boot |  | Dedicated server boot sequence | Route from idle into the server-lifecycle-boot machine. |  |  | [`docs/admin/server-lifecycle.md:56`](../../../docs/admin/server-lifecycle.md#L56) |
| 9 | Dedicated server boot sequence | done |  | Idle | The server-lifecycle-boot machine completes and returns control to idle. |  |  | [`docs/admin/server-lifecycle.md:56`](../../../docs/admin/server-lifecycle.md#L56) |
| 10 | Idle | to-server-lifecycle-player-join |  | Player join and persistence | Route from idle into the server-lifecycle-player-join machine. |  |  | [`docs/admin/server-lifecycle.md:311`](../../../docs/admin/server-lifecycle.md#L311) |
| 11 | Player join and persistence | done |  | Idle | The server-lifecycle-player-join machine completes and returns control to idle. |  |  | [`docs/admin/server-lifecycle.md:311`](../../../docs/admin/server-lifecycle.md#L311) |
| 12 | Idle | to-server-lifecycle-rounds |  | Game state day and blood moon cycle | Route from idle into the server-lifecycle-rounds machine. |  |  | [`docs/admin/server-lifecycle.md:103`](../../../docs/admin/server-lifecycle.md#L103) |
| 13 | Game state day and blood moon cycle | done |  | Idle | The server-lifecycle-rounds machine completes and returns control to idle. |  |  | [`docs/admin/server-lifecycle.md:103`](../../../docs/admin/server-lifecycle.md#L103) |
| 14 | Idle | to-webserver-auth-session |  | Web authentication and session | Route from idle into the webserver-auth-session machine. |  |  | [`docs/admin/webserver.md:106`](../../../docs/admin/webserver.md#L106) |
| 15 | Web authentication and session | done |  | Idle | The webserver-auth-session machine completes and returns control to idle. |  |  | [`docs/admin/webserver.md:106`](../../../docs/admin/webserver.md#L106) |
| 16 | Idle | to-webserver-sse-lifecycle |  | Server-Sent Events lifecycle | Route from idle into the webserver-sse-lifecycle machine. |  |  | [`docs/admin/webserver.md:248`](../../../docs/admin/webserver.md#L248) |
| 17 | Server-Sent Events lifecycle | done |  | Idle | The webserver-sse-lifecycle machine completes and returns control to idle. |  |  | [`docs/admin/webserver.md:248`](../../../docs/admin/webserver.md#L248) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-console-commands-dispatch` | Start Console command dispatch | The dispatcher routes into the console-commands-dispatch state machine. |
| `to-console-commands-telnet` | Start Telnet connection lifecycle | The dispatcher routes into the console-commands-telnet state machine. |
| `to-mod-loading-load-state` | Start Mod load pipeline | The dispatcher routes into the mod-loading-load-state state machine. |
| `to-platform-auth-authorizer-chain` | Start Server join authorizer chain | The dispatcher routes into the platform-auth-authorizer-chain state machine. |
| `to-server-lifecycle-boot` | Start Dedicated server boot sequence | The dispatcher routes into the server-lifecycle-boot state machine. |
| `to-server-lifecycle-player-join` | Start Player join and persistence | The dispatcher routes into the server-lifecycle-player-join state machine. |
| `to-server-lifecycle-rounds` | Start Game state day and blood moon cycle | The dispatcher routes into the server-lifecycle-rounds state machine. |
| `to-webserver-auth-session` | Start Web authentication and session | The dispatcher routes into the webserver-auth-session state machine. |
| `to-webserver-sse-lifecycle` | Start Server-Sent Events lifecycle | The dispatcher routes into the webserver-sse-lifecycle state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `SdtdConsole::executeCommand` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |

## Sub-machines

- [Console command dispatch](console-commands-dispatch.md) · Console input from networked clients, the web API, telnet, stdin or the local console is checked for permission when remote, tokenized, looked up, gated by device and menu rules, and executed or rejected with an outcome.
- [Dedicated server boot sequence](server-lifecycle-boot.md) · The dedicated process boots through StartGame and startGameCo, reads the EAC advisory without a managed abort, creates or loads the world, initializes the game state and enters the running frame loop until shutdown saves and cleans up.
- [Game state day and blood moon cycle](server-lifecycle-rounds.md) · The GameStateManager world clock alternates day and night, and on a blood moon day enters the blood moon day and night states before returning to day on the next dawn and round advance.
- [Mod load pipeline](mod-loading-load-state.md) · Mod discovery parses ModInfo.xml, then either skips EAC-incompatible code mods, loads assemblies, initializes IModApi code and patches content to reach loaded, or records a failure terminal state.
- [Player join and persistence](server-lifecycle-player-join.md) · A joining client authenticates, loads or creates player data, gets an entity spawned and enters active ticking, with periodic saves and a final save plus persistent list update on disconnect.
- [Server join authorizer chain](platform-auth-authorizer-chain.md) · AuthorizationManager.Authorize walks ordered authorizers for a joining player, skipping inactive or platform-mismatched ones, waiting on async results, advancing on accepts and kicking on denials until the chain finishes or allows the player.
- [Server-Sent Events lifecycle](webserver-sse-lifecycle.md) · An SSE request validates the events query parameter and event name, subscribes an SseClient, streams enqueued events through the queue thread, and closes on client disconnect, handler failure or shutdown.
- [Telnet connection lifecycle](console-commands-telnet.md) · Each accepted telnet client moves from connected through optional password authentication into the command loop, executes command lines asynchronously, and closes on exit, socket loss or too many failed logins.
- [Web authentication and session](webserver-auth-session.md) · Web requests are handled anonymously or through userpass, Steam OpenID or userId login routes, create an authenticated session with a sid cookie and matching IP, and drop back to anonymous on logout or sid or IP mismatch.
