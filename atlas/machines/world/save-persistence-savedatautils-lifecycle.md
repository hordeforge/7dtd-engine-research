# SaveDataUtils lifecycle: manager and prefs selection

Generated from [`data/world/save-persistence-savedatautils-lifecycle.json`](../../data/world/save-persistence-savedatautils-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [world](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [World slice dispatcher](world-overview.md)

The SaveDataUtils InitStatic coroutine selects the save manager from the platform provider and then picks the file or Unity prefs implementation.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/save-persistence-savedatautils-lifecycle)

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 10 | 12 |  |

![SaveDataUtils lifecycle: manager and prefs selection](../../svg/world/save-persistence-savedatautils-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Idle" as s0
    state "UpdatePaths" as s1
    state "Probe" as s2
    state "WaitProvider" as s3
    state "RealManager" as s4
    state "Placeholder" as s5
    state "ManagerInit" as s6
    state "PrefsFile" as s7
    state "PrefsUnity" as s8
    state "Done" as s9
    [*] --> s0
    s0 --> s1: init-static-begin
    s1 --> s2
    s2 --> s3: provider-present
    s3 --> s3: yield-until-terminal
    s3 --> s4: status-terminal
    s2 --> s5: provider-null
    s5 --> s6
    s4 --> s6
    s6 --> s7: prefs-file-enabled
    s6 --> s8: prefs-file-disabled
    s7 --> s9
    s8 --> s9
    s9 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Idle |  | initial | SaveDataUtils.InitStaticCoroutine has not started yet behind the once guard. |  |
| UpdatePaths |  | normal | InitStatic calls UpdatePaths to compute managed save paths before probing the provider. |  |
| Probe |  | normal | MultiPlatform.SaveGameProvider is read to decide whether a platform provider exists. |  |
| WaitProvider |  | normal | The coroutine yields until the platform provider Status.IsTerminal condition holds. |  |
| RealManager |  | normal | new SaveDataManager(provider) is created for the console platform path. |  |
| Placeholder |  | normal | SaveDataManager_Placeholder.Instance is selected when no platform provider exists. |  |
| ManagerInit |  | normal | The selected manager Init runs and the user game data root directory is created. |  |
| PrefsFile |  | normal | SaveDataPrefsFile binds the escaped key and value store at prefs.cfg. |  |
| PrefsUnity |  | normal | SaveDataPrefsUnity uses Unity PlayerPrefs, the dedicated default prefs store. |  |
| Done |  | final | InitStaticCoroutine completes with the save manager and prefs implementation selected. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Idle | init-static-begin |  | UpdatePaths | InitStatic begins once behind the s_initStatic guard and calls UpdatePaths. |  | `SaveDataUtils::InitStaticCoroutine` `SaveDataUtils::UpdatePaths` | [`docs/world/save-persistence.md:222`](../../../docs/world/save-persistence.md#L222) |
| 1 | UpdatePaths | automatic |  | Probe | Paths are updated and the provider is read from MultiPlatform.SaveGameProvider. |  |  | [`docs/world/save-persistence.md:223`](../../../docs/world/save-persistence.md#L223) |
| 2 | Probe | provider-present |  | WaitProvider | A non-null platform provider enters the waiting loop for its terminal status. |  |  | [`docs/world/save-persistence.md:224`](../../../docs/world/save-persistence.md#L224) |
| 3 | WaitProvider | yield-until-terminal |  | WaitProvider | The coroutine yields while provider Status.IsTerminal is still false. |  |  | [`docs/world/save-persistence.md:225`](../../../docs/world/save-persistence.md#L225) |
| 4 | WaitProvider | status-terminal |  | RealManager | The terminal provider status allows new SaveDataManager(provider) to be created. |  |  | [`docs/world/save-persistence.md:226`](../../../docs/world/save-persistence.md#L226) |
| 5 | Probe | provider-null |  | Placeholder | A null provider on the dedicated PC path selects SaveDataManager_Placeholder.Instance. |  |  | [`docs/world/save-persistence.md:227`](../../../docs/world/save-persistence.md#L227) |
| 6 | Placeholder | automatic |  | ManagerInit | The placeholder singleton becomes the active manager and Init runs. |  |  | [`docs/world/save-persistence.md:228`](../../../docs/world/save-persistence.md#L228) |
| 7 | RealManager | automatic |  | ManagerInit | The real SaveDataManager is constructed and proceeds to manager Init. |  |  | [`docs/world/save-persistence.md:229`](../../../docs/world/save-persistence.md#L229) |
| 8 | ManagerInit | prefs-file-enabled |  | PrefsFile | LaunchPrefs.PlayerPrefsFile true selects the SaveDataPrefsFile implementation. |  |  | [`docs/world/save-persistence.md:230`](../../../docs/world/save-persistence.md#L230) |
| 9 | ManagerInit | prefs-file-disabled |  | PrefsUnity | LaunchPrefs.PlayerPrefsFile false selects the Unity PlayerPrefs implementation. |  |  | [`docs/world/save-persistence.md:231`](../../../docs/world/save-persistence.md#L231) |
| 10 | PrefsFile | automatic |  | Done | SaveDataPrefsFile binds prefs.cfg and the initialization completes. |  | `SaveDataPrefsFile::Save` | [`docs/world/save-persistence.md:232`](../../../docs/world/save-persistence.md#L232) |
| 11 | PrefsUnity | automatic |  | Done | SaveDataPrefsUnity is installed and the initialization completes. |  | `SaveDataPrefsUnity::Save` | [`docs/world/save-persistence.md:233`](../../../docs/world/save-persistence.md#L233) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `init-static-begin` | InitStatic Begin (once, s_initStatic guard) | GameEntrypoint yields SaveDataUtils.InitStaticCoroutine once behind the s_initStatic guard. |
| `provider-present` | provider != null (console) | MultiPlatform.SaveGameProvider is non-null and takes the real SaveDataManager path. |
| `yield-until-terminal` | yield until Status.IsTerminal | The coroutine yields while the platform provider status has not reached a terminal state. |
| `status-terminal` | new SaveDataManager(provider) | The provider reaches Status.IsTerminal so a real SaveDataManager is created. |
| `provider-null` | provider == null (dedicated PC path) | The provider is null on the dedicated PC path and the placeholder singleton is selected. |
| `prefs-file-enabled` | LaunchPrefs.PlayerPrefsFile true | LaunchPrefs.PlayerPrefsFile is true, selecting the prefs.cfg file implementation. |
| `prefs-file-disabled` | false (dedicated default) | LaunchPrefs.PlayerPrefsFile is false, the dedicated default, selecting Unity PlayerPrefs. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `SaveDataUtils::InitStaticCoroutine` | source | [`docs/world/save-persistence.md`](../../../docs/world/save-persistence.md) |
| `SaveDataUtils::UpdatePaths` | source | [`docs/world/save-persistence.md`](../../../docs/world/save-persistence.md) |
| `SaveDataPrefsFile::Save` | source | [`docs/world/save-persistence.md`](../../../docs/world/save-persistence.md) |
| `SaveDataPrefsUnity::Save` | source | [`docs/world/save-persistence.md`](../../../docs/world/save-persistence.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The dedicated default prefs implementation is SaveDataPrefsUnity, not the prefs.cfg file store, because PlayerPrefsFile is true only on XBoxSeriesS and X (docs/world/save-persistence.md lines 240-243).
- WaitProvider can loop on itself until the platform provider reaches Status.IsTerminal; the placeholder path never yields for provider status (docs/world/save-persistence.md lines 224-228).

## Notes

- LaunchPrefs.PlayerPrefsFile defaults to DeviceFlags.IsCurrent(24) (XBoxSeriesS or X only), so the dedicated server defaults to SaveDataPrefsUnity unless launched with -PlayerPrefsFile (docs/world/save-persistence.md lines 240-243).
- SaveDataManager (the real implementation) is never instantiated on the dedicated server because the provider is null; the dedicated server runs SaveDataManager_Placeholder (docs/world/save-persistence.md lines 266-271).
- SetSaveDataManagerOverride and SetSaveDataPrefsOverride are test or automation hooks with no dedicated caller; Destroy flushes SdPlayerPrefs, cleans up the manager, resets prefs, and destroys the native provider (docs/world/save-persistence.md lines 245-250).
