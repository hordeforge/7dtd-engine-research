# Damage response application flow

Generated from [`data/gameplay/combat-damage-application.json`](../../data/gameplay/combat-damage-application.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

An incoming damage hit is rejected for dead or invulnerable targets, otherwise resolves the body part and equipment slot, applies armor and buff modifiers, subtracts health, and runs ProcessDamageResponse to decide survive or death.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/combat-damage-application)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| sequence | 2 (Feature) | 11 | 11 |  |

![Damage response application flow](../../svg/gameplay/combat-damage-application.svg)

```mermaid
stateDiagram-v2
    state "Incoming damage" as s0
    state "Ignored" as s1
    state "Resolved" as s2
    state "Armor mitigation" as s3
    state "No armor" as s4
    state "Damage modifiers" as s5
    state "Apply health loss" as s6
    state "Process damage response" as s7
    state "Survives" as s8
    state "Dies" as s9
    state "Death" as s10
    [*] --> s0
    s0 --> s1: dead-or-invulnerable
    s0 --> s2: resolve-hit
    s2 --> s3: affected-by-armor
    s2 --> s4: not-affected-by-armor
    s3 --> s5
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s8: health-positive
    s7 --> s9: health-zero-or-below
    s9 --> s10
    s1 --> [*]
    s8 --> [*]
    s10 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Incoming damage |  | initial | A damage request arrives at the server entity from an attack or external package. |  |
| Ignored |  | final | The entity is already dead or invulnerable, so the damage returns without changes. |  |
| Resolved |  | normal | DamageSource resolved the body part and equipment slot for this hit. |  |
| Armor mitigation |  | normal | AffectedByArmor is true; armor mitigates damage and receives ArmorDamage on its slot. |  |
| No armor |  | normal | The damage is not affected by armor and proceeds straight to modifiers. |  |
| Damage modifiers |  | normal | Buff and passive-effect damage modifiers are evaluated for the hit. |  |
| Apply health loss |  | normal | damageEntityLocal builds the damage response and health is subtracted in the response. |  |
| Process damage response |  | normal | ProcessDamageResponse applies pain, crit, dismember, and stun outcomes. |  |
| Survives |  | final | Health after the response is above zero and the entity remains alive. |  |
| Dies |  | normal | Health after the response is zero or below and the entity is routed to death. |  |
| Death |  | final | The death path takes over and transitions to the separate death and kill machine. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Incoming damage | dead-or-invulnerable |  | Ignored | Entity already dead or invulnerable returns early without applying damage. |  |  | [`docs/gameplay/combat-damage.md:315`](../../../docs/gameplay/combat-damage.md#L315) |
| 1 | Incoming damage | resolve-hit |  | Resolved | DamageSource resolves the target body part and equipment slot for the hit. |  |  | [`docs/gameplay/combat-damage.md:316`](../../../docs/gameplay/combat-damage.md#L316) |
| 2 | Resolved | affected-by-armor |  | Armor mitigation | AffectedByArmor path mitigates damage and applies ArmorDamage to the slot. |  |  | [`docs/gameplay/combat-damage.md:317`](../../../docs/gameplay/combat-damage.md#L317) |
| 3 | Resolved | not-affected-by-armor |  | No armor | Hit is not affected by armor and skips mitigation. |  |  | [`docs/gameplay/combat-damage.md:318`](../../../docs/gameplay/combat-damage.md#L318) |
| 4 | Armor mitigation | automatic |  | Damage modifiers | Armor mitigation completes and buff and passive damage modifiers run next. |  |  | [`docs/gameplay/combat-damage.md:319`](../../../docs/gameplay/combat-damage.md#L319) |
| 5 | No armor | automatic |  | Damage modifiers | Without armor the hit proceeds directly to damage modifiers. |  |  | [`docs/gameplay/combat-damage.md:320`](../../../docs/gameplay/combat-damage.md#L320) |
| 6 | Damage modifiers | automatic |  | Apply health loss | damageEntityLocal builds the damage response and health is subtracted. |  |  | [`docs/gameplay/combat-damage.md:321`](../../../docs/gameplay/combat-damage.md#L321) |
| 7 | Apply health loss | automatic |  | Process damage response | ProcessDamageResponse applies pain, crit, dismember, and stun results. |  |  | [`docs/gameplay/combat-damage.md:322`](../../../docs/gameplay/combat-damage.md#L322) |
| 8 | Process damage response | health-positive |  | Survives | Health remains above zero so the entity survives the hit. |  |  | [`docs/gameplay/combat-damage.md:323`](../../../docs/gameplay/combat-damage.md#L323) |
| 9 | Process damage response | health-zero-or-below |  | Dies | Health is zero or below, routing the entity into death processing. |  |  | [`docs/gameplay/combat-damage.md:324`](../../../docs/gameplay/combat-damage.md#L324) |
| 10 | Dies | automatic |  | Death | The dying entity proceeds into the death state handled by the kill machine. |  |  | [`docs/gameplay/combat-damage.md:326`](../../../docs/gameplay/combat-damage.md#L326) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `dead-or-invulnerable` | Target dead or invulnerable | Incoming damage hits an entity that is already dead or invulnerable and returns immediately. |
| `resolve-hit` | Resolve damage source | DamageSource resolves the target body part and equipment slot for the hit. |
| `affected-by-armor` | Affected by armor | Armor mitigates the hit and ArmorDamage is applied to the resolved equipment slot. |
| `not-affected-by-armor` | Not affected by armor | The hit bypasses the armor mitigation branch. |
| `health-positive` | Health above zero | After the damage response the entity still has health above zero and survives. |
| `health-zero-or-below` | Health zero or below | After the damage response health is zero or lower and the entity enters death. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityAlive::DamageEntity` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `EntityAlive::ProcessDamageResponse` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |
| `EntityAlive::ProcessDamageResponseLocal` | source | [`docs/gameplay/combat-damage.md`](../../../docs/gameplay/combat-damage.md) |

## Notes

- The death state is a handoff to combat-damage-death; this machine ends after health and response resolution.
- Armor wear splits ArmorDamage across equipment pieces, and armor can be skipped through AffectedByArmor.
