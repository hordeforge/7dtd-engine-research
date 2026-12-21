# Chunk-heat scouts and screamer hordes

Generated from [`data/gameplay/spawning-chunk-heat-horde.json`](../../data/gameplay/spawning-chunk-heat-horde.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

AIDirectorChunkEventComponent decays region heat every 5 seconds; crossing activity 25 with horde stats enabled picks a chunk event, starts cooldowns and neighbors, spawns a gamestage-scaled scout party, and optionally turns reaching scouts into a horde before cleanup.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/spawning-chunk-heat-horde)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 9 | 12 |  |

![Chunk-heat scouts and screamer hordes](../../svg/gameplay/spawning-chunk-heat-horde.svg)

```mermaid
stateDiagram-v2
    state "Cooling" as s0
    state "Check chunk event" as s1
    state "Cooldown armed" as s2
    state "Spawn scouts" as s3
    state "Spawning mobs" as s4
    state "Hunting target" as s5
    state "Horde created" as s6
    state "Done spawning" as s7
    state "Cleanup" as s8
    [*] --> s0
    s0 --> s0: tick-decay
    s0 --> s1: activity-threshold
    s1 --> s0: no-event-found
    s1 --> s2: event-found
    s2 --> s3
    s3 --> s4
    s4 --> s4: spawn-tick
    s4 --> s5: spawns-complete
    s5 --> s6: scouts-reach-target
    s6 --> s7
    s4 --> s7: spawn-stopped
    s7 --> s8
    s8 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Cooling |  | initial | Region heat cells decay over time while waiting for activity to cross the spawn threshold. |  |
| Check chunk event |  | normal | Activity crossed 25 with horde stats enabled and CheckToSpawn looks for an event. |  |
| Cooldown armed |  | normal | FindBestEventAndReset armed a 240 cooldown and neighbors were escalated. |  |
| Spawn scouts |  | normal | SpawnScouts picks a Scouts1, Scouts2, ScoutsFeral, or ScoutsRadiated group by gamestage. |  |
| Spawning mobs |  | normal | A scout or horde spawner gathers a player party and spawns one mob per tick. |  |
| Hunting target |  | normal | Spawned mobs investigate the target position for 2400 ticks. |  |
| Horde created |  | normal | Scouts reached the target and CreateHorde optionally made a follow-up horde. |  |
| Done spawning |  | normal | The spawner finished or stopped and awaits teardown. |  |
| Cleanup |  | final | Cleanup clears IsHordeZombie and bIsChunkObserver and removes the spawner. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Cooling | tick-decay |  | Cooling | Every 5 seconds the component ticks and chunk activity decays. |  |  | [`docs/gameplay/spawning.md:502`](../../../docs/gameplay/spawning.md#L502) |
| 1 | Cooling | activity-threshold |  | Check chunk event | Activity reaches at least 25 with ZombieHordeMeter and IsSpawnEnemies enabled. |  |  | [`docs/gameplay/spawning.md:503`](../../../docs/gameplay/spawning.md#L503) |
| 2 | Check chunk event | no-event-found |  | Cooling | CheckToSpawn finds no chunk event and returns the region to cooling. |  |  | [`docs/gameplay/spawning.md:504`](../../../docs/gameplay/spawning.md#L504) |
| 3 | Check chunk event | event-found |  | Cooldown armed | FindBestEventAndReset picks the best event and StartCooldownOnNeighbors arms cooldowns. |  |  | [`docs/gameplay/spawning.md:505`](../../../docs/gameplay/spawning.md#L505) |
| 4 | Cooldown armed | automatic |  | Spawn scouts | SpawnScouts picks Scouts1, Scouts2, ScoutsFeral, or ScoutsRadiated by gamestage. |  |  | [`docs/gameplay/spawning.md:506`](../../../docs/gameplay/spawning.md#L506) |
| 5 | Spawn scouts | automatic |  | Spawning mobs | AIScoutHordeSpawner or AIHordeSpawner gathers the player party and starts spawning. |  |  | [`docs/gameplay/spawning.md:507`](../../../docs/gameplay/spawning.md#L507) |
| 6 | Spawning mobs | spawn-tick |  | Spawning mobs | One mob spawns per tick until numToSpawn and IncSpawnCount updates the count. |  |  | [`docs/gameplay/spawning.md:508`](../../../docs/gameplay/spawning.md#L508) |
| 7 | Spawning mobs | spawns-complete |  | Hunting target | Each spawned mob gets SetInvestigatePosition toward the target for 2400 ticks. |  |  | [`docs/gameplay/spawning.md:509`](../../../docs/gameplay/spawning.md#L509) |
| 8 | Hunting target | scouts-reach-target |  | Horde created | Scouts reach the target and CreateHorde optionally spawns a follow-up horde. |  |  | [`docs/gameplay/spawning.md:510`](../../../docs/gameplay/spawning.md#L510) |
| 9 | Horde created | automatic |  | Done spawning | When all horde mobs are spawned the spawner is done. |  |  | [`docs/gameplay/spawning.md:511`](../../../docs/gameplay/spawning.md#L511) |
| 10 | Spawning mobs | spawn-stopped |  | Done spawning | Spawner stops when canSpawn is false or the count has been reached. |  |  | [`docs/gameplay/spawning.md:512`](../../../docs/gameplay/spawning.md#L512) |
| 11 | Done spawning | automatic |  | Cleanup | Cleanup clears IsHordeZombie and bIsChunkObserver and removes the spawner from its list. |  |  | [`docs/gameplay/spawning.md:513`](../../../docs/gameplay/spawning.md#L513) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `tick-decay` | Five-second decay tick | AIDirectorChunkEventComponent ticks every 5 seconds and active chunk activity decays. |
| `activity-threshold` | Activity 25 and horde stats enabled | Region ActivityLevel reaches at least 25 while ZombieHordeMeter and IsSpawnEnemies stats are set. |
| `no-event-found` | No chunk event found | CheckToSpawn finds no eligible chunk event and the region returns to cooling. |
| `event-found` | Chunk event found | FindBestEventAndReset picks the best event and StartCooldownOnNeighbors arms cooldowns. |
| `spawn-tick` | Spawner tick | The spawner spawns one mob per tick until numToSpawn and calls IncSpawnCount. |
| `spawns-complete` | Spawns complete | Spawned mobs are given SetInvestigatePosition toward the target for 2400 ticks. |
| `scouts-reach-target` | Scouts reach target | Scouts reach the target and may create a follow-up horde. |
| `spawn-stopped` | Spawner stops | Spawn update ends because canSpawn is false or the spawn count was reached. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `AIDirectorChunkEventComponent::NotifyEvent` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirectorChunkEventComponent::CheckToSpawn` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirectorChunkEventComponent::StartCooldownOnNeighbors` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirectorChunkEventComponent::SpawnScouts` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirectorChunkEventComponent::CreateHorde` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirectorChunkData::AddEvent` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirectorChunkData::DecayEvents` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirectorChunkData::FindBestEventAndReset` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIDirectorChunkData::Tick` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIHordeSpawner::Tick` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |
| `AIScoutHordeSpawner::Update` | source | [`docs/gameplay/spawning.md`](../../../docs/gameplay/spawning.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The diagram treats Cooldown and Scouts as sequential drawing steps, while the prose describes cooldown as an AIDirectorChunkData delay that can be raised by StartNeighborCooldown or SetLongDelay (spawning.md:488-492).

## Notes

- The screamer path uses AIHordeSpawner position radii of 45/55/45 m by day and 55/70/55 m by night; chunk-heat scouts use 0/8/10 without a day branch.
- Blood-moon and wandering hordes are separate director components owned by aidirector.md.
