# Sandbox options: the page, the 165-option table, and the preset code (V3.4.0)

**Owns:** the stock sandbox-options **page data model**: where the option table
is built (`SandboxOptionManager.SetupOptions`), the 165 options in page order
(id, enum name, label key, default, value set, category, section break), the
value sets and their display formatting, the preset record read from
`sandbox_overrides.xml`, the sandbox-code encoding and decoding, the client
menu/in-game window controllers (`XUiC_SandboxOptions`,
`XUiC_SandBoxOptionEntry`, `XUiC_SandboxPresetSelector`,
`XUiC_SandboxSettingsDisplay`, `XUiC_SandboxSettingsSaveAsPreset`), and the
server/client split that decides what a client may display versus apply.
**Not:** the per-system effect of each option (the apply fan-out to 130 static
fields, `GamePrefs`/`GameStats` bridging, console/REST surfaces) is owned by
[../admin/sandbox-options.md](../admin/sandbox-options.md); the XUi layout
engine itself is not re-derived here.
**Evidence:** IL of `SandboxOptions.SandboxOptionManager`,
`BaseSandboxOption`, `SandboxOptionFloat`/`Int`/`Boolean`,
`SandboxOptionValueSet` (+ float/int/bool), `SandboxOptionPreset`,
`SandboxPresetInfo`, `SandboxPresetGroupData`, `SandboxOverridesFromXml`,
`XUiC_SandboxOptions` (and `TabChangeHelper`), `XUiC_SandBoxOptionEntry`,
`XUiC_SandboxPresetSelector`, `XUiC_SandboxSettingsDisplay`,
`XUiC_SandboxSettingsSaveAsPreset`, `XUiC_NewContinueGameSettings`,
`XUiC_NewContinueBase`, `GameStats`, `NetPackageGameStats`, `GameModeAbstract`,
`EntityPlayerLocal`, `GameServerInfo`, `GameManager`, from the **client**
`Assembly-CSharp.dll` (V3.4.0 b10, Steam build 26309840, sha256
`cb54022ccc862aa673e0ee55dafe67d842b364c80df6916958d171e959656c58`). The shipped
`Data/Config/XUi_Menu/windows.xml`, `templates.xml`,
`Data/Config/XUi_InGame/windows.xml`, `Data/Config/Localization.csv` and
`Data/Config/sandbox_overrides.xml` are the XML/string evidence. Dump locally
with `tools/src/DumpMethod`, git-ignored.
**Hub:** [INDEX.md](../INDEX.md). **Method:**
[re-methodology.md](../meta/re-methodology.md).
**Version:** all instruction addresses below are from that V3.4.0 b10 client build.
The client has since auto-updated to V3.5.0 b16 (build `27246757`, `Assembly-CSharp.dll` sha256 `fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f`, 12038144 bytes); this page was not re-dumped from V3.5.0. The
dedicated V3.4.0 b10 assembly is not installed on this host, so the dedicated
copy of these shared types was not re-dumped; the table and codec live in the
`SandboxOptions` namespace that both builds compile, and the page runs only in
the client. Status words are `verified`, `inferred`, `not decoded`.

The New Game sandbox page is not data-driven from XML. The engine registers one
typed option object per `SandboxOptions` enum member at startup, groups them by
a category string, and the controller iterates that registry to build its tabs.
The only XML in the loop is the preset/override hook file, and in stock it is an
empty template. This doc writes down the registry, the display rules and the
code string so a consumer can render the page and round-trip the code without
inventing options.

---

## 1. Where the table lives

`SandboxOptionManager.SetupOptions` (**IL=3865**) is the single registration
site. It does three things in order:

1. builds 65 value sets into `ValueSets : Dictionary<string, SandboxOptionValueSet>`
   (one block per set, ending in `Dictionary.Add`);
2. builds one option per enum member with
   `newobj SandboxOption{Float,Int,Boolean}::.ctor(option, name, category,
   valueSetName, defaultValue, newUISection, disabledOptions)` and immediately
   calls `AddSandboxOption`;
3. adds the `DisabledOptionsOnValue` link objects that later entries consume.

`AddSandboxOption` (**IL=28**) appends to two structures:
`OptionsByCategory : DictionaryList<string, List<BaseSandboxOption>>` (keyed by
the category literal, preserving insertion order) and
`SandboxOptionsDict : Dictionary<SandboxOptions, BaseSandboxOption>`.

Cross-reference (V3.4.0 client, `Xref.exe`): `AddSandboxOption` has **165 call
sites, all inside `SetupOptions`**; `SetupOptions` itself has **one** caller,
`SandboxOptionManager.Init` at **IL_0013**. There is no second table, no XML
option list and no `sandbox.xml` in `Data/Config`; `Data/Config/sandbox_overrides.xml`
is the mod hook described in section 6.4, and in stock it contains only
comments.

The enum `SandboxOptions.SandboxOptions` is dense **0..164** plus the sentinel
`Max=165` (166 names). The registry holds exactly one option for each 0..164:
**81 float, 52 int, 32 boolean**.

### 1.1 The eight categories and the tab order

The page creates one tab per category, in `OptionsByCategory` insertion order,
which is the order the first option of each category is registered in
`SetupOptions`. The tab key is the string concatenation
`sandboxOptionCategory + CategoryName` (`XUiC_SandboxOptions.setupOptions`
**IL=228**, `IL_0052`-`IL_0063`). The localized English tab label is shown
because `sandboxOptionCategoryGeneral` localizes to "Player", not "General".

| Tab # | Internal category | Tab label key | English label | Options |
|---|---|---|---|---|
| 1 | `General` | `sandboxOptionCategoryGeneral` | Player | 33 |
| 2 | `Entities` | `sandboxOptionCategoryEntities` | Entities | 26 |
| 3 | `World` | `sandboxOptionCategoryWorld` | World | 23 |
| 4 | `Resources` | `sandboxOptionCategoryResources` | Resources | 25 |
| 5 | `Crafting` | `sandboxOptionCategoryCrafting` | Crafting | 23 |
| 6 | `Traders` | `sandboxOptionCategoryTraders` | Traders | 14 |
| 7 | `Tasks` | `sandboxOptionCategoryTasks` | Tasks | 10 |
| 8 | `Misc` | `sandboxOptionCategoryMisc` | Misc | 11 |

The order inside a tab is the registration order, not enum-id order. Examples
that differ: `StaminaRegen` (id 10) is registered before `StaminaUsage` (id 9),
`IncomingDamage` (17) is the sixth row before the first `NewUISection` break,
and `CrouchRunSpeed` (112) sits between `CrouchSpeed` (5) and `JumpStrength` (8).

The `New section` column in the table below is the ctor's `newUISection` flag.
It marks the 19 places where the page starts a new visual block: the controller
inserts separator entries (`XUiC_SandBoxOptionEntry.setupSeparator`,
**IL=13**, sets `isSeparator` and option id 165) to pad the current grid row and
then a full row of separators before placing the option
(`XUiC_SandboxOptions.setupOptions` `IL_0102`-`IL_0172`; the grid is 2 columns
by 30 rows, `arrangement="horizontal"`, `Data/Config/XUi_Menu/windows.xml`
around line 2758). The visual result is a blank row between sections
(`inferred` from the padding code and the invisible separator template).

## 2. The option table (page order)

Each row's values are the six argument pushes immediately before the
`newobj SandboxOption*::.ctor` at the cited address in `SetupOptions`:
option id (enum value), name literal (fallback label), category literal, value
set name, default primitive, `newUISection` flag. The Option column is the enum
name resolved from the `SandboxOptions` enum by that id; the engine itself only
stores the name literal and the id. The Literal column is that name literal,
which is the `"*" + OptionName` fallback section 3.1 resolves when the label key
is missing. Every Literal value is the `ldstr` push at the row's own IL address,
cross-checked against the V3.4.0 `SetupOptions` dump.

The label key column is the key the option actually resolves, which is
`go<EnumName>` unless the option overrides it (section 3.1). Defaults are
written as the source literals; the three `-1` tier defaults and the
`ItemTierOptions` set are V3.4.0 changes discussed in section 4.4.

### General (33 options)

| # | id | Option | Literal | Label key | Default | Value set | New section | IL |
|---|---|---|---|---|---|---|---|---|
| 1 | 0 | RangedDamage | Ranged Damage | `goRangedDamage` | `1` | DamageValues |  | `IL_1640` |
| 2 | 1 | MeleeDamage | Melee Damage | `goMeleeDamage` | `1` | DamageValues |  | `IL_1662` |
| 3 | 2 | BlockDamage | Block Damage | `goBlockDamagePlayer` | `1` | DamageValues |  | `IL_1684` |
| 4 | 3 | TerrainDamage | Terrain Damage | `goTerrainDamage` | `1` | DamageValues |  | `IL_16BC` |
| 5 | 4 | HeadshotMultiplier | Headshot Multiplier | `goHeadshotMultiplier` | `1` | DamageValues |  | `IL_16DE` |
| 6 | 17 | IncomingDamage | Incoming Damage | `goIncomingDamage` | `1` | DamageValues |  | `IL_1701` |
| 7 | 6 | WalkSpeed | Walk Speed | `goWalkSpeed` | `1` | PlayerSpeedValuesWithNone | yes | `IL_1723` |
| 8 | 7 | RunSpeed | Run Speed | `goRunSpeed` | `1` | PlayerSpeedValues |  | `IL_1745` |
| 9 | 5 | CrouchSpeed | Crouch Speed | `goCrouchSpeed` | `1` | PlayerSpeedValues |  | `IL_1767` |
| 10 | 112 | CrouchRunSpeed | Crouch Run Speed | `goCrouchRunSpeed` | `1` | PlayerSpeedValues |  | `IL_178A` |
| 11 | 8 | JumpStrength | Jump Height | `goJumpStrength` | `1` | JumpStrength |  | `IL_17AC` |
| 12 | 10 | StaminaRegen | Stamina Regen | `goStaminaRegen` | `1` | StaminaRegen |  | `IL_17E7` |
| 13 | 9 | StaminaUsage | Stamina Usage | `goStaminaUsage` | `1` | StaminaUsage |  | `IL_180A` |
| 14 | 18 | XPMultiplier | XP Multiplier | `goXPMultiplier` | `1` | XPGain | yes | `IL_1845` |
| 15 | 19 | ShowXP | Show XP | `goShowXP` | `0` | ShowXP |  | `IL_1864` |
| 16 | 11 | PlayerLevelBonusApplied | Level Health/Stam Bonus | `goPlayerLevelBonusApplied` | `1` | YesNo |  | `IL_1897` |
| 17 | 116 | SkillGainRate | Skill Gain Rate | `goSkillGainRate` | `1` | SkillGainRate |  | `IL_18B6` |
| 18 | 117 | SkillPointsPerLevel | Skill Gain Amount | `goSkillPointsPerLevel` | `1` | PointsPer |  | `IL_18D5` |
| 19 | 15 | NewbieCoat | Allow Newbie Coat | `goNewbieCoat` | `1` | YesNo | yes | `IL_1908` |
| 20 | 26 | DeathPenalty | Death Penalty | `goDeathPenalty` | `1` | DeathPenalty |  | `IL_1927` |
| 21 | 22 | LoseItemsOnDeathType | Lose Items Death Type | `goLoseItemsOnDeathType` | `0` | LoseItemsOnDeathType |  | `IL_195A` |
| 22 | 23 | LoseItemsOnDeathCount | Lose Items Death Count | `goLoseItemsOnDeathCount` | `1` | LoseItemCount |  | `IL_1979` |
| 23 | 24 | DegradeItemsOnDeath | Degrade Items On Death | `goDegradeItemsOnDeath` | `0` | DegradeItemsOnDeath |  | `IL_19AC` |
| 24 | 25 | DegradeAmountOnDeath | Degrade Amount On Death | `goDegradeAmountOnDeath` | `0.1` | MaxDegradationAmounts |  | `IL_19CF` |
| 25 | 27 | DropOnDeath | Drop On Death | `goDropOnDeath` | `1` | DropOnDeath |  | `IL_19EE` |
| 26 | 28 | DropOnQuit | Drop On Quit | `goDropOnQuit` | `0` | DropOnQuit |  | `IL_1A0D` |
| 27 | 161 | HungerMultiplier | Hunger Multiplier | `goHungerMultiplier` | `1` | StaminaUsage | yes | `IL_1A33` |
| 28 | 162 | ThirstMultiplier | Thirst Multiplier | `goThirstMultiplier` | `1` | StaminaUsage |  | `IL_1A59` |
| 29 | 160 | InfectionChance | Infection Chance | `goInfectionChance` | `1` | SpeedValues |  | `IL_1A7F` |
| 30 | 29 | InfectionRate | Infection Rate | `goInfectionRate` | `1` | SpeedValues |  | `IL_1AA2` |
| 31 | 163 | StackSizeMultiplier | Stack Size Multiplier | `goStackSizeMultiplier` | `1` | MaxStackSize | yes | `IL_1AC8` |
| 32 | 20 | EncumbranceModifier | Encumbrance Modifier | `goEncumbranceModifier` | `1` | Encumbrance |  | `IL_1AEB` |
| 33 | 12 | JarRefund | Jar Refund | `goJarRefund` | `0.6` | JarRefund |  | `IL_1B0E` |

### Entities (26 options)

| # | id | Option | Literal | Label key | Default | Value set | New section | IL |
|---|---|---|---|---|---|---|---|---|
| 1 | 30 | EnemySpawnMode | Enemy Spawn | `goEnemySpawnMode` | `1` | YesNo |  | `IL_1B48` |
| 2 | 43 | MaxEnemyTier | Max Enemy Type | `goMaxEnemyTier` | `5` | MaxEnemyType |  | `IL_1B67` |
| 3 | 46 | BiomeDayEnemyDensity | Day Enemy Density | `goBiomeDayEnemyDensity` | `0` | BiomeEnemyDensity |  | `IL_1B86` |
| 4 | 44 | BiomeDayZombieRespawn | Day Enemy Respawn | `goBiomeDayZombieRespawn` | `0` | SlowToFast |  | `IL_1BA5` |
| 5 | 155 | BiomeDayAnimalDensity | Day Animal Density | `goBiomeDayAnimalDensity` | `0` | BiomeEnemyDensity |  | `IL_1BC7` |
| 6 | 45 | BiomeDayAnimalRespawn | Day Animal Respawn | `goBiomeDayAnimalRespawn` | `0` | SlowToFast |  | `IL_1BE6` |
| 7 | 158 | BiomeNightEnemyDensity | Night Enemy Density | `goBiomeNightEnemyDensity` | `0` | BiomeEnemyDensity |  | `IL_1C08` |
| 8 | 156 | BiomeNightZombieRespawn | Night Enemy Respawn | `goBiomeNightZombieRespawn` | `0` | SlowToFast |  | `IL_1C2A` |
| 9 | 159 | BiomeNightAnimalDensity | Night Animal Density | `goBiomeNightAnimalDensity` | `0` | BiomeEnemyDensity |  | `IL_1C4C` |
| 10 | 157 | BiomeNightAnimalRespawn | Night Animal Respawn | `goBiomeNightAnimalRespawn` | `0` | SlowToFast |  | `IL_1C6E` |
| 11 | 31 | EntityDamage | Entity Damage | `goEntityDamage` | `1` | DamageValues | yes | `IL_1C91` |
| 12 | 42 | EntityIncomingDamage | Entity Incoming Damage | `goEntityIncomingDamage` | `1` | DamageValuesNoNone |  | `IL_1CB4` |
| 13 | 32 | BlockDamageAI | Entity Block Damage | `goBlockDamageAI` | `1` | DamageValues |  | `IL_1CD7` |
| 14 | 33 | BlockDamageAIBM | Blood Moon Block Damage | `goBlockDamageAIBM` | `1` | DamageValues |  | `IL_1CFA` |
| 15 | 16 | HeadshotMode | Headshot Mode | `goHeadshotMode` | `0` | HeadshotMode |  | `IL_1D19` |
| 16 | 13 | ShowHealthBars | Entity Health Bars | `goShowHealthBars` | `0` | YesNo |  | `IL_1D38` |
| 17 | 14 | ShowEnemyDamage | Show Entity Damage | `goShowEnemyDamage` | `0` | YesNo |  | `IL_1D57` |
| 18 | 34 | ZombieMove | Zombie Day Speed | `goZombieMove` | `0` | ZombieSpeeds | yes | `IL_1D76` |
| 19 | 35 | ZombieMoveNight | Zombie Night Speed | `goZombieMoveNight` | `3` | ZombieSpeeds |  | `IL_1D95` |
| 20 | 36 | ZombieFeralMove | Zombie Feral Speed | `goZombieFeralMove` | `3` | ZombieSpeeds |  | `IL_1DB4` |
| 21 | 37 | ZombieBMMove | Zombie Blood Moon Speed | `goZombieBMMove` | `3` | ZombieSpeeds |  | `IL_1DD3` |
| 22 | 38 | ZombieFeralSense | Zombie Feral Sense | `goZombieFeralSense` | `0` | ZombieFeralSense | yes | `IL_1DF2` |
| 23 | 39 | AISmellMode | Zombie AI Smell Mode | `goAISmellMode` | `3` | AISmellMode |  | `IL_1E11` |
| 24 | 41 | ZombieRageChance | Zombie Rage Chance | `goZombieRageChance` | `0.15` | ZombieRageChance |  | `IL_1E34` |
| 25 | 40 | AllowZombieDigging | Allow Zombie Digging | `goAllowZombieDigging` | `1` | YesNo |  | `IL_1E53` |
| 26 | 47 | ZombiesEatAnimals | Zombies Eat Animals | `goZombiesEatAnimals` | `1` | YesNo |  | `IL_1E72` |

### World (23 options)

| # | id | Option | Literal | Label key | Default | Value set | New section | IL |
|---|---|---|---|---|---|---|---|---|
| 1 | 60 | GlobalGSModifier | Global GameStage | `goGlobalGSModifier` | `1` | LowDefaultHigh |  | `IL_1E95` |
| 2 | 61 | BiomeGSModifier | Biome GameStage | `goBiomeGSModifier` | `1` | LowDefaultHigh |  | `IL_1EB8` |
| 3 | 55 | BiomeProgression | Biome Progression | `goBiomeProgression` | `1` | YesNo |  | `IL_1ED7` |
| 4 | 56 | TemperatureSurvival | Temperature Survival | `goTemperatureSurvival` | `1` | YesNo |  | `IL_1EF6` |
| 5 | 74 | MaxTechType | Max Tech Type | `goMaxTechType` | `4` | MaxTechType |  | `IL_1F15` |
| 6 | 73 | WorkstationsInTheWild | Workstations in the Wild | `goWorkstationsInTheWild` | `0` | JarRefund |  | `IL_1F38` |
| 7 | 48 | BloodMoonFrequency | Blood Moon Frequency | `goBloodMoonFrequency` | `7` | BloodMoonFrequency | yes | `IL_1F71` |
| 8 | 49 | BloodMoonRange | Blood Moon Range | `goBloodMoonRange` | `0` | BloodMoonRange |  | `IL_1F90` |
| 9 | 51 | BloodMoonEnemyCount | Blood Moon Count | `goBloodMoonEnemyCount` | `8` | BloodMoonCount |  | `IL_1FAF` |
| 10 | 50 | BloodMoonWarning | Blood Moon Warning | `goBloodMoonWarning` | `1` | BloodMoonWarning |  | `IL_1FCE` |
| 11 | 52 | AirDropFrequency | Air Drops | `goAirDropFrequency` | `3` | AirDrops |  | `IL_2006` |
| 12 | 54 | AirDropRandomTime | Air Drop Random Time | `goAirDropRandomTime` | `0` | AirDropRandomTime |  | `IL_2025` |
| 13 | 57 | StormFreq | Storm Frequency | `goStormFreq` | `1` | StormFrequency | yes | `IL_2060` |
| 14 | 58 | StormWarning | Storm Warning | `goStormWarning` | `1` | YesNo |  | `IL_207F` |
| 15 | 59 | HeatMapSensitivity | Heatmap Sensitivity | `goHeatMapSensitivity` | `1` | DisabledLowDefaultHigh |  | `IL_20A2` |
| 16 | 66 | DayNightLength | 24 Day Cycle | `goDayNightLength` | `60` | DayNightLength |  | `IL_20C2` |
| 17 | 67 | DayLightLength | Day Light Length | `goDayLightLength` | `18` | DayLightLength |  | `IL_20E2` |
| 18 | 53 | AirDropMarker | Mark Air Drops | `goMarkAirDrops` | `1` | YesNo | yes | `IL_2101` |
| 19 | 68 | AllowMap | Allow Map | `goAllowMap` | `1` | YesNo |  | `IL_2136` |
| 20 | 69 | AllowCompass | Allow Compass | `goAllowCompass` | `1` | YesNo |  | `IL_2155` |
| 21 | 70 | AllowScreenMarkers | Allow Screen Markers | `goAllowScreenMarkers` | `1` | YesNo |  | `IL_2174` |
| 22 | 71 | ShowLocationInfo | Show Location Info | `goShowLocationInfo` | `1` | ShowLocationTypes |  | `IL_2193` |
| 23 | 72 | ShowDayTime | Show Day/Time | `goShowDayTime` | `1` | YesNo |  | `IL_21C6` |

### Resources (25 options)

| # | id | Option | Literal | Label key | Default | Value set | New section | IL |
|---|---|---|---|---|---|---|---|---|
| 1 | 77 | LootMaxTier | Loot Max Tier | `goLootMaxTier` | `-1` | ItemTierOptions |  | `IL_21E5` |
| 2 | 62 | GlobalLSModifier | Global LootStage | `goGlobalLSModifier` | `1` | LowDefaultHigh |  | `IL_2208` |
| 3 | 63 | BiomeLSModifier | Biome LootStage | `goBiomeLSModifier` | `1` | LowDefaultHigh |  | `IL_222B` |
| 4 | 64 | POITierLSModifier | POI Tier LootStage | `goPOITierLSModifier` | `1` | LowDefaultHigh |  | `IL_224E` |
| 5 | 75 | LootRespawnDays | Loot Respawn Days | `goLootRespawnDays` | `7` | LootRespawnDays | yes | `IL_226D` |
| 6 | 76 | LootTimer | Loot Time | `goLootTimer` | `1` | SpeedValues |  | `IL_2290` |
| 7 | 90 | LootBagChance | Loot Bag Chance | `goLootBagChance` | `1` | LootAbundanceValues |  | `IL_22B3` |
| 8 | 78 | GlobalLootCount | Global Loot Abundance | `goLootAbundance` | `1` | LootAbundanceValues | yes | `IL_22F5` |
| 9 | 79 | FoodLootCount | Food Abundance | `goFoodLootCount` | `1` | LootAbundanceValues |  | `IL_232E` |
| 10 | 80 | DrinkLootCount | Drink Abundance | `goDrinkLootCount` | `1` | LootAbundanceValues |  | `IL_2351` |
| 11 | 81 | MedicalLootCount | Medical Abundance | `goMedicalLootCount` | `1` | LootAbundanceValues |  | `IL_2374` |
| 12 | 82 | AmmoLootCount | Ammo Abundance | `goAmmoLootCount` | `1` | LootAbundanceValues |  | `IL_2397` |
| 13 | 83 | ResourceLootCount | Resource Abundance | `goResourceLootCount` | `1` | LootAbundanceValues |  | `IL_23BA` |
| 14 | 84 | ArmorLootCount | Armor Abundance | `goArmorLootCount` | `1` | LootAbundanceValues |  | `IL_23DD` |
| 15 | 85 | MeleeLootCount | Melee Abundance | `goMeleeLootCount` | `1` | LootAbundanceValues |  | `IL_2400` |
| 16 | 86 | RangedLootCount | Ranged Abundance | `goRangedLootCount` | `1` | LootAbundanceValues |  | `IL_2423` |
| 17 | 87 | DukesLootCount | Dukes Abundance | `goDukesLootCount` | `1` | LootAbundanceValues |  | `IL_2446` |
| 18 | 88 | CraftingMagazinesLootCount | Magazines Abundance | `goCraftingMagazinesLootCount` | `1` | LootAbundanceValues |  | `IL_2469` |
| 19 | 111 | BookLootCount | Book Abundance | `goBookLootCount` | `1` | LootAbundanceValues |  | `IL_248C` |
| 20 | 89 | TreasureMapChance | Treasure Map Chance | `goTreasureMapChance` | `1` | PlayerSpeedValues |  | `IL_24AF` |
| 21 | 101 | MiningOutput | Mining Output | `goMiningOutput` | `1` | LootAbundanceValues | yes | `IL_24D2` |
| 22 | 91 | CropOutput | Crop Output | `goCropOutput` | `1` | LootAbundanceValues |  | `IL_24F5` |
| 23 | 92 | SeedDropOutput | Seed Drop Output | `goSeedDropOutput` | `1` | LootAbundanceValues |  | `IL_2518` |
| 24 | 102 | HarvestingOutput | Harvesting Output | `goHarvestingOutput` | `1` | LootAbundanceValues |  | `IL_253B` |
| 25 | 93 | CropGrowthSpeed | Crop Growth | `goCropGrowthSpeed` | `1` | CropGrowthSpeed |  | `IL_255E` |

### Crafting (23 options)

| # | id | Option | Literal | Label key | Default | Value set | New section | IL |
|---|---|---|---|---|---|---|---|---|
| 1 | 96 | CraftingProgression | Crafting Progression | `goCraftingProgression` | `1` | YesNo |  | `IL_257D` |
| 2 | 100 | CraftingMaxTier | Crafting Max Tier | `goCraftingMaxTier` | `-1` | ItemTierOptions |  | `IL_259C` |
| 3 | 115 | PointsPerMagazine | Magazine Points | `goPointsPerMagazine` | `1` | PointsPer |  | `IL_25BB` |
| 4 | 94 | BackpackCrafting | Backpack Crafting | `goBackpackCrafting` | `1` | BackpackCrafting |  | `IL_25DA` |
| 5 | 95 | WorkstationCrafting | Workstation Crafting | `goWorkstationCrafting` | `1` | YesNo |  | `IL_25F9` |
| 6 | 104 | SmeltingType | Smelter Type | `goSmeltingType` | `0` | SmeltingType |  | `IL_2618` |
| 7 | 97 | CraftingTime | Crafting Time | `goCraftingTime` | `1` | SpeedValues |  | `IL_263B` |
| 8 | 98 | CraftingInput | Crafting Input | `goCraftingInput` | `1` | SpeedValues |  | `IL_265E` |
| 9 | 99 | CraftingOutput | Crafting Output | `goCraftingOutput` | `1` | StaminaRegen |  | `IL_2681` |
| 10 | 103 | ScrappingOutput | Scrapping Output | `goScrappingOutput` | `1` | SpeedValues |  | `IL_26A4` |
| 11 | 105 | DewCollectorTime | Dew Collector Time | `goDewCollectorTime` | `1` | SpeedValues | yes | `IL_26C7` |
| 12 | 106 | DewCollectorOutput | Dew Collector Output | `goDewCollectorOutput` | `1` | CollectorOutput |  | `IL_26EA` |
| 13 | 107 | DewCollectorInput | Dew Collector Input | `goDewCollectorInput` | `1` | DewCollectorInput |  | `IL_270D` |
| 14 | 108 | ApiaryTime | Apiary Time | `goApiaryTime` | `1` | SpeedValues |  | `IL_2730` |
| 15 | 109 | ApiaryOutput | Apiary Output | `goApiaryOutput` | `1` | CollectorOutput |  | `IL_2753` |
| 16 | 110 | ApiaryInput | Apiary Input | `goApiaryInput` | `1` | ApiaryInput |  | `IL_2776` |
| 17 | 152 | ChickenCoopTime | Chicken Coop Time | `goChickenCoopTime` | `1` | SpeedValues |  | `IL_279C` |
| 18 | 153 | ChickenCoopOutput | Chicken Coop Output | `goChickenCoopOutput` | `1` | CollectorOutput |  | `IL_27C2` |
| 19 | 154 | ChickenCoopInput | Chicken Coop Input | `goChickenCoopInput` | `1` | ApiaryInput |  | `IL_27E8` |
| 20 | 164 | FullChickenStressEvent | Full Chicken Stress Event | `goFullChickenStressEvent` | `1` | FullChickenStressEvent |  | `IL_280A` |
| 21 | 21 | ItemDegradation | Item Degradation | `goItemDegradation` | `1` | DisabledLowDefaultHigh | yes | `IL_282D` |
| 22 | 113 | RepairTypes | Item Repair Types | `goRepairTypes` | `3` | RepairTypes |  | `IL_284C` |
| 23 | 114 | MaxDegradationAmount | Max Degrade Amount | `goMaxDegradationAmount` | `0` | MaxDegradationAmounts |  | `IL_286F` |

### Traders (14 options)

| # | id | Option | Literal | Label key | Default | Value set | New section | IL |
|---|---|---|---|---|---|---|---|---|
| 1 | 128 | TradersEnabled | Trading Enabled | `goTradersEnabled` | `1` | YesNo |  | `IL_28AB` |
| 2 | 129 | VendingEnabled | Vending Machines Enabled | `goVendingEnabled` | `1` | YesNo |  | `IL_28EC` |
| 3 | 127 | TraderHours | Trader Hours | `goTraderHours` | `0` | TraderHourPresets |  | `IL_290B` |
| 4 | 132 | TraderProtection | Trader Protection | `goTraderProtection` | `0` | TraderArea |  | `IL_292D` |
| 5 | 126 | TraderDialog | Trading Dialog | `goTraderDialog` | `1` | YesNo |  | `IL_294C` |
| 6 | 65 | GlobalTSModifier | Global TraderStage | `goGlobalTSModifier` | `1` | LowDefaultHigh | yes | `IL_296F` |
| 7 | 136 | TraderMaxTier | Trader Max Tier | `goTraderMaxTier` | `-1` | ItemTierOptions |  | `IL_2991` |
| 8 | 134 | TraderItemAbundance | Trader Item Abundance | `goTraderItemAbundance` | `1` | LowDefaultHigh |  | `IL_29B7` |
| 9 | 138 | VendingItemAbundance | Vending Item Abundance | `goVendingItemAbundance` | `1` | LowDefaultHigh |  | `IL_29DD` |
| 10 | 133 | TraderResetInterval | Trader Reset Interval | `goTraderResetInterval` | `-1` | TraderResetInterval |  | `IL_29FF` |
| 11 | 137 | VendingResetInterval | Vending Reset Interval | `goVendingResetInterval` | `-1` | TraderResetInterval |  | `IL_2A21` |
| 12 | 130 | TraderSellPrices | Traders Sell Price | `goTraderSellPrices` | `1` | BarterValues |  | `IL_2A47` |
| 13 | 131 | TraderBuyPrices | Traders Buy Price | `goTraderBuyPrices` | `1` | BarterValues |  | `IL_2A6D` |
| 14 | 135 | TraderBuyLimit | Trader Buy Limit | `goTraderBuyLimit` | `3` | StarterSkillPoints |  | `IL_2A8F` |

### Tasks (10 options)

| # | id | Option | Literal | Label key | Default | Value set | New section | IL |
|---|---|---|---|---|---|---|---|---|
| 1 | 139 | ChallengesEnabled | Challenges Enabled | `goChallengesEnabled` | `1` | YesNo |  | `IL_2AC8` |
| 2 | 118 | QuestsEnabled | Quests Enabled | `goQuestsEnabled` | `1` | YesNo |  | `IL_2B01` |
| 3 | 140 | IntroChallengesEnabled | Intro Challenges Enabled | `goIntroChallengesEnabled` | `1` | YesNo |  | `IL_2B23` |
| 4 | 119 | IntroQuestEnabled | Intro Quest Enabled | `goIntroQuestEnabled` | `1` | YesNo |  | `IL_2B42` |
| 5 | 120 | TraderToTraderQuestsEnabled | Trader to Trader Quests | `goTraderToTraderQuestsEnabled` | `1` | YesNo |  | `IL_2B61` |
| 6 | 124 | BuriedQuestsEnabled | Buried Quests Enabled | `goBuriedQuestsEnabled` | `1` | YesNo |  | `IL_2B80` |
| 7 | 125 | POIQuestsEnabled | POI Quests Enabled | `goPOIQuestsEnabled` | `1` | YesNo |  | `IL_2B9F` |
| 8 | 122 | QuestsPerTier | Quests per Tier | `goQuestsPerTier` | `10` | QuestPerTier |  | `IL_2BBF` |
| 9 | 123 | QuestProgressionDailyLimit | Quests per Day | `goQuestProgressionDailyLimit` | `4` | QuestPerDay |  | `IL_2BDE` |
| 10 | 121 | StarterSkillPoints | Starter Skill Points | `goStarterSkillPoints` | `4` | StarterSkillPoints |  | `IL_2BFD` |

### Misc (11 options)

| # | id | Option | Literal | Label key | Default | Value set | New section | IL |
|---|---|---|---|---|---|---|---|---|
| 1 | 141 | VehicleFuelUsage | Vehicle Fuel Usage | `goVehicleFuelUsage` | `1` | DamageValues |  | `IL_2C23` |
| 2 | 142 | VehicleEntityDamage | Vehicle Entity Damage | `goVehicleEntityDamage` | `1` | DamageValues |  | `IL_2C49` |
| 3 | 143 | VehicleBlockDamage | Vehicle Block Damage | `goVehicleBlockDamage` | `1` | DamageValues |  | `IL_2C6F` |
| 4 | 144 | VehicleSelfDamage | Vehicle Self Damage | `goVehicleSelfDamage` | `1` | DamageValues |  | `IL_2C95` |
| 5 | 145 | ElectricalOutput | Electrical Output | `goElectricalOutput` | `1` | StaminaRegen | yes | `IL_2CBB` |
| 6 | 146 | SillyCelebrate | Celebrate Kills | `goSillyCelebrate` | `0` | Celebrate | yes | `IL_2CDD` |
| 7 | 147 | SillyBigHeads | Big Heads | `goSillyBigHeads` | `0` | YesNo |  | `IL_2CFF` |
| 8 | 148 | SillyTinyZombies | Tiny Zombies | `goSillyTinyZombies` | `0` | YesNo |  | `IL_2D21` |
| 9 | 150 | SillyLowGravity | Gravity | `goSillyLowGravity` | `1` | Gravity |  | `IL_2D47` |
| 10 | 149 | SillySounds | Silly Sounds | `goSillySounds` | `0` | YesNo |  | `IL_2D69` |
| 11 | 151 | SillyBlackandWhite | Black and White | `goSillyBlackandWhite` | `0` | YesNo |  | `IL_2D8B` |


## 3. Labels, tooltips and the value text

### 3.1 Option name

`BaseSandboxOption.get_OptionNameText` (**IL=46**) resolves the label in this
order (`verified`):

1. if `OverrideOptionName` is set, `Localization.Get(OverrideOptionName)` (or
   empty string when the key does not exist);
2. otherwise `key = "go" + Option.ToString()`; if `Localization.Exists(key)` is
   true return `Localization.Get(key)`;
3. otherwise return `"*" + OptionName`, where `OptionName` is the ctor's name
   literal (the "Ranged Damage"-style English fallback).

So a consumer needs the localization key **or** the ctor literal, and the `*`
prefix means "missing localization". The Literal column in section 2's category
tables is that ctor literal: it is the string returned after the `*` when the
key is absent, and each value is the `ldstr` push at the row's own IL address,
not a display-name guess.

Three options override the key because they reuse an older pref label
(`SetupOptions`, `verified`):

| id | Option | Label key | Description key | Source |
|---|---|---|---|---|
| 2 | `BlockDamage` | `goBlockDamagePlayer` | `goBlockDamagePlayerDesc` | `IL_168A`, `IL_1695` |
| 53 | `AirDropMarker` | `goMarkAirDrops` | `goMarkAirDropsDesc` | `IL_2107`, `IL_2112` |
| 78 | `GlobalLootCount` | `goLootAbundance` | `goLootAbundanceDesc` | `IL_22FB`, `IL_2306` |

Every other option in the table has both `go<EnumName>` and
`go<EnumName>Desc` in the shipped `Data/Config/Localization.csv` (`verified`
by key scan over all 165 names).

### 3.2 Tooltip

`BaseSandboxOption.get_DescriptionText` (**IL=44**) uses
`OverrideDescriptionName` when set, else `"go" + EnumName + "Desc"`, else the
empty string. `XUiC_SandBoxOptionEntry.get_TooltipKey` (**IL=13**) returns that
text. When an option is greyed out by another option, the tooltip switches to
`DisabledByText`, which `SetOption` formats from `xuiSandboxDisabledBy` with the
owner's name and current value (`SandboxOptionManager.SetOption(Int32)`
**IL=157**, `IL_0054`-`IL_007D`); a mod override uses the literal key
`xuiSandboxDisabledByMod` from the entry template.

### 3.3 Tab headers

`TabChangeHelper.UpdateTab` (**IL=22**) sets the tab text to
`Localization.Get("sandboxOptionCategory" + Category)` followed by
`"[00]*[FF]"` when the tab has no unsaved change, or `"[FF]*[FF]"` when it
does. The `[00]`/`[FF]` tags are XUi text colour/alpha codes; the star is
therefore invisible until an entry differs from its original value (`inferred`
from the markup; the header text construction is `verified`). `TabHighlight` is
set when any option in the tab is non-default.

## 4. Value model

### 4.1 Types

`BaseSandboxOption.OptionTypes` is `Invalid=0`, `Int=1`, `Float=2`, `String=3`,
`Bool=4` (`verified`; no `SandboxOptionString` exists). The three concrete
classes store only `CurrentValue` and `DefaultValue` of their primitive:
`SandboxOptionFloat.Single`, `SandboxOptionInt.Int32`,
`SandboxOptionBoolean.Boolean`.

A preset and a sandbox code never store the primitive. They store the **index**
into the option's `SandboxOptionValueSet` (`PresetValues` is
`Dictionary<SandboxOptions, int>`). The live option object stores the primitive
and converts back with `GetValueIndex()`.

### 4.2 Membership, not clamping

Every option points by name at one of 65 value sets. There is no min/max range:
the allowed values are the set's array, and a value is valid only if it is a
member.

- `SandboxOptionFloat.SetValue(string)` parses with `StringParsers.TryParseFloat`
  and stores only when `ValueOptions.GetFloatIndex(v) != -1`
  (`verified`, **IL=14**). The int version does the same with
  `TryParseSInt32`/`GetIntIndex` (**IL=14**). The boolean version parses and
  stores without a membership test (**IL=8**), which is equivalent because every
  bool set is `false, true`.
- `SetValueFromIndex(index)` for all three calls the value set's
  `Get{Type}Value(index, out v)`, and on a false return writes `DefaultValue`
  (`verified`; float **IL=12**, int **IL=12**, bool **IL=12**).
- `GetValueIndex()` returns the member index, or `-1` when the current value is
  not in the set.

So a code with a value index outside the set decodes to the option's default,
never to an out-of-catalog value.

### 4.3 Display text

The world-facing text comes from `SandboxOptionValueSet.GetDisplayAtIndex`
(**float IL=78, int IL=74, bool IL=19**). The rule is the same for float and
int (`verified`):

1. if `DisplayValues` has an entry at the index and it is non-null, format is
   `Localization.Get(DisplayValues[index])`;
2. else if `DisplayFormat` is non-empty, format is
   `Localization.Get(DisplayFormat)`;
3. else format is the literal `"{0}"`.
4. the argument is `AlternateDisplayValues[index]` when that string is
   non-empty; otherwise the numeric value. For float the numeric argument is
   `FloatValues[index] * 100`, for int it is `IntValues[index]`.

`String.Format` runs with the current culture. `DisplayValues` may be shorter
than the value array; entries past its end fall through to the format. That is
how `DamageValues` shows `none` at index 0 and `goPercent` percentages at the
rest, and how `AirDrops` shows `goDisabled` at 0, `goAirDropValue` ("Every Day")
at 1, and `goDays` with the alternate strings `1-3`, `3-7`, `1-7` at 2..6.
Note that `goAirDropValue` has no `{0}`, so the alternate `"1"` at index 1 is
not shown (`verified` from the localization string and the format call).

Boolean sets use only the key list: `xuiNo`/`xuiYes` for `YesNo`,
`goSmelter`/`lblContextActionRecipes` for `SmeltingType`.

The UI combo does not clamp either. `XUiC_SandBoxOptionEntry.setComboBoxValue`
(**IL=248**) first scans for an exact value (from index 1), and if none exists
picks the index with the smallest absolute difference (`IL_008B`-`IL_01FE` for
int, `IL_018B`-`IL_01F3` for float). Only a value that is not in the set can hit
that path; normal page interaction always selects a member.

### 4.4 The V3.4.0 tier default change

The committed `tools/sandbox/sandbox_tables.json` was extracted in the V3.2.0
era. Re-extracting the V3.4.0 client gives the same 165 options, 65 sets and
type counts, with four differences (`verified`):

| Row | V3.2.0 extraction | V3.4.0 client |
|---|---|---|
| `ItemTierOptions` values | `1, 2, 3, 4, 5, 6` | `-1, 1, 2, 3, 4, 5, 6` |
| `LootMaxTier` default | `6` | `-1` |
| `CraftingMaxTier` default | `6` | `-1` |
| `TraderMaxTier` default | `6` | `-1` |

Index 0 of `ItemTierOptions` displays as `xuiDefault` ("Default"), so the three
"max tier" options now default to no override rather than tier 6. The JSON pin
has not been re-extracted in this change; this doc is the V3.4.0 reading.

## 5. The 65 value sets

The `IL` column is the `newobj SandboxOptionValueSet*::.ctor` address inside
`SetupOptions`. `Display` lists the per-index `DisplayValues` keys (when the
array is shorter than the values, the remaining indices use `format`), the
`DisplayFormat` key, and the `AlternateDisplayValues` strings where present.

| Value set | Type | Values | Display | IL |
|---|---|---|---|---|
| DamageValues | float | 0, 0.25, 0.35, 0.5, 0.65, 0.75, 0.85, 1, 1.25, 1.5, 2, 2.5, 3 | keys: `none`; format `goPercent` | `IL_000B` |
| DamageValuesNoNone | float | 0.25, 0.35, 0.5, 0.65, 0.75, 0.85, 1, 1.25, 1.5, 2, 2.5, 3 | format `goPercent` | `IL_0059` |
| PlayerSpeedValues | float | 0, 0.25, 0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.3, 1.4, 1.5, 2, 3 | keys: `none`; format `goPercent` | `IL_0093` |
| PlayerSpeedValuesWithNone | float | 0.25, 0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.3, 1.4, 1.5, 2, 3 | format `goPercent` | `IL_00E1` |
| SpeedValues | float | 0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 3 | keys: `none`; format `goPercent` | `IL_011B` |
| StaminaUsage | float | 0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2 | keys: `none`; format `goPercent` | `IL_0169` |
| LootAbundanceValues | float | 0, 0.25, 0.35, 0.5, 0.65, 0.75, 0.85, 1, 1.25, 1.5, 2, 3, 4, 5 | keys: `none`; format `goPercent` | `IL_01B7` |
| ZombieRageChance | float | 0, 0.15, 0.3, 0.35, 0.4, 0.5, 0.6, 0.75, 0.9, 1 | keys: `none`; format `goPercent` | `IL_0205` |
| ZombieSpeeds | int | 0, 1, 2, 3, 4 | keys: `goZMWalk`, `goZMJog`, `goZMRun`, `goZMSprint`, `goZMNightmare` | `IL_0253` |
| AISmellMode | int | 0, 1, 2, 3, 4, 5 | keys: `none`, `goZMWalk`, `goZMJog`, `goZMRun`, `goZMSprint`, `goZMNightmare` | `IL_02B9` |
| JumpStrength | float | 0, 0.5, 1, 1.25, 1.5, 2, 3 | keys: `none`; format `goPercent` | `IL_0327` |
| StaminaRegen | float | 0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 3 | format `goPercent` | `IL_0374` |
| XPGain | float | 0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2, 3, 5 | keys: `none`; format `goPercent` | `IL_03AD` |
| JarRefund | float | 0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1 | keys: `none`; format `goPercent` | `IL_03FB` |
| BarterValues | float | 0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2, 3, 4 | keys: `none`; format `goPercent` | `IL_0449` |
| DisabledLowDefaultHigh | float | 0, 0.25, 0.5, 1, 1.5, 2 | keys: `goDisabled`, `goVeryLow`, `goLow`, `goDefault`, `goHigh`, `goVeryHigh` | `IL_0497` |
| LowDefaultHigh | float | 0.25, 0.5, 1, 1.5, 2 | keys: `goVeryLow`, `goLow`, `goDefault`, `goHigh`, `goVeryHigh` | `IL_0501` |
| Encumbrance | float | 10, 1.35, 1, 0.7, 0.35, 0 | keys: `goDisabled`, `goLow`, `goDefault`, `goHigh`, `goVeryHigh`, `xuiOptionsVideoTexQualityFull` | `IL_0563` |
| SkillGainRate | int | 1, 2, 3, 4, 5 | plain number | `IL_05CD` |
| PointsPer | int | 0, 1, 2, 3, 4, 5, 6, 7 | keys: `none` | `IL_05FE` |
| StarterSkillPoints | int | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | keys: `none` | `IL_0644` |
| BloodMoonFrequency | int | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 14, 20, 30 | keys: `goDisabled`, `goDay`; format `goDays` | `IL_068B` |
| BloodMoonRange | int | 0, 1, 2, 3, 4, 7, 10, 14, 20 | keys: `goDays`, `goDay`; format `goDays` | `IL_06E6` |
| BloodMoonWarning | int | 0, 1, 2 | keys: `goDisabled`, `goMorning`, `goEvening` | `IL_0741` |
| BloodMoonCount | int | 4, 6, 8, 10, 12, 16, 24, 32, 64 | format `goEnemies` | `IL_0794` |
| AirDrops | int | 0, 1, 2, 3, 4, 5, 6 | keys: `goDisabled`, `goAirDropValue`; format `goDays`; alt: `1`, `1-3`, `3`, `3-7`, `7`, `1-7` | `IL_07D2` |
| AirDropRandomTime | int | 0, 1, 2, 3, 4, 5, 6 | keys: `none`, `goMorning`, `goMidDayOnly`, `goEvening`, `goNightOnly`, `goAllDay`, `goAnyValue` | `IL_0871` |
| StormFrequency | float | 0, 0.5, 1, 1.5, 2, 3, 4, 5 | keys: `none`; format `goPercent` | `IL_08E7` |
| QuestPerTier | int | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 | keys: `none` | `IL_0934` |
| QuestPerDay | int | -1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | keys: `goUnlimited` | `IL_097B` |
| TraderArea | int | 0, 1, 2 | keys: `xuiYes`, `goClaimable`, `goNotClaimable` | `IL_09C2` |
| TraderResetInterval | int | -1, 1, 2, 3, 4, 5, 6, 7, 14 | keys: `xuiDefault`, `goDay`; format `goDays` | `IL_0A15` |
| ItemTierOptions | int | -1, 1, 2, 3, 4, 5, 6 | keys: `xuiDefault` | `IL_0A70` |
| DewCollectorInput | float | 0, 1, 2, 3 | keys: `none`; format `goPercent` | `IL_0AB6` |
| ApiaryInput | float | 0, 0.2, 0.4, 0.6, 0.8, 1, 1.5, 2, 3 | keys: `none`; format `goPercent` | `IL_0B03` |
| CollectorOutput | float | 1, 2, 3, 4, 5 | format `goPercent` | `IL_0B51` |
| BackpackCrafting | int | 0, 1, 2, 3 | keys: `xuiNo`, `xuiYes`, `goLimited`, `goWorkbenchOnly` | `IL_0B8A` |
| DeathPenalty | int | 0, 1, 2, 3 | keys: `none`, `goXPOnly`, `goInjured`, `goPermaDeath` | `IL_0BE8` |
| DropOnDeath | int | 0, 1, 2, 3, 4, 5, 6 | keys: `none`, `lblAll`, `goToolbelt`, `goBackpack`, `goEquipment`, `goCarriedOnly`, `goDeleteAll` | `IL_0C46` |
| DropOnQuit | int | 0, 1, 2, 3, 4, 5 | keys: `none`, `lblAll`, `goToolbelt`, `goBackpack`, `goEquipment`, `goCarriedOnly` | `IL_0CBC` |
| LoseItemsOnDeathType | int | 0, 1, 2, 3, 4, 5 | keys: `none`, `lblAll`, `goToolbelt`, `goBackpack`, `goEquipment`, `goCarriedOnly` | `IL_0D2A` |
| DegradeItemsOnDeath | int | 0, 1, 2, 3 | keys: `none`, `xuiDurability`, `xuiMaxDurability`, `xuiBoth` | `IL_0D98` |
| TraderHourPresets | int | 0, 1, 2, 3, 4, 5, 6 | keys: `xuiDefault`, `goMorning`, `goMidDayOnly`, `goEvening`, `goNightOnly`, `goOnlyClosedOnBM`, `goAlwaysOpen` | `IL_0DF6` |
| YesNo | bool | false, true | keys: `xuiNo`, `xuiYes` | `IL_0E6C` |
| Celebrate | int | 0, 1, 2 | keys: `xuiNo`, `xuiYes`, `goHeadshotOnly` | `IL_0EB3` |
| ShowXP | int | 0, 1, 2, 3 | keys: `lblAll`, `goBarOnly`, `goNotificationsOnly`, `none` | `IL_0F06` |
| HeadshotMode | int | 0, 1, 2 | keys: `none`, `goHeadshotOnly`, `goHeadshotFinisher` | `IL_0F64` |
| MaxEnemyType | int | 0, 1, 2, 3, 4, 5 | keys: `goNormals`, `goStrongs`, `goSpecials`, `goFerals`, `goRadiated`, `goElites` | `IL_0FB7` |
| MaxTechType | int | 0, 1, 2, 3, 4 | keys: `none`, `goTech0`, `goTech1`, `goTech2`, `goTech3` | `IL_1025` |
| LoseItemCount | int | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | keys: `1-3`, `1-5`, `1-10`, `1-20`, `3-5`, `5-7`, `5-10`, `7-10`, `10-15`, `15-20` | `IL_108B` |
| DayNightLength | int | 10, 20, 30, 40, 50, 60, 90, 120 | plain number | `IL_111C` |
| DayLightLength | int | 0, 4, 6, 8, 10, 12, 14, 16, 18, 20, 24 | keys: `goAlwaysNight`, `4`, `6`, `8`, `10`, `12`, `14`, `16`, `18`, `20`, `goAlwaysDay` | `IL_114D` |
| LootRespawnDays | int | -1, 5, 7, 10, 15, 20, 30, 40, 50 | keys: `goDisabled` | `IL_11E7` |
| MaxChunkAge | int | -1, 1, 3, 5, 7, 10, 20, 30, 40, 50, 75, 100 | keys: `goDisabled` | `IL_122E` |
| Gravity | float | 0.5, 0.6, 0.7, 0.8, 0.9, 1 | format `goPercent` | `IL_1275` |
| SlowToFast | int | 0, 1, 2, 3, 4, 5 | keys: `xuiDefault`, `goVerySlow`, `goSlow`, `goNormal`, `goFast`, `goVeryFast` | `IL_12AE` |
| BiomeEnemyDensity | int | -1, 0, 1, 2, 3, 4, 5 | keys: `none`, `xuiDefault`, `goVeryLow`, `goLow`, `goMedium`, `goHigh`, `goVeryHigh` | `IL_131C` |
| SmeltingType | bool | false, true | keys: `goSmelter`, `lblContextActionRecipes` | `IL_1392` |
| RepairTypes | int | 0, 1, 2, 3 | keys: `none`, `goRepairOnly`, `goCombineOnly`, `xuiBoth` | `IL_13D9` |
| MaxDegradationAmounts | float | 0, 0.05, 0.1, 0.15, 0.2, 0.25 | keys: `none`; format `goPercent` | `IL_1437` |
| CropGrowthSpeed | float | 1000, 0, 0.2, 0.5, 0.75, 1, 1.5, 2, 3 | keys: `none`, `xuiInstant`; format `goPercent` | `IL_1484` |
| ZombieFeralSense | int | 0, 1, 2, 3 | keys: `goDisabled`, `goZMDay`, `goZMNight`, `goZMAll` | `IL_14DA` |
| FullChickenStressEvent | int | 0, 1, 2, 3, 4, 5 | keys: `none`, `goRandom`, `goDropChicken`, `goAngryChicken`, `goZombieHorde`, `goMurderChickens` | `IL_1538` |
| ShowLocationTypes | int | 0, 1, 2 | keys: `xuiNo`, `xuiYes`, `goNameOnly` | `IL_15A6` |
| MaxStackSize | float | 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4, 5 | format `goPercent` | `IL_15F9` |


## 6. Preset records and the sandbox code

### 6.1 Code grammar

`SandboxOptionPreset.saveOptionsToCode` (**IL=39**) emits:

```text
code := <version> ( <option: 2 letters> <valueIndex: 1 letter> )*
```

- `<version>` is `SandboxOptionManager.currentVersion`, set to `'A'` (65) in
  `.cctor` (`IL_0043`-`IL_0045`). `LoadOptionsFromCode` (**IL=68**) rejects an
  empty code and a code whose first char is not `'A'`
  (`IL_0006`-`IL_0022`). The two-argument overload (**IL=78**) applies the same
  check and also requires a non-null preset (`IL_0000`-`IL_001F`).
  `StoreOptionsInPresetFromCode` (**IL=82**) applies the rejection only to a
  user preset: it returns false when `IsUserPreset` is set and the code is
  empty or starts with another character (`IL_0000`-`IL_0024`). A non-user
  preset, which is the internal and mod path, continues in either case and,
  when the code is non-empty, strips its first character as the version slot
  (`IL_003B`-`IL_0042`), so a wrong first character is accepted there rather
  than refused. The shipped Nomad difficulty preset is internal, and its empty
  code is accepted by that branch.
- The option group is base-26: `((c0 - 'A') * 26) + (c1 - 'A')`
  (`Alpha2ToIndex`, **IL=50**); ids 0..675 are representable. The currently
  used ids are 0..164, so the first letter is `A`..`G`.
- The value letter is `'A' + index` (`AlphaToIndex`, **IL=16**), index 0..25.
  Value sets in stock have at most 16 entries, so one letter is enough.
- The encoder (`IndexToAlpha2` **IL=34**, `IndexToAlpha` **IL=20**) refuses an
  index outside 0..675 or 0..26.
- Only changed options are emitted: `SaveCurrentToPreset` (**IL=49**) walks
  `OptionsByCategory` in category insertion order, then each category's list in
  registration order, and adds `(option, GetValueIndex())` when
  `BaseSandboxOption.IsChanged()` is true.

`IsChanged()` is a primitive comparison with the ctor default: float/int
`CurrentValue != DefaultValue`, bool inequality. There is no tolerance.

### 6.2 Decoding

`LoadOptionsFromCode(code)` (**IL=68**) works on the live options; the
two-argument overload (**IL=78**) and `StoreOptionsInPresetFromCode` (**IL=82**)
fill a preset's `PresetValues` without touching live state. All three:

1. `LoadOptionsFromCode(code)` resets the live options first
   (`ResetAllToDefault` at `IL_0001`); the two-argument preset overload clears
   the preset's `PresetValues` and does not touch live state
   (`IL_0020`-`IL_0026`); `StoreOptionsInPresetFromCode` also calls
   `ResetAllToDefault` on the live manager (`IL_0025`) before filling the
   preset, so loading a mod preset rebinds live state as a side effect;
2. on the live and two-argument paths, require the version char `'A'`; an empty
   code returns false after `LoadOptionsFromCode` resets the live options, and
   the two-argument path returns false before it clears the preset.
   `StoreOptionsInPresetFromCode` requires the same only for a user preset; its
   non-user branch accepts an empty code as all defaults and strips the first
   character of a non-empty code (section 6.1);
3. strip the version char, then read `count = stripped.Length / 3` groups;
4. for each group, decode the id and index, look the option up by id, and only
   apply it when the id exists (`verified` in `LoadOptionsFromCode`) or when the
   id exists and `IsValidIndex(index)` is true (`verified` in the preset
   variants).

Consequences a consumer must reproduce:

- A trailing partial group is ignored: `count = stripped.Length / 3`, and the
  remainder after the last complete group is not read. A 14-character code is
  the version plus 13 characters, so four groups are read and the thirteenth
  character is dropped.
- A repeated option id is last-wins in `LoadOptionsFromCode` (it just calls
  `SetValueFromIndex` twice) but the preset path calls
  `PresetValues.Add(id, index)`, so a repeated id with two valid indices throws
  `ArgumentException` (`verified` from the missing `ContainsKey` guard at
  `IL_00A6`-`IL_00B0`; whether a caller catches it is `not decoded`).
- An invalid value index becomes the option's default in the live path
  (`SetValueFromIndex`) and is skipped entirely in the preset path
  (`IsValidIndex`).
- An unknown option id is skipped in the live path (no dictionary lookup on a
  missing key) and skipped in the preset path.
- An empty code is all defaults. The shipped Nomad difficulty preset is exactly
  this (`code=""` in `tools/sandbox/sandbox_presets.xml`).

The `ABEABTBBWADFP` template in `sandbox_overrides.xml` is 13 characters, so
the version `A` is followed by exactly four groups and there is no trailing
character. The groups are `BEA` (id 30, `EnemySpawnMode`, index 0, `false`;
display `xuiNo`), `BTB` (id 45, `BiomeDayAnimalRespawn`, index 1, display
`goVerySlow`), `BWA` (id 48, `BloodMoonFrequency`, index 0, display
`goDisabled`) and `DFP` (id 83, `ResourceLootCount`, index 15).
`LootAbundanceValues` has 14 members, indices 0..13, so `DFP` is out of range:
the live path writes the option's default (1.0), and the preset path skips the
group. The first `A` is the version char, not part of the first group; reading
the string as `ABE`/`ABT`/`BBW`/`ADF` treats the version as an option letter and
does not match `LoadOptionsFromCode`. The template is a shape example, not a
stock preset. Do not ship it as a real preset.

### 6.3 Worked example: the Adventurer code

The shipped dedicated `serverconfig.xml` carries
`AAAJABJACJADJARFBNC` (19 chars: version `A` plus six groups). The internal
Difficulty preset named Adventurer is a shorter code, `AAAJABJARFBNC` (four
groups), because it does not change the block or terrain damage legs.

| Group | Option letters | id | Value letter | Index | Option | Value set | Result |
|---|---|---|---|---|---|---|---|
| 1 | `AA` | 0 | `J` | 9 | `RangedDamage` | `DamageValues` | 1.5 |
| 2 | `AB` | 1 | `J` | 9 | `MeleeDamage` | `DamageValues` | 1.5 |
| 3 | `AC` | 2 | `J` | 9 | `BlockDamage` | `DamageValues` | 1.5 |
| 4 | `AD` | 3 | `J` | 9 | `TerrainDamage` | `DamageValues` | 1.5 |
| 5 | `AR` | 17 | `F` | 5 | `IncomingDamage` | `DamageValues` | 0.75 |
| 6 | `BN` | 39 | `C` | 2 | `AISmellMode` | `AISmellMode` | index 2 (`goZMJog`) |

The last group is `AISmellMode`, not `ZombieFeralSense`: the option table puts
`ZombieFeralSense` at id 38 (`BM`), so a code for its index 2 would end `BMC`.
The dedicated config's `BNC` therefore sets `AISmellMode` to `goZMJog`.

Re-encoding these six changed options in page order (0..3 and 17 are General,
before 39 in Entities) gives the same string, so the dedicated default is
consistent with a UI-generated code. The internal Difficulty Adventurer code is
`AAAJABJARFBNC`, i.e. groups 1, 2, 5 and 6 of the same table; the dedicated
config adds the two damage legs. The other stock difficulty codes decode the
same way (`verified` by decoding all 17 presets in
`tools/sandbox/sandbox_presets.xml` against the V3.4.0 tables: every group
resolves to an existing option with a valid index, no duplicates, no trailing
characters).

The page's own code display is built the same way: `updateCode` (**IL=22**)
copies the live settings into a temporary preset with
`SaveCurrentToNewPreset("temppreset", "temp", false)` and shows
`SandboxCode`; the copy button writes that string to the system clipboard
(`BtnCopyCode_OnPressed` **IL=7**), and the paste button decodes the clipboard
into the Custom preset and selects it (`BtnPasteCode_OnPressed` **IL=17**).

A code generated from the UI is ordered by page order, not by id. If the
changed set is `WalkSpeed` (6), `CrouchRunSpeed` (112) and `EntityDamage` (30),
the emitted groups are `AG?`, `EI?`, `BE?` in that order, not ascending ids.
Any order decodes correctly; byte-identical stock output needs page order.

### 6.4 Preset records in `sandbox_overrides.xml`

`SandboxOverridesFromXml.CreateOverrides` (`<CreateOverrides>d__0.MoveNext`,
**IL=134**) walks the root's child elements and accepts exactly two names
(`verified`):

| Element | Action |
|---|---|
| `<preset .../>` | `LoadPresetFromXml(element, "Modded", true)` (`IL_009D`-`IL_00AE`) |
| `<sandbox_override option="EnumName"/>` | `AddOverride(Enum.TryParse(option))` (`IL_00C7`-`IL_0104`); an unresolvable name is ignored |
| anything else | throws `"Unrecognized xml element"` (`IL_0106`-`IL_0127`) |

`LoadPresetFromXml` (**IL=154**) requires `name` and `code` and at least one of
`description` / `description_key` (`IL_0000`-`IL_0051`); a record missing one of
those is silently dropped. The attributes it reads:

| Attribute | Field | Notes |
|---|---|---|
| `name` | `Name` | required |
| `localized_name` | `LocalizedName` | optional; `DisplayName` localizes it, else falls back to `Name` |
| `description` | `Description` | used when `DescriptionKey` is empty |
| `description_key` | `DescriptionKey` | wins over `Description` when set |
| `icon` | `Icon` | optional asset path, `@modfolder` allowed |
| `code` | `PresetValues` | decoded by `StoreOptionsInPresetFromCode`; a wrong version or a failed decode drops the preset |
| `default` | `IsDefault` | case-insensitive `"true"`; `GetDefaultPreset` returns the last such preset |
| `difficulty_rating` | `DifficultyRating` (Int16) | parsed if present; values above 10 are clamped to 10, no lower clamp |
| `always_show` | `AlwaysShow` list | comma split on `,`, each token `Enum.TryParse`; missing names skipped |
| `category` | `Group` | ignored when the caller passes a group override (the mod file passes `"Modded"`) |

The mod file's presets are therefore always in the `Modded` group and are
marked `IsModded`; `Reload` calls `RemoveOverrides` first, which drops every
`IsModded` preset and clears the override list (`RemoveOverrides` **IL=29**).

The stock file's 150 commented option names are **stale**: 18 current enum
names are absent (`BiomeDay*`/`BiomeNight*` density and respawn,
`BookLootCount`, `ChickenCoop*`, `CrouchRunSpeed`, `FullChickenStressEvent`,
`HungerMultiplier`, `InfectionChance`, `StackSizeMultiplier`,
`ThirstMultiplier`) and three commented names no longer exist
(`BiomeEnemyDensity`, `BiomeZombieRespawn`, `BiomeAnimalRespawn`). An
`sandbox_override` naming one of the latter is silently ignored by
`Enum.TryParse`. The enum, not the comment list, is authoritative.

### 6.5 `sandbox_override`

`AddOverride` (**IL=12**) adds the id to a static `overrideList`.
`IsOverriden` (**IL=8**) tests membership; every typed getter consults the list
first and returns `GetDefaultIntValue`/`GetDefaultFloatValue`/
`GetDefaultBoolValue` instead of the live value (`GetInt` **IL=25**,
`IL_0012`-`IL_003B`; the same shape is in the other getters). The UI marks the
entry disabled (`XUiC_SandBoxOptionEntry.get_Enabled` **IL=17** returns false
when `IsOverriden`), and the combo's tooltip becomes
`xuiSandboxDisabledByMod`. The override is therefore a read-time lock at the
default value, not a value injection.

### 6.6 Preset sources and groups

`LoadPresets` (**IL=64**) rebuilds the list in this order:

1. `LoadInternalPresets` (**IL=43**): `Resources.Load("Data/Sandbox/sandbox_presets")`
   as a TextAsset, parse as XML, call `LoadPresetFromXml(child, null, false)`
   for each `<preset>`. The asset is committed as
   [`tools/sandbox/sandbox_presets.xml`](../../tools/sandbox/sandbox_presets.xml)
   (17 presets: 6 Difficulty, 11 Official);
2. user files in `<UserDataDir>/Presets/*.xml`, each parsed by `LoadPreset`
   (**IL=103**), which reads `<property name="code|description|icon" value="..."/>`
   children, forces `IsUserPreset = true` and `Group = "User"`, and defaults the
   icon to `Data/Sandbox/icons/user_custom`;
3. the static `CustomPreset` (`Name = "Custom"`,
   `LocalizedName = "sandboxPresetGroupCustom"`, `Icon =
   Data/Sandbox/icons/user_custom`, `IsCustomPreset = true`), appended last.

`GetAllPresetGroups` (**IL=29**) returns the distinct `Group` strings in list
order; the selector drops `"Custom"` and empty groups, and appends a `Custom`
group when the caller allows it (`updatePresetGroups` **IL=67**). The shipped
catalog therefore shows two groups in the New Game selector (Difficulty,
Official) plus Modded/User when those sources exist.

## 7. Server/client split

```mermaid
flowchart TD
  NG[XUiC_NewContinueGameSettings.updateSandboxData] -->|pref 295 = preset name<br/>pref 296 = preset code| SDF[gameOptions.sdf]
  SP[XUiC_SandboxOptions sandbox page] -->|pref 295; pref 296 only for Custom| NG
  SDF --> SS[GameManager.StartAsServer coroutine]
  SS -->|LoadOptionsFromCode pref 296| MGR[SandboxOptionManager]
  MGR --> APPLY[UpdateInGameValuesWithSandboxOptions]
  SS --> GM[GameModeAbstract.Init]
  GM -->|GameStats 71 = pref 296| GS[GameStats]
  GS --> NET[NetPackageGameStats, ToClient]
  NET --> CL[EntityPlayerLocal.AfterPlayerRespawn<br/>LoadOptionsFromCode GameStats 71]
  GSI[GameServerInfo.BuildGameServerInfo] -->|GameInfoString 18 = pref 295<br/>19 = pref 296| BROWSER[server browser]
```

### 7.1 The two prefs and who writes them

`EnumGamePrefs.SandboxPreset = 295` and `EnumGamePrefs.SandboxCode = 296`
(`verified` from the enum dump). `XUiC_NewContinueGameSettings.updateSandboxData`
(**IL=40**) writes both on every preset selection:
`pref 295 = selectedPreset.InternalName`, `pref 296 = selectedPreset.SandboxCode`
(`IL_000C`-`IL_0027`). It then either loads a Custom code into the live manager
or points the read-only display at the preset name (`IL_002C`-`IL_0065`).
`SaveGameOptions` (**IL=30**) persists prefs 295 and 296 into
`<save>/gameOptions.sdf` and, when asked, `<root>/newGameOptions.sdf`
(`IL_001D`-`IL_0065`).

The sandbox page itself writes pref 295 and, in `applyPresetSettings`
(**IL=17**), writes pref 296 only when the current preset is Custom; for a named
preset it writes the empty string (`IL_0015`-`IL_0039`). The two views stay
coherent because closing the page runs the New Game page callback
`XUiC_NewContinueBase.OnOpenSandboxSettingsRequested` (**IL=7**) into
`<OnOpenSandboxSettingsRequested>b__23_0` (**IL=4**), which calls
`UpdateSandboxPresetGroups` (**IL=35**) and then `updateSandboxData`, rewriting
pref 296 from the named preset's code. The code string, not the preset name, is
the value the server reads.

### 7.2 What the server enforces

The `GameManager.StartAsServer` coroutine checks
`SandboxOptionManager.HasInstance`, warns when it is false
(`"Sandbox Option Manager not initialized before starting server..."`), calls
`LoadOptionsFromCode(GamePrefs.GetString(296))` and then
`UpdateInGameValuesWithSandboxOptions` (`<StartAsServer>d__167.MoveNext`
`IL_00B8`-`IL_00F0`). `UpdateInGameValuesWithSandboxOptions` (**IL=744**) pushes
the values into the static fields the simulation reads; the per-field fan-out is
in [../admin/sandbox-options.md](../admin/sandbox-options.md) §5. That push is
the enforcement point: the server process owns the values its simulation uses.

A malformed or empty code is not a startup failure. `LoadOptionsFromCode`
returns false after resetting every option to default, so a server with a bad
code runs the default game.

### 7.3 What the client receives

`GameModeAbstract.Init` (**IL=205**) copies pref 296 into
`EnumGameStats.SandboxCode = 71` at `IL_026E`-`IL_027A`. The `GameStats`
property table marks stats 70 (`SandboxPreset`) and 71 (`SandboxCode`) as
persistent strings (`initPropertyDecl` **IL=702**, rows at `IL_0606`-`IL_062C`:
constructor arg `bPersistent=1`, `type=2` for both). `GameStats.Write`
(**IL=60**) emits only persistent rows, typed by that table, with no per-field
name; `NetPackageGameStats.Setup` (**IL=19**) captures that blob and
`NetPackageGameStats.write` (**IL=15**) frames it as an `i16` length plus the
bytes. The package's direction is `ToClient` (`get_PackageDirection` **IL=2**,
direction value 2); `readStatsCo` calls `GameStats.Read` (nested
`<readStatsCo>d__6.MoveNext` `IL_009A`).

The client decodes the string at two branch sites in
`EntityPlayerLocal.AfterPlayerRespawn` (**IL=219**): `IL_0191`-`IL_01A5` and
`IL_01C3`-`IL_01D7`, each followed by
`UpdateInGameValuesWithSandboxOptions(false)` and
`AdjustItemsForSandboxOptions`. So the whole changed-option state travels as
one string in the existing `GameStats` package, not as one net field per option.

The server browser gets the display copy separately:
`GameServerInfo.BuildGameServerInfo` (**IL=520**) publishes
`GameInfoString.SandboxPreset = 18` from pref 295 and
`GameInfoString.SandboxCode = 19` from pref 296 (`IL_02F8`-`IL_0317`), and
derives `GameInfoBool 7` (`StockSettings`) from whether pref 295 names an
existing preset that is not Custom, Modded or User (`IL_027F`-`IL_02A0`).

### 7.4 What a client can show versus apply

No `NetPackage*` type names a sandbox option, and the codec's only transport in
the IL is `NetPackageGameStats`, whose direction is `ToClient`. A joining
client can decode and display the server's code (`XUiC_SandboxSettingsDisplay`
reads `GameStats 71`) and can save it as a local preset, but it cannot change
the server's live options. The in-game window is read-only for this reason: the
controller has a copy-code button and a Save As Preset button, no Apply. The
menu page owns prefs 295/296 before a game starts and is the only place a
player can change what the server will load.

## 8. What the page needs beyond the table

### 8.1 Window definitions

| Window | Size | Controller | File |
|---|---|---|---|
| `sandboxOptions` (New Game menu) | 1800 x 870 | `SandboxOptions` -> `XUiC_SandboxOptions` | `Data/Config/XUi_Menu/windows.xml` (window open tag at line 2696) |
| `sandboxSaveAsPreset` | 800 x 300 | `SandboxSettingsSaveAsPreset` -> `XUiC_SandboxSettingsSaveAsPreset` | same file, line 2778 |
| `sandboxOptions` (in-game) | 1260 x 800 | `SandboxSettingsDisplay` -> `XUiC_SandboxSettingsDisplay` | `Data/Config/XUi_InGame/windows.xml`, line 6257 |
| `sandbox_option` entry | 670 x 40 | `SandBoxOptionEntry` -> `XUiC_SandBoxOptionEntry` | `Data/Config/XUi_Menu/templates.xml`, line 763 |
| `sandbox_tabbutton` | 200 x 40 label | `TabSelectorButton` | same file, line 746 |

The menu page layout: header 50 px; left panel 400 px with a 390 px preset
selector (180 x 180 icon, difficulty skull plus `x{difficulty}` when
`difficulty > 0` and the preset is neither user nor custom, group and preset
combos, description text), then Create/Duplicate/Delete, the current code with
a copy icon, and a Paste Code button; the right panel holds a `TabSelector`
with a 5 x 2 tab header grid and 10 tab contents. Each tab content is a grid of
30 rows by 2 columns of `sandbox_option` cells (60 slots), scrolling. The
bottom row has Back, Defaults (enabled for user or custom presets) and Save
(enabled when `(is_userpreset and has_changes) or is_custom`).

The entry template binds `title` (already localized), `tooltip_key`,
`option_changed`, `option_default`, `option_enabled`,
`option_disabled_by_option`, `has_entry` and `is_separator`. The label text is
`localization(title)` plus `"[FF]*"` when changed or `"[00]*"` when not, so the
marker is a visible star only on changed rows; the combo's `enabled_color` is
white at the default, `228,18,21` (red) otherwise, and grey when disabled.

### 8.2 Preset selector items

`SandboxPresetInfo` (`ctor` **IL=33**) carries `InternalName`, `FormattedName`
(`DisplayName`), `Description` (`DisplayDescription`, key over literal), `Icon`,
`Difficulty` (the Int16 rating widened to int), `IsUserPreset`, `IsCustomPreset`
and `SandboxCode` (re-encoded on demand by `saveOptionsToCode`).
`SandboxPresetGroupData` carries `InternalName` and the localized
`formattedName`. The selector fills its combos from
`GetAllPresetGroups`/`GetPresetsForGroup` and fires
`SandboxPresetSelectionChanged` (`updatePresetsForSelectedGroup` **IL=95**,
`CbxPreset_OnValueChanged` **IL=13**).

### 8.3 Option enable/disable graph

`SetupOptions` builds 14 `DisabledOptionsOnValue` links, 13 of which the page
can fire. The ctor is
`(SandboxOptions[] disabled, T value, bool inverted, bool alwaysShowValuesOnEnabled)`.
`SandboxOptionManager.SetOption` evaluates the link when the owner's value is
set, writes each listed option's `IsEnabled` and a `DisabledByText`, and
`GetAlwaysShowOptions` exposes the list to the display so linked options stay
visible in an in-game summary. The graph (`verified`, decoded from the
`DisabledOptionsOnValue` newobj sites). `SkillGainRate`'s link is built but
unreachable: its value set is 1..5 and the trigger is 0, so no page value can
fire it. It stays in the graph as stock builds it:

| Owner (id) | Trigger value | Disables | Always show | Reachable |
|---|---|---|---|---|
| `StaminaUsage` (9) | 0 | `StaminaRegen` (10) | no | yes |
| `XPMultiplier` (18) | 0 | `ShowXP` (19) | no | yes |
| `SkillGainRate` (116) | 0 | `SkillPointsPerLevel` (117) | no | no |
| `LoseItemsOnDeathType` (22) | 0 | `LoseItemsOnDeathCount` (23) | yes | yes |
| `DegradeItemsOnDeath` (24) | 0 | `DegradeAmountOnDeath` (25) | yes | yes |
| `EnemySpawnMode` (30) | 0 | `MaxEnemyTier` (43), `BiomeDayEnemyDensity` (46), `BiomeDayZombieRespawn` (44), `BiomeNightEnemyDensity` (158), `BiomeNightZombieRespawn` (156), `EntityDamage` (31), `EntityIncomingDamage` (42), `BlockDamageAI` (32), `BlockDamageAIBM` (33), `ZombieMove` (34), `ZombieMoveNight` (35), `ZombieFeralMove` (36), `ZombieBMMove` (37), `ZombieFeralSense` (38), `AISmellMode` (39), `ZombieRageChance` (41), `AllowZombieDigging` (40), `ZombiesEatAnimals` (47), `HeadshotMode` (16) | no | yes |
| `BloodMoonFrequency` (48) | 0 | `BloodMoonRange` (49), `BloodMoonEnemyCount` (51), `BloodMoonWarning` (50) | no | yes |
| `AirDropFrequency` (52) | 0 | `AirDropRandomTime` (54), `AirDropMarker` (53) | no | yes |
| `StormFreq` (57) | 0 | `StormWarning` (58) | no | yes |
| `ShowDayTime` (72) | 0 | `BloodMoonWarning` (50) | no | yes |
| `GlobalLootCount` (78) | 0 | `FoodLootCount` (79), `DrinkLootCount` (80), `MedicalLootCount` (81), `AmmoLootCount` (82), `ResourceLootCount` (83), `ArmorLootCount` (84), `MeleeLootCount` (85), `RangedLootCount` (86), `DukesLootCount` (87), `CraftingMagazinesLootCount` (88), `BookLootCount` (111), `TreasureMapChance` (89) | no | yes |
| `TradersEnabled` (128) | 0 | `TraderMaxTier` (136), `TraderItemAbundance` (134), `TraderResetInterval` (133), `TraderSellPrices` (130), `TraderBuyPrices` (131), `TraderBuyLimit` (135), `GlobalTSModifier` (65) | no | yes |
| `VendingEnabled` (129) | 0 | `VendingItemAbundance` (138), `VendingResetInterval` (137) | no | yes |
| `ChallengesEnabled` (139) | 0 | `IntroChallengesEnabled` (140) | no | yes |

The `SkillGainRate` row's `no` under `Reachable` is the one link the page
cannot fire; it is kept because `SetupOptions` builds it and the registry holds
it.

The `EnemySpawnMode` blob is a 19-entry static array
(`<PrivateImplementationDetails>` `C200...`, block `IL_1B18`-`IL_1B2D`);
`BloodMoonFrequency` uses the 3-entry `C150...` array (`IL_1F42`-`IL_1F56`);
the `GlobalLootCount` blob is the 12-entry `8ED7...` array
(`IL_22BD`-`IL_22D6`); the `TradersEnabled` blob is the 7-entry `1438...`
array (`IL_2879`-`IL_288D`). The rest are inline `stelem` arrays. Two further
link objects are built but never passed to an option: the 1-entry `[23]`
object at `IL_18ED` and the 6-entry `CE84...` array at `IL_2AE6`. They are
dead constructions, not live gates.

There is no player-level or gamestage gate on any option in the page. The
"difficulty" the page shows is the preset's `difficulty_rating`, drawn as
`x{rating}` skulls; selecting it is a preset choice, not a level check. The
tier-like options (`MaxEnemyTier`, `LootMaxTier`, `CraftingMaxTier`,
`TraderMaxTier`, `MaxTechType`) are ordinary value-set options.

### 8.4 In-game summary text

`XUiC_SandboxSettingsDisplay.updateSandboxData` (**IL=120**) decodes
`sandboxCode` (or looks up `sandboxName`) into a scratch preset, asks
`GetChangedPresetOptions` for the rows, and formats them into
`sandboxvalues` keys `"1"`, `"2"`, `"3"` for the window's three label columns.
`GetChangedPresetOptions` (**IL=155**) starts from the preset's changed keys,
adds each changed option's always-show list and the preset's own `AlwaysShow`,
then emits only that set. Each row is `(OptionNameText, valueText, isDefault)`;
`isDefault` selects the `sandbox_values_template_defaults` colour. The layout is
round-robin across columns: item `column + row * sandbox_values_columns` goes to
column `column`.

The template property setters (`set_SandBoxValuesTemplate` **IL=22** and
`set_SandBoxValuesTemplateDefaults` **IL=22**) replace `%0` with `{0}` and `%1`
with `{1}`, then `AppendFormat(template, name, value)` runs. So `%0` is the
option's display name and `%1` is the value-set display text, not a raw number.
The shipped templates are `[A0A0A0]%0:[-] [E41215]%1[-]\n` for changed rows and
`[A0A0A0]%0:[-] [FFFFFF]%1[-]\n` for default rows.

## 9. Status and open items

`verified`: the 165-row registry and its page order, the 65 value sets and
their display rules, the label/tooltip keys and the three overrides, the
membership/default behaviour, the code grammar and both decode paths, the 14
disable links (one built but unreachable), the XML preset attributes and
override element, the pref/stat plumbing and package direction, the window
sizes and controller names, and the templates' `%0`/`%1` substitution.

`inferred`: the visual effect of the separator padding (blank row between
sections) from the padding arithmetic and the invisible separator template; the
practical consequence that a named preset chosen only through the sandbox page
writes an empty pref 296 until the page closes and the New Game page rewrites
it (the callback chain is verified, the user-visible timing is inferred).

`not decoded`:

- the V3.4.0 **dedicated** assembly's copy of these types (not installed on this
  host, so every claim in sections 6.1 to 6.3 and this section was read from the
  client build; the page is client-only);
- the writer of `GameStats.SandboxPreset = 70`. The V3.4.0
  `GameModeAbstract.Init` copies only pref 296 into stat 71; stat 70 is a
  persistent string in the table but no startup writer was found. The earlier
  note in [../admin/sandbox-options.md](../admin/sandbox-options.md) that stat
  70 is written alongside 71 is not reproduced by the V3.4.0 Init IL;
- whether a caller catches the `ArgumentException` from a repeated option id in
  a preset code;
- the exact `UIGrid.Arrangement` value that selects the column count for
  separator padding (the XML says `horizontal`; the code reads `Columns` only
  when `Arrangement` is the zero value).

The committed `tools/sandbox/sandbox_tables.json` still carries the V3.2.0
three tier defaults and the V3.2.0 `ItemTierOptions`; regenerating it against a
V3.4.0 assembly is a separate change, and section 4.4 records the delta until
then.

## Related docs

| Doc | Role |
|---|---|
| [../admin/sandbox-options.md](../admin/sandbox-options.md) | The `SandboxOptions` type system, apply fan-out, `GamePrefs`/`GameStats` bridge, console and REST surfaces |
| [../admin/server-lifecycle.md](../admin/server-lifecycle.md) | `StartAsServer` sequence that decodes pref 296 |
| [../admin/server-browser-prefabs.md](../admin/server-browser-prefabs.md) | `GameServerInfo` advertisement carrying preset name and code |
| [../network/protocol-packages.md](../network/protocol-packages.md) | `NetPackageGameStats` body and direction |
| [../meta/client-side-surface.md](../meta/client-side-surface.md) | Client-executed XUi surface census |
| [../meta/re-methodology.md](../meta/re-methodology.md) | How these reads were made |

## Changelog

- **2026-12-01:** Corrected section 6.2's `ABEABTBBWADFP` split (13 characters,
  groups `BEA`, `BTB`, `BWA` and `DFP` after the version), section 6.3's last
  Adventurer group (`BN` is id 39 `AISmellMode`, not `ZombieFeralSense` at 38),
  and section 6.1's version-check wording (`StoreOptionsInPresetFromCode`
  rejects an empty or non-`A` code only for a user preset). Added the 165
  constructor name literals to the option tables, marked `SkillGainRate`'s link
  unreachable, and confirmed the client-assembly provenance in section 9.
- **2026-12-01:** First version. Reads the V3.4.0 b10 client assembly: the
  `SetupOptions` registry (165 options, 8 categories, page order), 65 value
  sets and their display keys, label/description resolution and the three key
  overrides, the value-index model and default fallback, the `'A'` code grammar
  with the Adventurer worked example and the decoder edge cases, the
  `sandbox_overrides.xml` preset/override shape, the pref/`GameStats`/
  `NetPackageGameStats`/`GameServerInfo` split, and the window/template
  bindings. Notes the V3.4.0 tier-default delta against the committed
  V3.2.0-era `sandbox_tables.json`.
