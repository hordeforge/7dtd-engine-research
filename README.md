# 📜 Schematics (Engine Research)

> **Part of [HordeForge](https://github.com/hordeforge)**: High-Performance Systems Engineering for 7 Days to Die.

![CI](https://github.com/hordeforge/7dtd-engine-research/actions/workflows/ci.yml/badge.svg)
![license](https://img.shields.io/github/license/hordeforge/7dtd-engine-research)
![release](https://img.shields.io/github/v/release/hordeforge/7dtd-engine-research)
![languages](https://img.shields.io/github/languages/count/hordeforge/7dtd-engine-research)
![top language](https://img.shields.io/github/languages/top/hordeforge/7dtd-engine-research)

Reverse-engineering research on the **7 Days to Die dedicated server** (V **3.5.0 (b16)**): how the stock, unmodified server is built and behaves, and its wire/file formats, derived from the shipped `Assembly-CSharp.dll`. Produced alongside a server performance-optimization suite; the cost/scaling **measurement** program and optimization levers live in the companion `7dtd-server-optimizer/docs/`, not here.

Start at [`docs/INDEX.md`](docs/INDEX.md). Contributing (setup, the
edit-test loop, what CI runs) is in [`CONTRIBUTING.md`](CONTRIBUTING.md).

Gates, from a clean clone with only Python: `make test-docs` is the CI gate and
needs no game install; `make lint` adds static analysis. With a game install
(`ASM=/path/to/Assembly-CSharp.dll`), `make test` adds the DLL-dependent suite
(reach, inventories, surface) and `make verify` runs the doc-link, pin,
readiness, facts and XML-data checks in one command. Any single gate also runs
on its own (`make gate NAME=test_doc_link_integrity.py`, or
`python3 tools/tests/test_doc_link_integrity.py`;
DLL-dependent scripts auto-discover your game install). `make help` lists the
targets and which ones need the game. `make lint` is the
static-analysis gate: `ruff` check + format, `uv check`, `shellcheck`,
and `yamllint` over the repo's own YAML, all on the versions pinned in the CI
workflow and the `Makefile`. Machine-checked stock
facts (constants + LiteNetLib wire + XML data) live in
[`tools/data/stock_facts.json`](tools/data/stock_facts.json) and
[`tools/data/xml_pins.json`](tools/data/xml_pins.json); `make facts` shows them.

## Highlights

- **The dedicated game loop** ([`docs/loop/loop.md`](docs/loop/loop.md)):
  `UpdateTick` runs per Unity frame; the full entity-sim/replication tick is
  gated at ~20 Hz regardless of frame rate; network I/O is paced by dedicated
  threads, not frames.
- **Wire protocol, fully IL-derived** ([`docs/network/protocol.md`](docs/network/protocol.md),
  [`docs/network/protocol-packages.md`](docs/network/protocol-packages.md)): LiteNet framing, join
  sequence, per-package channel/compress/direction census, and the encryption
  handshake, every field traced to a `read`/`write` instruction.
- **Entity/AI + animator anatomy** ([`docs/entities/entity-ai.md`](docs/entities/entity-ai.md)):
  every zombie runs a full Unity Animator on the headless server; the per-zombie
  tick chain split by subsystem.
- **RE method + tooling** ([`docs/meta/re-methodology.md`](docs/meta/re-methodology.md),
  [`tools/`](tools/)): the Mono.Cecil dumpers and the dump-to-wire-layout process.
- **State machine atlas** ([live site](https://hordeforge.github.io/7dtd-engine-research/)):
  83 machines (73 documented flows plus dispatchers), 601 states, 841 transitions
  with an interactive simulator; every corpus document is ruled in the ledger
  (109 of 109) and every cited function resolves in the V3.5.0 baseline (350 of 350).
- The named bottlenecks, scaling laws, and optimization levers are cross-linked
  into the companion optimizer docs (e.g. `7dtd-server-optimizer/docs/bottlenecks.md`).

## Layout

```text
docs/INDEX.md      hub: start here, reading paths, subsystem map
docs/<subsystem>/  engine narratives, one folder per subsystem: meta, releases, loop,
                   entities, world, network, admin, gameplay, content, social
docs/meta/re-methodology.md  how to RE: toolchain, dumping, reading IL into wire layouts
docs/inventories/  raw method/call inventories backing the narratives
tools/             tracked Mono.Cecil dump tooling (build.sh + general dumpers)
tools/fsm-atlas/   Bun/TypeScript generator and simulator for the state machine atlas
atlas/             atlas model, coverage ledger, generated pages and diagrams
oss-tools/         survey notes on third-party server tools and mods
workspace/         research artifacts: lab notebook, session notes, audits
il/                regenerable IL dump output (local only, never committed)
```

RE tooling is first-class here: [`tools/`](tools) holds the tracked Mono.Cecil
dumpers (`Census`, `DumpMethod`, `DumpType`, `DumpNetPackages`,
`NetProtocolCensus`); [`docs/meta/re-methodology.md`](docs/meta/re-methodology.md) documents
the method. Companion projects (the tooling and mod the research fed) are a
Harmony optimization mod, an APM/profiling suite, and a load generator; they link
back here for RE facts rather than hosting their own.

## Scope and legal

- **No game assets, code, or IL dumps are distributed here.** The `il/`
  directory (regenerable Mono.Cecil dump output) is excluded by `.gitignore`
  and must stay that way; docs quote at most a few disassembly lines where
  needed for commentary. Regenerate dumps locally against your own game copy.
- Unaffiliated with The Fun Pimps. "7 Days to Die" is a trademark of The Fun
  Pimps Entertainment LLC. This is independent interoperability/performance
  research on software the authors own.
- Third-party open-source mods referenced in the survey notes are not included;
  see their own repositories.

## License

Documentation is licensed [CC BY 4.0](LICENSE).
