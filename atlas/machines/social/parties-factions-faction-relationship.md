# Faction standing and relationship tiers

Generated from [`data/social/parties-factions-faction-relationship.json`](../../data/social/parties-factions-faction-relationship.json). Do not edit.

[Atlas](../../README.md) / [social](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Social slice dispatcher](social-overview.md)

Each faction stores a continuous 0 to 1000 float standing toward every other faction, initialized to 400 Neutral. Relationship tiers are named thresholds on that value, and ModifyRelationship or SetAlly moves a cell up or down across Hate, Dislike, Neutral, Like, Love, and Leader.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/parties-factions-faction-relationship)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 6 | 9 | `Faction.Relationships` |

![Faction standing and relationship tiers](../../svg/social/parties-factions-faction-relationship.svg)

```mermaid
stateDiagram-v2
    state "Neutral" as s0
    state "Like" as s1
    state "Love" as s2
    state "Leader" as s3
    state "Dislike" as s4
    state "Hate" as s5
    [*] --> s0
    s5 --> s4: standing-rises
    s4 --> s0: crosses-400
    s0 --> s1: crosses-600
    s1 --> s2: crosses-800
    s2 --> s3: set-ally
    s2 --> s1: standing-falls
    s1 --> s0: drops-below-600
    s0 --> s4: drops-below-400
    s4 --> s5: drops-below-200
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Neutral |  | initial | Standing is between 400 and 600; the Faction constructor initializes every cell to 400 Neutral. |  |
| Like |  | normal | Standing is between 600 and 800, so the relationship tier is Like. |  |
| Love |  | normal | Standing is between 800 and 1001, so the relationship tier is Love. |  |
| Leader |  | normal | Standing is 1001 or above, the Leader tier threshold in GetRelationshipTier. |  |
| Dislike |  | normal | Standing is between 200 and 400, so the relationship tier is Dislike. |  |
| Hate |  | normal | Standing is below 200, so the relationship tier is Hate. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Hate | standing-rises |  | Dislike | ModifyRelationship adds a positive delta and clamps the cell to 0 through 1000, moving Hate up to Dislike. |  | `Faction.ModifyRelationship` | [`docs/social/parties-factions.md:309`](../../../docs/social/parties-factions.md#L309) |
| 1 | Dislike | crosses-400 |  | Neutral | The standing value crosses 400 into the Neutral tier. |  |  | [`docs/social/parties-factions.md:310`](../../../docs/social/parties-factions.md#L310) |
| 2 | Neutral | crosses-600 |  | Like | The standing value crosses 600 into the Like tier. |  |  | [`docs/social/parties-factions.md:311`](../../../docs/social/parties-factions.md#L311) |
| 3 | Like | crosses-800 |  | Love | The standing value crosses 800 into the Love tier. |  |  | [`docs/social/parties-factions.md:312`](../../../docs/social/parties-factions.md#L312) |
| 4 | Love | set-ally |  | Leader | SetAlly sets the cell to 1000; the diagram describes the value reaching 1001 for the Leader tier. |  | `Faction.SetAlly` | [`docs/social/parties-factions.md:313`](../../../docs/social/parties-factions.md#L313) |
| 5 | Love | standing-falls |  | Like | ModifyRelationship with a negative delta lowers the standing from Love back into Like. |  | `Faction.ModifyRelationship` | [`docs/social/parties-factions.md:314`](../../../docs/social/parties-factions.md#L314) |
| 6 | Like | drops-below-600 |  | Neutral | The standing value drops below 600 into the Neutral tier. |  |  | [`docs/social/parties-factions.md:315`](../../../docs/social/parties-factions.md#L315) |
| 7 | Neutral | drops-below-400 |  | Dislike | The standing value drops below 400 into the Dislike tier. |  |  | [`docs/social/parties-factions.md:316`](../../../docs/social/parties-factions.md#L316) |
| 8 | Dislike | drops-below-200 |  | Hate | The standing value drops below 200 into the Hate tier. |  |  | [`docs/social/parties-factions.md:317`](../../../docs/social/parties-factions.md#L317) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `crosses-600` | Standing rises across 600 | ModifyRelationship raises the cell value to 600 or above, entering the Like tier. |
| `crosses-800` | Standing rises across 800 | ModifyRelationship raises the cell value to 800 or above, entering the Love tier. |
| `set-ally` | SetAlly pins the cell to 1000 | SetAlly sets the relationship cell to 1000; the diagram describes value reaching 1001 for Leader. |
| `standing-falls` | ModifyRelationship with negative delta | A negative ModifyRelationship lowers a Love standing back below the Like threshold. |
| `drops-below-600` | Standing drops below 600 | The cell value falls under 600, dropping the relationship tier from Like to Neutral. |
| `drops-below-400` | Standing drops below 400 | The cell value falls under 400, dropping the relationship tier from Neutral to Dislike. |
| `drops-below-200` | Standing drops below 200 | The cell value falls under 200, dropping the relationship tier from Dislike to Hate. |
| `standing-rises` | ModifyRelationship with positive delta | A positive ModifyRelationship raises a Hate standing, clamped to 0 through 1000, toward Dislike. |
| `crosses-400` | Standing rises across 400 | The cell value reaches 400 or above from Dislike, entering the Neutral tier. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `FactionManager::GetRelationshipValue` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `FactionManager::GetRelationshipTier` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Faction::ModifyRelationship` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Faction::SetAlly` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `Faction::SetRelationship` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |
| `FactionManager::SetRelationship` | source | [`docs/social/parties-factions.md`](../../../docs/social/parties-factions.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The diagram transitions Love to Leader when SetAlly sets 1000 and the value reaches 1001, but ModifyRelationship clamps to 0 through 1000 and SetAlly pins 1000 while GetRelationshipTier assigns Leader at 1001 or above; the observed cutoffs look inconsistent.

## Notes

- GetRelationshipValue returns 400 Neutral when either entity is null, 800 Love when both share a factionId, and otherwise reads Faction[a.factionId].GetRelationship(b.factionId).
- Standing is a continuous float per faction pair; the states are tier buckets, not stored values, and Leader has no outgoing transition in the diagram.
