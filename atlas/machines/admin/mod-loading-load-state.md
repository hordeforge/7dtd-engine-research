# Mod load pipeline

Generated from [`data/admin/mod-loading-load-state.json`](../../data/admin/mod-loading-load-state.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

Mod discovery parses ModInfo.xml, then either skips EAC-incompatible code mods, loads assemblies, initializes IModApi code and patches content to reach loaded, or records a failure terminal state.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/mod-loading-load-state)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 8 | 10 |  |

![Mod load pipeline](../../svg/admin/mod-loading-load-state.svg)

```mermaid
stateDiagram-v2
    state "Discovered" as s0
    state "Definition loaded" as s1
    state "Skipped" as s2
    state "Assemblies loaded" as s3
    state "Failed" as s4
    state "Initialized" as s5
    state "Loaded" as s6
    state "Mod load complete" as s7
    [*] --> s0
    s0 --> s1: modinfo-parsed
    s1 --> s2: code-mod-eac-on
    s1 --> s3: assemblies-load-ok
    s1 --> s4: assembly-load-error
    s3 --> s5: init-ok
    s3 --> s4: init-failed
    s5 --> s6
    s6 --> s7
    s4 --> s7
    s2 --> s7
    s7 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Discovered |  | initial | A mod folder has been found in the scan phase before its definition is loaded. |  |
| Definition loaded |  | normal | The mod ModInfo.xml has been parsed into its definition and load state. |  |
| Skipped |  | normal | The mod was skipped because it needs code while AntiCheat is enabled. |  |
| Assemblies loaded |  | normal | The mod DLL assemblies have been loaded in the first load pass. |  |
| Failed |  | normal | The mod failed to load due to an assembly error, missing IModApi or init failure. |  |
| Initialized |  | normal | The mod IModApi InitMod code ran successfully in the second pass. |  |
| Loaded |  | normal | The mod is fully loaded with content patched and hooks registered, mapping to Success. |  |
| Mod load complete |  | final | The per-mod load pipeline reaches its terminal outcome, loaded, failed or skipped. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Discovered | modinfo-parsed |  | Definition loaded | Scanning a mod folder parses ModInfo.xml and loads the mod definition. |  |  | [`docs/admin/mod-loading.md:101`](../../../docs/admin/mod-loading.md#L101) |
| 1 | Definition loaded | code-mod-eac-on |  | Skipped | A mod needing code with AntiCheat on takes the SkipLoadingWithAntiCheat path. |  |  | [`docs/admin/mod-loading.md:102`](../../../docs/admin/mod-loading.md#L102) |
| 2 | Definition loaded | assemblies-load-ok |  | Assemblies loaded | When assemblies load without error, the mod reaches the assemblies loaded state. |  |  | [`docs/admin/mod-loading.md:103`](../../../docs/admin/mod-loading.md#L103) |
| 3 | Definition loaded | assembly-load-error |  | Failed | An assembly load error records FailedLoadingAssembly for the mod. |  |  | [`docs/admin/mod-loading.md:104`](../../../docs/admin/mod-loading.md#L104) |
| 4 | Assemblies loaded | init-ok |  | Initialized | InitModCode calls IModApi.InitMod in the second load pass and succeeds. |  |  | [`docs/admin/mod-loading.md:105`](../../../docs/admin/mod-loading.md#L105) |
| 5 | Assemblies loaded | init-failed |  | Failed | A missing or throwing IModApi records the mod as failed. |  |  | [`docs/admin/mod-loading.md:106`](../../../docs/admin/mod-loading.md#L106) |
| 6 | Initialized | automatic |  | Loaded | Content is patched and hooks registered, mapping the loaded state to Success. |  |  | [`docs/admin/mod-loading.md:107`](../../../docs/admin/mod-loading.md#L107) |
| 7 | Loaded | automatic |  | Mod load complete | The loaded mod reaches the end of its load pipeline. |  |  | [`docs/admin/mod-loading.md:108`](../../../docs/admin/mod-loading.md#L108) |
| 8 | Failed | automatic |  | Mod load complete | A failed mod reaches the end of its load pipeline with its failure reason recorded. |  |  | [`docs/admin/mod-loading.md:109`](../../../docs/admin/mod-loading.md#L109) |
| 9 | Skipped | automatic |  | Mod load complete | A skipped mod reaches the end of its load pipeline without loading. |  |  | [`docs/admin/mod-loading.md:110`](../../../docs/admin/mod-loading.md#L110) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `modinfo-parsed` | ModInfo.xml parsed | The mod definition was read and parsed from ModInfo.xml during folder scanning. |
| `code-mod-eac-on` | Needs code and AntiCheat on | The mod needs code loading while AntiCheat is enabled and SkipLoadingWithAntiCheat is set. |
| `assemblies-load-ok` | LoadAssemblies ok | The mod assemblies loaded successfully in the assembly load pass. |
| `assembly-load-error` | Assembly load error | An assembly load error records FailedLoadingAssembly for the mod. |
| `init-ok` | InitModCode and IModApi.InitMod succeed | The second pass found an IModApi and InitMod completed successfully. |
| `init-failed` | No or throwing IModApi | No IModApi was found or InitMod threw, recording a failure. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `ModManager::LoadMods` | source | [`docs/admin/mod-loading.md`](../../../docs/admin/mod-loading.md) |
| `Mod::LoadDefinitionFromFolder` | source | [`docs/admin/mod-loading.md`](../../../docs/admin/mod-loading.md) |
| `Mod::LoadMod` | source | [`docs/admin/mod-loading.md`](../../../docs/admin/mod-loading.md) |
| `Mod::LoadAssemblies` | source | [`docs/admin/mod-loading.md`](../../../docs/admin/mod-loading.md) |
| `Mod::InitModCode` | source | [`docs/admin/mod-loading.md`](../../../docs/admin/mod-loading.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- ModManager.LoadMods uses two ordered passes so InitMod can reference types from other mods' already loaded assemblies.

## Notes

- The diagram traces pipeline phases rather than the EModLoadState enum members one-to-one.
- XML-only mods skip assembly and init steps and still patch content under EAC.
