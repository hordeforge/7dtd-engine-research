# Item framework (dedicated V3.5.0)

**Owns:** the item system core that runs on the server: `ItemValue` (the packed
item instance), `ItemStack` (value plus count), `ItemClass` (the definition and
its `Actions` array), the `ItemAction` behavior contract
(`ExecuteAction`/`StartHolding`/`OnHoldingUpdate` and the primary/secondary action
convention), the representative action categories (attack, ranged, eat, dynamic),
how holding and using an item runs server-side, the toolbelt/bag/equipment
containers, durability/degradation, and how an item applies buffs and fires
MinEvents.
**Not:** the individual `items.xml` / `item_modifiers.xml` content (data, not IL);
the `Item*` classes and `ItemAction` subclasses one by one (they are enumerated in
[../inventories/item-actions.md](../inventories/item-actions.md); this doc reverses the
**framework**, with attack/ranged/eat/dynamic as representatives); the
`XUiC_*` inventory windows and item view models / muzzle particles (client UI and
rendering); the `MinEvent` action framework internals (see
[minevents.md](../content/minevents.md); the item side is covered here).
**Evidence:** `ItemValue`, `ItemStack`, `ItemClass`, `ItemAction`,
`ItemActionAttack`, `ItemActionRanged`, `ItemActionEat`, `ItemActionDynamic`,
`Inventory`, `Equipment` IL (dump locally with `tools/src/DumpMethod`,
git-ignored). Type census from `il/surface-v3.5.0/surface-types.md`; 38
concrete `ItemAction` leaves, see catalog. **Hub:** [`INDEX.md`](../INDEX.md).
**Method:** [`re-methodology.md`](../meta/re-methodology.md).
**Build:** V3.5.0 b16. The container, equipment, holding, save and wire
sections (§2 framing, §5, §6, the held-entity and transaction notes) were
re-read against b18. V3.4.0 changes `ItemValue.Read` (body, no layout) and the
`Equipment` cosmetic readers (unknown-id guard) and adds
`ItemStackGrid.IsSlotLocked`; the framework bodies below keep their b18 widths
unless a section says otherwise.

Items are a core server codepath: the authority owns every held item's runtime
state, decides damage and consumption, mutates the packed `ItemValue`, and
serializes it into save blobs and net packages. Clients predict and render; the
server is the source of truth.

---

## 1. The four core types

| Type | Base | Role |
|---|---|---|
| `ItemValue` | `Object` | The **packed item instance**: type id, quality, durability (`UseTimes`), `Meta`, installed mods/cosmetics, per-item stats, texture, seed |
| `ItemStack` | `Object` | An `ItemValue` plus an `int count` (one inventory cell) |
| `ItemClass` | `ItemData` | The **definition** loaded from `items.xml`: the `ItemAction[] Actions`, hold type, stack size, repair rules, tags, `MinEffectController Effects` |
| `ItemAction` | `XMLData.Item.ItemActionData` | Abstract **behavior**: what pressing primary/secondary does. `ItemClass.Actions` holds the concrete subclasses |

**`ItemClass` constants (IL):** `cMaxActionNames` = **5**, `cActionUpdateCount` =
**3**, gamestage-stat conversion `cGSStatScale` = **0.005** /
`cGSStatMax` = **163.835**. **`ItemActionAttack` hit-effect flags (IL):**
`cHitDefault` 1, `cHitElectricTrap` 2, `cHitHarvestParticles` 4, `cHitEffectOff`
8, `cHitToolBeltNotify` 1.

There is a name collision worth flagging up front: two distinct types are both
called `ItemActionData`.

- `XMLData.Item.ItemActionData` (86 fields): the **XML config model** an
  `ItemAction` derives from. It holds the parsed action parameters (`pBuff`,
  `pConsume`, `pCreateItem`, `pAutoFire`, ...) as `DataItem<T>` bindings. This is
  static per definition, shared by all items of a type.
- `ItemActionData` (top-level, 10 fields, base `Object`): the **runtime state**
  of one running action on one held item (`HasExecuted`, `attackDetails`,
  `invData`, `indexInEntityOfAction`). This is per-instance and mutable.

So an `ItemAction` **is** its own XML parameter bag, and it is **handed** a
runtime `ItemActionData` on every call. Keep the two apart when reading the IL.

**Name resolution:** `ItemClass.GetItemClass(name, caseInsensitive)` (IL=15)
looks up the static `nameToItem` (or `nameToItemCaseInsensitive`) dictionary;
`ItemClass.GetItem(name, ci)` (IL=13) wraps a hit into
`new ItemValue(class.Id, false)` and returns `ItemValue.None` for a miss
(the resolution behind `WorldBiomes.GetBlockValueForName`).
Tag scans are linear walks of the static `ItemClass.list`:
`GetItemWithTag(tags)` (IL=30) returns the first item whose
`HasAllTags(tags)` (null when none); `GetItemsWithTag(tags)` (IL=33)
collects every matching class into a new list.

**ItemClass leaves (V3.2.0 b9):** `CreateItemValue(name, quality,
caseInsensitive)` (IL=17) resolves the class and builds a fresh
`ItemValue(id, quality, quality, false, null, 1f)`, `ItemValue.None` on a
miss. `GetForId(id)` (IL=15) indexes the static `list` (null when out of
range or unbuilt). `CanCollect(iv)` is true in the base, but
`ItemClassTimeBomb` (IL=5) refuses while `iv.Meta != 0` (a lit bomb cannot be
picked up). `HasAllTags` resolves the tag source per subclass: `ItemTags`
(base), `Block.Tags` (`ItemClassBlock`), `ModifierTags` (`ItemClassModifier`).
`IsGun` (IL=8) / `IsDynamicMelee` (IL=8) test `Actions[0]` against
`ItemActionAttack` / `ItemActionDynamic` (so `IsGun` is true for melee too);
`IsLightSource` (IL=5) is a non-null `LightSource` DataItem. Pose corrections:
the held-item correction is `(90, 0, 0)` for block classes else zero, and the
dropped-item correction mirrors it (zero for blocks, `(-90, 0, 0)` otherwise).
`GetLocalizedItemName` is the `localizedName` field, with `ItemClassBlock`
delegating to `Block.GetLocalizedBlockName`.

**ItemValue classification:** `get_ItemClassOrMissing` (IL=9) is
`ItemClass ?? ItemClass.MissingItem`; `get_HasQuality` (IL=17) is
`ItemClass.HasQuality || value is ItemClassModifier`; `get_IsMod` (IL=12) is
`value is ItemClassModifier`; `get_IsShapeHelperBlock` (IL=12) is
`value is ItemClassBlock && block.SelectAlternates`.

**The block bridge (V3.2.0 b9):** `ItemClassBlock.GetBlock()` (IL=5) is
`Block.list[itemId]`; `GetBlockValueFromItemValue(iv)` (IL=15) is the
item->block conversion every held/placed block item goes through - with
`Block.SelectAlternates` it returns `GetAltBlockValue(iv.Meta)` (the item's
meta byte selects the alternate block variant, e.g. paint/frame variants),
otherwise `iv.ToBlockValue(false)`.

**No block item is authored.** `items.xml` in the installed build contains no
`ItemClassBlock` entry: a block item is constructed from `Block.list`, which is
why the bridge above can index it by item id. So a placeable block is not content
that `items.xml` can be searched for, and a name appearing in both files is not
the rule that links them - the id is.

**`ItemActionPlaceAsBlock.ExecuteAction` (IL=351)** is the placement action
(the place half of the bridge): release-only, rate-gated by `Delay` and
`Constants.cBuildIntervall`, with the same passive-177 `twitch_no_attack`
gate. It reads the local player's `HitInfo` (valid hit, non-zero
`lastBlockPos`, not an `E_` tag), refuses to place into a collider
(`GameUtils.IsColliderWithinBlock` for a non-editor air cell), derives
`blockToPlace = item.OnConvertToBlockValue(itemValue, this.blockToPlace)`,
gates on `hit.distanceSq <= Block.GetPlacementDistanceSq()` and
`Block.CanPlaceBlockAt` (false -> `blockCantPlaced` tooltip), then runs
`BlockPlacement.OnPlaceBlock` (placement/rotation/propTransform from the
`ItemBlockInventoryData`, or defaults) + `Block.OnBlockPlaceBefore`. The
**keystone path** (`IndexName == "lpblock"`) gates on
`WorldBase.CanPlaceLandProtectionBlockAt` (`keystone_placed` vs
`keystone_build_warning`); every other block gates on
`WorldBase.CanPlaceBlockAt(pos, playerData, false)`. On success:
`Block.PlaceBlock(world, result, entity)`, MinEvent **44** with the
ItemActionData/BlockValue/Position context, `QuestEventManager.BlockPlaced`,
`RightArmAnimationUse`, then `changeItemTo` swaps the held slot or the
`decInventoryLater` coroutine consumes one, and the `placeblock` sound fires
with `DropTimeDelay = 0.5`.

**Skill book (`ItemActionGainSkill`, V3.2.0 b9):** `ExecuteAction`
(IL=24) is the read latch - release + `Delay` gate, `RightArmAnimationUse =
true`, `bReadingStarted = true`. `OnHoldingUpdate` (IL=143) grants once the
read time passes the hold-type `RayCast` animation delay: for each
`SkillsToGain` entry (player holder) it resolves
`Progression.GetProgressionValue(name)` and bumps `Level += 1` when below
`ProgressionClass.MaxLevel` (else `ttSkillMaxLevel`), firing MinEvent **98**
with the `ProgressionValue` context, the `ttSkillLevelUp` tooltip, and
`bPlayerStatsChanged = true`; when any skill was granted it consumes one
(`DecHoldingItem(1)`) and plays `soundStart`. `ItemActionLearnRecipe`
shares the identical read-latch `ExecuteAction` (IL=24) with its own
recipe-grant path.

**Placement math and commit (V3.2.0 b9):** `BlockPlacement.OnPlaceBlock`
(IL=235) is the base position/rotation resolver the placement action drives:
a hit block that `CanBlocksReplaceOrGroundCover` snaps the face to Top; the
hit `blockFace` supplies the initial rotation (`face << 2`), then the
`HandleFace`-derived quaternion (AngleAxis around right/forward per face)
converts through `BlockShapeNew.ConvertRotationFree`; the placement cell is
the hit block plus the face offset (45-degree modes handled by the subclass
placements `BlockPlacementDoor`/`Plate`/`Spotlight`/`Torch`/
`TowardsPlacer(90/Inverted)`/`PineLeaves`). `Block.PlaceBlock(world,
result, entity)` (IL=67) is the commit: terrain shapes
`SetBlockRPC(ref, bv, Block.Density, entityId)`, non-terrain
`SetBlockRPC(ref, bv, MarchingCubes.DensityAir, entityId)`, terrain
decorations no-density, and the `keystoneBlock` name grants the local
player achievement stat 4. Subclass commits add per-block work
(`BlockCollector`, `BlockPlantGrowing`, `BlockSleepingBag`,
`BlockVendingMachine`, `BlockWorkstation`).

```mermaid
flowchart TB
  IV["ItemValue<br/>(packed instance)"] -->|type id indexes| IC["ItemClass<br/>(definition, ItemClass.list[type])"]
  IS["ItemStack<br/>(ItemValue + count)"] --> IV
  IC --> ACT["ItemAction[] Actions (up to 5 slots)"]
  ACT --> A0["Actions[0] primary (left)"]
  ACT --> A1["Actions[1] secondary (right)"]
  IC --> EFF["MinEffectController Effects<br/>(MinEvent firing)"]
  III["ItemInventoryData<br/>(held-item binding)"] --> IS
  III --> IC
  III --> AD["List&lt;ItemActionData&gt; actionData<br/>(one runtime state per action slot)"]
```

`ItemClass.list[type]` is the global definition table: an `ItemValue` carries only
the integer `type`, and every property lookup (`get_ItemClass`, `MaxUseTimes`,
`Actions`) resolves through that array. An `ItemValue` with no matching entry logs
`No ItemClass entry for type` and is treated as missing.

---

## 2. ItemValue packing and ItemStack

`ItemValue.Write(BinaryWriter)` is authoritative for byte order (per
[`re-methodology.md`](../meta/re-methodology.md) §4). It is a self-describing, mostly
sparse format: a leading marker, a flags byte that gates optional sections, then
recursive nested `ItemValue`s for installed mods.

| Order | Field | Width | Note |
|---|---|---|---|
| 1 | marker | `byte` | `0` = empty sentinel (`IsEmpty` writes just this and returns); otherwise `9` = current format version |
| 2 | flags | `byte` | bit0 = type is an item (`type >= Block.ItemsStartHere`); bit1 = a `Stats[]` array follows |
| 3 | type | `u16` | item/block id; when bit0 is set the id is sent **minus** `Block.ItemsStartHere`, so items and blocks share one id space |
| 4 | `UseTimes` | `f32` | durability consumed so far (see §7) |
| 5 | `Quality` | `u16` | item quality (0..6 tier plus fine grain) |
| 6 | `Meta` | `u16` | general per-item scratch (from an `int`; e.g. current magazine ammo for a gun) |
| 7 | Metadata count | `byte` | number of typed metadata entries |
| 7a | Metadata entries | `string` key + `TypedMetadataValue.Write` | only entries whose `GetValue()` is non-null are written |
| 8 | Stats count | `byte` | only if flags bit1; **per stat: `byte` `PassiveEffects` type, then `i16` value (`0` if boosted), then `i16` boosted value (`0` if not boosted)** (three fields per entry, not two) |
| 9 | Modifications count | `byte` | **skipped entirely if the ItemClass is an `ItemClassModifier`** (a mod cannot itself hold mods, which bounds recursion); note the CosmeticMods rows below are skipped by the same guard |
| 9a | Modifications | per slot: `bool` present + recursive `ItemValue.Write` | installed mods/parts, one nested `ItemValue` each |
| 10 | CosmeticMods count | `byte` | as above (also skipped for `ItemClassModifier`) |
| 10a | CosmeticMods | per slot: `bool` present + recursive `ItemValue.Write` | |
| 11 | `Flags` | `byte` | **V3.2.0:** bitfield replacing the plain `Activated` byte. bit0 = activated (on/off toggle: flashlight, etc.), bit1 = `WasCombined` (item was combined in the combine station). Exposed as `ItemValue.Activated`/`ItemValue.WasCombined` property pairs; same wire position and width as the V3.1.0 `Activated` byte, so the wire layout is unchanged |
| 12 | `SelectedAmmoTypeIndex` | `byte` | which ammo type is loaded |
| 13 | `Seed` | `u16` | procedural seed (zeroed when `type == 0`) |
| 14 | TextureFullArray present | `bool` | `!IsDefault`; if present, `TextureFullArray.Write` follows (painted textures) |

Id-space accessors: `ItemValue.GetItemOrBlockId()` (IL=12) returns `type`
below `Block.ItemsStartHere` (block space) and `type - Block.ItemsStartHere`
above (item space); `GetItemId()` (IL=5) unconditionally subtracts
`Block.ItemsStartHere` (the item-space id used by the wire encoding above).

After the body the write does save-id bookkeeping (`NameIdMapping.MarkIdUsed`)
so a save can remap ids on load; that produces no wire bytes. `Read` mirrors the
same order, opposite direction, and reconstructs the nested mods recursively.

**Load-time id assignment (the `ItemClass.assignIds*` pipeline):**
`assignIdsFromXml` (IL=29) logs `ItemIDs from XML` and assigns every
non-block item its XML-declared `Id`; `assignIdsLinear` (IL=14) logs
`ItemIDs linear`, builds a `MAX_ITEMS` used-flag array and hands the
unassigned list to `assignLeftOverItems` (IL=87), which first honors the
`fixedItemIds` map (fixed ids offset by `Block.ItemsStartHere`) and then
scans upward from `ItemsStartHere` for the first free id per remaining
item, logging `ItemClass assignLeftOverItems {0} of {1}`.
`createFullMappingForClients` (IL=31) builds a full `NameIdMapping` of
every item id->name and `SaveToArray()`s it into
`fullMappingDataForClients` - the blob behind `NetPackageIdMapping` that a
joining client receives to resolve item ids.

The **static** `ItemValue.Write(ItemValue, BinaryWriter)` overload handles a null
reference by emitting a single `0` byte, which is why a null and an empty
`ItemValue` are indistinguishable on the wire (both are the empty sentinel).

`ItemStack` wraps a value with a count and is the unit an inventory cell holds:

| Order | Field | Width | Note |
|---|---|---|---|
| 1 | count | `u16` | clamped to `65535` |
| 2 | itemValue | `ItemValue.Write` | gated on the **raw `count` field being non-zero** (`brfalse` on the field, not on the clamped u16 written above), so a zero-count stack writes no value and reads back `ItemValue.None` |

This packing is shared by the save path and the wire: `ItemStack` and `ItemValue`
appear inside `NetPackageHoldingItem`, `EntityCreationData`, the item grids
(§6), and the chunk/tile-entity blobs (see
[`protocol-packages.md`](../network/protocol-packages.md) and
[`tile-entities-power.md`](../gameplay/tile-entities-power.md)). The b18 diff
does not change this pair: `ItemStack.Write` (IL=20) and `ItemValue.Write`
(IL=311, version byte 9) have the same layout as b10. What changed is the
container around it, `ItemStackGrid` (§6), and the wire framing
(`NetPackagePlayerInventory` carries three serialized grids as blobs since
b18, not per-field arrays).

`ItemStack.FromString(s)` (IL=38) parses the `name=count` text form: an `=`
splits the item name (before) from an `int.TryParse` count (after, defaulting
to the empty stack's 0 on failure); without `=` the whole string is the name
with count **1**; the value resolves through `ItemClass.GetItem(name, false)`.

`ItemStack.ReadDelta(reader, last)` (IL=15) / `WriteDelta(writer, last)`
(IL=23) are the inventory-delta wire pair: the full `ItemValue` body is written
both ways and only the count is delta-coded as an `i16` relative to the previous
stack (`count = last.count + ReadInt16`; write sends `count - last.count` and
syncs `last.count` to the new count). `ItemValue.ReadOrNull(reader)` (IL=13)
reads the leading marker byte itself and returns null for the `0` empty
sentinel, otherwise `new ItemValue().ReadData(reader, marker)`.
The legacy readers are near-empty: `ItemValue.ReadOld` (IL=1) reads nothing,
and `ItemStack.ReadOld` (IL=10) is the no-op plus an `i16` count.

**Metadata store:** `Metadata` is a lazy `Dictionary<string, TypedMetadataValue>`.
`HasMetadata(key, typeTag)` (IL=25) tests presence (and the value's `TypeTag`
when one is given); the typed `TryGetMetadata` overloads (int / float / string,
IL=17 each) route through the object core (IL=36) which checks the tag and
returns `GetValue()`. `GetMetadata(key)` (IL=17) returns the value or null -
with the quirk that a **null dict** yields a boxed `false` instead of null.
`RemoveMetaData(name)` (IL=12) is `dict?.Remove(name) ?? false`.
`SetMetadata` (IL=86 core) lazy-creates the dict, updates an existing key via
`TypedMetadataValue.SetValue` (a type mismatch logs a warning with a stack
trace), and `TryCreate`s + `Add`s new keys (the typed overloads carry the tag
1/2/3 for float/int/string).

**Stacking predicates (V3.2.0 b9):** `ItemStack.CanStackWith(other,
allowPartialStack)` (IL=46) requires both stacks non-empty, same `type`, and
for block ids (`type < Block.ItemsStartHere`) an equal `TextureFullArray` -
unless the item is an `IsShapeHelperBlock` (shape helpers stack regardless of
paint). With `allowPartialStack` it answers `CanStackPartly(ref count)` (the
incoming stack can fill the remainder), else `CanStack(count)` (the whole
stack must fit). `ItemStack.CanMoveTo(locationType, slotNumber)` (IL=15)
defaults to true and delegates to `ItemClass.CanMoveToLocation` when the
stack's class resolves (the toolbelt gate behind `Inventory.AddItem`).
The stack-size checks behind `CanStackWith`: `CanStack(count)` (IL=19) is
`count + stack.count <= ItemClass.MaxCount` (empty values always stack);
`CanStackPartly(ref count)` (IL=24) clamps the incoming `count` down to the
room left in the slot (`FastMin(MaxCount - stack.count, count)`) and answers
whether any of it fits; `CanStackPartlyWith(other, ref count)` (IL=15) seeds
the ref from `other.count` and runs the partial path.
`ItemClass.get_MaxCount()` (IL=23) is the cap behind all of it: when
`MaxStackSizeModifier != 1` and the class stacks and has no quality tiers it
returns `FastMin(FastRoundToInt(Stacknumber * MaxStackSizeModifier), 30000)`;
otherwise the raw `Stacknumber` (the 30000 hard cap bounds even scaled stacks).
`ItemClass.CanStack()` (IL=6) is simply `Stacknumber > 1`;
`ItemClassQuest.CanStack()` (IL=2) hard-returns false (quest items never
stack).
`ItemClass.CanMoveToLocation(locationType, slotNumber)` (IL=41) is the
container gate: with `slotNumber >= 0` it first requires
`CanMoveToSlot(locationType, slotNumber)`, and when the class
`bRestrictedMove` is set the location must be one of the `restrictedTo`
`StackLocationTypes` list (a restricted class can only live in its listed
containers - toolbelt, backpack, or equipment); both conditions must hold.

`ItemStack.StackTransferCount(other)` (IL=21) is the partial-stack transfer
count: 0 when the types differ, else `Min(MaxCount - count, other.count)` (how
much of `other` fits into this slot). `ItemValue.EqualsForMerging(other)`
(IL=47) gates stack merging: null or a different `type` fail; with
`ItemAction.RepairType` `CombineOnly` (2) or `Both` (3) the two values must sit
at the same durability extreme, either both pristine (`UseTimes` sum 0) or both
fully used (`UseTimes == MaxUseTimes` on each), and then the `Stats` arrays must
be equal. `ItemValue.CalcModSlotCount()` (IL=29) rolls the mod-slot budget from
`Quality` as `FastMin(255, (int)EffectManager.GetValue(ModSlots, this,
FastMax(0, Quality - 1), ...))`.

`ItemValue.MergeBest(_iv)` (IL=132) merges a donor item into this one (the
repair/combine result). With `ItemAction.RepairType` `CombineOnly`/`Both` it
sums both remaining durabilities against the larger `MaxUseTimes`:
`UseTimes = FastMax(0, maxMax - (myRemaining + otherRemaining))`. Otherwise
(plain repair mode) it adopts the donor only when strictly better, same quality
with more remaining durability or a higher quality; adoption copies the donor's
`Quality`, `MaxDurabilityModifier`, and its own `UseTimes`. Both modes then run
`MergeBestStats(_iv)`, clone the donor's mods and cosmetics when present, and
resize `Modifications` to the recomputed `CalcModSlotCount()`.

`MergeBestStats(_iv)` (IL=109) merges the stat arrays: a null donor array is a
no-op; a missing own array copies the donor's wholesale; otherwise each donor
stat either upgrades the matching entry when it beats the local value (better
direction from `IsStatLowerBetter`) or is appended as a new entry.
`CloneModsTo(_iv)` (IL=34) / `CloneCosmeticModsTo(_iv)` (IL=34) copy the
`Modifications` / `CosmeticMods` arrays into `_iv`, cloning each non-null
entry (null slots stay null). `get_HasModSlots` (IL=6) is
`Modifications.Length > 0` (slot capacity, not occupancy); `HasMods` (IL=30)
and `HasCosmetics` (IL=30) scan for any non-null, non-empty entry.

The array helpers behind the clone paths are `ItemValueExtensions`:
`CloneItemValueArray(ItemValue[])` (IL=35) returns null for a null input,
otherwise a same-length array with each non-null element cloned through
`ItemValue.Clone()`; `ClearItemValueArray(ItemValue[])` (IL=20) is a no-op on
null and otherwise fills every slot with `ItemValue.None`. `ItemValue.Clone`
(IL=105) and `ItemValue.MergeBest` (IL=132) call the clone helper for the
`Modifications` / `CosmeticMods` arrays, and `PreferenceTracker.Clear` (IL=10)
uses the clear helper on its preference array. All three are server code: they
run when item stacks are cloned, merged, split, or cleared during inventory
operations.

**`createDefaultModItems(ic, random, modsToInstall, modInstallDescendingChance)`
(IL=187)** rolls the pre-installed mods: for each requested mod name (or tag
via `GetDesiredItemModWithAnyTags`) it rolls `RandomFloat <= chance` to install
- cosmetic mods into `CosmeticMods[0]`, regular mods into the next free
`Modifications` slot, **halving the chance after every regular install** (the
descending chance); remaining `Modifications` are filled with
`ItemValue.None`. When nothing cosmetic was installed and the class lacks
`noPreinstallCosmeticItemTags`, each cosmetic slot rolls
`GetCosmeticItemMod(itemTags, accumulated, random)` (or None).

**`Equipment.UnlockCosmeticItem(itemClass)` (IL=31)** is the cosmetic-unlock
path (the workstation craft-complete delivery calls it): it resolves the
item name through the static `CosmeticMappingStringID` dictionary and, when
the id is not already in `m_unlockedCosmetics`, appends it and fires the
`CosmeticUnlocked(name)` event - so scrapping a crafted item at a
workstation permanently unlocks its cosmetic variant for the player.

**`ItemClassModifier` selection primitives (V3.2.0 b9):**
`GetItemModWithAnyTags(tags, installedModTypes, random)` (IL=53) scans
`ItemClass.list` for `ItemClassModifier` entries that are **not** tagged
`installedModTypes` (`HasAnyTags` false), whose `InstallableTags` overlaps
`tags`, and whose `DisallowedTags` is disjoint from `tags`; the surviving ids
collect in the shared static `modIds` scratch list and one is picked uniformly
(`random.RandomRange(count)`); no match returns null. The scratch is cleared
after every call (main-thread use only).
`GetDesiredItemModWithAnyTags(tags, installed, desired, random)` (IL=67) adds
the pre-install bias: a non-empty `desiredModTypes` additionally requires the
mod to `HasAnyTags(desired)` (used by `createDefaultModItems` for tag-requested
mods); `GetCosmeticItemMod` is the cosmetic-pool twin.
`GetPropertyOverride(propertyName, itemName, out value)` (IL=50) resolves a
mod override from `PropertyOverrides : Dictionary<string, DynamicProperties>`
keyed by item name: the exact-name entry first, then the `"*"` wildcard entry
(the `Values` dict of each must contain the property) - the backend of
`ItemValue.GetPropertyOverride` above. `HasAllTags` / `HasAnyTags` (IL=5
each) are `ModifierTags` subset / overlap tests.

**Stat-value leaves:** `GetStatPercent(type, onlyBoosted)` (IL=12) starts at
**1** and, when stats exist, runs `StatModifyValue`. `StatModifyValue(effect,
ref value, onlyBoosted)` (IL=47) finds the matching stat entry (skipping
unboosted entries under `onlyBoosted`), computes
`multiplier = 1 + statValue * 0.005` (each stat point is 0.5 %) and multiplies
the reference in place. `IsStatLowerBetter(type)` (IL=9) is true for
`StaminaLoss` (112) and `TargetArmor` (163) - the two stats where a smaller
value is better. `HasAnyBoostedStats` (IL=26) is a scan for any `isBoosted`
entry. `HasStats` (IL=5) is `Stats != null`; `ClearStats` (IL=4) nulls the
array; `RemoveUnusedStats` (IL=77) drops zero-value entries (clearing the whole
array when none remain).

**`ModifyValue(entity, originalItemValue, passiveEffect, ref originalValue,
ref percValue, tags, useMods, useDurability)` (IL=304)** is the passive-effects
application engine (the damage/armor modifier chain). It returns early when
`originalItemValue` equals this value (double-application guard), then:

1. **Loaded-ammo effects:** for a ranged weapon, the class's
   `MagazineItemNames[SelectedAmmoTypeIndex]` ammo class runs
   `Effects.ModifyValue(entity, effect, ref orig, ref perc, 0, tags, 1)`.
2. **Item effects:** the shared `MinEventParams.CachedEventParam` gets
   `ItemValue = this` (+ the entity's context mirror) so item effects can read
   it; `ic.Effects.ModifyValue(entity, effect, ref orig, ref perc, Quality,
   tags, 1)` applies the class's `MinEffectController` with the item quality as
   the base scale.
3. **Durability decay (resistances only):** for `PhysicalDamageResist` (41),
   `ElementalDamageResist` (43) and `BuffResistance` (197), when
   `PercentUsesLeft < 0.5` the modified delta is scaled:
   `orig = saved + (modified - saved) * PercentUsesLeft * 2` - a worn-out item
   resists less.
4. **Stats:** `StatModifyValue(effect, ref orig, false)` when `Stats` present.
5. **Mods (useMods):** every cosmetic and regular slot holding an
   `ItemClassModifier` recurses with `(useMods = true, useDurability = false)`.

`GetModifiedValueData(list, sourceType, ...)` (IL=142) is the source-tracking
twin: same ammo/item/mod recursion but collects `ModifierValuesAndSources`
entries into the list for the tooltip/debug UI (no durability scaling or stat
step).

**`MinEffectController` (the per-class effect holder):** `ModifyValue(self,
effect, ref base, ref perc, level, tags, multiplier)` (IL=54) fast-paths on the
`PassivesIndex` hashset (no group touches an effect the class never uses), then
runs `MinEffectGroup.ModifyValue` over every group in order with the entity's
`MinEventContext` (or the shared `CachedEventParam` with `Self = null`).
`GetModifiedValueData` (IL=38) is the source-tracking twin, forwarding
`ParentType` / `ParentPointer` per group for tooltip attribution.
`FireEvent(eventType, eventParms)` (IL=25) stamps `eventParms.ParentType =
ParentType` and fans out to the groups; `HasEvents` (IL=23), `HasTrigger`
(IL=24), and `IsOwnerTiered` (IL=23) are per-group OR scans used by callers to
skip controllers with no matching work.

**`MinEffectGroup` (the per-group effect bucket):** `ModifyValue` (IL=41) gates
on `canRun` (IL=10: `Requirements == null || RequirementGroup.IsValid(params)`),
then runs each `PassiveEffect` in the group whose `Type` matches the requested
effect and whose `RequirementsMet(params)` holds - the effect-level gate is
evaluated per passive, not once per group. `FireEvent` (IL=44) dispatches the
matching triggered actions; `GetTriggeredEffects(eventType)` (IL=10) is a dict
lookup (empty array on miss) and `AddTriggeredEffect(action)` (IL=20) buckets
actions by their `EventType` into lazy lists; `HasEvents` (IL=6) is
`TriggeredEffects.Count > 0`, `HasTrigger` (IL=7) is a non-empty bucket for the
given type.

**`PassiveEffect` (the value-modifier leaf):** `ModifyValue` (IL=61) first
resolves the cvar-driven sources: each `CVarValues[i]` reads
`entity.Buffs.GetCustomVar(cvar)` into `Values[i]` (seeding the cvar at 0 when
absent), then `ModValue(Modifier, level, ...)` applies the modifier to the base
and percent values with the `stackEffectMultiplier`.
`RequirementsMet` (IL=17) is `hasMatchingTag(params.Tags) &&
(Requirements == null || Requirements.IsValid(params))`; `hasMatchingTag`
(IL=53) tests `Test_AllSet` (or `Test_AnySet` with `MatchAnyTags`), inverted by
`InvertTagCheck`, with the empty-tag edge cases. `ValueModifierTypes` is
`base_set 0, base_add 1, base_subtract 2, perc_set 3, perc_add 4,
perc_subtract 5`; `CreateEmptyPassiveEffect` (IL=14) defaults to
`perc_add` with a single value 1. `AddColoredInfoStrings(ref list, level)`
(IL=52) appends the display strings (one per level entry, or a single entry at
the given level).

### ItemValue metadata and property overrides

**Typed metadata (V3.2.0 b9):** `ItemValue.Metadata :
Dictionary<string, TypedMetadataValue>` is lazy-allocated on the first write.
`TypedMetadataValue` pairs a value with a `TypeTag` (`Float=1`, `Int=2`,
`String=3`). The typed setters box into `SetMetadata(key, value, typeTag)`
(IL=86): an existing key updates through `TypedMetadataValue.SetValue` - a tag
mismatch logs
`Can not update Metadata value '{0}' ... does not match existing TypeTag
({3}). From: {4}` (with a stack trace) and keeps the old value; a new key goes
through `TypedMetadataValue.TryCreate` (creation failure logs
`Can not set Metadata key '{0}' ...`). `SetMetadata(key, tmv)` (IL=55) is the
copy-from-typed-value variant. Reads: `GetMetadata(key)` (IL=17) is
`TryGetValue -> GetValue()` (null on a missing key, `(object)false` when the
whole dictionary is absent); `TryGetMetadata(key, out T)` (IL=17) unboxes with
the matching tag (0 / 0 / null defaults); the 3-arg typed form refuses a
`TypeTag` mismatch. `HasMetadata(key, tag)` / `RemoveMetaData(key)` complete
the surface.

**Mod property overrides:** `GetPropertyOverride(name, original)` (IL=88)
returns `original` when the item has no mods; otherwise the first
`ItemClassModifier` in `Modifications` (then `CosmeticMods`) whose
`GetPropertyOverride(name, itemName, out v)` succeeds wins, else `original` -
a modded item re-resolves a property (e.g. damage) without touching the base
`ItemClass`.

---

## 3. ItemClass and the Actions array

`ItemClass` is the immutable definition. The **ctor** (IL=181) allocates
`Actions = new ItemAction[5]` (null-filled) and seeds the defaults
(`Stacknumber = 500`, `StickyOffset = 0.15`, `StickyColliderUp = -1`,
`StickyColliderRadius/Length`, `HoldType`, `MaxUseTimes`). The fill happens
later in the `items.xml` loader, not in `Init` (see the loader below); each
`ItemAction` parses its own `p*` parameters via `ReadFrom`. Index conventions,
confirmed from `Inventory.GetHoldingPrimary` (`Actions[0]`) and
`GetHoldingSecondary` (`Actions[1]`):

| Slot | Role |
|---|---|
| `Actions[0]` | **primary** action (left mouse): swing, fire, eat, place |
| `Actions[1]` | **secondary** action (right mouse): aim/zoom, alt-fire, block |
| `Actions[2..4]` | additional slots (reload/utility); `StartHolding` initializes the first three |

The dispatch reads confirm the convention:
`Inventory.GetHoldingPrimary()` (IL=6) is `holdingItem.Actions[0]` and
`GetHoldingSecondary()` (IL=6) is `holdingItem.Actions[1]`.

**The `items.xml` loader (`ItemClassesFromXml.parseItem`, IL=772).** Each
`<item>` requires `name` (throws `Attribute 'name' missing on item`) and
collects its `<property>` elements into a `DynamicProperties`. The concrete
class comes from the `Class` attribute via `Type.GetType` +
`Activator.CreateInstance` (castclass `ItemClass`, throws `No item class
'...' found!`), defaulting to the base `ItemClass`; `Extends` must resolve to
an existing item (`Extends item {0} is not specified for item {1}`), and the
parsed properties are merged over the parent's via `DynamicProperties.CopyFrom`
with an exclude set. After `Effects = MinEffectController.ParseXml(...)`,
`GSStatsParseXml`, name / localized-name, `Stacknumber` (default **500**),
`Canhold` / `Candrop`, required `Material` and `Meshfile` (both throw on
missing or unknown), sticky collision fields, mesh / image-effect /
hold-type fields, and repair rules, the **Actions array is filled**: for each
`itemActionNames[i]` (`InitStatic` IL=24 builds the static list
`Action0`..`Action4`), if the item declares a matching class block, the
`Class` attribute resolves through
`ReflectionHelpers.GetTypeWithPrefix("ItemAction", className)` +
`Activator.CreateInstance` (throws `ItemAction class '...' could not be
instantiated`), then `item`, `ActionIndex = i`, `ReadFrom(props)`, an
optional `ExecutionRequirements` group (the `Action`-prefixed requirement
classes parsed up front), and `Actions[i]` is set. Only then does
`ItemClass.Init()` (the 1196-IL property application) run. The per-item
property-parse tail lives in the subclass `Init` overrides (below).

**The `mods.xml` loader (`ItemModificationsFromXml`).** Mods are full
`ItemClass` instances too: `ParseModifier(element)` (IL=63) builds an
`ItemClassModifier` with `Groups = {"Mods"}`, parses `installable_tags` /
`blocked_tags` / `modifier_tags` into `InstallableTags` / `DisallowedTags` /
`ModifierTags` and `type` into `ModifierTypes`, then hands off to the shared
`parseItem` pipeline (IL=725), which mirrors the items loader (name
required, `Extends` merge with the exclude set seeded by
`Block.PropCreativeMode`, `Effects`, Stacknumber default 500, `Material`
default **"Miron"**, mesh files `PreloadBundle`d when `CanHold`, `HoldType`
throws on unparseable, repair / `Degradation` / `EconomicValue` / `Preview`
fields, then the identical `Action0..Action4` Actions fill and `Init()`).

**Derived-value calc (all IL-verified):** `AutoCalcWeight(recipesByName)`
(IL=195) computes the item weight from its recipe ingredients recursively
(same-forge-category matching; the sum divided by `Recipe.count` when more
than one ingredient), writing `Block.Weight` / the item `Weight`.
`AutoCalcEcoVal(recipes, stack)` (IL=148) is the economic-value twin
(ingredient values times count over recipe count, cycle-guarded by the
`_recipeCalcStack`, -1 on a cycle), storing `EconomicValue`.
`CalculateTechType` (IL=50) maps the `T3Tag` / `T2Tag` / `T1Tag` / `T0Tag`
onto `ItemTechTypes` 4/3/2/1 (else 0). `SetCanDrop` (IL=4) is the drop
flag. The game-stage stats: `FindGSStat(list, quality, gameStage, rand)`
(IL=90) picks the nearest `GSStat` entry at or below the stage with the
`chance` roll, and `AddGSStats(iv, stage, rand)` (IL=100) rolls the
`min..max` range into `ItemValue.SetStat` per passive
(`InitStats` / `RemoveUnusedStats` frame it) - the item stat scaling
pipeline.
ItemClass leaves (all IL-verified): `SetId(id)` (IL=12) stores `pId` and,
when `Effects` is non-null, sets `Effects.ParentPointer = (object)id`
(boxed). `SetActivated(ref value, bool)` (IL=5) folds the bool into
`value.set_Activated(activated)` (Flags bit 0). `CheckKeys` (IL=1) and the
base `OnPlacedAsCatalyst` (IL=1) are no-ops; the `ItemClassHeldEntity`
override (IL=19) sets the `CVarLastHeldEntitySlot` cvar to -1, removes the
buff, and unsubscribes `handleMountEvent` from `MountEvent`.
`CleanupHoldingActions(data)` (IL=27) calls `action.Cleanup(data.actionData[i])`
for each non-null `Actions[0..2]`. `GetItemsAndBlocks` (IL=184) is the
creative-menu list builder: clamps `idStart` to 0 and `idEndExcl` to
`ItemClass.list.Length` when negative, turns a `#N` name filter into a raw
id, and per id resolves a block via `Block.list[id]` below `ItemsStartHere`
or an item via `GetForId`; entries with `CreativeMode` 4/5 are always
skipped, mode 2 requires `Platform.DeviceFlags.IsCurrent(56)`, the favorites
filter keeps only ids in `playerUI.entityPlayer.favoriteCreativeStacks`, the
`FilterItem[]` predicate array keeps the entry when any predicate returns
true, the name filter matches the localized or raw name case-insensitively,
and the list is `Sort`ed by sort order when requested.
Mod-specific extras: `CosmeticInstallChance` (default 1), a
`RequirementGroup[3]` array filled from `class="ActionN"` properties (index
from the trailing digit, `ParseRequirementGroup`), per-target
`<item_property_overrides name=...>` blocks accumulated into
`PropertyOverrides : Dictionary<string, DynamicProperties>` (the per-item
mod override table, §3 modifier primitives).

Beyond `Actions`, the fields that matter server-side:

| Field | Role |
|---|---|
| `bCanHold` / `HoldType` | whether and how the item can be held (`CanHold`/`SetCanHold`) |
| `Stacknumber` | max stack size (`CanStack`, `CreateItemStacks`) |
| `RepairAmount` / `RepairTime` / `RepairTools` / `RepairExpMultiplier` | repair rules |
| `ItemTags` (`FastTags`) | tag set queried by effects, buffs, and recipes |
| `Effects` (`MinEffectController`) | the item's MinEvent controller (§8) |
| `Properties` (`DynamicProperties`) | raw XML property bag for everything else |

`ItemClass` also owns the holding dispatch that the entity calls each time it
draws or uses the item: `StartHolding`, `OnHoldingUpdate`, `StopHolding`,
`ExecuteAction`, `CanExecuteAction`, `IsActionRunning`. These fan out over the
`Actions` array, calling the matching method on each concrete `ItemAction` with
that slot's runtime `ItemActionData` (pulled from
`ItemInventoryData.actionData[slot]`).

**`ItemAction` base gates (V3.2.0 b9):** `CanRepair(item)` (IL=37) returns a
status code: **0** when `ItemMaxDegrationAmount == 0` (no degradation in this
game) or the item has no `DurabilityModifier` metadata; **1** when
`DurabilityModifier - ItemMaxDegrationAmount < ItemMaxDegrationAmount`; **2**
when `(DurabilityModifier - ItemMaxDegrationAmount) * MaxUseTimes <
MaxUseTimes - UseTimes`; else **0**. `CanCancel(data)` (IL=2) is false in the
base; `IsEndDelayed()` is false, `ItemActionEat` overriding to true (eating
holds the action until consumption completes). `IsAimingGunPossible(data)` is
true in the base and `ItemActionRanged` (IL=4) restricts it to
`NotReloading(data)` (no aiming while reloading).

**`ItemClass` subclass `Init` overrides (V3.2.0 b9)** run after the base
1196-IL `Init` and parse the subclass's tail properties:

- `ItemClassBlock` (IL=56) mirrors the linked `Block` definition onto the
  item: `DescriptionKey`, `MadeOfMaterial` (= `block.blockMaterial`),
  `CustomIcon` (when set), `NoScrapping`, `CustomIconTint`, `SortOrder`,
  `CreativeMode`, `TraderStageTemplate`, `SoundPickup`, `SoundPlace`,
  `IsLimited`.
- `ItemClassArmor` (IL=61) parses `ArmorGroup` (comma-split), `EquipSlot`
  (parsed as `EquipmentSlots`), `IsCosmetic`, `KeepOnDeath`, `AllowUnEquip`,
  `AutoEquip`, `ReplaceByTag`.
- The `SDCS` **property class** (`ItemClass::Init`, IL=1196) is parsed on every
  peer into `ItemClass::SDCSData` (`SDCSUtils/SlotData`): `Prefab`,
  `TransformName`, `Excludes`, `HairMaskType`, `FacialHairMaskType`. It carries no
  server behaviour - it is the skinned-armor authoring contract, reversed in
  [sdcs-character-gear.md](../content/sdcs-character-gear.md) §3.1.
- `ItemClassTimeBomb` (IL=62) builds `explosion = new ExplosionData(
  Properties, Effects)` and reads `ExplodeOnHit`, `FuseStartOnDrop`,
  `FusePrimeOnActivate`, `ActivationTransformToHide` (split on ';'),
  `ActivationEmissive`, and `FuseTime` (default 2) converted to
  `explodeAfterTicks = FuseTime * 20` - the 20-TPS tick conversion.

**`ItemClassTimeBomb.OnDroppedUpdate(data)` (IL=190) is the dropped-bomb
fuse machine** (driven from `EntityItem.OnUpdateEntity` -> `ItemClass.OnDroppedUpdate`):
a remote client marks a ticking bomb by `Meta = 65535 -> -1`; the server
tracks `pos = entity.PhysicsMasterGetFinalPosition()` (the physics-master
position). With `ExplodeOnHit`, when `!mustPrime || Meta > 0` and the item
is `isCollided` or in water, it fires MinEvent **97** on the item (Self =
the owner `EntityAlive`, IsLocal, Position, ItemValue) and sets `Meta = 1` -
the fuse arms on landing. The fuse length loads when
`FuseStartOnDrop && Meta == 0` (or `mustPrime && Meta <= -1`): it pulls the
`PinPulled` animator bool, activates the `OnActivateItemGameObjectReference`
+ `ActivationTransformToHide` transforms, and sets `Meta = explodeAfterTicks`.
Each server tick then decrements `Meta` (playing `SoundTick` on the
`tickSoundDelay` cadence from `ItemClass.SoundTickDelay`) and, at `Meta == 0`,
`SetDead()` + `gameManager.ExplosionServer(pos, worldToBlockPos(pos),
identity, explosion, belongsEntityId, 0, false, itemValue.Clone())` - the
detonation itself. The held-side priming is
`ItemClassTimeBomb.OnHoldingItemActivated` (IL=72): with `Meta == 0` it
cancels the `WeaponPreFireCancel` avatar event, activates the model's
activation transforms, sets `RightArmAnimationUse`, and primes
`Meta = explodeAfterTicks` (or **-1** when `FusePrimeOnActivate`, matching
the fuse-init branch above), then `data.Changed()`, plays the model audio,
and `SimpleRPC(holderId, 0, false, false)` when the holder is not remote.
- `ItemClassWaterContainer` (IL=32) derives `MaxMass =
  Clamp(WaterCapacity * 19500, 0, 65535)` and clamps `initialFillRatio` to
  [0, 1].
- `ItemClassHeldEntity` (IL=99) parses the stress/behaviour set
  (`FreakoutTime`, `StressMaxLevel`, `SneakModifier`, `RunModifier`,
  `DecayModifier`, `FullStressDropStress`, `PickupPlayerBuff`,
  `PickedUpEntityName`, `PickedUpAltEntityName`, pickup/drop/stress sound
  names, `DropEntityBuff`, `FullStressEvent`).
- `ItemClassWildChicken` (IL=21) parses `ZombieHordeGS`, `AngryChickenGS`,
  `MurderChickensGS` game-stage numbers.

---

## 4. The ItemAction contract

`ItemAction` (abstract) is the behavior interface every held-item action
implements. The contract the server drives:

| Member | Role |
|---|---|
| `ReadFrom` | parse the action's XML `p*` parameters at load |
| `StartHolding(ItemActionData)` | item just drawn: init the runtime state |
| `OnHoldingUpdate(ItemActionData)` | per-frame while held (base is a no-op; ranged/eat override to advance charge, auto-fire, reload) |
| `StopHolding` / `Cleanup` | item holstered: tear down the runtime state |
| `CanExecute` / `CanInteract` | gate before an action runs |
| `ExecuteAction(actionIdx, invData, bReleased, playerActions)` | on `ItemClass`, the entry point; dispatches to `Actions[actionIdx].ExecuteAction` |
| `ExecuteInstantAction` | one-shot variant (eat/use) |
| `IsActionRunning(ItemActionData)` | is this action mid-execution (used to serialize primary vs secondary) |

`ItemActionAttack` damage modifiers (all in §4's attack family):
`difficultyModifier(strength, attacker, target)` (IL=44) returns the strength
unchanged when either side is null or both share the same
`IsClientControlled` state, else scales `RoundToInt(strength *
IncomingDamageModifier)` for server-side attackers and `*
EntityIncomingDamageModifier` for client-side ones.
`DegradationModifier(strength, condition)` (IL=14) is
`Lerp(strength * 0.5, 1, condition < 0.5 ? condition + 0.5 : 1)`.
`calculateHarvestToolDamageBonus(toolBonuses, harvestItems)` (IL=43) returns
the matching `Bonuses.Damage` for the harvest drop list's `toolCategory`, or 1
when no category matches.
`EntityPlayer.GetBlockDamageScale(isTerrain)` (IL=6) is the global damage
pick: `isTerrain ? ItemActionAttack.TerrainDamagePercent :
ItemActionAttack.BlockDamagePercent`.
| `HandleDegradation` / `HandleItemBreak` | durability (§7) |
| `getBuffActions` / `ExecuteBuffActions` | apply buffs to a target (§8) |
| `ItemActionEffects` | fire visual/audio effects and MinEvents (base no-op; mostly client) |

`ItemClass.ExecuteAction` shows the primary/secondary interlock. It fetches
`curAction = Actions[actionIdx]`. For a `ItemActionDynamicMelee` it additionally
checks whether the **other** slot's action is already running
(`Actions[1-actionIdx].IsActionRunning(...)`) and refuses to start if the entity
is mid-swing on the opposite button, so left and right melee cannot execute at
once. `bReleased` distinguishes a press (`false`) from a release (`true`), which
is how charge-up and auto-fire actions know when the button went down versus up.

### 4.1 Category tree

The 38 concrete `ItemAction` leaves group into a handful of families. The 20
`ItemActionEntry*` leaves are **radial/context-menu commands** (Craft, Repair,
Scrap, Sell, Wear, ...), not held-item use actions, which accounts for roughly
half the leaf count.

```mermaid
flowchart TB
  XA["XMLData.Item.ItemActionData<br/>(XML params: pBuff, pConsume, pAutoFire ...)"] --> IA["ItemAction (abstract)"]
  IA --> ATK["ItemActionAttack (abstract melee/ranged base)"]
  ATK --> RNG["ItemActionRanged (guns)"]
  RNG --> LAU["ItemActionLauncher / ItemActionCatapult"]
  ATK --> SPN["ItemActionSpawnEntity / SpawnTurret / SpawnVehicle"]
  ATK --> RPL["ItemActionReplaceBlock / TextureBlock"]
  IA --> DYN["ItemActionDynamic / ItemActionDynamicMelee (new melee)"]
  IA --> EAT["ItemActionEat (consumables)"]
  IA --> BLD["ItemActionPlaceAsBlock / TerrainTool / ExchangeBlock / MakeFertile"]
  IA --> THR["ItemActionThrownWeapon / Projectile / ThrowAway"]
  IA --> LIQ["ItemActionCollectWater / BailLiquid / DumpWater"]
  IA --> PWR["ItemActionConnectPower / DisconnectPower"]
  IA --> UTL["ItemActionZoom / Activate / OpenBundle / LearnRecipe / GainSkill / Quest / Repair / UseOther"]
  IA --> ENT["ItemActionEntry* x20 (radial menu commands)"]
```

Each family has a matching runtime-state class in the top-level `ItemActionData`
hierarchy, so the mutable per-shot state grows with the behavior. The
instantiation is uniform: `ItemAction.CreateModifierData(invData, index)`
(IL=4) is `new ItemActionData(invData, index)`, and every subclass override
(ILEat, Ranged, Catapult, DynamicMelee, Repair, OpenBundle, ...) is the same
4-IL pattern returning its own `MyInventoryData` / `ItemActionData*` type -
the per-action runtime-data factory:

```text
ItemActionData
  -> ItemActionAttackData
       -> ItemActionDataRanged
            -> ItemActionDataLauncher
                 -> ItemActionDataCatapult
       -> ItemActionDataSpawnEntity / SpawnTurret / SpawnVehicle
  -> ItemActionDataZoom
  -> MyInventoryData        (ItemActionEat)
```

**Slot action lookups:** `Inventory.GetItemActionInSlot(slotIdx, actionIdx)`
(IL=32) returns `holdingItem.Actions[actionIdx]` for the held slot, else
`slots[slotIdx].item.Actions[actionIdx]` (null for an empty slot).
`GetItemActionDataInSlot(slotIdx, actionIdx)` (IL=18) is the same split over
the runtime `actionData` list (the held path reads
`holdingItemData.actionData[actionIdx]`).

### 4.2 Representative actions

| Category | Class | Server-authoritative work |
|---|---|---|
| Melee | `ItemActionAttack` / `ItemActionDynamic` | `Hit` raycasts, resolves an entity or block, applies `GetDamageEntity` / `GetDamageBlock` (guarded by an `IsServer` check), rolls dismember/crit, degrades the tool |
| Ranged | `ItemActionRanged` (`: ItemActionAttack`) | `fireShot`, `ConsumeAmmo` (decrements `ItemValue.Meta` = rounds in magazine), `CompleteReload`/`loadNewAmmunition`, jam handling, damage |
| Consume | `ItemActionEat` | `consume`: reduces `UseTimes` via `EffectManager`, sets stealth smell, creates a refund item (`CreateItem`, e.g. empty jar), fires quest events, applies buffs |
| Dynamic | `ItemActionDynamicMelee` | the newer melee model: `GrazeCast` for near-misses, `hitTarget`, `harvestOnCompletion`, per-swing crit chance |

**`ItemActionRanged` rate of fire (V3.3.0 re-read).** `OnHoldingUpdate` (IL=146)
sets the shot delay from passive **17**: it evaluates
`EffectManager.GetValue(RoundsPerMinute = 17, itemValue, 60 / OriginalDelay,
holder, null, FastTags default, ...)` and stores `Delay = 60 / value`. The value's
default is therefore the item's rounds per minute, `OriginalDelay` comes from the
action's own `Delay` property (`OnModificationsChanged` IL=334 parses
`Properties.Delay`), and a perk's `RoundsPerMinute perc_add` rows change the rate
before the division. The consequence for a port: the time between two shots is
`60 / rounds-per-minute` seconds, not a constant, and an item that states no
`RoundsPerMinute` starts from `60 / Delay`.

**`ItemActionDynamicMelee` attack rate (V3.3.0 re-read).** A swing is gated like
a shot, on passive **18**. `canStartAttack` (IL=198) returns false while the
action is `Attacking`; otherwise it builds the tag set from `primary` (or
`secondary` when the action index is not 0) OR'd with the item's own
`ItemTags`, evaluates `EffectManager.GetValue(AttacksPerMinute = 18, itemValue,
60, holder, null, tags, ...)`, clamps a zero rate to `0.0001`, and computes
`attackTime = 60 / rate`. The swing is refused while `Time.time - lastUseTime <
attackTime + 0.1`, so the gap between two swings is `60 / attacks-per-minute`
plus a fixed tenth of a second. The item's `AttacksPerMinute base_set` states
the rate (the stone shovel states 50, which is 1.3 s per swing, and the iron
shovel inherits it through `Extends`), and a perk's `perc_add` rows matching the
item's tags raise it (`perkFlurryOfPerception` adds up to 25 percent).
`OnHoldingUpdate` (IL=144) computes the same window while `Attacking`, stores it
on the action data's `attackTime`, and calls `SetAttackFinished` once
`Time.time - lastUseTime > attackTime + 0.1`.

**`ItemActionRanged` damage falloff (V3.4.0 read).** `GetExecuteActionTarget`
(IL=215) computes a per-shot `damageFalloffPercent` from passive **10**. The
enum's field order puts `DamageFalloffRange` at index 10 (after `MagazineSize`),
and the item info's `lblAttributeFalloffRange` line in `GetItemValueActionInfo`
reads the same index, which is what identifies it:

- `distance` is `sqrt(hit.distanceSq)` of the resolved hit;
- `range` is `EffectManager.GetValue(DamageFalloffRange = 10, itemValue, ...)`,
  in the metres `MaxRange` uses;
- `damageFalloffPercent` starts at **1** and is set only when
  `hit.distanceSq > range * range`, to
  `1 - (distanceSq - range²) / (maxRange² - range²)`, where `maxRange` is the
  raycast distance the same method hands `Voxel.Raycast` (the gun's `MaxRange`).

So a hit inside `range` takes full damage and the damage falls **linearly** to
zero at `maxRange`, which is also where the ray stops. Both values live on
`ItemActionDataRanged` (`distance`, `damageFalloffPercent`); **the multiplication
itself is not decoded**: the field is written there and read by no dumped method,
so the formula is verified and the application site is not.

Data shape: the pistol (`gunHandgunT1Pistol`) states `MaxRange base_set 50` and
`DamageFalloffRange base_set 17`, plus a `perc_add -.2,.2` spread across tiers 1
to 6, so the full-damage range is 17 m pulled down or up by 20 percent. Modifiers
carry their own rows: `modGunBarrelExtender` adds `.2` to both
`DamageFalloffRange` and `MaxRange`, and other barrel-side mods take them down
(`-.2`, `-.15`), which is how a mod moves the full-damage range. `ui_display.xml`
shows the stat under `statDamageFalloffRange` for the gun perks.

**`ItemActionRanged` reload is animation-driven (V3.3.0 re-read).** No item
field states a reload time. `requestReload` (IL=12) only sets
`isReloadRequested`; the work runs in a Unity Animator state.
`AnimatorRangedReloadState` is a `StateMachineBehaviour` on the weapon's reload
state. `OnStateEnter` (IL=298) takes the held item's action slot 0 as
`ItemActionDataRanged`, stops the idle sound, drops a zoom action when the
player was aiming, plays `SoundReload` when the reload clip carries no
animation events, evaluates passive **9** (`MagazineSize`) over
`BulletsPerMagazine` to size the round count, sets `isReloading = true` and
fires `MinEventTypes.onReloadStart` (58). `OnStateUpdate` (IL=47) fires
`onReloadUpdate` (59) each tick and replays the state on a cancel. `OnStateExit`
(IL=104) resets `Animator.speed` to 1, then clears `isReloading` and
`isWeaponReloading`, fires `onReloadStop` (60), `EntityAlive.OnReloadEnd` and
`Inventory.CallOnToolbeltChangedInternal`. `ItemActionRanged.CompleteReload`
has exactly one call site (Xref=1), that state exit, and it is skipped when the
reload was cancelled. So the server-side reload lasts exactly as long as the
reload animation state, and its length lives in the animator controller asset,
not in the assembly. `AnimatorWeaponRangedReloadState` is the weapon-layer
sibling: it only tracks the `isWeaponReloading` / `isWeaponReloadCancelled`
flags and cancels the state when a reload is cancelled.

**`ReloadSpeedMultiplier` (passive 102) scales that animation (V3.3.0
re-read).** `EntityAlive.OnReloadStart` (IL=11) forwards to
`avatarController.StartAnimationReloading()`, and both controllers evaluate the
passive there: `LegacyAvatarController.StartAnimationReloading` (IL=47) and
`AvatarMultiBodyController.StartAnimationReloading` (IL=59) call
`EffectManager.GetValue(ReloadSpeedMultiplier = 102, holdingItemItemValue, 1,
entity, null, FastTags default, ...)`, set the `Reload` animator bool and write
the result to the animator's `reloadSpeed` float parameter (net-synced). The
base is 1, so a perk's `perc_add` rows make the reload clip play faster. The
inference that the controller reads `reloadSpeed` as the state's speed
multiplier is not decoded: the binding is serialized in the animator controller
asset, not in the assembly, and no clip length or reload duration is stated in
`items.xml` or `progression.xml`. `AnimatorSpeedSetter` is unrelated: it sets a
constant `Animator.speed` per state from its serialized `animatorSpeed` field.

**`ItemActionRanged.fireShot` (IL=482) re-pin:** look ray + direction offset ->
`Voxel.Raycast` -> clone `voxelRayHitInfo`; entity hits via
`ItemActionAttack.FindHitEntityNoTagCheck` (drone ally skip); block hits via
`GetBlockHit`; damage scaled by `EffectManager.GetValue` passive effects; server
path applies entity/block damage (same authority model as melee `Hit`).

**`ItemActionRanged` leaf helpers (all IL-verified):**
`TryExecuteAction(data)` (IL=562) is the fire-trigger state machine: it
drives the burst window (`burstShotStarted` / `burstShotFinished`), the
`twitch_no_attack` and `ttCannotUseAtThisTime` gates, the auto-fire loop
(`ConsumeAmmo` + `fireShot(idx, data, ref ...)` per shot) with
`requestReload` on an empty magazine, and the burst-complete reload /
release path. `triggerReleased(data, idx)` (IL=33) marks `bPressed` false /
`bReleased` true, ships `ItemActionEffectsServer(entityId, slotIdx, idx, 0,
zero, zero, 0)` and resets `state`.
`GetIdealRangeForAI(data)` (IL=23) is
`EffectManager.GetValue(11, itemValue, Range, holder, ...)` (the AI
engagement distance); `getDamageBlock(data)` (IL=12) /
`getDamageEntity(data)` (IL=11) delegate to
`ItemActionAttack.GetDamageBlock/Entity` with the action index.
`GetReloadFlags(data)` (IL=147) is the reload-status bitmask: bit 1 reload
in progress, bit 2 local inventory-cancel, bit 3 jam, bit 4 no ammo in
inventory/bag and not `HasInfiniteAmmo`, bit 5 magazine empty (`Meta == 0`),
bit 6 magazine non-empty, bit 7 magazine full (`Meta == BulletsPerMagazine`);
bit 0 is cleared at the end.
`CycleAmmoType(data, excludeNonUnderwaterAmmoTypes)` (IL=85) walks the
magazine list backward from `SelectedAmmoTypeIndex` to the first type with
bag + inventory ammo (skipping non-underwater types when asked) and calls
`SwapSelectedAmmo` (IL=41, same-index reload shortcut or the item-id
`SwapAmmoType`); `SwapAmmoType(entity, ammoItemId)` (IL=149) cancels the
reload, `removeCurrentlyLoadedAmmunition`s the chamber
(IL=137: returns the `Meta` rounds to the bag / inventory or
`ItemDropServer`s them with the `itemdropped` sound, zeroes `Meta`), cycles
forward to the next type with ammo (`SetAmmoType` IL=55 for an explicit
index), reloads, and re-holsters.
`NotReloadCancelled(data)` (IL=10) is `!isReloadCancelled &&
!isWeaponReloadCancelled`; `ResetBurstShot(data)` (IL=10) clears the burst
flags and count; `ResetOldAccuracy()` (IL=3) restores `_oldAccuracy = 1`;
`setSelectedAmmoById(ammoItemId, gun)` (IL=28) writes the gun's
`SelectedAmmoTypeIndex` for the matching magazine entry; `get_aiBurstDelay`
/ `get_aiBurstShot` (IL=3 each) expose the AI burst ranges.
`OnModificationsChanged` (IL=334) re-parses the action's `DynamicProperties`
(`Delay`, `Sound_start`, `Sound_loop`, ...) through
`ItemValue.GetPropertyOverride` on every mod attach/detach - the
mod-override stat rebuild behind modded weapon behavior.

**`ItemActionTextureBlock` painting internals (all IL-verified):**
`getHitBlockFace(data, out blockPos, out bv, out face, out hitInfo)`
(IL=222) resolves the paint target from the action ray (block / terrain hit
required), follows multi-block children to the parent, requires
`MeshIndex == 0`, derives the face via
`GameUtils.GetBlockFaceFromHitInfo` (`BlockShapeNew` only), and returns the
current paint id: the auto-channel path uses
`BlockShapeNew.GetVisualMeshChannelFromHitInfo` (exclusive channel), else
the first included channel's `GetBlockFaceTexture`.
`paintBlock(world, cc, entityId, actionData, pos, face, bv, lpRelative,
channelMask)` (IL=88) gates through `getParentBlock` (IL=28, child ->
parent) + `checkBlockCanBePainted` (IL=23: non-air, `BlockShapeNew` with
`MeshIndex == 0`, plus `CanPlaceBlockAt`) + the active `BlockToolSelection`
bounds, then paints the single face or all six
(`paintFace` IL=48 per included channel: `decreaseAmmo` -> fail, else
`GameManager.SetBlockTextureServer(BlockValueRef(pos), face, idx, entityId,
channel)`). `decreaseAmmo` (IL=76) is free for `InfiniteAmmo` / creative
(GameStats 1 in {2, 8}), else `DecItem`s the `BlockTextureData.PaintCost`
from the bag / inventory of the magazine item.
`floodFill(world, cc, entityId, actionData, lpRelative, sourcePaint,
hitPosition, hitFaceNormal, dir1, dir2, channel)` (IL=207) is the BFS paint
fill: a stack of face-grid offsets, each probed by a `Voxel.Raycast` back
into the face; matching-face hits with the source paint get `paintBlock`'d
and fan out to the 4 neighbors (visited sets prevent loops, temp collections
cleared at the end).
`CopyTextureFromWorld(data)` (IL=91) / `CopyBlockFromWorld(data)` (IL=81)
are the eyedropper flows (local player only): the first reads the hit
face's paint id into `data.idx` + the gun's `Meta` (`ui_denied` +
`ttPaintTextureIsLocked` when the paint is locked), the second converts the
hit block to an `ItemStack(BlockValue.ToItemValue() + TextureFullArray, 99)`
and `AddItem`s it.
`SetupRadial(xuiRadialWindow, epl)` (IL=149) builds the paint-mode radial
(bucket / brush / roller / flood fill / spray gun / all-sides entries, each
marked when `paintMode` matches); `handleRadialCommand(sender, commandIndex,
context)` (IL=182) dispatches the mode switch across both `ActionData` slots
with the `bReplacePaintNextTime` latch; `getCurrentPaintIdx` (IL=16) is
`cc.GetBlockFaceTexture` with the `FindPaintIdForBlockFace` fallback;
`ProjectVectorOnPlane(normal, vector)` (IL=8) is
`vector - dot(vector, normal) * normal`.

**`ItemActionAttack` leaves (all IL-verified):** `StaminaModifier(stamina)`
(IL=2) returns the value unchanged (base); `get_Hitmask()` (IL=3) reads
`hitmaskOverride`; `ShowAmmoInUI()` (IL=5) is `BulletsPerMagazine > 0`.
`GetItemValueActionInfo(infoList, itemValue, xui, actionIndex)` (IL=77)
builds the tooltip damage strings (`lblEntDmg` = `GetDamageEntity` scaled by
the ranged / melee damage percent via the `MeleeTag` check, `lblBlkDmg` =
`GetDamageBlock` times `BlockDamagePercent`, then `BuffActionStrings`);
`getOverlayData(actionData, out perc, out text)` (IL=51) is the damage
overlay (`(damageMax - block.damage) / damageMax`, `{remaining}/{max}`
text). `HasRadial()` (IL=11) is non-empty magazine names;
`radialValidTest(sender, context)` (IL=34) accepts the radial entry only
while holding the same gun with no action running; `showGunFire()` (IL=1)
is the base particle no-op.

**`ItemActionMelee` (classic melee, `: ItemActionAttack`):**
`ExecuteAction` (IL=116) is release-gated: a released click sets
`bFirstHitInARow = true` and returns; a held tick passes the `Delay` gate
(`Time.time - lastUseTime < Delay` drops it). With the tool broken
(`MaxUseTimes > 0 && UseTimes >= MaxUseTimes`) it plays the jam sound
(`HandleJamSound`) and returns. Otherwise it sets
`RightArmAnimationAttack = true`, runs `checkHarvesting` into `bHarvesting`
(which drives `HarvestingAnimation`), plays `soundStart` via `PlayOneShot`,
sets `bAttackStarted = true`, and picks the swing ray-cast delay from
`AnimationDelayData.AnimationDelay[item.HoldType]` (`RayCastMoving` when
`speedForward > 0.009`, else `RayCast`).
`GetExecuteActionTarget` (IL=152) builds the swing ray from `GetMeleeRay()`:
while `IsBreakingBlocks` with the ray aimed down it is flattened to
horizontal and its origin lowered by `(0, -0.7, 0)`; with an attack target it
is re-aimed at `GetAttackTargetHitPosition() - origin`; either way the origin
then steps back `0.15 * direction`. Range is `FastMax(Range, BlockRange) +
0.15`. The scan temporarily sets model layer 2 and raycasts
`Voxel.Raycast(world, ray, range, mask, 128, radius)`: mask `1073807360` for
an `EntityEnemy` that `IsBreakingBlocks` (dig-through), `-538767389`
otherwise, and a fallback pass with `-538488845` when the first pass found no
`EntityAlive`; each uses `SphereRadius`.
`GetCrosshairType` (IL=9) is crosshair **4** when `isShowOverlay`, else **1**.

**Melee reach: `DynamicMelee` reads the `MaxRange` passive, `Melee` does not
(IL-verified).** `ItemActionDynamic.GetExecuteActionTarget` (IL=254) computes
the swing's two distances on every attack. `Range` is
`EffectManager.GetValue(PassiveEffects.MaxRange, itemValue, RangeDefault,
holder, null, actionTags | itemTags)` (`ldc.i4.s 11`, the `MaxRange` enum
value), and `BlockRange` is `GetValue(PassiveEffects.BlockRange, itemValue,
Range, ...)` (`ldc.i4.s 12`, so an unstated `BlockRange` stays at `Range`).
The scan length is `FastMax(Range, BlockRange) + 0.15`, and
`ItemActionDynamicMelee.hitTarget` drops an entity hit when `distanceSq >
Range * Range`, so `Range` is the entity reach and `BlockRange` only lengthens
the block scan. `RangeDefault` is the action's own `Range` property, whose
default is **2**: `ItemActionDynamic.ReadFrom` (IL=495) executes `ldc.r4 2` /
`stfld RangeDefault` and then `DynamicProperties.ParseFloat("Range",
RangeDefault)`. A `passive_effect name="MaxRange" operation="base_set"` is
therefore applied over the action's `Range`, and when an item states both,
`MaxRange` wins. `ItemActionMelee` (class `Melee`, the entity hand items)
reads the plain `ItemAction.Range` field, set by `ItemActionAttack.ReadFrom`
from the same `Range` property, and never calls `EffectManager.GetValue` for
it, so a `MaxRange` passive on a hand item does not change its swing.

Measured in the installed `items.xml` (V3.3.0 b18): **34** `DynamicMelee` items
state only `MaxRange` (baseball bat and the other clubs 2.4 m, hunting knife
2.0 m, fireaxe and shovel 2.6 m, iron pickaxe 2.4 m, sledgehammers 2.6 m,
knuckles 2.0 m, claw hammer 2.2 m, the player's fists 2.0 m); the **3** spears
state only `Action0.Range` 2.6 m, while their `Action1` power attack states
3.6 m, which the primary swing does not read; and **13** `Melee` hand items
state both a 1.65 to 1.75 m `Range` and a 10 to 100 m `MaxRange` that belongs
to their `Vomit` secondary action, and their melee reach stays at the action's
number. The block scan uses `BlockRange` (3.0 to 3.5 m on the player weapons),
which is why a swing can break a block further out than it can hit a body.

**`ItemActionCancel.ExecuteAction` (IL=26):** on release only, cancels the
action one slot earlier: `item.Actions[indexInEntityOfAction - 1].
CancelAction(actionData[indexInEntityOfAction - 1])` when that slot's data
exists, the "cancel the previous action" entry of multi-action items.

**`ItemActionExchangeItem` (exchange held item / focused block):**
`ExecuteAction` (IL=75) fires on the first activation only
(`lastUseTime <= 0`): it raycasts `GetLookRay()` with the origin pushed
`0.5 * normalized direction` out to `cDigAndBuildDistance` (mask
`-538480653`, 4095), and when the hit is valid and `isFocusingBlock` (IL=29,
linear `focusedBlocks` match on the hit `BlockValue`) it records
`hitLiquidBlock` / `hitLiquidPos`, sets `lastUseTime = now`,
`RightArmAnimationUse = true` and plays `soundStart`.
`OnHoldingUpdate` (IL=93) then performs the swap once the action is not
running: `QuestEventManager.ExchangedFromItem(itemStack)` first, then
`inventory.SetItem(slotIdx, new ItemStack(GetItem(changeItemToItem),
holdingCount))` replaces the held stack; with `do_block_action` set and
`world.IsWater(hitLiquidPos)` the hit liquid block runs
`Block.DoExchangeAction(world, hitLiquidPos, hitLiquidBlock,
doBlockAction, holdingCount)`; with `change_block_to` set the block under
the local player's `HitInfo` is replaced via
`SetBlockRPC(pos, GetItem(changeBlockTo).ToBlockValue())`.
`ReadFrom` (IL=83) requires `change_item_to` (throws `Missing attribute
'change_item_to' in use_action 'ExchangeItem'`), accepts `change_block_to`
and `do_block_action`, and parses `focused_blockname_0..N` into
`focusedBlocks` via `ItemClass.GetItem(name).ToBlockValue()` (an unknown
name throws `Unknown block name 'X' in use_action!`).

**`ItemActionDisconnectPower` (wire cutter):** `ExecuteAction` (IL=19) is
release- and `Delay`-gated and only sets
`MyInventoryData.StartDisconnect = true`; `IsActionRunning` (IL=25) holds
while `Time.time - lastUseTime < 2 * AnimationDelay[HoldType].RayCast`.
`OnHoldingUpdate` (IL=193) waits out the `RayCast` delay, requires a valid
non-entity hit (`tag` not starting with `E_`), and first tries
`holdingItem.Actions[1] as ItemActionConnectPower` with its
`ConnectPowerData`: `DisconnectWire` returning true ends the action.
Otherwise it must place-block at the hit (`CanPlaceBlockAt(pos,
persistentLocalPlayer, false)`), then `GetPoweredBlock` (IL=99) resolves
the hit block (must be `BlockPowered` or `BlockPowerSource`) to its
`IPowered` tile entity, creating it on the fly
(`BlockPowered`/`BlockPowerSource.CreateTileEntity`, `InitializePowerData`,
`Chunk.AddTileEntity`) when absent; a null powered block falls back to
`DisconnectWire` again. With a powered block it applies the tool-degradation
pattern (`UseTimes += GetValue(passive 7, iv, UseTimes + 1, ...) *
ItemDegradationModifier`, `HandleItemBreak` when the tool breaks), sets
`RightArmAnimationAttack = true`, and finally
`powered.RemoveParentWithWiringTool(entityId)` severs the wire.

**`ItemActionUseOther` (medical / feed items):** `CanExecute` (IL=102) is
`Delay`-gated, scans `GetLookRay()` at range 4 with model layer 2 set, first
with mask `-538750989` (entity-targeted) then `-538488845` (generic) when the
first pass found no alive non-`EntityPlayer` target, stores the result in
`FeedInventoryData.TargetEntity` (kept when one is already set), seeds
`MinEventContext.Other` / `.ItemValue`, and delegates to base `CanExecute`.
`ExecuteAction` (IL=287) is release-gated and starts with the Twitch gate:
passive **177** (`twitch_no_attack`) above 0 sets `lastUseTime = now + 1`,
plays the `twitch_no_attack` sound in the player's head and aborts. Otherwise
it sets `bFeedingStarted = true` (aborts with no target) and enforces two
medical-item guards: a `medicalItemTag` item cannot target a non-player, and
cannot target an entity holding the `noMedBuffsTag`. It then plays `soundStart`,
sets `RightArmAnimationUse = true`, seeds the min-event context and fires
`onSelfHealedOther` (13) plus `onSelfPrimaryActionEnd` (29) / `onSelf
SecondaryActionEnd` (37) depending on `indexInEntityOfAction`. A `stopBleed`
item against a `Player` target with `buffInjuryBleeding` sets achievement
stat `(2, 1)`; `ExecuteBuffActions` applies the action's buffs to the target.
Consumption: with `Consume` and the tool still valid
(`MaxUseTimes > 0 && UseTimes + 1 < MaxUseTimes`) it degrades via the usual
passive-7 pattern (`UseTimes += GetValue(7, iv, UseTimes + 1, ...) *
ItemDegradationModifier`), else `Inventory.DecHoldingItem(1)`. A configured
`CreateItem` / `CreateItemCount` adds the stack through the local player's
`xui.PlayerInventory.AddItem`, falling back to
`ItemDropServer(stack, GetPosition(), zero, -1, lifetime 60, false)` on a
full inventory. The pass ends by clearing `bFeedingStarted` and
`TargetEntity`.

**`ItemActionTextureBlock.GetUserData` (IL=51):** the paint color for the
current texture slot: `BlockTextureData.list[idx].TextureID` is looked up in
`MeshDescription.meshes[0].textureAtlas.uvMapping` and its `color` packed
into an int (`r*255 & 0xFF | (g*255 & 0xFF) << 8 | (b*255 & 0xFF) << 16`),
falling back to `Color.gray` when the texture id is 0.

**Action runtime-data records:** the per-action state classes are fields-only
(no behavior): `InventoryDataMelee` (the melee swing state the §4.2 melee
methods drive: `ray`, `bFirstHitInARow`, `bAttackStarted`, `bHarvesting`),
`InventoryDataRepair` (repair-tool state), `CollectWaterActionData` /
`DumpWaterActionData` (the water-fill/dump action state). They exist so each
action's mutable fields live on the per-entity action data, not the shared
`ItemAction` instance. `ItemActionTextureBlockData` holds the paint state
(`idx`, `bAutoChannel`, `paintMode`, `bReplacePaintNextTime`,
`bPaintAllSides`) including the `ChannelMask channelMask` - the
`ItemActionTextureBlock/ChannelMask` bit-set (`IncludesChannel` IL=11,
`ToggleChannel` IL=19, `SetExclusiveChannel` IL=8) that decides which of
the block's channels a paint stroke touches.

**`ItemActionAttack.ReadFrom` (IL=482) is the attack-action config parse** run
from the loader's Actions fill: `ToolCategory` (string), `DamageEntity` /
`DamageBlock` (float, defaults rolled before the keys), `Range` /
`Block_range` / `Sphere`, `Magazine_size`, `Magazine_items` (comma list ->
`MagazineItemNames`, sets `UsesMagazines`), parallel
`Magazine_item_ray_counts` / `Magazine_item_ray_spreads` (int / float arrays
indexed by the selected ammo slot), `Single_magazine_usage` ->
`AmmoIsPerMagazine`, `Bullet_use_per_shot` -> `BulletUsePerShot`,
`Rays_per_shot` / `Rays_spread`, `Infinite_ammo`, `Hitmask_override`,
`Damage_type`, `Reload_time`, `Show_ammo_force`, the muzzle particles and
empty/repeat/reload/end sound keys, and `Sound_impact_volume_scale`.

The base `ItemAction.ReadFrom` (IL=107) is the common `p*` set every action
inherits: `Delay` (0), `Sound_start`, `Sound_in_head`, `Particle_harvesting`
(bool plus the `Particle_harvesting` param-category string), `ActionExp` (2),
`ActionExpBonusMultiplier` (10), `UseAnimation`, and `Buff` (a comma list
split into `BuffActions`, or a single trimmed entry), ending by stashing the
full `Properties` bag on the action.

`ItemActionRanged.ReadFrom` (IL=126) adds `bullet_material` (default
"bullet"), `SupportHarvesting`, `UseMeleeCrosshair`, `EntityPenetrationCount`
(0), `BlockPenetrationFactor` (0), `AutoReload`, the controller
trigger-effect strings (Dualsense / Xbox shoot + trigger-pull, empty
default), `SpreadVerticalOffset`, `RapidTrigger`, and the AI burst ranges
`aiBurstShot` (IntRange, default 1..1) / `aiBurstDelay` (FloatRange, default
1..2). `ItemActionEat.ReadFrom` (IL=148) parses `Consume` (default true),
the `Create_item` refund (name + `Create_item_count` default 1 +
`Use_jar_refund`; all three cleared when the key is absent), `BlocksAllowed`
(comma list resolved via `Block.GetBlockByName`, unknown names logged as
`ItemActionEat BlocksAllowed invalid {0}`, into the `ConditionBlockTypes`
set; an empty set is nulled), `PromptDescription` / `PromptTitle` / `SmellUse`,
and sets `UsePrompt = PromptDescription != null`.

Other config tails: `ItemActionDynamic.ReadFrom` (IL=495) is the dynamic-melee
config (`Damage_type` / `DamageType`, `EntityPenetrationCount`,
`GrazeDamagePercentage` / `GrazeStart` / `GrazeEnd` /
`GrazeStaminaPercentage` / `GrazeSounds` / `UseGrazingHits`,
`SwingAngle` / `SwingDegrees` / `InvertSwing` / `IsHorizontalSwing` /
`IsVerticalSwing`, `HitSounds`, `HarvestLength` / `HarvestHitEffectOn`,
`UsePowerAttackAnimation` / `UsePowerAttackTriggers`, plus the base
`Range` / `Sphere` / `Hitmask_override` / `ToolCategory`).
`ItemActionThrownWeapon.ReadFrom` (IL=162) parses the throw physics
(`Velocity`, `Gravity`, `FlyTime`, `LifeTime`, `CollisionRadius`,
`DamageEntity` / `DamageBlock`, `Hitmask_override`).
`ItemActionOpenBundle.ReadFrom` (IL=191) parses the bundle-open config
(`Consume` default true, comma-split `Create_item` + `Create_item_count`,
comma-split `Random_item` + `Random_item_count`, `Random_count`,
`Unique_random_only`, and `Condition_raycast_block` - the block the player
must be looking at to open the bundle).

Remaining config tails, compact: `ExchangeItem` (IL=83) parses
`Change_item_to` / `Change_block_to` / `Do_block_action` /
`Focused_blockname_`; `GainSkill` (IL=53) `Title` / `Description` /
`Skills_to_gain`; `LearnRecipe` (IL=75) `Title` / `Description` /
`Recipes_to_learn`; `Quest` (IL=49) `Title` / `Description` / `QuestGiven`;
`Repair` (IL=43) `Repair_amount` / `Repair_action_sound` /
`Upgrade_action_sound` / `Upgrade_hit_offset` /
`Allowed_upgrade_items` / `Restricted_upgrade_items`; `UseOther` (IL=57)
`Consume` / `Create_item` / `Create_item_count`; `MakeFertile` (IL=66)
`Fertileblock` / `Adjacentblock`; `ExchangeBlock` (IL=55) `Sourceblock` /
`Targetblock` (the exchange/make-fertile families throw on missing or
unknown names); `SpawnEntity` (IL=34) `Entity` / `EntityOffset` /
`AnimType` / `AnimWait` / `SoundWarn` / `SoundAttack`.

**Reload leaves:** `ConsumeAmmo(data)` (IL=9) is `iv.Meta -= 1` (one round per
shot). `loadNewAmmunition(gun, ammo, entity)` (IL=20) reads the holding
action slot 0 as `ItemActionDataRanged`, resets `SelectedAmmoTypeIndex` to 0
when it exceeds `MagazineItemNames.Length`, and sets
`isChangingAmmoType = true` (the ammo-type-swap latch consumed by
`CompleteReload`, IL=176).

**The reload gate and cancel (V3.2.0 b9):** `CanReload(data)` (IL=93) is
true only when all of: not already reloading (`NotReloading`), a local
player is not `CancellingInventoryActions`, the magazine is below capacity or
the gun is jammed (`isJammed` forces a reload), and ammo is available - the
selected `MagazineItemNames[SelectedAmmoTypeIndex]` item counted in the
toolbelt (`GetItemCount(ammo, false, -1, -1, true)`) or the bag
(`Bag.GetItemCount(ammo, -1, -1, true)`), or `HasInfiniteAmmo(data)`.
Magazine capacity is passive **9** applied over `BulletsPerMagazine`.
`CancelReload(data, holsterWeapon)` (IL=57): clears the reload anim bool,
sets `isReloadCancelled`, `isWeaponReloadCancelled = item.HasReloadAnim`,
`isChangingAmmoType = false`, and when the firing state was non-idle resets
it and fires `ItemActionEffects(..., 0, ...)` (the cancel effect).
`EntityPlayer.IsReloadCancelled` (IL=36) reads that flag back: it scans the
held item's `actionData` for an `ItemActionDataRanged` whose
`isReloadCancelled` is set (the client-side gate that stops the reload
sound/anim after a cancel).

**Small `EntityPlayer` hooks:** `InvokeTeleportDelegates` (IL=8) is a
null-guarded invoke of the `PlayerTeleportedDelegates` callback list;
`IsSavedToNetwork` (IL=2) is false.

**`ItemActionEat` leaves:** `NeedPrompt(data)` (IL=13) is
`UsePrompt && !bPromptChecked` (the eat-confirmation gate).
`IsValidConditions(data)` (IL=94), with a `ConditionBlockTypes` set, casts a
2.5 m ray (mask 131, model layer temporarily swapped) and requires a
`GameUtils.IsBlockOrTerrain` hit; a block type in the set blocks eating (or,
for the water sentinel 240, a hit with water mass blocks it).
`PercentDone(data)` (IL=24) is 0 until `bEatingStarted`, then
`(time - lastUseTime) / AnimationDelay[item.HoldType].RayCast`.

**Gun spread:** `getDirectionRandomOffset(data, forward)` (IL=86) computes
`spreadH = GetValue(passive 32 SpreadDegreesHorizontal, iv, 45, holder) *
lastAccuracy * (rand.RandomFloat()*2 - 1)` and the vertical twin from passive
**31** plus `spreadVerticalOffset`, then rotates `forward` by
`Euler(spreadV, spreadH, 0)` - the shot cone shrinks with `lastAccuracy`
(the bloom-after-firing accuracy decay).

**Accuracy state machine (V3.5.0 b16 client, build 27246757).** In
`ItemActionRanged.OnHoldingUpdate` IL_012A..0130 the holder's `AimingGun`
selects the first of three factors in `updateAccuracy` (IL=175). Multiply
the resolved factors to obtain the target for `lastAccuracy`.

| Step | Condition | Passive and original value passed to GetValue |
|---|---|---|
| IL_0018..0060 | Aiming or hip | 26 SpreadMultiplierAiming (0.1) or 25 SpreadMultiplierHip (1) |
| IL_0061..00EA | Zero moveDirection, else MovementRunning, else walking | 30 SpreadMultiplierIdle (0.1), 27 SpreadMultiplierRunning (1) or 28 SpreadMultiplierWalking (1) |
| IL_00EB..0116 | IsCrouching | 29 SpreadMultiplierCrouching (1), otherwise multiply by 1 |

These original values are fallbacks. `EffectManager.GetValue` takes the
held item's tags when the query passes none (IL_0057..0070) and evaluates
entity class before item (IL_00ED..0142), then equipment, progression and
buffs. The percentage starts at 1 and multiplies the resolved base once
(IL_0000..0005, 03B8..03BA). Multiple `perc_add` rows add to this same
percentage (`PassiveEffect.ModValue` IL_01B6..01BE for a constant).
An ordinary multi-tag row matches **any** of the held tags once.
`PassiveEffect..ctor` IL_0001..0002 sets `MatchAnyTags`. In `Parse`
IL_03E9..0415 the presence of `match_all_tags` switches to all tags and
`invert_tag_check` inverts the test (`hasMatchingTag`, IL=53).

`entityclasses.xml` lines 387..394 give the player a base of 1 for each
stance except running (1.05), and 1 for incremental spread. The pistol's
`base_set` rows in `items.xml` replace aiming with 0.4 and leave idle at 1.
For example, `progression.xml` line 2738's tagged Run and Gun rank 5
changes stationary pistol hip fire to 0.75 and leaves aimed fire at 0.4.

Handling controls the rate of change. IL_011D..015B resolves passive 13
`WeaponHandling` (original 0.1) and clamps it to [0, 1]. Multiply this by
9.1 (`.cctor` IL_000A..000F) for the decay rate. `AccuracyExpDecay`
(IL=29) computes `next = target + (previous - target) * exp(-rate * Clamp01(dt))`
in double precision after the single-precision subtraction, then rounds
to single. At IL_001C..002E it returns the target if
`abs(next - previous) < 1e-5`, otherwise `next`. This compares the change
per update, so even a zero rate snaps to target. On firing,
`onHoldingEntityFired` (IL=74) multiplies `lastAccuracy` by passive 14
`IncrementalSpreadMultiplier` (original 1), capped at 5 for subsequent
spread samples.

**Throw family (V3.2.0 b9):** `ItemActionThrowAway.ExecuteAction`
(IL=137) is the charge/release state machine: press latches
`m_bActivated` + `m_ActivateTime`; release (not in cooldown) sets
`m_bReleased`, fires the avatar `itemThrownAwayTriggerHash` event, and
computes `m_ThrowStrength` - `defaultThrowStrength` for a hold under 0.2 s
or when `maxStrainTime == 0`, else
`maxThrowStrength * min(holdTime, maxStrainTime) / maxStrainTime`. The
avatar throw event then invokes `throwAway(data)` (IL=136): the empty-gate
(`Meta == 0` and passive **177** <= 0 blocks with `m_bActivated = false`), a
local-player `TPCameraCheckPassed` gate, a short obstruction ray (0.28,
mask), and the spawn - `gameManager.ItemDropServer(new ItemStack(
holdingItemValue, 1), pos, Vector3.zero, lookVector * m_ThrowStrength,
entityId, 60, true, -1)` followed by `inventory.DecHoldingItem(1)`; on
failure the avatar `itemThrownAwayTriggerHash` event is cancelled. So
throwing is a **server item drop with velocity** (lifetime 60), not a
projectile entity. `ItemActionThrownWeapon.ExecuteAction` (IL=117) is the
ranged twin: same charge/release but with `WeaponPreFire`/`WeaponFire`
avatar events and `HandleJamSound` on an empty release.

**Catapult (bow) family (V3.2.0 b9):** `ItemActionCatapult.ExecuteAction`
(IL=161) is the draw-and-release state machine over the ranged base. While
reloading it only stamps `m_LastShotTime` (no fire); the rate gate is the
inherited `Delay`. An empty weapon (`!InfiniteAmmo && Meta == 0`) with
`AutoReload && CanReload` runs `ItemReloadServer(entityId)` and sets
`holdingEntitySoundID = -2`. The draw (press) latches `m_bActivated` +
`m_ActivateTime`, sets `SpecialAttack = true`, plays `soundDraw`, and a local
player starts the TP-camera lock timer; the release computes
`strainPercent = (time - m_ActivateTime) / m_MaxStrainTime`, cancels when the
weapon is broken (`MaxUseTimes > 0 && UseTimes >= MaxUseTimes`), when
`UseTimes != 0 && MaxUseTimes == 0`, or when the local player fails
`TPCameraCheckPassed`, then fires by calling
`ItemActionRanged.ExecuteAction(data, false)` followed by
`(data, true)` - the shot runs the ranged fire path with the strain
charged. `GetStrainPercent` (IL=10) reads `lastAttackStrainPercent` off the
launcher data (0 without it); `CanReload` (IL=15) cancels a drawn bow first,
then delegates to the ranged gate.

**Launcher (rocket) family (V3.2.0 b9):** `ItemActionLauncher.fireShot`
(IL=5) is a stub - it sets `hitEntity = true` and returns zero, because the
launcher does not use the hit ray. The projectile is a **GameObject with a
`ProjectileMoveScript`**, not an entity: `instantiateProjectile(data,
positionOffset)` (IL=136) resolves the ammo via
`MagazineItemNames[SelectedAmmoTypeIndex]`, stores `LastProjectileType`,
copies `strainPercent` into `lastAttackStrainPercent`, clones the ammo's
model (`ItemClass.CloneModel`) parented to `projectileJointT` (or the right
hand), and adds `ProjectileMoveScript` wired with `itemProjectile`,
`itemValueProjectile`, `itemValueLauncher` (the launcher value),
`itemActionProjectile` (the ammo class's `Actions[0 or 1]` cast to
`ItemActionProjectile`), `ProjectileOwnerID = holder.entityId`, and the
`actionData`. `ItemActionEffects` (IL=72) runs the base ranged effects, then
for each tracked projectile calls
`ProjectileMoveScript.Fire(startPos, getDirectionOffset(data, direction, i),
holdingEntity, hitmaskOverride, 0, false)` per burst and removes it - the
rocket flies through the projectile script (physics + the ammo's
`ItemActionProjectile`).

**Projectile runtime (`ProjectileMoveScript`, V3.2.0 b9):** the
GameObject script the launcher wires (above) flies and detonates the shot.
`Fire(idealStartPos, dirOrPos, firingEntity, hmOverride, radius,
isBallistic)` (IL=236): `hitMask = hmOverride != 0 ? hmOverride : 80`;
`radius = radius >= 0 ? radius : itemActionProjectile.collisionRadius`;
velocity/gravity from passives **71** / **70** over the projectile action's
`Velocity`/`Gravity` (the `FlyTime < 0` branch computes a ballistic
trajectory from the target offset instead); water-collision particles init;
then detach, layer 0, and `SetState(1 Flying)`.
`FixedUpdate` (IL=196) is the state machine: **Flying (1)** applies gravity
only after `FlyTime` has elapsed, advances `position += velocity * dt` with
`LookAt`, and when off the ideal line lerps toward `idealPosition`
(`Lerp(..., stateTime * 5)` until `stateTime >= 0.2`); `stateTime >=
LifeTime` -> `SetState(4 Dead)`. **Stuck (2)** times out after 180 s
(destroy), but first checks `stickyRay`: a `Voxel.Raycast` that no longer
hits a block/terrain or `E_` entity means the stuck surface is gone and the
arrow `DoRevive()`s. **Dead (4)** destroys after `DeadTime`; `SetState`
(IL=33) resets `stateTime` and, on Dead, hides the `MeshExplode` child and
the light. `checkCollision` (IL=616) runs only in the Flying state: it sweeps
the last segment (skipped under 0.04), feeds `waterCollisionParticles`, reads
the firer's model layer (so the shot does not hit its firer), and raycasts
with `radius + collisionStartBack`. `TryCollect` (IL=40) lets players pick
up `IsSticky` projectiles (arrows): `AddItem(new ItemStack(
itemValueProjectile, 1))` into the local inventory, destroying the shot on
success or showing the `xuiInventoryFullForPickup` tooltip when full.

**Projectile action config (`ItemActionProjectile`, IL=51):** `ReadFrom`
parses the ammo XML that feeds the runtime above - `Explosion` from
`new ExplosionData(Properties, item.Effects)` (the ammo's own explosion
data), `FlyTime` / `LifeTime` / `DeadTime` / `Velocity` / `CollisionRadius`
floats, and `Gravity` defaulting to **-9.81** before the optional override.

**Ranged ammo leaves (V3.2.0 b9):** `GetMaxAmmoCount(data)` (IL=25) is
`GetValue(passive 9 MagazineSize, iv, BulletsPerMagazine, holder, ...)` - the
magazine capacity goes through the `MagazineSize` passive against the class's
base. `checkAmmo` (IL=12) is `InfiniteAmmo || iv.Meta > 0`; `HasInfiniteAmmo`
(IL=24) is `GetValue(passive 188 InfiniteAmmo, iv, 0, holder, ...) > 0`.
`GetBurstCount` (IL=23) is `GetValue(passive 15 BurstRoundCount, iv, 1,
holder, ...)`. `IsAmmoUsableUnderwater(entity)` (IL=19) is true without
`UsesMagazines`, else the selected `MagazineItemNames[SelectedAmmoTypeIndex]`
class's `UsableUnderwater`. `requestReload` (IL=12) sets `isReloadRequested`
and calls `GameManager.ItemReloadServer(entityId)` (server-authoritative
reload). `isJammed(iv)` (IL=5) reads the `scGunIsJammed` metadata key (the jam
flag lives in item metadata).

**`ItemActionThrownWeapon` (V3.2.0 b9):** `instantiateProjectile(data)`
(IL=122) clones the held item's model game object, detaches it, forces material
instances, positions it at the model transform, moves it to layer 0, and adds a
`ThrownWeaponMoveScript` bound to the action / item / value / owner id; it then
hides the original held model and points `MinEventContext` (`Self`,
`Transform`, `Tags`) at the new projectile before firing the `onThrown` event
(82). `throwAway(data)` (IL=96) resolves the look ray origin and, for local
players, subtracts the `StaminaLoss` passive (112) scaled by
`StaminaUsageMultiplier` from Stamina; it then `Fire(origin, look, holder,
hitmaskOverride, m_ThrowStrength)` and `inventory.DecHoldingItem(1)`.

**`ItemActionDynamicMelee.ExecuteAction` (IL=210):** `canStartAttack` gate; clear
`alreadyHitEnts`/`alreadyHitBlocks`; optional harvest path; avatar attack bools /
PowerAttack trigger; `FireEvent` MinEvents; set `Attacking` on data. Per-frame hit
resolution continues in dynamic `Raycast`/`hitTarget` while `Attacking`.

**Dynamic-melee attack gate and end (V3.2.0 b9):** `canStartAttack`
(IL=198) allows a swing only when all of: not already `Attacking`; a
third-person local player passes the TP-camera check
(`StartTPCameraLockTimer` + `TPCameraCheckResult`); the attack interval has
elapsed (`time - lastUseTime >= 60 / max(0.0001, passive **18** (swings per
minute)) + 0.1`); passive **177** on the held item is not set (else the
`twitch_no_attack` sound + a `lastUseTime` stamp block); the item is not
broken (`PercentUsesLeft != 0`, else `HandleJamSound` when released); and
`Stamina.Value >= GetValue(passive 112 StaminaLoss, iv, 2, holder,
ActionTags) * StaminaUsageMultiplier` (else the `player1stamina` /
`player2stamina` sound + `ttOutOfStamina` tooltip). `canContinueAttack`
(IL=5) is just `holdingEntity.IsAttackValid()`. `SetAttackFinished` (IL=53)
closes the swing: fires MinEvent **29** (or **37** with
`UsePowerAttackTriggers`) on the holder, plus the whiff event **31** /
**39** by action index when `MinEventContext.Other == null` (nothing was
hit), then clears `Attacking` / `IsHarvesting` and sets `HasFinished`.

**The harvest drop pipeline (`GameUtils.HarvestOnAttack` IL=623 +
`collectHarvestedItem` IL=138).** When a swing kills a harvestable block,
`HarvestOnAttack` gates on a local player with `attackDetails.itemsToDrop`,
seeds the static `GameUtils.random` (from `Stopwatch.GetTimestamp()`), then
computes `bKilled` with the repair-damage-state quirk (`damage + damageGiven
>= MaxDamage` makes `bKilled = false`; otherwise it is
`shape.UseRepairDamageState(bv)`). With no `EnumDropEvent.Harvest` rules the
block's own `ToItemValue()` is collected once; with rules, each is resolved -
a `[recipe]`-named drop resolves to the recipe's output stacks, and ordinary
items go through `collectHarvestedItem(actionData, iv, count, prob,
bScaleCountOnDamage)`, which with damage scaling shrinks the count by
`(int)((min(damageTotalOfTarget, damageMax) - damageGiven) / (damageMax /
count) + 0.5)` (fewer drops the less damage landed), rolls `prob`, and on
success fires `QuestEventManager.HarvestedItem`, adds the stack to the
player inventory (dropping it on the ground via `ItemDropServer` with
lifetime 60 when full), and grants `AddLevelExp(material.Experience *
count, "_xpFromHarvesting", ...)`.

**The HarvestCount (passive 141) count scaling (pinned 2026-08-26, `GameUtils.
HarvestOnAttack` IL=623 IL_02E5-03EC):** for each resolved drop row the
count is `(int)(RandomRange(min, max+1) * GetValue(141, heldTool, 1,
holder, null, dropRowTag) * outputModifier)`. The GetValue base is `1`
(IL_022D `ldc.r4 1`), so items.xml ops fold as: `base_add X` -> `1+X`,
`base_set X` -> `X`, `perc_add Y` -> `1+Y` (quality curves evaluate at the
tool quality, PassiveEffect.ModValue); the drop row's `tag` attribute is
the FastTags filter (an untagged passive applies to every drop, a tagged
passive needs a shared tag). `outputModifier` is the XUiM_Recipes
seed/crop/mining/harvesting static selected by the item/block tags
(seedMultiTag / cropTag / oreTag, else the harvesting modifier; defaults
1.0, driven by the sandbox "harvest output" options). The equipped-armor
HarvestCount rows (farmer/lumberjack/miner/scavenger sets) aggregate over
worn items through the same GetValue call's entity context.

**zdtd wiring (2026-08-26):** the dedi clone rolls the same table
server-side at the dig choke instead of trusting the client's
`HarvestOnAttack` (authority rule): `BlockDef.harvest_drops` parses the
block's `<drop event="Harvest">` rows (count via `ParseMinMaxCount`, prob ×
the block's `ResourceScale` property; zero b9 blocks set it), inherits
through `Extends` per `CopyDroppedFrom` (own wins per item name), and rolls
per `Block.DropItemsOnEvent` IL=246 (RandomRange(min,max+1), skip 0, drop
when random < prob; the `tool_category`/`tag` fields are stored but never
read by the roll; they feed the item-side bonus legs). Rolled stacks grant
to the breaker's inventory; overflow becomes a ground `ItemDropServer`
bag. The `[recipe]`/`*` names appear on no b9 Harvest row (fail closed).

**`ItemActionDynamicMelee.Raycast` (IL=203)** is the sweep that resolves a
swing: no melee from a vehicle; a local player pays the stamina cost here
(`Stamina.Value -= StaminaUsage`); `waterCollisionParticles.Reset()`; then a
penetration loop - `penetrationCount = 1 + FloorToInt(GetValue(passive 199,
iv, EntityPenetrationCount, holder, itemTags))` - that re-casts from
`hit.pos + ray.direction * 0.1` (`useExistingRay = true`) after each entity
hit, capped at 20 iterations. Each cast runs
`GetExecuteActionTarget` + `waterCollisionParticles.CheckCollision(origin,
dir, max(Range, BlockRange) + SphereRadius, entityId)` +
`isHitValid` -> `hitTarget(data, hitInfo, false)`. No hit at all: avatar
`RayHit = false` + MinEvent **26** / **34** by action index; any hit:
`RayHit = true` and the swing counts.

**`ItemActionDynamic.hitTarget(data, hitInfo, isGrazingHit)` (IL=454)** is
the hit application: the effect tags assemble as
`ActionTags | holdingItem.ItemTags (or MeleeTag) | CurrentStanceTag |
CurrentMovementTag`; each swing on a degradable item adds
`GetValue(passive 7, iv, 1, holder, tags) * ItemDegradationModifier` to
`UseTimes` and runs `HandleItemBreak`; `attackDetails.isCriticalHit` resets
to false and `MinEventContext.StartPosition` is set from the ray origin.
The hit then dispatches by `hitInfo.tag`: a block/terrain hit goes through
`GetDamageBlock` (the block damage + density path), an entity hit through
`GetDamageEntity` (with the graze/penetration accounting from the sweep) -
the per-target damage math itself lives in
[`combat-damage.md`](../gameplay/combat-damage.md).

**`ItemActionEat.consume` (IL=163):** `QuestEventManager.UsedItem` + entity
`FireEvent`; increase `UseTimes` via `EffectManager` (durability of food stack);
`Inventory.DecHoldingItem(1)`; `PlayerStealth.SetSmellEat(smellUse)`; if
`CreateItem` set, roll sandbox chance and `AddItem` or `ItemDropServer` for the
empty container refund.

**`ItemActionEat.ExecuteInstantAction(ent, stack, isHeldItem, stackCtrl)`
(IL=192)** is the inventory right-click eat (the §4.1 one-shot variant): it
stamps `MinEventContext.ItemValue` and fires MinEvent **24** on the item and
the entity (use start) with `soundStart`. With the `Consume` flag and a
partially-used stack (`UseTimes + passive 7 degradation < MaxUseTimes`) it
only increments `UseTimes` and returns true (a sip); otherwise it decrements
`DecHoldingItem(1)` (held) or `stack.count -= 1` (inventory, refreshing the
`stackController`), fires MinEvent **29** (use end), runs
`QuestEventManager.UsedItem`, and applies the `CreateItem` refund - gated by
the `UseJarRefund` sandbox roll (option 12), added via
`PlayerInventory.AddItem` or dropped with `ItemDropServer(stack, pos, zero,
-1, 60, false)` when the inventory is full.

**`ItemActionOpenBundle.ExecuteInstantAction` (IL=495)** is the bundle-open
twin (same MinEvent 24/29 + consume skeleton): it iterates the `CreateItem`
name array and, per entry, takes the matching `CreateItemCount[i]` (default
`1`), which may be a `min-max` range rolled with the holder's `rand`
(`RandomRange(min, max + 1)`); quality items get a quality-rolled `ItemValue`
(count forced to 1, `MaxDurabilityModifier = 1`); each stack goes to
`PlayerInventory.AddItem`, dropping with `ItemDropServer(stack, pos, zero,
-1, 60, false)` when the inventory is full.

**`ItemActionOpenLootBundle.ExecuteInstantAction` (IL=185)** is the loot
variant: it resolves `LootContainer.GetLootContainer(lootListName, true)`
(missing -> false), consumes the bundle, and for a player holder rolls
`LootContainer.Spawn(rand, 100, 0, 0, player.GetHighestPartyLootStage(0, 0),
player, none, true, false, true)` - the loot list rolled at the **party's
highest loot stage** - granting each spawned stack (quality items with
`MaxDurabilityModifier = 1`) via `AddItem` or the `ItemDropServer` fallback.

**`ItemActionQuest.ExecuteInstantAction` (IL=87)** is the quest-item
activator (local player only): `QuestClass.GetQuest(QuestGiven)` gates on
`QuestJournal.FindQuest(name, -1)` - an existing non-repeatable or active
quest shows the `questunavailable` tooltip - then `QuestClass.CanActivate()`
and, when allowed, `CreateQuest()` opens
`XUiC_QuestOfferWindow.OpenQuestOfferWindow(xui, quest, -1, 0, -1, null)`
with the `stackController` set and `QuestLock = true` - the item stays
locked until the offer is accepted.

**`GetDamageEntity` (IL=52) / `GetDamageBlock` (IL=70):** build FastTags =
Primary/Secondary action tag | item tags (or MeleeTag) | holder stance/movement
tags (| block tags for block damage). Then
`EffectManager.GetValue(PassiveEffects, itemValue, baseDamage, holder, tags…)`.
Block damage is further capped by `MaterialBlock.MaxIncomingDamage`.

Melee, ranged, and eat all end by mutating the held `ItemValue` (durability, ammo,
or count) and applying effects; that mutation is the server's authority.

---

## 5. Holding and using an item (server flow)

An `EntityAlive` holds one item at a time. The held-item state lives in `Hand`
(new in V3.3.0), not in `Inventory`. `Hand` owns the per-toolbelt-slot
`ItemInventoryData[] slotDatas`, the bare-hand and transient instances, the
`equipped`/`holstering` instances, and the `HoldingMode`. The toolbelt
`Inventory` keeps the storage grid and the selection index (`SelectedSlot`) and
forwards every holding call to `Hand`. `EntityAlive` carries both (`inventory`
and `Hand`); the b10 `Inventory` fields (`slots`, `m_HoldingItemIdx`,
`currActiveItemIndex`, `HoldState`, `createHeldItem`, `listeners`) and
`EntityAlive.saveInventory` are gone.

`ItemInventoryData` is the per-slot held instance: `stack` (`ItemStack`),
`physicalItemValue`, `entity`, `toolbeltSlotIdx`, a built `heldModel`
(`InstanceHandle`), and the per-action `actionData` list. It is created by the
static `ItemInventoryData.Create(entity, stack, slotIdx)` (IL=5), not by
`ItemClass.createItemInventoryData`; `Build`/`BuildModel`/`SeatModel`/
`UnseatModel`/`Teardown` (IL=104/57/82/21/29) run the model lifecycle. The
`ItemClass` no longer keeps the `World`/`IGameManager` references the old
binding carried.

`HoldingMode {Current=0, Bare=1, Transient=2}` replaces `HeldItemState` as the
selector of which instance the hand uses, not as an animation phase.
`Hand.get_Held()` (IL=37) returns `bareHandData` unless one of these holds:
`mode == Transient` and `transientData.HasItem()`, or `mode == Current` with a
bound toolbelt whose `slotDatas[SelectedSlot]` has an `ItemClass`. It calls
`EnsureActionData()` on the result.

The primary-action lifecycle for one use, driven by `Hand.Execute` (press then
release) and `Hand.OnUpdate` (per server tick), keeps the b10 shape:

```mermaid
stateDiagram-v2
  [*] --> Holstered
  Holstered --> Drawn: SelectSlot -> SelectHoldingMode(Current) -> Equip
  Drawn --> Ready: OnUpdate (idle)
  Ready --> Executing: Execute(idx, bReleased=false)
  Executing --> Executing: OnUpdate (charge / auto-fire / reload advance)
  Executing --> Released: Execute(idx, bReleased=true)
  Released --> Resolve: HasExecuted -> Hit / fireShot / consume, mutate ItemValue
  Resolve --> Cooldown: apply degradation, effects, buffs
  Cooldown --> Ready: attack interval / Delay elapsed
  Executing --> Canceled: CancelAction / CancelReload
  Canceled --> Ready
  Ready --> Holstered: switch item -> Unequip + TransitionRoutine
```

The equip/switch state of the hand itself:

```mermaid
stateDiagram-v2
  [*] --> NoSlot
  NoSlot --> Current: SelectSlot(idx) -> SelectHoldingMode(Current, holster)
  Current --> Current: same slot and item -> OnHoldingReset
  Current --> Bare: SelectHoldingMode(Bare) (empty slot, holstered)
  Current --> Transient: SelectHoldingMode(Transient) (external held item)
  Bare --> Current: SelectHoldingMode(Current)
  Transient --> Current: SelectHoldingMode(Current)
  Current --> Switching: SelectHoldingMode(other) -> Unequip + TransitionRoutine
  Switching --> Current: CompleteTransition -> Reconcile -> Equip
```

**Switch entries.** `Inventory.SetHoldingItemIdx(idx)` (IL=6) is
`Hand.SelectSlot(idx, true)`; `SetHoldingItemIdxNoHolsterTime` (IL=6) passes
false. `Hand.SelectSlot(slot, applyHolsterTime)` (IL=80) fires the avatar
item-changed trigger, stops `ItemActionAttack` start sounds, calls
`ItemClass.OnHoldingReset` when reselecting the equipped item, writes
`Inventory.SelectedSlot`, then `SelectHoldingMode(Current, 0.2f or 0f)`.
`Hand.SelectHoldingMode(mode, holsterTime)` (IL=89) cancels animator actions,
stores `mode`, resolves the new `Held`, unequips when it differs from
`equipped` or needs a rebuild, rebuilds the instances, and either calls
`CompleteTransition()` directly (remote entity) or starts `TransitionRoutine`
(local entity). `Reconcile()` (IL=60) is the idempotent settle: unequip +
rebuild + equip when the held instance changed, else re-seat the model when it
is not parented to the right-hand transform. `TransitionRoutine` (IL=12) is the
holster/unholster coroutine; `CompleteTransition()` (IL=29) clears
`isSwitching`, unseats the holstering model, reconciles, stamps
`MinEventContext`, and cancels avatar actions.

**Equip/unequip effects.** `Equip` (IL=63) runs `OnEquipped`,
`ItemClass.StartHolding`, MinEvent **54** (and **83** when the item is not in
`IgnoreWhenHeld`), sets `bPlayerStatsChanged` for a local entity, and calls
`EntityAlive.OnHoldingItemChanged`. `Unequip` (IL=60) fires MinEvent **57**
under the same tag gate, then `StopHolding`; it parks the model in `holstering`
while switching and unseats it otherwise.

**Dispatch and busy state.** `IsBusy` (IL=20) is true while switching or in
`Transient`, else `ItemClass.IsActionRunning(Held)`; `IsHolstered` is
`mode == Bare`. `OnUpdate` (IL=53) runs `ItemClass.OnHoldingUpdate(Held)` per
tick, fires MinEvent **56**, and cancels the local avatar item-changed event.
`Execute` (IL=26) gates on `isSwitching` and `WaitForSecondaryRelease`, then
calls `ItemClass.ExecuteAction(actionIdx, Held, released, actions)`.
`ReleaseAll` (IL=22) releases every action slot.

**Quick-swap and depletion.** `Hand.GetBestQuickSwapSlot()` (IL=57) prefers the
remembered `quickSwapSlotIdx` when that slot still holds the same class, else
scans for the first slot with that class (returning -1 when absent or never
armed). `Inventory.DecHoldingItem(count)` (IL=79, returns `bool`) returns
immediately for a bare hand, consumes `min(count, stack.count)`, clears the cell
at zero, calls `ItemClass.OnHoldingReset(Held)` when the cell still holds the
item, then `Hand.Reconcile()`. There is no explicit quick-swap call in
`DecHoldingItem` any more; the replacement is drawn by `Reconcile` or the next
`SelectHoldingMode(Current)`.

**Held-slot accessors** are one-line delegates to `Hand`:
`get_holdingItemIdx` = `SelectedSlot` (IL=3); `get_holdingItem`,
`get_holdingItemItemValue`, `get_holdingItemStack`, `get_holdingItemData`,
`get_holdingCount`, `get_holdingItemDataSlotNoBarehandFallback`,
`GetHoldingItemTransform`, `IsHoldingItemActionRunning`, `IsHandBusy`,
`IsHandSwitching`, `ReconcileHeldItem`, `Execute`, `ReleaseAll`,
`GetBestQuickSwapSlot` (Inventory IL=3..9 each). The bare-hand fallback now
exists only in `Hand.get_Held`, so an empty toolbelt slot reads as the bare
hand only when the mode or the slot says so.

**Toolbelt slot count is data-driven.** `ToolbeltConfig` (new) holds
`SlotsPerBar`, `BarsPerPage` and `PageCount`, with
`TotalSlots = SlotsPerBar * BarsPerPage * PageCount` (IL=9); the defaults are
10/1/1. `Data/Config/toolbelt.xml` is parsed by `ToolbeltFromXml.ParseConfig`
(IL=110) into `GameConfig` and `EditorConfig`; the shipped file only sets
`editorconfig` (10 slots/bar, 2 bars/page, 20 total) and states
`gameconfig is currently unsupported`. `EntityPlayer.InitInventory` (IL=10)
sizes the `Inventory` from `ToolbeltConfig.CurrentConfig.TotalSlots`.
`ToolbeltFromXml` bounds what the file may ask for: `MinSlotsPerBar` 1,
`MaxSlotsPerBar` 10, `MinBarPerPage` 1, `MaxBarPerPage` 2, `MinPages` 1 and
`MaxPages` 10, so a config cannot exceed 200 slots. The b10
constants `PUBLIC_SLOTS`, `INVENTORY_SLOTS`, `DUMMY_SLOT_IDX` and
`SHIFT_KEY_SLOT_OFFSET` are gone; `SlotCount` is a plain field now. The b10
hidden dummy-slot stow (vehicle attach) has no equivalent constant in b18; the
vehicle handoff itself was not traced (`vehicles-drones-turrets.md` needs its
own re-read).

---

## 6. Inventory containers

An `EntityAlive` carries three containers, plus the world-addressed grids of
tile entities and dropped containers:

| Container | Type | Role |
|---|---|---|
| Toolbelt | `Inventory` (`: InventoryBase`) | 10 slots (config-driven), `SelectedSlot`, `ItemGrid`; holding delegates to `Hand` |
| Backpack | `Bag` (`: InventoryBase`) | carried storage grid; 48 slot base, up to `Entity.MaxBagSize` 96 through backpacks (§ equipment below) |
| Worn gear | `Equipment` | 13 slots (`EquipmentSlots`) plus 3 cosmetic slots; `ItemGrid` |
| World storage | `TEFeatureStorage`, `Entity` bag | `ItemStackGrid` addressed by `ItemStackGrid/Address` (`WorldAddress` + byte key) |

**`ItemStackGrid` is the storage core.** It existed in b10 as the client-side
2D stack class and is rewritten in b18 into the shared storage and
serialization type behind all four rows above. Fields: `ItemStack[] items` (one
`ItemStack` cell per slot, each `BindGridSlot`-ed to the grid), `PackedBoolArray
slotLocks`, `PreferenceTracker preferences`, `Vector2i ContainerSize`,
`StackLocationTypes StackLocation`, `UInt64 worldTimeTouched`, `bool
playerOwned`, `bool suppressChanged`, `Action<int> SlotChanged`.
`Create(size, location, hasLocks, hasPreferences, holder)` (IL=7) sizes `x*y`
cells; the parameterless ctor is the read path. Leaves: `Read`/`ReadInto`
(IL=114), `Write` (IL=70), `Resize` (IL=99), `SetItems` (IL=86), `SetItem`
(IL=23), `AddItem` (IL=81), `ChangeCount` (IL=56), `CopyFrom` (IL=103),
`CopyItemsFrom` (IL=60), `CloneItems` (IL=29), `Compact`/`CompactSlots`
(IL=11/140), `Sort` (IL=74), `SetSlotLocks` (IL=43), `SetPreferences` (IL=53),
`Touch` (IL=6). `ItemStack` keeps the value+count record and gains
`BindGridSlot`, `SwapWith`, `Set`, `NotifyChanged`; the b10 `ItemStack[]` array
helpers are replaced by grid methods.

**Grid persistence** (`ItemStackGrid.ReadInto` IL=114 / `Write` IL=70): `u16`
version (written 2), `Vector2i` container size, `i16` slot count (must equal
`x*y`, else `InvalidOperationException`), one `ItemStack` per slot, a `bool`
locks flag (+`PackedBoolArray`), a `bool` preferences flag
(+`PreferenceTracker`), then at version >= 2 `u64 worldTimeTouched` and `bool
playerOwned`. `Resize` returns the stacks that no longer fit so the caller can
spill them.

**Container accessors.** `Inventory.Length` (IL=4) and `SlotCount` (IL=3) are
the grid length; `GetStackAt` (IL=5), `ChangeSlotCount` (IL=6), `SetStackAt`
(IL=32), `GetItem` (IL=4), `SetItem` (IL=41/8), `SetSlots` (IL=28),
`PerformActionOnSlots` (IL=17). `Equipment.GetSlotCount` (IL=4) is the grid
length (13); `GetSlotItem(i)` (IL=13) returns `ItemValue.None` past the end;
`PerformActionOnSlots` (IL=25) visits every worn value. `Bag.SlotCount` is the
grid length; `Resize` (IL=16), `SetSlots` (IL=19), `SetSlot` (IL=11).

**`Bag` format changed.** `Bag.Write` (IL=9) emits a `Byte version` (2) then
the `ItemStackGrid`; `Bag.readInto` (IL=96) delegates to the grid at version >=
2 and reads the legacy layout below it (`u16` slot count, `ItemStack` per
slot, `bool` locks, `Touched` plus optional `PreferenceTracker`), migrating
into the grid. The b10 description of the bag reader as owning the whole format no longer
applies; `Bag.readInto` is now a wrapper over the grid.

**`Bag` leaves:** `TryStackItem(startIndex, stack)` (IL=74) requires
`CanMoveTo(Backpack, -1)`, scans from `startIndex`, merges via
`CanStackPartly(ref count)`, and returns `(fullyPlaced, changed)`.
`DecItem(value, count, ignoreModdedItems, removedItems)` (IL=96) is the consume
walk; `CanStack` (IL=30) / `CanStackNoEmpty` (IL=24) / `CanTakeItem` (IL=32),
`GetUsedSlotCount` (IL=26), `IsEmpty` (IL=22), `AddItem` (IL=18), `Clear`
(IL=4, `ItemGrid.ClearItems()`), `GetItemCount` (IL=58/63). The b10 `Clone()`
is gone; `ItemStackGrid.CopyFrom`/`CloneItems` replace it.
`onBackpackChanged` (IL=8) remains the change notify.

**`Inventory` layer leaves.** `ModifyValue(original, effect, ref base, ref
perc, tags)` (IL=28) applies the held item's chain unless the value equals the
original or its class matches `Hand.IgnoreWhenHeld`. `DecItem(value, count,
ignoreModded, removedItems)` (IL=97) walks the grid with the same
take-min/record/clear rule; `AddItem` overloads (IL=5/8/107) gate on
`CanMoveTo(ToolBelt, slot)`; `CanStack` (IL=32), `TryStackItem` (IL=70),
`HasItem` (IL=10). `OnSlotChanged` (IL=7) is the grid `SlotChanged` receiver:
it no-ops while `isReading`, else `CallOnToolbeltChangedInternal()`. The b10
`listeners`/`notifyListeners` fan-out and `SetItem(idx, ItemValue, count,
notifyListeners)` (IL=166) are gone.

**`Equipment` leaves.** `SetSlotItem(index, value)` (IL=91; the `isLocal`
argument is gone) runs the equip change: no-op for null to null, treats empty
as null, latches `IsEquipping`, tears the old item down (MinEvent 92 then 57),
stores the preferred type and the new value, flags the changed slot, resets
armor groups and fires `OnChanged` for a local entity, then clears
`IsEquipping`. `BuildSlot(i)` (IL=31) / `TeardownSlot(i)` (IL=87) build and
destroy the slot's `ItemInventoryData`; `OnEquipmentChanged` (IL=22) is the
rebuild fan-out. `GetSlotItem` (IL=13), `HasAnyItems` (IL=22), `DropItems`
(IL=31), `updateInsulation` (IL=33), `GetTotalInsulation`/`GetTotalWaterproof`
(IL=3), `CalcDamage` (IL=83), `GetTotalPhysicalArmorRating` (IL=47) and
`GetArmor` (IL=46) loop the grid, so slot 12 (Backpack) joins every armor pass.
`SetCosmeticSlot` (IL=51) still accepts only the first 4 cosmetic slots and
gates on `HasCosmeticUnlocked`; the (slotID, id) variant (IL=73) resolves
through `CosmeticMappingIDString`. `ApplyTempCosmeticSlot` /
`ClearTempCosmeticSlot` (IL=24/7) keep their shape.

**Equipment slots.** `EquipmentSlots` has 15 names in b18 over 13 distinct
values: Head 0, Chest 1, Hands 2, Feet 3, BiomeBadge 4..7, ClothingHead 8..11,
Backpack 12, and both `Count` and `None` at 13. `EquipmentSlotExtensions.SlotType(slot)` (IL=53)
maps Head/Chest/Hands/Feet and Backpack to `EquipmentSlotType.Armor`, the four
BiomeBadges to `BiomeGear`, the four Clothing slots to `Clothing`, `Count` to
`None`, and throws for anything else. `items.xml` `EquipSlot="Backpack"` is
the new slot name for `backpackSmall|Medium|Large`; their `BagSize` effects
raise the carried grid from 48 slots ([progression.md](../gameplay/progression.md)
"Backpack capacity and `craftingBackpack`").

**Unchanged leaf behavior (b18 sizes).** `Inventory.ModifyValue` (IL=28),
`Inventory.GetItemCount` (IL=65 both overloads), `Inventory.GetItemInSlot`
(IL=6, now just `GetStackAt(i).itemValue.ItemClass`) and
`Inventory.GetItemDataInSlot` (IL=5, `Hand.GetSlotData(i)`; null for an empty
slot, no bare-hand fallback) keep their jobs over the grid/`Hand`.
`Equipment.ModifyValue` (IL=40), `DropItems` (IL=31), `updateInsulation`
(IL=33), `GetTotalInsulation`/`GetTotalWaterproof` (IL=3) and
`FireEventsForChangedSlots` (IL=135, MinEvent **55** per changed item then
**91**/**92** equip/unequip on the class and its mods, gated by `Activated`)
are unchanged in shape. `Bag.GetItemCount` (IL=58/63) still filters
type-or-tags, seed, meta and modded items over the grid.

**All three player containers ride two packages**
([protocol-packages.md](../network/protocol-packages.md)):
`NetPackagePlayerInventory` carries three optional blobs (`inventoryData` =
`Inventory.Write`, `bagData` = `Bag.Write`, `equipmentData` =
`Equipment.Write`) plus the optional drag-and-drop `ItemStack`;
`NetPackagePlayerEquipment` carries one `equipmentData` blob. Each blob is an
`i32` byte count then raw bytes (`StreamUtils.WriteBlob`/`ReadBlob`), so the
record layout inside is exactly the save layout above. The
`NetPackageInventoryDataRequest/Response` and
`NetPackageInventoryTransactionRequest/Response` system is gone; the server
stores the received blobs into `ClientInfo.latestPlayerData` and applies them
through `PlayerDataFile.ToPlayer` (see below). `NetPackagePlayerInventoryForAI`
still sends a reduced view.

### V3.4.0 item data rows

Three `items.xml` deltas touch the container and display layer. None changes a
method body.

- **Carry-capacity displays.** `drugSteroids` (`items.xml:19710`) and
  `foodChickenNuggets` (`:20843`) print `dCarryCapacity` **96** (b18: 50 and
  27), matching their buff rows. The capacity mechanic and the other two flat
  sources are in [progression.md](../gameplay/progression.md) "Carry capacity:
  four sources flattened to 96"; the 48-slot `BagSize` base and the 96
  `MaxBagSize` above are unchanged.
- **Eight SDCS cosmetic armors.** `armorScarletScoundrel*` and
  `armorRedRidingRogue*` (helmet, outfit, gloves, boots each) sit at
  `items.xml:17903`-`:18042` with `Extends="armorDLCMaster"`,
  `CreativeMode="None"`, `ArmorGroup` `groupScarletScoundrel` /
  `groupRedRidingRogue`, and prefabs under `DLC/HalloweenCosmetic/...`. No
  `recipes.xml`, `loot.xml` or `traders.xml` row references them, so they enter
  play by cosmetic entitlement only. Authoring contract and the equipment id
  mapping: [sdcs-character-gear.md](../content/sdcs-character-gear.md) §9.
- **Left-knuckle view parts.** The three knuckles items gain an
  `onSelfChangedView` `RemovePart`/`AddPart` pair for `LeftKnuckles`
  (`items.xml:5171-5172`, `:5321-5322`, `:5444-5445`), on top of the b18
  `onSelfEquipStart`/`onSelfEquipStop` pair. Client view model only, no
  server-side effect.

### V3.5.0 item data rows: 16 DLC cosmetic armors

`items.xml` grows from 1434 to 1450 items (16 added, 0 removed; 275 new lines
at `items.xml:18043`-`:18317` and 19 at `:18622`-`:18640`). No existing
`<item>` changes a property; the rest of the diff is comment-only header
renames (e.g. `CRIMSONWARLORD` -> `CRIMSON_WARLORD`, `BIGBEAK` -> `BIG_BEAK`,
`MOPOWER` -> `MO_POWER`). All 16 rows use `Extends="armorDLCMaster"`
`param1="CustomIcon"`, `CreativeMode="None"`, an `SDCS` property class and a
`DLC/...` prefab root, the same entitlement-only pattern as the V3.4.0 SDCS
armors:

| Item | `items.xml` line | `ArmorGroup` | Prefab root |
|---|---:|---|---|
| `armorNaughtyListHelmet` | 18045 | `groupNaughtyList` | `@:DLC/ChristmasCosmetics/NaughtyList/...` |
| `armorNaughtyListOutfit` | 18064 | `groupNaughtyList` | same |
| `armorNaughtyListGloves` | 18081 | `groupNaughtyList` | same |
| `armorNaughtyListBoots` | 18098 | `groupNaughtyList` | same |
| `armorMolassesMarauderHelmet` | 18116 | `groupMolassesMarauder` | `@:DLC/ChristmasCosmetics/MolassesMarauder/...` |
| `armorMolassesMarauderOutfit` | 18136 | `groupMolassesMarauder` | same |
| `armorMolassesMarauderGloves` | 18153 | `groupMolassesMarauder` | same |
| `armorMolassesMarauderBoots` | 18170 | `groupMolassesMarauder` | same |
| `armorMolassesMarauder02Helmet` | 18187 | `groupMolassesMarauder` | `.../MolassesMarauder02Prefab.prefab` |
| `armorMolassesMarauder03Helmet` | 18207 | `groupMolassesMarauder` | `.../MolassesMarauder03Prefab.prefab` |
| `armorCreepyTheSnowmanHelmet` | 18228 | `groupCreepyTheSnowman` | `@:DLC/ChristmasCosmetics/CreepyTheSnowman/...` |
| `armorCreepyTheSnowmanOutfit` | 18248 | `groupCreepyTheSnowman` | same |
| `armorCreepyTheSnowmanGloves` | 18265 | `groupCreepyTheSnowman` | same |
| `armorCreepyTheSnowmanBoots` | 18282 | `groupCreepyTheSnowman` | same |
| `armorCreepyTheSnowman02Helmet` | 18299 | `groupCreepyTheSnowman` | `.../CreepyTheSnowman02Prefab.prefab` |
| `armorWatcher02Helmet` | 18623 | `groupWatcher` | `@:DLC/Watcher02Cosmetic/...` |

`armorWatcher02Helmet` is separate from the older Twitch item
`armorWatcherHelmet` (`items.xml:18603`, `@:TwitchDrops/Watcher/...`).
`recipes.xml`, `loot.xml`, `traders.xml`, `entityclasses.xml` and
`spawning.xml` are byte-identical, so these rows have no craft, loot, trader,
recipe or spawn entry; they enter play by entitlement/cosmetic only. Their
names are the `CosmeticSets` `ItemName` values in
[sdcs-character-gear.md](../content/sdcs-character-gear.md) §9.2.

`Localization.csv` adds 26 rows: the 16 item names, 3 UI set rows
(`armorCreepyTheSnowmanSet`, `armorMolassesMarauderSet`,
`armorNaughtyListSet`), and 7 keys with no matching item or ItemIcon in this
build (`armorBroadHeadsBoots`/`Gloves`/`Helmet`/`Outfit` at
`Localization.csv:12075`-`:12078`, `cosmeticCharacterPartyGirl` and
`...Look01`/`...Look02` at `:12351`-`:12353`). The install also adds 16 item
icons for the new armor rows and the DLC bundle
`Data/Addressables/Standalone/automatic_assets_dlc/watcher02cosmetic.bundle`.

## 7. Durability and degradation

Durability lives on `ItemValue.UseTimes` (a float counting uses **consumed**),
capped by `ItemClass` derived `MaxUseTimes` (base `MaxUseTimesBase` scaled by
quality and mods through `ModMaxUseTimes`). The exposed fraction is
`PercentUsesLeft = 1 - clamp01(UseTimes / MaxUseTimes)`, and
`get_PercentUsesLeft` (IL=17, `il/items-scratch/ItemValue.txt`) **short-
circuits to 1 when `MaxUseTimes <= 0`** (non-durable items: `ble.s` before
the division) - the trader sell price multiplies by this fraction, so a
worn tool sells for less and a non-durable item prices full.

**The `DegradationMax` XML value is the quality tier pair.** `get_MaxUseTimesBase`
(IL=25) reads the item's `passive_effect name="DegradationMax"` through
`EffectManager.GetValue`; in the stock items.xml the value is written as the
quality-tier pair `"min,max"` with `tier="1,6"` (tier == quality 1..6), so
MaxUseTimes lerps `min + (max-min) * (quality-1)/5` - the same lerp shape as
`TraderQualityMinMod/MaxMod`. Data scan (V3.2.0 items.xml): 133 items carry
the pair, 15 carry a single constant (no quality scaling; e.g.
`vehicleMinibikePlaceable` 2000, admin tools 9999), the rest have no
DegradationMax at all (non-durable; PercentUsesLeft stays 1). Examples:
`meleeToolRepairT0StoneAxe` 250,500; `meleeToolPickT2SteelPickaxe`
1000,2000; `meleeToolAxeT3Chainsaw` 2000,5000.

**`Equipment.CheckBreakUseItems` (IL=85)** is the armor break-on-use pass: it
zeroes `CurrentLowestDurability`, scans the equipment slots for the lowest
`PercentUsesLeft`, then for every slot whose `MaxUseTimesBreaksAfter` is set
with `UseTimes >= MaxUseTimes` calls `SetSlotItem(slot, empty, true)` - the
worn-out piece is cleared from the slot - and broadcasts the matching break
sound. `MaxUseTimesBreaksAfter` is the "breaks instead of just stops working"
flag (the `DegradationBreaksAfter` XML key).

**Chain bodies:** `get_MaxUseTimesBase()` (IL=25) is
`(int)GetValue(passive 8 DegradationMax, this, 0, null, null, itemClass tags)`
(the class's degradation cap through the passive; the `MaxUseTimesUI` read is
the same base without the mod scale). `get_MaxUseTimes()` (IL=5) =
`ModMaxUseTimes(MaxUseTimesBase, this)` (quality + installed mods applied).
`ModMaxUseTimes(value, iv)` (IL=24) multiplies the base by the
`DurabilityModifier` metadata when present (clamped to at least 1, no-op when
the base is ≤ 0). `get_MaxDurabilityModifier()` (IL=9) reads that metadata with
**1.0** as the default; `set_MaxDurabilityModifier(value)` (IL=13) removes the
metadata at exactly **1** and stores it otherwise.

- **Wear:** each qualifying use adds to `UseTimes` (melee/ranged via the attack
  path, consumables via `ItemActionEat.consume` through `EffectManager.GetValue`
  so perks and mods can reduce wear).
- **Break:** `HandleItemBreak` compares `UseTimes` against `MaxUseTimes`; at the
  cap the item is broken (it plays the `itembreak` sound and the tool stops
  functioning until repaired).
- **Repair vs degradation:** repairing resets `UseTimes` toward zero, but
  `HandleDegradation` shrinks the item's **maximum** durability each repair. It
  stores a `DurabilityModifier` in `ItemValue.Metadata`, subtracts
  `ItemMaxDegrationAmount` per repair, and floors it at `0.05`, so a repeatedly
  repaired item permanently loses headroom. When `ItemMaxDegrationAmount` is `0`
  the item never degrades.
- **Sandbox off switch:** `ItemValue.AdjustForSandboxOptions` (IL=7, and the
  null-guarding `ItemStack` wrapper IL=8) strips the `DurabilityModifier`
  metadata when perma-degradation is off
  (`EntityPlayerLocal.get_PermaDegrationOn`, IL=12: `DegradeOnDeathType`
  `MaxDurability`/`Both`, else `ItemAction.ItemMaxDegrationAmount > 0`), so a
  sandbox without degradation keeps every item at full durability headroom.

`Quality` (`u16`) drives `MaxUseTimes` and stat rolls; `Meta` (`u16`) is separate
scratch (magazine ammo for guns, state for other items). Both are packed in the
`ItemValue` body (§2), so durability and quality survive save/load and replicate
on the wire.

### 7.1 Combine station (V3.2.0)

Combine Station rework (V3.2.0): merging two worn items into one restored item
now goes through a button press and marks the result. The mechanics:

- `ItemValue.WasCombined` (V3.2.0 new) reads `Flags` bit 1; the wire byte at
  the old `Activated` position now carries the combined bit (§2 row 11). A
  combined item keeps its `cFlagsWasCombined` marker through save/load and
  replication.
- `ItemActionCombine` + the new `ItemActionEntryCombine` (V3.2.0 type) expose
  the combine as a context-menu action; `TEFeatureCombine` remains the TE
  backing the station.
- UI: `XUiC_CombineGrid` was reworked (V3.2.0): the `result` stack is shown
  with live durability/icon bindings and an explicit `btnCombine` button
  (previously the grid auto-combined). See `il/full-v3.2.0/_global/XUiC_CombineGrid.il.txt`.

**Which items the station accepts (verified, V3.1.0 IL).** The gate is
`ItemAction.RepairType`, and it is a **static** field: `ItemAction::.cctor`
(IL=22) sets it with `ldc.i4.3` / `stsfld RepairTypes ItemAction::RepairType`,
so it holds `ItemAction/RepairTypes.Both` (the enum is `None`, `RepairOnly`,
`CombineOnly`, `Both` in that order, `il/full-v3.1.0/_global/ItemAction_RepairTypes.il.txt`).
No item in `items.xml` states a `RepairType` property, so every action is
`Both` and `ItemValue.EqualsForMerging` and `ItemValue.MergeBest` take their
`CombineOnly`/`Both` branch. `ItemActionRepair/EnumRepairType` (`None`,
`Repair`, `Upgrade`) is a different enum, on the repair action's inventory
data, and is not this gate.

**The grid's own rule (verified, `XUiC_CombineGrid.Merge_SlotChangedEvent` IL=146,
`il/full-v3.1.0/_global/XUiC_CombineGrid.il.txt`).** With both merge slots
filled:

1. the two `ItemValue.type` values must be equal (`IL_0024`-`IL_004E`); a
   mismatch clears the result and shows `ttCombineSameItem`;
2. if **both** items carry mods, or **both** carry cosmetics, the grid shows
   `ttCombineRemoveMods` and leaves the result empty (`IL_00BD`-`IL_011B`);
3. `v1.EqualsForMerging(v2)` true (the same item at the same durability
   extreme with equal stats) shows `ttCombineSameItem` and no result
   (`IL_011E`-`IL_0125`);
4. otherwise the result is `v2.MergeBest` on a clone of `v1`
   (`IL_012A`-`IL_013A`) with `Meta` zeroed (`IL_019E`) and shown in the
   result slot.

So one modded plus one plain item combines (the donor's mods come across
through `MergeBest`), two modded items do not, and a pristine or a fully spent
pair is refused as "same item". The V3.1.0 grid carries no `WasCombined`
marker; that bit is the V3.2.0 rework above.

---

## 8. Items apply buffs and fire MinEvents

An item reaches two of the game's action frameworks.

**Buffs.** `ItemAction.getBuffActions` returns the action's `BuffActions` list
(buff names from XML), and `ExecuteBuffActions` applies them to a target: for each
name it looks up the `BuffClass`, rolls the proc chance through
`EffectManager.GetValue`, and on success calls
`target.Buffs.AddBuff(name, instigatorId, netSync=true, ..., duration=-1)`. That
is exactly the `EntityBuffs.AddBuff` entry point in
[`buffs.md`](../gameplay/buffs.md): the item is the instigator, and the add is network-synced
so observers see the buff. Consumables (`ItemActionEat`) apply their buffs the
same way on completion.

**MinEvents.** `ItemValue.FireEvent` (**IL=99**): base `ItemClass.Effects` (unless
the class is an `ItemClassModifier`), then magazine ammo `FireEvent` for the
selected ammo type on attack actions, then quality `Modifications[]` and
`CosmeticMods[]` recursion. Eat/attack paths populate
`EntityAlive.MinEventContext` with the acting `ItemValue` first. Controller and
trigger vocabulary: [`minevents.md`](../content/minevents.md) (including
`EffectManager.GetValue` stack order in §7.0).

```mermaid
flowchart LR
  USE["ItemAction use (attack / eat)"] --> BUF["ExecuteBuffActions"]
  BUF --> ADD["target.Buffs.AddBuff(netSync=true)"]
  ADD --> BDOC["EntityBuffs (buffs.md)"]
  USE --> FE["ItemValue.FireEvent(type, params)"]
  FE --> MEC["ItemClass.Effects : MinEffectController"]
  MEC --> MIN["MinEvent actions (stat mods, effects, buffs)"]
```

---

## 9. Dedicated relevance and residuals

- **Server-authoritative:** the packed `ItemValue` and its mutations (durability,
  ammo, quality, mods), damage resolution (`Hit`/`fireShot` behind `IsServer`),
  consumption (`ItemActionEat.consume`, `DecHoldingItem`), and buff/MinEvent
  application run on the authority. Container contents are client-serialized
  pushes since b18 (see "Inventory transactions"); the authority stores and
  applies them but no longer validates moves op by op. The held `ItemValue`,
  toolbelt, bag, and equipment serialize into the player profile
  ([`server-lifecycle.md`](../admin/server-lifecycle.md)) and replicate through the
  inventory and holding-item packages.
- **Client prediction:** the wielder client predicts the swing/shot locally for
  feel and renders muzzle flash, tracers, and the view model, then reconciles
  against the server result. On a headless server those render paths are skipped;
  the effect firing that is purely cosmetic (`ItemActionEffects`) is largely a
  client concern while the damage and state changes are not.
- **Content (residual):** `items.xml` and `item_modifiers.xml` (item definitions,
  action parameters, stack sizes, repair and degradation amounts, buff and ammo
  lists) are data parsed into `ItemClass`/`ItemAction`, not method-body IL.
- **Client-only (residual):** the `XUiC_*` inventory and character windows, item
  view models, icon generation, and the `ItemActionEntry*` radial UI commands are
  UI and rendering; the server never draws them.

---

## Inventory transactions (removed in V3.3.0)

The b10 server-authoritative transaction gate is gone. `TransactionalInventory`,
`InventoryTransaction`, `InventoryManager`,
`NetPackageInventoryTransactionRequest`, `NetPackageInventoryTransactionResponse`
and the `NetPackageInventoryData*` pair do not exist in b18 (verified: the types
are absent from `il/full-v3.3.0/`, and the `NetPackage` top-level count drops
195 -> 192 while 3 unrelated packages are added).

The replacement path is a client-serialized state push.
`NetPackagePlayerInventory.ProcessPackage` (IL=36, direction ToServer) copies
`inventoryData`, `bagData`, `equipmentData` and the drag item straight into
`ClientInfo.latestPlayerData` and sets `bModifiedSinceLastSave`; it does not
decode, hash, or compare them. `PlayerDataFile.ToPlayer` later applies the
blobs through `FromBlob` and `Inventory.ReadInto` / `Bag.ReadInto` /
`Equipment.ReadInto`, spilling anything that no longer fits on the ground.
`NetPackagePlayerEquipment.ProcessPackage` decodes its blob onto the targeted
entity. There is no per-operation source/destination validation left on this
path; a server that needs anti-dupe checks has to add them outside stock.

## Item net packages (extras)

`NetPackageItemDrop`, `NetPackageDropItemsContainer`, `NetPackageItemActionEffects`,
`NetPackageItemReload`, `NetPackagePickupBlock` ([protocol-packages.md](../network/protocol-packages.md) 6.21).

## Held entities (V3.1.0 Henpocalypse feature; unchanged on V3.2.0)

New item classes: `ItemClassHeldEntity` (base), `ItemClassWildChicken`. The
`ItemStackGrid` mentioned in this feature became the storage core in b18 (§6).
Grab activation lives on `EntityAlive` (`InitLocalActivationCommands` /
`OnEntityActivated("grab")`). Full feature state machine: [items.md](../gameplay/items.md)
(held-entity item types).

## ItemStack.Clone call-site triage (V3.2.0 b9)

**Owns:** stock IL census of who calls `ItemStack.Clone` (instance + array overloads),
so alloc work is attributed to real owners. Not an EfficientServer lever list
(that lives in optimizer docs).

**Status:** b9 census. `TransactionalInventory`, `InventoryOperation` and the
inventory transaction packages do not exist in b18, so those rows are
historical; the clone call count was not re-measured.

**Method:** `ItemStack.Clone()` IL=15 always allocates a new `ItemStack` and, when
`itemValue != null`, also `ItemValue.Clone()`. Array overload IL=35 allocates a new
array and clones each non-null entry (null → `ItemStack.Empty`).

**Xref (live ASM, 2026-08-06):** **162** call sites total.

| Bucket | Sites (approx) | Role |
|---|---:|---|
| Client UI (`XUi*` / `XUiC_*` / `XUiM_*`) | **56** | Stack widgets, equipment UI, craft queues; **not** headless dedi cost |
| Tile entities / TE features | Workstation 9, Collector 7, Forge 7, TEFeatureStorage 4, PowerRangedTrap 1, … | Server TE inventory mutations and stack moves |
| Inventory / bag / transactional | TransactionalInventory 6, Inventory 3, InventoryOperation 3, Bag 2 | Server inventory ops and absolute/relative sets |
| Net packages | NetPackagePlayerInventory 3, NetPackageItemDrop 1 | Wire setup copies before send |
| Loot / trader / quest / rewards | LootManager 2, TraderData 2-3, Quest 2, Reward* 2+2 | Loot open, trader copy, quest turn-in |
| Game events / actions | SequenceActions drop/remove/unload, ItemAction* entries | Scripted and use-item paths |
| Misc | GameManager 3, PlayerDataFile 2, Entity* drops, PreferenceTracker 4 | Save/load and entity drop content |

**Implications (stock facts for optim evidence):**

1. Roughly **one third** of Clone sites are client UI; Harmony on XUi will not move
   dedicated tick STW.
2. The dedicated-relevant mass is **TE storage + TransactionalInventory + bag/inventory
   ops + a few net Setup paths**, not a single hot loop.
3. Any clone-elimination lever must preserve identity semantics: many callers treat
   Clone as a defensive copy before mutate/send. Wrong sharing breaks TE and wire.
4. Pathfinder admission remains separate ([closed-gaps.md](../entities/closed-gaps.md) §3);
   Clone is not on the path enqueue path.

## ItemClass stack defaults, recipe sentinels, fuel time and the transaction wire (2026-08-06)

Status: **verified** against a full V3.1.0 b14 disassembly (2026-08-05 dump; line
numbers are from that dump; the tracked `il/` sets are the V3.2.0 corpus).

### Stack size

When an `<item>` has no `Stacknumber` property the stock default is **0x1f4 = 500**
(749087-749091, the else branch of the `DynamicProperties.ContainsKey("Stacknumber")`
test). `ItemClassBlock`'s ctor sets the same 500 default (682393).

`ItemClass::get_MaxCount` (674830-674858): if `HasQuality` **or** `!CanStack` it
returns `Stacknumber.Value` raw; otherwise it returns
`FastMin(FastRoundToInt(Stacknumber.Value * ItemClass::MaxStackSizeModifier),
0x7530 = 30000)`. `MaxStackSizeModifier` is a static float (674733) and the 30000
hard cap applies to every stackable item.

In the shipped `items.xml`: 1413 items, 254 with a direct `Stacknumber`, 1144 using
`Extends` (so the effective value is inherited, not absent).

### Recipe craft time sentinel

`Recipe` XML parse (1392695-1392710): when a `<recipe>` has no `craft_time`
attribute, `Recipe::craftingTime` is set to **-1**, a sentinel, not to any positive
default. 506 of the 630 stock recipes hit this branch.

### Workstation fuel

`TileEntityWorkstation::GetFuelTime` (1332283-1332301) returns
`ItemClass::GetFuelValue(itemStack.itemValue)` directly, i.e. the `items.xml`
`FuelValue` **is the burn time in seconds per fuel item**. It is called from
`HandleFuel` at 1331999.

### Item repair goes through the crafting queue

**`ItemActionRepair` (V3.2.0 b9)** is the repair-tool action driving that
path. `ExecuteAction` (IL=631) gates on: release-only, the `Delay` rate, the
hit distance (`cDigAndBuildDistance^2`), the passive-177 `twitch_no_attack`
gate, the TP-camera lock, and a **trader-area gate** (a valid hit inside a
`World.IsWithinTraderArea` cell is refused unless `SandboxUseTraderArea`);
release resets `bUseStarted` and `repairType`. For a block/terrain hit it
picks the repair type (Repair / Upgrade / Downgrade) and, for an **upgrade**,
`CanRemoveRequiredResource(data, blockValue)` (IL=106) checks the
`allowedUpgradeItems` / `restrictedUpgradeItems` filters against
`GetUpgradeItemName(block)`, parses the block's `UpgradeHitCount` and
`PropUpgradeBlockItemCount`, and requires that many of the upgrade item in
the toolbelt (`GetItemCount`) or bag (`Bag.GetItemCount`) - a plain repair
needs no resource. `GetRepairAmount` (IL=3) is a field read; the actual
repair/upgrade application funnels into the crafting queue
(`XUiC_CraftingWindowGroup.AddRepairItemToQueue`, below).

**`ItemActionExchangeBlock.ExecuteAction` (IL=82)** is the click-replace
action: press-only, rate-gated by `Delay` + `cBuildIntervall`; with a valid
block/terrain hit it reads `GetBlock(blockPos)` and, only when the cell
equals the configured `sourceblock`, stamps `lastUseTime` and
`SetBlockRPC(ref, targetBlock)` - the block type is swapped to the target
value (the action carries both) - then plays `soundStart` (or
`placeblock`) and `RightArmAnimationAttack = true`.

**`ItemActionMakeFertile.hitTheTarget(data, hitInfo, damageScale)`
(IL=175)** is the fertilize action: on a block/terrain hit whose material
`FertileLevel < 2` it delegates to the melee base (the cell is not fertile
soil); otherwise it picks the dominant axis (`|dx| > |dz|` -> forward, else
right), builds a `BlockChangeInfo` batch - the hit cell becomes the
`fertileBlock` at `MarchingCubes.DensityTerrain`, and the two cells along
that axis (when terrain with `FertileLevel >= 2`) become `adjacentBlock` at
`DensityTerrain / 3` - grants the local player
`Progression.AddLevelExp(fertileBlock.material.Experience, "_xpOther", 8,
true, true, -1, null)`, commits via `SetBlocksRPC`, and plays `soundEnd`.

**`ItemActionCollectWater.ExecuteAction` (IL=89)** is the water-fill
action: press-only; for an `ItemClassWaterContainer` the fill mass is
`max(0, MaxMass - Meta)` (default 19500) and a remaining capacity under 195
returns; the one-shot latch (`lastUseTime == 0`) raycasts the player's
`HitInfo` ray (`Voxel.Raycast(world, ray, cDigAndBuildDistance, 16, 4095,
0)`) and, when the hit cell's `WaterValue.HasMass()`, stamps `lastUseTime`,
stores `targetPosition` + `targetMass` on the action data, and starts the
`RightArmAnimationUse` - the actual fill completes in `OnHoldingUpdate`.

**`ItemActionDumpWater.ExecuteAction` (IL=118)** is the empty-container
action: press-only, requires an `ItemClassWaterContainer` (else logs
`Cannot dump water as item is not a WaterContainer`), `Meta >= 195`, and the
one-shot latch; it raycasts the `HitInfo` ray
(`Voxel.Raycast(world, ray, cDigAndBuildDistance, -555266061, 4095, 0)`),
resolves the dump cell via `TryFindDumpPosition`, and gates on the
**trader area** (`IsWithinTraderArea` + `!SandboxUseTraderArea`) and the
**land claim** (`GetLandClaimOwner(pos, playerData) == 3` -> the
`ttCannotUseAtThisTime` tooltip), then latches `lastUseTime` +
`RightArmAnimationUse`; the water is written back in `OnHoldingUpdate`.

**`ItemClass.OnConvertToBlockValue(iv, blueprintBV)` (V3.2.0 b9)** is the
item->placed-block state carrier: the base (IL=2) returns the blueprint
value unchanged; `ItemClassTorch` (IL=20) packs the item's `UseTimes` into
the placed block's `meta = UseTimes & 15` and `meta2 = (UseTimes >> 4) &
15` - the torch's burn state survives placement (this is the conversion
`ItemActionPlaceAsBlock` calls with its `blockToPlace`).

**Small action leaves (V3.2.0 b9):** `ItemActionActivate.ExecuteAction`
(IL=79) is press-only + `Delay` + the passive-177 twitch gate, plays
`soundStart`, and calls `holdingItem.OnHoldingItemActivated(
holdingItemData)` - the per-class activation hook (flashlight/candle
toggles). `ItemActionZoom.ExecuteAction` (IL=103) is the aim toggle:
`IsAimingGunPossible()` on press, with local-player camera gates
(`IsCameraAttachedToPlayerOrScope` + first-person) before the zoom state
flips - client-camera work, with the server seeing only the aim flag.

**`ItemActionSpawnEntity.Spawn` (IL=61)** is the entity-spawn action (the
spawn-entity weapons): gated on `IsAttackValid`, it positions the spawn at
`headPosition + qrotation * entityOffset` (the configured offset rotated by
the holder), resolves `EntityClass.GetId(entityToSpawn)`, and
`EntityFactory.CreateEntity(id, pos, (0, rotation.y, 0))` with
`SetSpawnerSource(2)` before `world.SpawnEntityInWorld`; an `EntityAlive`
spawn takes over the holder's attack target
(`SetAttackTarget(holder.GetAttackTarget(), 600)`) and the `soundAttack`
plays.

**`ItemActionTerrainTool` (V3.2.0 b9)** is the terrain-sculpt tool
(dig/flatten): `ExecuteAction` (IL=46) latches `bActivated` +
`activateTime` on press and forwards `GameManager.ItemActionEffectsServer
(entityId, slotIdx, actionIdx, 1, zero, zero, 0)` (0 on release) - the
server-side terrain mutation runs off that call (the `GrowTerrain` / dig
family), driven by the hold duration. `GetRange` (IL=2) is a fixed **20**;
`GetInitialMeta` completes the surface.

The UI path at 1413451 sets `Recipe::craftingTime = ItemClass.RepairTime.Value *
count`, re-runs it through `EffectManager::GetValue` with `PassiveEffects 90`
(crafting time) and `PassiveEffects 101` for the count, and finally calls
`XUiC_CraftingWindowGroup::AddRepairItemToQueue(craftingTime, itemValue.Clone(),
count)`. That is what fills a `RecipeQueueItem`'s `RepairItem` slot.

### NetPackageInventoryTransactionRequest has no body of its own

Removed in b18 with the rest of the transaction system (see "Inventory
transactions" above); the b10 layout is kept here as history.

`NetPackageInventoryTransactionRequest` (823005-823102): `read()` is
`InventoryTransaction::Read(BinaryReader)` and `write()` is
`InventoryTransaction::Write`. `PackageDirection` = 1 (ToServer). `ProcessPackage`
calls `InventoryManager::TransactionRequestServer(tx, sender.entityId)`.

`InventoryTransaction::Write` (614000-614087) emits:

```text
i32 inventoryOps count
  per entry:
    Guid TransactionalInventory.Key   (StreamUtils::Write)
    i32  InitialHash
    i32  FinalHash
    i32  opCount
    opCount x InventoryOperation::Write
```

`NetPackageInventoryTransactionResponse::read` (823186+) is
`bool success | i32 count | per entry: Guid (StreamUtils::ReadGuid) |
bool hasStacks | ItemStack::ReadArray`.

The client half of the loop: `InventoryManager::TransactionRequestLocal`
(612874-612917) applies the transaction locally with the `secretToken`, and on
success sends `NetPackageInventoryTransactionRequest` to the server; on failure it
closes the window. Callers are `TransactionalInventory::TrySetItem` /
`TryRemoveItem` (624627, 624667, 624779).
`InventoryManager::RequestInventoryFromServer` (613064) is client-only and takes a
`TransactionalInventory` / KeyHashPair; `ReadInventory` (613124-613223) refuses on
the server while the target is locked (`LockManager::IsLockedServer`) and refuses a
client-supplied token, then calls `TransactionalInventory::UpdateInventory` and
`CreateInventory`.

---

### V3.5.0 b16 item code delta

- **Launcher and bow family.** `ItemActionLauncher::StartHolding` shrinks 41 to
  26 IL (`il/full-v3.5.0/_global/ItemActionLauncher.il.txt:17`): it resolves the
  missing `projectileJointT` from the item model through
  `Extensions.FindInChilds(model, "ProjectileJoint", false)` and calls the new
  `TryToAddProjectiles` (IL=40, `:57`) instead of checking the item metadata; the
  new `OnHoldingUpdate` (IL=10, `:45`) drives projectile updates.
  `ItemActionCatapult::OnHoldingUpdate` (IL=19,
  `il/full-v3.5.0/_global/ItemActionCatapult.il.txt:338`) delegates to the launcher
  path. Projectile wire fields and `ExecuteAction` are unchanged.
- **Toolbelt usage instrumentation.** `Inventory` adds `RemoveItemFromSlotAndLog`
  (IL=65, `il/full-v3.5.0/_global/Inventory.il.txt:224`) and
  `IsVariantHelperShapeChange` (IL=14, `:393`); `LogToolBeltUsageEvent` grows 478
  to 609 IL (`:409`) and `ToolBeltChangeType` / `SuppressToolBeltUsageLog` track
  change types. `ItemActionEat::consume` (IL=163, `il/full-v3.5.0/_global/ItemActionEat.il.txt:670`)
  and `ExecuteInstantAction` (IL=192, `:404`) set `RemovedConsumedStack`; the
  `ToolBeltUsageEventData/ChangeTypes` enum and stats payload are in
  [server-lifecycle.md](../admin/server-lifecycle.md) §7.2b. The toolbelt is still
  gated on `EntityPlayerLocal` for the analytics send; consumption behavior itself
  is the same stack/UseTimes path.

### V3.5.0 b16 armor scrapping and workstation/campfire consumption

- **Armor scrapping updates the source grid in real time.**
  `ItemActionEntryScrap::OnActivated` grows 210 to 244 IL
  (`il/full-v3.5.0/_global/ItemActionEntryScrap.il.txt:22`). After subtracting
  the consumed count it resolves the backing grid through the new
  `XUiC_ItemStack::get_Source()` (IL=54,
  `il/full-v3.5.0/_global/XUiC_ItemStack.il.txt:4655`), then writes the
  remainder with `Inventory::SetItem` for the ToolBelt (or `ItemStackGrid::SetItem`
  for backpack/bag), with the old `IItemStackController::set_ItemStack(Clone())`
  kept only as the fallback when no source grid exists
  (`ItemActionEntryScrap.il.txt:224-262`, IL_022B-IL_0297). V3.4.0 only set the
  controller's own `ItemStack` (`old il/full-v3.4.0/_global/ItemActionEntryScrap.il.txt:213-235`),
  so an armor item scraped in the inventory UI left the real grid stale until
  the window refreshed.
- **Items are consumed from a workstation/campfire grid.** Campfire is a
  `BlockCampfire : BlockWorkstation` (`il/full-v3.5.0/_global/BlockCampfire.il.txt:2-7`),
  so it uses `TileEntityWorkstation` and `XUiC_WorkstationGrid`, whose
  `get_StackLocation` returns `7` (IL=2,
  `il/full-v3.5.0/_global/XUiC_WorkstationGrid.il.txt:10-12`). `XUiC_ItemStack::get_Source()`
  has no case for location `7` and returns null (`XUiC_ItemStack.il.txt:4655-4709`),
  so the use-item coroutine now checks `StackLocationTypes` 7 when the source is
  null, clones the stack, decrements the slot count in place, wraps the single
  item in a temporary `ItemStackGrid`, and runs
  `Inventory::SimulateActionExecution` against it
  (`il/full-v3.5.0/_global/ItemActionEntryUse___c__DisplayClass6_0___OnActivated_g__UseItemWithAnimationCoroutine_0_d.il.txt:48-132`,
  calls at `:48`, `:99`, `:122`). `XUiC_ItemActionList::AddActionActions` (IL=184,
  `il/full-v3.5.0/_global/XUiC_ItemActionList.il.txt:1056`) also filters the
  use action for a workstation grid unless `ItemAction.UseAnimation` is set.
  `ItemActionEat::consume` / `ExecuteInstantAction` keep the same stack and
  buff behavior; their changes are ToolBelt analytics fields.

---

## Related docs

| Doc | Role |
|---|---|
| [buffs.md](../gameplay/buffs.md) | `EntityBuffs.AddBuff`, the target of an item's `ExecuteBuffActions` |
| [minevents.md](../content/minevents.md) | The MinEvent controller and action contract an item fires via `ItemValue.FireEvent` |
| [protocol-packages.md](../network/protocol-packages.md) | `NetPackageHoldingItem`, `NetPackagePlayerInventory`, and `ItemStack`/`ItemValue` on the wire |
| [tile-entities-power.md](../gameplay/tile-entities-power.md) | Workstations and forges that craft items and hold item inventories |
| [game-events.md](../content/game-events.md) | The scripted-event engine (distinct from the item-side MinEvent controller) |
| [server-lifecycle.md](../admin/server-lifecycle.md) | Where a player's items (toolbelt, bag, equipment) persist |
| [full-surface.md](../meta/full-surface.md) | Where the item family sits in the whole-assembly map |
| [re-methodology.md](../meta/re-methodology.md) | How this was reversed |

**Leaf catalog:** every instance is enumerated in [`../inventories/item-actions.md`](../inventories/item-actions.md) (the 38 `ItemAction` leaves).

## Item leaf types (action-data, armor, world)

Per-leaf narration for the remaining item-family leaves: four concrete
runtime-state (`ItemActionData`) subclasses from section 4.1, the armor item
class, and two small support types. Each action-data leaf is nested inside its
owning action and instantiated by that action's
`CreateModifierData(ItemInventoryData, actionIdx)` (section 4).

| Leaf | Base | Owner | Extra runtime state and role |
|---|---|---|---|
| `ItemActionDataVomit` | `ItemActionDataLauncher` | `ItemActionVomit` | The AI vomit/spit projectile attack (cop-style). Adds telegraph state: `warningTime`, `numWarningsPlayed`, `numVomits`, `bAttackStarted`, `isActive`. `ExecuteAction` plays randomized warning sounds (`Entity.PlayOneShot`, `GameRandom` timing) before flagging the attack started, then counts vomits until `resetAttack`. Runs server-side for AI wielders. |
| `ItemActionDynamicData` | `ItemActionAttackData` | `ItemActionDynamic` | Animation-driven melee sweep state: the cast `ray`/`rayStartPos`, `alreadyHitEnts`/`alreadyHitBlocks`/`alreadyHitProps` dedupe lists so one swing damages each target once, `lastWeaponHeadPosition` for the sweep trace, `IsHarvesting`, `attackTime`, plus a `CollisionParticleController` for water splashes (client cosmetic). Animator states (`AnimatorMeleeAttackState`, `AnimatorStateRaycast`) feed it into `ItemActionDynamic.Raycast`/`GrazeCast`. |
| `ItemActionDynamicMeleeData` | `ItemActionDynamicData` | `ItemActionDynamicMelee` | Adds the player swing phase machine: `StaminaUsage`, `Attacking`, `HasReleased`, `HasFinished`; consumed by `canStartAttack`, `hitTarget`, and `harvestOnCompletion` (section 4.2's dynamic melee). |
| `ItemActionReplaceBlockData` | `ItemActionDataRanged` | `ItemActionReplaceBlock` | Block replace/paint tool state: a `Nullable<BlockValue>` target block, `TextureFullArray PaintTextures`, `Density`, and `EnumReplaceMode`/`EnumReplacePaintMode`. `fireShotLater`/`replace` walk the `ChunkCluster` and emit one `BlockChangeInfo` per block via `replaceSingleBlock`, so the world edit itself is server-authoritative. |

The non-action leaves:

- **`ItemClassArmor`** (base `ItemClass`): the armor/clothing item class. `Init`
  parses `EquipSlot` (an `EquipmentSlots` enum via `EnumUtils.Parse`),
  `ArmorGroup`, `IsCosmetic` (with a `CosmeticID`), `KeepOnDeath`,
  `AllowUnEquip`, `AutoEquip`, and `ReplaceByTag` from the item's
  `DynamicProperties`; `CanEquip` and `KeepOnDeath` gate slot placement in the
  `Equipment` container (section 6) and death-drop behavior.
- **`ItemId`** (struct, nested `AIDirectorPlayerInventory/ItemId`): a compact
  `(id, count)` pair whose `Read`/`Write` serialize both fields as `Int16`
  (`kNetworkSize`). It is the AI director's tracked-item record, built by
  `TrackedItemsFromBag`/`TrackedItemsFromInventory` and compared
  order-independently to detect inventory changes
  ([aidirector.md](../entities/aidirector.md)). Not the general item id, which lives in
  `ItemValue.type` (section 2).
- **`ItemWorldData`** (base `Object`): the context object for an item dropped
  into the world; holds `gameManager`, `world`, the backing `EntityItem`, and
  `belongsEntityId` (the dropper). Created by `ItemClass.CreateWorldData` in
  `EntityItem.PostInit` and threaded through the `ItemClass.OnDroppedUpdate`,
  `OnDamagedByExplosion`, and `OnMeshCreated` hooks, letting an `ItemClass`
  customize its dropped-entity behavior.

**Catalogued-leaf index (narrated for the coverage census):**

| Leaf | base | key methods |
|---|---|---|
| `InventoryBase` | Object |  |
| `InventoryOperation` | Object | Read, Write, CreateSetRelative, CreateSetAbsolute |
| `ItemActionAttachment` | ItemAction | ExecuteAction |
| `ItemActionBailLiquid` | ItemAction | ExecuteAction, OnHoldingUpdate, IsActionRunning, CreateModifierData |
| `ItemActionDataCatapult` |  |  |
| `ItemActionDataSpawnEntity` |  |  |
| `ItemActionDataZoom` |  |  |

**Server-relevant classified leaves (re-narrated for the coverage census):**

| Leaf | base | key methods |
|---|---|---|
| `ItemActionEntryAssemble` | BaseItemActionEntry | OnActivated, RefreshEnabled, setWindowsDirty |
| `ItemActionEntryCraft` | BaseItemActionEntry | OnActivated, hasItems, RefreshEnabled |
| `ItemActionEntryDrop` | BaseItemActionEntry | OnActivated, RefreshEnabled, OnDisabledActivate |
| `ItemActionEntryEquip` | BaseItemActionEntry | OnActivated, RefreshEnabled |
| `ItemActionEntryFavorite` | BaseItemActionEntry | OnActivated |
| `ItemActionEntryMarkdown` | BaseItemActionEntry | OnActivated |
| `ItemActionEntryMarkup` | BaseItemActionEntry | OnActivated |
| `ItemActionEntryPurchase` | BaseItemActionEntry | OnActivated, RefreshEnabled, refreshBinding |
| `ItemActionEntryRecipes` | BaseItemActionEntry | OnActivated, RefreshEnabled |
| `ItemActionEntryRepair` | BaseItemActionEntry | OnActivated, RefreshEnabled, OnDisabledActivate |
| `ItemActionEntryResetPrice` | BaseItemActionEntry | OnActivated |
| `ItemActionEntryScrap` | BaseItemActionEntry | OnActivated, HandleRemoveAmmo, ItemStackController_TimeIntervalElapsedEvent |
| `ItemActionEntrySell` | BaseItemActionEntry | OnActivated, RefreshEnabled, OnDisabledActivate |
| `ItemActionEntryShowChallenge` | BaseItemActionEntry | OnActivated, RefreshEnabled |
| `ItemActionEntryShowCosmetics` | BaseItemActionEntry | OnActivated, RefreshEnabled |
| `ItemActionEntryShowPerk` | BaseItemActionEntry | OnActivated, RefreshEnabled |
| `ItemActionEntryTake` | BaseItemActionEntry | getItemStack, RefreshEnabled, OnActivated |
| `ItemActionEntryTrackRecipe` | BaseItemActionEntry | OnActivated |
| `ItemActionEntryWear` | BaseItemActionEntry | OnActivated |
| `ItemDisplayEntry` | Object |  |
| `ItemStackExtensions` | Object | GetArrayHashCode |

## Changelog

- **2026-12-21:** V3.5.0 b16 item code delta: `ItemActionLauncher.StartHolding` IL=26 / `TryToAddProjectiles` IL=40 / `OnHoldingUpdate` IL=10 and `ItemActionCatapult.OnHoldingUpdate` IL=19; `Inventory.LogToolBeltUsageEvent` IL=609, `RemoveItemFromSlotAndLog` IL=65, `ItemActionEat.consume` IL=163 / `ExecuteInstantAction` IL=192 set ToolBelt change types. IL anchors in the V3.5.0 item code delta section.

- **2026-12-21:** V3.5.0 b16 data rows: 16 new SDCS cosmetic armor items at
  `items.xml:18045`-`:18317` and `:18623`-`:18639` (NaughtyList,
  MolassesMarauder, CreepyTheSnowman, Watcher02), no existing item property
  changed; `Localization.csv` adds 26 rows including 7 keys without item
  rows. Entitlement-only, no recipe/loot/trader/spawn entry.
- **2026-11-05:** V3.4.0 b10 data rows: `drugSteroids` and `foodChickenNuggets`
  print `dCarryCapacity` 96 (items.xml:19710, :20843); eight SDCS cosmetic
  armors added at items.xml:17903-18042, entitlement-only; the three knuckles
  items add `onSelfChangedView` left-knuckle parts (items.xml:5171-5172,
  :5321-5322, :5444-5445); `ItemValue.Read` and the `Equipment` cosmetic
  readers changed body without a layout change, and `ItemStackGrid` gains
  `IsSlotLocked`.
- **2026-11-01:** Gun spread re-read on V3.3.0: `updateAccuracy` eases with
  `exp(-9.1 * Clamp01(passive 13, base 0.1) * Clamp01(dt))`, and `onHoldingEntityFired`
  (IL=74) blooms `lastAccuracy` by `IncrementalSpreadMultiplier` (14) and caps it at 5 (§4.2).
- **2026-11-01:** Melee attack rate re-read on V3.3.0: `canStartAttack`
  (IL=198) and `OnHoldingUpdate` (IL=144) both use
  `60 / GetValue(AttacksPerMinute = 18, itemValue, 60, ..., primary|ItemTags)`
  plus a fixed `0.1` s before the next swing, and the stone shovel's `base_set`
  is 50 (§4.2).
- **2026-11-01:** Reload re-read on V3.3.0: there is no reload timer in the
  item data. `AnimatorRangedReloadState` fires `onReloadStart` / `onReloadUpdate`
  / `onReloadStop` (58/59/60) and its state exit is the only
  `ItemActionRanged.CompleteReload` call site; passive 102
  (`ReloadSpeedMultiplier`) is evaluated with base 1 by both avatar controllers
  and written to the animator's `reloadSpeed` parameter, so it scales the reload
  clip (§4.2). The clip length and the parameter binding are in the asset
  bundles, not the assembly.
- **2026-11-01:** `ItemActionRanged.OnHoldingUpdate` re-read on V3.3.0: the shot
  delay is `60 / GetValue(RoundsPerMinute = 17, itemValue, 60 / Delay)`, so the
  item's `RoundsPerMinute` is the rate and the default comes from the action's
  `Delay` property (§4.2).
- **2026-10-24:** V3.3.0 b18 re-read of the item container model. `ItemStackGrid`
  rewritten into the storage and save/wire core (§6; version-2 grid, locks,
  preferences, worldTimeTouched, playerOwned); `Hand` + `HoldingMode` replace
  the `Inventory` held-item fields and `HeldItemState` (§5); `Inventory`,
  `Bag` and `Equipment` are grid wrappers, `Equipment` is 13 slots with
  `Backpack=12` and `EquipmentSlotType` (§6); toolbelt slots come from `toolbelt.xml`
  (§5); containers move over three blobs and the b10 transaction system is
  removed ("Inventory transactions"); `items.xml` gains the backpack and
  DLC cosmetic items, `progression.xml` gains `craftingBackpack`.
- **2026-08-28:** V3.2.0: ItemValue.Activated byte -> Flags bitfield (bit0 activated, bit1 WasCombined; wire-compatible); §7.1 combine-station section added (ItemActionEntryCombine, XUiC_CombineGrid rework, TEFeatureCombine).
- **2026-08-25:** passive value curves pinned (PassiveEffect.il.txt): ModValue
  (IL=796) walks the curve segments from the top and piecewise-linearly
  interpolates between (Levels[i-1], Values[i-1]) and (Levels[i], Values[i])
  via Mathf.Lerp on the level fraction when `InLevelRange(_level, l_prev,
  l_cur)` (`_level >= min && _level <= max`); a level outside every segment
  applies nothing, and single-value curves apply only when
  `floor(level) == floor(Levels[0])`. The item effect level is the raw
  `ItemValue.Quality` (EffectManager.GetValue IL_0393-IL_0398, passed as the
  level into MinEffectController.ModifyValue). The XML comma-split Levels
  derivation is not in the corpus (parser not dumped); the empirical pattern
  (armorPreacherOutfit 6-value `.02,.04,.06,.08,.1,.15` = per-quality values;
  the standard armor sets' 2-value `8,12.3` must span Q1..Q6) pins the
  zdtd implementation as value[0] = Q1, value[n-1] = Q6, linearly scaled.
  **Update 2026-08-25:** progression.xml rows carry the anchors explicitly -
  640/649 passive rows use `level="1,5" value="2,10"` pairs (value[i] sits at
  level[i], piecewise-linear, out-of-range applies nothing); buffs.xml (8
  rows) and items.xml (1 row) use the same form. Armor resist rows carry no
  `level=` attr, so the Q1..Q6 scaled-implicit reading stands for them.
- 

- **2026-08-23:** §7 durability: DegradationMax passive value is the quality-tier
  pair "min,max" (tier 1..6 = quality; MaxUseTimes lerps like
  TraderQualityMinMod/MaxMod; stock items.xml scan: 133 pairs + 15 single
  constants, stone axe 250,500, chainsaw 2000,5000); get_PercentUsesLeft
  (IL=17) short-circuits to 1 when MaxUseTimes <= 0 (non-durable items price
  full; worn items sell for less via GetSellPrice).
- **2026-08-11:** Transaction/repair IL re-verified: ItemValue.FireEvent IL=107, ForceUnlockByPlayer IL=11, InventoryTransaction.Apply IL=126, ItemStack.Clone IL=15/35, ItemActionRepair.ExecuteAction IL=631, CanRemoveRequiredResource IL=106, GetRepairAmount IL=3, ExchangeBlock.ExecuteAction IL=82, MakeFertile.hitTheTarget IL=175, CollectWater.ExecuteAction IL=89, DumpWater.ExecuteAction IL=118, OnConvertToBlockValue IL=2 (Torch IL=20), Activate.ExecuteAction IL=79, Zoom.ExecuteAction IL=103, SpawnEntity.Spawn IL=61, TerrainTool.ExecuteAction IL=46 / GetRange IL=2.
- **2026-08-11:** Armor/AddItem IL re-verified: GetArmorGroupLowestQuality IL=13, HasAnyItems IL=22, ResetArmorGroups IL=51, AddArmorGroup IL=36, Inventory.AddItem IL=121/5, AddItemAtSlot IL=84, TryTakeItem IL=83, CanTakeItem IL=37, CanStackNoEmpty IL=24, ReturnItem IL=36, PreferredItemSlot IL=23, GetSlotWithItemValue IL=25, UsingBareHand IL=6, GetBareHandItemValue IL=3, DecItem IL=132, clearSlotByIndex IL=41, CheckBreakUseItems IL=85.
- **2026-08-11:** Durability chain IL re-verified: get_MaxUseTimesBase IL=25, get_MaxUseTimes IL=5, ModMaxUseTimes IL=24, get/set_MaxDurabilityModifier IL=9/13, AdjustForSandboxOptions IL=7 (ItemValue) / IL=8 (ItemStack), get_PermaDegrationOn IL=12 (exact).
- **2026-08-11:** Equipment IL re-verified: ApplyTempCosmeticSlot IL=24, ClearTempCosmeticSlot IL=7, FireEventsForChangedSlots IL=137, ModifyValue IL=39, updateInsulation IL=32, DropItems IL=31, GetTotalInsulation/GetTotalWaterproof IL=3, SetSlotItem IL=191, SetSlotItemRaw IL=13, SetCosmeticSlot IL=50/72, DropItemOnGround IL=21 (exact).
- **2026-08-11:** Inventory slot IL re-verified: SetItem IL=166/9, notifyListeners IL=24, GetItem IL=6, GetItemStack IL=6, GetItemInSlot IL=15, GetItemDataInSlot IL=14, GetItemCount IL=5/92/86, XUiM_PlayerInventory.GetItemCount IL=19 (exact).
- **2026-08-11:** Held-slot IL re-verified: get_holdingItemIdx IL=3, get_holdingItem IL=20, get_holdingItemItemValue IL=16, get_holdingItemStack IL=17, get_holdingItemData IL=23, IsHoldingGun IL=9, get_INVENTORY_SLOTS IL=5, get_PUBLIC_SLOTS IL=11, get_DUMMY_SLOT_IDX IL=5, ForceHoldingItemUpdate IL=91 (exact).
- **2026-08-11:** Container IL re-verified: Inventory GetSlotCount IL=5, GetSlotsWithBlock IL=60, IsHoldingBlock IL=9, PerformActionOnSlots IL=21, ModifyValue IL=29, DecItem IL=132; Equipment GetSlotCount IL=5, GetSlotItem IL=13, GetSlotItemOrNone IL=19, PerformActionOnSlots IL=24; Bag TryStackItem IL=75, ReadInto IL=93, get_SlotCount IL=10, onBackpackChanged IL=8, DecItem IL=120, CanStack IL=31, CanStackNoEmpty IL=26, CanTakeItem IL=33, GetUsedSlotCount IL=28, IsEmpty IL=24, AddItem IL=21, Clear IL=24, GetItemCount IL=68/75, Clone IL=31 (exact).
- **2026-08-11:** Dynamic-melee IL re-verified: Raycast IL=203, hitTarget IL=454, Eat.consume IL=154, ExecuteInstantAction: Eat IL=179, OpenBundle IL=493, OpenLootBundle IL=183, Quest IL=87, GetDamageEntity IL=52 / GetDamageBlock IL=70 (ItemActionAttack), createItemInventoryData IL=7, CanPlaceInContainer IL=2, HandleSandboxTechType IL=21 (exact).
- **2026-08-11:** Inventory IL re-verified: updateHoldingItem IL=172, ShowHeldItem IL=19, HoldingItemHasChanged IL=51, SimulateActionExecution IL=15 + MoveNext IL=277 + HandleComplete IL=43, setHeldItemByIndex IL=132, SetHoldingItemIdx IL=5 / NoHolsterTime IL=5, DecHoldingItem IL=45, GetBestQuickSwapSlot IL=50 (exact).
- **2026-08-11:** Catapult/launcher IL re-verified: ItemActionCatapult.ExecuteAction IL=163, GetStrainPercent IL=10, CanReload IL=15, ItemActionLauncher.fireShot IL=5, instantiateProjectile IL=136, ItemActionEffects IL=72, ProjectileMoveScript.Fire IL=236, FixedUpdate IL=196, SetState IL=33, checkCollision IL=616, TryCollect IL=40, ItemActionProjectile.ReadFrom IL=51.
- **2026-08-11:** Ammo/dynamic-melee IL re-verified: GetMaxAmmoCount IL=25, checkAmmo IL=12, HasInfiniteAmmo IL=24, GetBurstCount IL=23, IsAmmoUsableUnderwater IL=19, requestReload IL=12, isJammed IL=5, ThrownWeapon.ExecuteAction IL=117 / instantiateProjectile IL=122 / throwAway IL=96, DynamicMelee.ExecuteAction IL=210, canStartAttack IL=198, canContinueAttack IL=5, SetAttackFinished IL=53, GameUtils.HarvestOnAttack IL=623, collectHarvestedItem IL=138 (exact).
- **2026-08-11:** Config-tail IL re-verified: Quest.ReadFrom IL=49, Repair IL=43, UseOther IL=57, MakeFertile IL=66, ExchangeBlock IL=55, SpawnEntity IL=34 (exact).
- **2026-08-11:** Reload/accuracy IL re-verified: ConsumeAmmo IL=9, loadNewAmmunition IL=20, CompleteReload IL=176 (corrected from stale 178), CanReload IL=93, CancelReload IL=57, EntityPlayer.IsReloadCancelled IL=36, InvokeTeleportDelegates IL=8, IsSavedToNetwork IL=2, updateAccuracy IL=175, AccuracyExpDecay IL=29, getDirectionRandomOffset IL=86, ItemActionEat.NeedPrompt IL=13 / IsValidConditions IL=94 / PercentDone IL=24 (exact).
- **2026-08-11:** Melee/action IL re-verified: ItemActionMelee.ExecuteAction IL=116, GetExecuteActionTarget IL=152, GetCrosshairType IL=9, ItemActionCancel.ExecuteAction IL=26, ExchangeItem.ExecuteAction IL=75 / isFocusingBlock IL=29 / OnHoldingUpdate IL=93 / ReadFrom IL=83, DisconnectPower.ExecuteAction IL=19 / IsActionRunning IL=25 / OnHoldingUpdate IL=193 / GetPoweredBlock IL=99, UseOther.CanExecute IL=102 / ExecuteAction IL=287, TextureBlock.getUserData IL=51, ChannelMask IncludesChannel IL=11 / ToggleChannel IL=19 / SetExclusiveChannel IL=8 (exact).
- **2026-08-11:** ReadFrom IL re-verified: base ItemAction IL=107, Attack IL=482, Ranged IL=126, Eat IL=152, Dynamic IL=495, ThrownWeapon IL=162, OpenBundle IL=191, GainSkill IL=53, LearnRecipe IL=75 (exact).
- **2026-08-11:** Ranged leaves IL re-verified: SetAmmoType IL=55, NotReloadCancelled IL=10, ResetBurstShot IL=10, ResetOldAccuracy IL=3, setSelectedAmmoById IL=28, get_aiBurstShot IL=3 (exact).
- **2026-08-11:** Painting IL re-verified: getHitBlockFace IL=222, paintBlock IL=88, getParentBlock IL=28, checkBlockCanBePainted IL=23, paintFace IL=48, decreaseAmmo IL=76, floodFill IL=207, CopyTextureFromWorld IL=91, CopyBlockFromWorld IL=81, SetupRadial IL=149, handleRadialCommand IL=182, getCurrentPaintIdx IL=16, ProjectVectorOnPlane IL=8 (exact).
- **2026-08-11:** Attack leaves IL re-verified: StaminaModifier IL=2, get_Hitmask IL=3, ShowAmmoInUI IL=5, GetItemValueActionInfo IL=77, getOverlayData IL=51, HasRadial IL=11, radialValidTest IL=34, showGunFire IL=1 (exact).
- **2026-08-11:** Subclass Init IL re-verified: ItemClassBlock IL=56, ItemClassArmor IL=61, ItemClassTimeBomb IL=62, ItemClassWaterContainer IL=32, ItemClassHeldEntity IL=99, ItemClassWildChicken IL=21, TimeBomb.OnDroppedUpdate IL=188 / OnHoldingItemActivated IL=82, ItemActionAttack difficultyModifier IL=44 / DegradationModifier IL=14 / calculateHarvestToolDamageBonus IL=43, EntityPlayer.GetBlockDamageScale IL=6 (exact).
- **2026-08-11:** Ranged IL re-verified: CreateModifierData IL=4, GetItemActionInSlot IL=32, GetItemActionDataInSlot IL=18, fireShot IL=482, TryExecuteAction IL=562, triggerReleased IL=33, GetIdealRangeForAI IL=23, getDamageBlock IL=12, getDamageEntity IL=11, GetReloadFlags IL=147, CycleAmmoType IL=85, SwapSelectedAmmo IL=41, SwapAmmoType IL=149, removeCurrentlyLoadedAmmunition IL=137 (exact).
- **2026-08-11:** ItemClass/loader IL re-verified: ctor IL=181, GetHoldingPrimary/Secondary IL=6, parseItem IL=772 (classes) / IL=725 (mods), ParseModifier IL=63, InitStatic IL=24, AutoCalcWeight IL=195, AutoCalcEcoVal IL=148, CalculateTechType IL=50, SetCanDrop IL=4, FindGSStat IL=90, AddGSStats IL=100, SetId IL=12, SetActivated IL=10, CheckKeys IL=1, OnPlacedAsCatalyst IL=1 (HeldEntity IL=19), CleanupHoldingActions IL=27, GetItemsAndBlocks IL=184, CanRepair IL=37, CanCancel IL=2, IsAimingGunPossible IL=2 (Ranged IL=4) (exact).
- **2026-08-11:** Effect-chain IL re-verified: ItemValue.ModifyValue IL=304, GetModifiedValueData IL=142, HasAnyBoostedStats IL=26, HasStats IL=5, ClearStats IL=4, RemoveUnusedStats IL=77, MinEffectController.ModifyValue IL=54, GetModifiedValueData IL=38, FireEvent IL=25, HasEvents IL=23, HasTrigger IL=24, IsOwnerTiered IL=23, MinEffectGroup.ModifyValue IL=41, canRun IL=10, FireEvent IL=44, GetTriggeredEffects IL=10, AddTriggeredEffect IL=20, HasEvents IL=6, HasTrigger IL=7, PassiveEffect.ModifyValue IL=61, RequirementsMet IL=17, hasMatchingTag IL=53, CreateEmptyPassiveEffect IL=14, AddColoredInfoStrings IL=52.
- **2026-08-11:** Stacking/mod IL re-verified: CanStackPartlyWith IL=15, get_MaxCount IL=23, CanStack IL=6 (Quest IL=2), CanMoveToLocation IL=41, StackTransferCount IL=21, EqualsForMerging IL=47, CalcModSlotCount IL=29, MergeBest IL=115, MergeBestStats IL=109, CloneModsTo/CloneCosmeticModsTo IL=34, get_HasModSlots IL=6, HasMods/HasCosmetics IL=30, createDefaultModItems IL=187, UnlockCosmeticItem IL=31, GetItemModWithAnyTags IL=53, GetDesiredItemModWithAnyTags IL=67, GetPropertyOverride IL=50, HasAllTags/HasAnyTags IL=5 (corrected from stale 5/7), GetStatPercent IL=12, StatModifyValue IL=47, IsStatLowerBetter IL=9 (exact).
- **2026-08-11:** Id/wire IL re-verified: GetItemOrBlockId IL=12, GetItemId IL=5, assignIdsFromXml IL=29, assignIdsLinear IL=14, assignLeftOverItems IL=87, createFullMappingForClients IL=31, ItemStack.ReadDelta IL=15 / WriteDelta IL=23, ItemValue.ReadOrNull IL=13 / ReadOld IL=1, ItemStack.ReadOld IL=10, Block.PlaceBlock IL=67 (exact).
- **2026-08-11:** Metadata/stacking IL re-verified: HasMetadata IL=25, TryGetMetadata IL=17 (x3) / core IL=36, GetMetadata IL=17, RemoveMetaData IL=12, SetMetadata core IL=86, CanStackWith IL=46, CanMoveTo IL=15, CanStack IL=19, CanStackPartly IL=24 (exact).
- **2026-08-11:** ItemClass IL re-verified: GetItemClass IL=15, GetItem IL=13, GetItemWithTag IL=30, GetItemsWithTag IL=33, CreateItemValue IL=17, GetForId IL=15, CanCollect IL=2 (TimeBomb IL=5), IsGun/IsDynamicMelee IL=8, IsLightSource IL=5, ItemValue get_ItemClassOrMissing IL=9 / get_HasQuality IL=17 / get_IsMod IL=12 / get_IsShapeHelperBlock IL=12, ItemClassBlock.GetBlock IL=5 / GetBlockValueFromItemValue IL=15 (exact).
- **2026-08-11:** Item-action IL re-verified: ItemActionPlaceAsBlock.ExecuteAction IL=353, ItemActionGainSkill.ExecuteAction IL=24 / OnHoldingUpdate IL=143, ItemActionLearnRecipe.ExecuteAction IL=24, BlockPlacement.OnPlaceBlock IL=235.
- **2026-08-10:** Item metadata IL re-verified (7): ReadOrNull 13, ReadOld 1, ItemStack.ReadOld 10, HasMetadata 25, RemoveMetaData 12, SetMetadata(String,Object,TypeTag) 86 core, Int32/Single/String overloads 6-7 (exact).
- **2026-08-10:** Item id-assign pipeline re-verified: assignIdsFromXml IL=29, assignIdsLinear IL=14, assignLeftOverItems IL=87, createFullMappingForClients IL=31 (exact).
- **2026-08-10:** Item IL sizes re-verified (10): GetItemClass 15, GetItem 13, GetItemsWithTag 33, GetForId 15, IsGun 8, GetItemOrBlockId 12, GetItemId 5, ItemStack.FromString 38, ReadDelta 15, WriteDelta 23 (all exact).
- **2026-08-10:** ItemClass IL sizes re-verified: GetItemClass IL=15, GetItem IL=13, GetItemWithTag IL=30, GetItemsWithTag IL=33 (exact).
- **2026-08-08:** Catalogued-leaf index added (narrates the family's remaining
  catalogued leaves for the coverage census).

- **2026-08-08:** Equipment leaves: ApplyTempCosmeticSlot (IL=24) sync flag,
  ClearTempCosmeticSlot (IL=7), FireEventsForChangedSlots (IL=137) MinEvent
  55 + 91/92 equip dispatch.

- **2026-08-08:** Equipment.CheckBreakUseItems (IL=85): lowest-durability
  scan, MaxUseTimesBreaksAfter slot clear + break sound.

- **2026-08-08:** Equipment.UnlockCosmeticItem (IL=31): CosmeticMappingStringID
  resolve, m_unlockedCosmetics append, CosmeticUnlocked event.

- **2026-08-08:** ItemClass tag scans: GetItemWithTag (IL=30) first
  HasAllTags match, GetItemsWithTag (IL=33) all matches, linear over the
  static list.

- **2026-08-08:** ItemClassTimeBomb.OnHoldingItemActivated (IL=82): held
  priming - WeaponPreFireCancel, activation transforms, Meta =
  explodeAfterTicks or -1 (FusePrimeOnActivate), SimpleRPC broadcast.

- **2026-08-08:** ItemClassTimeBomb.OnDroppedUpdate (IL=188) dropped-bomb
  fuse machine: remote Meta 65535->-1, PhysicsMasterGetFinalPosition,
  MinEvent 97 arming on collide/water, PinPulled + Meta = explodeAfterTicks,
  per-tick SoundTick countdown, ExplosionServer detonation at 0.

- **2026-08-08:** Harvest drop pipeline: GameUtils.HarvestOnAttack (IL=623)
  bKilled repair-damage-state quirk, [recipe] drop resolution;
  collectHarvestedItem (IL=138) damage-scaled count, prob roll,
  QuestEventManager.HarvestedItem, inventory/drop, _xpFromHarvesting XP.

- **2026-08-08:** Inventory layer leaves: ModifyValue (IL=29) holding-item
  chain with ignoreWhenHeld tags; DecItem (IL=132) toolbelt consume over
  ItemInventoryData slots.
- **2026-08-08:** Equipment leaves: ModifyValue worn-gear chain; updateInsulation
  waterProof sum; DropItems + DropItemOnGround server drop; insulation/waterproof
  getters.
- **2026-08-08:** PassiveEffect leaves: ModifyValue cvar source resolution +
  ModValue dispatch; RequirementsMet tag + requirement gates; hasMatchingTag
  AllSet/AnySet with invert; ValueModifierTypes 0-5; CreateEmptyPassiveEffect
  perc_add default; AddColoredInfoStrings.
- **2026-08-08:** MinEffectGroup leaves: ModifyValue canRun gate + per-passive
  Type/RequirementsMet; FireEvent dispatch; GetTriggeredEffects dict + lazy
  buckets; HasEvents/HasTrigger.
- **2026-08-08:** MinEffectController leaves: ModifyValue PassivesIndex gate +
  per-group pass with MinEventContext; GetModifiedValueData source twin with
  ParentType/Pointer; FireEvent ParentType stamp; HasEvents/HasTrigger/
  IsOwnerTiered OR scans.
- **2026-08-08:** ItemValue.ModifyValue (IL=304): ammo effects + item effects
  with Quality scale, resistance durability decay (41/43/197, < 50% uses
  scales delta), stat step, mod recursion; GetModifiedValueData (IL=142)
  source-tracking twin for tooltips.
- **2026-08-08:** Bag storage leaves: DecItem (IL=120) consume with
  removedItems + non-stackable whole-slot removal; CanStack/CanStackNoEmpty/
  CanTakeItem/GetUsedSlotCount/IsEmpty/AddItem/Clear; GetItemCount ItemValue +
  FastTags variants; Clone deep copy.
- **2026-08-08:** ItemActionDynamic.ReadFrom (IL=495) graze/swing/
  power-attack config; ItemActionThrownWeapon.ReadFrom (IL=162) throw
  physics; ItemActionOpenBundle.ReadFrom (IL=191) create/random item
  arrays + Condition_raycast_block.
- **2026-08-08:** base ItemAction.ReadFrom (IL=107): Delay/Sound_start/
  Particle_harvesting/ActionExp (2)/ActionExpBonusMultiplier (10)/
  UseAnimation/Buff list -> BuffActions.
- **2026-08-08:** Remaining ReadFrom configs: ExchangeItem (IL=83),
  GainSkill (IL=53), LearnRecipe (IL=75), Quest (IL=49), Repair (IL=43),
  UseOther (IL=57), MakeFertile (IL=66), ExchangeBlock (IL=55),
  SpawnEntity (IL=34) key sets.
- **2026-08-08:** ItemActionRanged.ReadFrom (IL=126) bullet_material /
  penetration / AutoReload / aiBurst ranges; ItemActionEat.ReadFrom
  (IL=148) Consume, Create_item refund trio, BlocksAllowed ->
  ConditionBlockTypes, UsePrompt = PromptDescription != null.
- **2026-08-08:** ItemActionAttack.ReadFrom (IL=482) config parse:
  ToolCategory/DamageEntity/DamageBlock/Range/Sphere, Magazine_items ->
  MagazineItemNames + UsesMagazines, parallel ray-counts/spreads arrays,
  Single_magazine_usage -> AmmoIsPerMagazine, Bullet_use_per_shot,
  Rays_per_shot/spread, Infinite_ammo, Hitmask_override, sounds.
- **2026-08-08:** mods.xml loader (ItemModificationsFromXml): ParseModifier
  (IL=63) Groups {Mods} + installable/blocked/modifier tags + type; parseItem
  (IL=725) CosmeticInstallChance, RequirementGroup[3] from ActionN classes,
  item_property_overrides -> PropertyOverrides, Material default Miron,
  Extends exclude Block.PropCreativeMode, shared Actions fill + Init last.
- **2026-08-08:** items.xml loader (ItemClassesFromXml.parseItem IL=772):
  Class attr Type.GetType factory, Extends CopyFrom merge + cycle set,
  Stacknumber 500 default, required Material/Meshfile throws; Actions fill
  from itemActionNames Action0..Action4 via GetTypeWithPrefix("ItemAction"),
  ActionIndex + ExecutionRequirements, Init runs last; ctor (IL=181)
  allocates Actions[5] + defaults; InitStatic (IL=24) builds itemActionNames.
- **2026-08-08:** ItemClass subclass Init overrides: Block (IL=56) block-field
  mirror, Armor (IL=61) ArmorGroup/EquipSlot/cosmetics, TimeBomb (IL=62)
  ExplosionData + FuseTime*20 ticks, WaterContainer (IL=32) MaxMass =
  WaterCapacity*19500 clamp 65535, HeldEntity (IL=99) stress/sound set,
  WildChicken (IL=21) game stages.
- **2026-08-08:** ItemActionSpawnEntity.Spawn IL=61: IsAttackValid gate,
  headPosition + qrotation*entityOffset, EntityFactory.CreateEntity +
  SpawnerSource 2 + SpawnEntityInWorld, spawned EntityAlive inherits the
  holder's attack target (600).
- **2026-08-08:** ItemAction.CreateModifierData IL=4 factory: base new
  ItemActionData; every subclass the same 4-IL pattern returning its own
  runtime-data type.
- **2026-08-08:** ItemClass.OnConvertToBlockValue: base IL=2 passthrough;
  ItemClassTorch IL=20 packs UseTimes into meta/meta2 (burn state survives
  placement).
- **2026-08-08:** Small action leaves: ItemActionActivate IL=79
  (OnHoldingItemActivated hook); ItemActionZoom IL=103 aim toggle
  (IsAimingGunPossible + camera gates).
- **2026-08-08:** ItemActionDumpWater.ExecuteAction IL=118: water-container
  check, Meta>=195 gate, dump-cell raycast + TryFindDumpPosition, trader-
  area and land-claim (owner 3) ttCannotUseAtThisTime gates, latch +
  OnHoldingUpdate write-back.
- **2026-08-08:** ItemActionCollectWater.ExecuteAction IL=89: fill mass =
  MaxMass - Meta (default 19500, <195 return), one-shot latch, water-cell
  raycast (16/4095), targetPosition/targetMass latch + fill in
  OnHoldingUpdate.
- **2026-08-08:** ItemActionMakeFertile.hitTheTarget IL=175: FertileLevel<2
  melee delegate, dominant-axis adjacent cells -> adjacentBlock
  (DensityTerrain/3) + hit cell -> fertileBlock, AddLevelExp xpOther,
  SetBlocksRPC + soundEnd.
- **2026-08-08:** ItemActionExchangeBlock.ExecuteAction IL=82: press-only +
  Delay/cBuildIntervall gates, sourceblock match -> SetBlockRPC(targetBlock)
  + placeblock sound + RightArmAnimationAttack.
- **2026-08-08:** ItemActionTerrainTool: ExecuteAction IL=46 press/release
  latch + ItemActionEffectsServer forward, GetRange IL=2 fixed 20,
  GrowTerrain/GetInitialMeta surface.
- **2026-08-08:** ItemActionRepair: ExecuteAction IL=631 gates (Delay, hit
  distance, passive 177, TP camera, trader-area refusal) + repairType;
  CanRemoveRequiredResource IL=106 upgrade filters + UpgradeHitCount/
  PropUpgradeBlockItemCount + toolbelt/bag count check; GetRepairAmount
  IL=3 field; application via crafting queue.
- **2026-08-08:** Skill book: ItemActionGainSkill.ExecuteAction IL=24 read
  latch + OnHoldingUpdate IL=143 grant (Level+1 capped at MaxLevel, MinEvent
  98, ttSkillLevelUp, DecHoldingItem); ItemActionLearnRecipe shares the
  latch.
- **2026-08-08:** Placement math + commit: BlockPlacement.OnPlaceBlock
  IL=235 (ground-cover face snap, face<<2 + ConvertRotationFree rotation,
  face-offset cell); Block.PlaceBlock IL=67 (terrain Density / non-terrain
  DensityAir / deco no-density SetBlockRPC, keystoneBlock achievement 4,
  per-block subclass commits).
- **2026-08-08:** ItemActionPlaceAsBlock.ExecuteAction IL=353: release +
  Delay/cBuildIntervall + passive 177 gates, HitInfo target + collider
  check, OnConvertToBlockValue, placement distance + CanPlaceBlockAt,
  BlockPlacement.OnPlaceBlock + OnBlockPlaceBefore, keystone lpblock gate
  vs CanPlaceBlockAt claim check, Block.PlaceBlock + MinEvent 44 +
  BlockPlaced + changeItemTo/decInventoryLater + placeblock sound.
- **2026-08-08:** ItemActionQuest.ExecuteInstantAction IL=87: GetQuest +
  FindQuest repeatable/active gate + CanActivate, CreateQuest ->
  XUiC_QuestOfferWindow with stack QuestLock.
- **2026-08-08:** ItemActionOpenLootBundle.ExecuteInstantAction IL=183:
  GetLootContainer(lootListName) + LootContainer.Spawn at party highest
  loot stage, grant via AddItem/ItemDropServer.
- **2026-08-08:** ItemActionOpenBundle.ExecuteInstantAction IL=493: per
  CreateItem entry with CreateItemCount[i] min-max range roll, quality items
  forced count 1 + MaxDurabilityModifier 1, AddItem/ItemDropServer grant.
- **2026-08-08:** ItemActionEat.ExecuteInstantAction IL=179: MinEvent 24
  use start, Consume flag -> partial UseTimes sip vs full stack decrement,
  MinEvent 29 + QuestEventManager.UsedItem, CreateItem refund with
  UseJarRefund sandbox roll + AddItem/ItemDropServer fallback.
- **2026-08-08:** Block bridge: ItemClassBlock.GetBlock IL=5 (Block.list
  [itemId]); GetBlockValueFromItemValue IL=15 SelectAlternates ->
  GetAltBlockValue(iv.Meta) else iv.ToBlockValue(false).
- **2026-08-08:** ItemActionDynamic.hitTarget IL=454: tag assembly
  (action + item/MeleeTag + stance + movement), passive 7 degradation x
  ItemDegradationModifier + HandleItemBreak, isCriticalHit reset, block/
  entity dispatch via GetDamageBlock / GetDamageEntity.
- **2026-08-08:** Dynamic-melee sweep: ItemActionDynamicMelee.Raycast
  IL=203 - no vehicle, stamina cost on local player, passive 199
  penetration loop (useExistingRay, 20-iter cap), water particles,
  hitTarget per cast, RayHit avatar bool + whiff MinEvents 26/34.
- **2026-08-08:** Dynamic-melee gate: canStartAttack IL=198 (passives 18
  swing interval / 112 stamina / 177 twitch gate, TP-camera check, jam,
  stamina tooltip); canContinueAttack IL=5 IsAttackValid; SetAttackFinished
  IL=53 MinEvents 29/37 + whiff 31/39, clears Attacking/HasFinished.
- **2026-08-08:** ItemActionProjectile.ReadFrom IL=51: ExplosionData from
  props+effects, FlyTime/LifeTime/DeadTime/Velocity/CollisionRadius,
  Gravity default -9.81 - the config behind the projectile runtime.
- **2026-08-08:** ProjectileMoveScript runtime: Fire IL=236 (hitMask 80
  default, passives 71/70 velocity/gravity, ballistic FlyTime<0 branch,
  water particles, SetState Flying); FixedUpdate IL=196 state machine
  (gravity after FlyTime, ideal-position lerp, LifeTime/DeadTime timeouts,
  sticky-ray revive via Voxel.Raycast); SetState IL=33 (Dead hides
  MeshExplode + light); checkCollision IL=616 segment sweep + firer layer
  exclusion + water particles; TryCollect IL=40 sticky-arrow pickup.
- **2026-08-08:** Launcher (rocket) family: fireShot IL=5 stub (no hit ray);
  instantiateProjectile IL=136 ammo resolve + model clone +
  ProjectileMoveScript wiring (owner, actions, launcher value); ItemActionEffects
  IL=72 per-burst ProjectileMoveScript.Fire with direction offset + hitmask.
- **2026-08-08:** Catapult (bow) family: ExecuteAction IL=163 draw/release
  (strainPercent = hold/m_MaxStrainTime, reload-block, auto-reload
  ItemReloadServer, break/TP-camera cancel, fire via ranged ExecuteAction
  press+release); GetStrainPercent IL=10 lastAttackStrainPercent;
  CanReload IL=15 cancels drawn bow then ranged gate.
- **2026-08-08:** Throw family: ItemActionThrowAway.ExecuteAction IL=137
  charge/release + m_ThrowStrength (default vs maxThrowStrength*hold/max
  strain), avatar itemThrownAwayTriggerHash event; throwAway IL=136 empty
  gate (passive 177) + TP camera gate + obstruction ray +
  ItemDropServer(stack, look*strength, 60, true, -1) + DecHoldingItem(1) -
  throwing is an item drop with velocity; ItemActionThrownWeapon IL=117
  WeaponPreFire/WeaponFire + jam sound variant.
- **2026-08-08:** ItemActionRanged reload/accuracy: CanReload IL=93 gate
  (not reloading, no cancel, jammed or below capacity, ammo in toolbelt/bag
  or infinite, passive 9 magazine); CancelReload IL=57 flags + cancel effect;
  updateAccuracy IL=175 target factor (passives 25/26/27/28/29/30/13) +
  AccuracyExpDecay exponential ease into the spread cone.
- **2026-08-08:** ItemClassModifier selection: GetItemModWithAnyTags IL=53
  (installable/disallowed tag filter + shared modIds scratch + uniform pick),
  GetDesiredItemModWithAnyTags IL=67 desired bias, GetCosmeticItemMod twin,
  GetPropertyOverride IL=50 exact-name then "*" wildcard entry,
  HasAllTags/HasAnyTags ModifierTags tests.
- **2026-08-08:** ItemValue metadata: lazy Metadata dict +
  TypedMetadataValue TypeTag (Float=1/Int=2/String=3); SetMetadata IL=86
  update-vs-create with tag-mismatch warnings; GetMetadata IL=17 /
  TryGetMetadata typed unbox; GetPropertyOverride IL=88 first
  ItemClassModifier wins over Modifications then CosmeticMods.
- **2026-08-08:** Inventory held-slot accessors (get_holdingItem/ItemValue/
  Stack/Data) bare-hand fallbacks + slot-count constants
  (INVENTORY_SLOTS = PUBLIC_SLOTS + 1, PUBLIC_SLOTS 10 vs 20 prefab editor,
  DUMMY_SLOT_IDX last slot); IsHoldingGun (IL=9);
  ForceHoldingItemUpdate (IL=91) forced held-item rebuild with 6 xref
  callers (drone heal beam, EntityNetworkStats.ToEntity, EModelBase model
  swap, client initialize-holding coroutine, WorldStaticData.ReloadItemModifiers).
- **2026-08-07:** Inventory.HoldingItemHasChanged (IL=51): cancels avatar
  WeaponFire/PowerAttack/UseItem/ItemUse events + Reload=false on held-item
  change.
- **2026-08-07:** ItemClass.CanStack (IL=6) = Stacknumber > 1;
  ItemClassQuest.CanStack (IL=2) always false (quest items never stack).
- **2026-08-07:** ItemClass.get_MaxCount (IL=23): stack cap =
  min(round(Stacknumber*MaxStackSizeModifier), 30000) when modifier != 1 +
  stacks + no quality, else raw Stacknumber.
- **2026-08-07:** Equipment armor-group bookkeeping: ResetArmorGroups (IL=51)
  rebuild from m_slots per ArmorGroup name; AddArmorGroup (IL=36) Count++ +
  LowestQuality min, seeds Count=1.
- **2026-08-07:** Equipment family: SetSlotItem (IL=191) equip path (IsEquipping
  wrap, same-value equip-start only, teardown onSelfItemDeactivate 92 for
  activated items+mods then onSelfEquipStop 57, preferredItemSlots + set/changed
  flags, ResetArmorGroups + OnChanged); SetSlotItemRaw (IL=13);
  SetCosmeticSlot class (IL=50) EquipSlot<4 + unlock + armor-group dedupe and
  id (IL=72) CosmeticMappingIDString resolve.
- **2026-08-07:** ItemStack size checks: CanStack (IL=19) sum <= MaxCount,
  CanStackPartly (IL=24) FastMin clamp to room + >0, CanStackPartlyWith
  (IL=15) seed from other.count.
- **2026-08-07:** ItemClass.CanMoveToLocation (IL=41): CanMoveToSlot gate for
  slot >= 0 + bRestrictedMove restrictedTo container list check.
- **2026-08-07:** ItemStack predicates: CanStackWith (IL=46) same-type +
  block texture equality (shape-helper exemption) + whole/partial stack;
  CanMoveTo (IL=15) delegates to ItemClass.CanMoveToLocation.
- **2026-08-07:** Inventory.AddItem (IL=121) give path: CanMoveTo(Toolbelt,-1)
  gate, stack-merge pass then empty-slot pass, notifyListeners + stats-changed;
  AddItemAtSlot (IL=84) slot-targeted with PUBLIC_SLOTS bound,
  CanMoveToSlot gate, HoldingItemHasChanged on held slot.
- **2026-08-07:** Inventory.setHeldItemByIndex (IL=132) slot switch:
  wrap-around, avatar itemHasChangedTriggerHash, ItemActionAttack sound stop,
  m_HoldingItemIdx/FocusedItemIdx, remote vs local holster (0.2 s), flashlight
  re-toggle with flashlight_toggle one-shot; SetHoldingItemIdx wrappers (IL=5).
- **2026-08-07:** Inventory.updateHoldingItem (IL=172) redraw chain: same-item
  OnHoldingReset shortcut, StopHolding + onSelfEquipStop + model hide, HeldItem
  quest hook, StartHolding + onSelfHoldingItemCreated + onSelfEquipStart
  (ignoreWhenHeld gate), OnHoldingItemChanged + lastDrawn cache; ShowHeldItem
  (IL=19) coroutine scheduling.
- **2026-08-07:** Inventory notifyListeners (IL=24) fan-out + read accessors:
  bare-hand fallback in GetItemInSlot/GetItemDataInSlot, GetItemCount type/tag
  overloads (IL=92/86) with texture/seed/meta/mod filters, XUiM wrappers.
- **2026-08-07:** Inventory.SetItem (IL=166) slot-write flow: held re-show
  ShowHeldItem(0.2), bounds guard, missing-item-class warning + clear,
  preferredItemSlots memory, class-change rebuild (clearSlotByIndex +
  createHeldItem/createInventoryData), clone-store, updateHoldingItem +
  notifyListeners; IL=9 wrapper.
- **2026-08-07:** ItemValue.FireEvent IL=107 ammo + mod + cosmetic recursion.
- **2026-08-07:** InventoryTransaction.Apply IL=126 + TransactionRequestServer
  force-unlock path; GetDamageEntity/Block; Eat/fireShot/melee re-pins.
- **2026-08-06:** ItemClass Stacknumber default 500 and get_MaxCount's
  MaxStackSizeModifier plus 30000 cap; Recipe craftingTime -1 sentinel when
  craft_time is absent; TileEntityWorkstation::GetFuelTime is items.xml FuelValue
  in seconds; item repair enters the crafting queue via
  AddRepairItemToQueue(RepairTime * count); NetPackageInventoryTransaction
  Request/Response bodies are InventoryTransaction::Read/Write with the
  Guid/InitialHash/FinalHash/op-list layout, plus the client
  TransactionRequestLocal / RequestInventoryFromServer / ReadInventory loop.

- **2026-07-28:** InventoryTransaction hash-validated server apply path.

- **2026-07-24:** Leaf narration: the four concrete `ItemActionData` leaves (vomit, dynamic, dynamic melee, replace block), `ItemClassArmor`, the AI director's `ItemId`, and `ItemWorldData`.
- **2026-07-23:** Initial item-framework reversal (ItemValue packing + ItemStack, ItemClass and the Actions array, the ItemAction contract and category tree, holding/use flow with primary/secondary interlock, toolbelt/bag/equipment containers, durability and permanent degradation, item to buff/MinEvent linkage) with state machines.
