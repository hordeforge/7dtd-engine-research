# Damage, upgrade, and downgrade lifecycle

Generated from [`data/world/blocks-damage-upgrade-downgrade-lifecycle.json`](../../data/world/blocks-damage-upgrade-downgrade-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

OnBlockDamaged applies damage or repair to a block voxel and branches on the new damage total, upgrading, keeping, downgrading, or destroying the block.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/blocks-damage-upgrade-downgrade-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 9 | 13 | `BlockValue.damage + damagePoints` |

![Damage, upgrade, and downgrade lifecycle](../../svg/world/blocks-damage-upgrade-downgrade-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Intact" as s0
    state "Repairing" as s1
    state "Damaging" as s2
    state "Damaged" as s3
    state "At MaxDamage" as s4
    state "Kept" as s5
    state "Upgraded" as s6
    state "Downgraded" as s7
    state "Destroyed" as s8
    [*] --> s0
    s0 --> s1: damage-negative
    s0 --> s2: damage-positive
    s1 --> s6: upgrade-target
    s1 --> s0: clamp-to-intact
    s6 --> s0: upgrade-applied
    s2 --> s3: damage-within-max
    s3 --> s0: repair-damaged
    s2 --> s4: damage-at-max
    s4 --> s5: destroy-keep
    s4 --> s7: destroy-downgrade
    s4 --> s8: destroy-remove
    s5 --> s0
    s7 --> s0: downgrade-applied
    s8 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Intact |  | initial | Pristine block with zero damage before or after repair and replacement. |  |
| Repairing |  | normal | DamageBlock was called with negative damagePoints; continuation depends on UpgradeBlock. |  |
| Damaging |  | normal | DamageBlock was called with positive damagePoints; continuation depends on the new total d. |  |
| Damaged |  | normal | 0 <= d < MaxDamage; the damage is applied and committed through SetBlockRPC. |  |
| At MaxDamage |  | normal | d >= MaxDamage; OnBlockDestroyedBy returns Keep, Downgrade, or Remove. |  |
| Kept |  | normal | DestroyedResult.Keep caps the damage at MaxDamage and leaves the block in place. |  |
| Upgraded |  | normal | UpgradeBlock is not air and BlockPlaceholderMap.Replace produces the upgraded block value. |  |
| Downgraded |  | normal | DestroyedResult.Downgrade replaces the block with DowngradeBlock and fires blockDowngradeEvent. |  |
| Destroyed |  | final | The block is committed to air through SetBlockRPC and destruction events fire. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Intact | damage-negative |  | Repairing | DamageBlock forwards to OnBlockDamaged and negative damagePoints enter the repair branch. |  | `Block::OnBlockDamaged` | [`docs/world/blocks.md:765`](../../../docs/world/blocks.md#L765) |
| 1 | Intact | damage-positive |  | Damaging | Positive damagePoints add to the block damage and enter the damaging branch. |  | `Block::OnBlockDamaged` | [`docs/world/blocks.md:766`](../../../docs/world/blocks.md#L766) |
| 2 | Repairing | upgrade-target |  | Upgraded | Repair past pristine with a non-air UpgradeBlock selects the upgraded block. |  |  | [`docs/world/blocks.md:767`](../../../docs/world/blocks.md#L767) |
| 3 | Repairing | clamp-to-intact |  | Intact | Repair past pristine with an air UpgradeBlock clamps the damage to zero. |  |  | [`docs/world/blocks.md:768`](../../../docs/world/blocks.md#L768) |
| 4 | Upgraded | upgrade-applied |  | Intact | The upgraded block replaces the original through BlockPlaceholderMap with damage reset to zero. |  | `BlockPlaceholderMap::Replace` | [`docs/world/blocks.md:769`](../../../docs/world/blocks.md#L769) |
| 5 | Damaging | damage-within-max |  | Damaged | When the new damage total d is below MaxDamage, SetBlockRPC commits the damaged value. |  |  | [`docs/world/blocks.md:770`](../../../docs/world/blocks.md#L770) |
| 6 | Damaged | repair-damaged |  | Intact | A later repair call brings a damaged block back to intact. |  |  | [`docs/world/blocks.md:771`](../../../docs/world/blocks.md#L771) |
| 7 | Damaging | damage-at-max |  | At MaxDamage | When d reaches MaxDamage, OnBlockDestroyedBy returns a DestroyedResult. |  | `Block::OnBlockDestroyedBy` | [`docs/world/blocks.md:772`](../../../docs/world/blocks.md#L772) |
| 8 | At MaxDamage | destroy-keep |  | Kept | DestroyedResult.Keep caps the damage at MaxDamage and leaves the block standing. |  |  | [`docs/world/blocks.md:773`](../../../docs/world/blocks.md#L773) |
| 9 | At MaxDamage | destroy-downgrade |  | Downgraded | DestroyedResult.Downgrade with a non-air DowngradeBlock selects the downgrade replacement. |  |  | [`docs/world/blocks.md:774`](../../../docs/world/blocks.md#L774) |
| 10 | At MaxDamage | destroy-remove |  | Destroyed | DestroyedResult.Remove or an air downgrade target destroys the block and fires destroy events. |  | `QuestEventManager::BlockDestroyed` `GameEventManager::HandleAction` | [`docs/world/blocks.md:775`](../../../docs/world/blocks.md#L775) |
| 11 | Kept | automatic |  | Intact | The kept block returns to the intact lifecycle on the next change. |  |  | [`docs/world/blocks.md:776`](../../../docs/world/blocks.md#L776) |
| 12 | Downgraded | downgrade-applied |  | Intact | DowngradeBlock replaces the block with zero damage and fires blockDowngradeEvent. |  | `BlockPlaceholderMap::Replace` | [`docs/world/blocks.md:777`](../../../docs/world/blocks.md#L777) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `damage-negative` | DamageBlock, damagePoints < 0 | A repair call passes negative damagePoints to the block damage path. |
| `damage-positive` | DamageBlock, damagePoints > 0 | A hit or decay passes positive damagePoints to the block damage path. |
| `upgrade-target` | d < 0 and UpgradeBlock not air | Repair past pristine with a non-air UpgradeBlock selects the upgraded block. |
| `clamp-to-intact` | d < 0 and UpgradeBlock is air | Repair past pristine with an air UpgradeBlock clamps damage to zero. |
| `upgrade-applied` | replaced via BlockPlaceholderMap | The upgraded replacement is committed with damage reset to zero. |
| `damage-within-max` | 0 <= d < MaxDamage | The new damage total is below MaxDamage and is committed through SetBlockRPC. |
| `damage-at-max` | d >= MaxDamage | The damage total reaches MaxDamage and OnBlockDestroyedBy decides the block fate. |
| `destroy-keep` | DestroyedResult.Keep | OnBlockDestroyedBy returns Keep and the damage is capped at MaxDamage. |
| `destroy-downgrade` | DestroyedResult.Downgrade and DowngradeBlock not air | OnBlockDestroyedBy returns Downgrade with a non-air downgrade target. |
| `destroy-remove` | DestroyedResult.Remove or air downgrade | OnBlockDestroyedBy removes the block or downgrades into air. |
| `repair-damaged` | further repair | A later repair call returns a damaged block to intact damage. |
| `downgrade-applied` | replaced by DowngradeBlock | DowngradeBlock replaces the block with damage reset to zero and fires blockDowngradeEvent. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Block::DamageBlock` | source | [`docs/world/blocks.md`](../../../docs/world/blocks.md) |
| `Block::OnBlockDamaged` | source | [`docs/world/blocks.md`](../../../docs/world/blocks.md) |
| `Block::OnBlockDestroyedBy` | source | [`docs/world/blocks.md`](../../../docs/world/blocks.md) |
| `BlockPlaceholderMap::Replace` | source | [`docs/world/blocks.md`](../../../docs/world/blocks.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The base OnBlockDestroyedBy returns DestroyedResult.Downgrade; DestroyedResult is None=0, Keep=1, Downgrade=2, Remove=3 (docs/world/blocks.md lines 708-709).
- BlockPlaceholderMap.Replace collapses a replacement equal to its input to BlockValue.Air, so a no-op substitution removes the block (docs/world/blocks.md lines 745-746).
- Client-only meshing, particles, and rendering are skipped on a headless server; the server keeps block state and event dispatch only (docs/world/blocks.md lines 1129-1133).

## Notes

- OnBlockDamaged is the whole engine; DamageBlock is a one-line forward with recursion depth 0 on the authority. V3.4.0 removed two dynamic-mesh ChunkChanged notifications, shrinking the body from IL 497 to IL 487 (docs/world/blocks.md lines 631-633).
- A hit on a multiblock child resolves the parent position and recurses so damage always lands on the parent record (docs/world/blocks.md lines 635-637).
