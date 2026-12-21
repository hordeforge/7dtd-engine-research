# 7 Days to Die: Dedicated Server State Machine Atlas

State machines, dispatchers and sequenced flows documented for the stock 7 Days to Die dedicated server.

**[Simulator](https://hordeforge.github.io/7dtd-engine-research/)** · [Coverage](coverage.md) · [Function index](functions.md) · [Open questions](open-questions.md) · [Curiosities](curiosities.md) · [Glossary](GLOSSARY.md) · [Corpus docs](https://github.com/hordeforge/7dtd-engine-research/tree/main/docs) · [Authoring guide](AUTHORING.md)

The corpus documents the stock dedicated server. Each machine here cites the document that describes the behavior and the baseline methods that implement it.

![Atlas](svg/atlas.svg)

83 machines, 601 states, 841 transitions. 109 of 109 corpus documents ruled on (100.0%).

Each machine page includes SVG and Mermaid diagrams, transition tables and source references. In the simulator, set inputs and variables, fire events, and watch state changes, outputs and calls.

## Top of the hierarchy

```mermaid
flowchart LR
    dedicated_server["7 Days to Die dedicated server"]
    admin_overview["Admin slice dispatcher"]
    content_overview["Content slice dispatcher"]
    entities_overview["Entities slice dispatcher"]
    gameplay_overview["Gameplay slice dispatcher"]
    loop_overview["Loop slice dispatcher"]
    meta_overview["Meta slice dispatcher"]
    network_overview["Network slice dispatcher"]
    social_overview["Social slice dispatcher"]
    world_overview["World slice dispatcher"]
    dedicated_server --> admin_overview
    dedicated_server --> content_overview
    dedicated_server --> entities_overview
    dedicated_server --> gameplay_overview
    dedicated_server --> loop_overview
    dedicated_server --> meta_overview
    dedicated_server --> network_overview
    dedicated_server --> social_overview
    dedicated_server --> world_overview
    click dedicated_server "machines/meta/dedicated-server.md"
    click admin_overview "machines/admin/admin-overview.md"
    click content_overview "machines/content/content-overview.md"
    click entities_overview "machines/entities/entities-overview.md"
    click gameplay_overview "machines/gameplay/gameplay-overview.md"
    click loop_overview "machines/loop/loop-overview.md"
    click meta_overview "machines/meta/meta-overview.md"
    click network_overview "machines/network/network-overview.md"
    click social_overview "machines/social/social-overview.md"
    click world_overview "machines/world/world-overview.md"
```

## Slices

| Slice | Machines | States | Transitions | Documents | Overview |
| --- | ---: | ---: | ---: | ---: | --- |
| [admin](machines/admin/README.md) | 10 | 85 | 118 | 7 | [Admin slice dispatcher](machines/admin/admin-overview.md) |
| [content](machines/content/README.md) | 9 | 56 | 81 | 5 | [Content slice dispatcher](machines/content/content-overview.md) |
| [entities](machines/entities/README.md) | 10 | 72 | 108 | 9 | [Entities slice dispatcher](machines/entities/entities-overview.md) |
| [gameplay](machines/gameplay/README.md) | 25 | 162 | 241 | 14 | [Gameplay slice dispatcher](machines/gameplay/gameplay-overview.md) |
| inventories | 0 | 0 | 0 | 25 |  |
| [loop](machines/loop/README.md) | 4 | 44 | 47 | 3 | [Loop slice dispatcher](machines/loop/loop-overview.md) |
| [meta](machines/meta/README.md) | 3 | 22 | 30 | 13 | [Meta slice dispatcher](machines/meta/meta-overview.md) |
| [network](machines/network/README.md) | 3 | 23 | 24 | 4 | [Network slice dispatcher](machines/network/network-overview.md) |
| releases | 0 | 0 | 0 | 10 |  |
| [social](machines/social/README.md) | 6 | 33 | 49 | 3 | [Social slice dispatcher](machines/social/social-overview.md) |
| [world](machines/world/README.md) | 13 | 104 | 143 | 16 | [World slice dispatcher](machines/world/world-overview.md) |

## Regenerate

```sh
cd tools/fsm-atlas
bun install --frozen-lockfile
bun run check
bun run build
```

Edit the model under `data/`, file verdicts under `coverage/`, `glossary.json`, `curiosities.json` and optional `reviewed.json`. See the [authoring guide](AUTHORING.md) for build details.
