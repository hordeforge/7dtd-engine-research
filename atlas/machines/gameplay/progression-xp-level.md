# XP and level-up

Generated from [`data/gameplay/progression-xp-level.json`](../../data/gameplay/progression-xp-level.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

AddLevelExp applies XP bonuses and accumulates XP; crossing the next-level threshold increments player level and skill points, and recursive level-ups continue while XP remains above the next threshold.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/progression-xp-level)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 5 | 7 |  |

![XP and level-up](../../svg/gameplay/progression-xp-level.svg)

```mermaid
stateDiagram-v2
    state "Playing" as s0
    state "Gain XP" as s1
    state "Accumulate XP" as s2
    state "Level up" as s3
    state "Grant skill points" as s4
    [*] --> s0
    s0 --> s1: add-level-exp
    s1 --> s2
    s2 --> s3: threshold-reached
    s2 --> s0: below-threshold
    s3 --> s4
    s4 --> s3: still-over-threshold
    s4 --> s0: below-next-threshold
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Playing |  | initial | Player is in normal gameplay with current level, XP, and skill points stored on the server. |  |
| Gain XP |  | normal | AddLevelExp received an XP grant and applies bonus multipliers before adding to current XP. |  |
| Accumulate XP |  | normal | Bonus-scaled XP is added to current XP and compared with the next level threshold. |  |
| Level up |  | normal | The player level increments by one and the next level threshold is evaluated. |  |
| Grant skill points |  | normal | Skill points for the level are awarded and recursive threshold checks continue. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Playing | add-level-exp |  | Gain XP | AddLevelExp receives XP from a kill, harvest, craft, or quest. |  |  | [`docs/gameplay/progression.md:60`](../../../docs/gameplay/progression.md#L60) |
| 1 | Gain XP | automatic |  | Accumulate XP | Bonus multipliers are applied and the scaled XP is added to current XP. |  |  | [`docs/gameplay/progression.md:61`](../../../docs/gameplay/progression.md#L61) |
| 2 | Accumulate XP | threshold-reached |  | Level up | Accumulated XP reaches the next-level threshold and the player levels up. |  |  | [`docs/gameplay/progression.md:62`](../../../docs/gameplay/progression.md#L62) |
| 3 | Accumulate XP | below-threshold |  | Playing | Accumulated XP stays below the threshold and the player returns to play. |  |  | [`docs/gameplay/progression.md:63`](../../../docs/gameplay/progression.md#L63) |
| 4 | Level up | automatic |  | Grant skill points | Player level increments and skill points for the level are awarded. |  |  | [`docs/gameplay/progression.md:64`](../../../docs/gameplay/progression.md#L64) |
| 5 | Grant skill points | still-over-threshold |  | Level up | AddLevelExpRecursive finds XP still over the next threshold and levels up again. |  |  | [`docs/gameplay/progression.md:65`](../../../docs/gameplay/progression.md#L65) |
| 6 | Grant skill points | below-next-threshold |  | Playing | Leftover XP is below the next threshold so the player returns to play. |  |  | [`docs/gameplay/progression.md:66`](../../../docs/gameplay/progression.md#L66) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `add-level-exp` | XP granted | AddLevelExp is called with XP from a kill, harvest, craft, or quest source. |
| `threshold-reached` | XP reaches next-level threshold | Accumulated XP reaches getExpForLevel(next) and a level-up runs. |
| `below-threshold` | XP below threshold | Accumulated XP stays below the next-level threshold and play continues. |
| `still-over-threshold` | Still over next threshold | AddLevelExpRecursive sees XP still at or above the next threshold and levels up again. |
| `below-next-threshold` | Leftover XP below threshold | After granting points the leftover XP is below the next threshold and play continues. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Progression::AddLevelExp` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |
| `Progression::AddLevelExpRecursive` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |
| `Progression::getExpForLevel` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |
| `Progression::getLevelFloat` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |
| `Progression::GetExpForNextLevel` | source | [`docs/gameplay/progression.md`](../../../docs/gameplay/progression.md) |

## Notes

- AddLevelExpRecursive handles multi-level jumps in a single XP grant.
- XP amounts and bonus multipliers are server-authoritative; leftover XP and getLevelFloat expose progress.
