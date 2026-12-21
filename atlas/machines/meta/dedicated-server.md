# 7 Days to Die dedicated server

Generated from [`data/meta/dedicated-server.json`](../../data/meta/dedicated-server.json). Do not edit.

[Atlas](../../README.md) / [meta](README.md)

Top-level dedicated-server dispatcher: routes from idle into each slice overview machine and returns to idle when that overview completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/dedicated-server)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 0 (Process) | 10 | 18 |  |

![7 Days to Die dedicated server](../../svg/meta/dedicated-server.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "Admin slice dispatcher" as s1
    state "Content slice dispatcher" as s2
    state "Entities slice dispatcher" as s3
    state "Gameplay slice dispatcher" as s4
    state "Loop slice dispatcher" as s5
    state "Meta slice dispatcher" as s6
    state "Network slice dispatcher" as s7
    state "Social slice dispatcher" as s8
    state "World slice dispatcher" as s9
    [*] --> s0
    s0 --> s1: to-admin-overview
    s1 --> s0: done
    s0 --> s2: to-content-overview
    s2 --> s0: done
    s0 --> s3: to-entities-overview
    s3 --> s0: done
    s0 --> s4: to-gameplay-overview
    s4 --> s0: done
    s0 --> s5: to-loop-overview
    s5 --> s0: done
    s0 --> s6: to-meta-overview
    s6 --> s0: done
    s0 --> s7: to-network-overview
    s7 --> s0: done
    s0 --> s8: to-social-overview
    s8 --> s0: done
    s0 --> s9: to-world-overview
    s9 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dedicated-server root dispatcher waits for a slice overview machine to start. |  |
| Admin slice dispatcher |  | normal | Slice dispatcher for admin: routes from idle into each admin state machine and returns to idle when that machine completes. | [Admin slice dispatcher](../admin/admin-overview.md) |
| Content slice dispatcher |  | normal | Slice dispatcher for content: routes from idle into each content state machine and returns to idle when that machine completes. | [Content slice dispatcher](../content/content-overview.md) |
| Entities slice dispatcher |  | normal | Slice dispatcher for entities: routes from idle into each entities state machine and returns to idle when that machine completes. | [Entities slice dispatcher](../entities/entities-overview.md) |
| Gameplay slice dispatcher |  | normal | Slice dispatcher for gameplay: routes from idle into each gameplay state machine and returns to idle when that machine completes. | [Gameplay slice dispatcher](../gameplay/gameplay-overview.md) |
| Loop slice dispatcher |  | normal | Slice dispatcher for loop: routes from idle into each loop state machine and returns to idle when that machine completes. | [Loop slice dispatcher](../loop/loop-overview.md) |
| Meta slice dispatcher |  | normal | Slice dispatcher for meta: routes from idle into each meta state machine and returns to idle when that machine completes. | [Meta slice dispatcher](meta-overview.md) |
| Network slice dispatcher |  | normal | Slice dispatcher for network: routes from idle into each network state machine and returns to idle when that machine completes. | [Network slice dispatcher](../network/network-overview.md) |
| Social slice dispatcher |  | normal | Slice dispatcher for social: routes from idle into each social state machine and returns to idle when that machine completes. | [Social slice dispatcher](../social/social-overview.md) |
| World slice dispatcher |  | normal | Slice dispatcher for world: routes from idle into each world state machine and returns to idle when that machine completes. | [World slice dispatcher](../world/world-overview.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-admin-overview |  | Admin slice dispatcher | Route from idle into the admin-overview overview machine. |  |  | [`docs/admin/console-commands.md:132`](../../../docs/admin/console-commands.md#L132) |
| 1 | Admin slice dispatcher | done |  | Idle | The admin-overview overview completes and returns control to the root idle state. |  |  | [`docs/admin/console-commands.md:132`](../../../docs/admin/console-commands.md#L132) |
| 2 | Idle | to-content-overview |  | Content slice dispatcher | Route from idle into the content-overview overview machine. |  |  | [`docs/content/game-events.md:203`](../../../docs/content/game-events.md#L203) |
| 3 | Content slice dispatcher | done |  | Idle | The content-overview overview completes and returns control to the root idle state. |  |  | [`docs/content/game-events.md:203`](../../../docs/content/game-events.md#L203) |
| 4 | Idle | to-entities-overview |  | Entities slice dispatcher | Route from idle into the entities-overview overview machine. |  |  | [`docs/entities/closed-gaps.md:92`](../../../docs/entities/closed-gaps.md#L92) |
| 5 | Entities slice dispatcher | done |  | Idle | The entities-overview overview completes and returns control to the root idle state. |  |  | [`docs/entities/closed-gaps.md:92`](../../../docs/entities/closed-gaps.md#L92) |
| 6 | Idle | to-gameplay-overview |  | Gameplay slice dispatcher | Route from idle into the gameplay-overview overview machine. |  |  | [`docs/gameplay/buffs.md:227`](../../../docs/gameplay/buffs.md#L227) |
| 7 | Gameplay slice dispatcher | done |  | Idle | The gameplay-overview overview completes and returns control to the root idle state. |  |  | [`docs/gameplay/buffs.md:227`](../../../docs/gameplay/buffs.md#L227) |
| 8 | Idle | to-loop-overview |  | Loop slice dispatcher | Route from idle into the loop-overview overview machine. |  |  | [`docs/loop/loop.md:117`](../../../docs/loop/loop.md#L117) |
| 9 | Loop slice dispatcher | done |  | Idle | The loop-overview overview completes and returns control to the root idle state. |  |  | [`docs/loop/loop.md:117`](../../../docs/loop/loop.md#L117) |
| 10 | Idle | to-meta-overview |  | Meta slice dispatcher | Route from idle into the meta-overview overview machine. |  |  | [`docs/meta/architecture-map.md:90`](../../../docs/meta/architecture-map.md#L90) |
| 11 | Meta slice dispatcher | done |  | Idle | The meta-overview overview completes and returns control to the root idle state. |  |  | [`docs/meta/architecture-map.md:90`](../../../docs/meta/architecture-map.md#L90) |
| 12 | Idle | to-network-overview |  | Network slice dispatcher | Route from idle into the network-overview overview machine. |  |  | [`docs/network/network.md:191`](../../../docs/network/network.md#L191) |
| 13 | Network slice dispatcher | done |  | Idle | The network-overview overview completes and returns control to the root idle state. |  |  | [`docs/network/network.md:191`](../../../docs/network/network.md#L191) |
| 14 | Idle | to-social-overview |  | Social slice dispatcher | Route from idle into the social-overview overview machine. |  |  | [`docs/social/chat.md:55`](../../../docs/social/chat.md#L55) |
| 15 | Social slice dispatcher | done |  | Idle | The social-overview overview completes and returns control to the root idle state. |  |  | [`docs/social/chat.md:55`](../../../docs/social/chat.md#L55) |
| 16 | Idle | to-world-overview |  | World slice dispatcher | Route from idle into the world-overview overview machine. |  |  | [`docs/world/block-shapes.md:874`](../../../docs/world/block-shapes.md#L874) |
| 17 | World slice dispatcher | done |  | Idle | The world-overview overview completes and returns control to the root idle state. |  |  | [`docs/world/block-shapes.md:874`](../../../docs/world/block-shapes.md#L874) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-admin-overview` | Open admin overview | The root dispatcher routes into the admin-overview slice overview. |
| `to-content-overview` | Open content overview | The root dispatcher routes into the content-overview slice overview. |
| `to-entities-overview` | Open entities overview | The root dispatcher routes into the entities-overview slice overview. |
| `to-gameplay-overview` | Open gameplay overview | The root dispatcher routes into the gameplay-overview slice overview. |
| `to-loop-overview` | Open loop overview | The root dispatcher routes into the loop-overview slice overview. |
| `to-meta-overview` | Open meta overview | The root dispatcher routes into the meta-overview slice overview. |
| `to-network-overview` | Open network overview | The root dispatcher routes into the network-overview slice overview. |
| `to-social-overview` | Open social overview | The root dispatcher routes into the social-overview slice overview. |
| `to-world-overview` | Open world overview | The root dispatcher routes into the world-overview slice overview. |
| `done` | Overview done | The active slice overview completes and returns control to the root dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::StartGame` | source | [`docs/meta/architecture-map.md`](../../../docs/meta/architecture-map.md) |

## Sub-machines

- [Admin slice dispatcher](../admin/admin-overview.md) · Slice dispatcher for admin: routes from idle into each admin state machine and returns to idle when that machine completes.
- [Content slice dispatcher](../content/content-overview.md) · Slice dispatcher for content: routes from idle into each content state machine and returns to idle when that machine completes.
- [Entities slice dispatcher](../entities/entities-overview.md) · Slice dispatcher for entities: routes from idle into each entities state machine and returns to idle when that machine completes.
- [Gameplay slice dispatcher](../gameplay/gameplay-overview.md) · Slice dispatcher for gameplay: routes from idle into each gameplay state machine and returns to idle when that machine completes.
- [Loop slice dispatcher](../loop/loop-overview.md) · Slice dispatcher for loop: routes from idle into each loop state machine and returns to idle when that machine completes.
- [Meta slice dispatcher](meta-overview.md) · Slice dispatcher for meta: routes from idle into each meta state machine and returns to idle when that machine completes.
- [Network slice dispatcher](../network/network-overview.md) · Slice dispatcher for network: routes from idle into each network state machine and returns to idle when that machine completes.
- [Social slice dispatcher](../social/social-overview.md) · Slice dispatcher for social: routes from idle into each social state machine and returns to idle when that machine completes.
- [World slice dispatcher](../world/world-overview.md) · Slice dispatcher for world: routes from idle into each world state machine and returns to idle when that machine completes.
