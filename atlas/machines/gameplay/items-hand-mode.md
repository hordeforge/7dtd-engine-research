# Holding and using an item (equip and switch)

Generated from [`data/gameplay/items-hand-mode.json`](../../data/gameplay/items-hand-mode.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

The Hand holding mode selects which inventory instance is held: no slot, Current toolbelt slot, Bare hand, or Transient external item, and a slot switch runs Unequip and TransitionRoutine before reconciling and equipping.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/items-hand-mode)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 8 |  |

![Holding and using an item (equip and switch)](../../svg/gameplay/items-hand-mode.svg)

```mermaid
stateDiagram-v2
    state "No slot" as s0
    state "Current toolbelt item" as s1
    state "Bare hand" as s2
    state "Transient item" as s3
    state "Switching" as s4
    [*] --> s0
    s0 --> s1: select-first-slot
    s1 --> s1: same-slot
    s1 --> s2: select-bare
    s1 --> s3: select-transient
    s2 --> s1: select-current-from-bare
    s3 --> s1: select-current-from-transient
    s1 --> s4: select-other
    s4 --> s1: transition-complete
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| No slot |  | initial | No toolbelt slot has been selected for the hand yet. |  |
| Current toolbelt item |  | normal | HoldingMode Current is active and the hand uses the selected toolbelt slot item. |  |
| Bare hand |  | normal | HoldingMode Bare is active because the slot is empty or holstered. |  |
| Transient item |  | normal | HoldingMode Transient is active and the hand holds an external transient item. |  |
| Switching |  | normal | Unequip and TransitionRoutine are running while changing holding mode or item. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | No slot | select-first-slot |  | Current toolbelt item | SelectSlot selects an index and SelectHoldingMode switches to Current with holster time. |  |  | [`docs/gameplay/items.md:1555`](../../../docs/gameplay/items.md#L1555) |
| 1 | Current toolbelt item | same-slot |  | Current toolbelt item | Selecting the same slot and item triggers OnHoldingReset and stays in Current. |  |  | [`docs/gameplay/items.md:1556`](../../../docs/gameplay/items.md#L1556) |
| 2 | Current toolbelt item | select-bare |  | Bare hand | SelectHoldingMode(Bare) selects an empty slot or a holstered hand. |  |  | [`docs/gameplay/items.md:1557`](../../../docs/gameplay/items.md#L1557) |
| 3 | Current toolbelt item | select-transient |  | Transient item | SelectHoldingMode(Transient) selects an externally held item instance. |  |  | [`docs/gameplay/items.md:1558`](../../../docs/gameplay/items.md#L1558) |
| 4 | Bare hand | select-current-from-bare |  | Current toolbelt item | SelectHoldingMode(Current) returns to the current toolbelt held item. |  |  | [`docs/gameplay/items.md:1559`](../../../docs/gameplay/items.md#L1559) |
| 5 | Transient item | select-current-from-transient |  | Current toolbelt item | SelectHoldingMode(Current) returns from the transient item to the current item. |  |  | [`docs/gameplay/items.md:1560`](../../../docs/gameplay/items.md#L1560) |
| 6 | Current toolbelt item | select-other |  | Switching | SelectHoldingMode(other) starts Unequip and TransitionRoutine for the switch. |  |  | [`docs/gameplay/items.md:1561`](../../../docs/gameplay/items.md#L1561) |
| 7 | Switching | transition-complete |  | Current toolbelt item | CompleteTransition reconciles held instances and Equip installs the new item. |  |  | [`docs/gameplay/items.md:1562`](../../../docs/gameplay/items.md#L1562) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `select-first-slot` | Select first slot | SelectSlot selects a toolbelt slot and SelectHoldingMode switches to Current. |
| `same-slot` | Same slot reselected | The same slot and item are selected again and OnHoldingReset runs. |
| `select-bare` | Select bare hand | SelectHoldingMode(Bare) selects an empty or holstered slot so the bare hand is held. |
| `select-transient` | Select transient item | SelectHoldingMode(Transient) selects an externally held item instance. |
| `select-current-from-bare` | Current from bare | SelectHoldingMode(Current) returns from the bare hand to the current toolbelt item. |
| `select-current-from-transient` | Current from transient | SelectHoldingMode(Current) returns from a transient held item to the current toolbelt item. |
| `select-other` | Select other holding mode | SelectHoldingMode(other) starts Unequip and TransitionRoutine before switching. |
| `transition-complete` | Transition complete | CompleteTransition clears switching, reconciles the hand, and equips the new item. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Hand::SelectSlot` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::SelectHoldingMode` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::CompleteTransition` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::Reconcile` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::get_Held` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::Equip` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Hand::Unequip` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |
| `Inventory::SetHoldingItemIdx` | source | [`docs/gameplay/items.md`](../../../docs/gameplay/items.md) |

## Notes

- Remote entities call CompleteTransition directly instead of starting TransitionRoutine.
- HoldingMode values are Current 0, Bare 1, and Transient 2; Hand.get_Held resolves which instance is held.
