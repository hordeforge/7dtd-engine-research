# Game state day and blood moon cycle

Generated from [`data/admin/server-lifecycle-rounds.json`](../../data/admin/server-lifecycle-rounds.json). Do not edit.

[Atlas](../../README.md) / [admin](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Admin slice dispatcher](admin-overview.md)

The GameStateManager world clock alternates day and night, and on a blood moon day enters the blood moon day and night states before returning to day on the next dawn and round advance.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/server-lifecycle-rounds)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 4 | 5 |  |

![Game state day and blood moon cycle](../../svg/admin/server-lifecycle-rounds.svg)

```mermaid
stateDiagram-v2
    state "Day" as s0
    state "Night" as s1
    state "BloodMoonDay" as s2
    state "BloodMoonNight" as s3
    [*] --> s0
    s0 --> s1: dusk
    s1 --> s0: dawn
    s0 --> s2: blood-moon-day-reached
    s2 --> s3: blood-moon-dusk
    s3 --> s0: blood-moon-dawn
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Day |  | initial | Normal daytime state of the world clock outside a blood moon night. |  |
| Night |  | normal | Normal nighttime state entered when world time crosses dusk. |  |
| BloodMoonDay |  | normal | Daytime on the blood moon target day before the horde rises at dusk. |  |
| BloodMoonNight |  | normal | Blood moon night after dusk with the horde spawn active. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Day | dusk |  | Night | World time crosses dusk and the cycle enters normal night. |  |  | [`docs/admin/server-lifecycle.md:103`](../../../docs/admin/server-lifecycle.md#L103) |
| 1 | Night | dawn |  | Day | Dawn calls nextRound and the cycle returns to day. |  |  | [`docs/admin/server-lifecycle.md:104`](../../../docs/admin/server-lifecycle.md#L104) |
| 2 | Day | blood-moon-day-reached |  | BloodMoonDay | When the day matches the SetBloodMoonDay target, the cycle enters BloodMoonDay. |  |  | [`docs/admin/server-lifecycle.md:105`](../../../docs/admin/server-lifecycle.md#L105) |
| 3 | BloodMoonDay | blood-moon-dusk |  | BloodMoonNight | Dusk on BloodMoonDay starts the horde spawn and enters BloodMoonNight. |  |  | [`docs/admin/server-lifecycle.md:106`](../../../docs/admin/server-lifecycle.md#L106) |
| 4 | BloodMoonNight | blood-moon-dawn |  | Day | Dawn calls nextRound, schedules the next blood moon and returns to day. |  |  | [`docs/admin/server-lifecycle.md:107`](../../../docs/admin/server-lifecycle.md#L107) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `dusk` | World time crosses dusk | The world clock crosses the dusk boundary, moving a normal day into night. |
| `dawn` | Dawn and next round | Dawn arrives and nextRound advances the round index, returning night to day. |
| `blood-moon-day-reached` | Day equals SetBloodMoonDay target | The current day matches the blood moon target day set by SetBloodMoonDay. |
| `blood-moon-dusk` | Dusk with horde spawn | Dusk on a blood moon day starts the blood moon night and horde spawning. |
| `blood-moon-dawn` | Dawn after blood moon | Dawn ends the blood moon night, advances the round and schedules the next blood moon. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameStateManager::OnUpdateTick` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `GameStateManager::nextRound` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |
| `GameStateManager::InitGame` | source | [`docs/admin/server-lifecycle.md`](../../../docs/admin/server-lifecycle.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Game modes are a thin registry that configures GamePrefs; they do not drive per-tick logic themselves.

## Notes

- GameStateManager.OnUpdateTick is server only and also advances time limit, day limit and frag limit round conditions.
