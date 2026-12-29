# Buffs and effects (dedicated V3.5.0)

**Owns:** the buff system that runs on server entities: `EntityBuffs` (per-entity
container + tick), `BuffValue` (a running instance), `BuffClass` (XML definition),
duration/stack/removal lifecycle, stat modifiers, and net sync.
**Not:** the individual buff/effect XML content (data); the `MinEvent` action
framework that triggers buffs (own doc / residual); stat math internals
(`EntityStats`).
**Evidence:** `EntityBuffs`, `BuffValue`, `BuffClass` IL (dump locally with
`tools/src/DumpMethod`, git-ignored). **Hub:** [`INDEX.md`](../INDEX.md).
**Method:** [`re-methodology.md`](../meta/re-methodology.md).

Buffs tick on every alive server entity (players and zombies), so this is a
per-tick dedicated codepath ([entity-ai.md](../entities/entity-ai.md) calls into it via the
entity update).

---

## 1. Model

| Type | Role |
|---|---|
| `BuffClass` | The definition loaded from `buffs.xml`: `DurationMax`, effects/modifiers, tags, stack rule |
| `BuffValue` | A running instance on an entity: remaining `DurationInTicks`, `Update`/`Remove` flags, instigator |
| `EntityBuffs` | Per-`EntityAlive` container: the active `BuffValue` list, add/remove/query, and the `Tick` |
| `BuffManager` | Process-wide registry of `BuffClass` by name (case-insensitive) |
| custom vars | Named float variables (`AddCustomVar`/`GetCustomVar`) that buffs and MinEvents read/write (the "cvar" system) |

Each `EntityAlive` owns one `EntityBuffs`. Stat modifiers from active buffs are
applied through `GetModifiedValueData` (passive effects by `ValueSourceType` /
`PassiveEffects` + `FastTags`), which the stat system queries.

### 1.1 `BuffManager` (global definition table)

Static `BuffManager.Buffs` is a `CaseInsensitiveStringDictionary<BuffClass>`.

| Method | IL | Behaviour |
|---|---:|---|
| `AddBuff(BuffClass)` | 6 | `Buffs[buffClass.Name] = buffClass` |
| `GetBuff(String)` | 7 | `TryGetValue`; returns null if missing (pop success flag) |
| `Cleanup()` | 7 | `Clear` + null the static dictionary |

XML load (`BuffsFromXml`) fills this table; entity code resolves names through
`GetBuff` before constructing `BuffValue`s. Not per-entity; not per-tick.

### 1.2 Carry-capacity buffs (V3.4.0 data note)

`CarryCapacity` is passive **98** (the number of inventory slots "unlocked"
before encumbrance; `buffs.xml:17040`). The player class supplies the 32-point
baseline, and `EntityPlayer.OnUpdateEntity` recomputes the encumbrance cvars from
the passive each tick. The arithmetic is in
[progression.md](../gameplay/progression.md) "Carry capacity: four sources
flattened to 96". Three buff rows matter to it in this build:

| Buff | Element | V3.4.0 | b18 |
|---|---|---:|---:|
| `buffChickenNuggets` | `buffs.xml:9623`, `CarryCapacity base_add` | 96 | 48 |
| `twitch_buffPackMule` | `buffs.xml:16033`, `base_set` | 96 | 50 |
| `buffDrugSteroids` | `buffs.xml:9681`, `base_set` | 96 | 96 (unchanged) |

`buffChickenNuggets` now agrees with its item's `dCarryCapacity` display row
(`items.xml:20843`); `twitch_buffPackMule` has no item row. The `god` buff also
sets 96 (`buffs.xml:62`), unchanged and debug/creative only. The matching book
rows are in `progression.xml` (`:3681`, `:3687`, `:3725`).

### 1.3 V3.5.0 buff data rows: Euthanizer, fall damage, sprain guards

Verified against the V3.5.0 dedicated `Data/Config` (`buffs.xml` 483 -> 484
buffs; `progression.xml` and `buffs.xml` are the two changed gameplay files).

- **Euthanizer split.** `buffPhysicianEuthanizer` (`buffs.xml:3444`-`:3456`)
  lost its killing effect; it now only plays `ui_skill_purchase`
  (`onSelfBuffStart`, `PlaySound`, `play_in_head="true"`). The kill moved to
  the new hidden victim buff `buffPhysicianEuthanized`
  (`buffs.xml:3458`-`:3468`), which reuses `name_key="buffPhysicianEuthanizerName"`,
  sets `stack_type="ignore"` and `duration` 1, and on `onSelfBuffStart` runs
  `ModifyStats` `stat="Health"` `operation="set"` `value="-25000"` with no
  `target` attribute. In V3.4.0 the self buff's `ModifyStats` carried
  `target="other"`. The perk applies the victim buff with `target="other"`
  from `progression.xml:3227`-`:3233`; the roll and self feedback are in
  [progression.md](../gameplay/progression.md) §4 (SDTD-29330).
- **Fall damage path.** `buffPlayerFallingDamage` now declares
  `<damage_type value="falling"/>` (`buffs.xml:4448`, V3.4.0 was `break`) and
  applies health loss with `action="Damage" amount="@.impactSpeed"`
  (`buffs.xml:4577`) instead of `ModifyStats` `Health` `operation="subtract"`
  `value="@.impactSpeed"`. Its requirements are unchanged: `!HasBuff`
  `buffDrugOhShitzDrops,buffTwitchDontBreakLeg,buffDontBreakMyLeg,god`
  (`buffs.xml:4578`) and `CVarCompare` `.impactSpeed` GTE 1 (`:4579`).
  See the [V3.5.0 client impact trace](combat-damage.md#falling-impact)
  for the integer conversion, default damage source and resistance carry.
- **Sprain/broken mutual exclusion.** `buffLegSprainedCHTrigger` now requires
  `!HasBuff buff="buffLegSprained,buffLegBroken,buffLegSplinted,buffLegCast"`
  (`buffs.xml:4646`, added `buffLegSprained`), and
  `buffArmSprainedCHTrigger` requires
  `!HasBuff buff="buffArmSprained,buffArmBroken,buffArmSplinted,buffArmCast"`
  (`buffs.xml:5135`, added `buffArmSprained`). This guards both the leg pair
  (`buffLegSprainedCHTrigger` / `buffLegBroken`) and its arm equivalent.

---

## 2. Buff instance lifecycle (state machine)

`EntityBuffs.AddBuff` creates or refreshes a `BuffValue`.

**`AddBuff(name, instigatorPos, instigatorId, netSync, fromElectrical, duration, instigatorItemName)`
(IL=248 at V3.5.0, was 238 at V3.4.0; the 6-argument overload is IL=10) gates /
`BuffStatus` returns:**

| Code | Meaning | When |
|---:|---|---|
| **0** | Success | applied or refreshed |
| **1** | Unknown buff | `BuffManager.GetBuff` null |
| **2** | Immune | `netSync` and `HasImmunity` |
| **3** | Friendly-fire block | damage-type buff fails `FriendlyFireCheck` |
| **4** | Editor reject | `!AllowInEditor` while world is editor |
| **5** | GameStat off | `RequiredGameStat != 81` and bool false |

**`HasImmunity(BuffClass)` (IL=63):** true if parent dead and buff
`RemoveOnDeath`; else if `EntityAlive.HasImmunity(buff)`; else roll against
passive **197** (`FastClamp01`, buff `NameTag`): immune when
`RandomFloat <= chance`. Infection-tagged buffs: if
`EntityPlayerLocal.InfectionChance == 0` force chance **1** (always immune);
else `chance *= (2 - InfectionChance)`.

**`EntityAlive.FriendlyFireCheck` (IL=2):** always **true**.

**`EntityPlayer.FriendlyFireCheck` (IL=77):** default true. If `other` is a
player and not self: read GameStats **23** (player-killing mode).

| Mode | Result for other players |
|---:|---|
| **0** | always **false** (block) |
| **1** | **true** iff ally (`PersistentPlayerData.IsAlly` or same party) |
| **2** | **true** iff **not** ally/party (strangers only) |
| other | leave default **true** |

Exceptions in the try path force **true**. Buff gate 3 / damage paths treat
**false** as block.

`fromElectrical` stashes original instigator into local and forces
`instigatorId = -1` for the rest of the path. Existing same-name buff: refresh
`DurationMax` / clear `Remove` / reset ticks; fire stack-related MinEvent
**4** (`onSelfBuffStack`) on duration/stack multiplier changes; optional
`AddBuffNetwork`. New buff: `new BuffValue(...)`, append `ActiveBuffs`, network
if requested. Start effects still land on next `Tick` via `Started` flag.

**`BuffValue.DurationTick` (IL=27):** `durationTicks++`; `updateTicks++`; when
`updateTicks >= BuffClass.UpdateRateTicks` set `Update=true` and zero
`updateTicks`.

**`BuffValue.Tick` (IL=13):** if class null mark `Remove`; else
`BuffClass.Tick(this)`.

**`BuffClass.Tick` (IL=15):** `DurationTick()`; if `DurationMax > 0` and
`DurationInSeconds >= DurationMax` set `Finished=true`.

**`BuffValue.get_DurationInSeconds` (IL=7):** `durationTicks / 20` (20 TPS).

**`EntityBuffs.AddBuff(name, pos, instigatorId, netSync, fromElectrical,
duration)` (IL=248)** returns the `BuffStatus` code (`Added`=0 through
`FailedGameStat`=5, enum-confirmed) and runs, in order:

1. **Electrical:** `fromElectrical` swaps the instigator to the electrical
   source: `_instigatorId = -1` and the position is kept (restored at spawn).
2. **Name lookup:** `BuffManager.GetBuff(name)`; a miss returns
   `FailedInvalidName`.
3. **Editor gate:** `!AllowInEditor && world.IsEditor()` →
   `FailedEditor`.
4. **GameStat gate:** when `RequiredGameStat != 81` (the 81 sentinel skips the
   check) and `!GameStats.GetBool(RequiredGameStat)` → `FailedGameStat`.
5. **Immunity:** `netSync && HasImmunity(buff)` → `FailedImmune`.
6. **Friendly fire:** non-zero `DamageType`, instigator not self, and the
   instigator entity (resolved via `world.GetEntity`) fails
   `FriendlyFireCheck` → `FailedFriendlyFire`.
7. **Existing-buff merge** (same `Name` in `ActiveBuffs`): a non-negative
   `duration` refreshes `BuffClass.DurationMax`; then the `StackType` switch -
   `Ignore`: clear the `Remove` flag; `Replace`: zero `DurationInTicks` and
   `FireEvent(onSelfBuffStack)`; `Duration`: extend to
   `max(InitialDurationMax, duration, duration - remaining)` and fire
   `onSelfBuffStack`; `Effect`: `StackEffectMultiplier++` and fire
   `onSelfBuffStack`. `netSync` sends `AddBuffNetwork`; returns `Added`.
8. **New buff:** local players only (not remote, `entityType == 1`): a
   `buffLegBroken` name pushes `AchievementManager.SetAchievementStat(stat
   15, 1)`; restores the electrical instigator id; appends
   `new BuffValue(name, pos, instigatorId, buff)` with `DurationMax = duration`
   (or `InitialDurationMax` when negative); `netSync` → `AddBuffNetwork`;
   returns `Added`.

**`AddBuffNetwork(name, duration, pos, instigatorId)` (IL=34):** builds
`NetPackageAddRemoveBuff.Setup(entityId, name, duration, add=true,
instigatorId, pos)`; on the server
`ConnectionManager.SendPackage(pkg, false, -1, -1, entityId, null, flags
192, false)` broadcasts to the entity's observers; on a client it is sent to
the server instead.

Each server tick, `EntityBuffs.Tick` (**IL=179**) walks `ActiveBuffs`:

1. Drop `Invalid` entries via `RemoveAt`.
2. Bind `MinEventContext.Buff`; ensure `Other` = attack target if null.
3. If `Finished`: `FireEvent(MinEventTypes **2** = onSelfBuffFinish)`, set `Remove`.
4. If `Remove`: `FireEvent(**3** = onSelfBuffRemove)`; if not `Hidden`,
   `EntityStats.EntityBuffRemoved`; `RemoveAt`.
5. Else if not `Paused` and parent not dead:
   - if not `Started`: resolve instigator entity for context when id ≥ 0;
     `FireEvent(**0** = onSelfBuffStart)`; set `Started`; `EntityBuffAdded` +
     `EntityAlive.BuffAdded`.
   - `BuffValue.Tick()` (duration + update-rate).
   - if `Update`: `FireEvent(**1** = onSelfBuffUpdate)`; clear `Update`.

**`EntityBuffs.FireEvent(event, params)` (IL=30):** for each active buff with non-null
class and not `Paused`, `BuffClass.FireEvent`.

**`BuffClass.FireEvent` (IL=15):** no-op if `Effects` null; if `!canRun(params)`
return; else `Effects.FireEvent(eventType, params)`.

**`BuffClass.canRun` (IL=10):** same shape as action CanExecute: no Requirements
→ true; else `Requirements.IsValid(params)`.

**`MinEventActionBase.CanExecute` (IL=10):** if `Requirements` null → true; else
`Requirements.IsValid(params)`.

On the base `EntityStats`, `EntityBuffRemoved` is a **no-op** (`ret`); the real
work is in the `PlayerEntityStats` override, which fans the removal out to every
registered `IEntityBuffsChanged` in `buffChangedDelegates` (stat/UI recompute).

```mermaid
stateDiagram-v2
  [*] --> Added: AddBuff(name, duration)
  Added --> Active: BuffValue created, effects applied
  Added --> Refreshed: buff already present -> refresh duration / stack
  Refreshed --> Active
  Active --> Active: Tick -> DurationTick (remaining -= 1)
  Active --> Expired: DurationInTicks reaches 0
  Active --> Marked: RemoveBuff / RemoveBuffsByTag / RemoveDeathBuffs
  Expired --> Marked: set Remove = true
  Marked --> Removed: EntityBuffs.Tick drops it, EntityBuffRemoved (PlayerEntityStats fans to buffChangedDelegates, base is a no-op)
  Removed --> [*]
```

- **Instant buffs** apply their effect and expire immediately (zero/short
  duration); **timed buffs** count down at the sim rate.
- **`BuffValue.DurationTick` (IL=27):** `durationTicks++`; `updateTicks++`; when
  `updateTicks >= BuffClass.UpdateRateTicks`, set `Update=true` and reset
  `updateTicks` (drives periodic update MinEvents).
- **Death handling:** `OnDeath` runs `RemoveDeathBuffs(excludeTags)`, clearing
  buffs not tagged to persist through death.
- **Tag queries:** `HasBuffByTag` / `RemoveBuffsByTag` operate on `FastTags`, so
  effects and removals are tag-driven, not just name-driven.
  `removeBuff(BuffValue)` (IL=4) is the direct mark: `buffValue.Remove = true`
  (the tick drains it); `BuffClass.get_DurationMax` / `get_InitialDurationMax`
  (IL=3 each) expose `durationMax` / `initialDurationMax`, and
  `set_DurationMax(v)` (IL=14) seeds `initialDurationMax` from the value when
  it is still 0 and `v > 0`.

**Passive application (the buff layer of `EffectManager.GetValue`):**
`EntityBuffs.ModifyValue(effect, ref value, ref perc, tags)` (IL=35) walks
`ActiveBuffs`, skipping null classes and paused `BuffValue`s, and runs
`BuffClass.ModifyValue(parent, effect, bv, ref value, ref perc, tags)` per
buff. `BuffClass.ModifyValue` (IL=39) skips buffs flagged `Remove`, ORs the
incoming tags into the entity's `MinEventContext.Tags`, gates on
`canRun(MinEventContext)`, and applies the buff's `Effects` via
`MinEffectController.ModifyValue(..., bv.DurationInSeconds, tags, StackType ==
Effect (2) ? bv.StackEffectMultiplier : 1)` - the remaining duration is the
effect level, and the stack multiplier only kicks in for the
`BuffEffectStackTypes.Effect` stacking mode (`Ignore 0, Duration 1, Effect 2,
Replace 3`).

---

## 3. Network sync

**V3.5.0 b16: `instigatorItemName` travels with the buff.** `EntityBuffs.AddBuff`
gains a trailing `String instigatorItemName` (7-argument overload IL=248,
`il/full-v3.5.0/_global/EntityBuffs.il.txt:339`; 6-argument overload IL=10 at `:327`;
old body IL=238) and stores it in the new `BuffValue.InstigatorItemName` field
(`il/full-v3.5.0/_global/BuffValue.il.txt:3`). `AddBuffNetwork` (IL=35,
`il/full-v3.5.0/_global/EntityBuffs.il.txt:589`) passes it to
`NetPackageAddRemoveBuff.Setup` (IL=23,
`il/full-v3.5.0/_global/NetPackageAddRemoveBuff.il.txt:5`);
`RemoveBuffNetwork` passes `ldnull` (IL=35, `:684`). The only non-null source is
`MinEventActionAddBuff.Execute` (IL=321), which reads `_params.ItemValue.ItemClass.ItemData.Name`
(`il/full-v3.5.0/_global/MinEventActionAddBuff.il.txt`); `EntityPlayer.Kill` falls
back to it for `PlayerDeathEventData.CauseOfDeathItemId` when the damage source has
no item class (IL=414, `il/full-v3.5.0/_global/EntityPlayer.il.txt`). The wire change
is [protocol-packages.md](../network/protocol-packages.md) §1.5.0. All other
`AddBuff` call sites pass `ldnull`, which is why their bodies change only by the
added argument.

**`RemoveBuff(name, instigator, netSync)` (IL=56):** resolve class via
`BuffManager.GetBuff`; for each active with matching name set `Remove=true`;
if any marked and `netSync`, `RemoveBuffNetwork` (instigator defaults to
parent entityId when -1).

Buffs that matter to other clients are synced. `AddBuff`/`RemoveBuff` take a
`netSync` flag. **`AddBuffNetwork`/`RemoveBuffNetwork` are the send side, not the
receive side:** each builds a `NetPackageAddRemoveBuff` (`Setup(...)`) and calls
`ConnectionManager.SendPackage`/`SendToServer` (the literal `192` is the `_range`
argument, not a channel: the package has no `get_Channel` override so it rides
channel 0) without touching the
buff list itself (`EntityBuffs.AddBuffNetwork` IL=35). The **receive** path is
`NetPackageAddRemoveBuff.ProcessPackage`, which on the server **re-broadcasts** the
package to observers and then applies it via `AddBuff`/`RemoveBuff` with
`netSync=false` (so applying does not re-emit). So the server is authoritative: it
applies locally and relays to observers.

**`BuffValue` wire format (`Write` IL=29 / `Read` IL=75):** `buffName` (string,
lowercased), `stackEffectMultiplier` (u8), `durationTicks` (u32),
`instigatorId` (i32), `buffFlags` (u8), `updateTicks` (u16), `instigatorPos`
(Vector3i). Reads: below version **2** the name is resolved from a legacy i32
hash by scanning `BuffManager.Buffs` keys (falling back to a plain lowercased
string); `updateTicks` is a byte at version 0, u16 later; `instigatorPos` only
from version **3** on; always ends with `cacheBuffClassPointer()`.

```mermaid
sequenceDiagram
  participant SRC as Instigator (server logic / item / trap)
  participant EB as EntityBuffs (server)
  participant PP as NetPackageAddRemoveBuff.ProcessPackage
  participant CL as Observing clients
  SRC->>EB: AddBuff(name, netSync=true, duration)
  EB->>EB: create BuffValue, apply effects
  EB->>EB: AddBuffNetwork -> Setup + SendPackage (channel 0, _range 192)
  EB->>PP: NetPackageAddRemoveBuff to server/observers
  PP->>CL: re-broadcast to observers
  PP->>PP: AddBuff / RemoveBuff (netSync=false, apply without re-emit)
  Note over EB: Tick expires it -> RemoveBuff(netSync=true) -> RemoveBuffNetwork sends the remove package
```

---

## 4. Dedicated relevance and residuals

- **Per-tick dedicated path:** every alive entity's `EntityBuffs.Tick` runs on the
  server; buff-driven stat changes are server-authoritative.
- **Residual / content:** `buffs.xml` effect definitions (data); the `MinEvent`
  action framework that triggers buffs from items/blocks/attacks is owned by
  [minevents.md](../content/minevents.md); `EntityStats` math.

---

## Network

Live buff replication uses `NetPackageEntityStatsBuff` (EntityBuffs.Write blob);
see [protocol-packages.md](../network/protocol-packages.md) section 6.16 and
[entity-stats.md](../entities/entity-stats.md) section 5.

## Related docs

| Doc | Role |
|---|---|
| [entity-ai.md](../entities/entity-ai.md) | The entity update that ticks buffs |
| [minevents.md](../content/minevents.md) | The MinEvent trigger/action framework that applies buffs |
| [server-lifecycle.md](../admin/server-lifecycle.md) | Player persistence (buffs saved with the profile) |
| [protocol-packages.md](../network/protocol-packages.md) | Buff add/remove packages on the wire |
| [full-surface.md](../meta/full-surface.md) | Whole-assembly map |

## Changelog

- **2026-12-21:** V3.5.0 b16: `EntityBuffs.AddBuff` gains trailing `String instigatorItemName` (IL=248); `AddBuffNetwork` (IL=35) passes it to `NetPackageAddRemoveBuff.Setup`; `RemoveBuffNetwork` passes null; `BuffValue.InstigatorItemName` field added; `MinEventActionAddBuff.Execute` is the only non-null source; `EntityPlayer.Kill` uses it for death cause. IL anchors in §3.
- **2026-12-21:** V3.5.0 b16 data delta: `buffPhysicianEuthanizer` reduced to
  feedback, new hidden `buffPhysicianEuthanized` applies the `Health` set
  `-25000` on the victim (`buffs.xml:3444`-`:3468`); `buffPlayerFallingDamage`
  uses damage type `falling` (`:4448`) and `action="Damage"` (`:4577`);
  `buffLegSprainedCHTrigger` (`:4646`) and `buffArmSprainedCHTrigger` (`:5135`)
  add the matching sprained buff to their `!HasBuff` lists.
- **2026-11-05:** V3.4.0 b10: the carry-capacity buff rows flatten to 96.
  `buffChickenNuggets` `base_add` 96 (buffs.xml:9623, b18: 48),
  `twitch_buffPackMule` `base_set` 96 (:16033, b18: 50), `buffDrugSteroids`
  `base_set` 96 (:9681, unchanged). The player-class baseline (`32`) and the
  `PackMule` and armor ladders are unchanged; see progression.md for the
  derived encumbrance arithmetic.
- **2026-08-11:** Buff IL re-verified: FriendlyFireCheck IL=2 (EntityAlive) / IL=77 (EntityPlayer), EntityBuffs.Tick IL=179, FireEvent IL=30, BuffClass.FireEvent IL=15, canRun IL=10, MinEventActionBase.CanExecute IL=10, removeBuff IL=4, get_DurationMax/get_InitialDurationMax IL=3, set_DurationMax IL=14, RemoveBuff IL=56, ModifyValue IL=35/39, SetCustomVar IL=130, GetCustomVar IL=10, AddCustomVar IL=8, SetCustomVarNetwork IL=33, IncrementCustomVar IL=8, HasCustomVar IL=5, CountCustomVars IL=4, EnumerateCustomVars IL=12, RemoveCustomVar IL=21, TrackCustomVar IL=39, SetBuff IL=17, UnPauseAll IL=19, ClearBuffClassLinks IL=21 (all exact).
- **2026-08-10:** Buff IL re-verified: BuffValue.DurationTick IL=27, Tick IL=13, BuffClass.Tick IL=15, get_DurationInSeconds IL=7, AddBuffNetwork IL=34 (exact).
- **2026-08-10:** EntityBuffs.HasImmunity IL=63 re-verified (exact).
- **2026-08-08:** BuffValue wire format: Write (IL=29) name/stack/duration/
  instigator/flags/updateTicks/pos; Read (IL=75) version gates (hash-name
  below 2, byte/u16 updateTicks, pos from 3) + class pointer cache.
- **2026-08-08:** Buff passive application: EntityBuffs.ModifyValue (IL=35)
  walks ActiveBuffs skipping paused; BuffClass.ModifyValue (IL=39) Remove skip,
  tag OR into MinEventContext, canRun gate, duration-as-level, stack multiplier
  only for StackType Effect (2).
- **2026-08-07:** EntityBuffs.AddBuff (IL=238): BuffStatus codes, electrical
  instigator swap, editor/gamestat 81/immunity/friendly-fire gates, StackType
  merge (Ignore/Replace/Duration/Effect), buffLegBroken achievement stat 15,
  DurationMax from duration or InitialDurationMax; AddBuffNetwork (IL=34)
  NetPackageAddRemoveBuff broadcast flags 192.
- **2026-08-07:** DurationInSeconds ticks/20; BuffClass.Tick DurationMax Finished.
- **2026-08-07:** EntityPlayer FriendlyFireCheck GameStats 23 modes; HasImmunity
  passive 197; AddBuff status 0..5; Tick MinEvent 0/1/2/3.
- **2026-08-07:** `BuffManager` global registry (AddBuff/GetBuff/Cleanup) from IL.
- **2026-07-28:** NetPackageEntityStatsBuff pointer.

- **2026-07-23:** Initial buff-system reversal (EntityBuffs tick, BuffValue lifecycle, tag/death removal, net sync) with state machines.

## EntityBuffs.SetCustomVar signature (V3.2.0 b9)

```
EntityBuffs::SetCustomVar(String _name, Single _value, Boolean _netSync,
                          CVarOperation _operation, Boolean _forceSendToClients)  IL=130
```

`CVarOperation` (0 set, 1 setvalue, 2 add, 3 subtract, 4 multiply, 5 divide,
6 percentadd, 7 percentsubtract) and the `_operation` parameter are not new; they
exist on V3.0.1 too. The trailing `_forceSendToClients` net-sync control flag is
the V3.2.0 addition, which took the method from IL 126 to IL 130.
*Anchor:* `il/full-v3.2.0/_global/EntityBuffs.il.txt:1180`.

**Readers:** `EntityBuffs.GetCustomVar(name)` (IL=10) =
`CVars.TryGetValue` (case-insensitive dict) else **0**; `GetCustomVarId(name)`
(IL=3) = `name.GetHashCode()` (cvar ids are .NET string hash codes, like
`EntityClass.FromString`). `AddCustomVar(name, value)` (IL=8) =
`SetCustomVar(name, value, netSync=true, Set, forceSend=false)`.

**Leaves over the cvar store:**

- `SetCustomVarNetwork(name, value, operation)` (IL=33) is the wire half of the
  system: it builds `NetPackageModifyCVar.Setup(parent, name, value, operation)`
  and either broadcasts it (channel **192**) when server or `SendToServer`
  otherwise; the value lands through the package's Process → `SetCustomVar`
  ([protocol-packages.md](../network/protocol-packages.md) `NetPackageModifyCVar`).
- `IncrementCustomVar(name, amount)` (IL=8) = `SetCustomVar(name, amount,
  true, add, false)`. `HasCustomVar` (IL=5) / `CountCustomVars` (IL=4) are
  `CVars.ContainsKey` / `Count`; `EnumerateCustomVars(search, startsWith)`
  (IL=12) is a filter iterator over the dictionary.
- `RemoveCustomVar(name)` (IL=21) removes from `CVars` and logs
  `CVar {name} was removed.` when the name is tracked; `TrackCustomVar(name,
  isTracked)` (IL=39) maintains the `TrackedCVars` debug set with console
  logging.
- `SetBuff(name, isAdd)` (IL=17) dispatches to `AddBuff(name, -1, true,
  false, -1f)` / `RemoveBuff(name, -1, true)`. `UnPauseAll` (IL=19) clears
  `Paused` on every active buff; `ClearBuffClassLinks` (IL=21) calls
  `BuffValue.ClearBuffClassLink` on each active buff.
