# Combat and damage application (dedicated V3.5.0)

**Owns:** the server-authoritative damage pipeline: `DamageSource` (the damage
descriptor), `EntityAlive.DamageEntity` (armor mitigation, modifiers, health,
crit/dismember), and the death/kill path. This consolidates the damage threads
that touch items, blocks, stats, buffs, and progression.
**Not:** the wire package body layout ([protocol-packages.md](../network/protocol-packages.md)
section 6.11 / [protocol.md](../network/protocol.md) section 6.5, `NetPackageDamageEntity`
write IL=144 (V3.2.0; V3.1.0 was 176)); item attack authoring ([items.md](../gameplay/items.md)); block
damage ([blocks.md](../world/blocks.md)); the ragdoll/hit VFX (client).
**Evidence:** `DamageSource`, `EntityAlive.DamageEntity` /
`ProcessDamageResponse` IL (dump locally with `tools/src/DumpMethod`, git-ignored).
**Hub:** [`INDEX.md`](../INDEX.md). **Method:** [`re-methodology.md`](../meta/re-methodology.md).
**Build:** V3.5.0 b16. The damage pipeline bodies the b18 diff did not touch keep
their b10 widths; the equipment-slot attribution below was re-read.

All damage is resolved on the authoritative server entity, so this is a core
dedicated codepath shared by melee, ranged, traps, explosions, and environment.

---

## 1. The damage descriptor (`DamageSource`)

A hit is described by a `DamageSource`: `EnumDamageSource` (only two members:
`External=0`, `Internal=1`), `EnumDamageTypes` (bashing, suffocation, ...; value 16 =
Suffocation, see [protocol.md](../network/protocol.md) §6.5), direction, the attacker entity
id, and the hit transform. It resolves **where** a hit lands:
`GetEntityDamageBodyPart` / `GetEntityDamageBodyPartAndEquipmentSlot` map the hit
transform to an `EnumBodyPartHit` + `EquipmentSlots`, and `AffectedByArmor` decides
whether armor mitigates it.

Sources that build a `DamageSource`: melee/ranged item actions
([items.md](../gameplay/items.md)), powered traps and turrets
([tile-entities-power.md](../gameplay/tile-entities-power.md),
[vehicles-drones-turrets.md](../gameplay/vehicles-drones-turrets.md)), explosions, environment
(fall, suffocation, temperature), and MinEvent damage actions
([minevents.md](../content/minevents.md)).

### Falling impact

**Verified in the V3.5.0 b16 PC client**, Steam build `27246757`.
The client `Assembly-CSharp.dll` is 12,038,144 bytes, SHA-256
`fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f`.
The offsets here come from that assembly's [method dumps](../meta/re-methodology.md#2-dump-a-method)
and enum values from `EnumList`. This trace covers the player's
`buffPlayerFallingDamage` action. Vehicle and NPC impacts, other builds and
the dedicated binary are outside this verification.

**The action truncates the impact value.** After the earlier speed adjustments,
the client `Data/Config/buffs.xml:4575-4579` subtracts 0.189, multiplies by
300 and requires `.impactSpeed >= 1`, alongside the
[buff exclusions](buffs.md#13-v350-buff-data-rows-euthanizer-fall-damage-sprain-guards).
`MinEventActionDamage.ParseXmlAttribute` at `IL_0015..0047` recognizes the
`@` prefix on `amount` and keeps the variable name without it.
`MinEventActionDamage.Execute` at `IL_001E..003F` reads the target's
`EntityBuffs.GetCustomVar` as `System.Single` and applies `conv.i4` at `IL_0036`.
This truncates toward zero for finite in-range amounts. The positive gate
makes that the floor. At `IL_0077..0085` it calls `DamageEntity` with that
integer, critical false and impulse scale 1, then discards the return value.
The conversion leaves the CVar itself unchanged.

**Armor depends on source.** In this buff, `buffs.xml:4447-4448` sets
`damage_type` to `Falling` (15) and supplies no `damage_source`.
`BuffsFromXml.ParseBuff` initializes the source to `Internal` (1) at
`IL_029C..029E`. A nonempty `damage_source` can replace it at
`IL_0365..0386`. The separate `damage_type` branch writes only the type
at `IL_0390..03B1`. `MinEventActionDamage.Execute` reads both at
`IL_0040..0060` and the two-argument `DamageSource` constructor stores them
at `IL_002C` and `IL_0033`.

`DamageSource.AffectedByArmor` at `IL_0000..0009` tests only whether the
source equals `External` (0). This internal hit takes the branch at
`EntityAlive.damageEntityLocal` `IL_0294..0299` past `Equipment.CalcDamage`
to `IL_02D5`. It bypasses physical and elemental armor, including their
`Utils.FastRoundToInt` calls. That helper widens to double and calls
`System.Math.Round(Double)` (nearest, ties to even) at `IL_0001..0007`.
The response's armor damage stays zero, skipping armor wear at
`EntityAlive.ProcessDamageResponseLocal` `IL_00DE..00F0`. Equipment can
still affect the earlier buff calculation. The impact bracing and boot
checks subtract from `.impactSpeed` in `buffs.xml:4478-4499`.

**General resistance still applies.** `EntityPlayer.DamageEntity` at
`IL_0000..0022` requires `IsPlayerDamageEnabled` (21) and positive
`IncomingDamageModifier`. It passes the strength through unchanged.
Before the armor test, `EntityAlive.DamageEntity` uses the victim's
`GeneralDamageResist` (passive 40) and its per-entity fractional carry.
For example, `perkPainTolerance` in client `progression.xml:2228` supplies
0.05 to 0.25 at ranks 1 to 5. These are fractions.

| Client offsets | Operation, with integer action strength S |
|---|---|
| `IL_0150..017B` | Read passive 40 with base 0 and empty tags. Set R to the lesser of that value and 1. |
| `IL_017C..0187` | Compute F = S × R + `accumulatedDamageResisted` in single precision. |
| `IL_0189..0192` | Set the integer resisted amount N to `min(S, trunc(F))`. |
| `IL_0194..01AC` | Save F − N as the new carry and pass S − N to `damageEntityLocal`. |

For two impacts of 7.75 with R = 0.25 and zero initial carry, each action
submits 7. The first resists 1 and carries 0.75. The second resists 2 and
carries 0.5. The resulting strengths are 6 and 5. This is an arithmetic
example. Actual local health loss also depends on the ordinary damage
gates. In `EntityAlive.ProcessDamageResponseLocal`, players take the
response strength at `IL_02F1..02FF`, bypassing enemy headshot rules.
The `NegateDamageSelf` and `NegateDamageOther` checks at `IL_01AE..022A`
can zero the loss at `IL_0771..077A`. The local, non-god-mode path
subtracts the resulting integer from health at `IL_07A2..07B9`.

---

## 2. Damage application (state machine)

`EntityAlive.DamageEntity(damageSource, strength, criticalHit, impulseScale)`
(**IL=236**) is the server apply. Ordered gates from live IL:

1. If damageType **26**: zombie `AvatarZombieController.CleanupDismemberedLimbs`.
2. **Consecutive-damage ignore:** if `IsIgnoreConsecutiveDamages` and source is
   **not** `Internal` (1): if `damageSourceTimeouts[source]` exists and
   `GameTimer.ticks - last < **30**` return **-1**; else stamp ticks.
3. Resolve attacker; **FriendlyFireCheck** false → **-1**.
   `EntityPlayer.FriendlyFireCheck(other)` (IL=77): self -> true; `GameStats[23]`
   0 -> false, 1 -> `other.IsAlly(self) || (party != null && party.MemberList
   .Contains(other))`, 2 -> the inverse (only non-allies pass, PvP).
   `GetBreadcrumbPos(distance)` (IL=27) samples the 32-entry breadcrumb ring
   `breadcrumbs[(breadcrumbIndex + (d >= 31 ? 1 : -d)) & 31]` with
   `d = (int)(distance + 0.5)`; `GetFallingSavePosition()` (IL=161) returns the
   `lastVehiclePositionOnDismount` within the teleport threshold, else finds the
   nearest non-empty chunk in `ChunkObserver.chunksAround` (fallthrough-world
   recovery, `[FELLTHROUGHWORLD]` logs) and snaps x/z to it with
   `y = GetTerrainHeight + 0.5`.
4. If damage type is **not** 6 and attacker shares `entityFlags & 2` with victim
   → **-1** (same-faction-ish block).
5. God mode → **-1**. (Dead still continues for some bonus paths.)
6. If not dead and attacker present: passive **161** on attacking item may set
   `DamageMultiplier` + `BonusDamageType = 1` when value &gt; 0.
7. Resistance: `min(1, passive **40**)` scales strength into
   `accumulatedDamageResisted` fractional bank; integer resisted subtracted from
   strength this hit.
8. Core apply: `damageEntityLocal(...)` builds `DamageResponse`.
9. Package `NetPackageDamageEntity`; remote world `SendToServer`; else fan-out
   to tracked (type-6 path uses different exclude id residual).

### 2.1 `damageEntityLocal` (IL=484) builds `DamageResponse`

Live IL order (V3.2.0 b9):

1. Init `DamageResponse`: Source, Strength, Critical, HitDirection default 5,
   MovementState, Random float, ImpulseScale; body part + ArmorSlot +
   ArmorSlotGroup from `DamageSource` (plus the `DamageSource.
   IgnorePartyShare` flag, which rides the wire as the
   `NetPackageDamageEntity` `bIgnorePartyShare` field,
   [protocol-packages.md](../network/protocol-packages.md) §6.11).
2. If source has direction: set HitDirection via
   `Utils.Get4HitDirectionAsInt(dir, look)`.
3. If `AffectedByArmor`: `Equipment.CalcDamage` fills Strength and ArmorDamage.

   **`Equipment.CalcDamage` (IL=83):** start `armorDamageTaken = entityDamage`.
   Physical tags (`physicalDamageTypes`): armorRating =
   `GetTotalPhysicalArmorRating/100`; armor damage =
   `max(1 if rating>0 else 0, round(entityDmg * rating))`; entity damage
   reduced by that. Non-physical: entity damage scaled by
   `1 - passive **43**/100` (min 0); armor damage = max(0, original - new).

   **`GetTotalPhysicalArmorRating` composition (decompiled source, V3.3.0):**
   `tags = coreDamageResist | attackingItem.ItemTags`, then
   `rating = GetValue(PhysicalDamageResist = 41, null, 0, wearer, tags,
   calcEquipment, calcHoldingItem, calcProgression, calcBuffs,
   calcChallenges, useMods, durability)` and
   `return GetValue(TargetArmor = 163, attackingItem, rating, attacker)`.
   So `TargetArmor` is a **weapon-side rebase of the target's rating**, read
   with the attacker as the holder, and it is one of the two stats
   `ItemValue.IsStatLowerBetter` names (`StaminaLoss`, `TargetArmor`); a
   `perc_add -.3` row on a spear therefore leaves 70 percent of the target's
   rating. Grade: verified, decompiled member of the shipped assembly
   (ILSpy 10.1.1.8388).

4. `GetDamageFraction(_damage)` (IL=6) = `_damage / GetMaxHealth()`; Fatal when
   Strength >= Health.
5. Head-part (`HitBodyPart & 2`) and damage-fraction thresholds feed
   dismember chance (source-dependent 0.2 / max(0.5,0.3) / 0.12 / max(0.5,0.5)
   bands in IL).
6. If `canDisintegrate` and fraction high enough: `Disintegrate()` (IL=7):
   `timeStayAfterDeath = 0`, `isDisintegrated = true`.
7. `CheckDismember(ref dr, chance)` (IL=125):
   - Leg hits while alive + (stunned or `sleepingOrWakingUp`): early return.
     **Note:** stock `get_sleepingOrWakingUp` (IL=3) returns only `IsSleeping`
     (name overclaims; no separate wake-state field).
   - `chance = GetDismemberChance(dr, damagePer)` (IL=128):
     primary hit → class mult head/arms/legs; passive **143** scales mult;
     if source `DismemberChance ≥ 100` use 100 else
     `sourceChance * damagePer * mult`; local player debug can force 1.
   - if chance > 0 and rand ≤ chance: set `Dismember`; leg also
     `TurnIntoCrawler`.
   - **The source chance (decompiled source, V3.3.0):**
     `ItemAction.GetDismemberChance(data, hitInfo)` reads
     `GetValue(DismemberChance, holdingItemItemValue, 0, holder,
     actionTags | item tags)`, where `actionTags` gains `head` when the hit
     tag is `E_BP_Head`, `arm` when the tag contains `arm`, and `leg` when it
     contains `leg` (case-insensitive). A row's `tags="head,arm,leg"`
     therefore gates it per hit part, and a `tags="perkX"` row folds only when
     the attacker's progression supplies that perk. Grade: verified, decompiled
     member of the shipped assembly (ILSpy 10.1.1.8388).
   - Else if leg: if `LegCrawlerThreshold > 0` and damage fraction ≥ threshold
     set `TurnIntoCrawler`. If not already crawler path and
     `LegCrippleScale > 0`: `p = fraction * LegCrippleScale`; if p ≥ 0.05 and
     corresponding leg flag not set (4096 left / 8192 right), rand < p sets
     `CrippleLegs`.
   - **The roll's units and the cripple gate (IL-verified 2026-11-28).**
     `CheckDismember` compares `GameRandom.RandomFloat()` with the chance and
     dismembers on `rand <= chance` (`IL_0040`-`IL_004C`), and `RandomFloat()`
     is 0..1, so the chance is a fraction: an item row states `.05` or `1`,
     not 5 or 100, and the `sourceChance >= 100` branch (`IL_009F`-`IL_00B3`)
     is a fixed certain value rather than a unit conversion. The crippling roll
     is skipped when `BodyDamage.ShouldBeCrawler` is already set **or** this
     hit's `DamageResponse.TurnIntoCrawler` is set (`IL_00A0`-`IL_00B6`), so a
     body that lost a leg on an earlier hit is not crippled again.

**`GetTotalPhysicalArmorRating` (IL=47):** tags = `coreDamageResist` OR
attacking item tags; passive **41** on wearer then passive **163** on attacker
item (armor penetration residual) returns rating percent.

**`ExecuteDismember(restoreState)` (IL=49):** require emodel+avatar. If
crippled leg hit while alive and walkType not 5 and &lt; 20: `SetWalkType(5)`.
`AvatarController.DismemberLimb(bodyDamage, restoreState)`; if
`ShouldBeCrawler` call `SetupCrawler`.

**`DismembermentManager` resolution leaves (all IL-verified):**
`GetBodyPartHit(flag)` (IL=47) maps the body-damage flag bits to
`EnumBodyPartHit` (1 -> 2 head, 2 -> 4, 4 -> 64, 8 -> 8, 16 -> 128, 32 ->
16, 64 -> 256, 128 -> 32, 256 -> 512), with a name-based overload (IL=56)
matching the `L_*Gore` transform names (head / left / right upper / lower
arm and leg entries).
`GetDamageTag(damageType, lastHitRanged)` (IL=21) resolves `blade` / `blunt`

**Dismemberment tuning constants (IL):** `cDefaultDetachLimbLifeTime` = **10** s,
`cDefaultDetachLimbMax` = **25**, `cDefaultDetachLimbCleanupCount` = **5**,
`cMaxLimbsFromExplosiveDeath` = **3**, `MaxForce` = **1.5** (detach force
threshold).
(null for other types); `IsDefaultGib(matName)` (IL=22) is membership in
`DefaultBundleGibs`.
`DismemberPart(flag, damageType, entity, isBiped, useLegacy)` (IL=8) runs
`dismemberPart` (IL=259): it reads the entity class's `DynamicProperties`
for the part's `propertyKey` (`Values` + `Data`, `;`-split pairs), chases
`linked` targets, picks a part via `readRandomPart` (falling back to the
`blade` variant when a `blunt`-keyed part is missing), copies every
`DismemberedPartData` field (prefab path, scale / rot, targetBone,
particles, detachable / mask / scale-out flags, solver target, child /
insert / mask-scale objects, `DismemberMaterial`), and debug-logs the
result. `getDismemberedPart(part, isBiped)` (IL=17) /
`hasDismemberedPart(part, isBiped)` (IL=10) read the static
`BipedDismemberments` / `QuadrupedDismemberments` tables.

**`BodyDamage.IsAnyLegMissing`:** Flags & **480** != 0.
**`IsAnyArmOrLegMissing`:** Flags & **510** != 0.
**`IsCrippled`:** Flags & **12288** (4096|8192) != 0.
**Leg-present accessors (IL=7):** `HasLeftLeg` is `(Flags & 96) == 0` and
`HasRightLeg` `(Flags & 384) == 0` - the missing-leg bit pairs (32|64 left,
128|256 right), inverted: a leg is "present" when neither of its missing
flags is set. **Persistence:** `BodyDamage.Write` (IL=12) is
`i32 cBinaryVersion` + `i32 damageType` + `u32 Flags` (mirrored by `Read`,
which reads the version first and falls back for older saves).

**`ApplyLocalBodyDamage` (IL=188 high-level):** store bodyPartHit + damageType;
on dismember (or debug body part) OR part bits into `Flags` (1/2/4/8/16/32/64/
128/256…); leg-loss paths set `ShouldBeCrawler`; `TurnIntoCrawler` forces it;
`CrippleLegs` ORs 4096 (left) / 8192 (right).

**`SetupCrawler` (IL=49):** if alive: `SetWalkType(21)`; `SetMaxHeight(0.5)`;
bare-hand item from class `PropHandItemCrawler` or default
`meleeHandZombie02`; `inventory.SetBareHandItem`; `TurnIntoCrawler()`.

**`EntityAlive.TurnIntoCrawler` / base `AvatarController.TurnIntoCrawler`:** empty
stubs (`ret` only). Real work is on human subclasses.

**`EntityHuman.TurnIntoCrawler` (IL=33):** if `BoxCollider` present, set
center `(0, 0.35, 0)` and size `(0.8, 0.8, 0.8)`; `SetupBounds()`; re-center
`boundingBox` at `position + center`; `bCanClimbLadders = false`.

**`AvatarHumanController.TurnIntoCrawler` (IL=23):** `isCrawler=true`;
`crawlerTime=Time.time`; `isSuppressPain=true`; animator int
`hitBodyPartHash=0`; `SetWalkType(21, false)`; trigger `toCrawlerTriggerHash`.

**`SetWalkType(w)` (IL=36):** no-op if already crawler (21). Setting **21**:
store walkType; avatar `TurnIntoCrawler`; clear `walkTypeBeforeCrouch`. Else if
`walkTypeBeforeCrouch` set, only update that field; else store walkType and
avatar `SetWalkType(w, true)`.

**Headshot/celebrate static modes:**
`IsHeadshotOnly` ⇔ `HeadshotMode==1`; `IsHeadshotFinisher` ⇔ `==2`.
`IsCelebrate` ⇔ `CelebrateMode==1`; `IsCelebrateHeadshot` ⇔ `==2`.
8. Stun accumulators: body-part mask `207` adds to `StunProne`; leg hits add
   Strength * (crit?2:1) to `StunKnee` when `CanStun` and walkType != 21 and
   not already prone-stun (2).
9. Prone knockdown if `GetDamageFraction(StunProne) >= KnockdownProneDamageThreshold`
   (threshold > 0): Stun=2, duration random in `KnockdownProneStunDuration`.
10. Else kneel if fraction(StunKnee) >= `KnockdownKneelDamageThreshold`:
    Stun=1, duration from `KnockdownKneelStunDuration`.
11. Effective impact score `Strength + ArmorDamage/2`; PainHit / remaining
    health gates; Fatal if post-health would be <= 0; may `AddHealth(-Strength)`
    and `FireEvent` on the local apply path.

### 2.2 `ProcessDamageResponse` (IL=86) net fan-out

1. If `time - lastAliveTime < 1`: return (1 s post-spawn immunity).
2. Base `Entity.ProcessDamageResponse` then `ProcessDamageResponseLocal`.
3. If world not remote:
   - Local attacker + remote player victim: `SendPacketToTrackedPlayers`
     (`NetPackageDamageEntity`).
   - Else if `DamageSource.BuffClass` set: same tracked-players send.
   - Else: `SendPacketToTrackedPlayersAndTrackedEntity` (includes attacker).

**`ServerNetSendRangeCheckedDamage` (IL=27)** is the sibling server send used by
area-damage callers (explosions, traps): it builds
`NetPackageRangeCheckDamageEntity.Setup(entityId, origin, maxRange,
damageSource, strength, isCritical, buffActions, buffActionsContext,
particleEffect)` and `ConnectionManager.SendPackage(package, false, entityId,
-1, -1, null, **192**, false)`, fanning the range-checked damage to every
tracked player except the victim.

**`NetPackageRangeCheckDamageEntity.ProcessPackage` (IL=151)** is the
server-side re-validation of that damage: it resolves the victim and the
attacker, then accepts the hit only when the attacker exists or the victim
is within `maxRangeSq` **and** in front of the attacker
(`dot(normalize(attacker->victim), attacker.forward) < 0` - the client's
claimed hit must pass the server's range/facing check). On acceptance it
builds the `DamageSourceEntity` from the carried fields, applies
`SetIgnoreConsecutiveDamages` / `DamageMultiplier` / `BonusDamageType`,
runs `victim.DamageEntity(source, strength, bCritical, 1)`, executes the
carried `buffActions` (with the source's `GetEntityDamageBodyPart`), and
spawns the carried particle through `SpawnParticleEffectServer` for the
primary player - the melee-hit authority gate.

### 2.3 `ProcessDamageResponseLocal` (IL=903) apply side effects

High-signal gates from live IL:

- Null emodel: return.
- Local primary-player bonus UI: BonusDamageType 1 = sneak notify, 2 = mult notify.
- Attacker `SetDamagedTarget`; sleeper noise wake + `ConditionalTriggerSleeperWakeUp`.
- Armor wear: split `ArmorDamage` across `Equipment.GetArmor()` pieces
  (`UseTimes += EffectManager.GetValue(PassiveEffects=7, ...) * ItemDegradationModifier`).
  `Equipment` is 13 slots in b18: `Equipment.GetArmor` (IL=46) and
  `GetTotalPhysicalArmorRating` (IL=47) loop the shared `ItemStackGrid`, so the
  new `Backpack` slot (12, `EquipmentSlotType.Armor`) is included in the armor
  pass; stock backpacks carry no armor stats.
- `ApplyLocalBodyDamage`; store `lastDamageResponse`.
- **`FireAttackedEvents` (IL=61):** base entity fire; if no `BuffClass` on source
  (or progression present): set `MinEventContext.DamageResponse`; mark
  `IsLocal` for local non-remote player attacker; fire MinEvent type **8**
  (`onOtherAttacked` path) via `FireEvent` or progression-only when buff-sourced;
  clear `IsLocal`.
- Dismember resist passives 175/176 can zero dismember; else impact force +
  `ExecuteDismember`.
- Enemy headshot-only / headshot-finisher: non-head hits can zero Strength/Fatal
  when `IsHeadshotOnly` / `IsHeadshotFinisher` and no `nohead` tag.
- Stun type 2 (prone): ragdoll if crit bashing or rand < 0.6; else `BeginStun`;
  duration full or *0.5 if already stunned differently.
- Stun type 1 (kneel): ragdoll upgrade on crit or rand < 0.25; else BeginStun.
- PainHit: accumulate `painResistPercent` (cap 3) from
  `EntityClass.PainResistPerHit` (+ low-health variant); drive
  `StartAnimationHit` with resist-scaled intensity.
- Health subtract (god mode skip); wounded FireEvent type 7; on death set
  `entityThatKilledMe` and `Entity.Kill`; electrocute if damage type 10;
  `SetRevengeTarget` (`revengeTimer = **500**` if non-null);
  `EAIManager.DamagedByEntity` stops any `EAIDestroyArea`; FireEvent 106 on
  player attacker and victim.

**`SetStun` / `ClearStun`:** set/clear `bodyDamage.CurrentStun` (+ zero duration
on clear); cvar `_stunned` = **1** / **0**.

**`DoRagdoll(dmResponse)`:** `emodel.DoRagdoll(dm, mode0, StunDuration)`.

**`Kill(dmResponse)` (IL=40):** `NotifySleeperDeath`; detach if attached; if
`deathUpdateTime==0` play death sound; if already dead `SetDead` ret; else
`ClientKill` then `Entity.Kill`.

**`AwardKill(killer)` (IL=66):** if killer is other player: count zombie
(entityType **2**) or player (**1**) kill; `GameManager.AwardKill`; if holding
`gunHandgunT2Magnum44` score flag **2**; `AddScoreServer(entityId, zKills,
pKills, team, scoreFlag)`.

```mermaid
stateDiagram-v2
  [*] --> Incoming
  Incoming --> Ignored: entity already dead / invulnerable -> return
  Incoming --> Resolve: DamageSource resolves body part + equipment slot
  Resolve --> Armor: AffectedByArmor -> mitigate, apply ArmorDamage to the slot
  Resolve --> NoArmor: not affected by armor
  Armor --> Modifiers: buff / passive-effect damage modifiers (buffs.md)
  NoArmor --> Modifiers
  Modifiers --> ApplyHealth: damageEntityLocal builds DR; health subtract in response
  ApplyHealth --> Response: ProcessDamageResponse (pain, crit, dismember, stun)
  Response --> Survives: Health > 0
  Response --> Dies: Health <= 0
  Survives --> [*]
  Dies --> Death
  Death --> [*]
```

---

## 3. Death and kill (state machine)

When health reaches zero the entity dies: it awards the kill (XP to the attacker,
[progression.md](../gameplay/progression.md)), clears death buffs
([buffs.md](../gameplay/buffs.md) `RemoveDeathBuffs`), drops loot
([loot-economy.md](../gameplay/loot-economy.md)), and for players enters the respawn path
([server-lifecycle.md](../admin/server-lifecycle.md)).

### 3.1 `OnEntityDeath` (IL=146) / `dropItemOnDeath` (IL=105)

**`OnEntityDeath` order:** score bump; stop audio; detach; **`AwardKill(attacker)`**;
death particle via `SpawnParticleEffectServer`; optional death game message;
kill log; **`ModEvents.SEntityKilled`**; **`dropItemOnDeath()`**.

**`dropItemOnDeath` (IL=105):** walk inventory slots; if `ItemClass.CanDrop`,
`ItemDropServer` at pos + (0.5,0,0.5) with lifetime
`Constants.cItemDroppedOnDeathLifetime` (**300 s**) and clear slot; flashlight off;
`Equipment.DropItems()`. If `entityThatKilledMe` set:
`lootDropProb = EffectManager(passive **80**, killer.holdingItem,
lootDropProb, killer)`. Then `lootDropProb *= LootContainer.LootBagChance`.
If not `LootContainer.NoLoot` and `lootDropProb > RandomFloat`,
**`Entity.DropBagServer()`**.

**`Entity.DropBagServer` (IL=109, server only):** no-op if already
`EntityLootContainer`. Spawn pos = entity pos with **y+0.9**.

1. If `lootDropProb != 0` and class has `lootDrops`: `LootDropPick(rand)` →
   `CreateEntity` as `EntityLootContainer`, spawn, scale transform **1.25**,
   play `zpack_spawn`, **return** (class loot bag path; bag not used).
2. Else if bag non-empty: create `DroppedLootContainer` entity;
   `OverrideLootList = GetLootList()`; `SetContent(bag slots clone, SlotCount)`;
   copy `bag.Touched`; spawn.

**`EntityClass.LootDropPick` (IL=44):** if `lootDrops.Count < 2` return entry
**0** `entityClass`. Else cumulative weighted pick:
`r = RandomFloat`; walk entries adding `weight` until `r <= sum`; return that
`LootDrop.entityClass`.

**`Entity.InitializeBagFromLootList` (IL=37):** when the entity has no `bag`
yet and `GetLootList()` names a `LootContainer`, it allocates
`bag = new Bag(size.x * size.y)` from the container's size - the entity's
drop bag is sized by its loot container (the bag `DropBagServer` carries on
death).

**`SetDead` (IL=8):** base `Entity.SetDead` + force `Health.Value = 0`.

**`SetAlive` chain (IL=34/46/31):** `Entity.SetAlive` (IL=34): `bDead = false`;
physics layer: local player → **20**, other players with
`ConsoleCmdCCPhysics.EnableCCPhysicsChanges` → **3**, else **15**.
`EntityAlive.SetAlive` (IL=46): when coming back from dead →
`lastAliveTime = Time.time`, then base. `EntityPlayer.SetAlive` (IL=31): when
coming back from dead, the game-stage born-at clock advances:
`daysAliveTicks = GameStageDefinition.DaysAliveChangeWhenKilled (2) * 24000`;
if `worldTime - gameStageBornAtWorldTime < daysAliveTicks` →
`gameStageBornAtWorldTime = worldTime` (fresh respawn restarts the days-alive
count), else `gameStageBornAtWorldTime += daysAliveTicks`. This is the
`get_gameStage` "days lived" input ([progression.md](../gameplay/progression.md)).

**`KillLootContainer` (IL=24):** if local, already dead, corpse block non-air, and
`deathUpdateTime < timeStayAfterDeath`: snap `deathUpdateTime =
timeStayAfterDeath - 1` (almost expire corpse linger). Then base
`Entity.KillLootContainer`.

**`AwardKill` (IL=66):** if killer is a distinct living player: count zombie vs
player kill by `entityType` (1 player / 2 zombie-ish); `GameManager.AwardKill`;
special score condition if holding `gunHandgunT2Magnum44`;
`GameManager.AddScoreServer(killerId, zombieKills, playerKills, team, conditions)`.

**`GameManager.AwardKill` (IL=27):** if killer remote →
`NetPackageEntityAwardKillServer` to killer (flags 192); else local
`QuestEventManager.EntityKilled`.

**`GameManager.AddScoreServer` (IL=56):** client →
`NetPackageEntityAddScoreServer` to server; server: if target remote →
`NetPackageEntityAddScoreClient` to that entity; else local
`EntityAlive.AddScore`.

**`EntityAlive.AddScore` (IL=97):** add to KilledZombies / KilledPlayers / Died;
`Score += zKills*GameStats[28] + pKills*GameStats[29] + died*GameStats[30]`;
if Score &lt; 0 clamp 0. Achievements: died→stat **10**, zombies→**6**, players→**7**;
if `_conditions & 2` (magnum path) achievement **14** += 1.

**`HandleClientDeath` (base IL=1):** empty `ret` (subclasses may override).

**`NotifySleeperDeath` (IL=11):** server + `IsSleeper` only →
`World.NotifySleeperVolumesEntityDied(this)`.

**`ClientKill` (IL=205 on V3.2.0, was 216):** set `lastHitDirection`; resolve
`entityThatKilledMe` from source if missing; if not already dead: `SetDead`;
`Buffs.OnDeath` (attacking item, is-crushing type **4**, damage tags default
`crushing`); `Progression.OnDeath`; analytics; **`AwardKillXPServer(Source, killer)`
then `PartyShareKillServer(Source, killer)`** (both V3.2.0 new, replacing the
inline XP grant); `HandleClientDeath`; `OnEntityDeath`; enemy killed by player
may spawn celebrate FX via passive **181** / celebrate flags.

### 3.1a Kill XP server flow (V3.2.0 rework)

`EntityAlive` gained two server methods in V3.2.0. The kill XP grant moved from
per-source call sites (V3.1.0: `BlockProjectileMoveScript`, `EntityVehicle`,
`Explosion`, `ItemActionAttack` called `EntityPlayer.AddKillXP` directly on
every hit) to a single centralized death-path award. In V3.2.0 the only callers
of `AddKillXP` are `EntityAlive.AwardKillXPServer` and `EntityBuffs` (buff-death
exception), and the party share is funneled through `PartyShareKillServer` →
`GameManager.SharedKillServer`:

**`AwardKillXPServer(source, killingEntity)` (IL=62):**
1. `source == null` or `source.BuffClass != null` → **ret** (buff kills award no XP).
2. Killer must be a distinct `EntityPlayer` (`isinst EntityPlayer`, `!= self`).
3. `EntityClass.list` must contain the victim class → else ret.
4. `scale = source.KillXPScale` (V3.2.0 new field on `DamageSource`).
5. If `source.bTrapKillXP` (V3.2.0 new): `scale *= EffectManager.GetValue(PassiveEffects.ElectricalTrapXP = 169, killer.holdingItem, ...); the killer's held item's electrical-trap XP passive scales the trap kill.
6. `scale <= 0` → ret; else `killer.AddKillXP(this, source.AttackingItem, scale)`.
   `EntityPlayer.AddKillXP` (IL=89, was 99) is the XP application entry.

**`PartyShareKillServer(source, killingEntity)` (IL=47):**
1. Killer must be a distinct `EntityPlayer`; victim must have a `DamageSource`.
2. `source.bIgnorePartyShare` or `source.bTrapKillXP` → **ret** (trap kills do not share XP).
3. `(int)source.KillXPScale != 1` → **ret** (only scale 1.0 shares).
4. If `source.BuffClass != null` **and** `Buffs.GetCustomVar("ETrapHit") == 1` → **ret** (buff-tag trap hits already credited elsewhere).
5. `GameManager.SharedKillServer(victimId, killerId, 1.0)`, the party XP share.

Both ride the new `NetPackageDamageEntity` wire fields `bTrapKillXP` (flags bit
10) and `KillXPScale` (f32), so the client sends the trap/XPScale metadata with
each damage event ([protocol.md](../network/protocol.md) §6.5).

**`OnDeathUpdate` (IL=76):** if `deathUpdateTime < timeStayAfterDeath`
increment by 1. If `DeadBodyHitPoints > 0` and `DeathHealth <= -DeadBodyHitPoints`,
force `deathUpdateTime = timeStayAfterDeath` (early corpse clear). When
`deathUpdateTime >= timeStayAfterDeath` and server not already unloading:
spawn `particleOnDestroy` at head with block light brightness (no explicit
unload in this method; unload is driven elsewhere once stay time elapsed).

**`FireEvent(type, useInventory)` (IL=57):** fan-out
`EntityClass.Effects` → `Progression` → `challengeJournal` → optional
`inventory` (if useInventory) → `equipment` → `Buffs` with `MinEventContext`.

**`SetCVar(name, value)` (IL=13):** `Buffs.SetCustomVar(name, value, netSync=true)`.
**`GetCVar(name)` (IL=10):** `Buffs != null ? Buffs.GetCustomVar(name) : 0`.

```mermaid
stateDiagram-v2
  [*] --> Alive
  Alive --> Dying: Health <= 0 (from DamageEntity)
  Dying --> OnDeath: EntityAlive.OnEntityDeath / SetDead
  OnDeath --> AwardKill: attacker gains XP (progression.md)
  OnDeath --> DeathBuffs: EntityBuffs.RemoveDeathBuffs (buffs.md)
  OnDeath --> DropLoot: corpse / bag loot (loot-economy.md)
  AwardKill --> Gone
  DeathBuffs --> Gone
  DropLoot --> Gone
  Gone --> Despawn: zombie/animal -> removed
  Gone --> Respawn: player -> respawn flow (server-lifecycle.md)
  Despawn --> [*]
  Respawn --> [*]
```

External kills (suicide, admin, environment) arrive as `NetPackageDamageEntity`
([protocol.md](../network/protocol.md) §6.5) and funnel into the same `DamageEntity` path, so
the server validates and applies them uniformly.

---

### V3.5.0 b16 hit-gating delta

`ItemActionAttack::Hit` grows 1564 to 1578 IL
(`il/full-v3.5.0/_global/ItemActionAttack.il.txt:891`). It adds a zero-block-damage
guard: when the target is an `EntityPlayer` and `BlockDamagePercent == 0` (or
`TerrainDamagePercent == 0` for terrain), or an `EntityZombie` and
`EntityBlockDamagePercent == 0`, the guard sets `AttackHitInfo.damagePerHit` to 0
(IL_0417) and skips the block-damage contribution to `AttackHitInfo.damage`
(IL_0580). No damage-type, body-part, buff or death path changed.

---

## 4. Dedicated relevance and residuals

- **Server-authoritative:** all mitigation, health changes, death, and kill
  awards are computed on the server; clients send hit requests and animate results.
- **Residual / content:** damage/armor numbers and body-part maps are XML content;
  hit VFX, ragdoll, and gore are client; block damage has its own path
  ([blocks.md](../world/blocks.md)).

---

## Combat leaf types

Leaf types on the edges of the damage flow above:

- **`ItemActionAttack.Hit` (IL=1578)** is the melee/ranged hit
  orchestration every attack funnels through (27 params: damages, crit and
  dismember chances, `DamageMultiplier`, buffs, `AttackHitInfo`, tool
  bonuses, attack mode, hit-sound overrides, owned entity, `ItemValue`,
  graze/force-no-damage/special-body-part flags). It resolves the attacker
  (`EntityAlive`; `damagingItemValue` defaults to the held item), resets the
  `AttackHitInfo` (itemsToDrop/bBlockHit/entityHit), then branches on
  `hitInfo.tag`: a **block/terrain** hit builds a `BlockValueRef` (air cells
  fall back to the distant-decoration path), scales
  `GetBlockDamageScale(block.isTerrain)` over the incoming block damage and
  calls `Block.DamageBlock(world, ref, bv, damage, ..., attackDetails, ...)`;
  an **entity** hit (`E_` tag) gates on `Entity.CanDamageEntity(attackerId)`,
  seeds a `DamageSource` (`DismemberChance = _dismemberChance`), rolls crit
  into `attackDetails.isCriticalHit`, runs
  `Entity.DamageEntity(source, strength, crit, impulse)`, and reads the
  resulting `RecordedDamage` (Strength/ArmorDamage) back into the details
  for sounds, item drops, XP/events, and the hit-feedback packages.
  The two hit resolvers behind it: `GetBlockHit` (IL=84) reads the block at
  the hit cell (air falls back to the `IsDistantDecoration` value when it is
  at `MaxDamage - 1` damage, children resolve to their multiblock parent via
  `MultiBlockArray.GetParentPos`); `FindHitEntityNoTagCheck` (IL=49) strips
  the `E_BP_` prefix into the lowercased `bodyPartName`, walks
  `RootTransformRefEntity.FindEntityUpwards`, and for an `E_Vehicle` tag
  falls back to `GameUtils.GetHitRootEntity`.



- **`AttackHitInfo`** (nested in `ItemActionAttack`): the mutable hit-result
  carrier an attack fills in as it resolves, with a block half
  (`blockBeingDamaged`, `hitRef`, `bBlockHit`, `hardnessScale`, `itemsToDrop`,
  `bHarvestTool`) and an entity half (`entityHit`, `damageGiven`, `bKilled`,
  `isCriticalHit`), plus `materialCategory` / `WeaponTypeTag` for surface
  effects; it is threaded through `Block.DamageBlock` / `OnBlockDamaged`, so
  traps (`BlockBarbed`, `BlockBladeTrap`, `BlockMine`) report through the same
  struct the server damage path reads.
- **`EntityPlayer.CanHeal` (IL=12):** the heal-side gate
  `Health > 0 && Health < GetMaxHealth()`: the entity must be alive and not
  already at full health. (Healing itself runs through `AddHealth` in §2.1.)
- **The stat adders (V3.2.0 b9):** `EntityAlive.AddHealth(v)` (IL=12) is a
  **dead gate** - `Health <= 0` returns without touching anything - then
  `set_Health(Health + v)` (negative values damage through the same path).
  `AddStamina(v)` (IL=17) needs `entityStats.Stamina != null` plus the same
  `Health > 0` gate before `Stamina.Value += v`; `AddWater(v)` (IL=9) is
  ungated (`Stats.Water.Value += v`). So dead entities ignore health and
  stamina deltas but still accumulate water.
- **`EntityEnemyAnimal.CanDamageEntity(sourceEntityId)` (IL=17):** the
  same-class gate - a source whose `entityClass` equals this entity's returns
  false, so animals/enemies of one species never damage each other; any
  other source (or a missing entity) passes. `EntityAnimal.DamageEntity` /
  `EntityEnemy.DamageEntity` (both IL=7) are pure delegates to the
  `EntityAlive` base.
- **`ItemActionAttack` modifier leaves:** `difficultyModifier(strength,
  attacker, target)` (IL=44) applies the PvE scalers only in mixed
  client/server matchups: `RoundToInt(strength * IncomingDamageModifier)` when
  a server (AI) attacker hits a client entity, and `* EntityIncomingDamageModifier`
  when a client hits a server entity; both sides client-controlled (PvP) or
  both server-controlled (AI vs AI) leave strength unchanged, as do null
  actors. `calculateHarvestToolDamageBonus(toolBonuses, harvestItems)` (IL=43)
  is the per-category harvest bonus: the first `EnumDropEvent` 2 entry with a
  `toolCategory` present in the `toolBonuses` map yields its `Damage`, else
  **1**. `GetDamageMultiplier()` (IL=3) reads the per-item material-tag
  `damageMultiplier` map; `GetIdealAIRange` (IL=3) is the action `Range`;
  base `CanReload` (IL=2) / `ReloadGun` (IL=1) / `GetKickbackForce` (IL=2) are
  no-op stubs the ranged subclass overrides; `GetEntityFromHit(hit)` (IL=6) is
  `GameUtils.GetHitRootEntity(hit.tag, hit.transform)`.
- **`BodyParts`** (nested in `BodyAnimator`): a two-field holder (`BodyObj`
  model root + `RightHandT` transform) the avatar controllers use to attach
  held items and locate the active model
  (`AvatarMultiBodyController.GetRightHandTransform`); pure render-rig
  plumbing, **client-only** in practice.
- **`ApplyExplosionForce`**: a MonoBehaviour whose `Explode(pos, power, radius)`
  runs `Physics.OverlapSphereNonAlloc` (1024-collider cap) and applies
  `Rigidbody.AddExplosionForce` with power x20, radius x1.75, upwards
  modifier 3; its only caller is `GameManager.ExplosionClient`, so it is the
  cosmetic debris/ragdoll knockback, **client-only** (explosion damage itself
  is the server path in §2).
- **`StunBeamWeapon`** (nested in `DroneWeapons`, subclass of
  `DroneWeapons.Weapon`, not an `EModel` type): the robotic drone's stun-beam
  mod, constructed in `EntityDrone.LoadMods`; `Fire(target)` writes the
  target's `_droneStunDamage` cvar from the mod item's Quality and applies
  `buffShocked` (the server-relevant gameplay effect, resolved through
  [buffs.md](../gameplay/buffs.md)), then spawns muzzle flash/smoke particles and audio
  (the client render half).

---

## Related docs

| Doc | Role |
|---|---|
| [items.md](../gameplay/items.md) | Attack item actions that build a DamageSource |
| [entity-stats.md](../entities/entity-stats.md) | Health the damage is applied to |
| [buffs.md](../gameplay/buffs.md) | On-hit / death buffs, damage modifiers |
| [progression.md](../gameplay/progression.md) | Kill XP award |
| [protocol.md](../network/protocol.md) | `NetPackageDamageEntity` wire body (§6.5) |
| [blocks.md](../world/blocks.md) | Block damage (separate but parallel) |

## Changelog

- **2026-12-21:** V3.5.0 b16: `ItemActionAttack.Hit` IL=1578 adds the zero block damage percent guard for players/zombies (terrain percent for player terrain), setting `damagePerHit` and block damage contribution to 0. IL anchors in the V3.5.0 hit-gating section.

- **2026-11-28:** The dismember roll's units and its leg gate are pinned from
  the dumped `EntityAlive` IL: `RandomFloat()` is 0..1, so `GetDismemberChance`
  returns a fraction and `sourceChance >= 100` is a certain value, not a
  conversion; and the crippling roll is skipped when `ShouldBeCrawler` is
  already set or the hit itself sets `TurnIntoCrawler`.
- **2026-11-02:** Two damage consumers named from the decompiled source
  (ILSpy 10.1.1.8388, shipped V3.3.0 assembly): `ItemAction.GetDismemberChance`
  builds its source chance from the held item with the hit part as a tag
  (`head`/`arm`/`leg`), and `Equipment.GetTotalPhysicalArmorRating` composes
  `PhysicalDamageResist` (wearer and attacking-item tags) with a weapon-side
  `TargetArmor` rebase read with the attacker as holder.
- **2026-09-11:** IL citations refreshed against the V3.2.0 b10 assembly: `ItemActionAttack.Hit` 1614 -> 1564 (exact). Prior values were the V3.1.0 b14 measurement.
- **2026-08-28:** V3.2.0: kill-XP rework documented (§3.1a): DamageSource.bTrapKillXP/KillXPScale, EntityAlive.AwardKillXPServer (IL=62, ElectricalTrapXP=169 scaling) + PartyShareKillServer (IL=47), AddKillXP callers consolidated to EntityAlive/EntityBuffs.
- **2026-08-25:** melee per-attack stamina cost pinned (ItemActionMelee.il.txt
  IL_00A3-IL_00AD): the swing drains `AddStamina(-(EffectManager.GetValue(
  StaminaLoss, item, 0, entity, primary/secondary) * ItemActionAttack.
  StaminaUsageMultiplier))` - the items.xml StaminaLoss passive (base_set) IS
  the per-swing cost (stone axe 8, steel axe ~26; 2-value rows are the
  normal/power pair), and StaminaUsageMultiplier is the sandbox option
  (default 1.0). The negative quality-curve StaminaLoss rows (e.g. -.05..-.3
  on some melee weapons) need a targeted read before wiring - recorded.

- **2026-08-25:** perk-tag-gated item passives: items.xml rows carrying a
  `tags="perkX"` attribute (e.g. meleeWpnSpearT0StoneSpear TargetArmor -.3
  tagged perkJavelinMaster) apply only when the wearer/attacker owns that
  perk - the tag names the gating perk (zdtd checks the attacker's perk level
  at the choke). BlockDamage on tools/perks is client-computed locally (the
  client's ItemActionAttack.Hit includes its own perks and tool passives and
  claims the resulting strength/block damage), so a server-side re-scaling
  would double-apply - the same trust shape as the difficulty-modifier
  finding on NetPackageDamageEntity.ProcessPackage.

- **2026-08-28:** Repinned to V3.2.0: `NetPackageDamageEntity.ProcessPackage` IL=226
  (was 172), `write` IL=144 (was 176); kill-XP rework documented in §3.1a.
- **2026-08-25:** difficultyModifier scope pinned: the only call is inside
  ItemActionAttack.Hit (IL_0A4A, on the attack strength before the damage
  apply, ItemActionAttack.il.txt:1819); explosions and falling-block damage do
  not pass through it. NetPackageDamageEntity.ProcessPackage (IL=226 on V3.2.0,
  was 172) stores the client's claimed strength verbatim into
  DamageResponse::Strength (IL_00F0-IL_00F6) and never re-applies the modifier,
  so on the
  client-attack direction the client-side modifier is the only scaling.
  EntityPlayer.DamageEntity (IL=15) gates all player damage off when
  `IncomingDamageModifier <= 0` (GameStats 21 + ldsfld gate, EntityPlayer.il.txt:1813).
- **2026-08-11:** cItemDroppedOnDeathLifetime pinned 300 s (Constants cctor IL).
- **2026-08-11:** Hit/stat IL re-verified: ItemActionAttack.Hit IL=1578, GetBlockHit IL=84, FindHitEntityNoTagCheck IL=49, CanHeal IL=12, AddHealth IL=12, EntityEnemyAnimal.CanDamageEntity IL=17, EntityAnimal/EntityEnemy.DamageEntity IL=7, SetCVar IL=13, GetCVar IL=10, difficultyModifier IL=44, GetDamageMultiplier IL=3, GetIdealAIRange IL=3, CanReload IL=2, ReloadGun IL=1, GetKickbackForce IL=2, GetEntityFromHit IL=6 (exact).
- **2026-08-11:** Crawler/response IL re-verified: EntityHuman.TurnIntoCrawler IL=33, AvatarHumanController.TurnIntoCrawler IL=23, SetWalkType IL=36, ProcessDamageResponse IL=86, ServerNetSendRangeCheckedDamage IL=27, NetPackageRangeCheckDamageEntity.ProcessPackage IL=151, ProcessDamageResponseLocal IL=903, FireAttackedEvents IL=61 (exact).
- **2026-08-11:** Death/kill IL re-verified: Kill IL=40, AwardKill IL=66, OnEntityDeath IL=146, dropItemOnDeath IL=105, DropBagServer IL=99, InitializeBagFromLootList IL=39, SetDead IL=8, SetAlive IL=34/46/31, KillLootContainer IL=24, GameManager.AwardKill IL=27 / AddScoreServer IL=56, AddScore IL=97, HandleClientDeath IL=1, NotifySleeperDeath IL=11, ClientKill IL=216, OnDeathUpdate IL=76 (exact).
- **2026-08-11:** Damage-apply IL re-verified: DamageEntity IL=236, damageEntityLocal IL=484, Equipment.CalcDamage IL=83, GetDamageFraction IL=6, Disintegrate IL=7, CheckDismember IL=125, get_sleepingOrWakingUp IL=3, GetDismemberChance IL=128, GetTotalPhysicalArmorRating IL=47, ExecuteDismember IL=49 (exact).
- **2026-08-11:** Dismemberment IL re-verified: GetBodyPartHit IL=47/56, GetDamageTag IL=21, IsDefaultGib IL=22, DismemberPart IL=8, dismemberPart IL=259, getDismemberedPart IL=17, hasDismemberedPart IL=10, BodyDamage HasLeftLeg/HasRightLeg IL=7, IsAnyLegMissing/IsAnyArmOrLegMissing/IsCrippled IL=7, Write IL=12, ApplyLocalBodyDamage IL=188, SetupCrawler IL=49 (exact).
- **2026-08-11:** DismembermentManager IL re-verified: IsDefaultGib IL=22, GetBodyPartHit IL=47/56, GetDamageTag IL=21 (exact).
- **2026-08-10:** Combat IL re-verified: damageEntityLocal IL=484, Equipment.CalcDamage IL=83, GetDamageFraction IL=6, Disintegrate IL=7, CheckDismember IL=125 (exact).
- **2026-08-10:** FriendlyFireCheck IL=77 re-verified (exact).
- **2026-08-08:** DamageSource.IgnorePartyShare linked to the NetPackageDamageEntity bIgnorePartyShare wire field.
- **2026-08-08:** Entity.InitializeBagFromLootList (IL=39): bag sized from
  the loot container (size.x * size.y) when unset.

- **2026-08-08:** BodyDamage wire: Write IL=12 i32 version + i32 damageType
  + u32 Flags; Read version-first with legacy fallback.
- **2026-08-08:** BodyDamage leg accessors (IL=7): HasLeftLeg (Flags & 96
  == 0), HasRightLeg (Flags & 384 == 0) - inverted missing-leg bit pairs.
- **2026-08-08:** EntityEnemyAnimal.CanDamageEntity IL=17 same-class gate
  (no same-species damage); EntityAnimal/EntityEnemy DamageEntity IL=7
  base delegates.
- **2026-08-08:** Hit resolvers: GetBlockHit IL=84 (distant-deco fallback,
  multiblock parent); FindHitEntityNoTagCheck IL=49 (E_BP_ body part name,
  FindEntityUpwards, E_Vehicle fallback).
- **2026-08-08:** ItemActionAttack.Hit IL=1564 orchestration: attacker
  resolve, AttackHitInfo reset, block branch (BlockValueRef + distant-deco
  fallback, GetBlockDamageScale, Block.DamageBlock) vs entity branch
  (CanDamageEntity gate, DamageSource dismember seed, crit roll,
  DamageEntity, RecordedDamage read-back).
- **2026-08-08:** Stat adders: AddHealth IL=12 dead gate (Health<=0 no-op,
  then Health+=v); AddStamina IL=17 Stamina!=null + Health>0 gates;
  AddWater IL=9 ungated.
- **2026-08-07:** damageEntityLocal IL=484 DR build (armor, dismember chance,
  StunProne/StunKnee thresholds, Fatal); ProcessDamageResponse net fan-out;
  ProcessDamageResponseLocal IL=903 (armor wear, headshot gates, stun/pain,
  kill/revenge/FireEvent).
- **2026-08-07:** LootDropPick weighted entityClass; DropBagServer dual path;
  dropItemOnDeath passive 80 + LootBagChance.
- **2026-08-07:** SetRevengeTarget 500; DamagedByEntity stops DestroyArea;
  SetStun/_stunned; Kill NotifySleeperDeath; AwardKill magnum score flag 2.
- **2026-08-07:** ClientKill buff/progression; OnDeathUpdate DeadBodyHitPoints;
  FireEvent fan-out; NotifySleeperDeath volumes.
- **2026-08-07:** AddScore GameStats 28/29/30 + ach 6/7/10/14; GetMaxAttackTime 10;
  SleeperVolume.EntityDied/ClearedUpdate pref 88.
- **2026-08-07:** DamageEntity gates: type26 cleanup; consecutive 30 ticks;
  flags&2 block; passive 161 bonus; passive 40 resist bank.
- **2026-08-07:** Equipment.CalcDamage physical vs passive 43; CheckDismember
  crawler/cripple; Disintegrate zeros corpse stay; FireAttackedEvents type 8.
- **2026-08-07:** GetDismemberChance head/arm/leg mult + passive 143; armor
  rating 41/163; ExecuteDismember walkType 5; Flags 480/510; sleepingOrWakingUp=IsSleeping.
- **2026-08-07:** SetupCrawler walkType 21 height 0.5; SetWalkType crawler lock;
  HeadshotMode/CelebrateMode enums; IsCrippled 12288.
- **2026-08-07:** EntityHuman.TurnIntoCrawler collider 0.8 cube; AvatarHuman
  isCrawler + walkType 21 trigger; base TurnIntoCrawler stubs.
- **2026-08-07:** KillLootContainer snaps deathUpdateTime near linger end.
- **2026-10-24:** V3.3.0 b18: `Equipment` armor passes now cover 13 slots
  including `Backpack`; `GetArmor` IL=45 -> 46. The damage pipeline bodies and
  the `DamageResponse`/`NetPackageDamageEntity` fields are unchanged.
- **2026-08-07:** DamageEntity IL=236 gate order (consecutive timeout, FF, god,
  dead, EffectManager mult, damageEntityLocal, S2C package).
- **2026-08-07:** NetPackageDamageEntity Process IL=172 local-player early outs
  (damageTyp 15 discard; ambient src0 + typ 1/25 + attacker -1 discard).
- **2026-07-28:** Wire pointer to protocol-packages 6.11; ProcessPackage apply entry.

- **2026-07-23:** Initial combat/damage reversal (DamageSource, DamageEntity apply, death/kill path) consolidating the cross-system damage flow, with state machines.
- **2026-07-24:** Added combat leaf narration (`AttackHitInfo`, `BodyParts`, `ApplyExplosionForce`, `StunBeamWeapon`); of these only `BodyParts` and `ApplyExplosionForce` are client-only (`AttackHitInfo` is server damage state and `StunBeamWeapon` applies a server buff).
