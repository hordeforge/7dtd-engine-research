# Trader open hours and physical area

Generated from [`data/gameplay/loot-economy-trader-open-hours.json`](../../data/gameplay/loot-economy-trader-open-hours.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

EntityTrader.OnUpdateLive samples TraderInfo.IsOpen and IsWarningTime against worldTime mod 24000 and drives TraderArea warning and closed states, teleporting players out when the close time arrives and reopening at open time.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/loot-economy-trader-open-hours)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 3 | 5 |  |

![Trader open hours and physical area](../../svg/gameplay/loot-economy-trader-open-hours.svg)

```mermaid
stateDiagram-v2
    state "Open" as s0
    state "Warning" as s1
    state "Closed" as s2
    [*] --> s0
    s0 --> s1: warning-time
    s1 --> s1: warning-sound
    s1 --> s2: close-time
    s2 --> s0: open-time
    s0 --> s0: gating-bypassed
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Open |  | initial | open is less than or equal to worldTime mod 24000 and less than close; the trader serves customers. |  |
| Warning |  | normal | The closing mark is approaching; the warning sound plays once while the trader is still open. |  |
| Closed |  | normal | The trader area is closed, players are teleported out of the protect area, and trading waits for open time. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Open | warning-time |  | Warning | OnUpdateLive sees IsWarningTime as the in-game clock approaches CloseTime. |  | `TraderInfo::get_IsWarningTime` `TraderArea::HandleWarning` | [`docs/gameplay/loot-economy.md:223`](../../../docs/gameplay/loot-economy.md#L223) |
| 1 | Warning | warning-sound |  | Warning | The approaching-close warning voice and sound play once and set warningPlayed. | `warningPlayed = 1` |  | [`docs/gameplay/loot-economy.md:224`](../../../docs/gameplay/loot-economy.md#L224) |
| 2 | Warning | close-time |  | Closed | Reaching CloseTime sets TraderArea.SetClosed true and teleports players out of the protect area. |  | `TraderArea::SetClosed` | [`docs/gameplay/loot-economy.md:225`](../../../docs/gameplay/loot-economy.md#L225) |
| 3 | Closed | open-time |  | Open | Reaching OpenTime sets TraderArea.SetClosed false and the trader serves again. |  | `TraderArea::SetClosed` | [`docs/gameplay/loot-economy.md:226`](../../../docs/gameplay/loot-economy.md#L226) |
| 4 | Open | gating-bypassed |  | Open | AlwaysOpen preset, UseOpenHours false or trader area gating keeps the trader open regardless of the clock. |  | `TraderInfo::get_IsOpen` | [`docs/gameplay/loot-economy.md:227`](../../../docs/gameplay/loot-economy.md#L227) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `warning-time` | Approaching close time | TraderInfo.IsWarningTime becomes true as worldTime mod 24000 nears the close mark. |
| `warning-sound` | Warning sound played | The warning voice and sound play once and warningPlayed becomes true. |
| `close-time` | Close time reached | The in-game clock reaches the close time and the trader area closes. |
| `open-time` | Open time reached | The in-game clock reaches the open time and the trader area reopens. |
| `gating-bypassed` | Open hours bypassed | AlwaysOpen preset, UseOpenHours false or trader area gating keeps the trader open regardless of the clock. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `warningPlayed` | internal | bool | 0 |  | Set once the approaching-close warning voice and sound have played for the current open cycle. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `TraderInfo::get_IsOpen` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TraderInfo::get_IsWarningTime` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `EntityTrader::OnUpdateLive` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TraderArea::SetClosed` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TraderArea::HandleWarning` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |

## Notes

- The diagram note says the OnlyClosedOnBM preset is open every day except GameStats.BloodMoonDay; it adds no separate transition in the diagram.
- Per-player trade sessions use EntityTrader.TraderWindowState Dialog(0), Trade(1), QuestComplete(2), Close(3) independently of open hours.
