# Loot container generation lifecycle

Generated from [`data/gameplay/loot-economy-loot-container-lifecycle.json`](../../data/gameplay/loot-economy-loot-container-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A world-placed loot container starts unlooted, rolls its contents once on the first server open through LootContainerOpened and LootContainer.Spawn, empties when a player takes the items, and re-arms after LootRespawnDays unless a quest reset clears it first.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/loot-economy-loot-container-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 6 | 10 |  |

![Loot container generation lifecycle](../../svg/gameplay/loot-economy-loot-container-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Unlooted" as s0
    state "Generating" as s1
    state "Filled" as s2
    state "Looted" as s3
    state "Cooldown" as s4
    state "Quest reset" as s5
    [*] --> s0
    s0 --> s1: open-container
    s1 --> s2: container-empty
    s1 --> s2: container-has-items
    s2 --> s3: items-removed
    s3 --> s4: respawn-eligible
    s4 --> s4: player-within-bounds
    s4 --> s0: days-elapsed
    s2 --> s5: quest-reset
    s3 --> s5: quest-reset
    s5 --> s0
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Unlooted |  | initial | World-placed container with bTouched false and no rolled items; opening it triggers generation. |  |
| Generating |  | normal | The server accepted the open and decides whether LootContainer.Spawn rolls items into ItemStackGrid. |  |
| Filled |  | normal | Contents have been rolled and cloned into ItemStackGrid for the opening client. |  |
| Looted |  | normal | The filled container is empty after a player took the items; it awaits respawn or quest reset. |  |
| Cooldown |  | normal | The respawn interval counts down while the container stays re-armable; a nearby player pushes the reference time forward. |  |
| Quest reset |  | normal | Reset cleared flags and items and picks AlternateLootList for the active quest before re-arming. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Unlooted | open-container |  | Generating | Server-only open path sets bTouched and worldTimeTouched inside LootManager.LootContainerOpened. | `bTouched = 1` | `LootManager::LootContainerOpened` | [`docs/gameplay/loot-economy.md:64`](../../../docs/gameplay/loot-economy.md#L64) |
| 1 | Generating | container-empty |  | Filled | An empty container rolls item count, items and quality through LootContainer.Spawn and clones stacks into ItemStackGrid. |  | `LootContainer::Spawn` | [`docs/gameplay/loot-economy.md:65`](../../../docs/gameplay/loot-economy.md#L65) |
| 2 | Generating | container-has-items |  | Filled | A container that already had items skips the roll and keeps its existing stacks. |  |  | [`docs/gameplay/loot-economy.md:66`](../../../docs/gameplay/loot-economy.md#L66) |
| 3 | Filled | items-removed |  | Looted | A player removes the remaining items and IsEmpty becomes true. |  |  | [`docs/gameplay/loot-economy.md:67`](../../../docs/gameplay/loot-economy.md#L67) |
| 4 | Looted | respawn-eligible |  | Cooldown | UpdateTick admits a touched, empty, non player-placed container with LootRespawnDays above zero. |  | `TEFeatureStorage::UpdateTick` | [`docs/gameplay/loot-economy.md:68`](../../../docs/gameplay/loot-economy.md#L68) |
| 5 | Cooldown | player-within-bounds |  | Cooldown | A player inside the sampled bounds moves worldTimeTouched to now as an anti-grief delay. |  |  | [`docs/gameplay/loot-economy.md:69`](../../../docs/gameplay/loot-economy.md#L69) |
| 6 | Cooldown | days-elapsed |  | Unlooted | daysElapsed reaches LootRespawnDays and the tick clears bTouched and bWasTouched to re-arm the container. | `bTouched = 0` |  | [`docs/gameplay/loot-economy.md:70`](../../../docs/gameplay/loot-economy.md#L70) |
| 7 | Filled | quest-reset |  | Quest reset | Quest reset clears a filled container before AlternateLootList selection by quest tag. |  | `TEFeatureStorage::Reset` | [`docs/gameplay/loot-economy.md:71`](../../../docs/gameplay/loot-economy.md#L71) |
| 8 | Looted | quest-reset |  | Quest reset | Quest reset clears a looted container and re-seeds it by active quest tags. |  | `TEFeatureStorage::Reset` | [`docs/gameplay/loot-economy.md:72`](../../../docs/gameplay/loot-economy.md#L72) |
| 9 | Quest reset | automatic |  | Unlooted | Reset clears flags and items and picks AlternateLootList by tag, returning the container to unlooted. |  |  | [`docs/gameplay/loot-economy.md:73`](../../../docs/gameplay/loot-economy.md#L73) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `open-container` | Container opened on server | A player opens the container and PopulateTE calls LootManager.LootContainerOpened on the server. |
| `container-empty` | Container is empty | The generation gate finds an empty ItemStackGrid and rolls LootContainer.Spawn into it. |
| `container-has-items` | Container already has items | The generation gate finds existing stacks and skips the roll while still marking the container touched. |
| `items-removed` | Player removes all items | The last stack is taken and the container reports IsEmpty, moving it from Filled to Looted. |
| `respawn-eligible` | Respawn check passes | UpdateTick sees a touched, empty, non player-placed container with LootRespawnDays greater than zero. |
| `player-within-bounds` | Player inside container bounds | The anti-grief check pushes worldTimeTouched forward while a player is inside the sampled bounds around the container. |
| `days-elapsed` | Respawn interval elapsed | daysElapsed reaches LootRespawnDays and the tick clears bTouched and bWasTouched to re-arm the container. |
| `quest-reset` | Quest reset called | TEFeatureStorage.Reset clears flags and items and selects an AlternateLootList matching the active quest tags. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `bTouched` | internal | bool | 0 |  | Server flag set once LootContainerOpened rolls or skips the container contents; it is cleared to re-arm on respawn or quest reset. |
| `worldTimeTouched` | internal | int | 0 |  | World time recorded when the container is first opened; UpdateTick uses it to compute daysElapsed for respawn. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `LootManager::LootContainerOpened` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `LootContainer::Spawn` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TEFeatureStorage::UpdateTick` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TEFeatureStorage::Reset` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Player-placed storage reports bTouched true through bPlayerStorage and never enters the respawn cooldown.

## Notes

- LootContainerOpened returns early unless ConnectionManager.IsServer and the world is not an editor; the client never rolls loot.
- Quest reset is the only path that can re-seed a filled or looted container outside the respawn timer.
