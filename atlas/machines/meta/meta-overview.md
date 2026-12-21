# Meta slice dispatcher

Generated from [`data/meta/meta-overview.json`](../../data/meta/meta-overview.json). Do not edit.

[Atlas](../../README.md) / [meta](README.md) / [7 Days to Die dedicated server](dedicated-server.md)

Slice dispatcher for meta: routes from idle into each meta state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/meta-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 2 | 2 |  |

![Meta slice dispatcher](../../svg/meta/meta-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "Dedicated server boot to first tick" as s1
    [*] --> s0
    s0 --> s1: to-architecture-map-boot
    s1 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| Dedicated server boot to first tick |  | normal | Whole-system boot path from GameManager.StartGame through the EAC advisory, XML and mod config loading, world load, server advertisement and game state init, then the frame loop until shutdown saves and cleans up. | [Dedicated server boot to first tick](architecture-map-boot.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-architecture-map-boot |  | Dedicated server boot to first tick | Route from idle into the architecture-map-boot machine. |  |  | [`docs/meta/architecture-map.md:90`](../../../docs/meta/architecture-map.md#L90) |
| 1 | Dedicated server boot to first tick | done |  | Idle | The architecture-map-boot machine completes and returns control to idle. |  |  | [`docs/meta/architecture-map.md:90`](../../../docs/meta/architecture-map.md#L90) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-architecture-map-boot` | Start Dedicated server boot to first tick | The dispatcher routes into the architecture-map-boot state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::StartGame` | source | [`docs/meta/architecture-map.md`](../../../docs/meta/architecture-map.md) |

## Sub-machines

- [Dedicated server boot to first tick](architecture-map-boot.md) · Whole-system boot path from GameManager.StartGame through the EAC advisory, XML and mod config loading, world load, server advertisement and game state init, then the frame loop until shutdown saves and cleans up.
