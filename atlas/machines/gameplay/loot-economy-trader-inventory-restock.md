# Trader inventory restock

Generated from [`data/gameplay/loot-economy-trader-inventory-restock.json`](../../data/gameplay/loot-economy-trader-inventory-restock.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

Trader stock restocks lazily when a player opens the trader: TraderInventoryRequested checks ResetInterval and elapsed world ticks, then either returns unchanged or snaps lastInventoryUpdate to a boundary, runs HandleFullReset and rebuilds the tier item groups.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/loot-economy-trader-inventory-restock)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 4 | 6 |  |

![Trader inventory restock](../../svg/gameplay/loot-economy-trader-inventory-restock.svg)

```mermaid
stateDiagram-v2
    state "Stocked" as s0
    state "Checking interval" as s1
    state "Restocking" as s2
    state "Unloaded" as s3
    [*] --> s0
    s0 --> s1: trader-opened
    s1 --> s0: reset-disabled [resetInterval ＜ 1]
    s1 --> s0: interval-not-elapsed
    s1 --> s2: interval-elapsed
    s2 --> s0
    s0 --> s3: trader-unloaded
    s3 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Stocked |  | initial | The trader inventory holds a full stock from the initial HandleFullReset or the last rebuild. |  |
| Checking interval |  | normal | TraderInventoryRequested compares ResetInterval and elapsed world time to decide whether stock is stale. |  |
| Restocking |  | normal | HandleFullReset clears PrimaryInventory and SpawnTierGroup rebuilds the trader item groups. |  |
| Unloaded |  | final | The trader or world unloaded and the restock machine no longer runs. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Stocked | trader-opened |  | Checking interval | Player opens the trader and the server runs TraderInventoryRequested to test the interval. |  | `TraderManager::TraderInventoryRequested` | [`docs/gameplay/loot-economy.md:149`](../../../docs/gameplay/loot-economy.md#L149) |
| 1 | Checking interval | reset-disabled | `resetInterval < 1` | Stocked | ResetInterval below 1 returns without restocking, covering traders and vending machines with no auto-reset. |  |  | [`docs/gameplay/loot-economy.md:150`](../../../docs/gameplay/loot-economy.md#L150) |
| 2 | Checking interval | interval-not-elapsed |  | Stocked | now minus lastInventoryUpdate is below ResetIntervalInTicks, so the inventory stays unchanged. |  |  | [`docs/gameplay/loot-economy.md:151`](../../../docs/gameplay/loot-economy.md#L151) |
| 3 | Checking interval | interval-elapsed |  | Restocking | The elapsed interval snaps lastInventoryUpdate to the interval boundary and starts the rebuild. |  |  | [`docs/gameplay/loot-economy.md:152`](../../../docs/gameplay/loot-economy.md#L152) |
| 4 | Restocking | automatic |  | Stocked | HandleFullReset clears PrimaryInventory and rebuilds each tier item group with TraderInfo.SpawnTierGroup. |  | `TraderManager::HandleFullReset` `TraderInfo::SpawnTierGroup` | [`docs/gameplay/loot-economy.md:153`](../../../docs/gameplay/loot-economy.md#L153) |
| 5 | Stocked | trader-unloaded |  | Unloaded | The trader or world unloads and leaves the restock state machine. |  |  | [`docs/gameplay/loot-economy.md:154`](../../../docs/gameplay/loot-economy.md#L154) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `trader-opened` | Player opens trader | A player opens the trader window and the server runs TraderInventoryRequested. |
| `reset-disabled` | ResetInterval below one | ResetInterval is below 1, so the trader or vending machine never restocks automatically. |
| `interval-not-elapsed` | Interval not elapsed | now minus lastInventoryUpdate is below ResetIntervalInTicks, so the stock stays unchanged. |
| `interval-elapsed` | Restock interval elapsed | Enough world time has passed since the last update and the restock rebuild begins. |
| `trader-unloaded` | Trader or world unloaded | The trader entity or world unloads and the inventory state machine ends. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `resetInterval` | input | int | 0 |  | Per-trader or global reset interval; values below 1 disable automatic restock and -1 gives an empty owned vending inventory. |
| `lastInventoryUpdate` | internal | int | 0 |  | World time of the previous restock; it is clamped to 1 when the clock runs backwards and snapped to the interval boundary on restock. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `TraderManager::TraderInventoryRequested` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TraderManager::HandleFullReset` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TraderInfo::SpawnTierGroup` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |

## Notes

- NPC traders use GlobalResetInterval or the per-trader resetInterval; system vending machines use VendingResetInterval or the per-trader value; player-owned vending machines use -1.
- If ResetInterval is -1, HandleFullReset produces an empty inventory because the owner stocks the machine.
