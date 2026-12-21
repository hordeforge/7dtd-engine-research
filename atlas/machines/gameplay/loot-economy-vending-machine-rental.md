# Vending machine rental lifecycle

Generated from [`data/gameplay/loot-economy-vending-machine-rental.json`](../../data/gameplay/loot-economy-vending-machine-rental.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

A TileEntityVendingMachine starts unowned, becomes rented for 30 in-game days when a player pays RentCost, can be renewed and stocked by its owner, expires when the rental term ends, and returns to unowned through ClearVendingMachine or ClearOwner.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/loot-economy-vending-machine-rental)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 4 | 6 |  |

![Vending machine rental lifecycle](../../svg/gameplay/loot-economy-vending-machine-rental.svg)

```mermaid
stateDiagram-v2
    state "Unowned" as s0
    state "Rented" as s1
    state "Expired" as s2
    state "Selling" as s3
    [*] --> s0
    s0 --> s1: rent
    s1 --> s1: renew-rent
    s1 --> s2: term-elapsed
    s2 --> s0: cleared
    s1 --> s3: stocks-items
    s3 --> s1: sold
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Unowned |  | initial | The vending machine has no ownerID and any eligible player may rent it. |  |
| Rented |  | normal | A player owns the machine until rentalEndDay and may renew the rental or stock it. |  |
| Expired |  | normal | currentDay is past rentalEndDay and the machine awaits clearing by ClearVendingMachine or ClearOwner. |  |
| Selling |  | normal | The owner has stocked items with per-item markup and other players can buy them. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Unowned | rent |  | Rented | Rent checks TraderInfo.Rentable and RentCost, removes currency, sets ownerID and sets rentalEndDay to day plus 30. |  | `TileEntityVendingMachine::Rent` | [`docs/gameplay/loot-economy.md:341`](../../../docs/gameplay/loot-economy.md#L341) |
| 1 | Rented | renew-rent |  | Rented | Re-renting by the owner adds another 30 in-game days to rentalEndDay. |  | `TileEntityVendingMachine::Rent` | [`docs/gameplay/loot-economy.md:342`](../../../docs/gameplay/loot-economy.md#L342) |
| 2 | Rented | term-elapsed |  | Expired | currentDay passes rentalEndDay when the rental term expires. |  |  | [`docs/gameplay/loot-economy.md:343`](../../../docs/gameplay/loot-economy.md#L343) |
| 3 | Expired | cleared |  | Unowned | ClearVendingMachine or ClearOwner releases ownership after expiry. |  | `TileEntityVendingMachine::ClearVendingMachine` `TileEntityVendingMachine::ClearOwner` | [`docs/gameplay/loot-economy.md:344`](../../../docs/gameplay/loot-economy.md#L344) |
| 4 | Rented | stocks-items |  | Selling | The owner stocks items and sets per-item Entry.Markup on the rented machine. |  |  | [`docs/gameplay/loot-economy.md:345`](../../../docs/gameplay/loot-economy.md#L345) |
| 5 | Selling | sold |  | Rented | Other players buy at the owner-priced rate and the machine remains in its rented cycle. |  |  | [`docs/gameplay/loot-economy.md:346`](../../../docs/gameplay/loot-economy.md#L346) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `rent` | Player rents machine | An unowned rentable machine is rented after the player pays the configured RentCost currency. |
| `renew-rent` | Owner renews rental | The owner rents the machine again and extends rentalEndDay by 30 in-game days. |
| `term-elapsed` | Rental term ended | currentDay passes rentalEndDay and the rental enters the expired state. |
| `cleared` | Machine cleared | ClearVendingMachine or ClearOwner releases the expired machine back to unowned. |
| `stocks-items` | Owner stocks items | The owner stocks items and sets a per-item Entry.Markup on the rented machine. |
| `sold` | Customer buys items | Other players buy items at the owner-priced rate while the machine stays rented. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `rentalEndDay` | internal | int | 0 |  | World day on which the rental ends; Rent sets day plus 30 and re-renting adds another 30. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `TileEntityVendingMachine::Rent` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TileEntityVendingMachine::ClearVendingMachine` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TileEntityVendingMachine::TryAutoBuy` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |
| `TileEntityVendingMachine::UpdateTick` | source | [`docs/gameplay/loot-economy.md`](../../../docs/gameplay/loot-economy.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- UpdateTick clears a rented owner-set machine once rentalEndDay is less than or equal to WorldTimeToDays(worldTime), while the diagram labels the expiry edge currentDay greater than rentalEndDay.

## Notes

- TryAutoBuy runs a simulated-customer restock driven by client open and a one-day re-entry; it is not drawn as a separate edge in the diagram.
- CanRent returns 0 when rentable, 1 for another owner, 2 for already renting a different machine, and 3 for insufficient currency.
