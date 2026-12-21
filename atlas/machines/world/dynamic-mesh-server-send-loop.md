# The server send loop

Generated from [`data/world/dynamic-mesh-server-send-loop.json`](../../data/world/dynamic-mesh-server-send-loop.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

A changed dynamic mesh item is queued, built by the processor pool, collected on the main thread, and streamed to clients through acked sync requests.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/dynamic-mesh-server-send-loop)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| protocol | 2 (Feature) | 9 | 10 |  |

![The server send loop](../../svg/world/dynamic-mesh-server-send-loop.svg)

```mermaid
stateDiagram-v2
    state "Dirty" as s0
    state "Queued" as s1
    state "Building" as s2
    state "Built" as s3
    state "Collected" as s4
    state "SyncQueued" as s5
    state "Sending" as s6
    state "AwaitingAck" as s7
    state "Released" as s8
    [*] --> s0
    s0 --> s1: chunk-changed
    s1 --> s2: update-promotes
    s2 --> s3: build-complete
    s3 --> s4: main-thread-drain
    s4 --> s5: send-to-all-clients
    s5 --> s6: promote-active
    s6 --> s7: mesh-package-sent
    s7 --> s6: client-ack
    s6 --> s8: sync-complete
    s6 --> s8: ack-timeout
    s8 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Dirty |  | initial | A changed chunk has not yet been queued for dynamic mesh generation. |  |
| Queued |  | normal | AddUpdateData scheduled the item behind its delay or urgency timer. |  |
| Building |  | normal | The processor pool is building mesh bytes for the item on a builder thread. |  |
| Built |  | normal | The processor completed and HandleResult stored the bytes and region file entry. |  |
| Collected |  | normal | The main thread drained ReadyForCollection for the built item. |  |
| SyncQueued |  | normal | SendToAllClients placed a DynamicMeshSyncRequest on the SyncRequests queue. |  |
| Sending |  | normal | The active sync is promoted and authorized to send one mesh package to its client. |  |
| AwaitingAck |  | normal | A mesh package is in flight and the server waits for the client empty-package acknowledgement. |  |
| Released |  | final | The sync finished, timed out, or had no clients; the pooled bytes were released. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Dirty | chunk-changed |  | Queued | ChunkChanged calls AddUpdateData, which queues the item behind its delay or urgency timer. |  | `DynamicMeshManager::AddUpdateData` | [`docs/world/dynamic-mesh.md:410`](../../../docs/world/dynamic-mesh.md#L410) |
| 1 | Queued | update-promotes |  | Building | Update promotes the item through AddChunk to the Primary or Secondary thread queue. |  | `DynamicMeshManager::AddChunk` | [`docs/world/dynamic-mesh.md:411`](../../../docs/world/dynamic-mesh.md#L411) |
| 2 | Building | build-complete |  | Built | The processor reports Complete and HandleResult stores the bytes and region file entry. |  | `DynamicMeshBuilderManager::HandleResult` | [`docs/world/dynamic-mesh.md:412`](../../../docs/world/dynamic-mesh.md#L412) |
| 3 | Built | main-thread-drain |  | Collected | ReadyForCollection is drained on the main thread after the build completes. |  |  | [`docs/world/dynamic-mesh.md:413`](../../../docs/world/dynamic-mesh.md#L413) |
| 4 | Collected | send-to-all-clients |  | SyncQueued | SendToAllClients enqueues a DynamicMeshSyncRequest on SyncRequests. |  | `DynamicMeshServer::SendToAllClients` | [`docs/world/dynamic-mesh.md:414`](../../../docs/world/dynamic-mesh.md#L414) |
| 5 | SyncQueued | promote-active |  | Sending | DynamicMeshServer.Update promotes the request into ActiveSyncs up to MaxActiveSyncs. |  | `DynamicMeshServer::Update` | [`docs/world/dynamic-mesh.md:415`](../../../docs/world/dynamic-mesh.md#L415) |
| 6 | Sending | mesh-package-sent |  | AwaitingAck | NetPackageDynamicMesh is sent to the client and SendMessage is set false. |  |  | [`docs/world/dynamic-mesh.md:416`](../../../docs/world/dynamic-mesh.md#L416) |
| 7 | AwaitingAck | client-ack |  | Sending | The client empty-package ack calls ClientReadyForNextMesh and allows the next item to send. |  | `DynamicMeshServer::ClientReadyForNextMesh` | [`docs/world/dynamic-mesh.md:417`](../../../docs/world/dynamic-mesh.md#L417) |
| 8 | Sending | sync-complete |  | Released | SyncComplete or no remaining clients triggers SyncRelease and returns the pooled bytes. |  |  | [`docs/world/dynamic-mesh.md:418`](../../../docs/world/dynamic-mesh.md#L418) |
| 9 | Sending | ack-timeout |  | Released | An active sync waiting more than 20 seconds is dropped and released. |  |  | [`docs/world/dynamic-mesh.md:419`](../../../docs/world/dynamic-mesh.md#L419) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `chunk-changed` | ChunkChanged -> AddUpdateData | A chunk change is scheduled through AddUpdateData with the delay or urgency timer. |
| `update-promotes` | Update promotes -> AddChunk -> thread queue | The manager Update promotes the queued item and sends it to the builder Primary or Secondary queue. |
| `build-complete` | processor Complete -> HandleResult | The processor finishes and HandleResult stores the mesh bytes and region file entry. |
| `main-thread-drain` | ReadyForCollection drained on main thread | The main thread drains ReadyForCollection for items whose mesh bytes are built. |
| `send-to-all-clients` | SendToAllClients -> SyncRequests | SendToAllClients enqueues a DynamicMeshSyncRequest on the SyncRequests concurrent queue. |
| `promote-active` | promoted to ActiveSyncs (<= MaxActiveSyncs) | DynamicMeshServer.Update promotes queued requests into ActiveSyncs up to MaxActiveSyncs. |
| `mesh-package-sent` | NetPackageDynamicMesh sent to client | A mesh package is sent to the client and the SendMessage flag is cleared. |
| `client-ack` | client empty-package ack | The client returns an empty NetPackageDynamicMesh ack that calls ClientReadyForNextMesh. |
| `sync-complete` | SyncComplete / no clients | The sync entry completes or has no clients, so SyncRelease returns the pooled bytes. |
| `ack-timeout` | waited > 20s | An active sync entry waiting more than 20 seconds is dropped with a warning. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `DynamicMeshManager::Update` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshManager::AddUpdateData` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshThread::GenerationThread` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshBuilderManager::HandleResult` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshServer::Update` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshServer::SendToAllClients` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |
| `DynamicMeshServer::ClientReadyForNextMesh` | source | [`docs/world/dynamic-mesh.md`](../../../docs/world/dynamic-mesh.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- NetPackageDynamicMesh rides channel 1 with compression on and direction Both, so the same package type carries mesh bytes server to client and the empty acknowledgement client to server (docs/world/dynamic-mesh.md lines 352-369).
- Sending has two release transitions: SyncComplete or no clients calls SyncRelease, and an acknowledgement wait over 20 seconds drops the entry (docs/world/dynamic-mesh.md lines 418-419).

## Notes

- MaxActiveSyncs defaults to 10 and is console-settable; per-client ItemsToSend is keyed by region and the nearest region to the player is chosen first (docs/world/dynamic-mesh.md lines 381-400).
- The SendMessage flag flow control allows at most one outstanding mesh per client at a time; the client-to-server empty NetPackageDynamicMesh is the acknowledgement (docs/world/dynamic-mesh.md lines 402-405).
- The b10 send loop code exists and DynamicMeshServer.Update is still called from DynamicMeshManager.Update only while the manager ticks; a stock b10 server does not start the manager (docs/world/dynamic-mesh.md lines 338-343 and 539-545).
