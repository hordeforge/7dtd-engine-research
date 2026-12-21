# GameEvent sequence lifecycle

Generated from [`data/content/game-events-sequence-lifecycle.json`](../../data/content/game-events-sequence-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Content slice dispatcher](content-overview.md)

One GameEventActionSequence instance runs from XML template to a result: HandleAction approves or denies it, a tick clones and queues it, StartSequence stamps its start time, and Update walks its phase machine until completion, Twitch refund, or abort when the target is lost. A reaper pass releases the ReservedCount budget.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/game-events-sequence-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 8 | 10 | `GameEventActionSequence.CurrentPhase` |

![GameEvent sequence lifecycle](../../svg/content/game-events-sequence-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Parsed template" as s0
    state "Requested" as s1
    state "Denied" as s2
    state "Queued" as s3
    state "Running" as s4
    state "Refunded" as s5
    state "Completed" as s6
    state "Aborted" as s7
    [*] --> s0
    s0 --> s1: handle-action
    s1 --> s2: can-perform-failed
    s1 --> s3: clone-queued
    s3 --> s4: first-tick
    s4 --> s4: tick-pass
    s4 --> s4: phase-advance
    s4 --> s4: phase-jump
    s4 --> s5: action-refunded
    s4 --> s6: phase-max-reached
    s4 --> s7: target-lost
    s2 --> [*]
    s5 --> [*]
    s6 --> [*]
    s7 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Parsed template |  | initial | A GameEventActionSequence template parsed by GameEventsFromXml from gameevents.xml and initialized by HandleTemplateInit, held in GameEventSequences. |  |
| Requested |  | normal | HandleAction received a request and is evaluating requirements, action gates, and the SingleInstance rule for the template. |  |
| Denied |  | final | CanPerform was false or a SingleInstance sequence already runs; the requester gets NetPackageGameEventResponse Denied. |  |
| Queued |  | normal | The template clone has target context and sits in ActionSequenceUpdates waiting for its first tick. |  |
| Running |  | normal | StartSequence has stamped StartTime and Update iterates current-phase actions tick by tick, advancing phases or jumping as actions return. |  |
| Refunded |  | final | A TwitchAction returned InCompleteRefund with AllowRefunds; the requester gets TwitchRefundNeeded and the sequence is reaped. |  |
| Completed |  | final | CurrentPhase reached PhaseMax; the requester is notified Completed and the reserved spawn count is released on reap. |  |
| Aborted |  | final | The target vanished while AllowRefunds was set; the reaper pass aborts the sequence and releases ReservedCount. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Parsed template | handle-action |  | Requested | GameEventManager.HandleAction looks up the template by name after parsing and initialization finished. |  |  | [`docs/content/game-events.md:129`](../../../docs/content/game-events.md#L129) |
| 1 | Requested | can-perform-failed |  | Denied | The sequence CanPerform gate or any action gate fails, or a SingleInstance template already has a running sequence. |  |  | [`docs/content/game-events.md:130`](../../../docs/content/game-events.md#L130) |
| 2 | Requested | clone-queued |  | Queued | The approved template is cloned, given target and requester context, and appended to ActionSequenceUpdates. |  | `GameEventActionSequence.Clone` `GameEventActionSequence.SetupTarget` | [`docs/content/game-events.md:132`](../../../docs/content/game-events.md#L132) |
| 3 | Queued | first-tick |  | Running | On the first tick HandleActionUpdates calls StartSequence, replacing the StartTime sentinel with Time.time. |  | `GameEventActionSequence.StartSequence` | [`docs/content/game-events.md:133`](../../../docs/content/game-events.md#L133) |
| 4 | Running | tick-pass |  | Running | Update performs one pass over incomplete actions whose Phase matches CurrentPhase and dispatches PerformAction or the inactivity refund. |  | `GameEventActionSequence.Update` | [`docs/content/game-events.md:134`](../../../docs/content/game-events.md#L134) |
| 5 | Running | phase-advance |  | Running | When a pass touches nothing, CurrentPhase increments so empty phases fall through toward PhaseMax. |  |  | [`docs/content/game-events.md:135`](../../../docs/content/game-events.md#L135) |
| 6 | Running | phase-jump |  | Running | A PhaseOnComplete or PhaseOnDenied jump moves CurrentPhase and resets every action whose Phase is at or above the new phase. |  |  | [`docs/content/game-events.md:136`](../../../docs/content/game-events.md#L136) |
| 7 | Running | action-refunded |  | Refunded | An action returns InCompleteRefund while AllowRefunds applies and the sequence ActionType is TwitchAction, refunding the requester. |  |  | [`docs/content/game-events.md:137`](../../../docs/content/game-events.md#L137) |
| 8 | Running | phase-max-reached |  | Completed | CurrentPhase reaches or exceeds PhaseMax, marking IsComplete and notifying the requester Completed. |  |  | [`docs/content/game-events.md:138`](../../../docs/content/game-events.md#L138) |
| 9 | Running | target-lost |  | Aborted | The reverse-order reaper finds the target gone while AllowRefunds is set and aborts the sequence. |  |  | [`docs/content/game-events.md:139`](../../../docs/content/game-events.md#L139) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `handle-action` | HandleAction called for the event name | A client request, Twitch action, block trigger, quest action, or nested call invokes GameEventManager.HandleAction with the event name. |
| `can-perform-failed` | CanPerform false or SingleInstance already running | The template requirement and action gates fail, or a same-name sequence is already running for a SingleInstance template, so the request is denied. |
| `clone-queued` | Clone and SetupTarget into ActionSequenceUpdates | The approved template is cloned with target context and appended to ActionSequenceUpdates. |
| `first-tick` | First tick runs StartSequence | HandleActionUpdates sees the StartTime sentinel -1 and stamps Time.time through StartSequence. |
| `tick-pass` | Update pass over current-phase actions | GameEventActionSequence.Update runs one pass over incomplete actions whose Phase equals CurrentPhase. |
| `phase-advance` | No action left in phase, CurrentPhase increments | An empty pass with no phase jump advances CurrentPhase so empty phases fall through. |
| `phase-jump` | PhaseOnComplete or PhaseOnDenied jump | An action requests a phase jump; CurrentPhase moves to the target and every action with Phase at or above the new phase resets. |
| `action-refunded` | Action returns InCompleteRefund for a TwitchAction | An action returns InCompleteRefund while AllowRefunds applies and the sequence is a TwitchAction, ending the sequence with a refund. |
| `phase-max-reached` | CurrentPhase reaches PhaseMax | The phase machine runs past its highest declared phase, marking the sequence complete and notifying the requester. |
| `target-lost` | Target lost with AllowRefunds | The reaper pass finds !HasTarget() while AllowRefunds is set and aborts the sequence. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameEventManager::HandleAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEventActionSequence::CanPerform` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEventActionSequence::StartSequence` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEventActionSequence::Update` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEventActionSequence::HasTarget` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEventManager::HandleActionUpdates` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- HandleAction appears twice in methods.txt with different signatures, both matching the cited document context.

## Notes

- The terminal states are implicit reaping points: Completed, Refunded, and Aborted have no outgoing transitions in the diagram; the manager reap pass removes IsComplete sequences and returns ReservedSpawnCount.
- The phase jump path resets actions with Phase at or above the new phase, so a backward jump re-runs them.
- HandleAction writes incoming variables into the template EventVariables before cloning, while Clone does not copy that reference; the doc records this as an observed quirk.
