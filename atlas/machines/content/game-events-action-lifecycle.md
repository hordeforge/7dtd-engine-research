# GameEvent action node lifecycle

Generated from [`data/content/game-events-action-lifecycle.json`](../../data/content/game-events-action-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [content](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Content slice dispatcher](content-overview.md)

BaseAction is the single action node contract inside a sequence. Each tick an armed action in the current phase is gated by its requirements, runs OnPerformAction, and returns one of four ActionCompleteStates values that decides completion, phase jumps, Twitch refund propagation, or re-arming on reset.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/game-events-action-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 10 | 16 | `GameEvent.SequenceActions.BaseAction.ActionCompleteStates` |

![GameEvent action node lifecycle](../../svg/content/game-events-action-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Armed" as s0
    state "Gating" as s1
    state "Denied outcome" as s2
    state "Executing" as s3
    state "Complete outcome" as s4
    state "InCompleteRefund outcome" as s5
    state "Sequence refunded" as s6
    state "Complete phase jump" as s7
    state "Denied phase jump" as s8
    state "Done" as s9
    [*] --> s0
    s0 --> s1: sequence-tick
    s1 --> s2: requirements-failed
    s1 --> s3: requirements-passed
    s3 --> s0: in-complete
    s3 --> s4: action-complete
    s3 --> s5: action-refund
    s5 --> s4: ignore-refund
    s5 --> s6: twitch-refund
    s5 --> s9: other-action-complete
    s4 --> s7: phase-on-complete
    s2 --> s8: phase-on-denied
    s4 --> s9
    s2 --> s9
    s7 --> s9: phase-jump
    s8 --> s9
    s9 --> s0: reset
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Armed |  | initial | Init or Reset cleared IsComplete so the action is ready for the sequence tick. |  |
| Gating |  | normal | PerformAction evaluates the action requirements list before OnPerformAction. |  |
| Denied outcome |  | normal | RequirementsNotMet (2) was returned; the action is marked complete and may jump to PhaseOnDenied. |  |
| Executing |  | normal | All requirements passed and OnPerformAction ran the verb, returning one of the ActionCompleteStates values. |  |
| Complete outcome |  | normal | Complete (3) was returned; the action is marked complete and may jump to PhaseOnComplete. |  |
| InCompleteRefund outcome |  | normal | InCompleteRefund (1) was returned and the sequence checks IgnoreRefund, AllowRefunds, and ActionType. |  |
| Sequence refunded |  | final | AllowRefunds and ActionType TwitchAction ended the sequence and refunded the requester. |  |
| Complete phase jump |  | normal | The PhaseOnComplete target is applied and actions at or above the target reset. |  |
| Denied phase jump |  | normal | The PhaseOnDenied target is applied and actions at or above the target reset. |  |
| Done |  | normal | The action result has been dispatched; the action waits for Reset on a phase jump or loop repeat, or the sequence ends. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Armed | sequence-tick |  | Gating | The sequence tick reaches an armed action whose Phase equals CurrentPhase. |  |  | [`docs/content/game-events.md:203`](../../../docs/content/game-events.md#L203) |
| 1 | Gating | requirements-failed |  | Denied outcome | A requirement returns false, so PerformAction returns RequirementsNotMet (2). |  | `GameEvent.SequenceActions.BaseAction.PerformAction` | [`docs/content/game-events.md:204`](../../../docs/content/game-events.md#L204) |
| 2 | Gating | requirements-passed |  | Executing | All requirements pass and OnPerformAction runs the concrete action verb. |  | `GameEvent.SequenceActions.BaseAction.OnPerformAction` | [`docs/content/game-events.md:205`](../../../docs/content/game-events.md#L205) |
| 3 | Executing | in-complete |  | Armed | InComplete (0) keeps the action live so it runs again next tick in the same phase. |  |  | [`docs/content/game-events.md:206`](../../../docs/content/game-events.md#L206) |
| 4 | Executing | action-complete |  | Complete outcome | Complete (3) marks the action complete and checks PhaseOnComplete. |  |  | [`docs/content/game-events.md:207`](../../../docs/content/game-events.md#L207) |
| 5 | Executing | action-refund |  | InCompleteRefund outcome | InCompleteRefund (1) enters the refund branch for IgnoreRefund and AllowRefunds handling. |  |  | [`docs/content/game-events.md:208`](../../../docs/content/game-events.md#L208) |
| 6 | InCompleteRefund outcome | ignore-refund |  | Complete outcome | With IgnoreRefund set the refund outcome is treated as complete. |  |  | [`docs/content/game-events.md:209`](../../../docs/content/game-events.md#L209) |
| 7 | InCompleteRefund outcome | twitch-refund |  | Sequence refunded | AllowRefunds with ActionType TwitchAction refunds the requester and marks the whole sequence complete. |  |  | [`docs/content/game-events.md:210`](../../../docs/content/game-events.md#L210) |
| 8 | InCompleteRefund outcome | other-action-complete |  | Done | Other action types only mark the action complete and apply no phase jump. |  |  | [`docs/content/game-events.md:211`](../../../docs/content/game-events.md#L211) |
| 9 | Complete outcome | phase-on-complete |  | Complete phase jump | PhaseOnComplete is not -1, so the completed action requests the sequence phase jump. |  |  | [`docs/content/game-events.md:212`](../../../docs/content/game-events.md#L212) |
| 10 | Denied outcome | phase-on-denied |  | Denied phase jump | PhaseOnDenied is not -1, so the denied action requests the sequence phase jump. |  |  | [`docs/content/game-events.md:213`](../../../docs/content/game-events.md#L213) |
| 11 | Complete outcome | automatic |  | Done | No PhaseOnComplete jump is requested, so the completed action reaches Done without changing the phase. |  |  | [`docs/content/game-events.md:214`](../../../docs/content/game-events.md#L214) |
| 12 | Denied outcome | automatic |  | Done | No PhaseOnDenied jump is requested, so the denied action reaches Done without changing the phase. |  |  | [`docs/content/game-events.md:215`](../../../docs/content/game-events.md#L215) |
| 13 | Complete phase jump | phase-jump |  | Done | The sequence performs the phase jump and resets all actions with Phase at or above the target. |  |  | [`docs/content/game-events.md:216`](../../../docs/content/game-events.md#L216) |
| 14 | Denied phase jump | automatic |  | Done | The denied phase jump path finishes and reaches Done. |  |  | [`docs/content/game-events.md:217`](../../../docs/content/game-events.md#L217) |
| 15 | Done | reset |  | Armed | Reset called on a phase jump or loop repeat re-arms the action with IsComplete false. |  |  | [`docs/content/game-events.md:218`](../../../docs/content/game-events.md#L218) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `sequence-tick` | Sequence tick reaches this action | GameEventActionSequence.Update touches the action because its Phase equals CurrentPhase and IsComplete is false. |
| `requirements-failed` | A requirement returns false | UseRequirements is set and one BaseRequirement.CanPerform evaluation fails, returning RequirementsNotMet (2). |
| `requirements-passed` | All requirements pass | Every requirement gate passes, so PerformAction calls OnPerformAction for the actual verb. |
| `in-complete` | OnPerformAction returns InComplete (0) | The action stays live and runs again on the next tick in the same phase. |
| `action-complete` | OnPerformAction returns Complete (3) | The verb finished, so the action is marked complete and may jump to PhaseOnComplete. |
| `action-refund` | OnPerformAction returns InCompleteRefund (1) | The action signals an inactivity or Twitch refund outcome, entering the refund branch. |
| `ignore-refund` | IgnoreRefund is set | An InCompleteRefund result with IgnoreRefund treats the action as complete instead of refunding. |
| `twitch-refund` | AllowRefunds and ActionType TwitchAction | An InCompleteRefund result on a TwitchAction sequence with AllowRefunds ends the whole sequence with a requester refund. |
| `other-action-complete` | Other ActionTypes mark complete without a jump | An InCompleteRefund on a non-Twitch action type only marks the action complete and applies no phase jump. |
| `phase-on-complete` | PhaseOnComplete is not -1 | A completed action has a declared PhaseOnComplete target and requests the sequence phase jump. |
| `phase-on-denied` | PhaseOnDenied is not -1 | A denied action has a declared PhaseOnDenied target and requests the sequence phase jump. |
| `phase-jump` | Sequence phase jump runs | The sequence applies the jump target and resets all actions with Phase at or above the target. |
| `reset` | Reset called on phase jump or loop repeat | After a phase jump or loop repeat, Reset re-arms the action with IsComplete false. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameEvent.SequenceActions.BaseAction::PerformAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.BaseAction::OnPerformAction` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.BaseAction::CanPerform` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.BaseAction::Reset` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEvent.SequenceActions.BaseAction::Init` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |
| `GameEventActionSequence::Update` | source | [`docs/content/game-events.md`](../../../docs/content/game-events.md) |

## Notes

- The diagram also shows Done returning to the terminal marker when the sequence ends; that end is the sequence reaping this action, so no separate final state is modelled.
- RequirementsNotMet (2), Complete (3), and InCompleteRefund (1) are the three nonzero values of BaseAction.ActionCompleteStates; InComplete (0) repeats.
