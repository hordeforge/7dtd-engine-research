# Twitch integration (dedicated V3.5.0)

**Owns:** the server-relevant part of Twitch integration: how viewer-triggered
`TwitchAction`s and votes execute on the server (through the game-event system) and
sync to players.
**Not:** the Twitch connection itself (IRC / PubSub / OAuth), which the streaming
**client** hosts (residual); the Twitch Extension UI; `twitchevents.xml` content.
**Evidence:** `Twitch.*` IL (117 types; dump locally with `tools/src/DumpAll Twitch`,
git-ignored) and V3.5.0 `Platform.Kraken` IL. **Hub:** [`INDEX.md`](../INDEX.md). **Method:** [`re-methodology.md`](../meta/re-methodology.md).

Twitch integration is mostly client-hosted, but the **effects run on the server**
through already-documented systems, so this doc covers the server slice honestly
and points the connection details at the client residual.

---

## 1. Architecture and the client/server split

`TwitchManager` (singleton) drives the integration. On the **streamer's client** it
owns the Twitch connection: `TwitchIRCClient` (chat), `TwitchPubSub` (channel-point
redemptions), `TwitchAuthentication` (OAuth), and the Extension surface
(`ExtensionManager` / `ExtensionListener` / `ExtensionCommandPoller`). Viewers
trigger `TwitchAction`s (defined in `twitchevents.xml`, `TwitchActionsFromXml`)
directly or by voting (`TwitchVotingManager`, `TwitchVote`).

The **server** is gated by `ConnectionManager.IsServer`: it does not connect to
Twitch, but it validates and executes the resulting actions and schedules/syncs
votes. The action effects reuse the game-event interpreter
([game-events.md](../content/game-events.md)) and the systems it drives (spawning, buffs,
items, weather).

```mermaid
flowchart LR
  V[Twitch viewers] --> C[Streamer client: TwitchManager<br/>IRC / PubSub / OAuth]
  C -->|action / vote request| NP[NetPackageGameEventRequest<br/>NetPackageTwitchVoteScheduling]
  NP --> S[Server: validate + IsServer gate]
  S --> GE[GameEventManager.HandleAction]
  GE --> EFF[effect: spawn / buff / item / weather<br/>game-events.md, spawning.md, buffs.md]
  S -->|NetPackageGameEventResponse| ALL[all clients: apply + notify]
```

---

## 2. Voting and action execution (state machine)

For voting integrations, the server schedules a vote window
(`NetPackageTwitchVoteScheduling`), viewers vote through the client, and the
winning `TwitchAction` is executed as a game event.

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Scheduled: server schedules vote (NetPackageTwitchVoteScheduling)
  Scheduled --> Voting: viewers vote via client (TwitchVotingManager)
  Voting --> Resolved: window closes -> winning TwitchAction chosen
  Resolved --> Execute: GameEventManager.HandleAction (game-events.md)
  Execute --> Effect: spawn / buff / item / weather effect on the server
  Effect --> Cooldown: ActionCooldownModifier gates the next action
  Cooldown --> Idle
  Idle --> Execute: direct (non-vote) redemption -> HandleAction
```

`AllowActions`, `ActionCooldownModifier`, `UseProgression` / `HighestGameStage`
(action difficulty scaling), and `IntegrationSetting` tune what viewers may do and
how strong it is. Because the effect path is the game-event system, a Twitch action
is just another `HandleAction` caller alongside quests and challenges.

**Server vote queue (`TwitchVoteScheduler`, server singleton):** the
dedicated host's vote-window FIFO (`votingParticipants` list +
`nextVoteTime`). `NetPackageTwitchVoteScheduling.ProcessPackage` (IL=16)
registers the sender on the server
(`TwitchVoteScheduler.Current.AddParticipant(sender.entityId)`, IL=10
dedupes) and asks `VotingManager.RequestApprovedToStart()` on the client.
The scheduler's `Update` (IL=68) requires a live world with players, counts
`nextVoteTime` down, and when a participant is due (windows spaced **3** s
apart) either starts the host vote (`RequestApprovedToStart` when the first
participant is the primary player) or broadcasts a fresh
`NetPackageTwitchVoteScheduling` on channel **192** to that participant,
then dequeues it. Vote configuration data: `TwitchVotePreset` (`Name`,
`IsDefault`, `IsEmpty`, `Title`, `Description`, `BossVoteSettings`) and
`TwitchRandomActionGroup` (`Name`, `RandomCount`, the random-action pick set)
are the parsed `twitchevents.xml` records `TwitchVotingManager` and
`TwitchManager` consult when a vote window opens. The registry that holds
them is the `TwitchActionManager` singleton (`TwitchActions` +
`TwitchVotes` dicts, `CategoryList`), populated by `TwitchActionsFromXml`
and read by `TwitchManager` for action lookup during execution.

**Server access gate (`NetPackageTwitchAccess`, ProcessPackage IL=55):**
the client asks the server whether its Twitch integration may run; the
server computes `allowed = !(AdminUsers.GetUserPermissionLevel(sender) >
GamePrefs 211)` and replies `Setup(allowed)` to that sender on channel
192. The client applies it: allowed -> `GameEventManager.
HandleGameEventAccessApproved()` (Twitch actions unlock), denied ->
`Misc/password_fail` head sound + `TwitchManager.DeniedPermission()`.

**`EntityPlayer` Twitch hooks:** `HandleTwitchActionsTempEnabled(newState)`
(IL=8) applies the new `TwitchActionsStates` only while a temporary state is
active; `HasTwitchMember` (IL=9) is `Party?.HasTwitchMember() ?? false`;
`HasTwitchVoteLockMember` (IL=9) is `Party?.HasTwitchVoteLock()` - the
per-player gates that couple Twitch action availability to party
composition.

**Twitch requirement gates (`BaseTwitchRequirement` family):** actions and
votes each carry a `List<BaseTwitchRequirement>` filled by
`TwitchActionsFromXml.ParseRequirement(XElement)` (IL=83): reflection on
`Twitch.TwitchRequirement{ClassName}` (and the `TwitchVoteRequirement{...}`
mirror for votes), cast to `BaseTwitchRequirement`, then `ParseProperties` +
`Init`. The base contract: `ParseProperties` (IL=14) stores the element's
`DynamicProperties` and parses the two shared props `invert` / `hide_action`
into `Invert` / `HideAction`; `Init()` delegates to the virtual `OnInit()`;
`CanPerform(Entity)` defaults to true. Two consumers gate on the list:
`TwitchAction.CheckAllowed()` (IL=34) and `TwitchAction.IsReady(manager)`
(IL=308) walk `TwitchRequirements`; a requirement with `HideAction` only
hides the action from the Twitch client UI when
`CanPerform(TwitchManager.LocalPlayer)` is false, while a plain requirement
blocks readiness/queueing the same way (the `LocalPlayer` is the Twitch
client's player, so this is the UI-side gate; execution stays server-side).
`BaseTwitchOperationRequirement` adds an `operation` field (the
`OperationTypes` enum, `ParseEnum` from the `operation` prop) with abstract
`LeftSide` / `RightSide` float providers and a `stringComparison` for string
sides; `BaseTwitchVoteOperationRequirement.CanPerform(player)` (IL=48)
compares the two sides with the operation via an 18-target switch (6
operations, 3 aliases each: equal, not-equal, less, greater, less-or-equal,
greater-or-equal). Concrete action requirements: `TwitchRequirementHasBuff`
(`buff` name split on `,` in `OnInit`, all must be active in `CanPerform`),
`TwitchRequirementHasProgression` (skill-tree perk points as
`LeftSide`/`RightSide`), `TwitchRequirementIsNight`
(`!World.IsDaytime()`, inverted by the `invert` flag), and
`TwitchRequirementSandboxBool` (reads `SandboxOptions.SandboxOptionManager.
GetBool` with the invert XOR) while `TwitchRequirementSandboxFloat` and
`TwitchRequirementSandboxInt` are
operation requirements comparing two sandbox values via `LeftSide` /
`RightSide`; the vote mirrors `BaseTwitchVoteRequirement` and its concrete
`TwitchVoteRequirementHasBuff` / `TwitchVoteRequirementHasProgression` /
`TwitchVoteRequirementIsNight` gate `TwitchVote` the same way.

**Pimp-pot and blood-moon bookkeeping (server fields):** `AddToPot(amount)`
/ `AddToBitPot(amount)` (IL=23 each) add to `RewardPot` / `BitPot`
(clamped at 0) and track `LeaderboardStats.LargestPimpPot` /
`LargestBitPot`; `SetPot` / `SetBitPot` (IL=28 each) clamp, store, and
announce the new balance through `ircClient.SendChannelMessage` using the
`chatOutput_PimpPotBalance` / `chatOutput_BitPotBalance` templates.
`SetupBloodMoonData` (IL=23) reads `GameStats` 42 (blood-moon day),
`CalcDuskDawnHours`, and sets `BMCooldownStart = dusk -
CurrentCooldownPreset.BMStartOffset`, `BMCooldownEnd = dawn +
BMEndOffset`; `WithinBloodMoonPeriod` (IL=33) is true while
`day == nextBMDay && hour >= BMCooldownStart` or
`day == currentBMDayEnd && hour < BMCooldownEnd` (the action cooldown
window around the horde). `AddKillToLeaderboard(username, color)` (IL=44)
increments the entry's `Kills` or appends `TwitchLeaderboardEntry(name,
color, 1)`. Cooldown config records (parsed from `twitchevents.xml`):
`CooldownPreset` (`Name`, `Title`, `CooldownType`, `CooldownFillMax`,
`StartCooldownTime`, `AfterDeathCooldownTime`, `BMStartOffset` /
`BMEndOffset`, plus `CooldownMaxEntries` of `TwitchCooldownEntry`
per game-stage band with `CooldownMax` / `CooldownTime`), and
`TwitchActionCooldownModifier` (`CategoryName` / `ActionName`,
`ValueModifierTypes Modifier`, `Value`) are applied by
`TwitchActionPreset.HandleCooldowns` per action.

**`TwitchManager.Update` (IL=1585) init-state machine + running loop:** the
manager's frame peer runs only with a live world and players. It is a
`switch` over `InitState` (9 targets): state 0 subscribes
`GameEventAccessApproved` and loads viewer data; states 2 / 4 are
login-timeout guards (`updateTime` countdown, then
`StopTwitchIntegration` + `Twitch: login failed in {state} state` warning
and a jump to state 10); state 5 checks the OAuth credentials and drives
the IRC connect; state 8 finalizes (`SetupTwitchCommands`, resolves
`LocalPlayer`, `RefreshPartyInfo`, seeds `HighestGameStage`). The common
tail (the default target) is the running loop: poll
`ExtensionManager.HasCommand`/`GetCommand` -> `HandleExtensionMessage`,
`ircClient.Update` + `AvailableMessage`/`ReadMessage` -> `HandleMessage`,
`ViewerData.Update`, then reconcile `LiveActionEntries` backwards
(removing `ReadyForRemove` entries, flagging `CooldownBlocked`) and prune
null `actionSpawnLiveList` entries; the cooldown/leaderboard/blood-moon
preset work shows up as `TwitchActionPreset.HandleCooldowns`,
`TwitchLeaderboardStats.UpdateStats` and the `BMCooldown*` fields. On a
dedicated host without Twitch configured the machine stalls in the init
states, which is the [managers.md](../loop/managers.md) "waste if constructed without Twitch"
note.

**Viewer-points ledger (`TwitchViewerData`, server-side with Twitch
configured):** the `Dictionary<string, ViewerEntry>` registry keyed by
username (`ViewerEntry` carries `StandardPoints` / `SpecialPoints` floats,
sub-tier point values, and a display name). Commands and event entries spend
into it: `TwitchCommandAddPoints` / `TwitchCommandAddSpecialPoints` /
`TwitchCommandAddBitCredit` (`AddCredit`), `BaseTwitchEventEntry` credits
participants via `AddPointsAll`, and refunds go through
`ReimburseAction(username, amount, action)`. Query/flow surface:
`HasPointsForAction` (affordability), `GetPointTotals`, `GetRandomActiveViewer`
(action targeting), `MoveStandardToSpecialPoints`, `ResetAllPoints` /
`ResetAllSpecialPoints` / `ResetAllStandardPoints`, the per-second
`PointRate`, and `AddGiftSubEntry` / `GetGiftSubTierPoints` / `GetSubTierPoints`
(sub-tier credit). Persistence: `TwitchManager` saves via `Write` /
`WriteSpecial` and loads versioned via `Read(reader, version)` over
`SdFile` streams, plus `WriteExport` / `LoadExport` (a user-facing points
export) and `SetupLocalization`.

**Action-queue records (`TwitchActionEntry` / `TwitchActionHistoryEntry`):**
`TwitchActionEntry` is the live queued action (viewer `UserName`, `Target`
`EntityPlayer`, the `TwitchAction`; `get_ActionCost` = the action's
`CurrentCost`). `SetupHistoryEntry(viewerEntry)` (IL=41) snapshots it into a
`TwitchActionHistoryEntry` (user name, viewer `UserColor`, the target's
entity name, the action). The history record drives refund/retry:
`CanRefund` (IL=19, `PointsSpent > 0` and the `EntryState` not terminal),
`Refund` (IL=26) calls `TwitchManager.ViewerData.ReimburseAction(UserName,
PointsSpent, Action)` plus a purchase sound, `CanRetry` / `Retry` re-queue a
failed action, and `IsValid` / `IsRefunded` plus the `HistoryType` /
`Title` / `Description` / `Command` surface back the UI. The field-only
`TwitchActionCooldownAddition` (`ActionName`, `CooldownTime`, `IsAction`) is
the per-action cooldown modifier record appended by `TwitchAction.SetQueued`
when the manager's cooldown preset adds delays. Spawn bookkeeping:
`TwitchSpawnedEntityEntry` (`SpawnedEntity`, `SpawnedEntityID`, plus the
originating `Action` / `Event` / `Vote` / `RespawnEntry`) and the
countdown-bearing `TwitchRecentlyRemovedEntityEntry` (adds `TimeRemaining`)
are the records of `TwitchManager`'s action-spawn list, pruned each frame as
the manager's running loop reconciles `LiveActionEntries`; the originating
records are `TwitchEventActionEntry`, `TwitchVoteEntry` and
`TwitchRespawnEntry`.

---

## 3. Twitch Drops and the Kraken backend (V3.5.0)

Twitch **Drops** are cosmetic armors, not Twitch actions. Both V3.4.0 and
V3.5.0 ship the drop items in the `Twitch_Drops` block of `items.xml` (V3.5.0
line 18559): `armorPimpHatBlueHelmet` (`:18562`), `armorPimpHatPurpleHelmet`
(`:18582`), `armorWatcherOutfit` (`:18642`), `armorMoPowerHelmet` (`:18730`)
and `armorMoPowerOutfit` (`:18748`). They are `CreativeMode="None"`
`armorDLCMaster` rows with `@:TwitchDrops/...` prefabs, byte-identical between
the two builds. Their DLL-side entitlement data also pre-existed:
`EntitlementSetEnum` Twitch values 20-32, the 13 `TwitchDrops/...` prefixes in
`EntitlementAddressablesMaps`, and the `CosmeticSets` Twitch entries (ids
1012-1017, added to the `Equipment.SetupCosmeticMapping` map at startup).
`twitch.xml` and `twitch_events.xml` are byte-identical, and the Twitch entries
in `buffs.xml`, `Localization.csv` and `serverconfig.xml` are unchanged; no
data file carries a drop-grant row.

**New account backend.** V3.5.0 adds the `Platform.Kraken` namespace in
`Assembly-CSharp.dll` (`Api`, `User`, `Factory`, login ticket providers), the
new managed assemblies `7DaysToDieServer_Data/Managed/BhvrKraken.dll` (23552 B)
and `BhvrKrakenHttpClient.dll` (1836544 B), `EPlatformIdentifier.Kraken = 8`,
and `backendplatform=Kraken` in `platform.cfg`. These are account and
entitlement services; the install has no data grant list for the past drops.
The changelog's "granted to all linked players" is therefore an external
backend/entitlement operation, **inferred** from the absence of any data or
managed default-entitlement row (the client/backend side was not decoded).

**What a dedicated server sees.** `Platform.Kraken.Factory.CreateInstances`
(IL=10, `il/full-v3.5.0/Platform.Kraken/Factory.il.txt`) starts with
`call GameManager::get_IsDedicatedServer()`, branches on false, and returns on
a dedicated server, so the server does not instantiate `Platform.Kraken.Api`
or `Platform.Kraken.User`. The `BhvrKraken` assemblies are present and
referenced (`GameEntrypoint` calls `KrakenHealthService` setup), but the Kraken
platform implementation is guarded off. The server still loads the cosmetic
item rows and the `Equipment`/`CosmeticSets` id map
([sdcs-character-gear.md](../content/sdcs-character-gear.md) §9.2); it
resolves cosmetic ids from equipment blobs and does not validate entitlement
ownership. So a newly granted Twitch drop is cosmetic item data and a
client-side entitlement/cosmetic id, not a server config or data grant. What
the server does not see: the account link, the grant list, or any new
entitlement state.

**Kraken account identity and login tickets (client-only).**
`Platform.Kraken.UserIdentifierKraken` extends `PlatformUserIdentifierAbs`:
`PlatformIdentifier` returns 8 (`EPlatformIdentifier.Kraken`),
`PlatformIdentifierString` is `PlatformManager.PlatformStringFromEnum(8)`,
`ReadablePlatformUserIdentifier` is the Kraken id, and `CombinedString` is the
platform token plus `_` plus the Kraken id. `DecodeTicket` throws
`NotImplementedException`, and `Equals` compares the readable id of another
`UserIdentifierKraken`. Login tickets come from
`Platform.Kraken.LoginTicketProviders`: the `IKrakenLoginTicketProvider`
interface (with nested `AuthTicketDelegate`) and `SteamLoginTicketProvider`,
`PsnLoginTicketProvider` and `XblLoginTicketProvider`. `Platform.Kraken.User`'s
static constructor registers them in a dictionary keyed by
`EPlatformIdentifier` (Steam, PSN, XBL). `RetrieveAuthTicket` calls
`PlatformManager.NativePlatform.User.GetLoginTicketForWebApi`, then forwards the
string ticket: Steam passes service identity `7DTD_KRAKEN`, PSN passes an empty
identity, and XBL splits the returned `XBL3.0 x=...;...` string on `;` and puts
the hash part in a `LoginData` dictionary under `User_Hash`. Because the Kraken
user exists only on the client, these providers do not run on a dedicated
server.

---

## 4. Dedicated relevance and residuals

- **Server slice (dedicated path):** action/vote validation, `IsServer` gating,
  `GameEventManager.HandleAction` execution, and the `NetPackageGameEvent*` /
  `NetPackageTwitchVoteScheduling` sync all run on the server.
- **Residual (client / external):** the Twitch IRC / PubSub / OAuth connection and
  the Extension surface are hosted by the streamer's client and the Twitch backend;
  `twitchevents.xml` is content. Twitch Drops grants ride the external Kraken
  account backend, which the dedicated server does not instantiate.

---

## Related docs

| Doc | Role |
|---|---|
| [game-events.md](../content/game-events.md) | The interpreter that executes Twitch actions |
| [spawning.md](../gameplay/spawning.md) | Spawn effects triggered by Twitch actions |
| [buffs.md](../gameplay/buffs.md) | Buff effects triggered by Twitch actions |
| [full-surface.md](../meta/full-surface.md) | Whole-assembly map |

## Changelog

- **2026-12-21:** V3.5.0 b16: Twitch Drops are seen on a dedicated server as
  pre-existing cosmetic item rows and cosmetic ids; the grant rides the new
  `Platform.Kraken` account backend (`BhvrKraken.dll`,
  `BhvrKrakenHttpClient.dll`, `platform.cfg` `backendplatform=Kraken`), which
  `Platform.Kraken.Factory.CreateInstances` (IL=10) skips on dedicated.
- **2026-08-11:** Twitch IL re-verified: NetPackageTwitchVoteScheduling.ProcessPackage IL=16, TwitchVoteScheduler.AddParticipant IL=10 / Update IL=68, NetPackageTwitchAccess.ProcessPackage IL=55, HandleTwitchActionsTempEnabled IL=8, HasTwitchMember IL=9, HasTwitchVoteLockMember IL=9, ParseRequirement IL=83, BaseTwitchRequirement.ParseProperties IL=14, CheckAllowed IL=34, IsReady IL=308, BaseTwitchVoteOperationRequirement.CanPerform IL=48, AddToBitPot IL=23, SetPot/SetBitPot IL=28, SetupBloodMoonData IL=23, WithinBloodMoonPeriod IL=33, AddKillToLeaderboard IL=44, TwitchManager.Update IL=1585, SetupHistoryEntry IL=41, CanRefund IL=19, Refund IL=26 (exact).
- **2026-08-10:** Twitch IL re-verified: NetPackageTwitchAccess.ProcessPackage IL=55, TwitchAction.CheckAllowed IL=34, TwitchActionsFromXml.ParseRequirement IL=83 (exact).
- **2026-08-10:** Twitch IL sizes re-verified: NetPackageTwitchVoteScheduling.ProcessPackage IL=16, TwitchVoteScheduler.Update IL=68 (exact).
- **2026-08-08:** Vote/cooldown config records (TwitchVotePreset, TwitchRandomActionGroup, CooldownPreset/TwitchCooldownEntry, TwitchActionCooldownModifier), TwitchActionManager registry, spawn-entry records (TwitchSpawnedEntityEntry/TwitchRecentlyRemovedEntityEntry + originating event/vote/respawn records); 15 server records moved out of the OOS client-driven list.
- **2026-08-08:** Twitch requirement gates (BaseTwitchRequirement family + vote mirrors), TwitchViewerData points ledger, TwitchActionEntry/TwitchActionHistoryEntry queue records.
- **2026-07-23:** Initial Twitch-integration reversal (server action/vote execution via game events, client-hosted connection residual) with state machines.
