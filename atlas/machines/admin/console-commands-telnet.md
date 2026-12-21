# Telnet connection lifecycle

Generated from [`data/admin/console-commands-telnet.json`](../../data/admin/console-commands-telnet.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

Each accepted telnet client moves from connected through optional password authentication into the command loop, executes command lines asynchronously, and closes on exit, socket loss or too many failed logins.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/console-commands-telnet)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| protocol | 2 (Feature) | 7 | 11 |  |

![Telnet connection lifecycle](../../svg/admin/console-commands-telnet.svg)

```mermaid
stateDiagram-v2
    state "Connected" as s0
    state "Awaiting password" as s1
    state "Authenticated" as s2
    state "Command loop" as s3
    state "Execute command" as s4
    state "Closed" as s5
    state "Telnet complete" as s6
    [*] --> s0
    s0 --> s1: auth-enabled
    s0 --> s2: auth-disabled
    s1 --> s2: password-ok
    s1 --> s1: password-wrong
    s1 --> s5: too-many-failures
    s2 --> s3
    s3 --> s4: line-submitted
    s4 --> s3
    s3 --> s5: exit-command
    s3 --> s5: connection-lost
    s5 --> s6
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Connected |  | initial | A telnet client socket has been accepted and the connection object is waiting to decide authentication. |  |
| Awaiting password |  | normal | Authentication is enabled and the client must send the telnet password before commands run. |  |
| Authenticated |  | normal | The client is authenticated or authentication is disabled, so it may enter the command loop. |  |
| Command loop |  | normal | The connection reads and writes through its HandlerThread while the connection remains usable. |  |
| Execute command |  | normal | A submitted line is handed to SdtdConsole.ExecuteAsync with this connection as the target. |  |
| Closed |  | normal | The telnet connection has ended and released its resources. |  |
| Telnet complete |  | final | The telnet connection lifecycle reaches its terminal state. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Connected | auth-enabled |  | Awaiting password | If telnet auth is enabled, the server prompts for a password. |  |  | [`docs/admin/console-commands.md:223`](../../../docs/admin/console-commands.md#L223) |
| 1 | Connected | auth-disabled |  | Authenticated | If telnet auth is disabled, the connection becomes authenticated immediately. |  |  | [`docs/admin/console-commands.md:224`](../../../docs/admin/console-commands.md#L224) |
| 2 | Awaiting password | password-ok |  | Authenticated | A passing authenticate(line) call logs the connection on. |  |  | [`docs/admin/console-commands.md:225`](../../../docs/admin/console-commands.md#L225) |
| 3 | Awaiting password | password-wrong |  | Awaiting password | A wrong password runs RegisterFailedLogin and keeps the connection awaiting a password. |  |  | [`docs/admin/console-commands.md:226`](../../../docs/admin/console-commands.md#L226) |
| 4 | Awaiting password | too-many-failures |  | Closed | Too many failed login attempts close the connection. |  |  | [`docs/admin/console-commands.md:227`](../../../docs/admin/console-commands.md#L227) |
| 5 | Authenticated | automatic |  | Command loop | An authenticated connection enters its reading and input submission loop. |  |  | [`docs/admin/console-commands.md:228`](../../../docs/admin/console-commands.md#L228) |
| 6 | Command loop | line-submitted |  | Execute command | A completed command line is sent to SdtdConsole.ExecuteAsync. |  |  | [`docs/admin/console-commands.md:229`](../../../docs/admin/console-commands.md#L229) |
| 7 | Execute command | automatic |  | Command loop | After the console accepts the asynchronous command, the connection returns to the command loop. |  |  | [`docs/admin/console-commands.md:230`](../../../docs/admin/console-commands.md#L230) |
| 8 | Command loop | exit-command |  | Closed | Receiving the exit line closes the connection. |  |  | [`docs/admin/console-commands.md:231`](../../../docs/admin/console-commands.md#L231) |
| 9 | Command loop | connection-lost |  | Closed | A closed socket or ConnectionUsable false closes the connection. |  |  | [`docs/admin/console-commands.md:232`](../../../docs/admin/console-commands.md#L232) |
| 10 | Closed | automatic |  | Telnet complete | The closed telnet connection reaches the end of its lifecycle. |  |  | [`docs/admin/console-commands.md:233`](../../../docs/admin/console-commands.md#L233) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `auth-enabled` | Authentication enabled | Telnet auth is enabled so the connection must present a password before any command runs. |
| `auth-disabled` | Authentication disabled | Telnet auth is disabled so the connection is authenticated immediately on connect. |
| `password-ok` | authenticate(line) ok | The presented password passes authenticate and the server replies Logon successful. |
| `password-wrong` | Password incorrect | A wrong password runs RegisterFailedLogin and returns the connection to awaiting the password. |
| `too-many-failures` | Too many failed attempts | Repeated failed attempts reach the failure limit and close the connection. |
| `line-submitted` | Command line submitted | A completed line is submitted to SdtdConsole.ExecuteAsync for this connection. |
| `exit-command` | Line equals exit | The client submitted the exit line and the connection closes. |
| `connection-lost` | Socket closed or unusable | The socket closed or ConnectionUsable became false and the connection closes. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `TelnetConnection::authenticate` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |
| `TelnetConnection::submitInput` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |
| `TelnetConnection::handleReading` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |
| `TelnetConnection::HandlerThread` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |
| `TelnetConsole::AcceptClient` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |

## Notes

- Login lockout is per endpoint through loginAttemptsPerIP and LoginAttempts, with AcceptClient refusing banned endpoints before creating a connection.
