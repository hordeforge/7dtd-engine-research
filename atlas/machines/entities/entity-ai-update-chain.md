# OnUpdateEntity then OnUpdateLive AI gate

Generated from [`data/entities/entity-ai-update-chain.json`](../../data/entities/entity-ai-update-chain.json). Do not edit.

[Atlas](../../README.md) / [entities](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Entities slice dispatcher](entities-overview.md)

EntityAlive.OnUpdateLive applies the AI gates before updateTasks; passing gates enters the LOD decision subgraph, where distance picks FullAI, MidAI, or FarAI and path follow runs every update.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/entity-ai-update-chain)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| fsm | 2 (Feature) | 11 | 17 | `aiActiveScale and aiActiveDelay` |

![OnUpdateEntity then OnUpdateLive AI gate](../../svg/entities/entity-ai-update-chain.svg)

```mermaid
stateDiagram-v2
    state "OnUpdateLive" as s0
    state "AI skipped" as s1
    state "UpdateTasks" as s2
    state "LOD check" as s3
    state "Full AI" as s4
    state "Mid AI" as s5
    state "Far AI" as s6
    state "Decision tick" as s7
    state "EAI or UAI decision" as s8
    state "Always navigation" as s9
    state "Path and move" as s10
    [*] --> s0
    s0 --> s1: gate-attached
    s0 --> s1: gate-remote-no-ai
    s0 --> s1: gate-dead-or-client
    s0 --> s1: gate-no-hai
    s0 --> s2: gates-pass
    s2 --> s3
    s3 --> s4: lod-full
    s3 --> s5: lod-mid
    s3 --> s6: lod-far
    s4 --> s7: decision-delay
    s5 --> s7: delay-scaled
    s6 --> s7: delay-scaled
    s7 --> s8: run-decision
    s4 --> s9: nav-every-update
    s5 --> s9: nav-every-update
    s6 --> s9: nav-every-update
    s9 --> s10: apply-path-nav
    s1 --> [*]
    s8 --> [*]
    s10 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| OnUpdateLive |  | initial | EntityAlive.OnUpdateLive runs the AI gates before calling updateTasks. |  |
| AI skipped |  | final | At least one gate fails and updateTasks does not run this tick. |  |
| UpdateTasks |  | normal | All gates pass and updateTasks enters the LOD and navigation block. |  |
| LOD check |  | normal | The entity's closest-player distance selects the aiActiveScale band. |  |
| Full AI |  | normal | Distance band 1.0; the decision countdown decrements by 1.0 each tick. |  |
| Mid AI |  | normal | Distance band 0.3; the decision countdown decrements by 0.3 each tick. |  |
| Far AI |  | normal | Distance band 0.1; the decision countdown decrements by 0.1 each tick. |  |
| Decision tick |  | normal | The aiActiveDelay gate fired and the AI decision call is issued. |  |
| EAI or UAI decision |  | final | EAIManager.Update runs classic tasks or UAIBase.Update runs utility packages. |  |
| Always navigation |  | normal | Path apply and navigation run on every updateTasks invocation regardless of the decision delay. |  |
| Path and move |  | final | GetPath, navigator update, move helper, and look helper complete the updateTasks call. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | OnUpdateLive | gate-attached |  | AI skipped | AttachedToEntity is set, so the AI branch is skipped. |  |  | [`docs/entities/entity-ai.md:263`](../../../docs/entities/entity-ai.md#L263) |
| 1 | OnUpdateLive | gate-remote-no-ai |  | AI skipped | The entity is remote without an AI branch, so AI is skipped. |  |  | [`docs/entities/entity-ai.md:264`](../../../docs/entities/entity-ai.md#L264) |
| 2 | OnUpdateLive | gate-dead-or-client |  | AI skipped | The entity is dead or client controlled, so updateTasks is skipped. |  |  | [`docs/entities/entity-ai.md:265`](../../../docs/entities/entity-ai.md#L265) |
| 3 | OnUpdateLive | gate-no-hai |  | AI skipped | hasAI is false, so updateTasks is skipped. |  |  | [`docs/entities/entity-ai.md:266`](../../../docs/entities/entity-ai.md#L266) |
| 4 | OnUpdateLive | gates-pass |  | UpdateTasks | All gates pass and updateTasks is called. |  |  | [`docs/entities/entity-ai.md:267`](../../../docs/entities/entity-ai.md#L267) |
| 5 | UpdateTasks | automatic |  | LOD check | updateTasks enters the nested LOD check state. |  |  | [`docs/entities/entity-ai.md:270`](../../../docs/entities/entity-ai.md#L270) |
| 6 | LOD check | lod-full |  | Full AI | Distance squared under 64 gives scale 1.0 and FullAI. |  |  | [`docs/entities/entity-ai.md:271`](../../../docs/entities/entity-ai.md#L271) |
| 7 | LOD check | lod-mid |  | Mid AI | Distance squared under 225 gives scale 0.3 and MidAI. |  |  | [`docs/entities/entity-ai.md:272`](../../../docs/entities/entity-ai.md#L272) |
| 8 | LOD check | lod-far |  | Far AI | Any farther entity gets scale 0.1 and FarAI. |  |  | [`docs/entities/entity-ai.md:273`](../../../docs/entities/entity-ai.md#L273) |
| 9 | Full AI | decision-delay |  | Decision tick | At full scale aiActiveDelay elapsed, so the decision call is due. |  |  | [`docs/entities/entity-ai.md:274`](../../../docs/entities/entity-ai.md#L274) |
| 10 | Mid AI | delay-scaled |  | Decision tick | At mid scale the decreased aiActiveDelay elapsed. |  |  | [`docs/entities/entity-ai.md:275`](../../../docs/entities/entity-ai.md#L275) |
| 11 | Far AI | delay-scaled |  | Decision tick | At far scale the decreased aiActiveDelay elapsed. |  |  | [`docs/entities/entity-ai.md:276`](../../../docs/entities/entity-ai.md#L276) |
| 12 | Decision tick | run-decision |  | EAI or UAI decision | The decision tick runs EAIManager.Update or UAIBase.Update. |  |  | [`docs/entities/entity-ai.md:277`](../../../docs/entities/entity-ai.md#L277) |
| 13 | Full AI | nav-every-update |  | Always navigation | FullAI still runs the always-on navigation path on every updateTasks. |  |  | [`docs/entities/entity-ai.md:278`](../../../docs/entities/entity-ai.md#L278) |
| 14 | Mid AI | nav-every-update |  | Always navigation | MidAI runs the always-on navigation path on every updateTasks. |  |  | [`docs/entities/entity-ai.md:279`](../../../docs/entities/entity-ai.md#L279) |
| 15 | Far AI | nav-every-update |  | Always navigation | FarAI runs the always-on navigation path on every updateTasks. |  |  | [`docs/entities/entity-ai.md:280`](../../../docs/entities/entity-ai.md#L280) |
| 16 | Always navigation | apply-path-nav |  | Path and move | GetPath, navigation update, MoveHelper, and LookHelper run. |  |  | [`docs/entities/entity-ai.md:281`](../../../docs/entities/entity-ai.md#L281) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `gate-attached` | AttachedToEntity set | The entity is attached to another entity, so AI is skipped. |
| `gate-remote-no-ai` | Remote without AI branch | The entity is remote and has no AI branch, so updateTasks is skipped. |
| `gate-dead-or-client` | Dead or client controlled | The entity is dead or client controlled, so AI is skipped. |
| `gate-no-hai` | No hasAI | hasAI is false, so updateTasks is skipped. |
| `gates-pass` | All gates pass | AttachedToEntity is null, the entity is not remote, not dead, not client controlled, and has hasAI. |
| `lod-full` | DistSq under 64, scale 1.0 | The closest-player distance squared is under 64, so aiActiveScale is 1.0 and AI sorts to FullAI. |
| `lod-mid` | DistSq under 225, scale 0.3 | The closest-player distance squared is under 225, so aiActiveScale is 0.3 and AI sorts to MidAI. |
| `lod-far` | Else, scale 0.1 | The entity is farther than the mid band, so aiActiveScale is 0.1 and AI sorts to FarAI. |
| `decision-delay` | aiActiveDelay elapsed | The countdown reaches zero at full scale, so the full EAI or UAI decision runs. |
| `delay-scaled` | Delay scaled | The scaled countdown reaches zero for a mid or far entity, so its decision runs. |
| `nav-every-update` | Every updateTasks | Path apply, navigation, move helper, and look helper run on every updateTasks invocation. |
| `run-decision` | Run decision | updateTasks calls EAIManager.Update or UAIBase.Update for the decision tick. |
| `apply-path-nav` | GetPath, nav, MoveHelper, LookHelper | GetPath fetches any finished path, then navigation, move helper, and look helper update. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityAlive::OnUpdateEntity` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |
| `EntityAlive::OnUpdateLive` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |
| `EntityAlive::updateTasks` | source | [`docs/entities/entity-ai.md`](../../../docs/entities/entity-ai.md) |

## Findings

Verified differences and oddities recorded by the corpus.

- Stock LOD slows how often EAI or UAI re-decides, not how often an entity follows an existing path or updates move helpers when updateTasks is entered.

## Notes

- The diagram nests UpdateTasks as a composite state; the model flattens it through an update-tasks entry state.
- EfficientServer can still skip updateTasks through a Harmony patch for far non-alert entities, which is coarser than stock aiActiveScale.
