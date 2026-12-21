# Stealth and detection

Generated from [`data/entities/stealth-smell-stealth-detection.json`](../../data/entities/stealth-smell-stealth-detection.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

PlayerStealth.TickServer turns light level and decaying noise events into a stealth value, moving the player from Hidden through Noticeable and Detected to Alert as sleeper and zombie sensing reacts.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/stealth-smell-stealth-detection)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 4 | 7 | `_lightlevel, _noiselevel, and isAlert` |

![Stealth and detection](../../svg/entities/stealth-smell-stealth-detection.svg)

```mermaid
stateDiagram-v2
    state "Hidden" as s0
    state "Noticeable" as s1
    state "Detected" as s2
    state "Alert" as s3
    [*] --> s0
    s0 --> s0: tick-quiet
    s0 --> s1: lit-or-noisy
    s1 --> s2: sleeper-detect
    s1 --> s0: shadow-quiet
    s2 --> s3: alert-hunt
    s3 --> s1: los-broken-quiet
    s3 --> s2: still-sensed
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Hidden |  | initial | Low light and decaying noise keep the player undetected. |  |
| Noticeable |  | normal | High light or a noise event raises the player's detectability. |  |
| Detected |  | normal | CanSleeperAttackDetect succeeds and sleeper or zombie sensing reacts. |  |
| Alert |  | normal | isAlert drives the AI to hunt and the HUD bar color turns red. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Hidden | tick-quiet |  | Hidden | TickServer runs with low light and NoiseCleanup decays noise while the player stays Hidden. |  |  | [`docs/entities/stealth-smell.md:53`](../../../docs/entities/stealth-smell.md#L53) |
| 1 | Hidden | lit-or-noisy |  | Noticeable | High _lightlevel from a lit area or light source, or a NotifyNoise event, makes the player Noticeable. |  |  | [`docs/entities/stealth-smell.md:54`](../../../docs/entities/stealth-smell.md#L54) |
| 2 | Noticeable | sleeper-detect |  | Detected | CanSleeperAttackDetect returns true, so a sleeper wakes or zombie senses trigger detection. |  |  | [`docs/entities/stealth-smell.md:55`](../../../docs/entities/stealth-smell.md#L55) |
| 3 | Noticeable | shadow-quiet |  | Hidden | Moving to shadow with decaying noise returns the player from Noticeable to Hidden. |  |  | [`docs/entities/stealth-smell.md:56`](../../../docs/entities/stealth-smell.md#L56) |
| 4 | Detected | alert-hunt |  | Alert | isAlert rises, the AI hunts, and SetBarColor turns red. |  |  | [`docs/entities/stealth-smell.md:57`](../../../docs/entities/stealth-smell.md#L57) |
| 5 | Alert | los-broken-quiet |  | Noticeable | Breaking line of sight and quieting down returns Alert to Noticeable. |  |  | [`docs/entities/stealth-smell.md:58`](../../../docs/entities/stealth-smell.md#L58) |
| 6 | Alert | still-sensed |  | Detected | The player stays sensed and Alert returns to Detected. |  |  | [`docs/entities/stealth-smell.md:59`](../../../docs/entities/stealth-smell.md#L59) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `tick-quiet` | TickServer low light and noise decays | TickServer sees low light and NoiseCleanup decays noise, keeping the player Hidden. |
| `lit-or-noisy` | High light or NotifyNoise event | High _lightlevel from a lit area or light source, or a NotifyNoise event, raises detectability. |
| `sleeper-detect` | CanSleeperAttackDetect true | CanSleeperAttackDetect returns true and the sleeper wakes or zombie senses trigger. |
| `shadow-quiet` | Move to shadow and noise decays | The player moves to shadow and noise decays, returning Noticeable to Hidden. |
| `alert-hunt` | isAlert hunts | isAlert becomes true, the AI hunts, and SetBarColor turns the bar red. |
| `los-broken-quiet` | Break line of sight and quiet down | Line of sight breaks and the player quiets down, moving Alert back to Noticeable. |
| `still-sensed` | Still sensed | The player remains sensed and Alert returns to Detected. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `PlayerStealth::TickServer` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::CanSleeperAttackDetect` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::NotifyNoise` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::NoiseCleanup` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::SetBarColor` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- NoiseCleanup removes an event once its tick count reaches 1, and CalcVolume weights events geometrically by 0.6^i so the loudest live event dominates.

## Notes

- Sleeper wake and zombie sensing consume this stealth value through entity-ai.md; the HUD meter and bar color are client side.
