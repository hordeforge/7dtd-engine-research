# entities state machines

Generated. Do not edit.

[Atlas](../../README.md) · [Coverage](../../coverage.md)

10 machines, 72 states, 108 transitions. 9 of 9 corpus documents ruled on.

## Hierarchy

- [Entities slice dispatcher](entities-overview.md) (dispatcher, level 1, 10 states)
  - [Cross-package selection in chooseAction](uai-choose-action.md) (fsm, level 2, 7 states)
  - [Net interest package selection](closed-gaps-net-interest.md) (dispatcher, level 2, 7 states)
  - [OnUpdateEntity then OnUpdateLive AI gate](entity-ai-update-chain.md) (fsm, level 2, 11 states)
  - [Path request lifecycle](entity-ai-path-request.md) (lifecycle, level 2, 6 states)
  - [Smell and attraction](stealth-smell-smell-attraction.md) (fsm, level 2, 5 states)
  - [Stealth and detection](stealth-smell-stealth-detection.md) (fsm, level 2, 4 states)
  - [Survival over-time loop](entity-stats-survival-loop.md) (lifecycle, level 2, 7 states)
  - [The drone state machine](raycast-pathing-drone-state.md) (fsm, level 2, 8 states)
  - [updateAction and the ActionData flags](uai-task-lifecycle.md) (lifecycle, level 2, 7 states)

## All machines

| Machine | Kind | Level | States | Transitions | Evidence | Summary |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [Cross-package selection in chooseAction](uai-choose-action.md) | fsm | 2 | 7 | 9 | source | UAIBase.Update gates action choice behind the 0.2 second updateTimer, gathers entity and waypoint candidates, scores every package and action, then keeps or switches the running action before driving the current task. |
| [Entities slice dispatcher](entities-overview.md) | dispatcher | 1 | 10 | 18 | source | Slice dispatcher for entities: routes from idle into each entities state machine and returns to idle when that machine completes. |
| [Net interest package selection](closed-gaps-net-interest.md) | dispatcher | 2 | 7 | 6 | source | NetEntityDistributionEntry.updatePlayerList selects one replication package per tracked entity from encoded position and motion deltas, branching from delta evaluation to teleport, absolute pos/rot, relative movement, or velocity. |
| [OnUpdateEntity then OnUpdateLive AI gate](entity-ai-update-chain.md) | fsm | 2 | 11 | 17 | source | EntityAlive.OnUpdateLive applies the AI gates before updateTasks; passing gates enters the LOD decision subgraph, where distance picks FullAI, MidAI, or FarAI and path follow runs every update. |
| [Path request lifecycle](entity-ai-path-request.md) | lifecycle | 2 | 6 | 9 | source | An entity path request moves from NoPath through the ASPPathFinderThread queue to a computed path, or fails, then PathNavigate installs it and pathFollow advances the entity until arrival or noPath. |
| [Smell and attraction](stealth-smell-smell-attraction.md) | fsm | 2 | 5 | 6 | source | PlayerStealth.SmellTickServer grows a smell radius from carried items, bleeding, eating, and wetness, eases it toward a target, attracts nearby zombies, and fades the scent away when dropped or sheltered. |
| [Stealth and detection](stealth-smell-stealth-detection.md) | fsm | 2 | 4 | 7 | source | PlayerStealth.TickServer turns light level and decaying noise events into a stealth value, moving the player from Hidden through Noticeable and Detected to Alert as sleeper and zombie sensing reacts. |
| [Survival over-time loop](entity-stats-survival-loop.md) | lifecycle | 2 | 7 | 9 | source | PlayerEntityStats tick methods drain food and water over time, move through starving and health damage, and recover through eating, drinking, and well-fed health regeneration until death. |
| [The drone state machine](raycast-pathing-drone-state.md) | fsm | 2 | 8 | 17 | source | EntityDrone.SetState drives the junk drone through Idle, Follow, Sentry, Heal, Attack, Teleport, NoClip, and Shutdown on the updateState cadence, with Idle as the hub for orders and interrupts. |
| [updateAction and the ActionData flags](uai-task-lifecycle.md) | lifecycle | 2 | 7 | 10 | source | UAIBase.updateAction drives an action task list through Init, Start, per-pulse Update, Stop, and Reset, advancing TaskIndex one task per finished step until the last task clears Action or chooseAction preempts it. |
