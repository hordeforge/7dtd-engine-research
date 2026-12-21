# Releasing 7dtd-engine-research (tag series, what each version means)

**Hub:** [`INDEX.md`](../INDEX.md). **Corpus pin:** V **3.5.0 (b16)**
([`tools/data/stock_facts.json`](../../tools/data/stock_facts.json)).
**Not:** a game release. Nothing here describes a 7 Days to Die build; those
live in [`changelog-3.2.0.md`](changelog-3.2.0.md) and its two predecessors.

This repo has two independent jobs that used to be one release: the **corpus**
(the RE narratives, pinned to a game build) and the **tooling** (the dumpers
and gates under [`tools/`](../../tools)). The tag history carries both in one
list, so the numbers mean different things depending on which series a tag
belongs to. Read the series before choosing the next number.

## The two series

| Series | Form | What the number tracks | When it moves |
|---|---|---|---|
| Corpus | `v3.Y.0` | The studied game build. `v3.1.0` is the corpus for game V3.1.0 b14, `v3.2.0` for V3.2.0 b10, `v3.3.0` for V3.3.0 b18, `v3.4.0` for V3.4.0 b10, `v3.5.0` for V3.5.0 b16. | A TFP update that the corpus is re-pinned to (`make post-update`, then a new `changelog-<game-version>.md`) |
| Tooling | `v0.Y.Z` | This repo's own tooling and docs, independent of any game build. | A tooling or corpus change that does not re-pin the corpus |

A corpus release may carry tooling changes (the `v3.2.0` cut shipped
`tools/steam/`, `research_diff.py` and the drift baselines). That does not make
a tooling release, because the number still says which game build the pins
name. When both move, the corpus series wins, because that is the number a
reader uses to check a pin against.

## Tag history

Annotated tags, newest first, with the subject of the tagged commit:

| Tag | Date | Tagged commit |
|---|---|---|
| `v3.4.0` | 2026-11-05 | `docs: restore the release contract count after the rebase` (corpus V3.4.0 b10) |
| `v3.3.0` | 2026-10-25 | `docs: add the v3.3.0 release notes` (corpus V3.3.0 b18) |
| `v3.2.0` | 2026-09-21 | `tools: split by domain and share one helper module` (corpus V3.2.0 b10) |
| `v0.2.0` | 2026-09-11 | `Merge pull request #21 from hordeforge/docs/subsystem-folders` (tooling) |
| `v0.1.2` | 2026-08-26 | `Merge pull request #16 from hordeforge/chore/agent-rules-conformance` (tooling) |
| `v3.1.0` | 2026-08-23 | `Merge pull request #2 from hordeforge/tools/cecil-pin-and-test-hardening` (corpus V3.1.0 b14) |
| `v0.1.1` | 2026-08-23 | `Release update: HordeForge branding, path updates, and documentation alignment` (tooling) |
| `v0.1.0` | 2026-08-22 | `docs: wire texture-atlas docs into hub and fix stale 6.23 count test` (tooling) |

`v0.1.0` is the earliest tag; the repo had no versioned releases before it.

### The `v0.3.0` hole

`v0.3.0` was tagged but never released: the tag's CI run was red, the stray
annotated tag that pointed at its commit was deleted on 2026-09-22, and no
GitHub release was ever published for it (`workspace/CHANGELOG.md`, entries
for 2026-09-21 and 2026-09-22). No consumer resolved a `v0.3.0`, but the number
is burned anyway: the next tooling release is **`v0.4.0`**, because reusing
`v0.3.0` would make the tag list disagree with whatever a consumer cached
while the bad tag was up. Never reuse a published tag, deleted or not; cut a
new number.

## Unreleased

- The local asset dump index records bundle and build provenance for the
  retained prefab, weapon animation, terrain, crafting and weather extracts.
  Terrain and weather are matched to the V3.4.0 b10 client.

- The New Game sandbox page's data model is written down in
  `docs/gameplay/sandbox-options-page.md`: `SandboxOptionManager.SetupOptions`
  registers 165 options (81 float, 52 int, 32 bool) in 8 categories, with page
  order, label keys and defaults; 65 discrete value sets give the allowed
  values and the `%`/day/enemy wording; the `'A'` sandbox code is base-26
  option ids plus a value-index letter, and the dedicated Adventurer code
  `AAAJABJACJADJARFBNC` is decoded group by group. The page draws 2 x 30 entry
  slots per tab, the in-game window is a changed-options list, and no
  client-to-server package carries the code. Four V3.4.0 differences from the
  V3.2.0-era `tools/sandbox/sandbox_tables.json` are recorded (the three `-1`
  tier defaults and the `ItemTierOptions` `-1` entry).
- `ItemActionRanged`'s damage falloff is measured: `GetExecuteActionTarget` sets the action data's
  `damageFalloffPercent` to 1 inside `DamageFalloffRange` (passive 10) and, past it, to
  `1 - (distanceSq - range²) / (maxRange² - range²)`, so damage falls linearly to zero at `MaxRange`.
  The multiplication site itself is not in the dumped IL, and the pistol's own numbers are pinned
  (`MaxRange` 50, `DamageFalloffRange` 17, `perc_add` by tier) in `docs/gameplay/items.md` 4.2.
- The `SymType_*` children a shape model carries are corrected: they are empty 39-byte marker
  GameObjects that declare `SymmetryType`, not meshes at other rotation indices, and
  `getVisualMesh` indexes the `LOD*` parts rather than anything symmetry-derived.
- `BlockShapeNew`'s 32-entry `rotationsToQuats` is written down from its own `cctor`
  (`docs/world/block-shapes.md` 2.1): yaw 0..3, pitch about right 4..11 and 16..19, pitch about
  forward 12..15 and 20..23, the 45-degree yaw band 24..27, and identity 28..31. Three traits are
  named because each fails silently in a consumer: 28..31 are not orientations, the free band has
  no tipped entry, and `rotations[3,28]` is a cache of `CalcRotation` rather than a second source.
- Symmetry is a rotation table, not mirrored geometry: `MirrorStatic` returns a rotation index in
  all five arms, `symType` 0 returns it unchanged, `getVisualMesh` is a plain array index, and
  `Prefab` applies the conversion to a cell's rotation while stamping. A shape whose
  `SymmetryType` is 0 does not mirror at all, so a prefab pairing one shape at two rotations
  across a mirror axis is not a mirrored pair.
- Crawl is a pose, not a speed: `IsWalkTypeACrawl` has two call sites in the
  whole dump, the sleeper pose and the get-up clip, and no movement path consults
  it (`docs/entities/entity-ai.md`).
- The player speed modifiers are pinned from `Constants..cctor`
  (`docs/entities/entity-ai.md`): running 1.6, walking 0.8 and crouching 0.4 on the
  entity's base speed, so a crouched player moves at half the walking speed before
  passives and `CrouchSpeed`'s rows scale that 0.4.
- The RWG biome tile counts are pinned from `CalcBiomeTileBiomeData` (IL=162): the five
  `*BiomeWeight` values summed and multiplied by the pass count, one block of five
  `BiomeTypeData` entries per pass with `fraction = weight / total` and `tileCount = totalTiles`,
  each block sorted by fraction ascending, every entry starting at `totalTiles` (the round-robin
  correction after the sum does not run with the caller's arguments).
- The biome neighbour rules are pinned: `HasBiomeNeighbor` (IL=71) is a four-cardinal test, and
  `GetBiomeFromNeighbors` (IL=91) reads left, right, up, down in that order and returns the first
  neighbour that is neither unset (255) nor wasteland (4), else 255. Wasteland is never inherited.
- The region grower's placement is pinned from `FindBiomeEmptyAndSet` (IL=377): a centre jittered
  by -2..2 on each axis, then a square perimeter walk by increasing radius, top row, bottom row,
  left column and right column, and the first unset cell with a same-type cardinal neighbour is
  set.
- `GenerateTerrain` (IL=128) sets `BiomeSize = WorldSize / 8` and takes the border water
  mask from `Rand.Instance.Int() & 15`; the mask gates the terrain-border stamps, a clear bit
  placing a stamp at that edge and `15` skipping the border task.
- The RWG biome seed and growth rules are pinned: the ring layouts put five entries on a
  40 percent ring around a moving centre (forest or wasteland at the centre, `Circle2`'s
  middle entry jittered and pulled in), growth runs quota passes of
  `1 + int(fraction * 4)` steps per entry, then fill passes for every non-forest biome, and
  every remaining tile becomes forest.
- The terrain-type tile assignment is pinned: per biome group, ratio counts with a random
  top-up, hills as even-aligned 2x2 blocks, mountains chaining to a 4-way neighbour with
  probability 0.8, and plains as single cells. The budget arithmetic behind it is pinned too:
  the zero-sum substitution, the weight-gated top-up fall-through, a plains count that is
  never decremented, the unconditional four-hill charge, and the chain's unset-cell test
  along `directions4way`. A hill budget that lands on one leaves its tile at 255, so the map is
  not guaranteed full and a stamp pass skips every window that holds the cell.
- `GenerateTerrainFromTiles` (IL=283) and `GetTerrainProperties` (IL=144) are pinned: the tile
  window must match the type in every cell, mountains are demoted to plains in a wasteland, the
  first stamp of a cluster is centred and the rest are offset additively at 0.45 strength, the
  biome-mask stamp goes to the biome layer, properties fall back from `{biome}_{terrain}` to
  `{terrain}`, scale is halved, and clusters are `count, radius in 256-block units, strength`.
- The RWG stamp pipeline is pinned from a cross-build read (V3.3.0 b18 client, awaiting a V3.4.0
  b10 pass) in `docs/world/rwg-stamps.md`: the headerless 6-byte-per-pixel `.raw` stamp
  (`u16` height / alpha / water, little endian), the per-name alpha box smoothing, the `Stamp` and
  `StampGroup` shapes, the bilinear `CalcRotatedValue` sampler, the height/watershed rasterizers
  (additive vs lerp, the `1e-05` floor, the 0.1 cutoff), `AdjustHeights`'s floor of 2, the binary
  water finalize at 30, and the `(height - 1) * 257` saved `u16` height map.
- `biomeLayout`'s single writer is pinned: the client's new-world screen, so a dedicated server
  generates `CenterForest` and the other four layouts are client choices.
- `generateTerrainFeature` (IL=652) is pinned for lakes and dry features: the plural group's scale
  times 1.4, a random rotation, the shuffled street-tile candidates (wilderness or unclaimed, not
  mountains, feature-free, more than three neighbours), the water feature's lower-layer plus water
  stamp, and the dry feature's reserving stamp. The river path is still unread.
- The terrain tile walk's condition is corrected: the window flag is cleared on the **first** cell of
  the requested type, so one cell fires a tile, and the earlier "every cell must match" reading is
  recorded as wrong with what it costs (a third of a 6144-block map drawn instead of nine tenths).
- `GenerateBaseStamps`'s base elevation is pinned: it writes `35` into every height cell before any
  stamp draws, so the world is a plain at 35 with stamps as deltas and the water level 30 below it.
  The border task's mask gate and 75-block strip are pinned with it; its wet branch is still unread.
- `generateTerrainFeature` is pinned as read in full: there is no river-specific branch (a river is a
  water feature placed like a lake), and two earlier summaries of it are corrected.
- `Stamp::.ctor` is pinned as the writer of `waterRects`: every stamp built with `isWater` appends its
  `Area`, and the only reader is the dry-feature overlap test.
- The RWG border pass is pinned from `WorldBuilder/<>c__DisplayClass142_0::<GenerateBaseStamps>b__0`:
  four dry edges walked in index order with a `Range(0, 75)` offset on both coordinates and an
  along-edge step of the tile size, the wet branch drawing `water_border` 40 blocks inward for a set
  `BorderWaterMask` bit, the stamp name `{biome}_land_border` falling back to `land_border` with the
  biome read at `x / 1024` (a 1024 block lookup, not the map's own 256 block grid), and
  `scale = Range(0.6, 0.85)` with `rotation = Rand.Angle()`, both drawn **before** the biome and
  stamp lookups; the wet branch draws **outside** the world (`WorldSize + 40`, `-40`) rather than
  inward, and every range is half-open.
**97 commits after `v3.4.0` (2026-11-05) as of 2026-12-21.** The build retarget this
section described is published under the tag and in
[`release-v3.4.0.md`](release-v3.4.0.md); what follows is post-cut bookkeeping.

- The stale IL size citations are brought to the V3.5.0 b16 assembly across the
  narratives and inventories. `tools/tests/test_il_citations.py` verifies 2603
  live claims there and skips the historical `docs/releases/changelog-*.md`
  records.

- The sandbox apply pass is mapped option by option:
  `docs/admin/sandbox-options.md` 5.1 carries a 165-row table for
  `UpdateInGameValuesWithSandboxOptions`, each row naming the static field or the
  `GameStats`/`GamePrefs` write and its `IL_xxxx` site, or saying `unwired` with
  the consumer found elsewhere; the section also corrects the option 23 /
  `DropOnDeath` mix-up from the IL. `tools/tests/test_sandbox_option_fanout.py`
  keeps all 165 ids, sites and option names in step with
  `docs/gameplay/sandbox-options-page.md` 2.

- RWG progress reporting is written down in `docs/world/world-generation.md`
  4.3: 27 ordered phases with the stage-local denominator each uses, the
  correction that a dedicated server logs only the opening line because the
  worker messages are suppressed, the save commit's 0..1 progress, and the
  `not decoded` cross-stage weight.
  `tools/tests/test_worldgen_progress_table.py` pins the row count and each
  row's IL citation or `not decoded` marker.

- The sandbox options page's code and name-literal readings are corrected in
  `docs/gameplay/sandbox-options-page.md`: the `ABEABTBBWADFP` template is 13
  characters and decodes as `BEA`, `BTB`, `BWA` and `DFP`; the Adventurer code's
  last group is `AISmellMode` (39), not `ZombieFeralSense` (38);
  `StoreOptionsInPresetFromCode` rejects an empty or non-`A` code only for a user
  preset; the option tables carry the 165 constructor name literals; and
  `SkillGainRate`'s disable link is marked unreachable.
- The UI root's canvas is 1080 units tall (`docs/meta/client-side-surface.md`, "The UI root's canvas
  is 1080 units tall"): the `UI Root (2D)` component in `level0` carries 1080 beside 320 and 1536,
  NGUI's stock `UIRoot` minimum and maximum, so a layout in catalogue units scales by
  `frameHeight / 1080`. The second extent the record carries (1280) is deliberately not read as a
  canvas width: an 1,800-unit page would not fit it.
- The RWG seed derivation's candidates are narrowed by measurement
  (`docs/world/world-generation.md`, "2026-11-28: the first two candidates are settled"):
  Mono's managed `"123".GetHashCode()` is 289116474 on this host, so the hash is the managed one,
  and `1b30312d` is absent from 200,000,000 draws of the hash-derived seed and from eight other
  plausible names and sizes, so a re-seed or another `GameRandom` instance is what remains.
- The RWG stage value is explained rather than chased (`docs/world/world-generation.md`): `Rand..ctor`
  takes a pooled `GameRandom` seeded by `GameRandomManager.get_Instance` from
  `Stopwatch.GetTimestamp()`, so an instance created before `WorldBuilder.Init`'s `SetSeed` runs on
  a clock, and `Rand.Cleanup` (called by `WorldBuilder.Cleanup`) nulls it again.
- A catalogue label's `font_face` is an NGUI font looked up by name, not a table key
  (`docs/meta/client-side-surface.md`, "A font face is an NGUI font looked up by name"):
  `NGuiHUDText.OnEnable` walks `Resources.FindObjectsOfTypeAll<NGUIFont>()` for an object named
  `ReferenceFont`, and the three shipped faces plus `AGENCYB.ttf` are all extractable.
- The map's waypoint popups are pinned: `OnSetWaypoint` writes
  `EntityPlayer.markerPosition` (the quick marker is one block, saved in `PlayerDataFile`), and
  `XUiC_MapSubPopupList`'s static array is the 20 icons the save row's sub-popup offers, in order.
- The client water surface shaders are measured
  ([`light-mesh-water.md`](../world/light-mesh-water.md) §4.10): `MeshDescription::SetWaterQuality`
  swaps the water section material to `Game/Water Surface` (two scrolling wave layers
  whose `_MainTex` alpha is the transparency; `QUEUE Transparent-11`) or, at water quality
  0, `Game/Water Distant Surface` with `_MinAlpha` 0 (plus `_ClipChunks` and
  `_WorldDim`; `QUEUE Transparent-12`). Neither has an opacity parameter, and
  `7DTD/7DTD_Liquid` is in the bundle but referenced by no managed assembly. Read from
  `shaders_assets_all.bundle` with `unityz extract --class 48`. There is no surface
  material asset: `MeshDescription.Init` builds it from the description's `BaseMaterial`
  or its `PrimaryShader`, and binds `_MainTex` to that description's texture-atlas
  diffuse image. The water description itself is read (§4.11): `TexDiffuse`
  `573307663027559416` and `TexNormal` `5680168891773597108`, which are the extracted
  `T_ta_water.png` (1024) and `T_ta_water_n.png` (512), with block slot `223` a 1x1
  flat-colour stand-in rather than the surface.

- The tag history row for `v3.4.0`, the corpus pin in this file's header and the
  reset of this section land after the cut, so the release notes stay the record
  of what shipped and this file stays the contract for what comes next.
- `physicsbodies.xml` is documented: the ragdoll layout's record set and the
  226 collider bindings a body's `DT_PhysicsBodies` row carries.
- A sign group's two down-tree effects are written down: the softness and dilate
  offsets add per layer kind with softness clamped at zero, and the colour modes
  multiply, blend or override innermost first, with the no-op case named.
- The warp chain's packing is narrowed: a layer's warps are pushed in reverse file
  order, rotations reach the shader in radians, and shader ids 11 and 12 read the
  record fields `PushWarps` writes, so the open item is the space or the chain
  order rather than a swapped pair. The shipped records then settle the space: over
  6,529 records in the `[-1, 1]` canvas frame, `Skew`, `Twirl`, `Stretch` and
  `Bulge` displace a layer's corner by a fraction of the canvas (medians 0.27,
  0.005, 0.25 and 0.59 units), while `Arc`'s output is a radius and an angle rather
  than a planar position, which is what the earlier reading mistook for a teleport.
- `PerspectiveWarp`'s branch is located and its shape stated: the dispatch is
  `uint(descriptor.x) < 16u` with `== 16` beside it, not an `== 15` comparison, and the
  body is an inlined Euler matrix, a normalise, a divide by a clamped dot and a doubling.
  The exact expression stays unnamed for a register the dump does not name.
- `KaleidoWarp`'s third field is settled: the branch divides the angle by it and folds the
  fraction onto `[0, k/2]`, so on this path the field is a fan half-width in radians rather
  than a sector count.
- The sign noise fill is decoded: its nine-float record, the seed as `offset = seed * 10`, the
  fractal gradient noise with its hash constants and eight-direction table, and the coverage and
  alpha the branch builds from `softness`, `dilate` and `fade`. A shipped prefab thumbnail then
  constrains it: the sign's eleven fills share `seed="0"`, and the closed form at their shipped
  weights would bury lettering the preview shows legible, so the model is decoded and not
  calibrated, and the thumbnail is the frame to calibrate against.
- The eight sign warp transforms are decoded from the shipped client shader,
  and the two branches the first reading got wrong (`Kaleido`'s third field,
  `Perspective`'s closed form) are marked open rather than described, the
  `[-1, 1]` UV frame the chain runs in is stated from `BakeScheduler.TickOnce`,
  and the record-slot mapping the branch bodies still need is named. The canvas
  tile entity's payload is pinned byte by byte, which is the one feature a
  reimplementation cannot keep as an opaque blob, the canvas decal is shown to
  be authored in its prefab rather than measured at run time, and a composite's
  feature payloads are shown to carry their own length, and the name hash a
  reader matches on is pinned with the values it needs, and a writable sign's
  payload is pinned beside the canvas's, and a canvas is measured in a shipped
  POI prefab with its sign library id.

- A catalogue grid's unstated cell size is the view's own rectangle, not `UIGrid`'s 200:
  `XUiV_Grid` sets `CellWidth`/`CellHeight` unconditionally, seeds them with `int.MinValue`
  and fills them from `base.Width`/`base.Height` in `SetPostParsingDefaults` (this change
  landed as `c09aefec` and was not listed here when it did).
- `BlockShapeTerrain` has no cube path (`docs/world/block-shapes.md` §4.1): the class holds
  six face-centre points and `renderFull` emits eight triangles through them into
  `VoxelMeshTerrain`, `isRenderFace` is false except for a decal face, the full-face bitfield
  is 0, and the constructor sets `IsOmitTerrainSnappingUp`. A `Shape="Terrain"` cell that
  looks like a box was drawn by another shape.

- A terrain-filler prefab cell is never stamped as itself
  (`docs/admin/server-browser-prefabs.md`): `CopyBlocksIntoChunkNoEntities` replaces it with
  the destination cell's block, falls back to the block at the chunk's column height, and
  skips the cell when neither is terrain. That is how a filler takes the local biome's
  texture, and `terrainFiller2Type` is the air-filling twin.

- The biome weather particle is decoded (`docs/gameplay/weather-environment.md` §7): the
  burnt forest's `p_smokestorm` prefab in `effects_assets_all.bundle` reads through
  `unityz extract --json` as a 150-particle ellipsoid haze (`m_Scale 180, 80, 180`,
  emission 10..22/s, lifetime 4..6 s, start size 40..50, alpha 0 to 0.45 to 0, texture
  `p_dust_storm`), which is the group's grey haze beside its 0..5 fog.
- The skybox materials and their writers are pinned (`docs/gameplay/weather-environment.md`
  §5.1): `SkyboxClouds` carries three cloud textures (main, blend and the persistent
  `WhispyClouds` background, path 580), an `0.36 * pow(x, 0.45)` alpha curve, brightness and
  contrast, and a `_CloudTransition` scalar; `SkyManager.Update` pushes `_CloudTransition`,
  `_LightIntensity`, `_SkyColor`, `_SunColor`, `_SunDir`, `_SunMoonDir` and `_MoonColor` to it,
  `_SkyColor` is `BiomeAtmosphereEffects.GetSkyColorSpectrum(dayTimeScalar)` through
  `WorldEnvironment.SpectrumsFrameUpdate`, and `UpdateShaderGlobals` sets the fog globals
  (`fogDensity = density³`, `_FogParams`, `_DayPercent`). The shader bodies remain not decoded.

- The combine station's acceptance gate is pinned (`docs/gameplay/items.md`)
  (`cabc2740`, listed here when the count was corrected): `ItemAction.RepairType` is a
  static `Both`, so every item takes the merge branch, and the grid's rule is same type,
  not both-modded, not both-cosmetic, not already `EqualsForMerging`, then `MergeBest` on a
  clone with `Meta` zeroed.
- The sign info page's buttons are read from the V3.4.0 client IL
  (`docs/gameplay/signs.md` §5, "The info page's four buttons"): `SetSignInfo` IL=65 gates
  Edit/Delete on `CheckEditsAllowed` IL=29 and Duplicate/Export on `CheckCopyAllowed` IL=34,
  a duplicate copies into `GetCurrentSaveTargetLibraryName` IL=9, and the V3.1.0
  prefab-editor-only messages for Duplicate and Delete are not in this build.
- The second sign-text page is declared and unopened (`docs/gameplay/signs.md` §8):
  `XUiC_SignWindow.Init` IL=82 sets `separateLineMode` when the window carries
  `input2`, `TextInput_OnSubmitHandler` IL=29 moves the selection instead of closing,
  and no V3.4.0 method names the `signSeparateLines` group.
- The options selector's two video modes are decoded
  (`docs/meta/client-side-surface.md`, "The options selector has two video modes"): the
  binding is `XUiC_OptionsMenuNew.get_VideoOptionsSimplified` IL=19 over the static
  `UIOptions.optionsVideoWindow`, `UIOptions.Init` IL=8 chooses `Simplified` only when
  `Platform.DeviceFlags.IsCurrent(56)`, and the `uioptions` console command is the other door.

The next cut is `v3.5.0` (corpus, V3.5.0 b16).

## Cutting a release

`tools/release.sh <vX.Y.Z> [--notes FILE] [--dry-run] [--skip-gates] [--resume]`. It
refuses a dirty worktree, a tag that exists locally or on origin, a branch behind
`origin/main`, an unauthenticated `gh` and a missing notes file; it runs the
DLL-free gates (`make lint`, `make test-docs`) before tagging (`--skip-gates`
skips both, and a dry run skips them too, since it changes nothing), then pushes
`main`, tags annotated, pushes the tag and creates the GitHub release. CI runs
the DLL-dependent half on the push.

A run that dies between those steps leaves a half-published version, and the
refusal on an existing tag would leave it that way for good. `--resume` is the
way out: the tag must exist (locally or on origin) and name `HEAD`, the tag and
its push are skipped when they already landed, and the release is created only
when `gh release view` does not find it. Two resumes leave the same state as
one, and a tag on any other commit is refused rather than published under a live
version.

Notes are required and reviewed, not generated: the default path is
`docs/releases/release-<version>.md`, which is a different thing from the
`changelog-<game-version>.md` game digests that sit beside it. A release with
nothing to say still gets notes; the tag has to be explainable from the tree.

`make test-docs` runs before the tag, and it includes
`tests/test_release_contract.py`, so a cut is refused while this file
disagrees with the repository: a tag with no history row, a row for a tag that
no longer exists, an Unreleased section that does not count the commits below
the last tag, or a "next cut" naming a version already published. That gate is
the reason the Unreleased section above states a count instead of a date.

The count is checked only while commits are unreleased. The tag push is the
moment `git rev-list --count <last-tag>..HEAD` returns 0, and the section still
describes the cut that has just happened until the next edit resets it; failing
there would turn every release's own CI run red over prose nobody reads in
between, which is how `v0.3.0` ended up tagged, unreleased and deleted. The
gate takes `--contract` and `--repo`, and
`tests/test_release_contract_gate.py` runs every one of its detectors, this
case included, in a throwaway repository. `make release-count` prints the
number the section must carry, so the count is written before CI reads it
rather than after.

**Hub:** [`INDEX.md`](../INDEX.md).
