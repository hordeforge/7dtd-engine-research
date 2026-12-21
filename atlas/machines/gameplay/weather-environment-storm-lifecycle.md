# Per-biome storm state machine

Generated from [`data/gameplay/weather-environment-storm-lifecycle.json`](../../data/gameplay/weather-environment-storm-lifecycle.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

BiomeWeather.ServerTimeUpdate schedules the next storm off GameRandom, switches to the stormbuild weather during Building, enters Storming when the build window elapses, and resets to Clear after stormWorldTime plus stormDuration; StormFrequency zero disables storms by pinning stormWorldTime to int.MaxValue.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/weather-environment-storm-lifecycle)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 4 | 6 | `stormState` |

![Per-biome storm state machine](../../svg/gameplay/weather-environment-storm-lifecycle.svg)

```mermaid
stateDiagram-v2
    state "Clear" as s0
    state "Scheduled" as s1
    state "Building" as s2
    state "Storming" as s3
    [*] --> s0
    s0 --> s1
    s1 --> s2: storm-time-reached
    s2 --> s2: countdown-tick
    s2 --> s3: build-window-elapsed
    s3 --> s0: storm-duration-elapsed
    s0 --> s0: storms-disabled
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Clear |  | initial | stormState is zero and the biome is not in a storm; the next storm may be scheduled or disabled. |  |
| Scheduled |  | normal | The next stormWorldTime and stormDuration were picked with GameRandom and the biome waits for that time. |  |
| Building |  | normal | stormState is one, SetWeather switched to stormbuild and remainingSeconds counts down to clients. |  |
| Storming |  | normal | stormState is two and SetWeather switched to storm until stormWorldTime plus stormDuration passes. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Clear | automatic |  | Scheduled | ServerTimeUpdate picks the next stormWorldTime and stormDuration with GameRandom while clear. |  |  | [`docs/gameplay/weather-environment.md:151`](../../../docs/gameplay/weather-environment.md#L151) |
| 1 | Scheduled | storm-time-reached |  | Building | World time reaches stormWorldTime, SetWeather switches to stormbuild and stormState becomes 1. | `stormState = 1` | `WeatherManager/BiomeWeather::SetWeather` | [`docs/gameplay/weather-environment.md:152`](../../../docs/gameplay/weather-environment.md#L152) |
| 2 | Building | countdown-tick |  | Building | remainingSeconds counts down during the build window and is sent to clients. |  |  | [`docs/gameplay/weather-environment.md:153`](../../../docs/gameplay/weather-environment.md#L153) |
| 3 | Building | build-window-elapsed |  | Storming | The build window elapses, SetWeather switches to storm and stormState becomes 2. | `stormState = 2` | `WeatherManager/BiomeWeather::SetWeather` | [`docs/gameplay/weather-environment.md:154`](../../../docs/gameplay/weather-environment.md#L154) |
| 4 | Storming | storm-duration-elapsed |  | Clear | World time passes stormWorldTime plus stormDuration, stormState resets to 0 and a new storm is rescheduled. | `stormState = 0` |  | [`docs/gameplay/weather-environment.md:155`](../../../docs/gameplay/weather-environment.md#L155) |
| 5 | Clear | storms-disabled |  | Clear | StormFrequency zero pins stormWorldTime to int.MaxValue so storms never start. | `stormWorldTime = 2147483647` |  | [`docs/gameplay/weather-environment.md:156`](../../../docs/gameplay/weather-environment.md#L156) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `storm-time-reached` | stormWorldTime reached | World time reaches stormWorldTime and SetWeather switches to stormbuild. |
| `countdown-tick` | Build countdown tick | remainingSeconds counts down during the build window and is sent to clients. |
| `build-window-elapsed` | Build window elapsed | The stormbuild window elapses and SetWeather switches to the storm weather. |
| `storm-duration-elapsed` | Storm duration elapsed | World time passes stormWorldTime plus stormDuration and the storm clears and reschedules. |
| `storms-disabled` | StormFrequency is zero | World.StormFrequency is zero, so stormWorldTime is pinned to int.MaxValue and storms never start. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `stormState` | output | int | 0 | 0 = clear, 1 = building, 2 = storming | Per-biome storm state: 0 clear, 1 building storm, 2 storming. |
| `stormFrequency` | input | int | 0 |  | World.StormFrequency from world data; zero pins stormWorldTime to int.MaxValue and disables storms. |
| `stormWorldTime` | internal | int | 0 |  | Scheduled world time when the next storm starts; int.MaxValue when storms are disabled. |
| `stormDuration` | internal | int | 0 |  | Scheduled storm length in world time, picked with GameRandom for the next storm. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `WeatherManager/BiomeWeather::ServerTimeUpdate` | source | [`docs/gameplay/weather-environment.md`](../../../docs/gameplay/weather-environment.md) |
| `WeatherManager/BiomeWeather::SetWeather` | source | [`docs/gameplay/weather-environment.md`](../../../docs/gameplay/weather-environment.md) |
| `WeatherManager::SetStorm` | source | [`docs/gameplay/weather-environment.md`](../../../docs/gameplay/weather-environment.md) |

## Notes

- stormState values are only 0, 1 and 2; Scheduled is a scheduling phase without its own stormState value in the doc prose.
- SetStorm stamps stormWorldTime and stormDuration directly on every BiomeWeather for an admin instant storm, bypassing the Scheduled delay.
- Independent of storms, nextRandWorldTime rerolls ordinary weather through BiomeDefinition.WeatherRandomize.
