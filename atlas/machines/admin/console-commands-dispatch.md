# Console command dispatch

Generated from [`data/admin/console-commands-dispatch.json`](../../data/admin/console-commands-dispatch.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

Console input from networked clients, the web API, telnet, stdin or the local console is checked for permission when remote, tokenized, looked up, gated by device and menu rules, and executed or rejected with an outcome.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/console-commands-dispatch)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 2 (Feature) | 14 | 18 |  |

![Console command dispatch](../../svg/admin/console-commands-dispatch.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Command source" as s0
    state "Permission check" as s1
    state "Received by dispatcher" as s2
    state "Tokenized" as s3
    state "Lookup command" as s4
    state "Device and menu gate" as s5
    state "Executing command" as s6
    state "Output produced" as s7
    state "Command errored" as s8
    state "Denied" as s9
    state "Blocked by run gate" as s10
    state "Unknown command" as s11
    state "Empty input" as s12
    state "Dispatch complete" as s13
    [*] --> s0
    s0 --> s1: networked-or-web
    s0 --> s2: trusted-console
    s1 --> s9: permission-denied
    s1 --> s2: permission-allowed
    s2 --> s3
    s3 --> s12: no-tokens
    s3 --> s4: command-name-present
    s4 --> s11: unknown-command
    s4 --> s5: command-found
    s5 --> s10: gates-fail
    s5 --> s6: gates-pass
    s6 --> s7
    s6 --> s8: execute-throws
    s7 --> s13
    s9 --> s13
    s10 --> s13
    s11 --> s13
    s12 --> s13
    s8 --> [*]
    s13 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Command source |  | initial | A command line enters from one of the console, telnet, stdin, in-game or web connection sources. |  |
| Permission check |  | normal | Upstream permission check for networked client commands and web API commands before executeCommand. |  |
| Received by dispatcher |  | normal | The command line is accepted for executeCommand processing. |  |
| Tokenized |  | normal | The command line has been split by the quote-aware tokenizeCommand routine. |  |
| Lookup command |  | normal | The first token is looked up in the command registry through GetCommand. |  |
| Device and menu gate |  | normal | The resolved command is checked against CanExecuteForDevice and AllowedInMainMenu. |  |
| Executing command |  | normal | The command Execute method is running with the parsed parameters and sender info. |  |
| Output produced |  | normal | The command executed normally and produced output for the originating connection. |  |
| Command errored |  | final | Execute threw an exception and the exception was logged rather than producing normal output. |  |
| Denied |  | normal | The remote permission gate rejected the command with a permission error. |  |
| Blocked by run gate |  | normal | The command was resolved but the device or main-menu gate refused to run it. |  |
| Unknown command |  | normal | The command name was not present in the registry and an unknown command output was returned. |  |
| Empty input |  | normal | The tokenizer produced no tokens so the command line was ignored. |  |
| Dispatch complete |  | final | The console dispatch outcome has been returned to the origin connection. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Command source | networked-or-web |  | Permission check | Networked client and web API commands enter the upstream permission check. |  |  | [`docs/admin/console-commands.md:132`](../../../docs/admin/console-commands.md#L132) |
| 1 | Command source | trusted-console |  | Received by dispatcher | Telnet, stdin and local console input go directly to the dispatcher without per-command permission levels. |  |  | [`docs/admin/console-commands.md:133`](../../../docs/admin/console-commands.md#L133) |
| 2 | Permission check | permission-denied |  | Denied | When AdminTools.CommandAllowedFor is false, the request is denied. |  |  | [`docs/admin/console-commands.md:134`](../../../docs/admin/console-commands.md#L134) |
| 3 | Permission check | permission-allowed |  | Received by dispatcher | When the permission gate allows the command, it is received for dispatch. |  |  | [`docs/admin/console-commands.md:135`](../../../docs/admin/console-commands.md#L135) |
| 4 | Received by dispatcher | automatic |  | Tokenized | The received line is split by the quote-aware tokenizer. |  |  | [`docs/admin/console-commands.md:136`](../../../docs/admin/console-commands.md#L136) |
| 5 | Tokenized | no-tokens |  | Empty input | When tokenization produces no tokens, the input is ignored. |  |  | [`docs/admin/console-commands.md:137`](../../../docs/admin/console-commands.md#L137) |
| 6 | Tokenized | command-name-present |  | Lookup command | With a first token available, the dispatcher looks up GetCommand for the name. |  |  | [`docs/admin/console-commands.md:138`](../../../docs/admin/console-commands.md#L138) |
| 7 | Lookup command | unknown-command |  | Unknown command | An unknown command name produces the unknown command output outcome. |  |  | [`docs/admin/console-commands.md:139`](../../../docs/admin/console-commands.md#L139) |
| 8 | Lookup command | command-found |  | Device and menu gate | A found command advances to the device and main-menu gate. |  |  | [`docs/admin/console-commands.md:140`](../../../docs/admin/console-commands.md#L140) |
| 9 | Device and menu gate | gates-fail |  | Blocked by run gate | When CanExecuteForDevice or AllowedInMainMenu is false, the command is blocked. |  |  | [`docs/admin/console-commands.md:141`](../../../docs/admin/console-commands.md#L141) |
| 10 | Device and menu gate | gates-pass |  | Executing command | When the device and main-menu gates pass, the command runs. |  |  | [`docs/admin/console-commands.md:142`](../../../docs/admin/console-commands.md#L142) |
| 11 | Executing command | automatic |  | Output produced | When command.Execute returns normally, the command output is produced. |  |  | [`docs/admin/console-commands.md:143`](../../../docs/admin/console-commands.md#L143) |
| 12 | Executing command | execute-throws |  | Command errored | When command.Execute throws, the exception is logged. |  |  | [`docs/admin/console-commands.md:144`](../../../docs/admin/console-commands.md#L144) |
| 13 | Output produced | automatic |  | Dispatch complete | Normal command output completes the dispatch flow. |  |  | [`docs/admin/console-commands.md:145`](../../../docs/admin/console-commands.md#L145) |
| 14 | Denied | automatic |  | Dispatch complete | A denied remote command completes the dispatch flow as denied. |  |  | [`docs/admin/console-commands.md:146`](../../../docs/admin/console-commands.md#L146) |
| 15 | Blocked by run gate | automatic |  | Dispatch complete | A gate-blocked command completes the dispatch flow. |  |  | [`docs/admin/console-commands.md:147`](../../../docs/admin/console-commands.md#L147) |
| 16 | Unknown command | automatic |  | Dispatch complete | An unknown command completes the dispatch flow with its error output. |  |  | [`docs/admin/console-commands.md:148`](../../../docs/admin/console-commands.md#L148) |
| 17 | Empty input | automatic |  | Dispatch complete | Empty tokenized input completes the dispatch flow with no action. |  |  | [`docs/admin/console-commands.md:149`](../../../docs/admin/console-commands.md#L149) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `networked-or-web` | Networked client or web API | The command arrives through ServerConsoleCommand or the web Command API and must pass the permission gate. |
| `trusted-console` | Telnet, stdin or local console | The command arrives on a trusted local operator channel and skips the per-command permission check. |
| `permission-denied` | AdminTools.CommandAllowedFor false | The remote permission check fails and the command is denied with a permission error. |
| `permission-allowed` | Permission allowed | The remote permission check passes and the command line proceeds to tokenization. |
| `no-tokens` | No tokens | The quote-aware tokenizer produces no tokens, so the command line is ignored. |
| `command-name-present` | First token present | Tokenization produced a command name, so the dispatcher looks it up. |
| `unknown-command` | Unknown command | GetCommand does not find the command name, so an unknown command outcome is returned. |
| `command-found` | Command found | GetCommand resolves the name, so the dispatcher moves to the device and main-menu gates. |
| `gates-fail` | Device or main-menu gate fails | CanExecuteForDevice or AllowedInMainMenu rejects the command and the dispatch is blocked. |
| `gates-pass` | Device and main-menu gates pass | The command run-context gates pass and Execute is called. |
| `execute-throws` | Execute throws | The command Execute call throws an exception and the error is logged. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `SdtdConsole::executeCommand` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |
| `SdtdConsole::ExecuteSync` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |
| `SdtdConsole::GetCommand` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |
| `ConnectionManager::ServerConsoleCommand` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |
| `AdminTools::CommandAllowedFor` | source | [`docs/admin/console-commands.md`](../../../docs/admin/console-commands.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The networked client path checks AdminTools.CommandAllowedFor before dispatching, while telnet and stdin skip per-command permission levels as a trusted local operator channel.

## Notes

- executeCommand itself does not check the permission level; the permission check lives upstream at the networked or web trust boundary.
