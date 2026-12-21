# Smell and attraction

Generated from [`data/entities/stealth-smell-smell-attraction.json`](../../data/entities/stealth-smell-smell-attraction.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

PlayerStealth.SmellTickServer grows a smell radius from carried items, bleeding, eating, and wetness, eases it toward a target, attracts nearby zombies, and fades the scent away when dropped or sheltered.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/stealth-smell-smell-attraction)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 5 | 6 | `smellRadius and smellRadiusTarget` |

![Smell and attraction](../../svg/entities/stealth-smell-smell-attraction.svg)

```mermaid
stateDiagram-v2
    state "Odorless" as s0
    state "Building" as s1
    state "Smelly" as s2
    state "Attracting" as s3
    state "Fading" as s4
    [*] --> s0
    s0 --> s1: scent-source
    s1 --> s2: radius-grows
    s2 --> s3: zombies-drawn
    s2 --> s4: scent-removed
    s4 --> s0
    s3 --> s4: source-removed
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Odorless |  | initial | No smell radius is active around the player. |  |
| Building |  | normal | Smell sources set a target radius and the scent begins to grow. |  |
| Smelly |  | normal | The smell radius has grown and the player emits a noticeable scent. |  |
| Attracting |  | normal | AttractTickServer pulls zombies inside the smell radius toward the player. |  |
| Fading |  | normal | SmellClear or a removed source causes the smell radius to fade. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Odorless | scent-source |  | Building | Carried items, bleeding, eating, or wetness triggers SetSmellRadiusTarget and smell begins building. |  |  | [`docs/entities/stealth-smell.md:146`](../../../docs/entities/stealth-smell.md#L146) |
| 1 | Building | radius-grows |  | Smelly | The radius grows toward its target through the SmellCountToRadius curve. |  |  | [`docs/entities/stealth-smell.md:147`](../../../docs/entities/stealth-smell.md#L147) |
| 2 | Smelly | zombies-drawn |  | Attracting | AttractTickServer draws zombies inside the radius toward the player using SmellApplyMode. |  |  | [`docs/entities/stealth-smell.md:148`](../../../docs/entities/stealth-smell.md#L148) |
| 3 | Smelly | scent-removed |  | Fading | Dropping smelly items, stopping eating, or being sheltered calls SmellClear and starts fading. |  |  | [`docs/entities/stealth-smell.md:149`](../../../docs/entities/stealth-smell.md#L149) |
| 4 | Fading | automatic |  | Odorless | The smell radius finishes fading and the player is Odorless again. |  |  | [`docs/entities/stealth-smell.md:150`](../../../docs/entities/stealth-smell.md#L150) |
| 5 | Attracting | source-removed |  | Fading | The scent source is removed while zombies are being attracted, so the scent fades. |  |  | [`docs/entities/stealth-smell.md:151`](../../../docs/entities/stealth-smell.md#L151) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `scent-source` | Items, bleeding, eating, or wetness | SmellCountItems, bleeding, eating, or wetness sets a smell radius target through SetSmellRadiusTarget. |
| `radius-grows` | Radius grows toward target | The smell radius eases toward the target using SmellCountToRadius. |
| `zombies-drawn` | AttractTickServer draws zombies | AttractTickServer draws nearby zombies inside the radius in through SmellApplyMode. |
| `scent-removed` | Drop items, stop eating, or sheltered | Dropping smelly items, stopping eating, or becoming sheltered calls SmellClear. |
| `source-removed` | Scent source removed | The scent source is removed while zombies are being attracted. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `PlayerStealth::SmellTickServer` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::SmellCountItems` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::SmellUpdateItemsAndBlood` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::SetSmellRadiusTarget` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::AttractTickServer` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::SmellApplyMode` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |
| `PlayerStealth::SmellClear` | source | [`docs/entities/stealth-smell.md`](../../../docs/entities/stealth-smell.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- SmellCountToRadius treats the first 5 smell as free and then maps linearly from 10 m to 100 m, and shelter scales the radius target to 20 percent.

## Notes

- SetSmellRadiusTarget sets the goal radius while the actual radius eases toward it, so stashing raw meat or getting indoors shrinks scent over time.
