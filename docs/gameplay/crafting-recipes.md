# Crafting and recipes (dedicated V3.5.0)

**Owns:** the recipe model: `Recipe` (ingredients, output, crafting tier, unlock),
`CanCraft` validation, the `RecipeQueueItem` craft queue, and recipe unlock
progression.
**Not:** the workstation tile entity that hosts a server-ticked queue (that is
[tile-entities-power.md](../gameplay/tile-entities-power.md)); the crafting UI (client); XML
recipe content.
**Evidence:** `Recipe`, `RecipeQueueItem`, `CraftingManager`, `RecipesFromXml`,
`RecipeUnlockData` IL (dump locally with `tools/src/DumpMethod`, git-ignored).
**Hub:** [`INDEX.md`](../INDEX.md). **Method:** [`re-methodology.md`](../meta/re-methodology.md).
**Build:** V3.5.0 b16. The recipe loader and unlock/tier method bodies the
b18 diff did not touch keep their b10 widths; the shipped `recipes.xml`
and `progression.xml` backpack content was re-read.

**Authority (corrected):** crafting is **not** fully server-authoritative.
`Recipe.CanCraft` is invoked from the **client** crafting UI (`XUiC_ItemActionList`),
and **backpack** crafting runs its `RecipeQueueItem` queue client-side. In b18 the
server no longer validates the resulting inventory transaction: the
`TransactionalInventory` anti-dupe gate was removed and the owning client pushes its
containers as serialized blobs ([items.md](../gameplay/items.md) "Inventory
transactions"). The server-side authority that remains is **workstation** crafting,
whose queue ticks inside the server-owned `TileEntityWorkstation`
([tile-entities-power.md](../gameplay/tile-entities-power.md)). So the recipe model
is the same everywhere, but the *tick* is client (backpack) or server (workstation),
and b18 has no server-side item-movement gate behind the client craft.

---

## 1. The recipe model

`Recipe` is the definition loaded from `recipes.xml` (`RecipesFromXml`):

| Member | Role |
|---|---|
| `AddIngredient(itemValue, count)` / `ContainsIngredients` | the input requirements ([RecipeIngredient](#) = item + count) |
| `GetOutputItemClass` / output count | what is produced |
| `craftingTier` + `GetCraftingTier(player)` | tool/skill tier gate; higher tier improves output quality (`ModifyValue`) |
| `IsLearnable` / `IsUnlocked(player)` | progression gate (schematic / skill), see [§3](#3-recipe-unlock-progression) |
| `CanCraft(itemStacks, entity, tier)` / `CanCraftAny` | ingredient checks at one tier or across tiers |
| `Write` / `Read` | serialization (recipes can cross the wire) |

`ModifyValue(passiveEffect, ..., craftingTier)` applies crafting-tier passive
effects to the output, so the same recipe yields higher-quality output at a higher
tier (shared with the passive-effect/buff math, [buffs.md](../gameplay/buffs.md)).

**`recipes.xml` loader (`RecipesFromXml.<LoadRecipies>d__1.MoveNext`,
IL=436).** The load is a frame-budgeted coroutine: it yields back to the
frame loop whenever its `MicroStopwatch` exceeds
`Constants.cMaxLoadTimePerFrameMillis` (**50 ms**), so a large `recipes.xml` streams in
over several frames. Each `<recipe>` requires a `name` (an unknown item
throws `No item/block with name '...' existing`) and parses: `count` (1),
`material_based` (false), `tags` or `tag`
(`FastTags.Parse(attr + "," + recipeName)`), `tooltip`, `craft_area` (""),
`craft_tool` (looks up the item and sets `ItemClass.list[type].bCraftingTool
= true`), `craft_time` (-1), `learn_exp_gain` (20 on parse failure, -1
absent), `craft_exp_gain` (1, -1 absent), `is_trackable` (true),
`use_ingredient_modifier` (true), and a `MinEffectController.ParseXml`
block for recipe-level effects. Child elements are `<ingredient name count>`
(appended via `AddIngredient`; an unknown name throws) and
`<wildcard_forge_category>` (sets `wildcardForgeCategory`). Each recipe ends
with `Recipe.Init()` then `CraftingManager.AddRecipe(recipe)`; the whole load
finishes with `CraftingManager.PostInit()`. The editor export twin
`RecipesFromXml.SaveRecipes` (IL=125) writes `CraftingManager.GetAllRecipes()`
back to `<recipes>` XML and has no production callers on b9.

**`Recipe.Init` (IL=79)** derives the defaults left at -1 from the
ingredients: it sums each ingredient's `ItemClass.CraftComponentExp` and
`CraftComponentTime` times its count, then sets `unlockExpGain = 2 *
totalExp` (when < 0), `craftExpGain = totalExp` (when < 0),
`craftingTime = totalTime` (when < 0), and
`IsLearnable = tags.Test_AnySet(LearnableRecipe)`. `RecipeUnlockData.Init`
(IL=56) resolves an unlock text against `Progression.ProgressionClasses`
(perk), then `ChallengeGroup.GetGroup` / `ChallengeClass.GetChallenge`
(challenge), then `ItemClass.GetItemClass` (item), and falls back to
`UnlockTypes` 0 (7 in edit mode) when nothing matches.

**Registry (`CraftingManager`).** `AddRecipe` (IL=6) appends and clears the
lazy-sort flag `bSorted`; `PostInit` (IL=6) builds
`cacheNonScrapableRecipes()` and, when backpack crafting is enabled
(`XUiM_Recipes.BackpackCrafting == 1`), refreshes
`UpdateRecipesforBackpackCrafting()`. `GetScrapableRecipe(itemValue, count)`
(IL=77) resolves the forge scrap target: the item's `MadeOfMaterial` must
carry a `ForgeCategory` and the item class must not be `NoScrapping`, then
the first `wildcardForgeCategory` recipe whose output material shares the
same `ForgeCategory` (output type != item type) and whose output weight is
`<= itemWeight * count` wins.

**Registry accessors (all IL-verified):** `GetRecipe(name)` (IL=24) is a
linear scan by `Recipe.GetName` (null on miss); `GetRecipes()` (IL=3)
returns a copy of the list; `GetRecipes(name)` (IL=27) filters by name.
`ClearAllRecipes` (IL=3) clears the list (the `ReloadRecipes` reset).
`ClearAllGeneralRecipes()` (IL=30) removes every recipe whose `craftingArea`
is null or empty (the non-workstation recipes); `ClearCraftAreaRecipes(
craftArea, craftTool)` (IL=36) removes recipes whose `craftingArea` equals
the area and whose `craftingToolType` equals the tool's item type;
`ClearRecipe(recipe)` (IL=5) is the single-entry `Remove`.
`InitForNewGame()` (IL=10) resets the whole registry for a fresh game:
`ClearAllRecipes()` plus clearing `UnlockedRecipeList` /
`AlreadyCraftedList` / `FavoriteRecipeList` / `craftingAreaData`.
Favorites: `RecipeIsFavorite(recipe)` (IL=5) is `FavoriteRecipeList.
Contains(name)`; `ToggleFavoriteRecipe` (IL=17) adds/removes the name;
`GetFavoriteRecipesFromList(ref list)` (IL=31) filters the list in place.
`ClearLockedData` (IL=5) clears `lockedRecipeNames` + `lockedRecipeTypes`.
Workstation config: `AddWorkstationData(data)` (IL=17) upserts into
`craftingAreaData` by `WorkstationName`; `GetWorkstationData(name)`
(IL=12) is the lookup (null on miss).

---

## 2. Craft lifecycle (state machine)

A craft is requested for the backpack or a workstation. The Craft action checks
the requirements, queues the recipe and withdraws the inputs on successful
queueing. Completion produces the output and grants crafting XP (`AddCraftComplete`).

**Craft time and the `CraftingTime` passive (V3.3.0 re-read).** The clock a
recipe carries is `XUiM_Recipes.GetRecipeCraftTime` (IL=29): it evaluates
`EffectManager.GetValue(CraftingTime = 90, null, recipe.craftingTime, player,
recipe, recipe.tags, ...)`, multiplies the result by the static
`XUiM_Recipes.CraftingTimeModifier` (1 in the cctor; written from sandbox
option 97, `CraftingTime`, by `UpdateInGameValuesWithSandboxOptions`), and
clamps a negative value to 0. The tag context is the **recipe's own `tags`**
and the recipe rides along as the effect context, so a perk's `perc_add` row
matches by recipe tag rather than by item: `perkPackMule`'s `-.1..-.5` on
`packMuleCrafting` halves the 152 recipes carrying that tag at rank 5, and
`perkSalvageOperations` speeds the 33 `salvageScrap` ones. `Recipe.craftingTime`
is the file's `craft_time`, and the fetched value is what the queue stores in
`RecipeQueueItem.OneItemCraftTime`.

```mermaid
stateDiagram-v2
  [*] --> Requested
  Requested --> Rejected: missing ingredients / locked / tier too low
  Requested --> Queued: valid -> RecipeQueueItem enqueued, ingredients reserved
  Queued --> Crafting: timePassed accumulates (workstation fuel / backpack)
  Crafting --> Complete: timePassed >= craftTime
  Complete --> Output: produce output(ModifyValue by tier), AddCraftComplete (XP)
  Queued --> Cancelled: player cancels -> refund reserved ingredients
  Crafting --> Cancelled: cancel -> partial/refund
  Output --> [*]
  Rejected --> [*]
  Cancelled --> [*]
```

`ItemActionEntryCraft::RefreshEnabled` (IL=171) separately checks the unlock
(`IL_0063`), calls `hasItems` (`IL_011C`) and rejects a selected tier above the
player's (`IL_0133..0163`). Workstation crafting runs the same queue inside the
workstation tile entity (`HandleRecipeQueue`, see
[tile-entities-power.md](../gameplay/tile-entities-power.md)); backpack crafting runs it on the
player.

**Craft-complete XP (`EntityPlayerLocal.GiveExp(CraftCompleteData)`, IL=54):**
the `_craftCount_{recipeName}` custom var accumulates `RecipeUsedCount` per
craft, and the grant is `Progression.AddLevelExp(CraftExpGain / total,
"_xpFromCrafting", XPTypes 3, ...)` - the recipe's exp divided by the
cumulative craft count, so repeated crafts of the same recipe yield
diminishing XP. It also bumps `totalItemsCrafted`, fires
`QuestEventManager.CraftedItem(stack)`, and notifies the recipe UI
(`XUiC_RecipeStack.HandleCraftXPGained`).

**`Progression` leaves (V3.2.0 b9):** `AddLevelExp(exp, cvarXPName, xpType,
useBonus, notifyUI, instigatorID, itemValue)` (IL=161) is the XP grant: a
non-player parent returns the amount untouched; the instigator is resolved into
`MinEventContext`, `amount = exp * XPGain` then
`EffectManager.GetValue(XP = 87, itemValue, amount, parent, ..., <xpType name>
tag, ...)` when `useBonus`, clamped to 2^31-1, a `GameSparksCollector`
counter is bumped, the local player gets an XP icon notification, and the
amount is applied by `AddLevelExpRecursive` (IL=179). A level-up logs
`{0} made level {1} (was {2}), exp for next level {3}`. `getExpForLevel(level)`
(IL=10) is `min(BaseExpToLevel * ExpMultiplier^level, int.MaxValue)`;
`getLevelFloat` (IL=14) is `Level + 1 - ExpToNextLevel / GetExpForNextLevel()`.
`AddXPDeficit` (IL=65) adds `GetValue(97) * nextLevelExp` then clamps the
deficit via `GetValue(96)` (death XP-loss). `SpendSkillPoints(points, name)`
(IL=16) routes `SkillPoints`-currency perks through
`addProgressionCurrency` (IL=85), which clamps to `MaxLevel` and scales the
grant by `GetValue(SkillPoints = 86, ...)` for the point-type class.
`GetPerkList(list, skillName)` (IL=40) collects the perk/quest-class values
whose parent matches. Persistence: `Write(bw, isNetwork)` (IL=51) emits version
**3** + `Level` u16 + `ExpToNextLevel` i32 + `SkillPoints` u16 + count + per
`ProgressionValue`; `Read(br, parent)` (IL=100) warns `Progression Read {0},
new` and builds a fresh `Progression` when the entity has none.
`SetupData` (IL=144) instantiates every `ProgressionClass` registry entry into a
`ProgressionValue` (level + `CalculatedCostForLevel`) and rebuilds the quick
list + passive-keys index.

**`ProgressionValue` (the per-player entry):** `set_Level` (IL=24) invalidates
the frame cache and pins skills to `MaxLevel` (skills are always maxed).
`GetCalculatedLevel(ea)` (IL=79) is frame-cached: `Level` plus a bonus from
`EffectManager.GetValue` over the type's passive (perk 83, skill 84, quest 85)
when the class has one. `get_PercToNextLevel` (IL=15) is
`1 - CostForNextLevel / CalculatedCostForLevel(level + 1)`; `CanPurchase(ea,
level)` (IL=9) is `level <= MaxLevel`; `IsLocked(ea)` (IL=6) is
`GetCalculatedMaxLevel(ea, this) == 0`. Wire: `Write` (IL=17) is version **1**
+ `name` + `level` (u8) + `costForNextLevel` (i32); `Read` (IL=16) mirrors it.

**`ProgressionClass` (the definition):** `ModifyValue(ea, pv, effect, ...)`
(IL=17) applies the class's `Effects` with `pv.GetCalculatedLevel(ea)` as the
level - the perk-level-driven effect chain. `CalculatedCostForLevel(level)`
(IL=31) is `(int)(CostMultiplier^level * BaseCostToLevel)` unless an
`OverrideCost` array exists, then `OverrideCost[level - 1]` (0 out of range).
`GetCalculatedMaxLevel(ea, pv)` (IL=78) binary-searches the `LevelRequirements`
list for the last level whose `RequirementGroup` passes `canRun` (IL=8:
null-gated `IsValid`), clamped to `[MinLevel, MaxLevel]`; with no requirements
attributes default to 20 and everything else to `MaxLevel`. `AddLevelRequirement`
(IL=7) keys by level; `GetRequirementsForLevel(level)` (IL=20) falls back to a
fresh `LevelRequirement(level)`; `PostInit` (IL=14) sorts the requirements by
level. `FireEvent` / `HasEvents` (IL=9 each) forward to the class `Effects`.

### Ingredient counts, validation and tracking

**Evidence.** Offsets verified in the retained V3.4.0 b10 managed dump
(`Constants::.cctor`, `IL_0013..0019`). The [V3.5.0 b16 delta ledger](../inventories/v3.5.0-delta-ledger.md)
lists no body change for the calculations below. Continuity is inferred from
that comparison. `XUiM_PlayerInventory::RemoveItems` itself changed from 56
to 65 instructions. Its new internals are not decoded here.

**Per craft.** `Recipe::CanCraft` (IL=128) stores `GetCraftingTier(player)`
on the recipe and substitutes a lower requested tier unless it is exactly
`-1` (`IL_0000..0021`). For each ingredient it starts with the integer stack
count. `UseIngredientModifier=false` jumps directly to the stack check
(`IL_003A..0047`). With modifiers enabled the order matters.

1. `EffectManager.GetValue` takes `CraftingIngredientCount` (198), a null
   item argument, the count as a float, the entity, the recipe, tags parsed
   from the **ingredient name** and the tier. `conv.i4` truncates the result
   toward zero (`IL_0049..007F`). Zero and negative results bypass scaling
   and the minimum (`IL_0081..0083`).
2. For a positive integer, multiply it as a float by
   `XUiM_Recipes.GetCraftingInputModifier(recipe)`, truncate toward zero
   **again**, then take `max(1, result)` (`IL_0085..0097`). For example,
   an effect result of 2.9 and a factor of 1.5 yield 3 per craft. A
   result of 0.9 becomes zero before multiplication, even at a factor of 3.
3. A nonpositive requirement needs no stack. Otherwise subtract matching
   item-type counts, skipping stacks with both mod slots and installed mods.
   A positive remainder fails (`IL_0098..0108`). `ContainsIngredients`
   (IL=39) only tests whether any type matches.

**Sandbox input.** The global `CraftingInputModifier` defaults to 1. The
`sandboxIgnore` tag forces the effective factor to 1. Otherwise the getter
returns the global value (`XUiM_Recipes::.cctor`, `IL_000A..000F` and
`IL_00F8..0102`, `GetCraftingInputModifier`, IL=9). [Option 98](../admin/sandbox-options.md)
uses [SpeedValues](sandbox-options-page.md#5-the-65-value-sets), which includes
zero and excludes negatives.

| Caller | Decision |
|---|---|
| `Recipe::CanCraft` | Even a zero factor requires one when step 2 runs. `XUiC_ItemActionList::SetCraftingActionList` (IL=686, `IL_073F..074D`) uses this check for Scrap. |
| `Recipe::CanCraftAny` (IL=134) | Try the player's tier down through zero. The two conversions are at `IL_0069` and `IL_007B`. Only a **positive global** modifier enables the minimum (`IL_007E..0094`). The first satisfied tier succeeds (`IL_0129..0139`). |
| `ItemActionEntryCraft::hasItems` (IL=200) | Clear the temporary list. An effective factor of zero succeeds immediately, even before testing `UseIngredientModifier` (`IL_000E..0029`). Otherwise use raw counts when disabled (`IL_004B..0050`) or truncate at `IL_00AD` and `IL_00BE` with the same minimum rule as `CanCraftAny` (`IL_00C1..00D7`). |
| `XUiC_RecipeTrackerIngredientsList::Update` (IL=211) | Use the raw count when disabled. Otherwise truncate at `IL_00FA` and `IL_0120`, with the same positive-global minimum rule (`IL_0108..0141`). Clear nonpositive entries (`IL_0146..0166`). |

**Withdrawal.** For an ingredient with quality, `hasItems` substitutes one
when the integer **before scaling** was exactly zero. It counts eligible
matching stacks one at a time (`IL_00E4..01BD`). The final list and batch
count go to the inventory and, where present, workstation checks
(`IL_01DD..0229`). `XUiM_PlayerInventory::HasItems` (IL=55) multiplies the
integer count by the batch at `IL_0011`. When the list is empty,
`ItemActionEntryCraft::OnActivated` (IL=227) tries to queue the recipe
and returns before withdrawal (`IL_012F..0154`).
With inputs, successful queueing precedes the grid or inventory `RemoveItems`
call (`IL_01B9..0215`).

**Tracking.** `SetCraftingActionList` skips Track for an untrackable recipe
or zero effective factor (`IL_027F..02A2`). `ItemActionEntryTrackRecipe::OnActivated`
(IL=59, `IL_0035..00AB`) toggles off the same recipe and tier. A different
pair sets the selected quality and resets the batch to one.
`XUiC_RecipeTrackerWindow::RecipeTracker_OnTrackedRecipeChanged` (IL=16,
`IL_001D..0027`) copies the tracked batch. `Update` (IL=72, `IL_0057..00D3`)
passes it to the list and uses the tracked tier for a quality-bearing
**output**, otherwise the player's crafting tier. The list snapshots that
tier in `set_Recipe` (IL=20, `IL_0007..001A`) and recomputes it for `-1`
(`Update`, `IL_0035..0061`). `XUiC_RecipeTrackerIngredientEntry::set_Ingredient`
(IL=51, `IL_0007..0074`) clears material-based entries. For the others,
completion means `held >= perCraft * batch`. `XUiM_PlayerInventory::GetItemCount(ItemValue)`
(IL=19, `IL_0000..0022`) sums backpack and toolbelt with modded items excluded.

The list's separate `GetActiveIngredientCount` (IL=99, `IL_0058..005D` and
`IL_00A4..00DD`) counts positive adjusted requirements only. When modifiers
are disabled it skips the increment, even though `Update` uses the raw counts.

### Wire frames

`Recipe.Write` (IL=56):
`Version:u16, itemValueType:i32, count:i32, IsScrap:bool, craftingTime:f32,
craftExpGain:i32, craftingArea:string` (null -> ""), then
`ingredientCount:i32` and that many `ItemStack.Write` bodies. The craft-
queue record `RecipeQueueItem.Write` (IL=82, version 2) is:
`Multiplier:i16, IsCrafting:bool, CraftingTimeLeft:f32`, optional
`RepairItem` (`hasRepair:bool` + `ItemValue.Write` + `AmountToRepair:u16`),
`Quality:u8, StartingEntityId:i32, OneItemCraftTime:f32`, then optional
`Recipe` (full frame above). Recipes and queue items ride the workstation /
backpack UI sync packages ([protocol.md](../network/protocol.md)).

`RecipeQueueItem.Read` (IL=116) mirrors it: version **u16** (below 2, one i32 is
read and discarded), then the same fields; at version >= **2** the trailing
recipe uses the full `Recipe.Read` frame, below it the inline legacy shape
(`itemValueType`, `count`, ingredients count + `ItemStack.Read` each,
`craftingTime`, `craftExpGain`, `IsScrap`). A missing trailing recipe with a
non-zero discarded value warns
`[RecipeQueueItem] In-progress recipe has outdata data and has been discarded.`
`ReadLegacy` (IL=101) is the header-less v1 shape; `Clear` (IL=32) nulls the
recipe, resets the fields (`OneItemCraftTime = -1`,
`StartingEntityId = -1`) and clears the repair item.

---

## 3. Recipe unlock progression

Recipes may be locked until learned. `RecipeUnlockData` / `RecipeLockTypes` define
how a recipe is unlocked (skill level, perk, or a learned schematic item), and
`IsUnlocked(player)` resolves it against the player's progression.

```mermaid
stateDiagram-v2
  [*] --> Locked: RecipeLockTypes (skill / perk / schematic)
  Locked --> Unlocked: player meets requirement (skill up / read schematic)
  Unlocked --> Unlocked: CanCraft may proceed (subject to ingredients + tier)
  Locked --> Locked: CanCraft blocked regardless of ingredients
```

Always-available recipes are simply not locked. Unlock state is part of player
progression, saved with the player profile ([server-lifecycle.md](../admin/server-lifecycle.md)).

**Unlock and tier evaluation (IL-pinned).** `IsUnlocked(player)` (IL=31)
short-circuits true when `XUiM_Recipes.CraftingProgression` is off or the
recipe is not learnable; otherwise it computes
`EffectManager.GetValue(RecipeTagUnlocked = 73, null,
player.GetCVar(GetName()), this, this.tags, ...)` and requires `> 0` - the
unlock gate is passive **73** seeded by a player cvar named after the recipe
(the learned-schematic marker). `GetCraftingTier(player)` (IL=22) returns
flat **6** when `CraftingProgression` is off, else
`EffectManager.GetValue(CraftingTier = 91, null, 1, player, this,
this.tags, ...)` - the per-recipe tier comes from passive **91** modulated by
the recipe's tags. `ModifyValue` (IL=15) delegates to the recipe's
`MinEffectController.ModifyValue(...)`, so output quality can carry
recipe-level effects on top of the caller's base/percent pair.

**The unlock write path closes the loop.** `CraftingManager.UnlockRecipe(recipe,
player)` (IL=21, plus the name-only overload IL=18) adds `GetName()` to the
`UnlockedRecipeList` hash set, fires the `RecipeUnlocked` event, and - when a
player is passed - `SetCVar(recipeName, 1)`. That is exactly the cvar
`Recipe.IsUnlocked` reads: `GetCVar(GetName())` seeds passive `RecipeTagUnlocked`
(73). `LockRecipe(name, locktype)` (IL=40) ORs the `RecipeLockTypes` flag into
the parallel `lockedRecipeNames` / `lockedRecipeTypes` list entry (case-
insensitive name match), and `GetLockedRecipeCount` / `GetUnlockedRecipeCount`
report the sizes for the UI.

**V3.3.0 backpack recipes.** `recipes.xml` adds three learnable workbench
recipes, all `count=1` with `tags="learnable,workbenchCrafting"` and
`CraftingIngredientCount` effects that raise the ingredient cost per
crafting tier:

| recipe | craft_time | base ingredients | tier cost scaling |
|---|---:|---|---|
| `backpackSmall` | 10 s | sewingKit 1, cloth 5, forgedIron 0 | sewingKit +1..5, cloth +5..20, iron +1..5 at tier 4..6 |
| `backpackMedium` | 30 s | sewingKit 7, leather 25, forgedIron 5 | sewingKit +1..5, leather +5..25, iron +5..25 |
| `backpackLarge` | 60 s | sewingKit 13, leather 50, scrapPolymers 20, forgedSteel 5, legendaryParts 0 | all four scale, legendaryParts +1 at tier 6 |

They are the first craftable `EquipSlot="Backpack"` items; equipping one
raises the carried grid through the `BagSize` effect
([progression.md](../gameplay/progression.md) "Backpack capacity and
`craftingBackpack`"), so the craft tier both gates and improves the output
like any other tiered recipe.

**The `craftingBackpack` skill drives their unlock.** `progression.xml` adds a
`crafting_skill` named `craftingBackpack` (max level 100, parent
`attCrafting`) with `display_entry` rows at levels 5,10,15,20,25,30
(small), 40,45,50,55,60,65 (medium) and 75,80,85,90,95,100 (large). Its
effect group is the same two-pass pattern other crafting skills use:
`RecipeTagUnlocked` seeds passive 73 for the three recipe tags from the
first matching level, and `CraftingTier` (91) adds 1..5 for each tag at the
listed levels, so `IsUnlocked` and `GetCraftingTier` above read it with no
loader change. `items.xml` adds `backpackSkillMagazine`
(`Unlocks craftingBackpack`, tag `backpackCSM`), and the `PackMule` perk
raises the `LootProb` of that magazine until the skill reaches 100.

---

## 4. The craft list's categories (client UI)

The crafting screen's category cells and the filter behind them are two separate
mechanisms, and a reimplementation that draws the cells without the filter shows
every recipe under every category.

**Where the cells come from.** `XUiC_CategoryList::SetupCategoriesByWorkstation`
(IL=126) reads `UIDisplayInfoManager.Current.GetCraftingCategoryDisplayList(<workstation>)`
at IL_00BE..IL_00C4, then fills one `XUiC_CategoryEntry` per
`CraftingCategoryDisplayEntry` from its `Name`, `Icon` and `DisplayName` fields
(IL_00E7..IL_0111). The argument is the **workstation kind**, and
`ui_display.xml` keys its lists by it (`<crafting_category_list display_type="forge">`).
The one string that is not a workstation is `"skills"`: at IL_0018..IL_0023 it takes
a different branch that walks `Progression.ProgressionClasses`, keeps the classes
whose `IsAttribute` is true, skips `attcrafting` unless
`XUiM_Recipes.CraftingProgression` is set, and uses each class's `Name` and `Icon`.

**How a recipe obtains its category.** `XUiM_Recipes::FilterRecipesByCategory`
(IL=91) is the whole rule, one pass over the list:

| Step | IL | Effect |
|---|---|---|
| `recipe.isChallenge` | IL_0017 | kept, whatever the category |
| `recipe.isQuest` | IL_002B | kept |
| `recipe.IsTracked` | IL_003C | kept |
| `ItemClass::GetForId(recipe.itemValueType)` | IL_0052 | the output item; null drops the recipe |
| item `IsBlock()` ? `Block.list[id].GroupNames` : `ItemClass.Groups` | IL_005C..IL_007E | the candidate names; null drops the recipe |
| `Extensions::EqualsCaseInsensitive(group, category)` | IL_0090..IL_009B | kept on the first match |

So a recipe's craft-list category is **not stored on the recipe**: it is the output
item's own group list (`items.xml`'s `Group` property, split on commas, which is the
`ItemClass.Groups` array; a block output uses the block's `GroupNames` instead), and
the match is case-insensitive over the whole list. A recipe with several groups
appears under each of them, and the challenge, quest and tracked recipes are the
three exceptions that bypass the filter entirely.

**The selection is not drawn.** A cell's pressed state goes to `XUiC_CategoryEntry::set_Selected`
(IL=9), which stores the flag and calls `XUiV_Button::set_Selected` (IL=13); that method swaps the
button to its `selectedSpriteName` and `selectedSpriteColor` (`updateCurrentSprite` IL=54,
IL_0008..IL_0030). `XUiV_Button::.ctor` initialises all four sprite colours to `Color.white` and
all four sprite names to `String.Empty`, and `get_SelectedSpriteName` falls back to
`defaultSpriteName` when the selected name is empty (IL=11). The category cell in
`XUi_InGame/templates.xml` states neither a selected sprite nor a selected colour and no `style`,
so in this build selecting a category changes no pixel: the category is told to the player by the
list's own content and by the header below.

**The header follows the category.** `XUiC_CraftingListInfo` is the craft list's controller: its
`Init` (IL=55) resolves `windowicon` into `icoCategoryIcon`, `windowname` into `lblName` and
`unlockedcount` into `lblUnlockedCount` (the label is commented out in this build's `windows.xml`),
`HandleCategoryChanged` (IL=9) stores the entry's `CategoryDisplayName` and `SpriteName`, and
`Update` (IL=43) writes `lblName.Text = categoryName`,
`icoCategoryIcon.SpriteName = spriteName` and `lblUnlockedCount.Text = "{0}/{1}"` from
`CraftingManager.GetUnlockedRecipeCount()` and `GetLockedRecipeCount()`. So the header's own static
label (`text_key="xuiBasics"`) and its `Craft_Icon_Basics` sprite are replaced at the first category
change, which is why the icon the file names is absent from the shipped bundles and the screen
still has one.

**A category change clears the search box.** `XUiC_RecipeList::SetCategory` (IL=22) sets
`txtInput.Text` to the empty string before it stores the new category, then re-reads the recipe
data, marks the controller dirty and sets `resortRecipes` and `pageChanged`. A query typed under
one category therefore never filters the next one, and the page returns to the first.

Evidence: `XUiC_CategoryList` (31 methods, IL=126 for the workstation setup) and
`XUiM_Recipes::FilterRecipesByCategory` (IL=91), plus `XUiC_CategoryEntry` (17 methods),
`XUiC_CraftingListInfo` (9), and `XUiV_Button`'s selected-state methods, dumped with
`tools/src/DumpMethod` from the V3.4.0 b10 player `Assembly-CSharp.dll`; the dumps are
regenerable and git-ignored per rule 2.

---

## 4. Dedicated relevance and residuals

- **Split authority (see header).** The client checks ingredients and runs the
  backpack queue. The server owns the workstation tile entity's queue. See
  [inventory transactions](items.md) for the inventory sync boundary.
- **Residual / content:** `recipes.xml` (data); the crafting UI; skill/perk trees
  are progression content.

---

## Related docs

| Doc | Role |
|---|---|
| [tile-entities-power.md](../gameplay/tile-entities-power.md) | Workstation/forge that hosts a craft queue |
| [items.md](../gameplay/items.md) | ItemValue/ItemClass (ingredients + output) |
| [buffs.md](../gameplay/buffs.md) | Passive-effect math (crafting-tier quality) |
| [server-lifecycle.md](../admin/server-lifecycle.md) | Player progression / unlock persistence |

## Changelog

- **2026-12-29:** Verified ingredient truncation, zero-input branches, the
  Craft action and tracker decisions against V3.4.0 b10 and checked the
  [V3.5.0 b16 method changes](../inventories/v3.5.0-delta-ledger.md).
- **2026-11-15:** The selected category draws nothing (all four button colours default to white
  and the selected sprite falls back to the default, `XUiV_Button::.ctor` IL=47,
  `updateCurrentSprite` IL=54); the header's `windowname` and `windowicon` follow the
  category (`XUiC_CraftingListInfo` IL=55/9/43); a category change clears the search box
  (`XUiC_RecipeList::SetCategory` IL=22).
- **2026-11-15:** The craft list's categories pinned: the cell list is
  `UIDisplayInfoManager.GetCraftingCategoryDisplayList(<workstation>)`
  (`XUiC_CategoryList::SetupCategoriesByWorkstation` IL=126, `"skills"` special-cased),
  and a recipe's category is its output item's group list matched case-insensitively
  (`XUiM_Recipes::FilterRecipesByCategory` IL=91), with challenge, quest and tracked
  recipes bypassing the filter (§4).
- **2026-11-01:** `CraftingTime` (passive 90) pinned: `GetRecipeCraftTime`
  (IL=29) scales `recipe.craftingTime` at the recipe's own tags and clamps at zero (§2).
- **2026-08-11:** cMaxLoadTimePerFrameMillis pinned 50 ms (Constants cctor IL).
- **2026-08-11:** ProgressionValue IL re-verified: SpendSkillPoints IL=16, addProgressionCurrency IL=85, GetPerkList IL=40, Write IL=51, Read IL=100, SetupData IL=144, set_Level IL=24, GetCalculatedLevel IL=79, get_PercToNextLevel IL=15, CanPurchase IL=9, IsLocked IL=6, Write IL=17, Read IL=16, ProgressionClass ModifyValue IL=17, CalculatedCostForLevel IL=31, GetCalculatedMaxLevel IL=78, canRun IL=8, AddLevelRequirement IL=7, GetRequirementsForLevel IL=20, PostInit IL=14, FireEvent/HasEvents IL=9 (exact).
- **2026-08-11:** Craft/wire IL re-verified: CanCraft IL=128, CanCraftAny IL=134, ContainsIngredients IL=39, Recipe.Write IL=56, RecipeQueueItem.Write IL=82 / Read IL=116 / ReadLegacy IL=101 / Clear IL=32, IsUnlocked IL=31, GetCraftingTier IL=22, ModifyValue IL=15, UnlockRecipe IL=21/18, LockRecipe IL=40 (exact).
- **2026-08-11:** Recipe IL re-verified: <LoadRecipies>d__1.MoveNext IL=436, SaveRecipes IL=123, Recipe.Init IL=79, RecipeUnlockData.Init IL=56, CraftingManager AddRecipe IL=6, PostInit IL=6, GetScrapableRecipe IL=77, GetRecipe IL=24, GetRecipes IL=3/27, ClearAllRecipes IL=3, ClearAllGeneralRecipes IL=30, ClearCraftAreaRecipes IL=36, ClearRecipe IL=5, InitForNewGame IL=10, RecipeIsFavorite IL=5, ToggleFavoriteRecipe IL=17, GetFavoriteRecipesFromList IL=31, ClearLockedData IL=5, AddWorkstationData IL=17, GetWorkstationData IL=12 (exact).
- **2026-08-11:** Progression IL re-verified: GiveExp(CraftCompleteData) IL=54, AddLevelExp IL=161, AddLevelExpRecursive IL=179, getExpForLevel IL=10, getLevelFloat IL=14, AddXPDeficit IL=65 (exact).
- **2026-08-10:** CraftingManager IL re-verified: AddRecipe IL=6, PostInit IL=6, GetRecipe IL=24, GetRecipes IL=3 (exact).
- **2026-08-10:** RecipesFromXml.SaveRecipes IL=123, Recipe.Init IL=79 re-verified.
- **2026-08-08:** EntityPlayerLocal.GiveExp (IL=54): _craftCount_ recipe var
  accumulation, AddLevelExp(CraftExpGain / total, _xpFromCrafting), quest
  CraftedItem hook.

- **2026-08-08:** RecipeQueueItem read side: Read (IL=116) version u16 +
  legacy inline recipe below v2 + outdata warning; ReadLegacy (IL=101)
  header-less v1; Clear (IL=32) field resets.
- **2026-08-08:** ProgressionClass: ModifyValue with calculated level;
  CalculatedCostForLevel multiplier/override; GetCalculatedMaxLevel
  requirement binary search + clamp (attribute 20 default); AddLevelRequirement/
  GetRequirementsForLevel; PostInit sort; FireEvent/HasEvents.
- **2026-08-08:** ProgressionValue: set_Level frame-cache invalidation + skill
  pin; GetCalculatedLevel frame-cached + type passive 83/84/85 bonus;
  PercToNextLevel; CanPurchase MaxLevel; IsLocked; Write v1 / Read.
- **2026-08-08:** Progression leaves: AddLevelExp (IL=161) XPGain + XP(87)
  bonus + clamp + GameSparks counter + recursive apply + level-up log;
  getExpForLevel/getLevelFloat; AddXPDeficit 97/96; SpendSkillPoints +
  addProgressionCurrency (SkillPoints 86, MaxLevel clamp); GetPerkList;
  Write v3 / Read new-if-missing; SetupData registry instantiation.
- **2026-08-08:** CraftingManager registry: AddRecipe lazy sort, PostInit
  cacheNonScrapable + backpack refresh, GetScrapableRecipe (IL=77) forge
  category + weight gate, UnlockRecipe (IL=21) sets the IsUnlocked cvar
  (passive 73 seed), LockRecipe OR-flag, count getters.
- **2026-10-24:** V3.3.0 b18: `recipes.xml` backpack recipes (10/30/60 s,
  `CraftingIngredientCount` tier scaling), `craftingBackpack` skill
  (`RecipeTagUnlocked` + `CraftingTier` effects), `backpackSkillMagazine`
  unlock. Loader and `IsUnlocked`/`GetCraftingTier` bodies unchanged.
- **2026-08-08:** recipes.xml loader (LoadRecipies MoveNext IL=436):
  frame-budgeted coroutine, full attribute parse, craft_tool bCraftingTool
  side effect, wildcard_forge_category, PostInit; Recipe.Init (IL=79)
  component exp/time defaults + LearnableRecipe tag; RecipeUnlockData.Init
  (IL=56) perk/challenge/item resolution order; SaveRecipes (IL=123) editor
  export, no callers.
- **2026-08-08:** IL-pinned validation: CanCraft (IL=128) tier cache + clamp,
  CraftingIngredientCount (198) count modifier, modded-item exclusion, per-
  ingredient scan; CanCraftAny (IL=134) tier loop; GetCraftingTier (IL=22)
  flat 6 off / CraftingTier (91); IsUnlocked (IL=31) RecipeTagUnlocked (73)
  seeded by recipe-name cvar; ContainsIngredients (IL=39) type-only;
  ModifyValue (IL=15) MinEffectController; wire frames Recipe.Write (IL=56)
  and RecipeQueueItem.Write (IL=82 v2).
- **2026-07-23:** Initial crafting/recipe reversal (Recipe model, CanCraft validation, craft-queue lifecycle, unlock progression) with state machines.
