# Craft lifecycle

Generated from [`data/gameplay/crafting-craft-lifecycle.json`](../../data/gameplay/crafting-craft-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A craft request is validated by CanCraft, queued as a RecipeQueueItem, accumulates craft time, and completes by consuming ingredients, producing tiered output and granting crafting XP, or is rejected or cancelled.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/crafting-craft-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 7 | 7 |  |

![Craft lifecycle](../../svg/gameplay/crafting-craft-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Requested" as s0
    state "Rejected" as s1
    state "Queued" as s2
    state "Crafting" as s3
    state "Complete" as s4
    state "Output produced" as s5
    state "Cancelled" as s6
    [*] --> s0
    s0 --> s1: can-craft-false
    s0 --> s2: can-craft-true
    s2 --> s3: time-accumulates
    s3 --> s4: craft-time-reached
    s4 --> s5
    s2 --> s6: cancel-queued
    s3 --> s6: cancel-crafting
    s1 --> [*]
    s5 --> [*]
    s6 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Requested |  | initial | Player or workstation has requested a craft that awaits CanCraft validation. |  |
| Rejected |  | final | CanCraft failed because of missing ingredients, a locked recipe, or low tier. |  |
| Queued |  | normal | RecipeQueueItem is enqueued and its ingredients are reserved. |  |
| Crafting |  | normal | Craft time is accumulating in the workstation or backpack queue. |  |
| Complete |  | normal | Craft time elapsed; completion consumes ingredients and produces output. |  |
| Output produced |  | final | Output is produced by tier ModifyValue and AddCraftComplete grants crafting XP. |  |
| Cancelled |  | final | Player cancelled the craft; reserved ingredients or partial progress are handled. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Requested | can-craft-false |  | Rejected | CanCraft false rejects the request for missing ingredients, lock, or low tier. |  |  | [`docs/gameplay/crafting-recipes.md:135`](../../../docs/gameplay/crafting-recipes.md#L135) |
| 1 | Requested | can-craft-true |  | Queued | Valid request enqueues a RecipeQueueItem and reserves ingredients. |  |  | [`docs/gameplay/crafting-recipes.md:136`](../../../docs/gameplay/crafting-recipes.md#L136) |
| 2 | Queued | time-accumulates |  | Crafting | timePassed accumulates while workstation fuel or backpack time advances. |  |  | [`docs/gameplay/crafting-recipes.md:137`](../../../docs/gameplay/crafting-recipes.md#L137) |
| 3 | Crafting | craft-time-reached |  | Complete | timePassed reaches craftTime and the craft becomes complete. |  |  | [`docs/gameplay/crafting-recipes.md:138`](../../../docs/gameplay/crafting-recipes.md#L138) |
| 4 | Complete | automatic |  | Output produced | Ingredients are consumed, tier output is produced, and AddCraftComplete grants XP. |  |  | [`docs/gameplay/crafting-recipes.md:139`](../../../docs/gameplay/crafting-recipes.md#L139) |
| 5 | Queued | cancel-queued |  | Cancelled | Player cancellation of a queued craft refunds the reserved ingredients. |  |  | [`docs/gameplay/crafting-recipes.md:140`](../../../docs/gameplay/crafting-recipes.md#L140) |
| 6 | Crafting | cancel-crafting |  | Cancelled | Cancelling a crafting item yields a partial result or refund. |  |  | [`docs/gameplay/crafting-recipes.md:141`](../../../docs/gameplay/crafting-recipes.md#L141) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `can-craft-false` | CanCraft is false | Ingredient stacks, unlock state, or crafting tier fails the CanCraft check. |
| `can-craft-true` | CanCraft is true | Request passes CanCraft and a RecipeQueueItem is enqueued with ingredients reserved. |
| `time-accumulates` | Craft time accumulates | timePassed accumulates from workstation fuel or backpack craft time. |
| `craft-time-reached` | Craft time reached | timePassed reaches the recipe craft time and the queued craft completes. |
| `cancel-queued` | Cancel queued craft | Player cancels a queued craft and reserved ingredients are refunded. |
| `cancel-crafting` | Cancel running craft | Player cancels a craft in progress, leaving partial progress or a refund. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Recipe::CanCraft` | source | [`docs/gameplay/crafting-recipes.md`](../../../docs/gameplay/crafting-recipes.md) |
| `XUiM_Recipes::GetRecipeCraftTime` | source | [`docs/gameplay/crafting-recipes.md`](../../../docs/gameplay/crafting-recipes.md) |
| `EntityPlayerLocal::GiveExp` | source | [`docs/gameplay/crafting-recipes.md`](../../../docs/gameplay/crafting-recipes.md) |
| `RecipeQueueItem::Write` | source | [`docs/gameplay/crafting-recipes.md`](../../../docs/gameplay/crafting-recipes.md) |

## Notes

- CanCraft checks ingredient stacks, recipe unlock state, and available crafting tier.
- Workstation crafting runs the same queue inside the workstation tile entity; backpack crafting runs it on the player.
