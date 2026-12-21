# Progression: levels, skills, perks (dedicated V3.5.0)

**Owns:** the server-authoritative player progression: `Progression` (per-player
level + XP + skill points + owned skills/perks), `ProgressionValue` (a skill /
perk / attribute instance), XP gain, level-up, and perk purchase.
**Not:** the skill-tree UI (client); `progression.xml` content; the passive-effect
math applied by perks ([buffs.md](../gameplay/buffs.md)).
**Evidence:** `Progression`, `ProgressionValue`, `ProgressionClass` IL (dump
locally with `tools/src/DumpMethod`, git-ignored). **Hub:** [`INDEX.md`](../INDEX.md).
**Method:** [`re-methodology.md`](../meta/re-methodology.md).
**Build:** V3.5.0 b16. The death/backpack and capacity IL sections were re-read
against b18; the capacity numbers below were re-derived from the V3.4.0 data
files. The XP/level/perk method bodies the b18 diff did not touch keep their
b10 widths.

XP, leveling, and perk unlocks are validated and stored on the server (they gate
crafting, stats, and abilities), so progression is a dedicated codepath even
though the tree is drawn client-side.

---

## 1. Model

| Type | Role |
|---|---|
| `Progression` | Per-`EntityPlayer` container: player level, XP, unspent skill points, and the map of owned `ProgressionValue`s |
| `ProgressionValue` | One skill / perk / attribute instance: `Level`, `CostForNextLevel`, `CanPurchase`, `GetCalculatedLevel` |
| `ProgressionClass` | The definition from `progression.xml` (`ProgressionFromXml`): the attribute/skill/perk tree, `ProgressionType`, `ProgressionCurrencyType`, level caps |

`GetCalculatedLevel(entity)` is the **effective** level = the purchased `Level`
plus temporary modifiers from buffs/items, so a perk can be boosted above its
bought level (shared with the passive-effect system, [buffs.md](../gameplay/buffs.md)).
`Read`/`Write` persist progression with the player profile
([server-lifecycle.md](../admin/server-lifecycle.md)) and send a network variant to the
owning client.

---

## 2. XP and level-up (state machine)

XP arrives through `AddLevelExp` (**IL=161**):

```text
AddLevelExp(exp, cvarXPName, XPTypes, useBonus, notifyUI, instigatorId, itemValue)
```

Sources: kills, harvesting, crafting `AddCraftComplete`, quests, MinEvent
`ActionAddXP` / `ActionAddPlayerLevel` ([minevents.md](../content/minevents.md)).

**Apply order (IL):** null parent guard; bind instigator into `MinEventContext`;
if `useBonus`, scale exp via `EffectManager.GetValue` with XP-type FastTags;
optional GameSparks counter; local UI icon when notify; then
`AddLevelExpRecursive(exp, cvarXPName, notifyUI)` which increments cvar XP and
crosses level thresholds (skill points per level). `AddLevelExpRecursive`
handles multi-level jumps.

```mermaid
stateDiagram-v2
  [*] --> Playing
  Playing --> GainXP: AddLevelExp(exp, xpType) (kill / harvest / craft / quest)
  GainXP --> Accumulate: apply bonus multipliers, add to current XP
  Accumulate --> LevelUp: XP >= getExpForLevel(next)
  Accumulate --> Playing: below threshold
  LevelUp --> GrantPoints: player level += 1, skill points += award
  GrantPoints --> LevelUp: AddLevelExpRecursive (still over next threshold)
  GrantPoints --> Playing: leftover XP below next threshold
```

`getLevelFloat` / `GetLevelProgressPercentage` expose the fractional progress;
`GetExpForNextLevel` the remaining XP. XP amounts and bonuses are
server-authoritative.

**`Progression` leaf store:** `GetDict` (IL=4) exposes the `ProgressionValues`
dictionary; `CalcId(name)` (IL=4) registers a name in the static
`ProgressionNameIds` mapping and returns its id. `GetPerkList(perkList,
skillName)` (IL=40) fills the list with every `ProgressionValue` whose class
is `Perk` (3) or `Book` (5) and whose `Parent.Name` equals the skill.
`addProgressionCurrency(amount, pv)` (IL=85) spends skill currency on one
value: `Skill`-type amounts first scale through passive **86**
(`SkillExpGain`); the value's `CostForNextLevel` is reduced and, when it hits
zero, the level rises and the cost resets via
`CalculatedCostForLevel(level+1)`; leftover currency recurses into the same
value (carry-over), and the level is clamped to the class `MaxLevel`.
`ToBytes(isNetwork)` (IL=28) / `FromBytes(data, parent)` (IL=31) are the
pooled-binary serialization wrappers around `Write`/`Read` (null on a failed
read); `ClearProgressionClassLinks` (IL=27) drops per-value class links and
re-runs `SetupData()`.

---

## 3. Perk purchase (state machine)

Unspent skill points are spent via `SpendSkillPoints(points, progressionName)`,
which raises a `ProgressionValue.Level` after `CanPurchase` confirms the
requirements (attribute/player-level prerequisites and `CostForNextLevel`).
`RefreshPerks` then recomputes the effects the new level grants.

```mermaid
stateDiagram-v2
  [*] --> HasPoints
  HasPoints --> Check: SpendSkillPoints(progressionName)
  Check --> Denied: CanPurchase false (prereq / cost / max level)
  Check --> Purchased: requirements met -> ProgressionValue.Level += 1, points -= cost
  Purchased --> Refresh: RefreshPerks(attribute)
  Refresh --> HasPoints: effects applied (recipes unlocked, stats modified)
  Denied --> HasPoints
```

Perk effects feed other systems: they unlock recipes
([crafting-recipes.md](../gameplay/crafting-recipes.md) §3), modify stats and item behavior
through passive effects ([buffs.md](../gameplay/buffs.md)), and gate abilities. The server
validates every purchase; the client only requests it.

`ResetProgression(resetSkills, resetBooks, resetCrafting)` is the respec path
(e.g. from a consumable), clearing the chosen categories and refunding points.
The nested enum `SkillTransactionType` lists the three point transactions
(`Earn`, `Spend`, `Refund`); it has no IL reference beyond its own definition
in V3.5.0.

---

## 4. Dedicated relevance and residuals

- **Server-authoritative:** XP totals, level, skill-point balance, and purchase
  validation all live on the server and persist with the player profile.
- **Residual / content:** `progression.xml` (the tree); the skill UI; book/schematic
  content is data.

**Per-frame hooks:** `Progression.Update()` (IL=32), called from
`EntityAlive.Update` (Path B): a 1-second cadence MinEvent - when `timer <= 0`
it fires `FireEvent(MinEventTypes.onSelfProgressionUpdate, parent.MinEventContext)` and resets
`timer = 1`, otherwise `timer -= deltaTime`; every frame regardless it mirrors
the XP debt into the buff cvar system via
`Buffs.SetCustomVar("_expdeficit", ExpDeficit, netSync, op, forceSend)`.
`Progression.UpdateForSandbox()` (IL=22) fans out to each
`ProgressionClass.UpdateForSandbox()` (IL=52), which walks `DisplayDataList`
backwards, sets the class `Enabled` from `HandleCheckEnabled()` and derives
`MaxLevel` from the top `QualityStarts` entry of the first enabled display row
(sandbox-options-driven recompute, not a runtime tick cost).

---

## Progression blob layout, XP curve and the V3.1.0 death penalty (2026-08-06)

Status: **verified** against a full V3.1.0 b14 disassembly (2026-08-05 dump; line
numbers are from that dump; the tracked `il/` sets are the V3.2.0 corpus).

### PlayerDataFile.progressionData blob

`Progression::Write` (1084783) is exactly what the `progressionData` stream in a
PlayerDataFile contains:

```text
byte  version = 3
u16   Level
i32   ExpToNextLevel
u16   SkillPoints
i32   progressionValueCount
      count x ProgressionValue::Write
i32   ExpDeficit
```

`ProgressionValue::Write` (1088022): `byte version = 1`, 7DTD string `name`,
`byte level`, `i32 costForNextLevel`. `ProgressionValue::Read` (1087999) mirrors it
and reads-and-discards the version byte.

`PlayerDataFile::Write` (1977923) confirms the surrounding shape: for each of
`progressionData`, `buffData` and `stealthData` it seeks the MemoryStream to 0,
writes `i32 Length`, then StreamCopy's the raw bytes. Writing 0 for all three is a
valid empty encoding.

### XP curve

`Progression::getExpForLevel(Single)` (1083482) is
`Math.Min((float)BaseExpToLevel * Mathf.Pow(ExpMultiplier, L), 2.147484e9f)` then
`conv.i4` (truncate; values >= 2^31 saturate to int.MaxValue). `Mathf.Pow`
computes `(float)Math.Pow(f, p)` - double exponentiation rounded to float - so
the result is not bit-identical to a pure float32 pow. `GetExpForNextLevel`
(1083513) calls it with `Mathf.Clamp(Level + 1, 0, ClampExpCostAtLevel)`
(int clamp, then `conv.r4`), so the exponent is `Level+1`, not `Level-1`.
Golden: with the stock 10000/1.05/60 defaults, level 1->2 costs 11024
(`10000f * (float)1.05f^2` in float32, truncation), and the clamp freezes the
cost at 186791 from level 59 on. `ProgressionFromXml::parseLevelNode`
(1088481) hardcoded fallbacks when the attribute is absent:
`BaseExpToLevel = 500` (0x1f4), `ClampExpCostAtLevel = 300` (0x12c).

### Death penalty in V3.2.0

`Progression::OnDeath` (1084035) is an **empty method** in V3.2.0 (code size 1,
just `ret`). The death penalty does not run through it.

The live path is `EntityPlayer::HandleClientDeath` (507993): it reads
`GameStats.GetInt(EnumGameStats.DeathPenalty = 35 / 0x23)` and switches to
`GameEventManager::HandleAction` with one of four `action_sequence` names,
`game_on_death_none`, `game_on_death_default`, `game_on_death_injured`,
`game_on_death_permanent` (gameevents.xml:57-110). `EnumDeathPenalty` (1904133) is
`None 0, XPOnly 1, Injured 2, Permadeath 3`.

The XP deficit itself: `Progression::AddXPDeficit` (1084044) does
`ExpDeficit += (int)(GetExpForNextLevel() *
EffectManager.GetValue(PassiveEffects.ExpDeficitPerDeathPercentage = 0x61, default
0.1))`, then `Mathf.Clamp(ExpDeficit, 0, (int)(GetExpForNextLevel() *
EffectManager.GetValue(PassiveEffects.ExpDeficitMaxPercentage = 0x60, default
0.5)))`, and sets `ExpDeficitGained`. `Progression::OnRespawnFromDeath` (1084146)
is the apply side and early-returns unless `ExpDeficitGained`.

The stock death **backpack** is client-requested, not server-generated:
`EntityAlive::dropItemOnDeath` (IL=99) and the local
`EntityPlayerLocal::dropItemOnDeath` (IL=8) run `removeItemsOnDeath` plus
`degradeItemsOnDeath` plus `dropBackpack(true)`. The b10
`Inventory.SetFlashlight(false)` call is gone (that method was removed).
`EntityPlayerLocal::dropBackpack` (IL=336) ends at
`GameManager::RequestToSpawnEntityServer(EntityCreationData)`, which becomes
`NetPackageRequestToSpawnEntity`. `dropBackpack` reads the static
`DropOnDeathOption` to decide which slots move, computes the keep size with
`EntityPlayer.CalcCurrentBackpackSize(false)` (new, b18) so the bag shrinks to
the equipment-included capacity before packing, records sort preferences in a
`PreferenceTracker` (new) and copies them into the spawned container's bag,
then fills the new `EntityBackpack` (now an `EntityContainerAbs`) with the
moved stacks.

**`EntityPlayerLocal` death / quit slot handling:**
- `dropItemOnQuit` (IL=4) is `dropBackpack(false)`.
- `HandleRemoveRandomItems` is now three typed overloads
  (`HandleRemoveRandomItems(Bag)` / `(Inventory)` / `(Equipment)`, IL=34
  each). Each walks `DestroyLocationSlotList` backwards and clears only the
  entries whose `LocationTypes` value matches its container (bag 0 via
  `Bag.ItemGrid.GetItem(slot).Clear()`, inventory 1 via
  `Inventory.SetItem(slot, ItemStack.Empty)`, equipment 2 via
  `Equipment.SetSlotItem(slot, ItemValue.None)`), removing each entry after
  clearing. The b10 single pass with a `LocationTypes` switch is gone.
- `ShouldRemoveEquipmentOnDeath` (IL=12) is true when the configured
  `DropOption` is 1, **4** or 6 (b10 was 1 or 6; option 4 now strips
  equipment too).
- `EmptyBackpack` (IL=4) is `Bag.Clear()` (grid `ClearItems`);
  `EmptyToolbelt(start, end)` (IL=28) writes `ItemStack.Empty` over the slot
  range (no `DUMMY_SLOT_IDX` skip is needed, that constant is gone);
  `EmptyBackpackAndToolbelt` (IL=7) is the two calls. New
  `EmptyEquipment(keepOnDeathItems)` (IL=30) clears the worn slots.
- `RemoveSpawnPoints(showTooltip)` (IL=19) clears
  `EntityAlive.SpawnPoints` (the `EntityBedrollPositionList`), shows the
  `ttBedrollGone` tooltip when asked, and resets
  `selectedSpawnPointKey = -1` (bedroll removal, [spawning.md](../gameplay/spawning.md) §4).
- `TryAddRecoveryPosition(pos)` (IL=73) keeps the local `recoveryPositions`
  list capped at 5, at least 100 m apart (`sqrMagnitude` 10000 from the
  last entry), only at positions where `World.CanPlayersSpawnAtPos(pos,
  false)` and no POI occupies the spot (`GetPOIAtPosition` returning null);
  duplicate positions are rejected.
- `AdjustItemsForSandboxOptions` (IL=40) runs the per-slot sandbox filter
  (`ItemStack.AdjustForSandboxOptions`) over the drag-and-drop item, every
  equipment slot, every inventory slot and every bag slot.

### Backpack capacity and `craftingBackpack` (V3.4.0)

Bag capacity is a `PassiveEffects.BagSize` (99) value, not a hardcoded 45.
`EntityPlayer.Awake` (IL=39) reads `BagSize` with base 45 into `CarryCapacity`
and sizes the bag from it; the player class in `entityclasses.xml:413` sets
`BagSize base_set 48` (b10: 45), so a naked bag is **48** slots.
`Entity.MaxBagSize` is **96** (`entityclasses.xml:243`; `Entity..ctor` defaults
it to 45 and the player class overrides it). `EntityPlayer.CalcCurrentBackpackSize(bool
includeEquipment)` (IL=30) re-reads `BagSize` clamped to `[1, MaxBagSize]`;
`UpdateBagpackSize()` (IL=52) resizes the carried bag, and
`shrinkBackpackMoveItems(int)` (IL=90) spills what no longer fits.

`progression.xml` adds a `crafting_skill` named `craftingBackpack` (max level
100, parent `attCrafting`) with `display_entry` unlocks at 5..100, and the
`PackMule` perk's `CarryCapacity` ladder is `4,12,24,40,56`
(`progression.xml:1764`; the b18 change from 3,6,10,14,18 holds in this
build). The perk also gains two `LootProb` effects on the `backpackCSM` tag:
+2..10% magazine drop chance until `craftingBackpack` reaches 100, then a
`base_set` back to 1.

The gear items are `backpackSmall|Medium|Large` (`EquipSlot="Backpack"`,
counted as `EquipmentSlotType.Armor`). Each adds `BagSize` by CraftingTier
level: small 2..16, medium 18..32, large 34..48, so the carried grid ladder is
50..64, 66..80 and 82..96 slots. `items.xml` also adds
`backpackSkillMagazine` (the `craftingBackpack` magazine) and
`recipes.xml` adds the three workbench recipes (10/30/60 s).

### Carry capacity: four sources flattened to 96 (V3.4.0)

`CarryCapacity` (passive **98**) is the number of inventory slots "unlocked"
before encumbrance (`buffs.xml:17040`, the stat-name comment). The player class
seeds it from `.carryCapacityBase`, **32** by default (`entityclasses.xml:372`,
applied at `:398`). `EntityPlayer.OnUpdateEntity` (IL=184) re-reads passive 98
with base 0 every tick when the bag exists, then derives the encumbrance cvars:
`_carrycapacity` is the passive value, `_encumberedslots` is
`max(bag slots used - capacity, 0)`, and `_encumbrance` is that overflow over
`bag SlotCount - capacity` (0 when the bag is not larger than the capacity).
`MaxBagSize` 96 caps the bag, not this passive.

In V3.4.0 four flat sources that b18 set to 27, 45, 48 and 50 all carry
**96**:

| Source | Element | b18 | V3.4.0 |
|---|---|---:|---:|
| `buffChickenNuggets` | `buffs.xml:9623`, `CarryCapacity base_add` | 48 | 96 |
| `twitch_buffPackMule` | `buffs.xml:16033`, `base_set` | 50 | 96 |
| `perkFiremansAlmanacComplete`, biomes 8 and 9 | `progression.xml:3681`, `:3687`, `base_add` | 45 | 96 |
| `perkNightStalkerThiefAdrenaline`, night, no `twitch_buffEncumbered` | `progression.xml:3725`, `base_add` | 27 | 96 |
| `buffDrugSteroids` | `buffs.xml:9681`, `base_set` | 96 | 96 (unchanged) |
| `drugSteroids` item display | `items.xml:19710`, `display_value dCarryCapacity` | 50 | 96 |
| `foodChickenNuggets` item display | `items.xml:20843` | 27 | 96 |

The two `base_add` book rows and the chicken buff add 96 over the 32 base; the
two `base_set` rows pin the value at 96. The composition order of `base_set`
and `base_add` across sources is not decoded, but every result is at or above
the 96-slot bag cap, so a full 96-slot bag is no longer encumbered under those
sources. b18 left less than 96 slots of capacity there (80, 77 and 59 for the
adds, 50 for `twitch_buffPackMule`). The `PackMule` ladder, the three armor
items that add `CarryCapacity` 1..10 by tier (`items.xml:13829`, `:15065`,
`:16052`) and the `BagSize` columns are unchanged, so the total still varies
with perks, armor and backpack tier. What the 96 becomes in the UI after effect
composition and sandbox modifiers is not decoded beyond the values above.

### The two progression packages a server must handle

`NetPackageEntityAddExpServer::ProcessPackage` (813959) only applies XP when the
target `EntityPlayer` has `isEntityRemote == true`, i.e. it is the server-side
proxy of a remote player. It calls
`Progression::AddLevelExp(xp, "_xpOther", XPTypes = 8, true, true, -1, usedItem)`
and sends nothing back.

`EntityAlive/EntityNetworkStats` (441294) is the body of `NetPackagePlayerStats`
(833182) and carries the whole progression picture. `EntityNetworkStats::read`
(441670) order:

```text
i32 killed | ItemStack::Read (unconditional) | u8 holdingItemIndex
i32 deathHealth | u8 teamNumber | i32 attachedToEntityId | string entityName
bool isPlayer | i32 killedZombies | i32 killedPlayers | i32 experience | i32 level
u32 totalItemsCrafted | f32 distanceWalked | f32 longestLife | f32 currentLife
f32 totalTimePlayed | i32 vehiclePose | bool isSpectator | bool hasProgression
if hasProgression: i16 length + that many bytes of progressionsData
```

`ProcessPackage` calls `EntityNetworkStats::ToEntity` (441560ff), which writes
`Progression.ExpToNextLevel`, `Progression.Level`, `totalItemsCrafted`,
`distanceWalked`, `longestLife`, `currentLife` and `totalTimePlayed` onto the
entity, and then relays to the other clients when `IsServer`.

Server-to-client counterparts, both ToClient and both with no override in a stock
dedicated flow: `NetPackageEntityAddExpClient` (813609) is
`i32 entityId | i32 xp | i16 xpType | bool includeItem | [ItemValue]`;
`NetPackageEntitySetSkillLevelClient` (813815) is
`i32 entityId | string skill | i32 level`.

### Buffs and stats

`NetPackageAddRemoveBuff` (202415) is Both-direction and its `ProcessPackage` has
an explicit **IsServer relay branch** (202530-202566): the server re-Setups a fresh
package and `ConnectionManager::SendPackage()`s it with
`attachedToEntityId = entityId` and distance 0xC0 (192) before applying
`EntityBuffs::AddBuff` / `RemoveBuff` locally. Read order is
`i32 entityId | string buffName | f32 duration | bool adding | i32 instigatorId |
Vector3i instigatorPos`.

`EntityStats::SendStatChangePacket` (199650): on a dedicated server
(`GameManager.IsDedicatedServer`) `senderId` is set to -1 and the package goes out
via `World.entityDistributer.NetEntityDistribution::SendPacketToTrackedPlayersAndTrackedEntity`.
This is the proof that the stock server pushes `EntityStatChanged` for AI-inflicted
damage rather than leaving the client to infer it.

`NetPackageEntityStatChanged`'s `EnumStat` literals (201816): `Health 0, Stamina 1,
Sickness 2, Gassiness 3, SpeedModifier 4, Wellness 5, CoreTempOLD 6, Food 7,
Water 8`.

`PassiveEffects` (733786) members 0x60 = `ExpDeficitMaxPercentage` and
0x61 = `ExpDeficitPerDeathPercentage`.

### progression.xml structure the loader must model

Perks live in their own
`<perks min_level="0" max_level="5" base_skill_point_cost="1"
cost_multiplier_per_level="1" max_level_ratio_to_parent="5">` block (line 875), and
each `<perk>` carries `parent="skill*"` naming one of the 16 `<skill>` rows (lines
193-214), which in turn carry `parent="att*"`. The V3.2.0 file has 8 attributes
(3 of them hidden and zero-cost: `attGeneralPerks`, `attBooks`, `attCrafting`), 16
skills, 23 crafting_skills with max_level 20-100 driven by magazines, 57 live perks
(2 more commented out), 99 `unlock_entry` rows, 152 book rows and 19 book_groups.

### V3.5.0 progression data delta: perkPhysician Euthanizer

`perkPhysician` rank 5 gates on `HoldingItemHasTags tags="stunBaton"` and runs
on `onSelfDamagedOther`. V3.4.0 had one triggered effect
(`progression.xml:3218`-`:3225`) that added `buffPhysicianEuthanizer` on self
when a `RandomRoll` `min_max="0,100"` was LTE 10. V3.5.0
(`progression.xml:3218`-`:3240`) has three effects sharing one roll:

1. `ModifyCVar` sets `.perkPhysicianEuthanizerRoll` to `randomint(0,100)` with
   `ProgressionLevel` `perkPhysician` EQ 5, `HoldingItemHasTags` `stunBaton`,
   `IsAlive` on `other`, and `EntityTagCompare` on `other` with
   `zombie,animal,bandit` (`progression.xml:3220`-`:3225`).
2. `AddBuff` `target="other"` applies `buffPhysicianEuthanized` when
   `CVarCompare` `.perkPhysicianEuthanizerRoll` is LTE 10, with the same four
   requirements (`progression.xml:3227`-`:3233`).
3. `AddBuff` applies `buffPhysicianEuthanizer` on self when the same
   `CVarCompare` LTE 10 and requirements hold (`progression.xml:3234`-`:3240`).

The single cvar keeps the victim kill and self feedback in agreement, and the
victim buff removes the old self-buff `target="other"` kill path that could
resolve to a different entity (SDTD-29330). Buff definitions:
[buffs.md](../gameplay/buffs.md) §1.3.

---

### V3.5.0 progression code delta

- `Progression::ResetProgression` gains a trailing `String _source` parameter
  (IL=278, `il/full-v3.5.0/_global/Progression.il.txt:1531`; was 4 boolean-only
  arguments in V3.4.0). `ActionResetPlayerData.OnServerPerform` (IL=260) passes the
  reset source; `MinEventActionResetProgression.Execute` (IL=110,
  `il/full-v3.5.0/_global/MinEventActionResetProgression.il.txt:5`) passes its
  source string. `GetAllTimeSkillPoint` is replaced by `GetAllTimeSkillPointSpent`
  (IL=65, `:1875`), used by `ActionAddSkillPoints.OnClientPerform` (IL=110,
  `il/full-v3.5.0/GameEvent.SequenceActions/ActionAddSkillPoints.il.txt:5`), the
  client skill UI, and the `PlayerSkillPointEventData.TotalSpent` field
  ([server-lifecycle.md](../admin/server-lifecycle.md) §7.2b). `AddLevelExp`
  (IL=239, `:329`) and `SpendSkillPoints` (IL=95, `:902`) carry the same
  transaction fields; `ProgressionValue::get_ProgressionClass` shrinks 22 to 18 IL.
  None of these move progression data on disk or change the XP curve.

---

## 5. Player `gameStage` (`EntityPlayer.get_gameStage`, IL=124)

Used by party/horde spawner sizing ([aidirector.md](../entities/aidirector.md)
`CalcPartyLevel`). Not the same as loot stage.

```text
daysLived = Clamp((worldTime - gameStageBornAtWorldTime) / 24000, 0, Progression.Level)
difficulty = GameStageDefinition.DifficultyBonus   // default 1

if biomeStandingOn:
  questMod/Bonus from ActiveQuest.QuestClass (else 0)
  biomeMod   = biome.GameStageMod   * BiomeGameStageModifier
  biomeBonus = biome.GameStageBonus * BiomeGameStageModifier
  base = (Level * (1 + biomeMod + questMod) + daysLived + biomeBonus + questBonus) * difficulty
else:
  base = (Level + daysLived) * difficulty

return max(1, floor(EffectManager.GetValue(passive 157, base) * GlobalGameStageModifier))
```

Passive **157** is the game-stage EffectManager hook; both biome and no-biome
paths multiply by `GlobalGameStageModifier` after the effect.

**`get_unModifiedGameStage` (IL=45)** is the raw stage before the biome/quest
terms and the global modifier:

```text
daysLived = Clamp((worldTime - gameStageBornAtWorldTime) / 24000, 0, Level)
base      = (Level + daysLived) * GameStageDefinition.DifficultyBonus
return FloorToInt(EffectManager.GetValue(passive 157 GameStage, base, ...))
```

No quest/biome terms, no `GlobalGameStageModifier`, and no min-1 clamp (a fresh
player in an empty biome can read stage below 1, where `get_gameStage` floors at
1 via `Utils.FastMax`).

**`GetTraderStage(tier)` (IL=46)** scales quest-tier trader stock:

```text
idx  = Max(0, tier - 1)
mod  = TraderManager.QuestTierMod[Min(idx, QuestTierMod.Length - 1)]
base = Level * (1 + mod)
return FastMax(1, Floor(EffectManager.GetValue(passive 158 TraderStage, base, ...)
                        * GlobalTraderStageModifier))
```

`TraderManager.QuestTierMod` is a static `Single[]` with the tier index clamped
to the table length; `GlobalTraderStageModifier` is the trader twin of
`GlobalGameStageModifier`.

**`get_HighestPartyGameStage` (IL=10):** with a party,
`Party.get_HighestGameStage` (IL=26) returns the max over `Party.MemberList` of
each member's `get_gameStage` (0 for an empty party); without a party, the
player's own `get_gameStage`.

## Related docs

| Doc | Role |
|---|---|
| [minevents.md](../content/minevents.md) | `ActionAddXP` / `ActionAddPlayerLevel` XP sources |
| [crafting-recipes.md](../gameplay/crafting-recipes.md) | Perks unlock recipes |
| [buffs.md](../gameplay/buffs.md) | Perk passive-effect math + calculated level |
| [aidirector.md](../entities/aidirector.md) | Party level from member `gameStage` |
| [server-lifecycle.md](../admin/server-lifecycle.md) | Progression persisted with the player profile |

## Changelog

- **2026-12-21:** V3.5.0 b16 progression code delta: `ResetProgression` gains `String _source` (IL=278); `GetAllTimeSkillPointSpent` replaces `GetAllTimeSkillPoint` (IL=65); `AddLevelExp` IL=239 and `SpendSkillPoints` IL=95 carry the skill-point transaction fields. IL anchors in the V3.5.0 code delta section.

- **2026-12-21:** V3.5.0 b16 data delta: `perkPhysician` rank 5 splits the
  `onSelfDamagedOther` Euthanizer into one `.perkPhysicianEuthanizerRoll`
  roll (`ModifyCVar`), a victim buff `buffPhysicianEuthanized` on `other`, and
  the self feedback buff (`progression.xml:3218`-`:3240`), replacing the
  V3.4.0 single `RandomRoll` self buff (`:3218`-`:3225`).
- **2026-11-05:** V3.4.0 b10: the four flat carry-capacity sources move to 96.
  `buffChickenNuggets` `base_add` 96 (buffs.xml:9623), `twitch_buffPackMule`
  `base_set` 96 (:16033), Fireman's Almanac complete `base_add` 96 in biomes
  8 and 9 (progression.xml:3681, :3687), Night Stalker adrenaline `base_add`
  96 at night (:3725), replacing 48/50/45/27. The `drugSteroids` and
  `foodChickenNuggets` displays now print 96 (items.xml:19710, :20843).
  `PackMule` 4,12,24,40,56, `BagSize` 48, `MaxBagSize` 96 and the armor
  CarryCapacity rows are unchanged.
- **2026-08-11:** Progression/store IL re-verified: GetDict IL=4, CalcId IL=4, ToBytes IL=28, FromBytes IL=31, ClearProgressionClassLinks IL=27, Update IL=32, UpdateForSandbox IL=22/52, get_gameStage IL=124, get_unModifiedGameStage IL=45, GetTraderStage IL=46, get_HighestPartyGameStage IL=10, Party.get_HighestGameStage IL=26, dropItemOnQuit IL=4, HandleRemoveRandomItems IL=33/34/35, ShouldRemoveEquipmentOnDeath IL=9, EmptyBackpack IL=25, EmptyToolbelt IL=21, EmptyBackpackAndToolbelt IL=47, RemoveSpawnPoints IL=19, TryAddRecoveryPosition IL=73, AdjustItemsForSandboxOptions IL=40 (exact).
- **2026-08-10:** Progression IL re-verified: addProgressionCurrency IL=85, ToBytes IL=28, FromBytes IL=31, Update IL=32, UpdateForSandbox IL=22 (exact).
- **2026-10-24:** V3.3.0 b18: death backpack path (`dropItemOnDeath` IL=8,
  `dropBackpack` IL=336, `PreferenceTracker`, `CalcCurrentBackpackSize`),
  typed `HandleRemoveRandomItems` overloads, `ShouldRemoveEquipmentOnDeath`
  now 1/4/6, `Empty*` bodies, new `EmptyEquipment`; backpack capacity is
  `BagSize` 48 base up to `MaxBagSize` 96 with `craftingBackpack`; PackMule
  `CarryCapacity` values changed.
- **2026-08-10:** Progression IL sizes re-verified: AddLevelExp IL=161, CalcId IL=4 (exact).
- **2026-08-07:** Progression.Update (IL=32) 1-s cadence MinEvent(5) fire +
  per-frame _expdeficit cvar; UpdateForSandbox fan-out + ProgressionClass
  Enabled/MaxLevel recompute (IL=22/52).
- **2026-08-07:** get_gameStage IL=124 daysLived clamp, biome/quest mods,
  passive 157, GlobalGameStageModifier.
- **2026-08-07:** AddLevelExp IL=161 apply order (bonus EffectManager, recursive).
- **2026-08-06:** Progression::Write blob layout (the PlayerDataFile
  progressionData stream) and ProgressionValue::Write; getExpForLevel exponent is
  Level+1 with 500/300 XML fallbacks; Progression::OnDeath is empty in V3.2.0 and
  the penalty runs through EntityPlayer::HandleClientDeath into the
  game_on_death_* gameevent sequences; AddXPDeficit formula and the two
  PassiveEffects ids; the death backpack is a client-side
  RequestToSpawnEntityServer; EntityNetworkStats read order behind
  NetPackagePlayerStats and its ToEntity writeback; EntityAddExpServer applies
  only to isEntityRemote; EntityAddExpClient / EntitySetSkillLevelClient bodies;
  NetPackageAddRemoveBuff server relay branch; EntityStats::SendStatChangePacket
  dedicated-server path; EnumStat literals; progression.xml V3.2.0 census.

- **2026-07-23:** Initial progression reversal (XP/level-up, perk purchase, calculated level, respec) with state machines.
