# From spawn decision to entity to client

Generated from [`data/gameplay/spawning-entity-replication.json`](../../data/gameplay/spawning-entity-replication.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A decided spawn is created by EntityFactory, registered in world entity lists, tracked when a player is in interest range, replicated to the client, can become untracked when the player leaves range, and finally removed with biome budget accounting.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/spawning-entity-replication)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 8 | 9 |  |

![From spawn decision to entity to client](../../svg/gameplay/spawning-entity-replication.svg)

```mermaid
stateDiagram-v2
    state "Created" as s0
    state "Registered" as s1
    state "Tracked" as s2
    state "Replicated" as s3
    state "Live" as s4
    state "Untracked" as s5
    state "Removed" as s6
    state "Accounting" as s7
    [*] --> s0
    s0 --> s1: spawn-in-world
    s1 --> s1: register-lists
    s1 --> s2: player-enters-range
    s2 --> s3
    s3 --> s4
    s4 --> s5: player-leaves-range
    s5 --> s2: player-returns
    s4 --> s6: entity-terminated
    s6 --> s7
    s7 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Created |  | initial | EntityFactory.CreateEntity or SetupEntityCreationData built the entity instance. |  |
| Registered |  | normal | World.SpawnEntityInWorld added the entity to world maps, manager lists, AIDirector, and distribution. |  |
| Tracked |  | normal | A player is in interest range and the entity is tracked for that client. |  |
| Replicated |  | normal | NetPackageEntitySpawn with EntityCreationData was sent to the client. |  |
| Live |  | normal | Client-side entity exists while the server keeps authority over it. |  |
| Untracked |  | normal | Player left range and received a despawn package while the entity stays on the server. |  |
| Removed |  | normal | Entity was killed, despawned, or its chunk unloaded and removal handling runs. |  |
| Accounting |  | final | OnEntityUnloaded adjusts the biome spawn budget for the removed entity. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Created | spawn-in-world |  | Registered | World.SpawnEntityInWorld inserts the created entity into the world. |  |  | [`docs/gameplay/spawning.md:684`](../../../docs/gameplay/spawning.md#L684) |
| 1 | Registered | register-lists |  | Registered | AddEntityToMap, alive and manager lists, AIDirector.AddEntity, and NetEntityDistribution.Add run. |  |  | [`docs/gameplay/spawning.md:685`](../../../docs/gameplay/spawning.md#L685) |
| 2 | Registered | player-enters-range |  | Tracked | A player enters interest range and the entity becomes tracked. |  |  | [`docs/gameplay/spawning.md:686`](../../../docs/gameplay/spawning.md#L686) |
| 3 | Tracked | automatic |  | Replicated | NetPackageEntitySpawn sends EntityCreationData to the client. |  |  | [`docs/gameplay/spawning.md:687`](../../../docs/gameplay/spawning.md#L687) |
| 4 | Replicated | automatic |  | Live | Client-side entity exists while the server keeps authority. |  |  | [`docs/gameplay/spawning.md:688`](../../../docs/gameplay/spawning.md#L688) |
| 5 | Live | player-leaves-range |  | Untracked | Player leaves range and a despawn package is sent to that client only. |  |  | [`docs/gameplay/spawning.md:689`](../../../docs/gameplay/spawning.md#L689) |
| 6 | Untracked | player-returns |  | Tracked | Player returns into range and the entity is tracked again. |  |  | [`docs/gameplay/spawning.md:690`](../../../docs/gameplay/spawning.md#L690) |
| 7 | Live | entity-terminated |  | Removed | The entity is killed, despawned, or its chunk unloaded. |  |  | [`docs/gameplay/spawning.md:691`](../../../docs/gameplay/spawning.md#L691) |
| 8 | Removed | automatic |  | Accounting | OnEntityUnloaded adjusts the biome spawn budget for the removed entity. |  |  | [`docs/gameplay/spawning.md:692`](../../../docs/gameplay/spawning.md#L692) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `spawn-in-world` | World.SpawnEntityInWorld | Created entity is passed to World.SpawnEntityInWorld for insertion into the world. |
| `register-lists` | Register entity lists | Entity is added to the map, alive and manager lists, AIDirector, and NetEntityDistribution. |
| `player-enters-range` | Player enters interest range | A player comes into interest range of the registered entity. |
| `player-leaves-range` | Player leaves interest range | A player leaves interest range and a despawn package goes to that client only. |
| `player-returns` | Player returns | The player returns into interest range of an untracked entity. |
| `entity-terminated` | Entity removed | Entity is killed, despawned, or its chunk unloaded and it leaves the live world. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityFactory::CreateEntity` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `EntityFactory::SetupEntityCreationData` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `World::SpawnEntityInWorld` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirector::AddEntity` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `NetEntityDistribution::Add` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `SpawnManagerBiomes::OnEntityUnloaded` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |

## Notes

- Client place requests arrive through NetPackageRequestToSpawnEntity and GameManager.RequestToSpawnEntityServer before EntityFactory creation.
- Only a biome-sourced entity reaches the budget accounting path; interest management decides who sees the entity.
