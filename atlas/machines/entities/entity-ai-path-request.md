# Path request lifecycle

Generated from [`data/entities/entity-ai-path-request.json`](../../data/entities/entity-ai-path-request.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

An entity path request moves from NoPath through the ASPPathFinderThread queue to a computed path, or fails, then PathNavigate installs it and pathFollow advances the entity until arrival or noPath.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/entity-ai-path-request)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 6 | 9 | `PathInfo per entity id` |

![Path request lifecycle](../../svg/entities/entity-ai-path-request.svg)

```mermaid
stateDiagram-v2
    state "No path" as s0
    state "Enqueued" as s1
    state "Computing" as s2
    state "Ready" as s3
    state "Failed" as s4
    state "Following" as s5
    [*] --> s0
    s0 --> s1: find-path-requested
    s1 --> s2: queue-drained
    s2 --> s3: path-computed
    s2 --> s4: compute-failed
    s3 --> s5: path-applied
    s5 --> s5: follow-step
    s5 --> s0: arrived-or-no-path
    s4 --> s0
    s1 --> s0: cancelled-by-new-find
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| No path |  | initial | The entity has no path request or active path. |  |
| Enqueued |  | normal | The request sits in the ASP path queue waiting for a worker slice. |  |
| Computing |  | normal | ASPPathFinder drains the request and runs the A* search through AstarPath. |  |
| Ready |  | normal | The computed path result is available for the main thread through GetPath. |  |
| Failed |  | normal | The request was cancelled or cannot navigate and produces no usable path. |  |
| Following |  | normal | PathNavigate has installed the path and pathFollow plus MoveHelper drives the entity. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | No path | find-path-requested |  | Enqueued | FindPath or GetPathTo requests a path for the entity and enqueues it for the worker. |  |  | [`docs/entities/entity-ai.md:47`](../../../docs/entities/entity-ai.md#L47) |
| 1 | Enqueued | queue-drained |  | Computing | ASPPathFinderThread drains up to 8 queued requests per slice and begins computing the path. |  |  | [`docs/entities/entity-ai.md:48`](../../../docs/entities/entity-ai.md#L48) |
| 2 | Computing | path-computed |  | Ready | AstarPath.StartPath completes and the path result becomes ready for the main thread. |  |  | [`docs/entities/entity-ai.md:49`](../../../docs/entities/entity-ai.md#L49) |
| 3 | Computing | compute-failed |  | Failed | The path search is cancelled or the navigator cannot navigate. |  |  | [`docs/entities/entity-ai.md:50`](../../../docs/entities/entity-ai.md#L50) |
| 4 | Ready | path-applied |  | Following | PathNavigate.SetPath installs the finished path and the entity begins following it. |  |  | [`docs/entities/entity-ai.md:51`](../../../docs/entities/entity-ai.md#L51) |
| 5 | Following | follow-step |  | Following | pathFollow plus MoveHelper continues advancing the entity along the current path. |  |  | [`docs/entities/entity-ai.md:52`](../../../docs/entities/entity-ai.md#L52) |
| 6 | Following | arrived-or-no-path |  | No path | The entity arrives or the navigator reports noPath, clearing the path request. |  |  | [`docs/entities/entity-ai.md:53`](../../../docs/entities/entity-ai.md#L53) |
| 7 | Failed | automatic |  | No path | A failed path request clears back to NoPath. |  |  | [`docs/entities/entity-ai.md:54`](../../../docs/entities/entity-ai.md#L54) |
| 8 | Enqueued | cancelled-by-new-find |  | No path | A new FindPath request cancels the queued request before it is computed. |  |  | [`docs/entities/entity-ai.md:55`](../../../docs/entities/entity-ai.md#L55) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `find-path-requested` | FindPath or GetPathTo | EntityAlive.FindPath or a navigator GetPathTo request queues a path for the entity. |
| `queue-drained` | Queue drained | ASPPathFinderThread drains up to 8 queued requests per slice and starts computing. |
| `path-computed` | Path computed | AstarPath.StartPath completes and the finished path result becomes ready on the main thread. |
| `compute-failed` | Compute failed | The search is cancelled or the navigator cannot navigate, leaving no usable path. |
| `path-applied` | Path applied | PathNavigate.SetPath installs the ready path and the entity begins following it. |
| `follow-step` | Follow step | Each tick pathFollow plus the move helper advances the entity along the active path. |
| `arrived-or-no-path` | Arrived or noPath | The entity arrives or the navigator reports noPath, returning the lifecycle to NoPath. |
| `cancelled-by-new-find` | Cancelled by new FindPath | A new FindPath for the same entity cancels the queued request before the worker drains it. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GamePath.PathFinderThread::GetPath` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |
| `GamePath.ASPPathFinderThread::FindPath` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |
| `GamePath.ASPPathFinderThread::FindPaths` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |
| `GamePath.ASPPathNavigate::SetPath` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |
| `GamePath.ASPPathNavigate::pathFollow` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |
| `EntityMoveHelper::UpdateMoveHelper` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Path admission is capped at 8 queued requests drained per slice, and enqueue remains unbounded under demand.

## Notes

- Production uses ASPPathFinderThread with the FindPaths coroutine driver; the base PathFinderThread is a stub and the older AStarPathFinderThread is not the live path.
