# Death and kill flow

Generated from [`data/gameplay/combat-damage-death.json`](../../data/gameplay/combat-damage-death.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

When health reaches zero the entity dies, runs OnEntityDeath to award kill XP, remove death buffs and drop loot, then goes to despawn for zombies and animals or respawn for players.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/combat-damage-death)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 9 | 10 |  |

![Death and kill flow](../../svg/gameplay/combat-damage-death.svg)

```mermaid
stateDiagram-v2
    state "Alive" as s0
    state "Dying" as s1
    state "OnEntityDeath" as s2
    state "Award kill" as s3
    state "Remove death buffs" as s4
    state "Drop loot" as s5
    state "Gone" as s6
    state "Despawn" as s7
    state "Respawn" as s8
    [*] --> s0
    s0 --> s1: health-depleted
    s1 --> s2: entity-death
    s2 --> s3: award-kill-xp
    s2 --> s4: remove-death-buffs
    s2 --> s5: drop-loot
    s3 --> s6
    s4 --> s6
    s5 --> s6
    s6 --> s7: zombie-or-animal
    s6 --> s8: player-entity
    s7 --> [*]
    s8 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Alive |  | initial | Entity has positive health and has not entered the death path. |  |
| Dying |  | normal | Health reached zero through DamageEntity and death processing is starting. |  |
| OnEntityDeath |  | normal | OnEntityDeath runs SetDead and fans out death side effects in order. |  |
| Award kill |  | normal | Kill XP and party share are granted to the attacker through server methods. |  |
| Remove death buffs |  | normal | Death buffs are removed from the victim through EntityBuffs.RemoveDeathBuffs. |  |
| Drop loot |  | normal | Corpse inventory and bag loot are dropped through dropItemOnDeath and DropBagServer. |  |
| Gone |  | normal | Death side effects completed and the entity is dead in the world. |  |
| Despawn |  | final | Zombie or animal corpse is removed from the world after death. |  |
| Respawn |  | final | Player death enters the respawn path owned by server lifecycle. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Alive | health-depleted |  | Dying | DamageEntity lowers health to zero or below and the entity starts dying. |  |  | [`docs/gameplay/combat-damage.md:474`](../../../docs/gameplay/combat-damage.md#L474) |
| 1 | Dying | entity-death |  | OnEntityDeath | EntityAlive.OnEntityDeath or SetDead handles the death transition. |  |  | [`docs/gameplay/combat-damage.md:475`](../../../docs/gameplay/combat-damage.md#L475) |
| 2 | OnEntityDeath | award-kill-xp |  | Award kill | Attacker gains kill XP through the centralized AwardKillXPServer flow. |  |  | [`docs/gameplay/combat-damage.md:476`](../../../docs/gameplay/combat-damage.md#L476) |
| 3 | OnEntityDeath | remove-death-buffs |  | Remove death buffs | EntityBuffs.RemoveDeathBuffs clears buffs not marked to persist through death. |  |  | [`docs/gameplay/combat-damage.md:477`](../../../docs/gameplay/combat-damage.md#L477) |
| 4 | OnEntityDeath | drop-loot |  | Drop loot | Corpse and bag loot drops are produced by the death drop path. |  |  | [`docs/gameplay/combat-damage.md:478`](../../../docs/gameplay/combat-damage.md#L478) |
| 5 | Award kill | automatic |  | Gone | Kill award branch completes and the entity reaches the gone state. |  |  | [`docs/gameplay/combat-damage.md:479`](../../../docs/gameplay/combat-damage.md#L479) |
| 6 | Remove death buffs | automatic |  | Gone | Death buff cleanup branch completes and the entity reaches the gone state. |  |  | [`docs/gameplay/combat-damage.md:480`](../../../docs/gameplay/combat-damage.md#L480) |
| 7 | Drop loot | automatic |  | Gone | Loot drop branch completes and the entity reaches the gone state. |  |  | [`docs/gameplay/combat-damage.md:481`](../../../docs/gameplay/combat-damage.md#L481) |
| 8 | Gone | zombie-or-animal |  | Despawn | A zombie or animal is removed from the world after the death flow. |  |  | [`docs/gameplay/combat-damage.md:482`](../../../docs/gameplay/combat-damage.md#L482) |
| 9 | Gone | player-entity |  | Respawn | A player death enters the respawn flow owned by server lifecycle. |  |  | [`docs/gameplay/combat-damage.md:483`](../../../docs/gameplay/combat-damage.md#L483) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `health-depleted` | Health reaches zero | DamageEntity reduced health to zero and the entity enters dying. |
| `entity-death` | EntityAlive dies | EntityAlive.OnEntityDeath or SetDead runs the death handling. |
| `award-kill-xp` | Award kill | OnEntityDeath awards the kill through AwardKillXPServer and PartyShareKillServer. |
| `remove-death-buffs` | Remove death buffs | OnEntityDeath calls EntityBuffs.RemoveDeathBuffs to clear buffs not persisting through death. |
| `drop-loot` | Drop loot | OnEntityDeath runs dropItemOnDeath for corpse inventory and loot bag creation. |
| `zombie-or-animal` | Zombie or animal | The victim is a zombie or animal and is removed from the world as a despawn. |
| `player-entity` | Player entity | The victim is a player and enters the player respawn flow. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityAlive::OnEntityDeath` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `EntityAlive::AwardKillXPServer` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `EntityAlive::PartyShareKillServer` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `EntityAlive::Kill` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `EntityAlive::dropItemOnDeath` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `EntityAlive::OnDeathUpdate` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `EntityBuffs::RemoveDeathBuffs` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `Entity::DropBagServer` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- OnEntityDeath ordering in the prose runs AwardKill before ModEvents.SEntityKilled and dropItemOnDeath, while the state diagram draws AwardKill, DeathBuffs, and DropLoot as separate sibling exits.

## Notes

- AwardKillXPServer returns early when the damage source is null or buff-sourced; PartyShareKillServer skips trap kills and non-unit KillXPScale.
- The diagram models the three OnEntityDeath branches as parallel exits, but the prose gives OnEntityDeath a sequential order.
