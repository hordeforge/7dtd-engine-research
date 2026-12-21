# Holding and using an item (primary action)

Generated from [`data/gameplay/items-use-action.json`](../../data/gameplay/items-use-action.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

The hand draws a selected toolbelt item, accepts Execute press and release around per-tick updates, resolves the action to hit, fire, or consume, applies cooldown, and returns to ready or holsters on a switch.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/items-use-action)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| sequence | 2 (Feature) | 8 | 11 |  |

![Holding and using an item (primary action)](../../svg/gameplay/items-use-action.svg)

```mermaid
stateDiagram-v2
    state "Holstered" as s0
    state "Drawn" as s1
    state "Ready" as s2
    state "Executing" as s3
    state "Released" as s4
    state "Resolve action" as s5
    state "Cooldown" as s6
    state "Canceled" as s7
    [*] --> s0
    s0 --> s1: select-slot
    s1 --> s2
    s2 --> s3: execute-press
    s3 --> s3: execute-update
    s3 --> s4: execute-release
    s4 --> s5: action-executed
    s5 --> s6
    s6 --> s2: delay-elapsed
    s3 --> s7: cancel-action
    s7 --> s2
    s2 --> s0: switch-item
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Holstered |  | initial | Hand holds no drawn item and the held-item action lifecycle is idle. |  |
| Drawn |  | normal | SelectSlot set Current holding mode and Equip placed the item in the hand. |  |
| Ready |  | normal | Item is equipped and idle; OnUpdate runs while the hand waits for input. |  |
| Executing |  | normal | Primary action is in progress, advancing charge, auto-fire, or reload each tick. |  |
| Released |  | normal | Execute release arrived and the action awaits resolution if it has executed. |  |
| Resolve action |  | normal | Action resolves by hit, fireShot, or consume and mutates the held ItemValue. |  |
| Cooldown |  | normal | Degradation, effects, and buffs are applied while the attack interval or delay runs. |  |
| Canceled |  | normal | Executing action or reload was canceled and the hand returns to ready. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Holstered | select-slot |  | Drawn | SelectSlot selects holding mode Current and Equip draws the chosen item. |  |  | [`docs/gameplay/items.md:1537`](../../../docs/gameplay/items.md#L1537) |
| 1 | Drawn | automatic |  | Ready | OnUpdate runs while drawn and the item settles into the ready state. |  |  | [`docs/gameplay/items.md:1538`](../../../docs/gameplay/items.md#L1538) |
| 2 | Ready | execute-press |  | Executing | Execute with bReleased false starts the primary action. |  |  | [`docs/gameplay/items.md:1539`](../../../docs/gameplay/items.md#L1539) |
| 3 | Executing | execute-update |  | Executing | OnUpdate advances charge, auto-fire, or reload state during execution. |  |  | [`docs/gameplay/items.md:1540`](../../../docs/gameplay/items.md#L1540) |
| 4 | Executing | execute-release |  | Released | Execute with bReleased true releases the currently executing action. |  |  | [`docs/gameplay/items.md:1541`](../../../docs/gameplay/items.md#L1541) |
| 5 | Released | action-executed |  | Resolve action | When HasExecuted is true the action resolves by hit, fireShot, or consume and mutates the ItemValue. |  |  | [`docs/gameplay/items.md:1542`](../../../docs/gameplay/items.md#L1542) |
| 6 | Resolve action | automatic |  | Cooldown | Resolution applies degradation, effects, and buffs before entering cooldown. |  |  | [`docs/gameplay/items.md:1543`](../../../docs/gameplay/items.md#L1543) |
| 7 | Cooldown | delay-elapsed |  | Ready | When the attack interval or delay elapses the hand is ready again. |  |  | [`docs/gameplay/items.md:1544`](../../../docs/gameplay/items.md#L1544) |
| 8 | Executing | cancel-action |  | Canceled | CancelAction or CancelReload cancels the executing action or reload. |  |  | [`docs/gameplay/items.md:1545`](../../../docs/gameplay/items.md#L1545) |
| 9 | Canceled | automatic |  | Ready | Canceled action returns the hand directly to ready. |  |  | [`docs/gameplay/items.md:1546`](../../../docs/gameplay/items.md#L1546) |
| 10 | Ready | switch-item |  | Holstered | Switching item runs Unequip and TransitionRoutine and holsters the hand. |  |  | [`docs/gameplay/items.md:1547`](../../../docs/gameplay/items.md#L1547) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `select-slot` | SelectSlot | Player selects a toolbelt slot, setting Current holding mode and equipping the item. |
| `execute-press` | Execute press | Execute is called with bReleased false to start the primary action. |
| `execute-update` | Execute update tick | OnUpdate advances charge, auto-fire, or reload state during execution. |
| `execute-release` | Execute release | Execute is called with bReleased true to release the primary action. |
| `action-executed` | Action has executed | HasExecuted becomes true and the action resolves through hit, fireShot, or consume. |
| `delay-elapsed` | Cooldown elapsed | The attack interval or action delay elapsed so the hand is ready again. |
| `cancel-action` | Cancel action | CancelAction or CancelReload cancels the executing action or reload. |
| `switch-item` | Switch item | Player switches item, causing Unequip and TransitionRoutine to holster the hand. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Hand::Execute` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::OnUpdate` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::SelectSlot` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::SelectHoldingMode` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::Equip` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::Unequip` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `ItemClass::ExecuteAction` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Inventory::DecHoldingItem` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |

## Notes

- Hand.Execute gates on isSwitching and WaitForSecondaryRelease before calling ItemClass.ExecuteAction.
- The cancel paths name CancelAction and CancelReload; only their effect on the hand state is modeled.
