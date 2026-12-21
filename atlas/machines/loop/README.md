# loop state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

4 machines, 44 states, 47 transitions. 3 of 3 corpus documents ruled on.

## Hierarchy

- [Loop slice dispatcher](loop-overview.md) (dispatcher, level 1, 4 states)
  - [gmUpdate phases (A to J)](loop-gmupdate-phases.md) (sequence, level 2, 12 states)
  - [ModEvents lifecycle hooks](managers-modevents.md) (lifecycle, level 2, 16 states)
  - [UpdateTick branch and pipeline](loop-updatetick.md) (dispatcher, level 2, 12 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [gmUpdate phases (A to J)](loop-gmupdate-phases.md) | sequence | 2 | 12 | 12 | source | Each frame enters gmUpdate and runs ordered phases A to J. The dedicated server skips the client UI body, returns after the idle reset when the game has not started, and otherwise runs the sim tick through the save and epilogue phases. |
| [Loop slice dispatcher](loop-overview.md) | dispatcher | 1 | 4 | 6 | source | Slice dispatcher for loop: routes from idle into each loop state machine and returns to idle when that machine completes. |
| [ModEvents lifecycle hooks](managers-modevents.md) | lifecycle | 2 | 16 | 17 | source | The ModEvents static hook surface traces server startup through game start, world creation and running, with per-frame update hooks, player join and disconnect hooks, and the shutdown sequence. |
| [UpdateTick branch and pipeline](loop-updatetick.md) | dispatcher | 2 | 12 | 12 | source | GameManager.UpdateTick branches between a slice-only entity tick when the game timer is not ready and players are present, and the full tick pipeline that flushes, ticks entities and distributes network updates. |
