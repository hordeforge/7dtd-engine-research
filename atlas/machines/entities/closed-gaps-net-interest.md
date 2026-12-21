# Net interest package selection

Generated from [`data/entities/closed-gaps-net-interest.json`](../../data/entities/closed-gaps-net-interest.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

NetEntityDistributionEntry.updatePlayerList selects one replication package per tracked entity from encoded position and motion deltas, branching from delta evaluation to teleport, absolute pos/rot, relative movement, or velocity.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/closed-gaps-net-interest)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| dispatcher | 2 (Feature) | 7 | 6 | `encoded pos/motion delta and sendFullUpdateAfterTicks` |

![Net interest package selection](../../svg/entities/closed-gaps-net-interest.svg)

```mermaid
stateDiagram-v2
    direction LR
    state "Evaluate delta" as s0
    state "Teleport package" as s1
    state "Absolute pos and rot" as s2
    state "Relative pos or rotation" as s3
    state "Check motion" as s4
    state "Velocity package" as s5
    state "No velocity" as s6
    [*] --> s0
    s0 --> s1: delta-outside-256
    s0 --> s2: delta-outside-128
    s0 --> s3: small-move
    s0 --> s4: check-motion
    s4 --> s5: motion-above-threshold
    s4 --> s6: quiet
    s1 --> [*]
    s2 --> [*]
    s3 --> [*]
    s5 --> [*]
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Evaluate delta |  | initial | Entry point compares the encoded position delta and full-update age. |  |
| Teleport package |  | final | NetPackageEntityTeleport is selected for a large encoded delta. |  |
| Absolute pos and rot |  | final | NetPackageEntityPosAndRot is selected for a medium delta or stale full update. |  |
| Relative pos or rotation |  | final | NetPackageEntityRelPosAndRot or rotation-only package is selected for a small move. |  |
| Check motion |  | normal | Motion is tested before deciding whether a velocity package is sent. |  |
| Velocity package |  | final | NetPackageEntityVelocity is selected when motion delta squared exceeds 0.04. |  |
| No velocity |  | final | No velocity package is sent when the entity is quiet. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Evaluate delta | delta-outside-256 |  | Teleport package | Encoded position delta is outside [-256, 256) on any axis, so updatePlayerList chooses NetPackageEntityTeleport. |  |  | [`docs/entities/closed-gaps.md:92`](../../../docs/entities/closed-gaps.md#L92) |
| 1 | Evaluate delta | delta-outside-128 |  | Absolute pos and rot | Encoded position delta is outside [-128, 128), or sendFullUpdateAfterTicks exceeds 100, so updatePlayerList chooses NetPackageEntityPosAndRot. |  |  | [`docs/entities/closed-gaps.md:93`](../../../docs/entities/closed-gaps.md#L93) |
| 2 | Evaluate delta | small-move |  | Relative pos or rotation | Small encoded move with movement replicated selects NetPackageEntityRelPosAndRot or the rotation-only package. |  |  | [`docs/entities/closed-gaps.md:94`](../../../docs/entities/closed-gaps.md#L94) |
| 3 | Evaluate delta | check-motion |  | Check motion | updatePlayerList checks motion when the encoded position delta qualifies for movement consideration. |  |  | [`docs/entities/closed-gaps.md:95`](../../../docs/entities/closed-gaps.md#L95) |
| 4 | Check motion | motion-above-threshold |  | Velocity package | Motion delta squared magnitude exceeds 0.04 or motion is zeroed, so NetPackageEntityVelocity is chosen. |  |  | [`docs/entities/closed-gaps.md:96`](../../../docs/entities/closed-gaps.md#L96) |
| 5 | Check motion | quiet |  | No velocity | Motion delta squared magnitude is at or below 0.04, so no velocity package is sent. |  |  | [`docs/entities/closed-gaps.md:97`](../../../docs/entities/closed-gaps.md#L97) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `delta-outside-256` | Encoded delta outside 256 | Encoded position delta is outside [-256, 256) on any axis. |
| `delta-outside-128` | Encoded delta outside 128 or stale | Encoded position delta is outside [-128, 128) or sendFullUpdateAfterTicks exceeds 100. |
| `small-move` | Small move | The encoded movement stays inside the relative update band and movement is replicated. |
| `check-motion` | Check motion | updatePlayerList checks the motion delta for a velocity package. |
| `motion-above-threshold` | Motion delta squared above 0.04 | Motion delta squared magnitude exceeds 0.04, or motion is zeroed. |
| `quiet` | Quiet | Motion delta squared magnitude is at or below 0.04, so no velocity package is needed. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `NetEntityDistributionEntry::updatePlayerList` | source | [`docs/entities/closed-gaps.md`](../../../docs/entities/closed-gaps.md) |
| `NetEntityDistributionEntry::updatePlayerEntities` | source | [`docs/entities/closed-gaps.md`](../../../docs/entities/closed-gaps.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Encoded position deltas use 1/32 block fixed point, so the 256 threshold is 8 blocks and 128 is 4 blocks.

## Notes

- The diagram covers only position, rotation, and velocity package selection from updatePlayerList; the prose table also lists PhysicsMasterSetupBroadcast, alive flags, player stats, and priority counters beside it.
