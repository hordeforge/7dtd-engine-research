# UpdateTick branch and pipeline

Generated from [`data/loop/loop-updatetick.json`](../../data/loop/loop-updatetick.json). Do not edit.

[Atlas](../../README.md) / [loop](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Loop slice dispatcher](loop-overview.md)

GameManager.UpdateTick branches between a slice-only entity tick when the game timer is not ready and players are present, and the full tick pipeline that flushes, ticks entities and distributes network updates.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/loop-updatetick)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 2 (Feature) | 12 | 12 |  |

![UpdateTick branch and pipeline](../../svg/loop/loop-updatetick.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Enter UpdateTick" as s0
    state "Slice-only branch" as s1
    state "TickEntitiesSlice" as s2
    state "Full tick branch" as s3
    state "Flush" as s4
    state "OnUpdateTick" as s5
    state "TickEntities" as s6
    state "LetBlocksFall" as s7
    state "NetEntityDistribution" as s8
    state "SendChunksToClients" as s9
    state "Optional save" as s10
    state "Tick complete" as s11
    [*] --> s0
    s0 --> s1: slice-only-condition
    s0 --> s3: full-tick-condition
    s1 --> s2
    s2 --> s11
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s8
    s8 --> s9
    s9 --> s10
    s10 --> s11
    s11 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Enter UpdateTick |  | initial | Entry point of GameManager.UpdateTick for the current Unity frame. |  |
| Slice-only branch |  | normal | Selected when the game timer is not ready for a full tick and players greater than zero. |  |
| TickEntitiesSlice |  | normal | Runs only the slice entity tick and returns without the rest of the pipeline. |  |
| Full tick branch |  | normal | Else branch that runs the complete simulation tick sequence. |  |
| Flush |  | normal | First step of the full tick pipeline, flushing pending state before the world tick. |  |
| OnUpdateTick |  | normal | World update tick stage called after flush in the full tick path. |  |
| TickEntities |  | normal | Entity simulation stage of the full tick path. |  |
| LetBlocksFall |  | normal | Block fall update stage after entity ticking. |  |
| NetEntityDistribution |  | normal | Entity network distribution step that sends observer-gated entity updates to clients. |  |
| SendChunksToClients |  | normal | Chunk send stage that pushes chunk updates to connected observers. |  |
| Optional save |  | normal | Optional save of random chunks and decorations at the end of the full tick. |  |
| Tick complete |  | final | UpdateTick returns after either the slice-only path or the full tick pipeline. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Enter UpdateTick | slice-only-condition |  | Slice-only branch | When the game timer is not ready and players are greater than 0, UpdateTick takes the slice-only branch. |  |  | [`docs/loop/loop.md:156`](../../../docs/loop/loop.md#L156) |
| 1 | Enter UpdateTick | full-tick-condition |  | Full tick branch | Otherwise UpdateTick takes the full tick branch. |  |  | [`docs/loop/loop.md:157`](../../../docs/loop/loop.md#L157) |
| 2 | Slice-only branch | automatic |  | TickEntitiesSlice | The slice-only branch runs TickEntitiesSlice only before returning. |  |  | [`docs/loop/loop.md:158`](../../../docs/loop/loop.md#L158) |
| 3 | TickEntitiesSlice | automatic |  | Tick complete | TickEntitiesSlice is the final step of the slice-only path and UpdateTick returns. |  |  | [`docs/loop/loop.md:159`](../../../docs/loop/loop.md#L159) |
| 4 | Full tick branch | automatic |  | Flush | The full tick begins with Flush before OnUpdateTick. |  |  | [`docs/loop/loop.md:160`](../../../docs/loop/loop.md#L160) |
| 5 | Flush | automatic |  | OnUpdateTick | After Flush, the full tick calls OnUpdateTick. |  |  | [`docs/loop/loop.md:161`](../../../docs/loop/loop.md#L161) |
| 6 | OnUpdateTick | automatic |  | TickEntities | After OnUpdateTick, the full tick calls TickEntities. |  |  | [`docs/loop/loop.md:162`](../../../docs/loop/loop.md#L162) |
| 7 | TickEntities | automatic |  | LetBlocksFall | After TickEntities, the full tick runs LetBlocksFall. |  |  | [`docs/loop/loop.md:163`](../../../docs/loop/loop.md#L163) |
| 8 | LetBlocksFall | automatic |  | NetEntityDistribution | After LetBlocksFall, the full tick runs NetEntityDistribution. |  |  | [`docs/loop/loop.md:164`](../../../docs/loop/loop.md#L164) |
| 9 | NetEntityDistribution | automatic |  | SendChunksToClients | After NetEntityDistribution, the full tick sends chunks to clients. |  |  | [`docs/loop/loop.md:165`](../../../docs/loop/loop.md#L165) |
| 10 | SendChunksToClients | automatic |  | Optional save | After sending chunks, the full tick runs the optional save step. |  |  | [`docs/loop/loop.md:166`](../../../docs/loop/loop.md#L166) |
| 11 | Optional save | automatic |  | Tick complete | The optional save step completes the full tick and UpdateTick returns. |  |  | [`docs/loop/loop.md:167`](../../../docs/loop/loop.md#L167) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `slice-only-condition` | Timer not ready and players greater than 0 | The branch condition selects the slice-only path when the game timer is not ready and at least one player is present. |
| `full-tick-condition` | Else full tick | The else branch runs the full tick pipeline when the slice-only condition does not hold. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::UpdateTick` | source | [`docs/loop/loop.md`](../../../docs/loop/loop.md) |
| `GameManager::Update` | source | [`docs/loop/loop.md`](../../../docs/loop/loop.md) |

## Notes

- The measured full tick runs at about 20 Hz on the internal game timer while UpdateTick is called once per Unity frame.
