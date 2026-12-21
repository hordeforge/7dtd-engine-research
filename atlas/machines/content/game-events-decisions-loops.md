# GameEvent decisions and loops control flow

Generated from [`data/content/game-events-decisions-loops.json`](../../data/content/game-events-decisions-loops.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Content slice dispatcher](content-overview.md)

BaseDecision and BaseLoop are BaseActions that contain a child action phase machine, giving the event interpreter nested control flow. DecisionIf runs its child once when the latched condition is true, LoopWhile rechecks and resets children, and LoopFor counts iterations until loopCount is reached before returning Complete.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/game-events-decisions-loops)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 10 | 15 |  |

![GameEvent decisions and loops control flow](../../svg/content/game-events-decisions-loops.svg)

```mermaid
stateDiagram-v2
    state "Idle" as s0
    state "Check condition" as s1
    state "Skipped" as s2
    state "Child phase machine" as s3
    state "Run child phase" as s4
    state "Child machine complete" as s5
    state "Recheck condition" as s6
    state "Count iterations" as s7
    state "Finished" as s8
    state "Refund propagated" as s9
    [*] --> s0
    s0 --> s1: perform-tick
    s1 --> s2: condition-false-skip
    s1 --> s3: condition-true
    s3 --> s4
    s4 --> s4: child-tick
    s4 --> s4: child-phase-progress
    s4 --> s5: child-machine-complete
    s4 --> s9: child-refund
    s5 --> s8: decision-if
    s5 --> s6: loop-while
    s5 --> s7: loop-for
    s6 --> s3: condition-still-true
    s6 --> s8: condition-now-false
    s7 --> s3: more-iterations
    s7 --> s8: loop-exhausted
    s2 --> [*]
    s8 --> [*]
    s9 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | The decision or loop action is armed and has not yet been ticked by the parent sequence. |  |
| Check condition |  | normal | PerformAction evaluates the condition list under condition_type Any or All; DecisionIf latches the result. |  |
| Skipped |  | final | DecisionIf found the condition false and returned Complete (3) without running its child block. |  |
| Child phase machine |  | normal | Composite child action list replicating the sequence phase machine with its own currentPhase and phaseMax. |  |
| Run child phase |  | normal | The child phase machine runs actions of its currentPhase and advances or jumps phases. |  |
| Child machine complete |  | normal | The child phase machine finished and the decision or loop decides how to finish or repeat. |  |
| Recheck condition |  | normal | LoopWhile reset its children and is re-evaluating the condition before another iteration. |  |
| Count iterations |  | normal | LoopFor incremented currentLoop and compares it with the resolved loopCount. |  |
| Finished |  | final | The decision or loop returns Complete (3) to the parent sequence. |  |
| Refund propagated |  | final | A child refund propagated upward; the node returns InCompleteRefund (1) to the parent sequence. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | perform-tick |  | Check condition | The parent sequence calls PerformAction on the node during a tick. |  |  | [`docs/content/game-events.md:297`](../../../docs/content/game-events.md#L297) |
| 1 | Check condition | condition-false-skip |  | Skipped | DecisionIf sees the condition false and returns Complete (3) immediately, skipping the block. |  |  | [`docs/content/game-events.md:298`](../../../docs/content/game-events.md#L298) |
| 2 | Check condition | condition-true |  | Child phase machine | The condition is true and latched, so the child phase machine starts. |  |  | [`docs/content/game-events.md:299`](../../../docs/content/game-events.md#L299) |
| 3 | Child phase machine | automatic |  | Run child phase | The composite child phase machine enters RunPhase at its initial entry. |  |  | [`docs/content/game-events.md:301`](../../../docs/content/game-events.md#L301) |
| 4 | Run child phase | child-tick |  | Run child phase | Child actions of currentPhase run with the same ActionCompleteStates dispatch as a sequence tick. |  |  | [`docs/content/game-events.md:302`](../../../docs/content/game-events.md#L302) |
| 5 | Run child phase | child-phase-progress |  | Run child phase | An empty pass increments currentPhase, or a PhaseOnComplete or PhaseOnDenied jump resets children. |  |  | [`docs/content/game-events.md:303`](../../../docs/content/game-events.md#L303) |
| 6 | Run child phase | child-machine-complete |  | Child machine complete | The child machine reaches currentPhase at or above phaseMax and reports Complete. |  |  | [`docs/content/game-events.md:307`](../../../docs/content/game-events.md#L307) |
| 7 | Run child phase | child-refund |  | Refund propagated | A child returns InCompleteRefund while Owner.AllowRefunds is set and the refund propagates upward. |  |  | [`docs/content/game-events.md:306`](../../../docs/content/game-events.md#L306) |
| 8 | Child machine complete | decision-if |  | Finished | DecisionIf is one shot: after its child machine completes, it unlatches and returns Complete. |  |  | [`docs/content/game-events.md:308`](../../../docs/content/game-events.md#L308) |
| 9 | Child machine complete | loop-while |  | Recheck condition | LoopWhile resets children and re-evaluates its condition on the next tick. |  |  | [`docs/content/game-events.md:309`](../../../docs/content/game-events.md#L309) |
| 10 | Child machine complete | loop-for |  | Count iterations | LoopFor increments currentLoop and resets its children. |  |  | [`docs/content/game-events.md:310`](../../../docs/content/game-events.md#L310) |
| 11 | Recheck condition | condition-still-true |  | Child phase machine | The LoopWhile condition is still true, so the child phase machine runs again. |  |  | [`docs/content/game-events.md:311`](../../../docs/content/game-events.md#L311) |
| 12 | Recheck condition | condition-now-false |  | Finished | The LoopWhile condition is now false and the loop returns Complete. |  |  | [`docs/content/game-events.md:312`](../../../docs/content/game-events.md#L312) |
| 13 | Count iterations | more-iterations |  | Child phase machine | currentLoop is less than loopCount, so another child iteration runs. |  |  | [`docs/content/game-events.md:313`](../../../docs/content/game-events.md#L313) |
| 14 | Count iterations | loop-exhausted |  | Finished | currentLoop reached loopCount and LoopFor returns Complete. |  |  | [`docs/content/game-events.md:314`](../../../docs/content/game-events.md#L314) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `perform-tick` | PerformAction tick | The parent sequence calls PerformAction on the decision or loop action during its tick. |
| `condition-false-skip` | DecisionIf condition false | A DecisionIf latches RunActions false and returns Complete (3) immediately, skipping its block. |
| `condition-true` | Condition true and latched | The condition check is true on first execution, so the decision or loop enters its child phase machine. |
| `child-tick` | Child actions of currentPhase dispatched | Each tick runs child actions of currentPhase through the same ActionCompleteStates dispatch as a sequence. |
| `child-phase-progress` | Empty child pass or phase jump | An empty child pass increments currentPhase, or a PhaseOnComplete or PhaseOnDenied jump resets children. |
| `child-machine-complete` | Child machine Complete | The child phase machine reaches currentPhase at or above phaseMax and reports Complete. |
| `child-refund` | Child returns InCompleteRefund with AllowRefunds | A child action returns InCompleteRefund while the owner sequence has AllowRefunds set, propagating the refund upward. |
| `decision-if` | DecisionIf one shot | A DecisionIf completes after its single child machine run. |
| `loop-while` | LoopWhile resets children and rechecks condition | A LoopWhile resets every child and re-evaluates its condition on the next tick. |
| `loop-for` | LoopFor increments currentLoop and resets children | A LoopFor increments currentLoop and resets children after each child machine completion. |
| `condition-still-true` | LoopWhile condition still true | The re-evaluated LoopWhile condition remains true, so the child machine runs again. |
| `condition-now-false` | LoopWhile condition false | The re-evaluated LoopWhile condition is false, so the loop finishes. |
| `more-iterations` | currentLoop below loopCount | LoopFor has remaining iterations because currentLoop is less than loopCount. |
| `loop-exhausted` | currentLoop reaches loopCount | LoopFor has reached loopCount and returns Complete. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameEvent.SequenceDecisions.DecisionIf::OnPerformAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceLoops.LoopWhile::OnPerformAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceLoops.LoopFor::OnPerformAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.BaseAction::PerformAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.BaseAction::Reset` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |

## Notes

- The composite ChildPhase state is flattened in this model: RunPhase runs the child actions and its completion feeds IterDone, matching the diagram exits from ChildPhase.
- Because a decision or loop returns InComplete while its children run, the parent sequence re-enters it every tick and nesting recurses into a tree-walking interpreter.
- WaitUntil, WaitWhile, and BaseWait are degenerate condition-holding loops documented in the same section but not drawn as separate states.
