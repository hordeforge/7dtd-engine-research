# World save state machine (managed)

Generated from [`data/world/save-region-world-save-lifecycle.json`](../../data/world/save-region-world-save-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

WorldState save and load run through SetFrom or load setup, a locked SaveLoad stream, and a running or failed outcome on the dedicated server.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/save-region-world-save-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 7 | 10 |  |

![World save state machine (managed)](../../svg/world/save-region-world-save-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Running" as s0
    state "Snapshotting" as s1
    state "SetFrom" as s2
    state "Writing" as s3
    state "SaveLoad" as s4
    state "Failed" as s5
    state "Loading" as s6
    [*] --> s0
    s0 --> s1: save-world
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s0: save-ok
    s4 --> s5: save-exception
    s5 --> s0: error-path
    s0 --> s6: load-world-state
    s6 --> s4
    s4 --> s0: load-restored
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Running |  | initial | The managed world state is idle and available for a save or load operation. |  |
| Snapshotting |  | normal | SaveWorld or SaveWorldState is taking the current world snapshot. |  |
| SetFrom |  | normal | WorldState.SetFrom copies world values and blob streams into the state object. |  |
| Writing |  | normal | The save path is open and the WorldState streams are being written. |  |
| SaveLoad |  | normal | The shared SaveLoad stream holds the lock while fields are written or restored. |  |
| Failed |  | normal | SaveLoad logged an exception and the save or load attempt entered the failure path. |  |
| Loading |  | normal | WorldState.Load is preparing the read path for the saved world state. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Running | save-world |  | Snapshotting | SaveWorld or SaveWorldState begins the snapshotting phase. |  | `GameManager::SaveWorld` `World::SaveWorldState` | [`docs/world/save-region.md:89`](../../../docs/world/save-region.md#L89) |
| 1 | Snapshotting | automatic |  | SetFrom | WorldState.SetFrom snapshots world fields and the serialized blobs. |  | `WorldState::SetFrom` | [`docs/world/save-region.md:90`](../../../docs/world/save-region.md#L90) |
| 2 | SetFrom | automatic |  | Writing | The save path opens and the WorldState begins writing. |  |  | [`docs/world/save-region.md:91`](../../../docs/world/save-region.md#L91) |
| 3 | Writing | automatic |  | SaveLoad | The stream lock is taken and SaveLoad writes the fields under the lock. |  |  | [`docs/world/save-region.md:92`](../../../docs/world/save-region.md#L92) |
| 4 | SaveLoad | save-ok |  | Running | SaveLoad releases the lock with Monitor.Exit and returns to Running. |  |  | [`docs/world/save-region.md:93`](../../../docs/world/save-region.md#L93) |
| 5 | SaveLoad | save-exception |  | Failed | An exception is logged and the machine enters Failed. |  |  | [`docs/world/save-region.md:94`](../../../docs/world/save-region.md#L94) |
| 6 | Failed | error-path |  | Running | The error path returns the machine from Failed to Running. |  |  | [`docs/world/save-region.md:95`](../../../docs/world/save-region.md#L95) |
| 7 | Running | load-world-state |  | Loading | WorldState.Load begins the load path for a stored world state. |  | `WorldState::Load` | [`docs/world/save-region.md:96`](../../../docs/world/save-region.md#L96) |
| 8 | Loading | automatic |  | SaveLoad | The load read path enters the shared SaveLoad stream. |  |  | [`docs/world/save-region.md:97`](../../../docs/world/save-region.md#L97) |
| 9 | SaveLoad | load-restored |  | Running | The restored WorldState fields return the machine to Running. |  |  | [`docs/world/save-region.md:98`](../../../docs/world/save-region.md#L98) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `save-world` | SaveWorld / SaveWorldState | GameManager.SaveWorld or World.SaveWorldState starts the save path. |
| `save-ok` | Monitor.Exit ok | SaveLoad finishes under the stream lock and Monitor.Exit succeeds back to running. |
| `save-exception` | exception logged | An exception in SaveLoad is logged and moves the state machine to Failed. |
| `error-path` | error path | The failure handler returns the state machine from Failed to Running. |
| `load-world-state` | WorldState.Load | WorldState.Load starts the read path for the only world state. |
| `load-restored` | fields restored | The read path finishes and the restored WorldState fields return to Running. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::SaveWorld` | source | [`docs/world/save-region.md`](../../../docs/world/save-region.md) |
| `World::SaveWorldState` | source | [`docs/world/save-region.md`](../../../docs/world/save-region.md) |
| `WorldState::SetFrom` | source | [`docs/world/save-region.md`](../../../docs/world/save-region.md) |
| `WorldState::SaveLoad` | source | [`docs/world/save-region.md`](../../../docs/world/save-region.md) |
| `WorldState::Save` | source | [`docs/world/save-region.md`](../../../docs/world/save-region.md) |
| `WorldState::Load` | source | [`docs/world/save-region.md`](../../../docs/world/save-region.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- WorldState.CurrentSaveVersion stays 23 and the .ttp header stays 62 in V3.5.0 b16; the catch log becomes Log.Exception(ex, message, "Engine.Terrain", 200100) with no serialization change (docs/world/save-region.md lines 7-27).
- SaveLoad is shared by save and load paths, so the same SaveLoad state has two different return events back to Running (docs/world/save-region.md lines 92-98).

## Notes

- The V3.5.0 b16 SaveLoad(Stream) body shrinks from IL 926 to IL 922 because of the catch-log rewrite; version literals above 14 load as 1,3,50,16 and are ignored by the reader with no serialization order change, and a b10 save loads on b16 (docs/world/save-region.md lines 8-20).
- WorldState.SetFrom snapshots water level, seed, time, entity id, sleeper, trigger, and wall volume streams, dynamic spawner state, AIDirector state, and chunk sizes (docs/world/save-region.md lines 122-123).
- The save call chain also allows an optional backup copy on Save(String) before SaveLoad (docs/world/save-region.md line 82).
