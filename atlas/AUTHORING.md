# State machine atlas

## Simulator

The hosted simulator is at <https://hordeforge.github.io/7dtd-engine-research/>.
Each machine page also records its transitions as Markdown, SVG and Mermaid so
the atlas can be read from the repository.

Open a slice from the tree, follow a state into its child machine, and set
inputs or fire events to step through the model. The transition details show
the corpus citation and any calls the model records.

## Machine definitions

Each machine is a JSON file at `atlas/data/<slice>/<id>.json`. Use a globally
unique kebab-case ID matching the filename. The root machine is
`dedicated-server` in the `meta` slice, at level 0 with a null parent. Its
level 1 children are `<slice>-overview`, one per slice. Feature machines are
level 2 and set `parent` to their slice overview. Set `subsystem` to the slice
directory name. Use a state's optional `machine` field to link to a child.

| Field | What to record |
| --- | --- |
| `title`, `summary` | The server behavior modeled and when it advances; `summary` is at least 20 characters |
| `kind` | `fsm` for persistent state, `sequence` for phases, `dispatcher` for routing, `lifecycle` for resource ownership, `protocol` for exchanges or `flags` for independent toggles |
| `sources` | Function name and corpus document with `basis: "source"` |
| `variables` | Name, role (`input`, `internal`, `output`), type (`int`, `bool`), integer `init`, optional bounds and value labels, and a `doc` of at least 12 characters explaining the meaning and units |
| `events` | Kebab-case ID, label and `doc` of at least 12 characters explaining the stimulus |
| `initial`, `states` | Initial state ID and at least two state definitions with ID, label, game-facing `doc` (12 characters or more), and optional `kind`, `entry` or child `machine` |
| `transitions` | At least one transition with `from`, `to`, `doc` (12 characters or more), `src`, and optional `event`, `guard`, `actions`, `calls` or `returns` |
| `notes` | Model boundaries, unverified parts or open questions |
| `findings` | Verified differences or oddities |

### Sources and citations

Every `sources` entry has `basis: "source"`, a `function` such as
`ServerManager::Update`, and a `file` under `docs/` that is a corpus Markdown
document. The function must match a line of
`workspace/outputs/baseline/methods.txt` that starts with
`Type::Method(`; check with:

```sh
grep -F 'Type::Method(' workspace/outputs/baseline/methods.txt
```

If a document cites `Foo.bar`, translate it to `Foo::bar` and verify it against
the baseline list. Never cite `il/` paths or invent a type or method.

Every transition needs `src` in the form `docs/<slice>/<doc>.md:<line>`. The
document must exist under `docs/` and the line number must not exceed the file's
line count. Describe what happens in the server in each state and transition's
`doc`.

## Simulation semantics

The simulator takes the first transition in file order whose event matches and
whose guard is true. It runs its actions and then the destination state's entry
actions. It follows enabled eventless transitions up to a limit of 64. Choice
states use eventless exits. A wildcard `from` matches any non-final state. A
wildcard `to` paired with a wildcard `from` keeps the current state.

Use the simulator's C-style integer expressions in guards and actions. It
supports 32-bit signed arithmetic, comparisons, bitwise and Boolean operators,
the ternary operator, and `min`, `max` and `abs`. Actions assign or update
declared variables. Represent external conditions with input variables or
events. Calls appear in transition details as annotations.

## Coverage ledger

Keep one row per corpus Markdown document in `atlas/coverage/<slice>.json`.
The slice is the document's first folder under `docs/`; `docs/INDEX.md` belongs
to `meta`. Each row names the file and a verdict:

- `machine`: the document owns at least one modeled machine, with the primary
  machine ID in `machine`.
- `part-of`: the document contributes evidence to an existing machine, with its
  ID in `machine`.
- `lookup`: a generated inventory or catalog with no state machine of its own;
  give a `reason`.
- `stateless`: a narrative, release record, hub or method document with no
  state machine; give a `reason` of at least 8 characters.

Every `docs/**/*.md` document must appear exactly once. Coverage measures the
share of corpus documents classified in the ledger. `atlas/reviewed.json` is an
optional list of machine IDs compared with the corpus by a second reader.

## Commands

From `tools/fsm-atlas`:

```sh
bun install --frozen-lockfile
bun run scan             # list corpus documents by slice and state diagrams
bun run validate <slice> # check one slice's machine files
bun run check            # validate machines, sources, hierarchy and coverage
bun run build            # regenerate atlas/ and the site in tools/fsm-atlas/dist
bun run typecheck
bun run lint
bun run fmt:check
bun test
```

`validate <slice>` checks the slice's own machine files and tolerates parent
machines or cross-slice links that other slices have not authored yet. Run
`bun run check` after the root and slice overviews exist; it validates the
whole hierarchy, every source and citation, and the coverage ledger, and exits
non-zero on errors or unruled documents.

`build` writes the generated files under `atlas/`: `machines/<slice>/<id>.md`,
`svg/<slice>/<id>.svg`, slice READMEs, `README.md`, `coverage.md`,
`functions.md`, `open-questions.md`, `GLOSSARY.md`, `curiosities.md`,
`svg/atlas.svg` and `svg/coverage.svg`. It writes the static site to
`tools/fsm-atlas/dist`. Do not edit generated files by hand. Edit
`atlas/data/`, `atlas/coverage/`, `atlas/glossary.json`,
`atlas/curiosities.json` and optional `atlas/reviewed.json`, then rebuild.
