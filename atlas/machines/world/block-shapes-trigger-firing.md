# Block trigger firing

Generated from [`data/world/block-shapes-trigger-firing.json`](../../data/world/block-shapes-trigger-firing.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

BlockTrigger.OnTriggered latches the pulsed channel, evaluates the OR or AND channel combination, and fires the block callback when the combination is satisfied.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/block-shapes-trigger-firing)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 3 | 3 | `BlockTrigger.TriggeredValues` |

![Block trigger firing](../../svg/world/block-shapes-trigger-firing.svg)

```mermaid
stateDiagram-v2
    state "Latched" as s0
    state "Waiting" as s1
    state "Fired" as s2
    [*] --> s0
    s0 --> s2: trigger-combines
    s0 --> s1: trigger-not-combined
    s1 --> s0: channel-pulse
    s2 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Latched |  | initial | A channel pulse has been latched in TriggeredValues and the combination is being evaluated. |  |
| Waiting |  | normal | Latched channels do not yet satisfy the trigger combination; another pulse can arrive. |  |
| Fired |  | final | The combination fired Block.OnTriggered and TriggeredValues was cleared. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Latched | trigger-combines |  | Fired | CheckIsTriggered returns true, so Block.OnTriggered runs and TriggeredValues is cleared. |  | `Block::OnTriggered` | [`docs/world/block-shapes.md:874`](../../../docs/world/block-shapes.md#L874) |
| 1 | Latched | trigger-not-combined |  | Waiting | CheckIsTriggered returns false and the trigger keeps the latched channel values. |  | `BlockTrigger::CheckIsTriggered` | [`docs/world/block-shapes.md:875`](../../../docs/world/block-shapes.md#L875) |
| 2 | Waiting | channel-pulse |  | Latched | The next pulse on any channel toggles TriggeredValues and re-checks the combination. |  | `BlockTrigger::SetTriggeredValueFlag` | [`docs/world/block-shapes.md:877`](../../../docs/world/block-shapes.md#L877) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `trigger-combines` | CheckIsTriggered() true | The latched channels satisfy CheckIsTriggered and the trigger fires its block callback. |
| `trigger-not-combined` | CheckIsTriggered() false | The latched channels do not yet satisfy the OR or AND combination, so the trigger waits. |
| `channel-pulse` | next pulse on any channel | Another channel pulse reaches SetTriggeredValueFlag and toggles a latched bit. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `BlockTrigger::OnTriggered` | source | [`docs/world/block-shapes.md`](../../../docs/world/block-shapes.md) |
| `BlockTrigger::SetTriggeredValueFlag` | source | [`docs/world/block-shapes.md`](../../../docs/world/block-shapes.md) |
| `BlockTrigger::CheckIsTriggered` | source | [`docs/world/block-shapes.md`](../../../docs/world/block-shapes.md) |
| `Block::OnTriggered` | source | [`docs/world/block-shapes.md`](../../../docs/world/block-shapes.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- SetTriggeredValueFlag toggles rather than sets, so a second pulse on the same channel un-latches it (docs/world/block-shapes.md lines 880-881).
- Read literally, a single-channel OR trigger fires on the release toggle; the documented OR semantics are only sane for the multi-switch case the flag name implies (docs/world/block-shapes.md lines 882-889).
- All change infos collected from listeners are committed and replicated once per firing through World.SetBlocksRPC (docs/world/block-shapes.md lines 906-908).

## Notes

- The initial Latched entry runs SetTriggeredValueFlag(channel), which toggles the channel bit in TriggeredValues when OnTriggered receives a pulse (docs/world/block-shapes.md lines 868-881).
- Triggers saved with NeedsTriggered=1 fire through the manager in the deferred path with a null player; TriggerManager.HandleNeedTriggers calls Trigger(null, blockTrigger) on a 3 second timer (docs/world/block-shapes.md lines 910-919).
- POI reset runs TriggerManager.RefreshTriggers, which resets NeedsTriggered states and re-runs Block.OnTriggerRefresh per trigger before processing deferred fires (docs/world/block-shapes.md lines 920-927).
