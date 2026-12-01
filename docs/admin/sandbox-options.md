# Sandbox options and presets (dedicated V3.2.0)

**Owns:** the `SandboxOptions` namespace: `BaseSandboxOption` and its typed
subclasses (`SandboxOptionFloat` / `SandboxOptionInt` / `SandboxOptionBoolean`),
the `SandboxOptionValueSet` family, `SandboxOptionManager` (singleton registry,
sandbox-code codec, preset store), `SandboxOptionPreset`,
`SandboxOverridesFromXml`, the `getsandboxoptions` console command, and how a
dedicated operator drives all of it through `serverconfig.xml`.
**Not:** the per-system gameplay effect of each option (loot, traders, crafting,
AI etc. have their own docs); the sandbox settings page data model and its UI
controllers (`XUiC_SandboxOptions`, `XUiC_SandBoxOptionEntry`,
`XUiC_SandboxPresetSelector`, `XUiC_SandboxSettingsDisplay`,
`XUiC_SandboxSettingsSaveAsPreset`, `XUiC_NewContinueGameSettings`), which are
narrated in
[sandbox-options-page.md](../gameplay/sandbox-options-page.md).
**Evidence:** `SandboxOptions.SandboxOptionManager`, `SandboxOptions.BaseSandboxOption`
(+ subclasses and value sets), `SandboxOptions.SandboxOptionPreset`,
`SandboxOverridesFromXml`, `ConsoleCmdGetSandboxOptions`, `GamePrefs`, `GameStats`,
`GameServerInfo`, `GameManager.StartAsServer` IL (dump locally with
`tools/src/DumpMethod`, git-ignored).
**Hub:** [`INDEX.md`](../INDEX.md). **Method:** [`re-methodology.md`](../meta/re-methodology.md).

V2 replaced most of the old per-pref difficulty knobs with a single **sandbox
options** system: 152 typed options, each restricted to a discrete value set,
serialized into one short **sandbox code** string that a server operator pastes
into `serverconfig.xml`. This doc reverses the type system, the codec, the
preset machinery, and the exact dedicated-server codepath that applies it all.

---

## 1. The typed option system

### 1.1 Class shape

```mermaid
classDiagram
  class BaseSandboxOption {
    SandboxOptions Option
    string OptionName
    string CategoryName
    string ValueSetName
    SandboxOptionValueSet ValueOptions
    bool IsEnabled
    bool NewUISection
    GetValue()/SetValue(string)
    SetValueFromIndex(int)/GetValueIndex()
    GetDefaultValue()/SetToDefault()/IsChanged()
  }
  class SandboxOptionFloat { float CurrentValue; float DefaultValue }
  class SandboxOptionInt { int CurrentValue; int DefaultValue }
  class SandboxOptionBoolean { bool CurrentValue; bool DefaultValue }
  BaseSandboxOption <|-- SandboxOptionFloat
  BaseSandboxOption <|-- SandboxOptionInt
  BaseSandboxOption <|-- SandboxOptionBoolean
  class SandboxOptionValueSet {
    string[] DisplayValues
    string[] AlternateDisplayValues
    GetValue(int, out object)
    IsValidIndex(int)
  }
  SandboxOptionValueSet <|-- SandboxOptionValueSetFloat
  SandboxOptionValueSet <|-- SandboxOptionValueSetInt
  SandboxOptionValueSet <|-- SandboxOptionValueSetBool
  BaseSandboxOption --> SandboxOptionValueSet : ValueSetName lookup
```

`BaseSandboxOption` carries identity (`SandboxOptions` enum id, display name,
category, value-set name, `NewUISection` layout flag) and a virtual
get/set surface in all three primitive flavors (`GetIntValue`, `GetFloatValue`,
`GetBoolValue`, plus index- and string-based accessors). Each concrete subclass
stores only `CurrentValue`/`DefaultValue` of its own primitive and implements
the virtuals; `OptionTypes` is `{Invalid, Int, Float, String, Bool}` but **no
`SandboxOptionString` class exists in V3.2.0 b9 either** (re-checked against the
V3.1.0 surface on 2026-08-06), so the `String=3` slot is still unused.

### 1.2 Discrete value sets, not min/max clamping

Options do not have free ranges. Every option points (by name) into
`SandboxOptionManager.ValueSets : Dictionary<string, SandboxOptionValueSet>`,
and a value set is a fixed array of permitted values with parallel display
strings (localization keys such as `goPercent`, `goZMWalk`, `goDisabled`).
`SetupOptions` registers 63 value sets. Example, decoded from the static array
init blob behind `DamageValues` (a `SandboxOptionValueSetFloat`):

```text
DamageValues = [0, 0.25, 0.35, 0.5, 0.65, 0.75, 0.85, 1, 1.25, 1.5, 2, 2.5, 3]
               (index 0 displays as "none", the rest via goPercent)
```

Validation is membership, not clamping:

- `SandboxOptionFloat.SetValue(string)` parses the float and **silently ignores**
  it unless `ValueOptions.GetFloatIndex(v) != -1` (exact membership scan).
- `SetValueFromIndex(int)` asks the set for the value at that index and **falls
  back to `DefaultValue`** when the index is invalid.

So an operator-supplied sandbox code can never produce an out-of-catalog value;
bad entries degrade to the default.

### 1.3 Option-to-option dependencies

A subclass-nested `DisabledOptionsOnValue` (`SandboxOptions[] DisabledOptions`,
trigger `Value`, `Inverted`, `AlwaysShowValuesOnEnabled`) links options: when the
owner sits at the trigger value, the listed options are disabled (e.g.
`StaminaUsage` at `0` disables `StaminaRegen`; `XPMultiplier` at `0` disables
`ShowXP`; `DeathPenalty` gates the lose/degrade-on-death suboptions). 16 such
links are built in `SetupOptions`. `SandboxOptionManager.IsEnabled(option)`
exposes the resulting `IsEnabled` flag; the cascade evaluation itself lives in
the settings UI (client surface).

---

## 2. The catalog: 165 options in 8 categories

`SandboxOptions.SandboxOptions` is a dense enum `0..164` (`Max = 165`; re-census
2026-08-21 from the Constant table: all 165 members have explicit sequential
values, no gaps), and `SandboxOptionManager.SetupOptions()` registers exactly
one option object per member: **81 float, 52 int, 32 boolean**, grouped by
`CategoryName` into `OptionsByCategory` (a
`DictionaryList<string, List<BaseSandboxOption>>`). The full id -> name ->
value-set map and all 65 value sets are machine-extracted into
[`tools/sandbox/sandbox_tables.json`](../../tools/sandbox/sandbox_tables.json)
(regenerated by `tools/sandbox/extract_sandbox_tables.py`); the table below is
the summary. For the V3.4.0 page order, the per-option label keys and the
display formatting, and the four V3.4.0 differences from that V3.2.0-era JSON
(the three `-1` tier defaults and the `ItemTierOptions` `-1` entry), see
[sandbox-options-page.md](../gameplay/sandbox-options-page.md) §2, §4.4 and §5.

| Category | Representative options (enum names) |
|---|---|
| General | `RangedDamage`/`MeleeDamage`/`BlockDamage`/`TerrainDamage`, `HeadshotMultiplier`, `IncomingDamage`, walk/run/crouch/jump speeds, `StaminaUsage`/`StaminaRegen`, `XPMultiplier`, `SkillGainRate`, `SkillPointsPerLevel`, `DeathPenalty` + drop/degrade-on-death suite, `InfectionRate` / **`InfectionChance`**, **`HungerMultiplier`**, **`ThirstMultiplier`**, **`StackSizeMultiplier`** (hard cap 30000 on item stacks; see [items.md](../gameplay/items.md)), `EncumbranceModifier`, `NewbieCoat`, `JarRefund` |
| Entities | `EnemySpawnMode`, `MaxEnemyTier`, **day/night density+respawn split** (`BiomeDayEnemyDensity`, `BiomeNightEnemyDensity`, `BiomeDayAnimalDensity`, `BiomeNightAnimalDensity`, `BiomeDayZombieRespawn`, `BiomeNightZombieRespawn`, `BiomeDayAnimalRespawn`, `BiomeNightAnimalRespawn`; V3.1 replaces a single `BiomeEnemyDensity` knob), `EntityDamage`/`EntityIncomingDamage`, `BlockDamageAI`/`BlockDamageAIBM`, `HeadshotMode`, zombie day/night/feral/BM speeds, `ZombieFeralSense`, `AISmellMode`, `ZombieRageChance`, `AllowZombieDigging`, `ZombiesEatAnimals`, health bars |
| World | `GlobalGSModifier`/`BiomeGSModifier`, `BiomeProgression`, `TemperatureSurvival`, `MaxTechType`, blood moon frequency/range/count/warning, air drops, `StormFreq`/`StormWarning`, `HeatMapSensitivity`, `DayNightLength`/`DayLightLength`, map/compass/markers/location-info toggles |
| Resources | `LootMaxTier`, loot/game/trader-stage modifiers, `LootRespawnDays`, `LootTimer`, `LootBagChance`, the 13 per-class abundance floats (food, drink, medical, ammo, ...), `TreasureMapChance`, mining/crop/seed/harvest outputs, `CropGrowthSpeed` |
| Crafting | `CraftingProgression`, `CraftingMaxTier`, `PointsPerMagazine`, `BackpackCrafting`, `WorkstationCrafting`, `SmeltingType`, crafting time/input/output, scrapping, dew collector and apiary time/input/output, **Chicken coop** (`ChickenCoopTime`, `ChickenCoopOutput`, `ChickenCoopInput`, `ChickenStressEvent`; held-entity chickens in [items.md](../gameplay/items.md)), `ItemDegradation`, `RepairTypes`, `MaxDegradationAmount` |
| Traders | `TradersEnabled`, `VendingEnabled`, `TraderHours`, `TraderProtection`, `TraderDialog`, `GlobalTSModifier`, `TraderMaxTier`, item abundance and reset intervals, buy/sell prices, `TraderBuyLimit` |
| Tasks | `ChallengesEnabled`, `QuestsEnabled`, intro quest/challenge toggles, `TraderToTraderQuestsEnabled`, `BuriedQuestsEnabled`, `POIQuestsEnabled`, `QuestsPerTier`, `QuestProgressionDailyLimit`, `StarterSkillPoints` |
| Misc | vehicle fuel/entity/block/self damage, `ElectricalOutput`, and the silly suite: `SillyCelebrate`, `SillyBigHeads`, `SillyTinyZombies`, `SillySounds`, `SillyLowGravity` (drives `Physics.gravity` scaling), `SillyBlackandWhite` (client rendering) |

The full id list is the enum itself (`mono bin/EnumList.exe "$ASM" <out>`,
then filter `SandboxOptions.` rows); ids are wire- and code-stable because the
sandbox code addresses options by enum value (next section).

### 2.1 Value sets (decoded 2026-08-21)

`SetupOptions` registers **65 value sets** (the catalog summary said 63 before
the IL census; the extra two are `MaxStackSize` and `FullChickenStressEvent`).
Numeric arrays come from `<PrivateImplementationDetails>` static fields via the
FieldRVA table (or inline `stelem` fills for `BloodMoonWarning`,
`Celebrate`, `HeadshotMode`, `ShowLocationTypes`, `TraderArea`):

| Value set | Type | Values |
|---|---|---|
| `AISmellMode` | int | 0 1 2 3 4 5 |
| `AirDropRandomTime` | int | 0 1 2 3 4 5 6 |
| `AirDrops` | int | 0 1 2 3 4 5 6 |
| `ApiaryInput` | float | 0 0.2 0.4 0.6 0.8 1 1.5 2 3 |
| `BackpackCrafting` | int | 0 1 2 3 |
| `BarterValues` | float | 0 0.25 0.5 0.75 1 1.25 1.5 1.75 2 3 4 |
| `BiomeEnemyDensity` | int | -1 0 1 2 3 4 5 |
| `BloodMoonCount` | int | 4 6 8 10 12 16 24 32 64 |
| `BloodMoonFrequency` | int | 0 1 2 3 4 5 6 7 8 9 10 14 20 30 |
| `BloodMoonRange` | int | 0 1 2 3 4 7 10 14 20 |
| `BloodMoonWarning` | int | 0 1 2 (inline) |
| `Celebrate` | int | 0 1 2 3 (inline) |
| `CollectorOutput` | float | 1 2 3 4 5 |
| `CropGrowthSpeed` | float | 1000 0 0.2 0.5 0.75 1 1.5 2 3 |
| `DamageValues` | float | 0 0.25 0.35 0.5 0.65 0.75 0.85 1 1.25 1.5 2 2.5 3 |
| `DamageValuesNoNone` | float | 0.25 0.35 0.5 0.65 0.75 0.85 1 1.25 1.5 2 2.5 3 |
| `DayLightLength` | int | 0 4 6 8 10 12 14 16 18 20 24 |
| `DayNightLength` | int | 10 20 30 40 50 60 90 120 |
| `DeathPenalty` | int | 0 1 2 3 |
| `DegradeItemsOnDeath` | int | 0 1 2 3 |
| `DewCollectorInput` | float | 0 1 2 3 |
| `DisabledLowDefaultHigh` | float | 0 0.25 0.5 1 1.5 2 |
| `DropOnDeath` | int | 0 1 2 3 4 5 6 |
| `DropOnQuit` | int | 0 1 2 3 4 5 |
| `Encumbrance` | float | 10 1.35 1 0.7 0.35 0 |
| `FullChickenStressEvent` | int | 0 1 2 3 4 5 |
| `Gravity` | float | 0.5 0.6 0.7 0.8 0.9 1 |
| `HeadshotMode` | int | 0 1 2 3 4 5 (inline) |
| `ItemTierOptions` | int | 1 2 3 4 5 6 |
| `JarRefund` | float | 0 0.05 0.1 0.2 0.3 0.4 0.5 0.6 0.7 0.8 0.9 1 |
| `JumpStrength` | float | 0 0.5 1 1.25 1.5 2 3 |
| `LootAbundanceValues` | float | 0 0.25 0.35 0.5 0.65 0.75 0.85 1 1.25 1.5 2 3 4 5 |
| `LootRespawnDays` | int | -1 5 7 10 15 20 30 40 50 |
| `LoseItemCount` | int | 1 2 3 4 5 6 7 8 9 10 |
| `LoseItemsOnDeathType` | int | 0 1 2 3 4 5 |
| `LowDefaultHigh` | float | 0.25 0.5 1 1.5 2 |
| `MaxChunkAge` | int | -1 1 3 5 7 10 20 30 40 50 75 100 |
| `MaxDegradationAmounts` | float | 0 0.05 0.1 0.15 0.2 0.25 |
| `MaxEnemyType` | int | 0 1 2 3 4 5 |
| `MaxStackSize` | float | 0.25 0.5 0.75 1 1.25 1.5 1.75 2 2.5 3 4 5 |
| `MaxTechType` | int | 0 1 2 3 4 |
| `PlayerSpeedValues` | float | 0 0.25 0.5 0.6 0.7 0.8 0.9 1 1.1 1.2 1.3 1.4 1.5 2 3 |
| `PlayerSpeedValuesWithNone` | float | 0.25 0.5 0.6 0.7 0.8 0.9 1 1.1 1.2 1.3 1.4 1.5 2 3 |
| `PointsPer` | int | 0 1 2 3 4 5 6 7 |
| `QuestPerDay` | int | -1 1 2 3 4 5 6 7 8 9 10 |
| `QuestPerTier` | int | 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 |
| `RepairTypes` | int | 0 1 2 3 |
| `ShowLocationTypes` | int | 0 1 2 (inline) |
| `ShowXP` | int | 0 1 2 3 |
| `SkillGainRate` | int | 1 2 3 4 5 |
| `SlowToFast` | int | 0 1 2 3 4 5 |
| `SmeltingType` | bool | false/true |
| `SpeedValues` | float | 0 0.25 0.5 0.75 1 1.25 1.5 2 3 |
| `StaminaRegen` | float | 0.25 0.5 0.75 1 1.25 1.5 2 3 |
| `StaminaUsage` | float | 0 0.25 0.5 0.75 1 1.25 1.5 1.75 2 |
| `StarterSkillPoints` | int | 0 1 2 3 4 5 6 7 8 9 10 |
| `StormFrequency` | float | 0 0.5 1 1.5 2 3 4 5 |
| `TraderArea` | int | -1 1 2 3 4 5 6 7 14 (inline) |
| `TraderHourPresets` | int | 0 1 2 3 4 5 6 |
| `TraderResetInterval` | int | -1 1 2 3 4 5 6 7 14 |
| `XPGain` | float | 0 0.25 0.5 0.75 1 1.25 1.5 1.75 2 3 5 |
| `YesNo` | bool | false/true |
| `ZombieFeralSense` | int | 0 1 2 3 |
| `ZombieRageChance` | float | 0 0.15 0.3 0.35 0.4 0.5 0.6 0.75 0.9 1 |
| `ZombieSpeeds` | int | 0 1 2 3 4 |

Default values per option (the `default` field in the JSON) are the literal
ctor argument; e.g. `XPMultiplier=1.0`, `BloodMoonFrequency=7`,
`BloodMoonRange=0`, `BloodMoonEnemyCount=8`, `ShowHealthBars=false`,
`DayNightLength=60`, `DropOnDeath=1`. Note some value-set names are reused
across options (`StaminaUsage` also backs `HungerMultiplier`/`ThirstMultiplier`,
`DamageValues` backs the whole damage suite, `ZombieSpeeds` backs the zombie
speed options), so the JSON option table, not the set names alone, is the
authority for id -> set.

---

## 3. The sandbox code

The entire configuration serializes to one string, the **sandbox code**, built
by `SandboxOptionPreset.saveOptionsToCode` and parsed by
`SandboxOptionManager.LoadOptionsFromCode`:

```text
code := <version char> ( <option: 2 letters> <valueIndex: 1 letter> )*
```

- The first character is a format version, currently `'A'` (`currentVersion`,
  set in the static ctor). A code with any other first char is rejected.
- Each following 3-letter group is one non-default option: the option's enum
  value in base-26 (`Alpha2ToIndex`: `"AA"` = 0, `"AB"` = 1, ... up to 675) plus
  the selected index into its value set (`AlphaToIndex`: `'A'` = 0 ... `'Z'`).
- Decoding first does `ResetAllToDefault()`, then applies each group via
  `SetValueFromIndex`; unknown option ids are skipped, invalid indices become
  defaults (1.2). Only changed options are emitted, so the default game is just
  `"A"` plus nothing.

The stock `serverconfig.xml` ships
`SandboxCode = "AAAJABJACJADJARFBNC"` with a comment that it encodes the
Adventurer difficulty preset, i.e. six changed options. Decoding (option
enum value = base-26 of the 2-letter group; value = index into the set from
2.1):

```text
AAAJ -> option 0  RangedDamage    index 9 -> 1.5
ABJ  -> option 1  MeleeDamage     index 9 -> 1.5
ACJ  -> option 2  BlockDamage     index 9 -> 1.5
ADJ  -> option 3  TerrainDamage   index 9 -> 1.5
ARF  -> option 17 IncomingDamage  index 5 -> 0.75
BNC  -> option 39 ZombieFeralSense index 2 -> 2
```

(Note the last group is option **39** - `B*26+N = 39` - not 13; the shipped
code turns the zombie feral-sense smell mode up to 2. Option enum value 0 is
`RangedDamage`; there is no reserved id 0 in the codec.)

**The six difficulty preset codes (extracted 2026-08-26).** The presets live
in the bundled TextAsset `Data/Sandbox/sandbox_presets`
(`LoadInternalPresets` IL=43 `Resources.Load`); the dedi ships no copy and
its bundles hold no TextAsset (the dedicated catalog is empty). The TextAsset
is present in the CLIENT install's `7DaysToDie_Data/data.unity3d` and
extracts with UnityPy (see `tools/sandbox/extract_preset_codes.py`; raw XML
committed as `tools/sandbox/sandbox_presets.xml`). Decoding the
Difficulty-category presets with the §3 codec + the §2.1 value sets:

| Difficulty | code | IncomingDamage (17) | EntityIncomingDamage (42) | Ranged/MeleeDamage (0/1) |
|---|---|---|---|---|
| Scavenger | `AAAKABKARDBNB` | 0.5 | 1.0 | 2.0 |
| Adventurer | `AAAJABJARFBNC` (default) | 0.75 | 1.0 | 1.5 |
| Nomad | (empty = all defaults) | 1.0 | 1.0 | 1.0 |
| Warrior | `AAAGABGARJ` | 1.5 | 1.0 | 0.85 |
| True Survivalist | `AAAEABEARKBNE` | 2.0 | 1.0 | 0.65 |
| Insane | `AAADABDARLBNF` | 2.5 | 1.0 | 0.5 |

`EntityIncomingDamage` never appears in a difficulty code, so it stays at
its default 1.0 on every tier. The `IncomingDamage` (17) ladder is the
zombie→player damage multiplier consumed by
`ItemActionAttack.difficultyModifier` (IL=44) via
`UpdateInGameValuesWithSandboxOptions`; the Ranged/MeleeDamage columns are
the client-side attack-percent legs (the dedi never re-scales claimed C2S
strength). This unblocks the previously RE-blocked GameDifficulty ladder
(GAP row "World borders / difficulty tiers"): the six preset codes + value
sets fully determine the per-difficulty modifiers.

---

## 4. SandboxOptionManager: lifecycle and accessors

`SandboxOptionManager.Current` is a lazy singleton. On the dedicated server the
`GameEntrypoint` startup coroutine calls `Init()` once (double-init logs a
warning), which runs `SetupOptions()` (register 63 value sets + 152 options)
and `LoadPresets()`; the same coroutine then calls
`GamePrefs.SetupSandboxReferences()` and `GameStats.SetupSandboxReferences()`
(section 6). Static accessors serve the whole codebase:

**`GamePrefs.SetObject(prop, value)` (IL=5 -> SetObjectInternal IL=38):** the
pref setter - bounds check ("Trying to set non-existing pref" error), skip when
both values null or `existing.Equals(value)`, else store and
`notifyListeners(prop)` (IL=24: every registered `IGamePrefsChangedListener`
`OnGamePrefChanged(pref)` plus the static `OnGamePrefChanged` action).
**`GamePrefs.GetObject(prop)` (IL=20):** bounds check
("Trying to access non-existing pref" -> null), else `propertyValues[prop]`
(no sandbox routing in the pref getter; sandbox reads go through
`SandboxOptionManager`).

| Accessor | Behavior |
|---|---|
| `GetFloat / GetInt / GetBool / GetIndex(option)` | Current value; unknown id returns 0/false. If the option is in `overrideList` (section 7) the **default** value is returned instead |
| `GetOption / GetOptionType / IsEnabled / IsOverriden` | Registry queries |
| `SetOption(option, v)` overloads, `SetOptionToDefault`, `ResetAllToDefault` | Mutators (UI/preset side) |
| `LoadOptionsFromCode(code)` / `LoadOptionsFromCode(code, preset)` | Decode into live options, or into a preset's `PresetValues` dictionary without touching live state |
| `UpdateInGameValuesWithSandboxOptions(bool)` | Fan-out application pass (section 5) |
| `SetWorldAndGame(world, game)` | Names for the save the UI edits (menu path) |

---

## 5. Applying options: one pass, ~130 static fields

Nothing reads option objects per-frame. After the options are loaded,
`UpdateInGameValuesWithSandboxOptions` performs one push of every value into
cached static fields on the consuming systems (130 distinct `stsfld` targets
at 132 sites, machine-counted 2026-08-11), plus a few side effects:

- **Combat/items:** `ItemActionAttack.{RangedDamagePercent, MeleeDamagePercent,
  BlockDamagePercent, HeadshotMultiplier, IncomingDamageModifier, ...}`,
  `ItemAction.ItemDegradationModifier`, `ItemAction.RepairType`
  ([combat-damage.md](../gameplay/combat-damage.md), [items.md](../gameplay/items.md)).
- **Entities/AI:** `EntityFactory.{EnemySpawnMode, MaxEntityTier}`,
  `EAIManager.FeralSense`, `EntityMoveHelper.AllowZombieDigging`,
  `AIDirectorBloodMoonComponent.{BloodMoonFrequency, BloodMoonRange,
  BloodMoonEnemyCount}`, `AIDirector.HeatMapSensitivityModifier`,
  `EntityHuman.SetupRageChance(...)`
  ([entity-ai.md](../entities/entity-ai.md), [aidirector.md](../entities/aidirector.md),
  [spawning.md](../gameplay/spawning.md)).
- **Loot/economy:** the `LootContainer.*CountModifier` family, `LootMaxTier`,
  `LootBagChance`, `TreasureMapChance`, `TraderInfo.*`, `TraderManager.VendingEnabled`
  ([loot-economy.md](../gameplay/loot-economy.md)).
- **Progression/crafting:** `Progression.{XPGain, SkillPointsGainRate,
  SkillPointsPerLevel, ShowXPType}`, the `XUiM_Recipes.*` crafting modifiers,
  `BlockPlantGrowing.CropGrowthModifier` ([progression.md](../gameplay/progression.md),
  [crafting-recipes.md](../gameplay/crafting-recipes.md)).
- **World/misc:** `World.{BiomeProgressionEnabled, TemperatureSurvival,
  MapEnabled, StormFrequency}`, `SkyManager` all-day/all-night flags,
  `PowerSource.PowerOutputModifier`, `EntityVehicle.*` damage/fuel modifiers,
  `Physics.gravity` scaling from the stored `originalGravity`
  ([weather-environment.md](../gameplay/weather-environment.md),
  [vehicles-drones-turrets.md](../gameplay/vehicles-drones-turrets.md),
  [tile-entities-power.md](../gameplay/tile-entities-power.md)).
- **Helpers:** `SetupBloodMoonWarningTimes`, `SetupAirDropTimeRanges`,
  `SetupLostItemsOnDeathValues` compute derived values and write them into
  `GameStats`. `SetupLostItemsOnDeathValues` (IL=70, exact) maps the
  `DropOnDeath` option (SandboxOptions 23) to
  `EntityPlayerLocal.LostItemOnDeathMin/Max`: option 1 -> [1,3], 2 -> [1,5],
  3 -> [1,10], 4 -> [1,20], 5 -> [3,5], 6 -> [5,7], 7 -> [5,10], 8 -> [7,10],
  9 -> [10,15], 10 -> [15,20], else unchanged; then mirrors options 26/27/28
  into `GameStats` 35/33/34.
- **Silly world options** (`SillyBigHeads`, `SillyTinyZombies`) are applied by
  the nested `UpdateWorldOptionsWithSandboxOptions` through `GameEventManager`
  sequences ([game-events.md](../content/game-events.md)).

When running as server (not client), the pass also mirrors six values into the
**legacy `GamePrefs`** (`XPMultiplier`, `BlockDamagePlayer`, `BlockDamageAI`,
`BlockDamageAIBM`, `LootAbundance`, `LootRespawnDays`, `XPMultiplier`) and the
matching `GameStats`, which keeps the server browser and old consumers coherent.

**Operational consequence (live-verified 2026-08-11):** a `0`/`false` value in
`serverconfig.xml` for a sandbox-driven option does **not** disable it - the
option value comes from the sandbox preset/default, not the raw pref. On a
stock server whose config sets `AirDropFrequency=0`, `AirDropMarker=false`,
`BloodMoonFrequency=0`, live `getgamestat` reads `AirDropFrequency = 3`,
`AirDropMarker = True`, `BloodMoonDay = 7` and the stock cadence applies.
Real control needs the sandbox preset or non-zero values (see the
`SetupAirDropTimeRanges` / `SetupBloodMoonWarningTimes` helpers above and
[aidirector.md](../entities/aidirector.md)).

A second, per-entity slice exists: `EntityStats.UpdateSandboxOptions` copies
`StaminaRegen`/`StaminaUsage` into `Stat.GainSandboxModifier`/`LossSandboxModifier`
([entity-stats.md](../entities/entity-stats.md)), and `EntityPlayer.StartJumpMotion` reads
`JumpStrength` live.

---

## 6. The GamePrefs / GameStats bridge

The clever part of the V2 migration: legacy readers were not rewritten.
`GamePrefs.SetupSandboxReferences()` walks the whole pref table and, for every
`EnumGamePrefs` member whose **name parses as a `SandboxOptions` member**
(`Enum.TryParse`), stores the live option object in a `sandboxReferences[]`
array indexed by pref id. `GamePrefs.GetInt/GetFloat/GetBool` then check that
array **first**:

```text
GamePrefs.GetInt:  IL_0000 ldsfld sandboxReferences; ... callvirt BaseSandboxOption::GetIntValue()
```

So any code calling `GamePrefs.GetInt(EnumGamePrefs.BloodMoonFrequency)` is
transparently redirected to the sandbox option; the stored pref value is dead
for those ids (writes still go to the pref store, reads never see them).
`GameStats.SetupSandboxReferences()` does the same for the stats table, with two
name mismatches special-cased: `EnumGameStats.BlockDamagePlayer` maps to
`SandboxOptions.BlockDamage` and `EnumGameStats.LootAbundance` to
`SandboxOptions.GlobalLootCount`.

**Read routing (`GameStats.GetInt` IL=34):** on the **server** (not client),
the sandbox reference is consulted first: `sandboxReferences[stat] != null` →
`BaseSandboxOption.GetIntValue()`; otherwise the raw `propertyValues[stat]`
box (InvalidCastException logged). So the sandbox override is live in the read
path for server sim, not just the write/broadcast path. **Writes** do **not**
route through the sandbox: every `Set` overload boxes into `SetObject`
(IL=12), which stores `propertyValues[stat]` and fires
`OnChangedDelegates?.Invoke(stat, value)`.

---


### 6.1 `GameStats` property table and net blob (verified)

`EnumGameStats` runs **0 .. 81** with sentinel `Last=81` (**82** named values
including `Last`). `GameStats.initPropertyDecl` (IL=702) builds
`propertyList: PropertyDecl[]` (one row per stat the engine tracks).

`GameStats.Write` (IL=60) walks `propertyList` and emits **only** rows with
`bPersistent=true`, typed by `PropertyDecl.type`:

| EnumType switch | Wire |
|---|---|
| 0 | `i32` (`GetInt`) |
| 1 | `f32` (`GetFloat`) |
| 2 | `string` (`GetString`) |
| 3 | `bool` (`GetBool`) |
| 4 | `string` base64 of `GetString` (`Utils.ToBase64`) |

There is **no** name/id prefix per field: reader must use the same
`propertyList` order and `bPersistent` filter. That blob is what
`NetPackageGameStats.Setup` captures into a pooled stream; the package wire is
`i16 length` + bytes ([protocol-packages.md](../network/protocol-packages.md) section 6.19,
[aidirector.md](../entities/aidirector.md) network table).

`SetupSandboxReferences` (IL=65) maps each `PropertyDecl.name` to a
`SandboxOptions` entry by enum name parse, with special cases stats **59** and
**75** (BlockDamagePlayer / LootAbundance name mismatches already noted above).

`GameStats.initDefault` (IL=29) seeds `propertyValues[name] = defaultValue`
for every `PropertyDecl`; `GetStatType(eProperty)` (IL=31) is the linear
`propertyList` scan returning `PropertyDecl.type` as `EnumType?` (null when the
stat is not registered).

**Accessors:** the typed getters read `propertyValues[stat]` with an
`InvalidCastException` fallback (logged + type default): `GetInt` (IL=34),
`GetFloat` (IL=34), `GetBool` (IL=34), `GetString` (IL=18, empty-string
fallback). `GetInt`/`GetFloat`/`GetBool` first consult
`sandboxReferences[stat].Get*Value()` **on a client** when the sandbox
reference exists (the sandbox-override read path; the server uses the plain
array).

**`GameStatsBridge` (nested in `GameManager`):** mirrors a fixed set of
`EnumGameStats` (60, 73, 74, 75, 77, 78, 79, 80) into static float fields
that gameplay math reads instead of the store. `Init` (IL=49) re-subscribes
`GameStats.OnChangedDelegates` and snapshots every stat via
`UpdateStaticFields`, which writes `Progression.XPGain`,
`EntityPlayer.GlobalGameStageModifier` / `BiomeGameStageModifier` /
`GlobalLootStageModifier` / `BiomeLootStageModifier`,
`ItemActionAttack.EntityBlockDamagePercent` / `BMBlockDamagePercent`, and
`LootContainer.GlobalCountModifier` (percent stats converted with
`ToFloatPercent` = `Convert.ToSingle(v) / 100`).

## 7. Presets

`SandboxOptionPreset` is a named bag of changed options:
`Name`, `LocalizedName`, `Group`, `Description(Key)`, `Icon`,
`DifficultyRating`, `IsDefault`, `AlwaysShowOptions`, flags
`IsCustomPreset` / `IsModded` / `IsUserPreset`, and
`PresetValues : Dictionary<SandboxOptions, int>` (option -> value-set index).
Its `SandboxCode` property re-encodes `PresetValues` via `saveOptionsToCode`.
`LoadPresets()` merges three sources:

| Source | Loader | Group |
|---|---|---|
| Built-in asset `Data/Sandbox/sandbox_presets` (Unity `Resources.Load` TextAsset; extracted 2026-08-26, raw XML committed as `tools/sandbox/sandbox_presets.xml`) | `LoadInternalPresets` -> `LoadPresetFromXml` per `<preset>` | from `category` attr |
| Mod XML `Data/Config/sandbox_overrides.xml` `<preset>` elements | `SandboxOverridesFromXml.CreateOverrides` (hooked into `WorldStaticData`, so config-mod patchable) | `"Modded"` |
| User files `<UserDataDir>/Presets/*.xml` | `LoadPreset(`XmlFile`)` (`<preset><property name="code|description|icon" value=.../></preset>`) | `"User"` |

`<preset>` attributes understood by `LoadPresetFromXml`: `name`,
`localized_name`, `description`, `description_key`, `icon`, `default`,
`difficulty_rating`, `always_show`, `category`, and `code` (decoded into
`PresetValues` by `StoreOptionsInPresetFromCode`). A static `CustomPreset`
("Custom" / `sandboxPresetGroupCustom`) represents unsaved edits. Lookup surface:
`GetPreset(name)`, `GetPresetByCode(code)`, `GetDefaultPreset()`,
`GetAllPresetGroups()` / `GetPresetsForGroup(group)`,
`GetChangedPresetOptions(...)` (used by the server-start analytics event).
Saving (`SaveCurrentSettings` -> `SaveCurrentToNewPreset` -> `SavePresetToFile`)
writes `<UserDataDir>/Presets/<name>.xml`; this is menu-side machinery, present
but idle on a headless server. The experimental branch adds
`GetOptionNameValueDictionaryFromPreset(preset)` (name -> value dictionary
export). It was experimental-only on V3.0.1 and **has since shipped**: it is
present in V3.2.0 b9 on `SandboxOptionManager` and called from `GameManager`
(re-checked 2026-08-06; it was experimental-only on V3.0.1).

### 7.1 Mod overrides (`sandbox_overrides.xml`)

Besides mod presets, the same file supports
`<sandbox_override option="MaxEnemyTier"/>`: `AddOverride` puts the id into
`overrideList`, which (a) forces every accessor to return the **default** value
regardless of the loaded code and (b) marks the option locked in the UI. The
shipped file documents both elements and lists every option name; `Reload`
(config-mod reload path) calls `RemoveOverrides` first, so overrides follow the
active mod set.

---

## 8. Dedicated server flow

```mermaid
flowchart TD
  SC[serverconfig.xml\nSandboxCode / SandboxPreset] --> GP[GamePrefs 296 / 295]
  ENTRY[GameEntrypoint coroutine] --> INIT[SandboxOptionManager.Init\nSetupOptions + LoadPresets]
  INIT --> BR[GamePrefs/GameStats\nSetupSandboxReferences]
  GP --> SAS[GameManager.StartAsServer]
  SAS -->|LoadOptionsFromCode GetString 296| MGR[live options]
  SAS --> IG[GameStateManager.InitGame\nGameModeAbstract.Init copies\npref 296 to GameStats.SandboxCode 71]
  MGR --> UPD[UpdateInGameValuesWithSandboxOptions\n130 static fields + GameStats/GamePrefs mirror]
  UPD --> GSI[GameServerInfo.BuildGameServerInfo\npublishes SandboxPreset/SandboxCode\n+ StockSettings flag]
  IG --> SYNC[GameStats sync to clients]
  SYNC --> CL[client AfterPlayerRespawn:\nLoadOptionsFromCode GameStats 71\n+ local Update pass]
```

Operator-facing facts:

- `EnumGamePrefs.SandboxPreset = 295` and `SandboxCode = 296` are the two
  `serverconfig.xml` properties. The shipped config only carries `SandboxCode`
  (with the copy-from-menu workflow described in its comment); `SandboxPreset`
  is a preset **name** used for server-browser display and the stock-settings
  check, not for loading values. The code string is the authority.
- `StartAsServer` warns if the manager was not initialized
  ("`Sandbox Option Manager not initialized before starting server, ...`") and
  then decodes pref 296. A malformed code (wrong version char) simply leaves
  every option at default; there is no startup failure.
- `GameModeAbstract.Init` copies pref 296 into `EnumGameStats.SandboxCode (71)`
  (with `SandboxPreset = 70` alongside). `GameStats` replicate to clients, and a
  joining client decodes `GameStats.GetString(71)` in
  `EntityPlayerLocal.AfterPlayerRespawn` and runs its own update pass, so the
  whole 152-option state syncs through **one string** instead of 152 packets.
- `GameServerInfo.BuildGameServerInfo` publishes `GameInfoString.SandboxPreset
  (18)` / `SandboxCode (19)` to the server browser and derives
  `GameInfoBool.StockSettings` from whether the named preset exists and is
  neither custom, modded, nor user-made ([platform-auth.md](../admin/platform-auth.md)
  server advertising).

### 8.1 Admin surface

- **Console** ([console-commands.md](../admin/console-commands.md)):
  `getsandboxoptions` / `gso` (permission 1000, "Gets the current game's
  Sandbox Options") reads `GameStats.SandboxCode`, decodes it into a scratch
  preset, and prints per category
  `Option <enum>: <value>/<text> (default: <value>/<text>)`. The optional bool
  argument is a **show-all flag** (print every option, not just the changed ones);
  the command hardcodes `_logToConsole = true`, so it never routes to the log. Log
  routing exists only on the `startGameCo` startup dump path.
- **Web dashboard** ([webserver.md](../admin/webserver.md)): REST `SandboxSettings`
  endpoint (`?code=&onlyChanged=&detailed=`) decodes the given code (default:
  the live `GameStats` code) and returns the option list as JSON.

---

## 9. XML requirement hooks (same name, different classes)

Three **global-namespace** classes named `SandboxOptionBool` / `SandboxOptionInt`
/ `SandboxOptionFloat` are not options at all: they are `RequirementBase`
subclasses (`ParseXAttribute` reads an `option="<enum name>"` attribute,
`IsValid(MinEventParams)` queries `SandboxOptionManager`), letting buffs/items
XML gate effects on sandbox settings ([minevents.md](../content/minevents.md),
[buffs.md](../gameplay/buffs.md)). Parallel adapters exist per subsystem:
`LootEntryRequirementSandboxOption` (loot lists),
`GameEvent.SequenceRequirements.RequirementSandbox{Bool,Int,Float}`
([game-events.md](../content/game-events.md)),
`Twitch.TwitchRequirementSandbox{Bool,Int,Float}`
([twitch-integration.md](../social/twitch-integration.md)),
`DialogRequirementCanTrade` / `DialogRequirementQuests*` (trader dialog), and
`BlockPlaceholderMap` consults options when replacing placeholder blocks
([blocks.md](../world/blocks.md), [world-generation.md](../world/world-generation.md)).

---

## Related docs

| Doc | Role |
|---|---|
| [server-lifecycle.md](../admin/server-lifecycle.md) | `StartAsServer` sequence that loads and applies the code |
| [console-commands.md](../admin/console-commands.md) | Command registry hosting `getsandboxoptions`/`gso` |
| [webserver.md](../admin/webserver.md) | REST `SandboxSettings` endpoint |
| [server-lifecycle.md](../admin/server-lifecycle.md) / this doc §4 | `GetOptionNameValueDictionaryFromPreset` (preset → name/value dict; used by admin/UI paths) |
| [loot-economy.md](../gameplay/loot-economy.md) | Loot abundance/tier consumers |
| [combat-damage.md](../gameplay/combat-damage.md) | Damage-percent consumers |
| [entity-ai.md](../entities/entity-ai.md) / [aidirector.md](../entities/aidirector.md) | Zombie speed, feral sense, blood moon consumers |
| [progression.md](../gameplay/progression.md) / [crafting-recipes.md](../gameplay/crafting-recipes.md) | XP/skill/crafting consumers |
| [entity-stats.md](../entities/entity-stats.md) | Per-stat gain/loss sandbox modifiers |
| [mod-loading.md](../admin/mod-loading.md) | Config-mod path that patches `sandbox_overrides.xml` |
| [full-surface.md](../meta/full-surface.md) | Whole-assembly map |
| [re-methodology.md](../meta/re-methodology.md) | How this was reversed |

**Catalogued-leaf index (narrated for the coverage census):**

| Leaf | base | key methods |
|---|---|---|
| `EnumGamePrefGroup` |  |  |
| `SandboxOptionValueSetBool` |  |  |
| `SandboxOptionValueSetInt` |  |  |

**Server-relevant classified leaves (re-narrated for the coverage census):**

| Leaf | base | key methods |
|---|---|---|
| `SandboxOptionValue` | ValueType |  |
| `SandboxPresetGroupData` | ValueType | Equals, GetHashCode, Equals |
| `SandboxPresetInfo` | ValueType | Equals, GetHashCode, Equals |

## Changelog

- **2026-08-26:** The 2026-08-25 BLOCKED note is resolved: the
  `sandbox_presets` TextAsset is present in the CLIENT install's
  `data.unity3d` and extracts with the pinned UnityPy; raw XML committed as
  `tools/sandbox/sandbox_presets.xml` with the decoder
  `tools/sandbox/extract_preset_codes.py`. All six difficulty preset codes
  are now pinned (section 3 table above).
- **2026-08-21:** Full IL census of `SetupOptions`: 165 options (81 float / 52
  int / 32 bool), 65 value sets, all decoded from `<PrivateImplementationDetails>`
  FieldRVA arrays (or inline stelem fills) into
  `tools/sandbox/sandbox_tables.json` via the reproducible
  `tools/sandbox/extract_sandbox_tables.py` (dnfile + dncil). Corrected the
  earlier "152 options / 63 sets / Max=152" census (undercount) and the
  Adventurer code decode (last group `BNC` is option 39 ZombieFeralSense, not
  13). Added the complete value-set table (2.1) and per-option defaults.
- **2026-08-25:** IncomingDamage/EntityIncomingDamage per-difficulty ladder
  extraction BLOCKED (asset access): the six difficulty presets come from a
  Unity Resources TextAsset - LoadInternalPresets (IL=43) runs
  `Resources.Load("Data/Sandbox/sandbox_presets")`, parses the text as XML and
  feeds `<preset name=... code=.../>` elements to LoadPresetFromXml (IL=154,
  code via LoadOptionsFromCode, section 3). The asset is not extractable from
  either shipped install: resources.resource returns 0 objects under
  UnityPy 1.25.3 in both the dedicated server and the full client, and no
  sandbox TextAsset exists in data.unity3d (8255 objects, zero TextAssets),
  Data/Bundles, the Addressables bundles, or StreamingAssets/aa (catalog
  empty on the dedi). Pinned instead: the two value sets (section 2.1,
  DamageValues / DamageValuesNoNone for options 17/42), option 17
  (IncomingDamage) = 0.75 at Adventurer via the shipped serverconfig code
  (section 3), option 42 (EntityIncomingDamage) default 1.0, both statics
  default 1.0 in ItemActionAttack .cctor (ItemActionAttack.il.txt:3035), set
  per-world from options 17/42 in UpdateInGameValuesWithSandboxOptions
  (SandboxOptionManager.il.txt IL_040C-IL_041F). A future extraction needs the
  Unity bundle containing the presets (or an in-game dump of the preset codes).
- **2026-08-11:** GamePrefs/GameStats IL re-verified: SetObject IL=5, SetObjectInternal IL=38, notifyListeners IL=24, GetObject IL=20, GameStats.GetInt/GetFloat/GetBool IL=34, GetString IL=18, SetObject IL=12, initPropertyDecl IL=702, Write IL=60, SetupSandboxReferences IL=65, initDefault IL=29, GetStatType IL=31, GameStatsBridge.Init IL=49 (exact).
- **2026-08-10:** GameStats IL re-verified: initPropertyDecl IL=702, Write IL=60, SetupSandboxReferences IL=65, initDefault IL=29 (exact).
- **2026-08-10:** GamePrefs/GameStats IL sizes re-verified: SetObjectInternal IL=38, GetObject IL=20, GameStats.GetInt IL=34 (exact).
- **2026-08-08:** Catalogued-leaf index added (narrates the family's remaining
  catalogued leaves for the coverage census).

- **2026-08-08:** GameStatsBridge static mirror of GameStats into gameplay float statics.
- **2026-07-28:** EnumGameStats 0..81 census; GameStats.Write persistent typed stream.

- **2026-07-24:** Initial sandbox-options reversal: typed option system (152
  options, discrete value sets, membership validation with default fallback,
  DisabledOptionsOnValue links), sandbox-code codec (version char + base-26
  triples), preset sources (internal asset, sandbox_overrides.xml, user
  Presets dir), the GamePrefs/GameStats name-bridge redirect, the dedicated
  StartAsServer apply path with its 130-field fan-out and one-string client
  sync, mod overrides, and the getsandboxoptions/REST admin surface.
