# admin state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

10 machines, 85 states, 118 transitions. 7 of 7 corpus documents ruled on.

## Hierarchy

- [Admin slice dispatcher](admin-overview.md) (dispatcher, level 1, 10 states)
  - [Console command dispatch](console-commands-dispatch.md) (dispatcher, level 2, 14 states)
  - [Dedicated server boot sequence](server-lifecycle-boot.md) (lifecycle, level 2, 10 states)
  - [Game state day and blood moon cycle](server-lifecycle-rounds.md) (fsm, level 2, 4 states)
  - [Mod load pipeline](mod-loading-load-state.md) (lifecycle, level 2, 8 states)
  - [Player join and persistence](server-lifecycle-player-join.md) (lifecycle, level 2, 12 states)
  - [Server join authorizer chain](platform-auth-authorizer-chain.md) (protocol, level 2, 7 states)
  - [Server-Sent Events lifecycle](webserver-sse-lifecycle.md) (protocol, level 2, 7 states)
  - [Telnet connection lifecycle](console-commands-telnet.md) (protocol, level 2, 7 states)
  - [Web authentication and session](webserver-auth-session.md) (protocol, level 2, 6 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [Admin slice dispatcher](admin-overview.md) | dispatcher | 1 | 10 | 18 | source | Slice dispatcher for admin: routes from idle into each admin state machine and returns to idle when that machine completes. |
| [Console command dispatch](console-commands-dispatch.md) | dispatcher | 2 | 14 | 18 | source | Console input from networked clients, the web API, telnet, stdin or the local console is checked for permission when remote, tokenized, looked up, gated by device and menu rules, and executed or rejected with an outcome. |
| [Dedicated server boot sequence](server-lifecycle-boot.md) | lifecycle | 2 | 10 | 10 | source | The dedicated process boots through StartGame and startGameCo, reads the EAC advisory without a managed abort, creates or loads the world, initializes the game state and enters the running frame loop until shutdown saves and cleans up. |
| [Game state day and blood moon cycle](server-lifecycle-rounds.md) | fsm | 2 | 4 | 5 | source | The GameStateManager world clock alternates day and night, and on a blood moon day enters the blood moon day and night states before returning to day on the next dawn and round advance. |
| [Mod load pipeline](mod-loading-load-state.md) | lifecycle | 2 | 8 | 10 | source | Mod discovery parses ModInfo.xml, then either skips EAC-incompatible code mods, loads assemblies, initializes IModApi code and patches content to reach loaded, or records a failure terminal state. |
| [Player join and persistence](server-lifecycle-player-join.md) | lifecycle | 2 | 12 | 13 | source | A joining client authenticates, loads or creates player data, gets an entity spawned and enters active ticking, with periodic saves and a final save plus persistent list update on disconnect. |
| [Server join authorizer chain](platform-auth-authorizer-chain.md) | protocol | 2 | 7 | 12 | source | AuthorizationManager.Authorize walks ordered authorizers for a joining player, skipping inactive or platform-mismatched ones, waiting on async results, advancing on accepts and kicking on denials until the chain finishes or allows the player. |
| [Server-Sent Events lifecycle](webserver-sse-lifecycle.md) | protocol | 2 | 7 | 8 | source | An SSE request validates the events query parameter and event name, subscribes an SseClient, streams enqueued events through the queue thread, and closes on client disconnect, handler failure or shutdown. |
| [Telnet connection lifecycle](console-commands-telnet.md) | protocol | 2 | 7 | 11 | source | Each accepted telnet client moves from connected through optional password authentication into the command loop, executes command lines asynchronously, and closes on exit, socket loss or too many failed logins. |
| [Web authentication and session](webserver-auth-session.md) | protocol | 2 | 6 | 13 | source | Web requests are handled anonymously or through userpass, Steam OpenID or userId login routes, create an authenticated session with a sid cookie and matching IP, and drop back to anonymous on logout or sid or IP mismatch. |
