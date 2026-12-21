# Chat server routing

Generated from [`data/social/chat-server-routing.json`](../../data/social/chat-server-routing.json). Do not edit.

[Atlas](../../README.md) / [social](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Social slice dispatcher](social-overview.md)

GameManager.ChatMessageServer handles an incoming NetPackageChat by escaping BB codes, running the interruptible ModEvents.ChatMessage hook, logging, and fanning out. A consuming mod handler drops the message; otherwise the sender-supplied recipientEntityIds list decides between targeted delivery and broadcast, while EChatType is only carried through for display.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/chat-server-routing)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 4 |  |

![Chat server routing](../../svg/social/chat-server-routing.svg)

```mermaid
stateDiagram-v2
    state "Received" as s0
    state "Mod hook" as s1
    state "Suppressed" as s2
    state "Targeted" as s3
    state "Broadcast" as s4
    [*] --> s0
    s0 --> s1
    s1 --> s2: mod-handled
    s1 --> s3: targeted-delivery
    s1 --> s4: broadcast-delivery
    s2 --> [*]
    s3 --> [*]
    s4 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Received |  | initial | NetPackageChat arrived from a client; ProcessPackage routes it into ChatMessageServer on the server. |  |
| Mod hook |  | normal | ChatMessageServer escaped BB codes and ran the interruptible ModEvents.ChatMessage hook after logging. |  |
| Suppressed |  | final | A mod handler consumed the chat, so the message is dropped. |  |
| Targeted |  | final | The server sends the package to each listed recipient's ClientInfo. |  |
| Broadcast |  | final | The server sends the package to all clients. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Received | automatic |  | Mod hook | The server path escapes BB codes, logs, and invokes the interruptible ModEvents.ChatMessage hook. |  | `GameManager.ChatMessageServer` | [`docs/social/chat.md:55`](../../../docs/social/chat.md#L55) |
| 1 | Mod hook | mod-handled |  | Suppressed | A handler consumes the message, so ChatMessageServer drops it. |  |  | [`docs/social/chat.md:56`](../../../docs/social/chat.md#L56) |
| 2 | Mod hook | targeted-delivery |  | Targeted | The package has a non-empty recipientEntityIds list and is sent only to those clients. |  |  | [`docs/social/chat.md:57`](../../../docs/social/chat.md#L57) |
| 3 | Mod hook | broadcast-delivery |  | Broadcast | The package has an empty recipientEntityIds list and is sent to all clients. |  |  | [`docs/social/chat.md:58`](../../../docs/social/chat.md#L58) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `mod-handled` | A ChatMessage handler consumes the message | A ModEvents.ChatMessage handler handles the message, so ChatMessageServer drops it instead of routing. |
| `targeted-delivery` | recipientEntityIds is non-empty | The package carries recipient entity ids, so the server sends only to those clients' ClientInfo. |
| `broadcast-delivery` | recipientEntityIds is empty | The package carries no recipient list, so the server broadcasts to all clients. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `NetPackageChat::ProcessPackage` | source | [`docs/social/chat.md`](../../../docs/social/chat.md) |
| `NetPackageChat::write` | source | [`docs/social/chat.md`](../../../docs/social/chat.md) |
| `GameManager::ChatMessageServer` | source | [`docs/social/chat.md`](../../../docs/social/chat.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The server does not resolve party or friends membership for chat; it trusts the sender-supplied recipientEntityIds list.

## Notes

- The routing decision is recipient-list based, not channel based: the sender client supplies recipient ids for party or whisper messages, and the server carries EChatType through for client display.
- Command handling for a slash-prefixed message and the Discord relay are separate paths outside ChatMessageServer; system notifications use EnumGameMessages through GameManager.GameMessage.
