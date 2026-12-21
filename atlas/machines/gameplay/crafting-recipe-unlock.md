# Recipe unlock progression

Generated from [`data/gameplay/crafting-recipe-unlock.json`](../../data/gameplay/crafting-recipe-unlock.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A learnable recipe starts locked by skill, perk, or schematic requirements and becomes unlocked when the player meets the requirement; while locked it blocks CanCraft regardless of ingredients.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/crafting-recipe-unlock)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 2 | 3 |  |

![Recipe unlock progression](../../svg/gameplay/crafting-recipe-unlock.svg)

```mermaid
stateDiagram-v2
    state "Locked" as s0
    state "Unlocked" as s1
    [*] --> s0
    s0 --> s1: requirement-met
    s1 --> s1: craft-check
    s0 --> s0: craft-blocked
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Locked |  | initial | Learnable recipe is locked by a RecipeLockTypes skill, perk, or schematic requirement. |  |
| Unlocked |  | normal | Player meets the unlock requirement and CanCraft may proceed subject to ingredients and tier. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Locked | requirement-met |  | Unlocked | Player meets the requirement through a skill level up or reading a schematic. |  |  | [`docs/gameplay/crafting-recipes.md:262`](../../../docs/gameplay/crafting-recipes.md#L262) |
| 1 | Unlocked | craft-check |  | Unlocked | On an unlocked recipe CanCraft may proceed, subject to ingredients and tier. |  |  | [`docs/gameplay/crafting-recipes.md:263`](../../../docs/gameplay/crafting-recipes.md#L263) |
| 2 | Locked | craft-blocked |  | Locked | While locked, CanCraft is blocked regardless of ingredients. |  |  | [`docs/gameplay/crafting-recipes.md:264`](../../../docs/gameplay/crafting-recipes.md#L264) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `requirement-met` | Requirement met | Player meets the skill level, perk, or schematic requirement for the recipe. |
| `craft-check` | CanCraft check | CanCraft may proceed on an unlocked recipe, subject to ingredients and tier. |
| `craft-blocked` | CanCraft blocked | CanCraft is blocked while the recipe is locked regardless of ingredients. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `Recipe::IsUnlocked` | source | [`docs/gameplay/crafting-recipes.md`](../../../docs/gameplay/crafting-recipes.md) |
| `Recipe::GetCraftingTier` | source | [`docs/gameplay/crafting-recipes.md`](../../../docs/gameplay/crafting-recipes.md) |
| `CraftingManager::UnlockRecipe` | source | [`docs/gameplay/crafting-recipes.md`](../../../docs/gameplay/crafting-recipes.md) |
| `CraftingManager::LockRecipe` | source | [`docs/gameplay/crafting-recipes.md`](../../../docs/gameplay/crafting-recipes.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- IsUnlocked short-circuits true when XUiM_Recipes.CraftingProgression is off or the recipe is not learnable, so those recipes bypass the locked state (crafting-recipes.md:270-275).

## Notes

- Always-available recipes are not locked and are outside this machine; it models recipes that start locked.
- Unlock state is part of player progression and is saved with the player profile.
