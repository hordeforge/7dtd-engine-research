# meta state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

3 machines, 22 states, 30 transitions. 13 of 13 corpus documents ruled on.

## Hierarchy

- [7 Days to Die dedicated server](dedicated-server.md) (dispatcher, level 0, 10 states)
  - [Meta slice dispatcher](meta-overview.md) (dispatcher, level 1, 2 states)
    - [Dedicated server boot to first tick](architecture-map-boot.md) (lifecycle, level 2, 10 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [7 Days to Die dedicated server](dedicated-server.md) | dispatcher | 0 | 10 | 18 | source | Top-level dedicated-server dispatcher: routes from idle into each slice overview machine and returns to idle when that overview completes. |
| [Dedicated server boot to first tick](architecture-map-boot.md) | lifecycle | 2 | 10 | 10 | source | Whole-system boot path from GameManager.StartGame through the EAC advisory, XML and mod config loading, world load, server advertisement and game state init, then the frame loop until shutdown saves and cleans up. |
| [Meta slice dispatcher](meta-overview.md) | dispatcher | 1 | 2 | 2 | source | Slice dispatcher for meta: routes from idle into each meta state machine and returns to idle when that machine completes. |
