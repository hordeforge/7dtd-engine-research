# Entity replication from UpdateTick

Generated from [`data/network/network-entity-replication.json`](../../data/network/network-entity-replication.json). Do not edit.

[Atlas](../../README.md) / [network](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Network slice dispatcher](network-overview.md)

OnUpdateEntities and updatePlayerList run after TickEntities in UpdateTick, check interest distance, and select teleport, absolute pos and rot, relative movement, velocity, or idle per encoded delta and motion.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/network-entity-replication)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 8 | 8 | `encoded position delta, sendFullUpdateAfterTicks, and motion delta` |

![Entity replication from UpdateTick](../../svg/network/network-entity-replication.svg)

```mermaid
stateDiagram-v2
    state "Interest check" as s0
    state "Rebuild interest" as s1
    state "Evaluate movement" as s2
    state "Idle" as s3
    state "Teleport" as s4
    state "PosAndRot" as s5
    state "RelPosAndRot" as s6
    state "Velocity" as s7
    [*] --> s0
    s0 --> s1: far-from-last
    s0 --> s2: interest-ok
    s1 --> s2
    s2 --> s3: delta-below-threshold
    s2 --> s4: delta-outside-256
    s2 --> s5: delta-outside-128-or-old
    s2 --> s6: small-move
    s2 --> s7: motion-above-0-04
    s3 --> [*]
    s4 --> [*]
    s5 --> [*]
    s6 --> [*]
    s7 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Interest check |  | initial | Compare the entity position against the tracked player's last tracked position. |  |
| Rebuild interest |  | normal | updatePlayerEntities rebuilds the interested player list for this entity. |  |
| Evaluate movement |  | normal | Encoded delta, full update age, and motion determine the package. |  |
| Idle |  | final | Encoded delta is below the move threshold and no movement package is chosen. |  |
| Teleport |  | final | NetPackageEntityTeleport is chosen when an encoded axis is outside plus or minus 256. |  |
| PosAndRot |  | final | NetPackageEntityPosAndRot is chosen for a medium delta or a stale full update. |  |
| RelPosAndRot |  | final | NetPackageEntityRelPosAndRot or rotation is chosen for a small move. |  |
| Velocity |  | final | NetPackageEntityVelocity is chosen when motion delta squared exceeds 0.04. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Interest check | far-from-last |  | Rebuild interest | Last tracked position distance squared is greater than 16, so updatePlayerEntities rebuilds the interested player list. |  |  | [`docs/network/network.md:191`](../../../docs/network/network.md#L191) |
| 1 | Interest check | interest-ok |  | Evaluate movement | Interest distance is acceptable and movement package evaluation runs. |  |  | [`docs/network/network.md:192`](../../../docs/network/network.md#L192) |
| 2 | Rebuild interest | automatic |  | Evaluate movement | After rebuilding the interested player list, movement evaluation continues. |  |  | [`docs/network/network.md:193`](../../../docs/network/network.md#L193) |
| 3 | Evaluate movement | delta-below-threshold |  | Idle | The encoded delta is below the movement threshold and nothing is sent. |  |  | [`docs/network/network.md:194`](../../../docs/network/network.md#L194) |
| 4 | Evaluate movement | delta-outside-256 |  | Teleport | Any encoded axis is outside plus or minus 256, so a teleport package is sent. |  |  | [`docs/network/network.md:195`](../../../docs/network/network.md#L195) |
| 5 | Evaluate movement | delta-outside-128-or-old |  | PosAndRot | Any encoded axis is outside plus or minus 128, or full update age is over 100 ticks, so absolute pos and rot is sent. |  |  | [`docs/network/network.md:196`](../../../docs/network/network.md#L196) |
| 6 | Evaluate movement | small-move |  | RelPosAndRot | A small move is replicated through relative position and rotation. |  |  | [`docs/network/network.md:197`](../../../docs/network/network.md#L197) |
| 7 | Evaluate movement | motion-above-0-04 |  | Velocity | Motion delta squared greater than 0.04 selects the velocity package. |  |  | [`docs/network/network.md:198`](../../../docs/network/network.md#L198) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `far-from-last` | Last pos distSq greater than 16 | The distance squared from lastTrackedEntityPos is greater than 16, so the interested player list rebuilds. |
| `interest-ok` | Interest ok | The last tracked position is within the interest distance, so movement evaluation continues. |
| `delta-below-threshold` | Encoded delta below move threshold | The encoded delta is below the movement threshold, so the entity stays Idle for this player. |
| `delta-outside-256` | Any axis outside plus or minus 256 | An encoded position axis is outside plus or minus 256, so a teleport package is selected. |
| `delta-outside-128-or-old` | Outside 128 or full update age over 100 | An encoded position axis is outside plus or minus 128, or full update age exceeds 100 ticks, so pos and rot is selected. |
| `small-move` | Small move | The encoded move is small enough for relative position and rotation replication. |
| `motion-above-0-04` | Motion delta squared above 0.04 | Motion delta squared exceeds 0.04, so a velocity package is selected. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `NetEntityDistribution::OnUpdateEntities` | source | [`docs/network/network.md`](../../../docs/network/network.md) |
| `NetEntityDistributionEntry::updatePlayerList` | source | [`docs/network/network.md`](../../../docs/network/network.md) |
| `NetEntityDistributionEntry::updatePlayerEntities` | source | [`docs/network/network.md`](../../../docs/network/network.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Thresholds are in encoded space at 1/32 block per unit, so plus or minus 256 is plus or minus 8 blocks.

## Notes

- Dirty flags for AliveFlags, PlayerStats, and equipment sit beside the diagram and can accompany the position package.
