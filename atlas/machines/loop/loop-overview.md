# Loop slice dispatcher

Generated from [`data/loop/loop-overview.json`](../../data/loop/loop-overview.json). Do not edit.

[Atlas](../../README.md) / [loop](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md)

Slice dispatcher for loop: routes from idle into each loop state machine and returns to idle when that machine completes.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/loop-overview)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 1 (Slice overview) | 4 | 6 |  |

![Loop slice dispatcher](../../svg/loop/loop-overview.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Idle" as s0
    state "gmUpdate phases (A to J)" as s1
    state "UpdateTick branch and pipeline" as s2
    state "ModEvents lifecycle hooks" as s3
    [*] --> s0
    s0 --> s1: to-loop-gmupdate-phases
    s1 --> s0: done
    s0 --> s2: to-loop-updatetick
    s2 --> s0: done
    s0 --> s3: to-managers-modevents
    s3 --> s0: done
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The dispatcher waits for a request to start one of the slice state machines. |  |
| gmUpdate phases (A to J) |  | normal | Each frame enters gmUpdate and runs ordered phases A to J. The dedicated server skips the client UI body, returns after the idle reset when the game has not started, and otherwise runs the sim tick through the save and. | [gmUpdate phases (A to J)](loop-gmupdate-phases.md) |
| UpdateTick branch and pipeline |  | normal | GameManager.UpdateTick branches between a slice-only entity tick when the game timer is not ready and players are present, and the full tick pipeline that flushes, ticks entities and distributes network updates. | [UpdateTick branch and pipeline](loop-updatetick.md) |
| ModEvents lifecycle hooks |  | normal | The ModEvents static hook surface traces server startup through game start, world creation and running, with per-frame update hooks, player join and disconnect hooks, and the shutdown sequence. | [ModEvents lifecycle hooks](managers-modevents.md) |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | to-loop-gmupdate-phases |  | gmUpdate phases (A to J) | Route from idle into the loop-gmupdate-phases machine. |  |  | [`docs/loop/loop.md:117`](../../../docs/loop/loop.md#L117) |
| 1 | gmUpdate phases (A to J) | done |  | Idle | The loop-gmupdate-phases machine completes and returns control to idle. |  |  | [`docs/loop/loop.md:117`](../../../docs/loop/loop.md#L117) |
| 2 | Idle | to-loop-updatetick |  | UpdateTick branch and pipeline | Route from idle into the loop-updatetick machine. |  |  | [`docs/loop/loop.md:156`](../../../docs/loop/loop.md#L156) |
| 3 | UpdateTick branch and pipeline | done |  | Idle | The loop-updatetick machine completes and returns control to idle. |  |  | [`docs/loop/loop.md:156`](../../../docs/loop/loop.md#L156) |
| 4 | Idle | to-managers-modevents |  | ModEvents lifecycle hooks | Route from idle into the managers-modevents machine. |  |  | [`docs/loop/managers.md:89`](../../../docs/loop/managers.md#L89) |
| 5 | ModEvents lifecycle hooks | done |  | Idle | The managers-modevents machine completes and returns control to idle. |  |  | [`docs/loop/managers.md:89`](../../../docs/loop/managers.md#L89) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `to-loop-gmupdate-phases` | Start gmUpdate phases (A to J) | The dispatcher routes into the loop-gmupdate-phases state machine. |
| `to-loop-updatetick` | Start UpdateTick branch and pipeline | The dispatcher routes into the loop-updatetick state machine. |
| `to-managers-modevents` | Start ModEvents lifecycle hooks | The dispatcher routes into the managers-modevents state machine. |
| `done` | Machine done | The active child machine completes and returns control to the dispatcher. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::gmUpdate` | source | [`docs/loop/loop.md`](../../../docs/loop/loop.md) |

## Sub-machines

- [gmUpdate phases (A to J)](loop-gmupdate-phases.md) · Each frame enters gmUpdate and runs ordered phases A to J. The dedicated server skips the client UI body, returns after the idle reset when the game has not started, and otherwise runs the sim tick through the save and epilogue phases.
- [ModEvents lifecycle hooks](managers-modevents.md) · The ModEvents static hook surface traces server startup through game start, world creation and running, with per-frame update hooks, player join and disconnect hooks, and the shutdown sequence.
- [UpdateTick branch and pipeline](loop-updatetick.md) · GameManager.UpdateTick branches between a slice-only entity tick when the game timer is not ready and players are present, and the full tick pipeline that flushes, ticks entities and distributes network updates.
