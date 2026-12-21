# Server-Sent Events lifecycle

Generated from [`data/admin/webserver-sse-lifecycle.json`](../../data/admin/webserver-sse-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

An SSE request validates the events query parameter and event name, subscribes an SseClient, streams enqueued events through the queue thread, and closes on client disconnect, handler failure or shutdown.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/webserver-sse-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| protocol | 2 (Feature) | 7 | 8 |  |

![Server-Sent Events lifecycle](../../svg/admin/webserver-sse-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Opening" as s0
    state "BadRequest" as s1
    state "NotFound" as s2
    state "Subscribed" as s3
    state "Streaming" as s4
    state "Closed" as s5
    state "SSE complete" as s6
    [*] --> s0
    s0 --> s1: missing-events-param
    s0 --> s2: unknown-event-name
    s0 --> s3: listener-added
    s3 --> s4
    s4 --> s4: event-enqueued
    s4 --> s5: client-disconnect
    s4 --> s5: handler-failure
    s5 --> s6
    s1 --> [*]
    s2 --> [*]
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Opening |  | initial | An SSE request GET /sse with an events query parameter is opening. |  |
| BadRequest |  | final | The request was missing the events query parameter and received HTTP 400. |  |
| NotFound |  | final | The requested event name is not in the SSE handler event dictionary and received HTTP 400. |  |
| Subscribed |  | normal | The SseClient is added as a listener on the named AbsEvent. |  |
| Streaming |  | normal | The queue thread flushes enqueued events to the subscribed SSE client stream. |  |
| Closed |  | normal | The SSE stream has closed after client disconnect, handler failure or shutdown. |  |
| SSE complete |  | final | The SSE request lifecycle reaches its terminal closed state. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Opening | missing-events-param |  | BadRequest | Without the events query parameter the handler returns HTTP 400. |  |  | [`docs/admin/webserver.md:248`](../../../docs/admin/webserver.md#L248) |
| 1 | Opening | unknown-event-name |  | NotFound | An unknown event name returns HTTP 400. |  |  | [`docs/admin/webserver.md:249`](../../../docs/admin/webserver.md#L249) |
| 2 | Opening | listener-added |  | Subscribed | A valid request registers the SseClient on the named AbsEvent. |  |  | [`docs/admin/webserver.md:250`](../../../docs/admin/webserver.md#L250) |
| 3 | Subscribed | automatic |  | Streaming | SignalSendQueue wakes the queue thread to flush events to the client. |  |  | [`docs/admin/webserver.md:251`](../../../docs/admin/webserver.md#L251) |
| 4 | Streaming | event-enqueued |  | Streaming | A new event is enqueued and signalled while the stream stays open. |  |  | [`docs/admin/webserver.md:252`](../../../docs/admin/webserver.md#L252) |
| 5 | Streaming | client-disconnect |  | Closed | Client disconnect triggers ClientClosed and closes the stream. |  |  | [`docs/admin/webserver.md:253`](../../../docs/admin/webserver.md#L253) |
| 6 | Streaming | handler-failure |  | Closed | A handler throw returning 500 or Shutdown closes the stream. |  |  | [`docs/admin/webserver.md:254`](../../../docs/admin/webserver.md#L254) |
| 7 | Closed | automatic |  | SSE complete | The closed SSE handler reaches the end of its lifecycle. |  |  | [`docs/admin/webserver.md:255`](../../../docs/admin/webserver.md#L255) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `missing-events-param` | No events query parameter | The request has no events query parameter and the handler returns HTTP 400. |
| `unknown-event-name` | Event name not in dictionary | The requested event name is not found in the event dictionary and the handler returns HTTP 400. |
| `listener-added` | AbsEvent.AddListener(SseClient) | The SseClient is registered as a listener on the requested AbsEvent. |
| `event-enqueued` | New event enqueued and signalled | A producer enqueues a new event and signals the queue thread to flush it. |
| `client-disconnect` | Client disconnects | The SSE client disconnects and ClientClosed closes the stream. |
| `handler-failure` | Handler throws or shutdown | The handler throws with an HTTP 500 or shutdown occurs and the stream closes. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Webserver.UrlHandlers.SseHandler::HandleRequest` | source | [`docs/admin/webserver.md`](../../../docs/admin/webserver.md) |
| `Webserver.UrlHandlers.SseHandler::ClientClosed` | source | [`docs/admin/webserver.md`](../../../docs/admin/webserver.md) |
| `Webserver.UrlHandlers.SseHandler::QueueProcessThread` | source | [`docs/admin/webserver.md`](../../../docs/admin/webserver.md) |

## Notes

- Shutdown drains the queue process thread and listener removal on ClientClosed manages per-event subscriptions.
