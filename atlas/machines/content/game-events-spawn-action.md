# ActionBaseSpawn three-state spawn machine

Generated from [`data/content/game-events-spawn-action.json`](../../data/content/game-events-spawn-action.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Content slice dispatcher](content-overview.md)

ActionBaseSpawn picks entity entries, finds a valid spawn position with raycast and ground checks, then spawns one entity per tick into the world and tracking groups until the requested count is reached. Its CanPerform gate enforces the MaxSpawnCount budget before any sequence is cloned.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/game-events-spawn-action)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 3 | 4 | `GameEvent.SequenceActions.ActionBaseSpawn.CurrentState` |

![ActionBaseSpawn three-state spawn machine](../../svg/content/game-events-spawn-action.svg)

```mermaid
stateDiagram-v2
    state "Need spawn entries" as s0
    state "Need position" as s1
    state "Spawn entities" as s2
    [*] --> s0
    s0 --> s1
    s1 --> s1: position-rejected
    s1 --> s2: position-accepted
    s2 --> s2: entity-spawned-tick
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Need spawn entries |  | initial | OnPerformAction's first tick resolves the entity entries from entityNames or an entity group, with count, party addition, and spawn multiplier. |  |
| Need position |  | normal | The action searches for a valid spawn position and retries FindValidPosition until a candidate is accepted. |  |
| Spawn entities |  | normal | The action commits spawned entities one per tick, tracking them and adding them to groups. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Need spawn entries | automatic |  | Need position | After picking entity entries from entityNames or an entity group, the action seeks a position. |  |  | [`docs/content/game-events.md:382`](../../../docs/content/game-events.md#L382) |
| 1 | Need position | position-rejected |  | Need position | FindValidPosition retries when min or max distance, raycast, air, or safe placement checks reject the candidate. |  |  | [`docs/content/game-events.md:383`](../../../docs/content/game-events.md#L383) |
| 2 | Need position | position-accepted |  | Spawn entities | A position passes the checks and is accepted for spawning. |  |  | [`docs/content/game-events.md:384`](../../../docs/content/game-events.md#L384) |
| 3 | Spawn entities | entity-spawned-tick |  | Spawn entities | One entity spawns per tick, registers with the manager, and joins its configured groups. |  | `GameEvent.SequenceActions.ActionBaseSpawn.SpawnEntity` `GameEventManager.RegisterSpawnedEntity` | [`docs/content/game-events.md:385`](../../../docs/content/game-events.md#L385) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `position-rejected` | FindValidPosition retry | A candidate position fails distance, raycast, air, or safe placement checks, so the state stays in NeedPosition. |
| `position-accepted` | Position accepted | FindValidPosition returns a usable position and the machine moves to SpawnEntities. |
| `entity-spawned-tick` | Spawn one entity per tick | Each tick spawns one entity, registers it with RegisterSpawnedEntity, and adds it to configured groups. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameEvent.SequenceActions.ActionBaseSpawn::OnPerformAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.ActionBaseSpawn::CanPerform` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.ActionBaseSpawn::SpawnEntity` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.ActionBaseSpawn::FindValidPosition` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.ActionBaseSpawn::ParseProperties` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEventManager::RegisterSpawnedEntity` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |

## Notes

- The diagram ends SpawnEntities with currentCount == count and returns Complete (3) to the parent sequence; the terminal [*] completion is not modelled as an extra state.
- CanPerform denies the whole event when CurrentCount + count exceeds MaxSpawnCount (20), when the target is dead, or when the area cannot accept blocks for non-safe spawns.
