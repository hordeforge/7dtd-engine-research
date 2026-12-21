# gmUpdate phases (A to J)

Generated from [`data/loop/loop-gmupdate-phases.json`](../../data/loop/loop-gmupdate-phases.json). Do not edit.

[Atlas](../../README.md) / [loop](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Loop slice dispatcher](loop-overview.md)

Each frame enters gmUpdate and runs ordered phases A to J. The dedicated server skips the client UI body, returns after the idle reset when the game has not started, and otherwise runs the sim tick through the save and epilogue phases.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/loop-gmupdate-phases)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| sequence | 2 (Feature) | 12 | 12 |  |

![gmUpdate phases (A to J)](../../svg/loop/loop-gmupdate-phases.svg)

```mermaid
stateDiagram-v2
    state "A. Prologue" as s0
    state "B. Manager chain" as s1
    state "C. Client UI and EAC" as s2
    state "D. Destroy queue" as s3
    state "E. Game started gate" as s4
    state "Idle reset" as s5
    state "F. Pre-sim" as s6
    state "G. Sim UpdateTick" as s7
    state "H. Post" as s8
    state "I. Save, GC and network" as s9
    state "J. Epilogue" as s10
    state "Frame complete" as s11
    [*] --> s0
    s0 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5: game-not-started
    s5 --> s11
    s4 --> s6: game-started
    s6 --> s7
    s7 --> s8
    s8 --> s9
    s9 --> s10
    s10 --> s11
    s11 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| A. Prologue |  | initial | Frame start work: time, pause, mod events, global actions, load and platform managers, and time-based setup. |  |
| B. Manager chain |  | normal | Null-checked chain of manager updates including quest, power, vehicle, drone, turret, faction and thread tasks. |  |
| C. Client UI and EAC |  | normal | Client-only UI, anticheat UI, cursor and FPS cap block. The dedicated server skips the body. |  |
| D. Destroy queue |  | normal | Monitor-locked GameObject destroy queue drained on unload bursts. |  |
| E. Game started gate |  | normal | Checks whether the game has started. If not, the frame resets the timer and returns. |  |
| Idle reset |  | normal | GameTimer.Reset path that ends the frame before any simulation when the game is not started. |  |
| F. Pre-sim |  | normal | Pre-simulation work: entity async manager, game timer, particles, TOD, audio, water, signs and chunk determine. |  |
| G. Sim UpdateTick |  | normal | The core simulation call, GameManager.UpdateTick, which drives world and entity ticking. |  |
| H. Post |  | normal | Post-tick work: ground alignment and chunk copy to Unity, with chunk copy skipped on dedicated. |  |
| I. Save, GC and network |  | normal | Provider update, save world state, name mapping, event prefabs, persistent player positions and gated GC collect. |  |
| J. Epilogue |  | normal | Frame epilogue: mod SGameUpdate event and GameObject pool maintenance. |  |
| Frame complete |  | final | The gmUpdate call returns for this Unity frame after either the idle exit or the epilogue. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | A. Prologue | automatic |  | B. Manager chain | After the prologue, gmUpdate enters the manager chain in phase B. |  |  | [`docs/loop/loop.md:117`](../../../docs/loop/loop.md#L117) |
| 1 | B. Manager chain | automatic |  | C. Client UI and EAC | After the manager chain, gmUpdate enters the client UI phase C block. |  |  | [`docs/loop/loop.md:118`](../../../docs/loop/loop.md#L118) |
| 2 | C. Client UI and EAC | automatic |  | D. Destroy queue | The dedicated server skips the phase C body and continues to the destroy queue. |  |  | [`docs/loop/loop.md:119`](../../../docs/loop/loop.md#L119) |
| 3 | D. Destroy queue | automatic |  | E. Game started gate | After draining the destroy queue, gmUpdate reaches the game-started gate. |  |  | [`docs/loop/loop.md:120`](../../../docs/loop/loop.md#L120) |
| 4 | E. Game started gate | game-not-started |  | Idle reset | When the game is not started, gmUpdate runs the idle timer reset and returns. |  |  | [`docs/loop/loop.md:121`](../../../docs/loop/loop.md#L121) |
| 5 | Idle reset | automatic |  | Frame complete | The idle reset path ends the frame without entering the simulation phases. |  |  | [`docs/loop/loop.md:122`](../../../docs/loop/loop.md#L122) |
| 6 | E. Game started gate | game-started |  | F. Pre-sim | When the game has started, gmUpdate proceeds into phase F pre-sim work. |  |  | [`docs/loop/loop.md:123`](../../../docs/loop/loop.md#L123) |
| 7 | F. Pre-sim | automatic |  | G. Sim UpdateTick | After pre-sim work, gmUpdate calls UpdateTick for the simulation core. |  |  | [`docs/loop/loop.md:124`](../../../docs/loop/loop.md#L124) |
| 8 | G. Sim UpdateTick | automatic |  | H. Post | When UpdateTick returns, gmUpdate runs the phase H post-tick work. |  |  | [`docs/loop/loop.md:125`](../../../docs/loop/loop.md#L125) |
| 9 | H. Post | automatic |  | I. Save, GC and network | After post-tick work, gmUpdate runs save, GC and network phase I. |  |  | [`docs/loop/loop.md:126`](../../../docs/loop/loop.md#L126) |
| 10 | I. Save, GC and network | automatic |  | J. Epilogue | After save and GC work, gmUpdate runs the phase J epilogue. |  |  | [`docs/loop/loop.md:127`](../../../docs/loop/loop.md#L127) |
| 11 | J. Epilogue | automatic |  | Frame complete | The epilogue ends gmUpdate for the current Unity frame. |  |  | [`docs/loop/loop.md:128`](../../../docs/loop/loop.md#L128) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `game-not-started` | Game not started | The game-started gate in phase E fails, so gmUpdate resets the game timer and exits the frame. |
| `game-started` | Game started | The game-started gate in phase E passes, so gmUpdate continues into the pre-sim and simulation phases. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `GameManager::gmUpdate` | source | [`docs/loop/loop.md`](../../../docs/loop/loop.md) |
| `GameManager::Update` | source | [`docs/loop/loop.md`](../../../docs/loop/loop.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- The gmUpdate prologue reports SUnityUpdate and the epilogue reports SGameUpdate through ModEvents.

## Notes

- Phase C body is skipped on a dedicated server, but the diagram keeps it on the main path.
- Measured live behavior confirms UpdateTick runs once per Unity frame while the full tick follows the internal 20 Hz game timer.
