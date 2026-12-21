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
at 132 sites, machine-counted 2026-08-11; the V3.4.0 b10 remeasurement in
5.1 counts 133 sites over the same 130 targets), plus a few side effects:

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
  `SetupLostItemsOnDeathValues` compute derived values and write static fields
  (plus a few `GameStats`). `SetupLostItemsOnDeathValues` (IL=70, exact) maps
  `LoseItemsOnDeathCount` (SandboxOptions 23, read at `IL_0000` of the helper)
  to `EntityPlayerLocal.LostItemOnDeathMin/Max`: option 1 -> [1,3], 2 -> [1,5],
  3 -> [1,10], 4 -> [1,20], 5 -> [3,5], 6 -> [5,7], 7 -> [5,10], 8 -> [7,10],
  9 -> [10,15], 10 -> [15,20], else unchanged; then mirrors options 26/27/28
  into `GameStats` 35/33/34. Earlier text here called option 23 `DropOnDeath`;
  the IL wins: `DropOnDeath` is option 27, read at `IL_05DA` of the pass and
  stored into `EntityPlayerLocal.DropOnDeathOption`, and it reaches `GameStats`
  33 only through the helper.
- **Silly world options** (`SillyBigHeads`, `SillyTinyZombies`) are applied by
  the nested `UpdateWorldOptionsWithSandboxOptions` through `GameEventManager`
  sequences ([game-events.md](../content/game-events.md)).

When running as server (not client), the pass also mirrors six options into the
**legacy `GamePrefs`** and the matching `GameStats`, which keeps the server
browser and old consumers coherent: 18 `XPMultiplier` -> pref 111 / stat 60,
2 `BlockDamage` -> pref 84 / stat 59, 32 `BlockDamageAI` -> pref 85 / stat 73,
33 `BlockDamageAIBM` -> pref 86 / stat 74, 78 `GlobalLootCount` -> pref 87 /
stat 75, 75 `LootRespawnDays` -> pref 88 / stat 76. The `GamePrefs` half is
guarded by `ConnectionManager.IsClient` (`IL_07A3`-`IL_07BD`); the `GameStats`
half runs on clients too (`IL_07F4`-`IL_0824`).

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

### 5.1 Per-option fan-out (V3.4.0 b10, client assembly)

**Provenance.** This table is dumped from the CLIENT install's
`7DaysToDie_Data/Managed/Assembly-CSharp.dll`, V3.4.0 b10 (11,980,288 bytes,
sha256 `cb54022ccc862aa673e0ee55dafe67d842b364c80df6916958d171e959656c58`),
with `tools/src/DumpMethod`; the dump itself stays in the git-ignored scratch
tree. The V3.4.0 dedicated-server assembly is not installed on this machine, so
these are the client build's offsets; the pass is the same managed method on
both. `SandboxOptionManager.UpdateInGameValuesWithSandboxOptions` is IL=744 and
its four helpers are `SetupBloodMoonWarningTimes` IL=15,
`SetupAirDropTimeRanges` IL=124, `SetupLostItemsOnDeathValues` IL=70 and
`UpdateWorldOptionsWithSandboxOptions` IL=19. The pass body carries 133 `stsfld`
sites over 130 distinct static targets, plus the `GamePrefs` / `GameStats`
writes and the call sites named below. The client has since auto-updated to
V3.5.0 b16 (build `27246757`, `Assembly-CSharp.dll` sha256 `fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f`, 12038144 bytes); this table's offsets remain the V3.4.0 b10 client read and were not
re-dumped from V3.5.0.

**How to read a row.** `Writes` is the target as the `stsfld` operand (or the
named setter/call) spells it. `Site` is the offset of that write in the pass, or
`<helper> IL_xxxx` when the read happens inside one of the four helpers. `Path`
is one of: `direct` (the pass reads the option and writes or calls the target in
its own body), `helper` (the pass calls a helper, and the helper reads the
option and writes the target), `mirror only` (the pass only writes
`GamePrefs`/`GameStats`, no simulation field), `unwired` (no site in the pass
reads the option; the note names the consumer established elsewhere), and
`not decoded` (a consumer is known but its IL path is not decoded; no row needs
it in this build). Option ids and names are the ones
[sandbox-options-page.md](../gameplay/sandbox-options-page.md) section 2 gives,
so the two docs agree.

| id | Option | Writes | Site | Path | Note |
|---:|---|---|---|---|---|
| 0 | RangedDamage | `ItemActionAttack.RangedDamagePercent` | `IL_03F8` | `direct` |  |
| 1 | MeleeDamage | `ItemActionAttack.MeleeDamagePercent` | `IL_03ED` | `direct` |  |
| 2 | BlockDamage | `ItemActionAttack.BlockDamagePercent` | `IL_0403` | `direct` | also GamePrefs 84 and GameStats 59 (`IL_07CB`, `IL_0800`) |
| 3 | TerrainDamage | `ItemActionAttack.TerrainDamagePercent` | `IL_0419` | `direct` |  |
| 4 | HeadshotMultiplier | `ItemActionAttack.HeadshotMultiplier` | `IL_040E` | `direct` |  |
| 5 | CrouchSpeed | `EntityPlayer.CrouchSpeedModifier` | `IL_04E9` | `direct` |  |
| 6 | WalkSpeed | `EntityPlayer.WalkSpeedModifier` | `IL_04DE` | `direct` |  |
| 7 | RunSpeed | `EntityPlayer.RunSpeedModifier` | `IL_04F4` | `direct` |  |
| 8 | JumpStrength | `EntityPlayer.FallDamageModifier` | `IL_052E` | `direct` | derived: `1 - max(0, value - 1) * 0.13`; the jump itself is read live by `EntityPlayer.StartJumpMotion` `IL_0006` |
| 9 | StaminaUsage | `ItemActionAttack.StaminaUsageMultiplier` | `IL_043D` | `direct` | per local player `EntityStats.UpdateSandboxOptions` `IL_001F` also writes `Stat.LossSandboxModifier` (stamina) |
| 10 | StaminaRegen | - | - | `unwired` | not read by the pass; `EntityStats.UpdateSandboxOptions` `IL_000D` writes `Stat.GainSandboxModifier` (stamina) |
| 11 | PlayerLevelBonusApplied | - | - | `unwired` | not read by the pass; `Data/Config/buffs.xml` gates the HealthMax/StaminaMax/WaterMax/FoodMax passive effects with `SandboxOptionBool option="PlayerLevelBonusApplied"` (`SandboxOptionBool.IsValid`) |
| 12 | JarRefund | - | - | `unwired` | not read by the pass; read live by `ItemActionEat.consume` `IL_015B` and `ItemActionEat.ExecuteInstantAction` `IL_0197`; pref 285 and stat 69 are also name twins |
| 13 | ShowHealthBars | - | - | `unwired` | not read by the pass; client read `XUiC_TargetBar.Update` `IL_003A` writes `XUiC_TargetBar.sandboxForceShow` |
| 14 | ShowEnemyDamage | `DamageText.SandboxEnabled` | `IL_03B1` | `direct` |  |
| 15 | NewbieCoat | - | - | `unwired` | not read by the pass; `Data/Config/buffs.xml` adds and removes `buffNewbieCoat` behind `SandboxOptionBool option="NewbieCoat"` (and its negation) |
| 16 | HeadshotMode | `EntityAlive.HeadshotMode` | `IL_047C` | `direct` |  |
| 17 | IncomingDamage | `ItemActionAttack.IncomingDamageModifier` | `IL_0425` | `direct` |  |
| 18 | XPMultiplier | `Progression.XPGain` | `IL_0585` | `direct` | also GamePrefs 111 and GameStats 60 (`IL_07C2`, `IL_07F7`) |
| 19 | ShowXP | `Progression.ShowXPType` | `IL_0591` | `direct` |  |
| 20 | EncumbranceModifier | `EntityBuffs.SetCustomVar("_carrySandboxModifier")` | `IL_0921` | `direct` | per local player, a CVar not a static field |
| 21 | ItemDegradation | `ItemAction.ItemDegradationModifier` | `IL_059D` | `direct` |  |
| 22 | LoseItemsOnDeathType | - | - | `unwired` | not read by the pass; read live by `EntityPlayerLocal.removeItemsOnDeath` `IL_0000` |
| 23 | LoseItemsOnDeathCount | `EntityPlayerLocal.LostItemOnDeathMin`, `EntityPlayerLocal.LostItemOnDeathMax` | SetupLostItemsOnDeathValues IL_003D-IL_00CD | `helper` | value 1..10 maps to [1,3], [1,5], [1,10], [1,20], [3,5], [5,7], [5,10], [7,10], [10,15], [15,20]; any other value leaves both unchanged |
| 24 | DegradeItemsOnDeath | `EntityPlayerLocal.DegradeOnDeathType` | `IL_0898` | `direct` |  |
| 25 | DegradeAmountOnDeath | `EntityPlayerLocal.DegradeAmountOnDeath` | `IL_08A4` | `direct` |  |
| 26 | DeathPenalty | `GameStats.DeathPenalty` | SetupLostItemsOnDeathValues IL_00D6-IL_00DB | `mirror only` | stat 35 only |
| 27 | DropOnDeath | `EntityPlayerLocal.DropOnDeathOption` | `IL_05E1` | `direct` | the helper also sets GameStats 33 from it (`SetupLostItemsOnDeathValues` `IL_00E0-IL_00E9`) |
| 28 | DropOnQuit | `EntityPlayerLocal.DropOnQuitOption` | `IL_05ED` | `direct` | the helper also sets GameStats 34 from it (`SetupLostItemsOnDeathValues` `IL_00EE-IL_00F7`) |
| 29 | InfectionRate | `EntityBuffs.SetCustomVar("_InfectionRate")`, `EntityBuffs.SetCustomVar("_InfectionCureRate")` | `IL_0964`, `IL_0985` | `direct` | scaled by 1.25 and -3; per local player |
| 30 | EnemySpawnMode | `EntityFactory.EnemySpawnMode` | `IL_069F` | `direct` | also GameStats 40 (`IL_085B-IL_0862`) |
| 31 | EntityDamage | `ItemActionAttack.EntityPlayerDamagePercent` | `IL_0449` | `direct` |  |
| 32 | BlockDamageAI | `ItemActionAttack.EntityBlockDamagePercent` | `IL_0455` | `direct` | also GamePrefs 85 and GameStats 73 (`IL_07D4`, `IL_0809`) |
| 33 | BlockDamageAIBM | `ItemActionAttack.BMBlockDamagePercent` | `IL_0461` | `direct` | also GamePrefs 86 and GameStats 74 (`IL_07DD`, `IL_0812`) |
| 34 | ZombieMove | - | - | `unwired` | not read by the pass; `EnumGamePrefs.ZombieMove` 72 is a name twin, so every `GamePrefs.GetInt` call is redirected to the option by the section 6 bridge |
| 35 | ZombieMoveNight | - | - | `unwired` | not read by the pass; name twin `EnumGamePrefs.ZombieMoveNight` 73 (section 6 bridge) |
| 36 | ZombieFeralMove | - | - | `unwired` | not read by the pass; name twin `EnumGamePrefs.ZombieFeralMove` 74 (section 6 bridge) |
| 37 | ZombieBMMove | - | - | `unwired` | not read by the pass; name twin `EnumGamePrefs.ZombieBMMove` 75 (section 6 bridge) |
| 38 | ZombieFeralSense | `EAIManager.FeralSense` | `IL_0726` | `direct` |  |
| 39 | AISmellMode | - | - | `unwired` | not read by the pass; name twin `EnumGamePrefs.AISmellMode` 282 (section 6 bridge) |
| 40 | AllowZombieDigging | `EntityMoveHelper.AllowZombieDigging` | `IL_03E2` | `direct` |  |
| 41 | ZombieRageChance | `EntityHuman.rageChance`, `EntityHuman.superRageChance` | `IL_05C8` | `direct` | via `EntityHuman.SetupRageChance(value, GetIndex(41))`, which stores the pair at `IL_0001` and `IL_000D` of the setter |
| 42 | EntityIncomingDamage | `ItemActionAttack.EntityIncomingDamageModifier` | `IL_0431` | `direct` |  |
| 43 | MaxEnemyTier | `EntityFactory.MaxEntityTier` | `IL_0693` | `direct` |  |
| 44 | BiomeDayZombieRespawn | `ChunkAreaBiomeSpawnData.RespawnDayDelayIndexEnemies` | `IL_06AB` | `direct` |  |
| 45 | BiomeDayAnimalRespawn | `ChunkAreaBiomeSpawnData.RespawnDayDelayIndexAnimals` | `IL_06B7` | `direct` |  |
| 46 | BiomeDayEnemyDensity | `ChunkAreaBiomeSpawnData.RespawnDayEnemyCountOverride` | `IL_06C3` | `direct` |  |
| 47 | ZombiesEatAnimals | `EAISetNearestCorpseAsTarget.ZombiesEatAnimalCorpses` | `IL_071A` | `direct` |  |
| 48 | BloodMoonFrequency | `AIDirectorBloodMoonComponent.BloodMoonFrequency` | `IL_0020` | `direct` |  |
| 49 | BloodMoonRange | `AIDirectorBloodMoonComponent.BloodMoonRange` | `IL_002C` | `direct` |  |
| 50 | BloodMoonWarning | `World.BloodMoonWarningHour` | SetupBloodMoonWarningTimes IL_001C-IL_002B | `helper` | 0 -> -1, 1 -> 8, 2 -> 18; the pass also sets GameStats 61 (`IL_0869-IL_0870`) |
| 51 | BloodMoonEnemyCount | `AIDirectorBloodMoonComponent.BloodMoonEnemyCount` | `IL_0038` | `direct` | also GameStats 39 (`IL_084D-IL_0854`) |
| 52 | AirDropFrequency | `AIDirectorAirDropComponent.MinDayCount`, `AIDirectorAirDropComponent.MaxDayCount` | SetupAirDropTimeRanges IL_0122, `IL_0128` | `helper` | day-count pair from the option; GameStats 51 is set only when the value is not 3 (`IL_00F8-IL_0102`) |
| 53 | AirDropMarker | `GameStats.AirDropMarker` | SetupAirDropTimeRanges IL_0109-IL_0110 | `mirror only` | stat 53 only |
| 54 | AirDropRandomTime | `AIDirectorAirDropComponent.MinTimeOfDay`, `AIDirectorAirDropComponent.MaxTimeOfDay` | SetupAirDropTimeRanges IL_0116, `IL_011C` | `helper` | time-of-day window; 0 and 7 keep 12000..12000 |
| 55 | BiomeProgression | `World.BiomeProgressionEnabled` | `IL_005F` | `direct` | also GameStats 66 (`IL_0883-IL_088C`) |
| 56 | TemperatureSurvival | `World.TemperatureSurvival` | `IL_006B` | `direct` |  |
| 57 | StormFreq | `World.StormFrequency` | `IL_0077` | `direct` | also GameStats 67 (`IL_0875-IL_087E`) |
| 58 | StormWarning | `EntityPlayerLocal.StormWarning` | `IL_0991` | `direct` | per local player, after the local-player list is read |
| 59 | HeatMapSensitivity | `AIDirector.HeatMapSensitivityModifier` | `IL_03BD` | `direct` |  |
| 60 | GlobalGSModifier | `EntityPlayer.GlobalGameStageModifier` | `IL_0497` | `direct` | also GameStats 77 (`IL_0737-IL_0740`) |
| 61 | BiomeGSModifier | `EntityPlayer.BiomeGameStageModifier` | `IL_04A3` | `direct` | also GameStats 78 (`IL_0745-IL_074E`) |
| 62 | GlobalLSModifier | `EntityPlayer.GlobalLootStageModifier` | `IL_04AF` | `direct` | also GameStats 79 (`IL_0753-IL_075C`) |
| 63 | BiomeLSModifier | `EntityPlayer.BiomeLootStageModifier` | `IL_04BB` | `direct` | also GameStats 80 (`IL_0761-IL_076A`) |
| 64 | POITierLSModifier | `EntityPlayer.POITierLootStageModifier` | `IL_04C7` | `direct` |  |
| 65 | GlobalTSModifier | `EntityPlayer.GlobalTraderStageModifier` | `IL_04D3` | `direct` |  |
| 66 | DayNightLength | `GameStats.TimeOfDayIncPerSec`, `GameStats.DayNightLength` | `IL_067B`, `IL_0832` | `mirror only` | stat 11 is `24000 / (value * 60)` and is skipped in edit mode; stat 72 is the raw value; no static field |
| 67 | DayLightLength | `SkyManager.isAllTimeDay`, `SkyManager.isAllTimeNight` | `IL_063F`, `IL_064E` | `direct` | 24 -> all-day, 0 -> all-night; also GameStats 42 (`IL_0837-IL_0840`) |
| 68 | AllowMap | `World.MapEnabled` | `IL_0083` | `direct` |  |
| 69 | AllowCompass | `XUiC_CompassWindow.ShowCompass` | `IL_0387` | `direct` | client UI static |
| 70 | AllowScreenMarkers | `XUiC_OnScreenIcons.ShowIcons` | `IL_0393` | `direct` |  |
| 71 | ShowLocationInfo | `XUiC_EnteringArea.ShowLocation`, `XUiC_Location.ShowLocation` | `IL_03A0`, `IL_03A5` | `direct` | one value, two statics |
| 72 | ShowDayTime | - | - | `unwired` | not read by the pass; client reads only: `AudioObject.PlayConditionPasses` `IL_01F3` and `IL_0257`, `XUiC_CompassWindow.GetBindingValueInternal` `IL_02A5`, `IL_0301`, `IL_0364`, `XUiC_MapStats.GetBindingValueInternal` `IL_03A4` |
| 73 | WorkstationsInTheWild | - | - | `unwired` | not read by the pass; `BlockPlaceholderMap.Replace` `IL_0188` reads whichever option a `sandboxoption=` placeholder names, and `Data/Config/blockplaceholders.xml` gives `WorkstationsInTheWild` the forge/workbench/cementMixer/chemistryStation placeholders |
| 74 | MaxTechType | `ItemClass.MaxTechType` | `IL_0687` | `direct` |  |
| 75 | LootRespawnDays | `GamePrefs.LootRespawnDays`, `GameStats.LootRespawnDays` | `IL_07EF`, `IL_0824` | `mirror only` | pref 88 and stat 76 only |
| 76 | LootTimer | `LootContainer.LootTimerModifier` | `IL_01FD` | `direct` |  |
| 77 | LootMaxTier | `LootContainer.LootMaxTier` | `IL_01E0` | `direct` |  |
| 78 | GlobalLootCount | `LootContainer.GlobalCountModifier` | `IL_0144` | `direct` | also GamePrefs 87 and GameStats 75 (`IL_07E6`, `IL_081B`); `LootContainer.NoLoot` is derived at `IL_01F1` |
| 79 | FoodLootCount | `LootContainer.FoodCountModifier` | `IL_015C` | `direct` |  |
| 80 | DrinkLootCount | `LootContainer.DrinkCountModifier` | `IL_0168` | `direct` |  |
| 81 | MedicalLootCount | `LootContainer.MedicalCountModifier` | `IL_0174` | `direct` |  |
| 82 | AmmoLootCount | `LootContainer.AmmoCountModifier` | `IL_0150` | `direct` |  |
| 83 | ResourceLootCount | `LootContainer.ResourceCountModifier` | `IL_0180` | `direct` |  |
| 84 | ArmorLootCount | `LootContainer.ArmorCountModifier` | `IL_018C` | `direct` |  |
| 85 | MeleeLootCount | `LootContainer.MeleeCountModifier` | `IL_0198` | `direct` |  |
| 86 | RangedLootCount | `LootContainer.RangedCountModifier` | `IL_01A4` | `direct` |  |
| 87 | DukesLootCount | `LootContainer.DukesCountModifier` | `IL_01B0` | `direct` |  |
| 88 | CraftingMagazinesLootCount | `LootContainer.MagazinesCountModifier` | `IL_01BC` | `direct` |  |
| 89 | TreasureMapChance | `LootContainer.TreasureMapChance` | `IL_01D4` | `direct` |  |
| 90 | LootBagChance | `LootContainer.LootBagChance` | `IL_0209` | `direct` |  |
| 91 | CropOutput | `XUiM_Recipes.CropOutputModifier` | `IL_02ED` | `direct` |  |
| 92 | SeedDropOutput | `XUiM_Recipes.SeedDropOutputModifier` | `IL_02E1` | `direct` |  |
| 93 | CropGrowthSpeed | `BlockPlantGrowing.CropGrowthModifier` | `IL_08BF` | `direct` |  |
| 94 | BackpackCrafting | `XUiM_Recipes.BackpackCrafting` | `IL_032F` | `direct` | value 1 also calls `XUiM_Recipes.UpdateRecipesforBackpackCrafting` `IL_033C` |
| 95 | WorkstationCrafting | `XUiM_Recipes.WorkstationCrafting` | `IL_0348` | `direct` |  |
| 96 | CraftingProgression | `XUiM_Recipes.CraftingProgression` | `IL_0323` | `direct` |  |
| 97 | CraftingTime | `XUiM_Recipes.CraftingTimeModifier` | `IL_0215` | `direct` |  |
| 98 | CraftingInput | `XUiM_Recipes.CraftingInputModifier` | `IL_0221` | `direct` |  |
| 99 | CraftingOutput | `XUiM_Recipes.CraftingOutputModifier` | `IL_022D` | `direct` |  |
| 100 | CraftingMaxTier | `XUiM_Recipes.CraftingMaxTier` | `IL_0305` | `direct` | -1 falls back to `ItemClass.MaxQualityTier` at `IL_0317` |
| 101 | MiningOutput | `XUiM_Recipes.MiningOutputModifier` | `IL_02D5` | `direct` |  |
| 102 | HarvestingOutput | `XUiM_Recipes.HarvestingOutputModifier` | `IL_02F9` | `direct` |  |
| 103 | ScrappingOutput | `XUiM_Recipes.ScrappingOutputModifier` | `IL_02C9` | `direct` |  |
| 104 | SmeltingType | `XUiM_Recipes.DisableSmelter` | `IL_0239` | `direct` |  |
| 105 | DewCollectorTime | `XUiM_Recipes.DewCollectorTimeModifier` | `IL_0245` | `direct` |  |
| 106 | DewCollectorOutput | `XUiM_Recipes.DewCollectorOutput` | `IL_0251` | `direct` |  |
| 107 | DewCollectorInput | `XUiM_Recipes.DewCollectorInput` | `IL_025D` | `direct` |  |
| 108 | ApiaryTime | `XUiM_Recipes.ApiaryTimeModifier` | `IL_0269` | `direct` |  |
| 109 | ApiaryOutput | `XUiM_Recipes.ApiaryOutput` | `IL_0275` | `direct` |  |
| 110 | ApiaryInput | `XUiM_Recipes.ApiaryInput` | `IL_0281` | `direct` |  |
| 111 | BookLootCount | `LootContainer.BookCountModifier` | `IL_01C8` | `direct` |  |
| 112 | CrouchRunSpeed | `EntityPlayer.CrouchRunSpeedModifier` | `IL_0500` | `direct` |  |
| 113 | RepairTypes | `ItemAction.RepairType` | `IL_05B5` | `direct` |  |
| 114 | MaxDegradationAmount | `ItemAction.ItemMaxDegrationAmount` | `IL_05A9` | `direct` |  |
| 115 | PointsPerMagazine | - | - | `unwired` | not read by the pass; `MinEventActionAddProgressionLevel.Execute` `IL_006E` substitutes the option value for the level increment when the progression type is 6 and the requested level is 1 |
| 116 | SkillGainRate | `Progression.SkillPointsGainRate` | `IL_0360` | `direct` |  |
| 117 | SkillPointsPerLevel | `Progression.SkillPointsPerLevel` | `IL_037B` | `direct` | used only when `Progression.SkillPointsPerLevelXML` is 1 (`IL_0365-IL_0376`); the XML value wins otherwise |
| 118 | QuestsEnabled | - | - | `unwired` | not read by the pass; read live by `DialogRequirementQuestsAvailable.CheckRequirement` `IL_002B` and `DialogRequirementQuestTierHighest.CheckRequirement` `IL_0016`, both of which return false when the option is off |
| 119 | IntroQuestEnabled | `QuestJournal.IntroQuestEnabled` | `IL_0617` | `direct` |  |
| 120 | TraderToTraderQuestsEnabled | `EntityBuffs.SetCustomVar("TraderToTraderQuests")` | `IL_0943` | `direct` | per local player, a CVar not a static field |
| 121 | StarterSkillPoints | - | - | `unwired` | not read by the pass; `Data/Config/gameevents.xml` `AddSkillPoints` expands `skill_points="{sandbox.StarterSkillPoints}"` |
| 122 | QuestsPerTier | `Quest.QuestsPerTier` | `IL_0354` | `direct` |  |
| 123 | QuestProgressionDailyLimit | - | - | `unwired` | not read by the pass; name twins `EnumGamePrefs.QuestProgressionDailyLimit` 265 and `EnumGameStats.QuestProgressionDailyLimit` 65 (section 6 bridge) |
| 124 | BuriedQuestsEnabled | `QuestJournal.BuriedQuestsEnabled` | `IL_0623` | `direct` |  |
| 125 | POIQuestsEnabled | `QuestJournal.POIQuestsEnabled` | `IL_062F` | `direct` |  |
| 126 | TraderDialog | `TraderInfo.TraderDialog` | `IL_0044` | `direct` |  |
| 127 | TraderHours | `TraderInfo.TraderHoursPreset` | `IL_0138` | `direct` | the property setter also derives `TraderInfo.GlobalOpenTime`, `GlobalCloseTime` and `GlobalWarningTime` |
| 128 | TradersEnabled | - | - | `unwired` | not read by the pass; `DialogRequirementCanTrade.CheckRequirement` `IL_0000` returns the option value |
| 129 | VendingEnabled | `TraderManager.VendingEnabled` | `IL_0092` | `direct` |  |
| 130 | TraderSellPrices | - | - | `unwired` | not read by the pass; read per sale by `XUiM_Trader.GetSellPrice` `IL_01E2` |
| 131 | TraderBuyPrices | - | - | `unwired` | not read by the pass; read per sale by `XUiM_Trader.GetBuyPrice` `IL_0225` |
| 132 | TraderProtection | `World.SandboxUseTraderArea` | `IL_0053` | `direct` |  |
| 133 | TraderResetInterval | `TraderInfo.GlobalResetInterval` | `IL_00A1` | `direct` | `-1` stays `-1`, otherwise `value * 24000` goes to `TraderInfo.GlobalResetIntervalInTicks` (`IL_00B9`, `IL_00C1`) |
| 134 | TraderItemAbundance | `TraderInfo.TraderItemAbundance` | `IL_011D` | `direct` |  |
| 135 | TraderBuyLimit | `TraderInfo.TraderBuyLimit` | `IL_010E` | `direct` |  |
| 136 | TraderMaxTier | `TraderInfo.TraderMaxTier` | `IL_00FF` | `direct` |  |
| 137 | VendingResetInterval | `TraderInfo.VendingResetInterval` | `IL_00D0` | `direct` | same `-1` / `value * 24000` split into `TraderInfo.VendingResetIntervalInTicks` (`IL_00E8`, `IL_00F0`) |
| 138 | VendingItemAbundance | `TraderInfo.VendingItemAbundance` | `IL_012C` | `direct` |  |
| 139 | ChallengesEnabled | `ChallengeJournal.AllowChallenges` | `IL_05FC` | `direct` |  |
| 140 | IntroChallengesEnabled | `ChallengeJournal.IntroChallengesEnabled` | `IL_060B` | `direct` |  |
| 141 | VehicleFuelUsage | `EntityVehicle.VehicleFuelUsageModifier` | `IL_053D` | `direct` |  |
| 142 | VehicleEntityDamage | `EntityVehicle.VehicleEntityDamageModifier` | `IL_054C` | `direct` |  |
| 143 | VehicleBlockDamage | `EntityVehicle.VehicleBlockDamageModifier` | `IL_055B` | `direct` |  |
| 144 | VehicleSelfDamage | `EntityVehicle.VehicleSelfDamageModifier` | `IL_056A` | `direct` |  |
| 145 | ElectricalOutput | `PowerSource.PowerOutputModifier` | `IL_0579` | `direct` |  |
| 146 | SillyCelebrate | `EntityAlive.CelebrateMode` | `IL_048B` | `direct` |  |
| 147 | SillyBigHeads | `GameEventManager.SetGameEventFlag` | UpdateWorldOptionsWithSandboxOptions IL_0019 | `helper` | flag `GameEventFlagTypes.BigHeadSandbox` (0), duration -1 |
| 148 | SillyTinyZombies | `GameEventManager.SetGameEventFlag` | UpdateWorldOptionsWithSandboxOptions IL_0037 | `helper` | flag `GameEventFlagTypes.TinyZombiesSandbox` (5), duration -1 |
| 149 | SillySounds | `Audio.Manager.bUseAltSounds` | `IL_09B1` | `direct` | instance field on the `Audio.Manager` singleton (`stfld`) |
| 150 | SillyLowGravity | `UnityEngine.Physics.gravity` | `IL_03D6` | `direct` | `Physics.gravity = originalGravity * value` |
| 151 | SillyBlackandWhite | `EntityBuffs.AddBuff`, `EntityBuffs.RemoveBuff` | `IL_09E9`, `IL_0A12` | `direct` | adds or removes the `sandbox_blackandwhite` buff on the local player; no static field |
| 152 | ChickenCoopTime | `XUiM_Recipes.ChickenCoopTimeModifier` | `IL_0290` | `direct` |  |
| 153 | ChickenCoopOutput | `XUiM_Recipes.ChickenCoopOutput` | `IL_029F` | `direct` |  |
| 154 | ChickenCoopInput | `XUiM_Recipes.ChickenCoopInput` | `IL_02AE` | `direct` |  |
| 155 | BiomeDayAnimalDensity | `ChunkAreaBiomeSpawnData.RespawnDayAnimalCountOverride` | `IL_06D2` | `direct` |  |
| 156 | BiomeNightZombieRespawn | `ChunkAreaBiomeSpawnData.RespawnNightDelayIndexEnemies` | `IL_06E1` | `direct` |  |
| 157 | BiomeNightAnimalRespawn | `ChunkAreaBiomeSpawnData.RespawnNightDelayIndexAnimals` | `IL_06F0` | `direct` |  |
| 158 | BiomeNightEnemyDensity | `ChunkAreaBiomeSpawnData.RespawnNightEnemyCountOverride` | `IL_06FF` | `direct` |  |
| 159 | BiomeNightAnimalDensity | `ChunkAreaBiomeSpawnData.RespawnNightAnimalCountOverride` | `IL_070E` | `direct` |  |
| 160 | InfectionChance | `EntityPlayerLocal.InfectionChance` | `IL_08B3` | `direct` |  |
| 161 | HungerMultiplier | - | - | `unwired` | not read by the pass; `EntityStats.UpdateSandboxOptions` `IL_0034` writes the food stat's `Stat.LossSandboxModifier` |
| 162 | ThirstMultiplier | - | - | `unwired` | not read by the pass; `EntityStats.UpdateSandboxOptions` `IL_0049` writes the water stat's `Stat.LossSandboxModifier` |
| 163 | StackSizeMultiplier | `ItemClass.MaxStackSizeModifier` | `IL_0470` | `direct` |  |
| 164 | FullChickenStressEvent | `ItemClassWildChicken.FullStressEventType` | `IL_02BD` | `direct` |  |

**Independent cross-checks.** The `LoseItemsOnDeathCount` ladder was already
recorded in section 5 and is re-produced here from `SetupLostItemsOnDeathValues`
(the helper's `switch` at `IL_000B` is the value minus one, so option 1 is the
first arm); the live-verified airdrop schedule (2026-08-11) is the same helper's
`MinDayCount`/`MaxDayCount` writes; the six pref/stat mirror pairs are the
`GamePrefs::Set`/`GameStats::Set` calls in `IL_07BF`-`IL_0824`. Rows that the
pass does not read were checked in three other places: every direct
`SandboxOptionManager.GetInt`/`GetFloat`/`GetBool`/`GetIndex` caller in the
assembly (`Xref`), the `EnumGamePrefs`/`EnumGameStats` name-twin bridge (section
6), and the shipped `Data/Config` XML (`SandboxOptionBool` requirements, the
`sandboxoption=` placeholder attribute, and the `{sandbox.*}` substitution).
Every one of the 22 `unwired` rows names a consumer found by one of those
routes, so no option is left with an unexplained absence.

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

- **2026-12-01:** Added 5.1, the per-option fan-out table for
  `UpdateInGameValuesWithSandboxOptions` (165 rows: 133 `direct`, 6 `helper`,
  4 `mirror only`, 22 `unwired`), dumped from the V3.4.0 b10 client assembly
  (the V3.4.0 dedicated assembly is not installed) and gated by
  `tools/tests/test_sandbox_option_fanout.py`. Corrected 5 from the IL:
  `SetupLostItemsOnDeathValues` maps option 23 `LoseItemsOnDeathCount`, not
  `DropOnDeath` (27, which the pass stores in
  `EntityPlayerLocal.DropOnDeathOption`), and the six pref/stat mirror pairs
  are now named with their ids and the `IsClient` guard.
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
