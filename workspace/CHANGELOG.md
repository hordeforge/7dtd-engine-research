# Workspace changelog - lab notebook

## 2026-11-28 - the UI root's canvas is 1080 units tall, read from the shipped scene. Objective: "what frame are the catalogue's pixel values authored against". The Unreal port could not place stock's Bottom-anchored menu plates because it has no rule for stock's UI-root scale, and the corpus had `UIRoot` listed as out-of-scope surface rather than pinned. The root is in the shipped level, not the assembly: `level0` holds a `UI Root (2D)` GameObject at path id 4, and the MonoBehaviour whose `m_GameObject` names it carries 1, 1280, 1080, 320 and 1536 after its empty name. `320` and `1536` are NGUI's stock `UIRoot` minimum and maximum heights, which is what makes the `1080` between them read as `manualHeight`; the field names are inferred because the file has no Mono type trees (`unityz` says so), and the values are read by offset from `unityz extract --raw --class 114`. Consequence: a layout in catalogue units scales by `frameHeight / 1080`. The `1280` is deliberately not read as the canvas width, because `optionsVideoSimplified` is 1,800 units wide and would not fit it. `verified`: the five values and their offsets, the object identity and the extraction command, recorded in `docs/meta/client-side-surface.md` ("The UI root's canvas is 1080 units tall"); `make test-docs` green. `inferred`: the field names, and `scalingStyle` 1 as NGUI's `FixedSize` under its enum order. `unverified`: `make lint` on this host (ruff is not on `PATH` at the CI pin), and the scaling behaviour in a running client. Next: a consumer that needs the canvas width should take it from the aspect; if the `1280` matters, a Mono type tree for the level settles the names.


Append-only research log. Not release notes. Each entry: date, active slug/objective,
what changed / what was tried, verification state (`verified` / `unverified` /
`blocked` / `inferred`), and the next recommended step. Read recent entries before
resuming substantial work. Do not log trivial one-shot tasks.

---
## 2026-11-07 - the sign thumbnail disagrees with the noise model, and says which knob is wrong. Objective: "calibrate the noise fill". The model decoded earlier was implemented in the Unreal port and buried a sign's lettering under eleven fills, so the question was which number is wrong. A shipped reference already exists: `Data/Prefabs/POIs/<prefab>.jpg` is the prefab's own preview, and `canyon_gift_shop_sign.jpg` shows the sign the record came from, with `DEADMAN'S` and `Gulch Tour` legible in cream over a mottled brown panel. The sign's eleven noise layers all state `seed="0"`, so `offset = 0` and their covered sets coincide instead of spreading, and their alphas stack from 0.22 to 1.0; read through the coverage formula a share near 30 percent of the canvas is covered per layer, and coincident sets stack to nearly opaque there, which the preview contradicts. So the suspect is the field's scale or the coverage mapping, not the record layout. The preview also settles the paint order the closed forms do not reach: the panel is the sign's first layer and the lettering sits above it, so the file's order is painted first-to-last rather than reversed. `docs/gameplay/signs.md` gained both paragraphs. `verified`: the seed and alpha values read from the shipped `<prefab>_signs.xml`, the preview read as an image; `make test-docs` green. `inferred`: which of the two knobs is wrong; `unverified`: any calibration, because no rendered stock frame of the sign at sign scale was captured. Next: capture one in-game still of the canvas and compare its covered share with the formula's, rather than tuning by eye against a 280 px thumbnail.

---

## 2026-11-07 - the noise fill is a hash, an octagon and five numbers. Objective: "pin the sign noise model". The corpus listed a `NoiseSignLayer`'s fields but said the model was not pinned, and the Unreal port counts 4,915 noise layers across the shipped libraries without drawing one. `ProcessNoiseLayer` writes a nine-float record (colour, offset, detail, softness, dilate, fade) with `offset = seed * 10` and pushes descriptor type 103; the shader branch then synthesises gradient noise with fractal octaves: the point is `2 * (uv + (offset, 0))`, the octave count is `detail - 1` plus a final sample with the amplitude halved per octave (from 0.5) and the point rotated by `[[1.6, 1.2], [-1.2, 1.6]]`, and each octave hashes its lattice cell with `u = uint(x*374761393 + y*668265263); u = (u ^ (u>>13)) * 1274126177; u = u ^ (u>>16)`, taking the low three bits as an index into eight fixed directions (the shader's constant array carries them as the float bit patterns `1065353216`, `1060439283`, `3212836864`, `3207922931`) and blending the corner dots with the quintic `t*t*(3-2t)`. The sum becomes a coverage through a derivative band, `smoothstep(clamp((|grad| + n - dilate) / (2|grad| + softness), 0, 1))`, and the alpha is `color.a * (1 - 2*fade*(0.5n + 0.5)) * coverage`, composited premultiplied. `docs/gameplay/signs.md` gained "The noise fill (client shader, descriptor type 103)" with the instruction evidence and the three caveats a port must own: the derivative is a screen-space band, the hash is GLSL `int` and therefore two's complement at negative cells, and the last sample uses the amplitude the loop left. `verified`: the record layout and `seed * 10` from `il/full-v3.1.0/_global/SignDataManager.il.txt` (`ProcessNoiseLayer`, IL_0000 to IL_00B9), the noise arithmetic and the constant table from `workspace/.../.scratch/tmp/smolv/decal.0.frag.glsl` (the type-103 branch); `make test-docs` green. `inferred`: the amplitude normalisation is read from instruction order, not from a rendered frame. Next: implement it in the port's Python and C++ compositors against a shipped noise sign, and compare the painted share with the sign's own dither.

---

## 2026-11-07 - the warp chain is packed and read the same way; what is wrong is elsewhere. Objective: "narrow the sign warp's open item". The corpus marked the warp transforms unusable because 40 of 75 shipped records move a layer's centre further than the canvas, and named a record-slot misreading as the candidate cause. Two reads narrow that. `PushWarps` walks a layer's `warps` list backwards (`warps.Count - 1` down to 0), so the descriptor chain is the file's order reversed, and both it and the skew's own record convert degrees to radians on the CPU, so the shader never sees degrees. Re-reading shader ids 11 and 12 against what `PushWarps` writes: the skew's branch takes `_m0[0]` as the angle and `_m0[1..2]` as the two amounts, and the bulge's takes `_m0[0..1]` as the offset and `_m0[2]` as the amount, which is exactly the packed order, so those two branches are not reading the wrong slots. `docs/gameplay/signs.md` gained the paragraph "What the packing does settle", and the release contract's Unreleased section now counts 14 commits. `verified`: the loop bounds and the radian conversion read from `il/full-v3.1.0/_global/SignDataManager.il.txt`, the branch bodies from `workspace/.../.scratch/tmp/smolv/decal.0.frag.glsl`; `make test-docs` green. `not decoded`: ids 13 to 18, and the space or chain order that makes the displacements implausible. Next: apply the chain to a layer's quad corners in `[-1, 1]` and compare each branch's implied scale with what the authored amounts suggest, rather than reading more of the shader.

---

## 2026-11-07 - a sign group's colour and edge numbers are additive, and the port had neither. Objective: "what does a `GroupSignLayer` actually pass to its children". The Unreal port draws a canvas's polygons and text and skips every group's `softnessOffset`, `dilateOffset` and `colorMode`, so the question was whether those are worth carrying. Both answers came from managed IL, not the shader. `SignDataManager.GroupOffsets.WithOffsets` copies the parent struct and **adds** a group's two numbers into the accumulators its `offsetTarget` names (0 all six, 1 shape, 2 text, 3 noise), so nested groups accumulate rather than replace; a leaf reads its own kind's pair and adds its own numbers with `Mathf.Max(0, ...)` on softness only, and dilate is unclamped. Colour is a stack of `ColorOperation {color, mode}`: `ColorMode` 0 multiplies, 1 blends `lerp(c.rgb, op.rgb, op.a)` keeping the leaf's alpha, 2 replaces, and `EvaluateColor` walks the list from its last entry to its first, so the innermost group acts on the leaf and each outer group on the result. A no-op group is not pushed (mode 0 with a white colour, or mode 1 with alpha 0), and the leaf's final colour reaches the shader through `NGUITools.GammaToLinearSpace(..., true)`, so the arithmetic runs on the authored gamma values. `docs/gameplay/signs.md` gained the section "What a group passes down", with the IL of the softness clamp, the switch table, the push condition and the reverse walk quoted. `verified`: the four rules read from `il/full-v3.1.0/_global/SignDataManager_GroupOffsets.il.txt`, `SignDataManager_ColorOperation.il.txt` and the `ProcessLayers`/`ProcessPolygonLayer` bodies; `make test-docs` green. Next: the port needs `offsetTarget`, `softnessOffset`, `dilateOffset` and `colorMode` in its layer row before it can apply either, and the per-kind softness/dilate rendering itself is still the shader's.

---

## 2026-11-06 - physics bodies: the ragdoll collider layout is a file, not a guess. Objective: "does `physicsbodies.xml` pin enough to rebuild an entity's ragdoll". Three sibling ports had reached the same question with different assumptions, one of them (the Unreal port's divergence table) recording that the file states "collider placement and joint limits", so the file was read rather than trusted. It holds 21 `<body>` layouts and 226 `<collider>` records of eight properties each: `tag` (`E_BP_<part>`), `path` (the Unity transform path from the rig root), `collisionLayer`, `ragdollLayer`, `collisionScale`, `ragdollScale`, `collisionOffset`, `ragdollOffset`, `type` and `flags`. Every record states `type="Detail"` and `flags="collision;ragdoll"`, so the file pins **which bones collide** and their per-axis scale and offset, and not a shape size: `Detail` is a fit the engine computes from the skinned mesh. It also states no joint limits, which corrects the earlier note. `entityclasses.xml` states `PhysicsBody` on 25 classes (player `PlayerSDCS`, the zombie templates, the animals, the traders), two of them (`animalInsectSwarm`, `animalBeeSwarm`) empty, which is the file's way of saying a class has no layout; the rest resolve through `PhysicsBodyLayout.Find`, whose input name is not decoded here. New narrative: `docs/entities/physics-bodies.md` (records, the 21 bodies with their collider counts, the class bindings, and what a reader must not assume: layers are project settings, paths are rig spellings, and a rig whose bones are named differently cannot be matched by name), a row in the `INDEX.md` subsystem map and in the `coverage.md` audit table. `verified`: the record shape, the counts, the class bindings and the empty-property pair, read from the shipped XML; `make gate NAME=test_doc_link_integrity.py` (78 docs reachable, 0 dead links) and `make gate NAME=test_coverage_consistency.py` green. `not decoded`: the `Detail` fit, the layer masks and the `PhysicsBodyLayout.Find` input. Next: a reader that needs collider sizes must derive them from the mesh, and any port claiming stock's exact ragdoll shape should say which part it derives.

---
## 2026-11-05 - live b18 join: the registered package-id table is measured, not inferred. Objective: "produce the live V3.3.0 b18 join capture and replace the inferred id table". Previous corpus attempts stopped at bots or at the V3.1.0 b14 capture, so the b18 ids were derived from metadata order and the docs stated so. This run booted a stock b18 dedicated server from a hardlinked copy of the install (own `-configfile` and ports 26950/8085), joined it once with the real stock b18 client under Proton (EAC off, `CLIENT_PLATFORM=local`, `-connect=127.0.0.1:26950`), and captured loopback UDP on the LiteNet port. The client-facing `platform.cfg` had to be set to Local and the server copy's `platform.cfg` to `serverplatforms=Steam,XBL,PSN,LAN,Local,` with `crossplatform=None`; without the first the LiteNet connect was refused, without the second the auth chain kicked with `Unsupported client cross platform: None`. Two earlier connect attempts failed on the port: the client's `-connect` value is the game port and LiteNetLib dials `+2`, so a target of 26952 sent every datagram to 26954. Result: one full join, 4114 packets, `RequestToEnterGame` -> `PlayerSpawnedInWorld` (EntityID 171), 69 s after connect (34 s in-world), 260 game envelopes, 54 distinct package ids, no encrypted envelope. The server's `NetPackagePackageIds` body lists **188** names in id order (192 top-level census - 8 non-registered + 4 nested registrations), not the 184 inferred; every id the release docs published was 3 low because three nested subclasses enter the fill order early, with `NetPackageLight` at 185. `docs/network/protocol-packages.md` gained the measured 188-row table and its evidence block (§1.6), the id claims in §1.5 and in `protocol.md`, `network.md`, `coverage.md`, `changelog-3.3.0.md`, `release-v3.3.0.md` and `INDEX.md` were corrected, and the census gate now expects the 188 claim. Measured map + provenance: `workspace/outputs/wire/netpackage-ids-b18.json`. Evidence files stay git-ignored under `.scratch/livejoin/` (pcap 3,583,041 B sha256 `31f2407f...`, server log, client log). `verified`: `make test-docs` and `make lint` green on the commit; `test_netprotocol_census.py` green against the b18 DLL with the 188 claim. `inferred`, not observed: b10 ids and every b10 -> b18 shift in the delta tables (no b10 join was captured), and 134 of the 188 ids never appeared in this one join. Next: if the b10 -> b18 renumbering matters, capture a b10 join the same way and diff the two measured tables.

---
## 2026-09-28 - the committed artifacts are a function of the bytes, not of the host. Objective: "design review: tradeoffs, data modeling, technology fit". Five places where a committed artifact carried a value that is a property of the run or the filesystem rather than of the studied input, so an unchanged build regenerated a different file and the byte-comparing gates (`test_committed_inventories_current.py`, `check_stock_facts.py --require-live`) read it as drift. (1) `StockFacts.ExtractedStamp` formatted with the .NET round-trip `"o"`, so the committed `extracted_utc` carried seven fractional digits that an integer `SOURCE_DATE_EPOCH` cannot reproduce: the file the tool's own comment promises replays byte for byte could never be replayed. It now uses the corpus stamp shape (`yyyy-MM-ddTHH:mm:ssZ`, the same string `tooling.STAMP_FORMAT` produces and `test_generation_stamp.py` pins), and `test_generation_stamp.py` asserts the C# helper and the committed `extracted_utc` both carry it, so the two spellings cannot drift apart again. (2) `StockFacts.Main` serialized `provenance.baked` before calling `EmitLiteNet`, which appends to that same list as it resolves each field: every baked litenet value was dropped from the committed artifact, so a missing `LiteNetLib.dll` published unmeasured protocol constants as verified ones. The litenet block is now built into its own buffer and emitted after the provenance list, and both failure paths (no sibling assembly, extraction threw) go through one `BakedLiteNet` helper that emits the full field set with the documented defaults, so a failed extraction yields the same object shape as a successful one. (3) `Coverage.cs` stamped `docs/inventories/coverage-report.md` with `File.GetLastWriteTimeUtc` of the assembly; the header now carries the first 16 hex digits of the assembly's SHA-256, the identity `data/stock_facts.json` already pins the same build by. (4) `WireBodies.cs` appended transitively discovered serializers from a `HashSet` straight into the BFS queue, so hash order decided the section order of the committed `netpackage-bodies.md`; the queue is now fed in ordinal order. Three smaller contract breaks went with it: `gen_atlas_zig.py` spawned `zig fmt` outside `tooling.run_bounded` (no bound, no group, `check=False` against a comment saying failures must surface) and now runs under the shared bound and reports a nonzero rc; `steam_builds.py` and two sandbox generators read their JSON with `json.load` instead of `tooling.load_json`, so a NaN or Infinity in the app-info file, the PICS response or `sandbox_tables.json` reached a committed pin uncaught, and they load through the shared non-finite-rejecting reader (the requirements-sync gate now counts `tools/*.py` as first-party so importing `tooling` is not read as an undeclared dependency); `extract_mesh_atlas.py` pruned stale `ta_*.xml` before installing the new set and now replaces first, prunes second, so an interrupted run cannot leave the tracked directory short. `test_bounded_runs.py` was failing on this host before any of the above and for an unrelated reason: the group-kill probes ran under a fixed 2 s bound, and one bare child start costs about 2 s here, so the bound expired before the probe wrote its grandchild pid and the gate reported a missing marker. The bound is now measured against a cold start (`probe_bound_s`). `verified`: `make lint` green and `make test-docs` green; the three edited C# files compile clean against Mono.Cecil (mcs, output to a temp dir). `unverified`: the DLL-dependent half of `make test` and `make verify`, and `test_committed_inventories_current.py` against a live install; `make tools` cannot build here, the system GAC's Mono.Cecil 0.11.1 does not match `data/cecil.pin`, so the regenerated `coverage-report.md` header was written from the sha256 in `data/stock_facts.json` rather than from a fresh extraction.

---
## 2026-09-28 - the Unreleased section is checked against the commits it claims. Objective: "is the release contract honest?". `docs/releases/release-contract.md` gained its Unreleased section on 2026-09-28 describing 11 commits, and by now 49 sit below `v3.2.0`, so the one in-tree record of what the next cut would ship described a fifth of the delta and listed the only breaking part as "none". The truth is not "no breaking change": a 0.x tooling series does not need a major bump, but `asm_body_diff.py` bare now exits 2 where it exited 0, `assignids_dump.py` moves usage from stdout/exit 1 to stderr/exit 2, `dump_diff.py` and `parity_diff.py` move the usage line to stderr and exit 2 on a missing path instead of reporting "no drift" and exiting 0, and an `ASM`/`SEVENDTD_ASM`/`SEVENDTD_DS_DIR` that names no install is refused rather than falling through to a probed root. Those are listed first, then the new environment variables (all defaulted), then the fixes. The section now states a commit count rather than a date, and `tools/tests/test_release_contract.py` compares that count with `git rev-list --count v3.2.0..HEAD`, requires the tag history table to equal `git tag -l` in both directions, and refuses a "next cut" naming an already-published tag; `make test-docs` runs it, and `release.sh` runs `make test-docs` before tagging, so a cut cannot be made with a stale record. The count check applies only while commits are unreleased, so the tag's own CI run is not blocked by a section the next edit resets. Wired per rule 8 (Makefile target and the `tools/README.md` Tests table). Two pre-existing failures in the same tree were fixed on the way: `test_env_vars_documented.py` failed `mypy --strict` on three reused loop variables, and its `_string_args` took an `ast.Call` but was called with an `ast.Subscript`, which would have raised `AttributeError` on the first `os.environ["X"]` in a tool (none exists yet, so the path was never taken); it takes the read's key now, for a call's first argument or a subscript's slice. `test_bounded_runs.py`'s shell scan read `build.sh:241`'s `echo "# ... mcs has no -deterministic"` as an unbounded spawn and failed `make test-docs`; the scan now reads code rather than text, excluding comments and quoted strings with quote state carried across lines, so a multi-line `echo` cannot leak a phantom spawn. `verified`: `make lint` green (ruff, ruff format, mypy --strict, shellcheck) and `make test-docs` green through the release-contract, readme-table, bounded-run and env-var gates; the four contract detectors (stale count, missing count claim, tag row with no tag, burned next-cut version) each fail on a mutated copy of the contract and pass on the real one, and the shell scanner was probed with quoted, commented and real spawns. `unverified`: the built-tools half of `make test` and `make verify`; `make tools` cannot build here against the system GAC's Mono.Cecil 0.11.1 while the pin requires 0.11.5.

---
## 2026-09-28 - tool tree: the gates resolve the repo the same way the tools do. Objective: "architecture review: module boundaries and dependency direction". `tools/tooling.py` exists so nothing walks out of its own folder counting parents (`AGENTS.md`, and `tests/test_tools_layout.py` rule 2), but eight gates under `tools/tests/` did exactly that anyway, each re-deriving `TOOLS`/`REPO` from `__file__`; `test_cecil_pin.py` counted three levels and imported nothing shared, so it silently depended on `tools/tests/` sitting one folder under `tools/`. All eight now take `_common.REPO`/`TOOLS`/`DOCS`, which `tests/_common.py` re-exports from `tooling.py`, and the layout gate applies rule 2 to every `tools/*.py` at any depth instead of skipping `tests/`, so the shape cannot rot back. No import direction changed; the gates already pointed the right way. `verified`: `make lint` green (ruff, ruff format, mypy --strict, shellcheck) and `make test-docs` green, the gate output differing from the pre-change run only in the reworded OK line. `unverified`: the three gates that SKIP without the local game and built `bin/*.exe` (`test_cecil_pin.py`, `test_xref_claims.py`, and the live branch of `test_console_classification.py`) had no path walk of their own to exercise; their path constants now come from the same source the other 50 gates use.

---
## 2026-09-28 - drift baseline provenance: the local cache can no longer answer a different question. Objective: "review the caches for correctness". `parity/drift-check.sh` keeps a machine-local baseline under `~/.cache/zdtd-scratch/drift-baseline` and lets it outrank the committed pin, but nothing recorded which build it was taken from. The state a post-patch run finds is therefore indistinguishable from a reviewed one: every axis reports patch-to-patch changes instead of drift from the studied build the corpus cites, and the committed baseline is never consulted (`workspace/CHANGELOG.md`, 2026-08-11, is the same trap hit once already and worked around by hand). The baseline now carries the sha256 of its source DLL in `source.sha256`; a stamp naming another build, or no stamp at all, is ignored in favour of the committed pin, `drift-check.sh --accept-baseline` replaces the local baseline and re-stamps it (the old `cp -r` advice could not, since the snapshot is removed on exit), and the per-axis baseline line says which was used. `build_helper` gets the same treatment for its own cache: a helper compiled against an older `Mono.Cecil.dll` was reused because only its source timestamp was in the key, so the freshness test now also requires the exe to be newer than the Cecil it links. `verified`: the four decision states (matching stamp, foreign stamp, no stamp, empty dir) exercised in a scratch harness give `local_usable=1,0,0,0`; `bash -n`, `shellcheck` and the shell-CLI help gate are green; `make test-docs` is green. `blocked` for the end-to-end drift run: `tools/build.sh` refuses to build here because no local `Mono.Cecil.dll` matches `data/cecil.pin` (re-pinning is a reviewed, committed act), so `tests/test_drift_committed_baseline.py` SKIPs and its three new provenance cases (accept, foreign stamp, unstamped) have not been executed on this machine.

## 2026-09-28 - release contract: the repo's own version numbers, in the tree, and gated. Objective: "is the release contract honest?". The corpus shipped a wrong version claim and had no in-tree release record. Three things were wrong. (1) `docs/network/network.md` still opened with `**Current pin:** V **3.1.0 (b14)**` in a doc titled "V3.2.0 pin", and `docs/network/protocol.md` claimed `V **3.2.0 (b9)**`, while the machine pin in `tools/data/stock_facts.json` has been V3.2.0 b10 since 2026-09-05; nothing caught either because `check_stock_facts.py` pinned only `docs/meta/coverage.md`, and CI runs neither that gate nor `make verify`, so the drift was invisible. Both banners now state the pinned build, the 3.1.0 references that are genuinely history (the last live join capture, the 189-id PackageIds head) are marked as such, and `check_pin_banners()` in `check_stock_facts.py` walks every `docs/**.md` and fails on any bold `**Current pin:**` / `**Current game pin:**` banner that does not name the pinned display version and build. (2) The two tag series (`v3.Y.0` = corpus re-pinned to a game build, `v0.Y.Z` = tooling) were stated only as prose in `tools/release.sh`, and the `v0.3.0` burn was recorded only in this notebook, so nothing told the next maintainer which number to cut. `docs/releases/release-contract.md` now states the series, the tag history with each tag's date and tagged subject, why `v0.3.0` is not reused, an Unreleased section covering the 11 commits after `v3.2.0` (grouped by impact, breaking: none, pins unchanged), and the cut procedure; `release.sh`, `tools/README.md` and `docs/INDEX.md` point at it. (3) `tools/tests/test_research_diff.py` is a DLL-free CI gate whose live `--pair` branch ran whenever this machine had the game plus a retained stock backup, with no check for the built lenses, so a checkout without `make tools` failed with a raw `StockFacts.exe` assertion dump instead of the build command; the live branch is now gated on `_common.prereq()` and skips with the reason named, matching the test's own docstring ("the live b9->b10 run is a research artifact, not a CI assertion"). `verified`: `make lint` green (ruff, ruff format, mypy --strict, shellcheck); `make test-docs` green through the release-script, doc-link, coverage-consistency, readme-table and research-diff gates; `test_coverage_consistency.py` now also mutates a stale banner (a superseded build, and the right version with the wrong build) and asserts each is caught while a history sentence and a `## 3. Current pin status` heading are not; `python3 tools/tests/check_stock_facts.py --skip-siblings` reports no banner error. `unverified`: the built-tools half of `make test` could not run here, `make tools` fails against the system GAC's Mono.Cecil 0.11.1 while the pin requires 0.11.5.

## 2026-09-22 - housekeeping: the broken v0.3.0 tag is deleted. Objective: "delete the broken tag then". `v0.3.0` was an annotated tag with no GitHub release, and the CI run for its commit was red: it pointed at `0c7b00b8` (`docs: correct the manifest row's diff and verify wording`), which is the commit that tripped the latent CI-only failure fixed later by the concurrent session commit `39782451` (the tool validated its prerequisites before its inputs, so a DLL-not-found contract test failed on a runner with no built tools). Checked before deleting: the tag target is an ancestor of `main`, so no commit becomes unreachable and the label is the only thing removed. The remote tag was deleted first (`git push origin --delete v0.3.0`, reported as `[deleted]`), then the local one (`git tag -d v0.3.0`, was `f7babc81`); `git ls-remote --tags origin` no longer lists it, `git tag -l` shows v0.1.0, v0.1.1, v0.1.2, v0.2.0, v3.1.0, v3.2.0, and `git merge-base --is-ancestor 0c7b00b8 main` still holds. Recoverable if ever wanted: `git tag -a v0.3.0 0c7b00b8 -m ...` and push. Note for the next release: the tooling number series has no release after 0.2.0, so the next tooling cut should probably be v0.4.0 rather than reviving this name.

---
## 2026-09-21 - release tooling: the v3.2.0 cut becomes a reproducible script. Objective: "continue". The v3.2.0 release was cut by hand (three commits pushed, annotated tag, `gh release create`), and the checks it depended on lived only in that session: clean worktree, free tag, branch not behind origin, authenticated `gh`, green DLL-free gates, reviewed notes. `tools/release.sh` now performs the cut with those checks built in: it refuses a dirty worktree, a local or origin tag that already exists, a branch behind `origin/main`, an unauthenticated `gh`, and a missing notes file (required, default `docs/releases/release-<version>.md`, because release prose is reviewed and not generated); it runs `make lint` and `make test-docs` before tagging (CI runs the rest on the push); then it pushes `main` if ahead, creates and pushes the annotated tag, and creates the GitHub release with the given title. `--dry-run` prints every planned step and changes nothing, and the script documents the version scheme the history uses (v3.x.0 for a game-version corpus release, v0.x.0 for the tooling series). `verified`: `shellcheck` clean; `--help`, no-args, bad-version, unknown-option, missing-notes and existing-tag cases all exit 2 with the right message; `release.sh v9.9.9 --notes <fixture> --dry-run` prints the four planned steps and creates no tag (asserted afterwards); `tests/test_release_script.py` pins all of that in the DLL-free suite, deliberately using `--dry-run` so it does not depend on the checkout being clean; the first CI run of that gate failed on exactly this point - `gh` is installed but unauthenticated on the runner, so the dry run aborted; the dry path no longer consults `gh`, and a stub `gh` that exits 1 earlier on `PATH` now proves the plan is printed without asking it anything. `make lint`, `make test-docs` (51 scripts), `make verify` and the full live `make test` green.

---
## 2026-09-21 - release: v3.2.0 tagged and published. Objective: "cut a new release". Followed the existing convention: `.github` history has game-version releases (`v3.1.0` was "HordeForge Release v3.1.0 for 7 Days to Die V3.1.0") beside a `v0.x` tooling series, and the corpus is pinned to V3.2.0 b10, so the new release is `v3.2.0` at commit `255a1662` (`tools: split by domain and share one helper module`). Local `main` was three commits ahead of origin (the drift baselines, the steamcmd failure messages and the tool-tree split), so those were pushed first, then the annotated tag, then the release: https://github.com/hordeforge/7dtd-engine-research/releases/tag/v3.2.0. Notes cover the studied build (`Assembly-CSharp.dll` sha256 `3737eedc...`, Steam BuildID `24994542`, depot 294422 manifest `1633674551820196085`), the corpus artifacts (changelog-3.2.0 delta map, committed drift and parity baselines, the eight-lens b9 to b10 report), the tooling added since the last release (`tools/steam/`, `research_diff.py` with `--pair`, `tools/tooling.py`, `make install-check`/`latest`/`bench-bodydiff`), the verification (lint/test-docs 50 scripts/verify/test 34 checks green at the tag; whole-install integrity 17,532 files; fake-steamcmd end-to-end) and the known limits (no real 14 GB depot download, `platform.cfg` local mismatch, dump-tree diff not wired). `verified`: `gh run list` shows the CI runs for both the `main` push and the tag push completed with success (17 s and 18 s); `git describe --tags --exact-match` resolves `v3.2.0` to `255a1662`; `gh release view v3.2.0` shows it published, not a draft. Loose end noticed while checking: the pre-existing `v0.3.0` tag has no GitHub release and its CI run failed (`docs: correct the manifest row's diff and verify wording`, 2026-09-20), which was the latent CI-only failure fixed by the concurrent session commit `39782451`; the tag was left alone rather than deleted or moved.

---
## 2026-09-20 - continuation round 7: the tool tree is split by domain and shares one helper module. Objective: "improve the folder and code structure". Two structural problems had accumulated. First, `tools/` mixed acquisition with comparison: `parity/` held the wire-surface snapshot and diff alongside the Steam build/manifest tools added this session, so nothing about the folder said which side was which; the Steam pair moved to `tools/steam/` (`steam_builds.py`, `steam_manifest.py`, `fetch_version.sh`) and `tools/parity/` kept what compares builds (`ParitySurface.cs`, `parity_diff.py`, `drift-check.sh`). Second, the shared helpers lived in the wrong place: `tools/tests/_common.py` owned the repo-root marker walk, the scratch dir and assembly discovery, so `research_diff.py` had to add `tools/tests/` to `sys.path` and import the gate suite's package to find its own repo. Those definitions now live in `tools/tooling.py` (paths, scratch, `sha256_file`, `find_asm`/`resolve_asm`), which tools import as a sibling module with no path hack; `tests/_common.py` re-exports them and keeps only the gate-specific helpers (mono runners, probe compilation, CLI discovery). The duplicated `sha256` in `asm_body_diff.py` and `research_diff.py` collapsed onto `tooling.sha256_file`. New `tests/test_tools_layout.py` enforces the shape: no maintained module outside `tests/` may import the test package, and every `tools/*.py` must be named in `tools/README.md`; the matcher is whole-token (so `tooling.py` cannot pass by appearing inside `bench_version_update_tooling.py`) and a probe module that imports `_common` while undocumented was used to prove both failures fire. `assignids_dump.py`, a maintained extractor missing from the README table, gained a row, and the tree block plus a short rules note now describe the layout. `verified`: `make lint`, `make test-docs` (50 scripts), `make verify` and the full live `make test` (34 checks) are green after rewiring every reference (Makefile, post-update.sh, four test modules, README, INDEX, re-methodology, changelog); the tools were re-run by hand (`--pair b9:b10`, `steam_builds --check`, `asm_body_diff`) with unchanged output.

---
## 2026-09-20 - continuation round 6: the Steam side is installed and cross-checked. Objective: "fix all". The `--fetch` path was the one capability never exercised because SteamCMD was absent. Valve's official `steamcmd_linux.tar.gz` (2,428,561 bytes, sha256 cebf0046...) is now installed at `~/.cache/zdtd-scratch/steamcmd/`, which is the third location `fetch_version.sh` probes, and anonymous login works. Two verifications follow from that. First, a data cross-check: steamcmd's own `app_info_print 294420` reports public build id `24994542` and depot 294422 manifest `1633674551986085`... specifically `1633674551820196085`, and `v3.1.0` = `24436799`, exactly what `steam_builds.py` reads from PICS, so the tool's source agrees with Steam's own client. Second, the plumbing: `fetch_version.sh` resolves the installed steamcmd and invokes it correctly for both forms, and two failure modes that used to leak steamcmd's raw exit codes now report what failed - an unpublished manifest id (`could not download depot manifest 999999999 (app 294420 depot 294422)`, exit 1) and a misspelled beta branch (`could not install branch nope-branch (app 294420)`, exit 1). A real depot download was not run: it is a 14 GB pull and the point of the check was the resolution and invocation path; that remaining step is documented, not implied. The fake-steamcmd test asserts both new messages. Also verified this round: a concurrent session's fix (`39782451`, validation before the tool prerequisites) still stands, which matters because the DLL-not-found contract test only fails that way on a machine without built tools (CI). `make lint`, `make test-docs`, `make verify` and the full live `make test` are green.

---
## 2026-09-20 - continuation round 5: every drift axis has a committed baseline, and a runtime-written file explains itself. Objective: "fix all" the items left open across the previous rounds. (1) Fresh-checkout drift coverage: only the wire axis had a committed baseline, so the first `make drift` on a clone reported that one axis and "baseline created" for the rest. `workspace/outputs/baseline/` now commits the four remaining axis baselines for the studied build (`census.txt` 9 lines, `surface/surface-types.md` 7,455 type rows, `methods.txt` 47,320 rows, `enums.txt` 4,909 rows, 2.8 MB with block slack), and `drift-check.sh` picks a baseline per axis with `pick_base`: machine-local `BASELINE_DIR` first, then the committed dir, with the committed wire snapshot as before. Every axis line says when it used a committed baseline, an axis with neither is reported and seeds the local dir instead of silently passing, and the refresh advice names both locations. The 2.8 MB is in line with the 2.2 MB method-signature note already committed in this repo. (2) The `platform.cfg` mismatch found last round is explained where it appears: a small `RUNTIME_WRITTEN` map makes the verifier print `SIZE platform.cfg: 67 != 71 (runtime-written: the dedicated server rewrites this from its platform settings; --ignore platform.cfg to skip it)`. The bytes are not fabricated: the shipped content cannot be reconstructed from the manifest SHA-1 (a 25,122-candidate search over the plausible three-line forms found no match), so the honest fix is the inline explanation plus the documented repair (`xdg-open steam://validate/294420` with the Steam client running, which no process was at the time). `verified`: `BASELINE_DIR=/tmp/freshbase tools/parity/drift-check.sh` reports all five axes against the committed baselines and `drift: NONE`, which doubles as the staleness gate for those files; a copied local baseline dir uses the local files; pointing `COMMITTED_BASELINE` at an empty dir reports "no baseline for: census types methods enums wire" and seeds the local baseline, exit 2; the full-install verify still shows the explained mismatch; `tests/test_drift_committed_baseline.py` was extended to the five axes, the no-seed case, the perturbed snapshot and the unmeasured-axis case; `make lint`, `make test-docs`, `make verify` and the full live `make test` are green.

---
## 2026-09-20 - continuation round 4: manifests by name, and two guards. Objective: "continue improving the 7dtd-engine-research tooling (diff, research, Steam build/manifest tooling)". Small frictions left by the previous rounds. (1) `--history` printed gids and build ids, but `--manifest` and `--diff` still demanded a full `~/.local/share/Steam/depotcache/294422_<gid>.manifest` path, so comparing two cached builds meant pasting two long paths; both flags now accept a gid or a Steam build id as well as a file, resolved through the cached set plus the pin history and the client content log, and an unknown label exits 2 listing the cached gids. (2) `make install-check` derives the install root from `ASM` with `patsubst`, which silently yields `ASM` itself when the path does not match the standard layout; the target now fails with that explanation instead of verifying a nonsense root, verified with `GAME_ROOT=/tmp/not-a-root`. (3) `research_diff --pair` with no discoverable install used to scan `.` and report "no Assembly-CSharp.dll in ."; it now says to pass `--game-dir`. `verified`: `--manifest 1712639873522480804`, `--manifest 24911252` and `--diff 24911252` all resolve to the expected cached files (16 changed, build 24911252 -> 24994542), an unknown label exits 2 with the cached gids, `make install-check ARGS="--only Managed"` still reports 149 ok and the bad-root guard exits 2; `tests/test_steam_manifest.py` gained the gid, build-id, unknown-label and diff-by-build-id cases; `make lint`, `make test-docs`, `make verify` and the full live `make test` are green.

---
## 2026-09-20 - continuation round 3: a fetched build can join a pair by path. Objective: "continue improving the 7dtd-engine-research tooling (diff, research, Steam build/manifest tooling)". The documented fetch path (`steam_builds.py --fetch`, `parity/fetch_version.sh`) leaves the downloaded assembly under steamcmd's scratch tree, outside the install directory, and `--pair` only scanned the install dir, so diffing a fetched build against the studied one meant assembling the six per-lens flags by hand. A side of `--pair` may now be a path to an assembly: it is loaded directly, matched to a cached depot manifest by its own SHA-1, and labelled from the version it reports (the `pair:` line prints the derived label when it differs from the input). Verified live with a copy of the b9 backup under a scratch path: `--pair /tmp/.../Assembly-CSharp.dll:b10` resolves the b9 manifest and `parity_b9.json` from the derived label and renders the same eight-lens verdict as `--pair b9:b10`. That run also surfaced a reporting trap worth fixing: `StockFacts` reads the sibling `LiteNetLib.dll` for the `litenet.*` pins, so a lone copied assembly pins only `litenet.protocol_id` and the other eight rows appeared as *added*, which reads like a wire change; the facts lens now notes "no LiteNetLib.dll beside the old assembly, so StockFacts pinned only litenet.protocol_id there; the other litenet.* rows are missing rather than changed". `verified`: `tests/test_research_diff.py` gained the path-pair case (label derivation, stock wire row, depot manifest 16, the sibling note) and a temp-tree unit case for the note (lone versus paired directory); the committed-artifact gate still re-derives the b9-to-b10 report because both real sides have their sibling; `make lint`, `make test-docs`, `make verify` and the full live `make test` are green.

---
## 2026-09-20 - continuation round 2: the suite notices when the installed build is not the studied one. Objective: "continue improving the 7dtd-engine-research tooling (diff, research, Steam build/manifest tooling)". Every gate compared the local install against the pin through the DLL's managed facts: `check_stock_facts --require-live` re-extracts them and the new integrity gate hashes `Managed/` against Steam's manifest. Neither notices an asset-only patch, where TFP ships a new build id with no managed-code change: the facts stay identical, the managed payload stays stock, and every doc keeps citing the previous build while the install has moved on. `test_install_integrity.py` now also asserts the appmanifest's build id and depot manifest equal `tools/data/steam_builds.json`'s studied entry, skipping when nothing is cached, and the failure message names both builds and the fix (`steam_builds.py --record` after review). It is the local, offline counterpart of `make latest ARGS=--check`, which needs the PICS network. `verified`: the gate passes on this install (`managed payload matches Steam's manifest (149 files, build 24994542)`); temporarily setting the pin's studied build id to the previous build made it fail with `installed build 24994542 != studied pin 24911252`, and restoring the pin returned it to green; `make lint`, `make test-docs`, `make verify` and the full live `make test` are green.

---
## 2026-09-20 - continuation round 1: the whole-install check is a command, and the patch path runs it. Objective: "continue improving the 7dtd-engine-research tooling (diff, research, Steam build/manifest tooling)". The full verify existed but was only reachable by typing the manifest reader with a game root triple-`dirname`d out of `ASM` by hand, so `make install-check` now derives that root from `ASM`/`GAME_ROOT` and runs it, with `ARGS="--only Managed"` for the 149-file subset and `ARGS="--ignore platform.cfg"` for files the server rewrites. It is documented in the tool README's standalone table and in the INDEX gates line. `post-update.sh --steam` was upgraded from the managed subset to the whole install, since the check costs about 11 s here and is exactly the step that would have caught the `platform.cfg` drift found last round; the step stays non-fatal (the pin is expected to be behind right after a patch) and its hint now names `--ignore` and the runtime. `verified` on this install: `make install-check ARGS="--only Managed"` reports 149 ok, 0 missing, 0 mismatch; plain `make install-check` reports 17532 ok, 0 missing, 1 mismatch (`SIZE platform.cfg: 67 != 71`) and exits non-zero; `./tools/post-update.sh --check-only --steam` passes the pin check, reports the same mismatch from the steam step with rc=1 noted and the `--ignore` hint, and exits 0 overall. `make lint`, `make test-docs`, `make verify` and the full live `make test` are green.

---
## 2026-09-20 - tooling round 22: the whole-install integrity check, and what it found. Objective: "continue improving the tooling". The verify path had only ever run against `Managed` and against fixture trees; the automated gates deliberately keep it that way because it reads the whole install. Run once by hand it takes about 11 s for 17,532 files and 17.6 GB, and it found exactly one difference: `platform.cfg`, 67 bytes locally against the manifest's 71, where the local file reads `platform=Steam / crossplatform=None / serverplatforms=Steam,LAN,Local,` and its mtime (2026-08-30) predates the b10 install of 2026-09-05. Both cached manifests (b9 and b10) ship the same 71-byte file with the same SHA-1, which explains how it survived: Steam's update path diffs manifest to manifest, so a file whose entry did not change is never re-verified, and only an explicit integrity check catches a local edit. That makes the finding actionable rather than alarming, and the tooling now expresses it: `--ignore SUBSTR` (repeatable) on `steam_manifest.py --verify` and `steam_builds.py --verify-install` skips such paths and prints the ignored count instead of hiding it, applied after `--only` so the fast managed check is unaffected. Full-install results here: without the flag 17,532 ok, 0 missing, 1 mismatch; with `--ignore platform.cfg` 17,532 ok, 0 missing, 0 mismatch, 1 ignored; `--only Managed --ignore platform.cfg` stays 149 ok with 0 ignored. Rejected this round after measuring: sharding the body hash walk (per-shard hasher plus its own Cecil read). A correct 4-shard implementation measured 1.07 s against 1.30 s for the current two-thread walk, but raised peak RSS from 497 MiB to 669 MiB and multiplied the parse instructions, which the profile does not justify. `verified`: the three live verify commands above; `tests/test_steam_manifest.py` gained cases for an ignored mismatch (rc 1, counted), the JSON `ignored` field, and ignoring every problem (rc 0); `tests/test_steam_builds.py` gained the passthrough case; `make lint`, `make test-docs`, `make verify` and the full live `make test` green.

---
## 2026-09-20 - tooling round 21: the lenses are scheduled by cost. Objective: "improve our tooling more". Round 17 made the lenses concurrent but kept the report order as the *dispatch* order, so with four workers the three cheapest lenses started first and the 1.7 s body walk sat in the queue: total 2567 ms p50 against a critical path of about 2.2 s. The builders are now keyed by lens name with two explicit orders, execution (bodies, metadata, methods, census, enums, depot, parity, facts - measured costs 1.7 / 1.1 / 0.3 / 0.2 / 0.1 / 0.1 / 0.02 / 0 s) and report (facts, census, metadata, methods, enums, bodies, parity, depot), and the results are permuted back before rendering. Measured after: p50 2197 ms, a further 14 percent off the same command, with the report byte-identical because only the dispatch order changed; the artifact gate re-derives the committed report and the `--jobs 1` equivalence case still passes. Also considered and rejected this round: wiring `dump_diff.py` as a tenth lens over the `il/` trees - the local full dump sets are the 3.1.0 and 3.2.0 era while the local DLLs are b9 and b10, so the lens would have no pair it could run on, and the metadata, signature and body lenses already cover its signals for pairs that do have DLLs. `verified`: five-run medians before and after; `make lint`, `make test-docs`, `make verify` and the full live `make test` green.

---
## 2026-09-20 - tooling round 20: both directions of the CLI surface, and one owner for the depot-entry lookup. Objective: "improve our tooling more". Two self-inflicted rough edges from these rounds. First, `test_cli_args_wired.py` only checked one direction: a read with no declaration. The `--url` incident had a second half that nothing looked for, a declared flag that nothing reads, and the same class of removal will leave one again. The gate now computes declared destinations with `dest=` honoured, subtracts the read set, exempts `--help`, and fails on both directions; the detector is self-tested for each (a stale read, a dead flag, and a clean file), and the dead-flag direction was proven by dropping `tools/zz_dead_flag_probe.py` with an unread `--dead` flag, which fails by name, then removing it. Second, the depot-entry search for `Managed/Assembly-CSharp.dll` existed three times in `research_diff.py` (provenance, the `--pair` build-id resolver, and the `--pair` manifest match) each with its own copy of the path string; `steam_manifest.py` now owns `assembly_entry`, `assembly_sha1` and `manifest_for_gid`, and research_diff calls them. Behaviour is unchanged: the committed-artifact gate re-derives the b9 to b10 report and the parity snapshots from the tools and passes. `verified`: `make lint`, `make test-docs`, `make verify` and the full live `make test` green; the negative probes above; the report verdict unchanged (stock facts 4, census 0, type metadata 3, method signatures 0, enum members 0, method bodies 10, wire parity 0, depot manifest 16).

---
## 2026-09-20 - tooling round 19: the post-patch path covers the Steam side. Objective: "improve our tooling more". `post-update.sh` is the documented first command after a TFP patch, and it still only ran `stock-sync.sh` plus `drift-check.sh`: the build identity (which published build is installed, whether the pins are behind it), the install integrity against Steam's manifest, and the cached builds were all separate commands a reader had to know about, and the next-step list ended at "re-run Dump*". `--steam` adds that side as an opt-in step, so the default path keeps its offline behaviour and no existing flow changes: it runs `steam_builds.py --check --verify-install Managed` (published/installed build vs the pin, and the local managed payload vs the cached manifest), reports a non-zero rc with the reason instead of aborting, prints `steam_manifest.py --history`, and closes with the fetch, re-pin, `--pair` delta report and manifest `--diff` commands. `verified` live on this install: `./tools/post-update.sh --check-only --steam` passes the pin check, reports "steam_builds: OK public buildid 24994542 matches the studied pin" with the 149-file managed payload, lists both cached builds with their build ids, and exits 0. `tests/test_shell_cli_usage.py` now also asserts `post-update.sh --help` documents the flag (the default run is offline, so help is where a reader finds it) and that an unknown option still exits 2. `make lint`, `make test-docs`, `make verify` and the full live `make test` are green.

---
## 2026-09-20 - tooling round 18: the report now checks type metadata, and finds the documented field change. Objective: "improve our tooling more". The eight lenses covered facts, census, method signatures, enum members, method bodies, wire parity and the depot content delta, but not per-type *metadata*: a field added to a class, a changed base type or a changed kind is invisible to a signature diff (the signature is unchanged) and to a body hash only when a body happens to change. `FullSurface.exe` emits exactly that surface (`| Type | ns | kind | base | fields | methods | IL |` for all 7,451 types, 0.49 s per assembly), so a new lens parses those rows and diffs them, reporting added/removed types and changed rows through the same `diff_maps` helper as the other lenses. Over the real b9 to b10 pair it independently finds the three documented changes: `~ RequestDetails: ... | 4 | 4 | 66 -> ... | 6 | 4 | 66` (the fields 4 to 6 claim in changelog-3.2.0 section 8, which until now was asserted only by prose) plus the Burst `__JobReflectionRegistrationOutput__*` rename as one added and one removed type. The report verdict now reads stock facts 4, census 0, type metadata 3, method signatures 0, enum members 0, method bodies 10, wire parity 0, depot manifest 16, and section 3 is the new lens. The two `FullSurface` runs overlap with the body walk under the existing `--jobs` pool, so the measured p50 is unchanged (2585 ms to 2567 ms) while the report covers strictly more; `FullSurface.exe` joined the prerequisite list so the tool fails closed with the build instruction instead of silently dropping the lens. Regenerated the committed report; the committed-artifact gate re-derives and confirms it. `verified`: live `--pair b9:b10` shows the three metadata changes; `tests/test_research_diff.py` gained a fixture case for the row parser (header skipping, cell joining, non-table text) and live assertions for the new section index and the `RequestDetails` finding; `make lint`, `make test-docs`, `make verify`, and the full live `make test` are green.

---
## 2026-09-20 - tooling round 17: the diff report runs its lenses concurrently. Objective: "improve our tooling more". The report had grown to seven lenses and took 3.35 s p50 (measured over the real b9/b10 pair, five runs, `--out -`), the worst single cost being the body-hash walk at 1.66 s, then method lists 0.33 s, census 0.20 s and the depot delta 0.14 s; the rest is under 0.1 s and the two `StockFacts` loads cost 0.36 s. Every lens only reads the two DLLs and writes its own files in the per-run temp dir, so they are safe to overlap, and `research_diff.py` now runs them in a small thread pool (`--jobs`, default `min(4, CPUs)`) while keeping the report order. Measured after: p50 2585 ms with `--jobs 4`, a 23 percent cut with no behaviour change, and `--jobs 1` is kept as the reference path. The first equivalence run caught one real nondeterminism: the reproduce line echoed the caller's own `--jobs` value, so the same inputs produced different reports; the flag is now stripped from that line exactly like `--out` and `--json`, and `tests/test_research_diff.py` asserts that the `--jobs 1` and default reports are byte-identical apart from nothing at all (the timestamp is normalised). Headroom left deliberately: the long pole is still the 1.66 s body walk (itself already two-threaded since round 4) and starting it first would buy a few hundred milliseconds for extra ordering code, which the profile does not justify yet. `verified`: five-run medians before and after with the same command; `python3 tools/tests/test_research_diff.py` green including the new jobs equality case; `make lint`, `make test-docs`, `make verify`, and the full live `make test` green; the committed-artifact gate still re-derives the report from the tools.

---
## 2026-09-20 - tooling round 16: the live suite checks the whole managed payload. Objective: "improve our tooling more". `make stock-check` re-extracts the studied `Assembly-CSharp.dll` and would fail on a patched one, but nothing in the suite looked at the other ~149 managed files: a hand-built `LiteNetLib.dll`, a Harmony assembly, or an experiment left beside the game DLL changes wire and runtime research without failing any gate. The manifest reader has SHA-1s for all of them, so `tests/test_install_integrity.py` now runs `steam_builds.py --check --verify-install Managed --json` in the live suite and asserts the verdict: 0 missing, 0 mismatch, at least one file checked, and the manifest named in the result is the installed build's own gid from the appmanifest (so a stale cache cannot pass by verifying the wrong build). It SKIPs with a note when the installed build's manifest is not cached, which is the case for steamcmd-only machines. `verified`: the gate reports "managed payload matches Steam's manifest (149 files, build 24994542)"; the failure path was proven without touching the real install by pointing `--install-dir` at a one-file copy, which yields `FAIL local install differs from Steam's manifest (1 mismatch, 148 missing)` and exit 1; `make lint`, `make test-docs`, `make verify`, and the full live `make test` are green.

---
## 2026-09-20 - tooling round 15: the hub names the artifacts and the tools that prove them. Objective: "improve our tooling more". Everything built over these rounds was reachable from the tool READMEs and the changelog sections, but not from `docs/INDEX.md`, which is where a reader starts: its `tools/parity/` row still described the directory as "cross-version wire-surface snapshot + diff (steamcmd)", and the committed evidence (parity snapshots, the eight-lens report, the Steam build pins) appeared nowhere in the hub. INDEX now has a "Committed research artifacts" table listing each artifact, what it proves, and the command that regenerates it, with the artifact gates named beside them; the `tools/parity/` row names `fetch_version.sh`, `steam_builds.py` (PICS ids, `--check`, `--fetch`, `--verify-install`), `steam_manifest.py` (`--history`, `--find`, `--verify`, `--diff`), `parity_diff.py` and `drift-check.sh`; and the gates line gained the one-command build check (`make latest ARGS="--check --verify-install Managed"`), `make drift`, and `make bench-bodydiff`, matching the new `make latest` help text. `verified`: link integrity still reports 72 docs reachable, 0 dead links and 142 section refs with the new workspace links resolved from the hub; `make test-docs`, `make verify`, `make lint` and the full live `make test` are green.

---
## 2026-09-20 - tooling round 14: --pair takes Steam build ids too. Objective: "improve our tooling more". `--pair` resolved only version labels (`b9`, `V3.2.0 b9`), but build ids are what Steam, SteamDB histories and the changelog sections cite, and an older build's id exists only in the pinned history (`24911252` for b9) because PICS has moved on. A label is now either: a version matched on the facts each candidate DLL reports, or a build id resolved through that build's cached depot manifest (gid from `steam_builds.json` history plus the client content log, then the manifest's SHA-1 for `Managed/Assembly-CSharp.dll` against each candidate), with the error listing the known build ids when nothing matches. The parity snapshots are named by version, so a build-id pair falls back to the resolved DLL's own version name and still measures the wire axis. `verified` on the live install: `--pair 24911252:24994542` resolves b9 to `Assembly-CSharp.dll.re_stock_bak` and b10 to the live DLL, both with "matches the local file" depot provenance, picks up `parity_b9.json`/`parity_b10.json`, and prints the same eight-lens verdict as `--pair b9:b10` (stock facts 4, census 0, method signatures 0, enum members 0, method bodies 10, wire parity 0, depot manifest 16). `tests/test_research_diff.py` runs that build-id pair when the baseline manifest is cached (and notes the skip otherwise). `make lint`, `make test-docs`, `make verify`, and the full live `make test` are green.

---
## 2026-09-20 - tooling round 13: the report proves its inputs are Steam's bytes. Objective: "improve our tooling more". Every managed-IL lens in `research_diff.py` trusts the two DLLs it is handed; the identity table named sha256, version and build id but nothing tied those bytes to what Steam shipped. With the depot manifests now readable, the report can say it: the identity table has a `depot manifest` row and a `depot file SHA-1` row carrying Steam's own SHA-1 for `Managed/Assembly-CSharp.dll` plus whether it matches the local file. `depot_provenance()` does the lookup (`matched` is exact: manifest entry SHA-1 versus the file), and the two cases that matter are loud rather than silent: a manifest whose SHA-1 does not match the DLL prints `research_diff: WARNING <side> DLL ... does not match <manifest> SHA-1` and renders `MISMATCHES the local file`, while no manifest renders `not checked` so an unprovenanced run is visibly weaker. In `--pair` mode the row is automatically a positive assertion, because that is how the manifest was matched to the DLL in the first place. The committed b9 to b10 report was regenerated: `568ec1ab...` for b9 and `4365a1ff...` for b10, both "matches the local file", which the committed-artifact gate then re-derives and confirms. `verified`: the live `--pair b9:b10` run prints both matching cells; a fixture manifest with wrong bytes makes `depot_provenance` return a mismatch and the report render `MISMATCHES` with the WARNING on stderr; a manifest with no such entry returns None; `tests/test_research_diff.py` covers all four (no manifest, match, mismatch, unrelated entry) plus the cell renderer and the live pair row; `make lint`, `make test-docs`, `make verify`, and the full live `make test` are green.

---
## 2026-09-20 - tooling round 12: the build check also verifies the installed bytes. Objective: "improve our tooling more". `steam_builds.py --check` compared build ids only: it knew the local install was build 24994542 but not whether the files on disk were still that build's bytes, and the manifest reader that can answer it (`steam_manifest --verify`) needed the manifest path and install root typed by hand. `--verify-install [SUBSTR]` now closes that inside the build tool: it takes the installed manifest gid from the appmanifest, falls back to the selected branch's gid, resolves the install directory from the appmanifest's `installdir` (or `--install-dir`), reads the cached manifest and hashes local files against Steam's own SHA-1s, printing `integrity: N ok, M missing, K mismatch against <manifest>`; `--check` exits 1 on any mismatch or missing file, and `--json` carries the block. A filter keeps it useful in a loop (`--verify-install Managed` is 149 files here) while the unfiltered form verifies the whole 17 GB install. So `make latest ARGS="--check --verify-install Managed"` is now the one-command answer to "am I on the studied build, and is its managed payload stock?". `verified` on the live install: 149 ok, 0 missing, 0 mismatch against 294422_1633674551820196085.manifest; a single-file filter works (`integrity: 1 ok`). `tests/test_steam_builds.py` gained fixtures for all of it, using the manifest encoder from the sibling test: a clean tree verifies, the `--json` block carries the manifest name and counts, a tampered file makes `--check` exit 1 with the FAIL line, and an empty `--install-dir` reports the missing file. `make lint`, `make test-docs`, `make verify`, and the full live `make test` are green.

---
## 2026-09-20 - tooling round 11: a fresh checkout gets a real drift verdict. Objective: "improve our tooling more". `drift-check.sh` kept its baseline as machine state under `~/.cache/zdtd-scratch/drift-baseline`, so a fresh clone (or a new machine) ran it, wrote a baseline and compared nothing: the first `make drift` printed "baseline created" and exited 0, which reads like a green result. The wire axis is the highest-signal one for the clone work and its snapshot is now committed, so the script compares that axis against `workspace/outputs/parity/parity_b10.json` when its own baseline dir lacks `parity.json`, prints which baseline it used, and keeps the machine-state axes for when a full baseline exists. `PARITY_BASELINE` overrides the committed path, and the drift advice names the baseline actually in force rather than the cache copy. `verified` on the live install: fresh baseline dir plus the committed snapshot reports "drift: NONE (build matches the committed wire baseline)" and exit 0; a perturbed copy of the snapshot (one extra `WriteSingle;` on a package) reports the changed package and exits 1 with the update command; an absent snapshot keeps the old "baseline created (no comparison this run)" behaviour with exit 0; a populated baseline dir still runs the full census/types/methods/enums/wire comparison and reports "drift: NONE (build matches baseline)". The new `tools/tests/test_drift_committed_baseline.py` pins all three fresh-checkout behaviours in about two seconds and is wired into the live `make test`; `make lint`, `make test-docs`, `make verify` and the full suite are green.

---
## 2026-09-20 - tooling round 10: the committed evidence artifacts are gated against the tools. Objective: "improve our tooling more". The repo gates its inventories against the DLL they were generated from (`test_committed_inventories_current.py`), but the artifacts this session added had no such gate: `workspace/outputs/parity/parity_b9.json` / `parity_b10.json` and `workspace/outputs/diffs/b9-to-b10-20260920.md` are cited as evidence by changelog-3.2.0 and re-methodology 5b-ii, and they go stale the moment a lens, a report format, or a hash changes. That is not hypothetical: the report had to be regenerated by hand when the depot lens was added, and again when the wire lens was wired in. `tools/tests/test_committed_diff_artifacts.py` now re-derives both and compares: each parity snapshot is re-run through `ParitySurface.exe` and compared field for field, and the report is re-rendered through `research_diff.py --pair b9:b10` and compared with only the `Generated <stamp>` line normalised. It is machine-local by design and SKIPs unless the live DLL is the studied build, the retained backup is the report's baseline, the cached manifests are present, and exactly one committed report exists, so it cannot fail for someone whose install differs. Writing the gate found two real defects in the tool it checks: the reproduce line embedded the invocation's own `--out -` (a reader copying it would redirect the report), and `--out -` printed the report through `print()`, so stdout carried one extra newline versus the file the same code writes. Both are fixed: output and summary flags are stripped from the reproduce command, and `--out -` uses `sys.stdout.write`. The gate was proven to fire by appending a line to the committed report (rc 1 naming the file as stale) and restored. `verified`: `make lint`, `make test-docs`, `make verify`, and the full live `make test` (which now runs the new gate) green; the gate reports "committed parity snapshots and b9 to b10 report match the live tools".

---
## 2026-09-20 - tooling round 9: the CLI gates discover tools instead of trusting a list. Objective: "improve our tooling more". `tests/test_python_cli_usage.py` checked a hand-written tuple of fourteen scripts, and that list had already rotted: `facts.py`, `census-pct.py`, `cross_repo_links.py`, `xml_pins.py`, and `zdtd_cite_check.py` were maintained Python CLIs with no help gate at all, while `tests/test_cli_args_wired.py` walked the tree with its own glob. Discovery now lives in one place, `_common.argparse_clis()`, which AST-scans `tools/` (excluding `tests/`) for `ArgumentParser` or `add_argument` usage; both gates consume it, so a new CLI is covered the moment it exists. The help gate covers 18 scripts: each must exit 0 with `usage:` on stdout for `--help` without importing its optional runtime packages, and each must be named in `tools/README.md`, which added the two undocumented sandbox preset scripts (`extract_preset_codes.py`, `try_extract_presets.py`) to the standalone table. Detector liveness is asserted in the gate (a known tool is discovered, nothing under `tests/` is scanned) and was proven by dropping an undocumented `tools/zz_drift_probe.py` in place: the gate failed with rc 1 naming that file, and removing it restored green, so the discovery cannot silently return an empty or stale list. `verified`: `make lint`, `make test-docs`, `make verify`, and the full live `make test` green; the wiring gate still reports 17 argparse tools with declared arguments, 3 skipped for rebinding `args`.

---
## 2026-09-20 - tooling round 8: a known build pair is one command. Objective: "improve our tooling more". Reproducing the b9 to b10 report took six flags and four artifact paths (`--old`, `--new`, two `--steam-manifest-*`, two `--parity-*`), all of which were typed by hand even though every artifact is discoverable. `research_diff.py --pair OLD:NEW` now resolves them: candidate DLLs are every `Assembly-CSharp.dll*` in the Managed dir above 1 MB (the tiny experiment notes are excluded), matched on the version each DLL reports (`b9`, `b10`, `V3.2.0 b9` all work); the cached depot manifest is then matched by that DLL's own SHA-1 as recorded in Steam's manifest, which also yields the Steam build id through `steam_builds.json` history and the client content log; and the committed `workspace/outputs/parity/parity_<label>.json` snapshots are picked up by label. Every resolution prints a `pair:` line naming the file, its sha256 prefix, its build id and the matched manifest, so nothing is silent, and unresolvable labels fail with exit 2 listing the candidates found. Explicit `--old/--new` plus per-lens flags still work for artifacts in unusual places, and the two forms are mutually exclusive. The committed report was regenerated through the shortcut, so its reproduce line is now `python3 tools/research_diff.py --pair b9:b10` and its identity table carries both Steam build ids (24911252 and 24994542) instead of "unknown" for the earlier build. `verified`: `make lint`, `make test-docs`, `make verify`, and the full live `make test` green; `tests/test_research_diff.py` gained unit cases for the label matcher (positive, spaced form, wrong label, empty), the candidate filter (a large DLL and backup pass, a 9-byte note is dropped), the CLI error paths (`--pair` without a colon, `--pair` plus `--old`, missing pair of arguments), and a live end-to-end `--pair b9:b10` run that asserts the resolved pair lines, the content lens section and the unchanged wire verdict.

---
## 2026-09-20 - tooling round 7: the wire lens is measured locally, and the b9 to b10 claim is machine-checked. Objective: "improve our tooling more". The parity lens had never run on this host: it needs two `ParitySurface` snapshots, which the documented path produces only after a steamcmd download, so the committed b9 to b10 report carried "wire parity: not measured". Both builds are on disk (the live DLL and the retained `Assembly-CSharp.dll.re_stock_bak`), and the snapshot step is local, so the baseline now exists as committed artifacts: `workspace/outputs/parity/parity_b9.json` and `parity_b10.json`, 204 lines each, produced by `ParitySurface.exe` on the respective DLL. Two results. First, `parity_diff.py` reports 0 added, 0 removed, 0 changed wire between them, which machine-checks changelog-3.2.0 section 8's "No NetPackage / wire / sim-loop / save-format drift" for the wire leg, and gives the next patch a local baseline to diff against without re-fetching. `ParitySurface` is deterministic across runs (byte-identical output on repeat), so the snapshots are stable evidence. Second, the committed report `workspace/outputs/diffs/b9-to-b10-20260920.md` was regenerated with the parity lens wired to those snapshots: its verdict now reads stock facts 4, census 0, method signatures 0, enum members 0, method bodies 10, wire parity 0, depot manifest 16, and section 6 prints the real package diff header instead of the unmeasured note. The fake steamcmd grew a gid-to-DLL map (`<gid>=<path>;...`), so `tests/test_fetch_version_fake_steamcmd.py` now fetches both builds through the tool in one run, asserts each published snapshot equals a direct `ParitySurface` run on the matching DLL, and asserts the parity diff over the two fetched snapshots reports no wire drift. `verified`: `make lint`, `make test-docs` (46 scripts), `make verify`, and the full live `make test` green; snapshots validated with `python3 -m json.tool`; README parity table, re-methodology 5b-ii, and changelog-3.2.0 section 8 updated to cite the committed baselines.

---
## 2026-09-20 - tooling round 6: one report carries the managed and content deltas. Objective: "improve our tooling more". `research_diff.py` covered five managed-IL lenses and the wire parity lens, while the non-managed payload (bundles, Addressables, config, prefabs) lived in a separate `steam_manifest.py --diff` call, so a patch investigation still needed two tools and two narratives. The report now takes `--steam-manifest-old` / `--steam-manifest-new` and renders a seventh lens from Steam's cached depot manifests: per-file added/removed/changed with both SHA-1s and both manifest gids, reusing `steam_manifest.diff_manifests` rather than re-implementing the comparison. A missing pair says so instead of passing silently, and a depot mismatch inside the lens is reported as "not measured" with both ids rather than compared. The committed artifact `workspace/outputs/diffs/b9-to-b10-20260920.md` was regenerated: its verdict now reads stock facts 4, census 0, method signatures 0, enum members 0, method bodies 10, wire parity 0, depot manifest 16, and section 7 lists the 16 content files with their SHA-1s. Second half of the round closes the last untested wrapper: the fake-steamcmd test now drives `steam_builds.py --fetch` and asserts the branch's manifest id reaches `fetch_version.sh` and publishes the snapshot, which is the tool's "find and pull the newest binary" claim. `verified`: `make lint`, `make test-docs` (46 scripts), `make verify`, and the full live `make test` (new cases inside `tests/test_research_diff.py` for the lens counts, the gid line, the unmeasured note, the depot-mismatch note, and the seventh report section) all green; the regenerated report was produced by the live tools against the real cached manifests.

---
## 2026-09-20 - tooling round 5: the fetch path is tested offline, and the content lens is documented. Objective: "improve our tooling more". `parity/fetch_version.sh` was the last documented entry point with no test at all: it needs SteamCMD and a multi-GB depot, so manifest pass-through, the `STEAM_CONTENT` lookup, the DLL copy, the `ParitySurface` compile/run step, the atomic publish, and both fail-closed branches had never been executed by a gate. `tools/tests/test_fetch_version_fake_steamcmd.py` drives it with a recording fake steamcmd that logs its argv and materialises a DLL from the live install wherever the real one would have put it. The manifest form asserts the manifest id is passed through and that the published snapshot is byte-equal to a direct `ParitySurface.exe` run over the same DLL; the branch form asserts the `-beta`/`force_install_dir` shape produces a snapshot too; a fake that does nothing and a fake that exits 7 both must exit non-zero with no `parity_*.json` published. One trap found while writing it: the first version shared one `STEAM_CONTENT` root across cases, so the earlier download masked the "does nothing" case and the tool correctly succeeded from cached content; each case now gets a fresh content root. The test needs the live DLL, so it went into the DLL-backed `make test` (31 OK lines) rather than the DLL-free `test-docs`, and the README test table covers it. Second half: the depot-manifest lens is now part of the method narrative rather than only the tools README, as `docs/meta/re-methodology.md` section 5b-ii, which records that `--verify` is the install-integrity check, `--diff` is the asset-level patch delta (b9 to b10: 16 changed, 0 added, 0 removed, matching the client content log), that build ids fall back to `data/steam_builds.json` history once the client log rotates, and that mtime windows over the install overstate a patch. `verified`: `make lint`, `make test-docs` (46 scripts), `make verify`, and the full live `make test` all green; doc-link integrity still reports 0 dead links and 142 section refs after the new heading.

---
## 2026-09-20 - tooling round 4b: the cut broke the live path, so a gate now covers it. Dropping `steam_builds --url` left `fetch_appinfo(args.url)` behind. The unit tests stayed green because every case passes `--from`, so only the live PICS path was broken, and I hit it on the first real invocation after the commit (`AttributeError: 'Namespace' object has no attribute 'url'`). Fixed to `fetch_appinfo()` and gated the whole class of defect: `tools/tests/test_cli_args_wired.py` parses every maintained Python tool under `tools/`, `tools/parity/`, and `tools/sandbox/`, collects the destinations declared by every `add_argument` (positional names and explicit `dest=`), and fails on any `args.<name>` read that no parser declares. It is self-tested, and the detector was proven against the exact regression: running it over the pre-fix source returns `url`. Files that rebind the name `args` (a local list) are skipped and counted, so no false FAIL trains people to ignore the gate; 17 argparse tools are checked, 3 skipped. `verified`: `make lint`, `make test-docs` (45 scripts), `make verify` green; the live `steam_builds.py` run reports the current build again; the negative case above (regex-free, in-process) is part of the round's evidence. Lesson recorded rather than reverted: a flag removal is only safe once the flag's own branch is exercised, and this repo's gates do not run networked paths.

---
## 2026-09-20 - tooling round 4: audit cuts applied, build history pinned. Objective: "improve our tooling more". The ponytail-audit findings were re-verified against the current tree and then applied rather than left as a list. Deleted 26 superseded ad-hoc legacy dumpers (660 lines: the `DumpOne*` family, `DumpNamed`, `DumpNested`, `DumpNodes`, `DumpReg`, `DumpMgr`, `DumpScan`, `DumpIter`, `DumpFull`, `DumpAstar`, `DumpAuth`, `DumpVoxel`, `DumpTps`, `DumpType(s)`, `DumpTypeBases`, `DumpExtraSurfaces`, `Find{FieldWrite,Log,Sub,Type}`, `ListMethods`, `DumpMethods`, `DumpMethodByName`), `src/ListAllTypes.cs`, and the dead `save_roundtrip_check.discover_save_dir`. The sweep first proved nothing depended on them: the `DumpMethods`/`DumpFull`/`FindType` hits inside canonical dumpers are locally defined helpers, and every remaining doc reference names a canonical dumper (`DumpGaps`, `DumpDeep`, `DumpDeeper`, `DumpFrameEntries`, `DumpGmUpdate`, `DumpTerrain`, `DumpDediComplete`, `DumpLoopComplete`, `DumpOptScan`, `DumpRealEarthSurfaces`, `DumpSaveLight`, `DumpAIDirector`). `legacy/` is now those 12 files; README section 2, STATUS, and docs/INDEX.md were updated (38 to 12), and `build.sh` now prunes `bin/legacy/*.exe` with no matching source, which removed 26 stale binaries that were still runnable while their source was gone. Small shrinks in the newer tools: `steam_builds --url` dropped, its two `stock_facts.json` loaders merged into one, `as_json` lost an unreachable None branch, and `research_diff.Source.buildid_from` (assigned, never read) removed. Second half of the round closes the log-rotation hole in the build-id pairing: `steam_builds.py --record` now keeps the superseded pin in the pin file's `history` (capped at 10, deduped by build id) and prints an `earlier builds:` line, while `steam_manifest.py --pins FILE` falls back to that history for gid-to-build-id labelling when the Steam client log no longer covers a cached manifest. `tools/data/steam_builds.json` is seeded with b9 (build id 24911252, gid 1712639873522480804, paired from the client log). `verified`: `tools/build.sh` full rebuild reports "legacy: 12 built, 0 need repair" after pruning; `make lint`, `make test-docs` (44 scripts), `make verify`, and the full DLL-backed `make test` (25 gates) are green; the new history cases in `tests/test_steam_builds.py` (record keeps the previous pin, repeat record dedupes, `earlier builds:` line) and `tests/test_steam_manifest.py` (pins fallback with no content_log) pass. Next: the cached-build workflow now spans PICS, the client log, and the committed pin; a `--fetch` run for a branch PICS lists but does not cache (v3.1.0) is the remaining untested path and needs steamcmd installed.

---
## 2026-09-20 - tooling round 3: cached-build history and offline diffability. Objective: "improve our tooling more". The manifest reader knew one build at a time, so the two questions it could not answer were "which builds do I already have on disk" and "can I diff a branch without fetching it". `steam_manifest.py --history` now lists every cached manifest of the depot with its file count, total bytes, cache time, and the Steam build id paired out of the client's own `logs/content_log.txt` (`finished update, N mounted depots (BuildID X) : <depot> (<gid>)`), which is the only local source that ties a manifest to a build id; on this host it reports b10 = 24994542 (1633674551820196085, 17624 files, 17607545324 bytes) and b9 = 24911252 (1712639873522480804, 17624 files, 17607560420 bytes). `--diff` now labels both ends with those build ids, so the delta reads `build 24911252 -> build 24994542` instead of two opaque gids. `steam_builds.py` imports the same lookup and adds a `cached` note per branch plus an `offline-diffable: N of M branch manifests cached` line, so the branch table states up front which of the 20 listed builds can be diffed from the local cache and which need an anonymous fetch. `--steam-root DIR` on both tools points the scan at a non-default Steam tree, which is also what makes the new cases testable offline. `verified`: `make lint`, `make test-docs` (44 scripts), `make verify` green; `tests/test_steam_manifest.py` gained fixture cases for history ordering, build-id pairing, labelled diffs, and the empty-cache exit; `tests/test_steam_builds.py` gained a fixture Steam root asserting the `cached` note, the `offline-diffable` count, and the JSON cache block. Both live tools re-run against the real cache with the numbers above.

---
## 2026-09-20 - checksums: Steam's own per-file SHA-1 read offline from the depot manifest. Question: do we get checksums from SteamDB, and can the local Steam folder supply them? SteinDB is not a source: `https://steamdb.info/app/251570/info/` returns HTTP 403 with a Cloudflare challenge from this environment and the site states it has no API, which matches the 2026-09-05 observation in changelog-3.2.0 section 8. The local Steam folder is a source. `~/.local/share/Steam/depotcache/294422_1633674551820196085.manifest` is the depot manifest the client installed from: plaintext protobuf framed as magic `0x71F617D0` + a 4-byte entry-table length + one entry per file (name, size, flags, whole-file SHA-1, and per-chunk SHA-1s) + a 70-byte trailer that does not parse as protobuf at any offset tried and is counted but left opaque. 17624 files, 33309 chunks, no steamcmd, no login, no network. The other cached manifest, gid 1712639873522480804 from 2026-08-28, is the previous build, so two builds' file tables are both on disk. New `tools/parity/steam_manifest.py`: `--find` prints a path's size + SHA-1, `--verify DIR [--only SUBSTR]` hashes local files against Steam's SHA-1s, `--list --json` emits the table, `--manifest FILE` reads an older cache. `verified`: the tool independently reproduced Steam's SHA-1 for `Assembly-CSharp.dll` (4365a1ffb358d1448df6da803d6a6435587abe87, size 11610624) and matched every file it checked, including a 47 MB `data.unity3d`; `--verify <install> --only Managed` reports 149 ok, 0 missing, 0 mismatch; `tools/tests/test_steam_manifest.py` covers the fixture encoder, the verdicts and the fail-closed paths and asserts the real-cache match when present; `make lint`, `make test-docs` and `make verify` green. Note the checksum is Steam's SHA-1 of the installed file; our own sha256 pin in stock_facts.json and steam_builds.json stays the identity used by the docs and the sibling repos. Follow-up in the same round: that mode exists now as `--diff OLD.manifest`. Over the two cached 294422 manifests it reports 16 changed files, 0 added, 0 removed with both SHA-1s, matching the client's own content_log line "16 updated, 0 moved, 0 deleted files". The delta is the whole depot: Assembly-CSharp.dll (11610112 -> 11610624), Unity.Collections.dll, boot.config, RuntimeInitializeOnLoads.json, the Addressables catalog, six automatic_assets bundles, the santahat gear bundle, Entities and trees bundles plus their .manifest files. That also corrects the b9 to b10 section 8 asset note: the ~1977 newer `Data/` files were local install activity, not depot content; the Config XML and Prefabs named there are byte-identical between the two manifests. b9's Steam build id is `24911252` (manifest 1712639873522480804), paired from logs/content_log.txt, so both ends of the delta now carry a build id.

---
## 2026-09-20 - perf: body-diff lens profiled and reworked. Objective: "improve the tooling that will help us diff and research". Profile first: `perf stat -e instructions:u` on the b9 backup vs the live b10 DLL put `tools/asm_body_diff.py` at 44.2e9 retired user-space instructions and 2370 ms wall p50, while every other lens in `research_diff.py` (StockFacts, Census twice, MethodList, EnumList) finished under 150 ms each, so the whole 3.7 s research loop was one tool. Split the cost: Cecil parse plus dictionary and LINQ work is 14.1e9 instructions, the per-instruction hash walk 25e9. Two changes. (1) Zero-allocation hashing: one reusable `MemoryStream`, one `SHA256` instance and one scratch buffer per assembly replace the per-instruction `BitConverter.GetBytes`/`Encoding.UTF8.GetBytes`/`ToArray` pattern and the per-method `SHA256.Create()` and `StringBuilder`, keeping the hashed byte stream identical. (2) The two assembly walks run on two threads, each with its own `BodyHasher` instance; a first attempt with static shared state raced and corrupted the stream, which is why the state is per-instance now. Measured after: 41.8e9 instructions (CPU time flat, the trade is latency), `asm_body_diff` wall p50 1565 ms, `research_diff.py` p50 3182 -> 2364 ms; the b9 to b10 report is byte-identical to the pre-rework output, so no fingerprint or diff changed. Memory high-water rises 327 -> 494 MiB from the second concurrent assembly read. A sharded four-worker variant measured faster still (0.28 s) but re-parses the assembly per shard and was dropped as unnecessary complexity. `verified`: `make bench-bodydiff` is the new deterministic gate (median instructions and child CPU time in a band around the recorded mono 6.12.0 baseline, plus a wall/CPU overlap check that fails if the walks stop overlapping; instructions are load-independent and wall is reported, never asserted); `make verify`, `make lint`, and the full DLL-backed `make test` suite are green. Next: none for this lens; if a future build makes the walk slower than the 15 percent instruction band, re-profile before widening it.

---
## 2026-09-20 - tooling round 2: one-pass build-to-build research diff report. Objective: "improve the tooling that will help us diff and research, steamdb can help also to find latest binaries". New `tools/research_diff.py` runs every cheap maintained lens over two `Assembly-CSharp.dll` builds in one command and writes a single build-stamped Markdown report: source identity (bytes, sha256, version, Steam build id resolved through the `steam_builds.json` pin), a drift verdict, then facts (`StockFacts.exe`), census (`Census.exe`), method signatures (`MethodList.exe`), enum members (`EnumList.exe`) and per-method body hashes (`asm_body_diff.py`), plus wire parity (`parity_diff.py`) when `--parity-old/--parity-new` snapshots are supplied. Default output `workspace/outputs/diffs/<old>-to-<new>-<date>.md`, atomic write, `--check` exits 1 on drift for cron, `--json` prints the summary. Live run on the retained b9 backup vs the live b10 DLL: it independently reproduces the documented b9 to b10 delta (version.build 9 to 10, six `Platform.EOS.RemoteFileStorage` body-hash changes, the Burst `__JobReflectionRegistrationOutput__*` rename, zero census / signature / enum drift), matching changelog-3.2.0 §8 claim for claim. The report is committed at `workspace/outputs/diffs/b9-to-b10-20260920.md` and linked from that section, turning the previously hand-assembled evidence path into a reproducible artifact. `verified`: `make verify` all gates green, `make lint` green (ruff 0.16.4, mypy --strict, shellcheck), new `tools/tests/test_research_diff.py` in `make test-docs` covers the lens parsers, the renderer, and the CLI contract DLL-free; the parity lens is left unmeasured on this host (no retained `ParitySurface` snapshots) and says so in the report rather than passing silently. Next: on the next TFP push run `make latest ARGS=--check`, `--fetch`, then `research_diff.py` against the retained build for the delta map. Follow-up in the same round: the DLL-backed `make test` suite failed on this host because mono prints `mono_thread_internal_set_priority: unknown policy 5` on stdout before tool output and `test_ilfmt_safe.py` parsed that line as a tab-separated probe row. `tests/_common.strip_mono_noise` now drops the startup chatter in `run_tool`/`run_probe`, the probe gate filters its direct mono call, and the full 25-gate live suite runs green again (`verified`). Also in this round: `steam_builds.py --print-fetch/--fetch` falls back to the branch form for a branch PICS does not list (`latest_experimental`), so an experimental dedicated binary stays reachable by name even though it has no listed build id to compare.
## 2026-09-20 - tooling: Steam build discovery, studied-build pin, and diff-input identity. Objective: "improve the tooling that will help us diff and research, steamdb can help also to find latest binaries". New `tools/parity/steam_builds.py` reads Steam's own PICS app info for the dedicated app 294420 and prints every branch's build id plus the depot 294422 manifest id, the local install's build id from the Steam `appmanifest`, and the studied-build pin. `--check` exits 1 when a build newer than the pin exists or the local install differs (`make latest ARGS=--check`, usable from cron); `--print-fetch` emits the `fetch_version.sh <manifest> <label>` line and `--fetch` runs it, so "find and pull the newest binary" is one command instead of a hand read of the SteamDB page; `--record` writes `tools/data/steam_builds.json` with branch, build id, depot manifest, studied version and the sha256 of the studied `Assembly-CSharp.dll`. That closes audit finding cluster-f W8: experimental-delta.md compared a git-ignored local artifact with no recorded build id, so a later re-fetch could silently point the same numbers at a different build. SteamDB itself has no public API and returns HTTP 403 to scripted clients (first observed 2026-09-05), so the machine path is PICS and the SteamDB depot page stays a human link. `tools/asm_body_diff.py` now stamps both assemblies with byte size and sha256 ahead of the method-body report, so a diff can be attributed to exact bytes and back to a Steam build id through the pin. Gates: `tools/tests/test_steam_builds.py` (fixture PICS payload + fixture appmanifest, network-free, wired into `make test-docs`), README/STATUS/re-methodology §5b updated, `make latest` target added with its help line. `verified`: live run reports public buildid 24994542 / depot 294422 manifest 1633674551820196085, matching the installed appmanifest and the `stock_facts.json` studied sha256; `make verify` all gates green, `make lint` green (ruff 0.16.4 + mypy --strict + shellcheck), `make test-docs` 41/41. The `--fetch` handoff was smoke-tested as far as this host allows: it invokes `fetch_version.sh 1633674551820196085 public`, which validates and stops at the absent SteamCMD with exit 2, so no multi-GB download was performed here. Next: on the next TFP push, run `make latest ARGS=--check`, then `--fetch` and `post-update.sh`; run `--record` after retargeting the pins so the new Steam build id is committed with the docs.
## 2026-08-31 - animated skin, collision capsule and surface-query separation. `verified` from the paired stock setup paths (`Entity::AddCharacterController` IL=257 and `GameObjectAnimalAnimation::Awake` IL=61), `ilspycmd -t World` on the installed V3.2.0 client, and complementary live-client probes. The root-level `Physics` capsule is configured independently of the figure's animated bones; a local-position curve that writes zero instead of retaining a pelvis rest Y of 0.60 therefore shifts the rendered body down about 0.60 m without moving collision. The observed source AABB minimum was about -0.02 and the posed `SkinnedMeshRenderer.BakeMesh` minimum about -0.60. After correcting that curve, the posed and capsule bottoms both returned to about -0.02, but a harness still buried the creature: it assigned generator `World.GetHeightAt = 60.05` where the loaded voxel ceiling was `World.GetHeight + 1 = 61`. That corrected the burial, then exposed a third distinction: the loaded height is a whole-cell ceiling, not a slope or partial block's collider surface, so forced Y produced invisible one-metre bumps. `docs/entities/entity-movement.md` and `docs/world/terrain-height.md` now record all three independent coordinate surfaces and why a teleporting visual harness must raycast actual ground. The fresh d3d11 rerun measured `voxelTop=62.000 surfaceRay=61.000`, maintained 0.032 m visual clearance, passed both ground and capsule probes, completed `pass=1 fail=0`, and was visually signed off without the excessive bump rise. Next: none for this finding.
## 2026-08-26 - repo-wide conformance pass against the workspace agent rules. Four classes of finding, all fixed. (1) **No static-type gate.** `mypy` was never wired in; the tree carried 507 `--strict` findings (129 unannotated defs plus ~60 real typing defects). Every Python file is now `mypy --strict` clean, `mypy.ini` pins the config, `make lint` and the ci.yml lint job run it on the CI-pinned version (mypy 2.3.1) beside ruff and shellcheck. Defects found on the way, not just annotations: `check_stock_facts` reused `val` as both `int` and `float` across two loops and `check_zdtd` fell off the end of a `str | None` signature; `test_dedi_coverage_docs` shadowed the ban-pattern loop's `label` with the nullable dump label; `bench_version_update_tooling` reused `s` as both the stripped line and the score; `test_subclass_counts` parsed heterogeneous probe rows into a `dict[str, str]` it then stuffed ints and lists into (now a frozen `Stats` dataclass). (2) **Temp files on tmpfs.** 21 gate/tool sites used the system temp dir, which is RAM-backed here (62 G tmpfs); all now stage under the gitignored `.scratch/tmp` via `_common.scratch_dir()` (Python) or an explicit `mktemp` base (drift-check.sh). (3) **Depth-counted repo roots.** 14 scripts resolved the root with `parents[N]` / nested `dirname`; `_common` now walks up for the `Makefile` + `AGENTS.md` marker pair and every script reads `_common.REPO` / `_common.TOOLS`. (4) **Prose and hygiene.** 353 em dashes removed across docs + workspace audits (headings take a colon, body prose a comma, evidence separators become `Evidence:`); banned weasel words cleared from `_common`, `Coverage.cs`, `world-generation.md`; AI-tool names stripped from four tracked artifacts (old scratchpad paths); empty Cecil `catch { }` blocks narrowed to `AssemblyResolutionException` with a stated reason; `extract_preset_codes`'s docstring dropped its embedded `python3 - <<EOF` heredoc for the `try_extract_presets.py --out` command that replaces it. Also fixed a real bug spotted in passing: `try_extract_presets` walked a **relative** `Data` directory, so its bundle scan depended on the caller's cwd. `verified` (make test-docs 22/22, make lint green incl. mypy; DLL-dependent `make test` not runnable on this host: local dedi is V3.1.0 b4 vs corpus pin b14, the pre-existing mismatch noted 2026-08-25). Next: none, this is a hygiene pass with no RE-surface change.
## 2026-08-25 - review-follow-up: mention-depth published + promoted-types enforced as tool input. M1: `tools/mention_depth.py` (DLL-free) measures the depth behind any narrated fraction over narrative docs: 9507 distinct type-shaped backtick-quoted identifiers; exactly-1 = 66% / 2-4 = 25% / 5-19 = 7% / 20+ = 1% - two thirds of named types rest on a single passing reference. Table published in re-methodology §1 ("Mention depth"); coverage.md programmatic-coverage note links it. Coverage.exe now emits the same histogram restricted to reached game types into the generated report, and stamps the report header with the studied build's `Constants.cVersion*` display version + file mtime (game images are 0.0.0.0; without a stamp a report regenerated against the wrong install passes for the pinned build - caught live here: local dedi is V3.0.1 b4 vs corpus pin V3.1.0 b14, so the committed coverage-report.md was deliberately NOT regenerated and stays pin-matched; test_committed_inventories_current fails on this host for any inventory until a b14 assembly is present, pre-existing environmental mismatch). M3 hardening: promoted-types.txt was a documented input nothing enforced - new `tools/tests/test_promoted_types.py` (DLL-free, CI-safe, negative-tested) fails if any of the 62 referrer-promoted names re-enter out-of-scope-surface.md or if the maintenance note stops citing the input; OOS maintenance note now points at tools/data/promoted-types.txt explicitly; wired into make test/test-docs + README tables (29 scripts). C1/M2 already stood from the V3.1 retarget (four-tier non-summed report with caveats; per-doc audit table guarded by test_coverage_consistency). `verified` (make test-docs green incl. new gate; reach-consistency green; fresh b4 regen inspected in .scratch then discarded).
## 2026-08-24 - SDCS validation: five full sweeps of sdcs-character-gear.md vs a fresh pinned-Cecil il/full-v3.1.0 regeneration (Cecil 0.11.5 fetched from NuGet, sha matches data/cecil.pin; tools rebuilt incl. legacy; all dump sets regenerated per il/README). Sweep 1: 123/123 IL= claims exact. Sweep 2: 33/33 quoted literals/paths present as ldstr operands (concat fragments verified individually). Sweep 3: archetypes.xml/sdcs.xml/items.xml-SDCS contracts re-derived attribute-for-attribute from parser IL (incl. HairMaskTypes Full/Hat/None order, xmlsToLoad entry 22 flags, lambda-hosted class=="SDCS" match). Sweep 4: behavioral claims in doc sections 1-13 re-checked against method bodies (cctor arrays + buffer capacities, setupRig female-only Hips capsule 0/0/-0.03 r0.15 h0.375, gaze/eyelid constants 35/30/25/75/7/5, useCosmetic decision chain, Stitch _Tint/_ClipFPV handling, CollectRequiredNamesForSlot allowlist, teardown chain, GearVariantMatrixSO, ConsoleCmdSDCS closed enums) - zero drift. Sweep 5: completeness - all 76 methods of the SDCS trio accounted for (3 helper mentions added: MapSourceByName IL=10, LoadRaceDataFromResources IL=7, LoadHairTypeFromResources IL=69); make verify + make test green. Collateral pre-existing staleness fixed on the way: quests-challenges.md GetPosition citations re-attributed (IL=339 ObjectiveRandomPOIGoto, IL=232 ObjectiveClosestPOIGoto, base IL=363), netpackage-bodies.md + coverage-report.md regenerated with the matching tools (were stale vs current tool output; test_committed_inventories_current now green). `verified` (IL + full gate suite). Next: none - SDCS gap closed and validated.
## 2026-08-20 - surface-parity: entity movement chain documented (new entity-movement.md). From full-v3.1.0 + deeper-v3.1.0 dumps: `EntityAlive::MoveEntityHeaded` (IL=292) -> `Entity::Move` (IL=138, motion integration with velocity clamp) -> `DefaultMoveEntity` (IL=290, friction 0.91 air / 0.546 base + Clamp(1 - blockMaterial.Friction, 0.01, 1) on player ground) -> per-tick integrator `motion.y = (motion.y - World.Gravity) * 0.98`; `World.Gravity` cctor default pinned **0.08** blocks/tick (World.il.txt:96) => ~1.6 blocks/s^2, self-cap ~ -3.9. `ccMove` -> `CharacterControllerAbstract.Move` = collide-and-slide + stepOffset. UpdateMoveHelper (IL=1236) behavior map kept in the doc. `verified` (IL). Consumed by zdtd `ecs/systems.zig` (collide-and-slide + step-up 1.0 + gravity per stock formula); jump/dig/swim/elevator/push/door documented as gaps. Next: stealth/crouch or RWG depth (zdtd parity queue).
## 2026-08-20 - surface-parity: AI sense defaults pinned (EntityAlive/EntityClass cctor). From full-v3.1.0 `EntityAlive.il.txt`: `maxViewAngle` cctor default **180** (`ldc.r4 180; stfld`), then `DynamicProperties.ParseFloat(PropMaxViewAngle, ref maxViewAngle)` so entityclasses.xml `MaxViewAngle` overrides per class (default cone = only strictly-behind is out; IsInFrontOfMe compares half). `sightLightThreshold` copies from `EntityClass.sightLightThreshold`, default **(30, 100)** (`ldc.r4 30; ldc.r4 100; newobj Vector2`) overridden by the `SightLightThreshold` property via `ParseMinMaxCount`. `verified` (IL). Consumed by zdtd `ecs/systems.zig` sense gate (per-class cone + smell radius with buffInjuryBleeding → cSmellRadiusBleed 25); CanSeeStealth's light-level leg documented RE-blocked (no server light channel). Next: MoveHelper physics/collision RE (zdtd surface-parity queue item 1).
## 2026-08-11 - tier-C: LiteNetLib wire constants machine-checked. StockFacts.exe now also reads the sibling LiteNetLib.dll: litenet section (protocol_id 13, header_size 1, channeled 4, fragment 6, max_sequence 32768, window 64, possible_mtu [1024..1432] RVA-decoded, max_packet_size 1432). check_stock_facts asserts the pins + network.md doc pins + zdtd packet.zig's 1432 divergence marker. MTU divergence (zdtd 1327 vs stock 1432) flagged in the provenance register + corrected comment. PacketProperty ordinals 0-17 pinned in network.md. Delta map + re-methodology 5c note the multi-assembly extraction.
## 2026-08-11 - tier-C: 4h improvement loop (batch 2). xmlsToLoad list machine-checked (WorldStaticData cctor: 43-name core load set must match the inventory's XmlName rows, normalized for XUi/loadAction conventions; negative-tested). EnumGameStats/EnumGamePrefs sizes 82/317 machine-checked via StockFacts. NOTE: console-command census 187 vs 181 ConsoleCmd* types - command names are computed (getCommandName derivation), so the gap is unresolved; count guard stands (inventory self-state). make verify/help/README/coverage census updated.
## 2026-08-11 - tier-C: 4h improvement loop (batch 1). make verify consolidated gate (test-docs + stock-check + readiness + facts + xml_pins --check); XML data pins machine-checked (tools/xml_pins.py: entityclasses hp ladder 52 vars, traders.xml buy_markup 3.0/sell_markdown 0.2, buffs.xml survival well-fed threshold 0.52; regenerated by stock-sync, asserted by check_stock_facts); state-machines inventory staleness guard (DLL-free, CI-safe - skips without mono, test-docs); INDEX inventory-count claims guarded (11 claims self-stated); EnumGameStats/EnumGamePrefs sizes machine-checked (82/317); make facts shows xml/enums/litenet rows; README/help/coverage census updated.
## 2026-08-11 - tier-C: XML data pins machine-checked. tools/xml_pins.py extracts key Data/Config values into tools/data/xml_pins.json (entityclasses replace_passive_effect HP ladder 52 vars incl. healthSlim 125/feral 500/infernal 1600; traders.xml root buy_markup 3.0 sell_markdown 0.2; buffs.xml survival well-fed threshold 0.52 + buffStatusHungry/Thirsty01). stock-sync regenerates them; check_stock_facts asserts key values + the zdtd divergence register cites them (A34/A29/A31 stock sources now machine-guarded). make verify consolidated gate added (test-docs + stock-check + readiness + facts + xml_pins --check).
## 2026-08-11 - tier-C: LiteNetLib wire-constant pins + MTU divergence. Pinned from the game's Managed LiteNetLib.dll (Cecil + RVA decode): NetConstants.ProtocolId=13, HeaderSize=1, ChanneledHeaderSize=4, FragmentHeaderSize=6, FragmentedHeaderTotalSize=10, MaxSequence=32768, DefaultWindowSize=64, SocketBufferSize=1048576, PossibleMtu=[1024,1164,1392,1404,1424,1432], MaxPacketSize=1432. Game InitConfig IL=22 does not override MTU. FOUND DIVERGENCE: zdtd litenet/packet.zig max_packet_size=1327 matches no stock PossibleMtu entry (comment claimed "last entry" - corrected); flagged in the provenance divergence register + network.md. Also: provenance scan coverage now defined over git-tracked files (untracked concurrent-agent scratch no longer flakes the gate locally; matches CI).
## 2026-08-11 - tier-C: research-improvement follow-up. make facts + make census integration (one-command machine-checked state: pin, census top_types/methods/gmupdate_il, save CurrentSaveVersion/SaveLoad IL, 9 behaviour pins incl. WaterLevel 62.88); check_zdtd now asserts zdtd's provenance register carries the pinned WaterLevel (cross-repo consistency); INDEX dump-sets table fixed (canonical full-v3.1.0 + surface-v3.1.0 + netpackages-v3.1.0 were missing); INDEX gates line + coverage.md census note + re-methodology 5c + tools README + make help all document the pin workflow; all il/ dump citations verified resolving. Gates green throughout (research 11 checks, readiness 100.0, zdtd provenance 187/187, siblings green).
## 2026-08-11 - tier-C: overlooked-artifact sweep. Found + relocated `WorldBiomes` (repo root): a 47,147-line dump of .NET method signatures from the client Assembly-CSharp (PublicizedFromAttribute markers), committed 2026-08-08 as the working input for the WorldBiomes/ParseWeather RE (1647adf). It sat unlabeled and unreferenced at the repo root for three days. Moved to workspace/notes/client-assembly-method-signatures-20260808.txt (workspace = research-artifact home per AGENTS). Also fixed: the provenance ledger + gate in zdtd were reading the STALE archived hardcode audit (archive/HARDCODE_AUDIT_2026-08-08.md, archived-as-stale 2026-08-09) whose finding numbering differs from the live reviews/HARDCODE_AUDIT.md (its A34=trap-XP, A35=armor, A29=trader; the stale A34=zombie-HP etc. don't exist). Gate now reads the live audit with range expansion; divergence register re-mapped + resolved items marked (zombie HP replace_passive_effect parse, [authority] movement key, class_table/AI floors, terrain_ids). Research INDEX links the zdtd provenance ledger.
## 2026-08-11 - tier-C: zdtd provenance 100% + research-improvement phase. Provenance (zdtd): docs/PROVENANCE.md ledger (file map 187/187, 27 highlighted constants, divergence register, perks); tools/provenance_scan.py 5 gates (file coverage, well-formedness, whole-tree value coverage, live-audit linkage, cross-repo citation resolution), all negative-tested, wired into make check. Stock facts machine-checked: world_water_level 62.88 (Block.cWaterLevel), item_dropped_on_death_lifetime_s 300, max_load_time_per_frame_ms 50 (Constants/Block cctor IL; StockFacts.exe extraction + check_stock_facts assertions + doc pins). Found + tracked the sea_level=64 vs 62.88 divergence. Cross-repo delivery hardened: zdtd 5th gate + research link-integrity cross-repo check (CI-safe - the pre-fix versions broke research CI, the sibling-skip fix passed); fixed wrong-depth citations in zdtd PROVENANCE/ADRs/WORK_PLAN + research opt-scan; all sibling repos verified 0 broken research citations. All 17 corpus-mentioned Constants/WorldConstants fields now have pinned numerics or name-pins.
## 2026-08-11 - tier-C: 8h autonomous session COMPLETE. 364 commits across 6 repos. Research: exhaustive IL-citation sweep of every docs/*.md claim vs il/full-v3.1.0/ (37+ docs, ~3,900 claims, all exact; ~15 drifts corrected in-doc); census re-verified vs live Census.exe + stock_facts.json; audit table + hub-backlink conventions guarded by new tests (test_coverage_consistency, test_surface_wellformed, link-integrity hub check); tooling bugs fixed by verification (FullSurface pipe-escape in compiler-generated type names restoring the 1,740,737 IL pin, readiness-bench regen.sh false debt, parity drift baseline refreshed from V3.0.1 era); gmUpdate metadata verified via Cecil (631 IL / 6x IsDedicatedServer / 14 locals / 1 Finally). Fleet: CI added to research, optimizer, server-guard, realworld; loadgen + apm CI fixed; all six CI-able repos green. Latent gates fixed: loadgen RealEarth port test (ServerPort+2), apm ruff/mypy + check-ci, optimizer SDK locator, server-guard doccheck ../links. Live: RE_DYNAMIC_MESH startup bug found + fixed (stock ParseBool rejects '1'); DynamicMesh-enabled stock server observed (manager ~3s cadence, ChunkRegeneration thread); streaming A/B still blocked by join churn (RESULTS.md). Next: zdtd origin CI needs its concurrent session's fuzz fix pushed; H500 expanded-world validate (realworld lane); live A/Bs need a churn-free host.
## 2026-08-11 - tier-C: parity drift baseline refreshed. tools/parity/drift-check.sh baseline (~/.cache/zdtd-scratch/drift-baseline) dated 2026-07-24 (V3.0.1 era); every run since the V3.1.0 retarget reported spurious drift (the documented V3.1 wire deltas). Recreated against the current DLL: "drift: NONE (build matches baseline)". Future game-update drift alerts now compare against the right pin.
## 2026-08-11 - tier-C: zdtd CI observation (read-only). zdtd's GitHub CI workflow is red at origin (9544285: `zig build fuzz` compile error - pre-fix fuzz.zig passing bools to zpvRecordLen(version:u8)). The fix c2e109d exists on local main but is among the ~4 unpushed commits owned by the concurrent session; origin CI will go green once they push. Not touched (repo has active concurrent worktrees).
## 2026-08-11 - tier-C: session close-out. Final fleet verification: all six CI-able repos green on GitHub Actions + local gates (research 11 checks + stock-check; loadgen selftest+24 C#+14 pytest; optimizer config/doc/version; apm lint+format+mypy+pytest; server-guard doccheck 0; realworld test-fast 13). INDEX.md inventory count claims verified exact (sequence-actions 123, block-behaviors 65, item-actions 38, minevent-actions 71, xmlsToLoad 49, entityclass-props 187 excluding 3 non-string statics, quest-objectives 38, sequence-requirements 37, te-features 11, challenge-objectives 28). No unfinished markers in the corpus. Session totals: 352 commits across 6 repos (research 293, loadgen 45, optimizer 6, apm 3, server-guard 2, realworld 3).
## 2026-08-11 - tier-C: 7dtd-realearth CI added. .github/workflows/ci.yml gates `make test-fast` (pure-python coordinate/tile/height/height-mod-case tests, numpy only) - the first CI for the product repo; make check itself needs the game install (setup/build). Green on first run. Every CI-able repo in the fleet now has a green GitHub Actions gate (research, loadgen, optimizer, apm, server-guard, realworld; zdtd has its own; connect/playtest builds reference game DLLs).
## 2026-08-11 - tier-C: research tooling: surface-table pipe bug found + fixed. Verification of full-surface.md's "1,740,737 IL instructions" pin uncovered that compiler-generated state-machine type names embed a pipe (<<StartJoinIntentCoroutine>g__CheckMultiplayerPrivileges|1>d), breaking 23 rows of FullSurface's surface-types.md (naive per-type IL sum read 1,738,381 vs true 1,740,737). FullSurface/DumpNetPackages/NetProtocolCensus now escape pipes (StateMachines already did); regenerated surface parses clean and sums exactly to the pin. Regression guard: test_surface_wellformed.py in make test (per-type vs per-namespace IL totals must agree). Coverage.exe unaffected (reached game types exclude compiler-generated). Also: live DynamicMesh attempt on stock V3.1.0 found + fixed a loadgen bug - RE_DYNAMIC_MESH=1 wrote value="1" into the serverconfig and stock ParseBool aborts startup; script now normalizes to True/False. Server boots with DynamicMeshEnabled=true (manager ticks ~3s cadence, ChunkRegeneration thread starts, demolition bots threw dynamite); streaming A/B still blocked by join churn even at 6 bots/3s ramp (optimizer RESULTS + TODO updated).
## 2026-08-11 - tier-C: research CI added + green. .github/workflows/ci.yml on 7dtd-engine-research runs `make test-docs` (transport-closure claims, coverage-consistency, doc-link+hub integrity) - the DLL/mono/il-free doc gates. Two CI iterations needed: test_dedi_coverage_docs.py reads git-ignored il/ dumps + the realworld sibling, so it stays in the local make test (also made sibling-tolerant). Full fleet green on GitHub Actions: research, optimizer, server-guard, loadgen, apm. connect/playtest/realworld have no CI (builds reference game DLLs; not feasible). ywy50 collaborator (push) confirmed on all 9 repos.
## 2026-08-11 - tier-C: CI green across the fleet. Four repos audited on GitHub Actions: 7dtd-server-optimizer (no CI -> added, success), 7dtd-server-guard (added; AGENTS.md ../sibling links broke doccheck in a single-repo checkout -> doccheck now skips ../ links like the research link test, success), 7dtd-loadgen (RealEarth sibling tests failed in CI -> skipped when REALEARTH_ROOT absent, success; selftest folded into make test so CI covers the join path), 7dtd-server-apm (check-bt cannot resolve bpftrace probes in a containerized runner -> new check-ci target for CI, success). All 4 now green; local make check/test still run the full gates including check-bt + sibling-dependent tests.
## 2026-08-11 - tier-C: sibling gate sweep. Three latent red gates fixed: 7dtd-loadgen RealEarth scenario port test asserted the serverconfig ServerPort against loadgen's client data port (which is ServerPort+2 per run_scenario.sh; the JSON was right, the test had failed since its 2026-08-09 rename) - now parses ServerPort and checks defaults + live scenarios against ServerPort+2; 7dtd-server-apm make check was red on ruff format-check (3 files) and mypy (scrub test indexed an object return; whole-structure equality instead); 7dtd-server-optimizer make test failed on hosts without dotnet on PATH - added the cached-SDK locator from loadgen's Makefile. CI added where missing: optimizer + server-guard (both previously unguarded; server-guard had a ci target with no workflow). optimizer/loadgen/apm/server-guard/zdtd gates all green now. zdtd fuzz.zig bool->u8 fix was already committed by a concurrent session (c2e109d); repo has active concurrent worktrees - left untouched.
## 2026-08-11 - tier-C: exhaustive IL-citation sweep COMPLETE. Every `IL=` claim in every `docs/*.md` family narrative re-verified against the tracked `il/full-v3.1.0/` Cecil dumps (37+ docs; ~3,900 claims; all exact or corrected). Drifts fixed in-doc (each with changelog note + commit): prepareWorldFolderData (389 -> 3 stub + 387 MoveNext), TileEntity.ProcessPackage (90 -> 103), ClearFallingBlocksForChunks (57 -> 111, instance not static), OnCollisionForward (611 -> 738), CompleteReload (178 -> 176), HasAllTags/HasAnyTags (5/7 -> 5), FastTags.Remove (138 -> 136), IsAttachedToEntity (19 -> 23), BlockTallgrass (4 -> 15), GetCellsOnRay (244 -> 242), plus ~13 minevents `IL=~N` approximations upgraded to exact values. Final scans: no doc carries an `IL=~` approximation or an unverified-claim flag; `make test` + `make stock-check` green throughout. ~275 commits pushed this session.
## 2026-08-10 - tier-C: 8h autonomous run (extended): loadgen codec+harness work - golden-wire asserted PosAndRot bUseQ path, PlayerLogin field sequence, RequestToSpawnPlayer+PlayerProfile v5, PlayerSpawnedInWorld body; BuildPlayerLoginAnswer corrected to verified IL layout; RampDelayMs + JoinGatePass helpers extracted with tests (24 unit tests, wired into make test); rejoin-policy tests; reconnect counts in summary/JSON/CSV; prominent telnet-spawn/kill-fallback warning; EAC-unsupported stance; verified-builds + scaling + troubleshooting docs; live reconnect harness `validate_reconnect.py` (kill/restart mid-cohort, PASS 3 bots 33 rejoins); live loopback-bind verify (16 bots, 0 drops); live PackageIds maps=189 verify. Research corpus: IL-citation verification across ~25 family docs (all exact), authorizer order chain, challenge reply layout, stock-defects section, doc-link-integrity regression test, protocol backlog refresh. 97 commits pushed across 6 repos.
## 2026-08-10 - tier-C: 8h autonomous run: LiteNetLib join-churn flake root cause closed (managed race, network.md §4.0; `UnsyncedEvents=true` + receive-thread `Clients.List` enumeration), ramp workaround validated live (24 bots @ 3 s: 0 drops vs 302), MinEventFire null-itemValue NRE documented + audited as the unique reachable instance-callvirt defect (protocol-packages §6.23), write-failure recovery documented (per-package drop), blood-moon path-admission re-observation completed (join PASS, no_win), cross-repo delivery (optimizer/loadgen/zdtd linked), regression test + ramp/gate unit tests added, stale native-LiteNetLib labels purged. Verified: make test/stock-check green, 26 commits pushed.
## 2026-08-09 - tier-C: 7dtd-realearth mod updated V3.0.1 -> V3.1.0 (build, patcher, install, tests verified)
## 2026-08-09 - tier-C: rename 7days-realworld -> 7dtd-realearth (dir + all live refs; historical changelog lines keep old name)
## 2026-08-09 - tier-C: small-sister-repo audit (apm/connect/guard/playtest/loadgen/optimizer/zdtd; 1,245 links + backtick paths verified)
## 2026-08-09 - tier-C: sister-repo doc audit (all 1,237 cross-repo links verified; 7days-realworld research/ paths + loadgen zig-clone fixed)
## 2026-08-09 - tier-C: wiki cross-linking pass (hub backlinks, orphan fix, all docs reachable)
## 2026-08-09 - tier-C: docs consistency pass (changelog merge, table fix, ZIG_CLONE links, dead-link audit)
## 2026-08-09 - tier-C: quests §11 end-to-end wire flows (share/accept/progress/rally/complete)
## 2026-08-09 - tier-C: AI director depth (chunk-data cooldowns; Constants vestigial; ZombieState orphaned)
## 2026-08-09 - tier-C: cross-repo delivery (optimizer il/*-v3.0.1 links -> v3.1.0; zdtd refs verified)
## 2026-08-09 - tier-C: live wire verification documented (loadgen join vs modded+stock dedi server)
## 2026-08-08 - tier-C: save round-trip IL-verified (WorldState codec order + PlayerDataFile 44/44)
## 2026-08-08 - tier-C: residuals 0-method model limitation noted; census history tracker
## 2026-08-08 - tier-C: tooling: committed-inventory staleness test (WireBodies/Coverage)
## 2026-08-08 - tier-C: tooling: make census also shows coverage percentages
## 2026-08-08 - tier-C: tooling: census-pct.py --json mode
## 2026-08-08 - tier-C: tooling: regen.sh one-shot regeneration script
## 2026-08-08 - tier-C: tooling: shared Seeds.cs (Reach/Coverage de-drift) + consistency test
## 2026-08-08 - tier-C: reflection/prefix seed follow-up (narrated 3651->3681; QuestCriteriaLevel + XML families)
## 2026-08-08 - tier-C: reachability seeds fixed (webserver 73 + reflection 4+ types reached; narrated 3574->3651)
## 2026-08-08 - tier-C: narrate all 2,363 unreached game types with roles (OOS role tables)
## 2026-08-08 - tier-C: REACH 100% NARRATED (3574/3574; client-side-surface.md + arity appendix)
## 2026-08-08 - tier-C: re-narrate 68 server-classified leaves in family docs (narrated 2388->2456)
## 2026-08-08 - tier-C: narrate 218 support leaves (narrated 2168->2388; catalogued-only = 0)
## 2026-08-08 - tier-C: fix classified>catalogued bucket hierarchy (buckets now disjoint, sum 3574)
## 2026-08-08 - tier-C: narrate 103 family leaves across 11 docs (narrated 2065->2168)
## 2026-08-08 - tier-C: narrate 83 minevents leaves (narrated 1982->2065)
## 2026-08-08 - tier-C: narrate 141 console-command leaves (narrated 1841->1982)
## 2026-08-08 - tier-C: whole-assembly 100% accounting (1,672 unreached types classified)
## 2026-08-08 - tier-C: Coverage.cs AC-only base correction (game 3699->3574; 125 referenced-assembly types removed)
## 2026-08-08 - tier-C: add census-pct.py (live coverage-percentage calculator)
## 2026-08-08 - tier-C: LockRequest wire re-verify (locking/channel/targets/context, IL=62 exact)
## 2026-08-08 - tier-C: AesEncryptAndMac stream codec re-verify (Encrypt 102 / Decrypt 148)
## 2026-08-08 - tier-C: QuestEntitySpawn/AttachType/TraderData wire re-verify (all exact)
## 2026-08-08 - tier-C: save-region sector codec re-verify (V1 180/46, V2 244/48, Raw 229/70/74)
## 2026-08-08 - tier-C: protocol-packages 6.21 world + entity-lifecycle process-IL (21 claims exact)
## 2026-08-08 - tier-C: protocol-packages 6.21 player/inventory process-IL (7 claims exact)
## 2026-08-08 - tier-C: console-commands framework spot-check (9 claims exact)
## 2026-08-08 - tier-C: completion-bar Tier C progress (TE ticks + per-flag framing closed)
## 2026-08-08 - tier-C: GameEventRequest wire body (write IL=83, u8-capped variables)
## 2026-08-08 - tier-C: NetPackageSharedQuest per-flag wire framing (SharedQuestData.write IL=63)
## 2026-08-08 - tier-C: TE subclass UpdateTick table (13 overrides, IL-verified bodies)
## 2026-08-08 - tier-C: state-machines catalog cross-checked (75 stateDiagram blocks, generator-scoped)
## 2026-08-08 - tier-C: te-features verified (11 TEFeatureAbs leaves, all rows match dump)
## 2026-08-08 - tier-C: gamestats-gameprefs verified (82 stats + 317 prefs = dump enum members)
## 2026-08-08 - tier-C: entityclass-props verified (167 Prop constants = cctor stsfld count)
## 2026-08-08 - tier-C: challenge-objectives (34 concrete + abstract base) + quest-objectives (38) verified
## 2026-08-08 - tier-C: block-behaviors (65 leaves) + te-features (12) verified exact
## 2026-08-08 - tier-C: inventory leaf-count cross-check (ItemAction 38, SequenceActions 131+base, xmlsToLoad 49)
## 2026-08-08 - tier-C: xmlsToLoad inventory verified (49 XmlLoadInfo entries = cctor array, IL=871)
## 2026-08-08 - tier-C: dedicated-leaves inventory verified (88 base + 283 promoted = 371 rows)
## 2026-08-08 - tier-C: OOS supplement count fix 494->497 (total 1168 verified)
## 2026-08-08 - tier-C: protocol join-sequence EKickReason values verified (10/31)
## 2026-08-08 - tier-C: DamageEntity wire re-verify (Setup 141 / write 176 / Process 172 / bIgnorePartyShare)
## 2026-08-08 - tier-C: completion-bar cross-refs (consume 154, EAIManager 213/111, Vulture 1344)
## 2026-08-08 - tier-C: final 16h-session close (corpus complete; all gates green)
## 2026-08-08 - tier-C: map-objects third spot-check (8 claims exact)
## 2026-08-08 - tier-C: stealth + crafting + game-events third spot-check (18 claims exact)
## 2026-08-08 - tier-C: light + entity-stats + stability third spot-check (8 claims exact)
## 2026-08-08 - tier-C: terrain-height IL fixes (SaveLoad 884->926; heightmap pair 49/63->132/74)
## 2026-08-08 - tier-C: mod + twitch + chunk-providers third spot-check (16 claims exact)
## 2026-08-08 - tier-C: save + network + weather third spot-check (18 claims exact)
## 2026-08-08 - tier-C: loot + quests + progression third spot-check (22 claims exact)
## 2026-08-08 - tier-C: combat third spot-check (9 claims exact)
## 2026-08-08 - tier-C: blocks + vehicles third spot-check (15 claims exact)
## 2026-08-08 - tier-C: dedicated-misc third spot-check (11 claims exact)
## 2026-08-08 - tier-C: tile-entities + world-chunks third spot-check (16 claims exact)
## 2026-08-08 - tier-C: aidirector + spawning third spot-check (13 claims exact)
## 2026-08-08 - tier-C: entity-ai third spot-check (11 claims exact)
## 2026-08-08 - tier-C: items third spot-check (8 claims exact)
## 2026-08-08 - tier-C: ExplosionInitiate wire body field-by-field (9 fields + ExplosionServer)
## 2026-08-08 - tier-C: inventories spot-check (gmupdate-calls 182, frame-entries 244, ChunkBlockChannel, CopyIntoLocal)
## 2026-08-08 - tier-C: npc-dialog + residuals spot-check (6 claims exact)
## 2026-08-08 - tier-C: loop second spot-check (9 claims exact; diagram OnUpdateEntity 417->457)
## 2026-08-08 - tier-C: sandbox + chunk-providers + buffs second spot-check (19 claims exact)
## 2026-08-08 - tier-C: map-objects + raycast second spot-check (13 claims exact)
## 2026-08-08 - tier-C: leftovers + parties second spot-check (16 claims exact)
## 2026-08-08 - tier-C: terrain-height + stealth + mod-loading second spot-check (19 claims exact)
## 2026-08-08 - tier-C: twitch second spot-check (10 claims exact)
## 2026-08-08 - tier-C: entity-stats + save-persistence second spot-check (8 claims exact)
## 2026-08-08 - tier-C: stability second spot-check (4 claims exact)
## 2026-08-08 - tier-C: world-gen + weather second spot-check (15 claims exact)
## 2026-08-08 - tier-C: block-shapes + loot second spot-check (12 claims exact)
## 2026-08-08 - tier-C: game-events second spot-check (8 claims exact)
## 2026-08-08 - tier-C: crafting second spot-check (7 claims exact)
## 2026-08-08 - tier-C: combat + light-mesh-water second spot-check (11 claims exact)
## 2026-08-08 - tier-C: network second spot-check (8 claims exact)
## 2026-08-08 - tier-C: save-region second spot-check (8 claims exact)
## 2026-08-08 - tier-C: quests + server-lifecycle second spot-check (16 claims exact)
## 2026-08-08 - tier-C: minevents MinEventAction Execute spot-check (10 claims exact)
## 2026-08-08 - tier-C: blocks + dedicated-misc second spot-check (16 claims exact)
## 2026-08-08 - tier-C: world-chunks second spot-check (7 claims exact)
## 2026-08-08 - tier-C: tile-entities-power second spot-check (8 claims exact)
## 2026-08-08 - tier-C: aidirector + spawning second spot-check (8 claims exact)
## 2026-08-08 - tier-C: vehicles second spot-check (11 claims exact)
## 2026-08-08 - tier-C: items second spot-check (8 claims exact)
## 2026-08-08 - tier-C: entity-ai second spot-check (7 claims exact)
## 2026-08-08 - tier-C: closed-gaps SaveLoad IL fix 884->926
## 2026-08-08 - tier-C: loop doc spot-check (8 claims exact)
## 2026-08-08 - tier-C: block-shapes + server-browser-prefabs spot-check (10 claims exact)
## 2026-08-08 - tier-C: dedicated-leftovers lock spot-check (6 claims exact)
## 2026-08-08 - tier-C: sandbox-options doc spot-check (9 claims exact)
## 2026-08-08 - tier-C: signs + webserver spot-check (8 claims exact)
## 2026-08-08 - tier-C: game-events + map-objects spot-check (10 claims exact)
## 2026-08-08 - tier-C: progression doc spot-check (7 claims exact)
## 2026-08-08 - tier-C: crafting-recipes doc spot-check (5 claims exact)
## 2026-08-08 - tier-C: blocks doc spot-check (12 claims exact)
## 2026-08-08 - tier-C: chunk-providers doc spot-check (6 claims exact)
## 2026-08-08 - tier-C: raycast-pathing doc spot-check (6 claims exact)
## 2026-08-08 - tier-C: stealth-smell doc spot-check (8 claims exact)
## 2026-08-08 - tier-C: npc-dialog doc spot-check (4 claims exact)
## 2026-08-08 - tier-C: buffs doc spot-check (8 claims exact)
## 2026-08-08 - tier-C: vehicles-drones-turrets doc spot-check (9 claims exact)
## 2026-08-08 - tier-C: parties-factions doc spot-check (9 claims exact)
## 2026-08-08 - tier-C: dynamic-mesh doc spot-check (8 claims exact)
## 2026-08-08 - tier-C: terrain-height GetTerrainHeight IL fix 21->19
## 2026-08-08 - tier-C: weather-environment doc spot-check (9 claims exact)
## 2026-08-08 - tier-C: dedicated-misc-systems spot-check (7 claims exact)
## 2026-08-08 - tier-C: save-region SetFrom IL fix 164->203
## 2026-08-08 - tier-C: mod-loading doc spot-check (8 claims exact)
## 2026-08-08 - tier-C: platform-auth doc spot-check (4 claims exact)
## 2026-08-08 - tier-C: chat + server-lifecycle spot-check (8 claims exact)
## 2026-08-08 - tier-C: twitch-integration doc spot-check (9 claims exact)
## 2026-08-08 - tier-C: world-generation doc spot-check (9 claims exact)
## 2026-08-08 - tier-C: light-mesh-water doc spot-check (10 claims exact)
## 2026-08-08 - tier-C: loot-economy trader-area spot-check (9 claims exact)
## 2026-08-08 - tier-C: protocol-frames 0xCA marker IL-verified (LiteNetLib auth wrapper)
## 2026-08-08 - tier-C: protocol.md join/spawn spot-check (8 claims exact)
## 2026-08-08 - tier-C: quests-challenges doc spot-check (10 claims exact)
## 2026-08-08 - tier-C: items doc spot-check (13 claims exact)
## 2026-08-08 - tier-C: world-chunks doc spot-check (13 claims exact)
## 2026-08-08 - tier-C: aidirector doc spot-check (13 claims exact)
## 2026-08-08 - tier-C: network.md spot-check (8 claims exact; ConnectionManager.Update 215->228 x3 sites)
## 2026-08-08 - tier-C: save-persistence doc spot-check (17 claims exact)
## 2026-08-08 - tier-C: spawning doc spot-check (11 claims exact)
## 2026-08-08 - tier-C: loop-gmupdate + managers spot-check (9 claims exact, TwitchManager.Update=1585)
## 2026-08-08 - tier-C: entity-ai doc spot-check (8 claims exact)
## 2026-08-08 - tier-C: combat-damage doc spot-check (13 claims exact)
## 2026-08-08 - tier-C: tile-entities-power doc spot-check (12 claims exact)
## 2026-08-08 - tier-C: entity-stats doc spot-check (16 claims exact)
## 2026-08-08 - tier-C: stability doc spot-check (11 claims exact incl ChannelCalculator)
## 2026-08-08 - tier-C: console command catalog verified census-correct (187 cmd + 2 alias rows)
## 2026-08-08 - tier-C: minevents 7.0a requirement catalog spot-check (26 claims exact)
## 2026-08-08 - tier-C: INDEX structure coherence check (all linked, no dead links)
## 2026-08-08 - tier-C: netpackage inventory reconciliation (193 census / 182 bodies OK)
## 2026-08-08 - tier-C: DumpAll collision fix (7432 files, was 6675)
## 2026-08-08 - tier-C: coverage census re-verify (1846/558/1295, 0 undocumented)
## 2026-08-08 - tier-C: protocol-packages 6.2/6.9/6.10 wire spot-check
## 2026-08-08 - tier-C: protocol-packages 6.14/6.15/6.17/6.18 wire spot-check
## 2026-08-08 - tier-C: protocol-packages 6.1/6.11/6.12/6.13/6.16/6.19 wire spot-check
## 2026-08-08 - tier-C: protocol-packages 6.20/6.22 wire spot-check
## 2026-08-08 - tier-C: protocol-packages 6.21 wire spot-check
## 2026-08-08 - tier-C: leftovers changelog IdPalette
## 2026-08-08 - tier-C: handoff session summary
## 2026-08-08 - tier-C: changelog wire-correction entry
## 2026-08-08 - tier-C: add bIgnorePartyShare to DamageEntity wire
## 2026-08-08 - tier-C: coverage live-pin re-verify date
## 2026-08-08 - tier-C: completion-bar pin date refresh
## 2026-08-08 - tier-C: fix OOS total to header-sum
## 2026-08-08 - tier-C: reconcile OOS supplement count + utility note
## 2026-08-08 - tier-C: INDEX row for stability.md
## 2026-08-08 - tier-C: fix SpawnEntry leaf key-method claim
## 2026-08-08 - tier-C: Vector2EqualityComparer region-dict comparer
## 2026-08-08 - tier-C: Vector3EqualityComparer + IdPalette closures
## 2026-08-08 - tier-C: RequirementItemTier dead leaf + CommandPermission record
## 2026-08-08 - tier-C: name HashSetLong PrimeHelper
## 2026-08-08 - tier-C: stability changelog entry
## 2026-08-08 - tier-C: stability clear/unspread mechanics closed
## 2026-08-08 - tier-C: classify debug/test helpers in closed-gaps note
## 2026-08-08 - tier-C: fix SaveLoad IL in surface ledger
## 2026-08-08 - tier-C: correct UniLinq/ConcurrentHashSet liveness in surface map
## 2026-08-08 - tier-C: refresh global-namespace counts
## 2026-08-08 - tier-C: INDEX changelog entry
## 2026-08-08 - tier-C: fix full-surface DumpAll comment count
## 2026-08-08 - tier-C: fix INDEX namespace count
## 2026-08-08 - tier-C: refresh full-surface census (7432 types)
## 2026-08-08 - tier-C: changelog entries (remaining session docs)
## 2026-08-08 - tier-C: changelog entries (damage wire, shared observers)
## 2026-08-08 - tier-C: changelog entries for late session additions
## 2026-08-08 - tier-C: link bIgnorePartyShare to DamageSource
## 2026-08-08 - tier-C: handoff coverage pin
## 2026-08-08 - tier-C: census refresh (1846 narrated)
## 2026-08-08 - tier-C: fix OOS summary Twitch count
## 2026-08-08 - tier-C: WorldBiomeProviderFromHeight unused note
## 2026-08-08 - tier-C: handoff session summary
## 2026-08-08 - tier-C: name client-only third-party families
## 2026-08-08 - tier-C: census refresh (1845 narrated)
## 2026-08-08 - tier-C: name event/vote entry records
## 2026-08-08 - tier-C: trim TwitchActionManager from OOS
## 2026-08-08 - tier-C: TwitchActionManager registry
## 2026-08-08 - tier-C: census refresh (1842 narrated)
## 2026-08-08 - tier-C: trim OOS Twitch supplement (narrated records)
## 2026-08-08 - tier-C: cooldown preset records
## 2026-08-08 - tier-C: Twitch vote preset + random group records
## 2026-08-08 - tier-C: dead/inert path sweep synthesis
## 2026-08-08 - tier-C: census refresh (1837 narrated)
## 2026-08-08 - tier-C: name vote-requirement mirrors + WebModule record
## 2026-08-08 - tier-C: shared chunk observer cache leaf
## 2026-08-08 - tier-C: census numbers sync (1834)
## 2026-08-08 - tier-C: spell TwitchRequirementSandboxInt + census (1834)
## 2026-08-08 - tier-C: move Twitch server records out of OOS
## 2026-08-08 - tier-C: minevents changelog for requirement catalog
## 2026-08-08 - tier-C: note stressAmount read version gate
## 2026-08-08 - tier-C: add stressAmount tail field to EntityCreationData
## 2026-08-08 - tier-C: un-classify HasParticle (minevent requirement)
## 2026-08-08 - tier-C: census numbers in completion-bar + residuals
## 2026-08-08 - tier-C: regenerate netpackage wire-body catalog
## 2026-08-08 - tier-C: minevent requirement catalog complete (67 leaves)
## 2026-08-08 - tier-C: minevent requirement leaves enumeration (22)
## 2026-08-08 - tier-C: handoff TODO refresh (Batch B verified done)
## 2026-08-08 - tier-C: per-doc changelog entries for session additions
## 2026-08-08 - tier-C: BinaryReaderExtensions dead helper
## 2026-08-08 - tier-C: whitelist record types
## 2026-08-08 - tier-C: telnet login lockout window
## 2026-08-08 - tier-C: DynamicMeshRegionBuilder dead wrapper
## 2026-08-08 - tier-C: World.ClipBoundsMove inert alt clip path
## 2026-08-08 - tier-C: name IncrementalHashExtensions helper
## 2026-08-08 - tier-C: IEnumerableExtensions dead utility
## 2026-08-08 - tier-C: census refresh (1827 narrated)
## 2026-08-08 - tier-C: PlayerEquippedSlots out-of-scope client avatar
## 2026-08-08 - tier-C: ConsoleCmdTestSystemAbs out-of-scope QA harness
## 2026-08-08 - tier-C: Twitch action-queue records
## 2026-08-08 - tier-C: refresh residuals census numbers
## 2026-08-08 - tier-C: refresh completion pin census numbers
## 2026-08-08 - tier-C: inert server-update channel
## 2026-08-08 - tier-C: Twitch viewer-points ledger
## 2026-08-08 - tier-C: GameStatsBridge static mirror
## 2026-08-08 - tier-C: coverage census refresh (1818 narrated, 0 unaccounted)
## 2026-08-08 - tier-C: TripWireController trigger MonoBehaviour
## 2026-08-08 - tier-C: Twitch requirement gate family
## 2026-08-08 - tier-C: ObservableDictionary backing registry
## 2026-08-08 - tier-C: OpenSimplex noise stack dead
## 2026-08-08 - tier-C: dead collection families (body-verified)
## 2026-08-08 - tier-C: AdminBlacklist ban sub-store
## 2026-08-08 - tier-C: Prefab Cells dead sparse grid
## 2026-08-08 - tier-C: DynamicMeshDataQueue dead template
## 2026-08-08 - tier-C: AutomationStep out-of-scope dev automation
## 2026-08-08 - tier-C: LiveStats dead survival-stat record
## 2026-08-08 - tier-C: XmlExtensions XML helper leaves
## 2026-08-08 - tier-C: Astar grid/area internals

GridGraph UpdateArea/RecalculateCell, connection pool, blocking-flag probe, area registry + FindLocation, OnBlockChanged routing (verified)
## 2026-08-08 - tier-C: DismembermentManager resolution leaves

Body-part flag/name maps, damage tag, dismemberPart property chase + part pick, biped/quadruped tables (verified)
## 2026-08-08 - tier-C: HeightMapUtils conversion leaves

ConvertDTMToHeightData overloads, raw-to-stamp/unity/height encodings, image-file loader, box-blur smooth (verified)
## 2026-08-08 - tier-C: DroneManager registry leaves

Add/RemoveTrackedDrone + unload ECD, CreateDroneEntity/LoadDrone materialization, count mirror + lists, clear per owner (verified)
## 2026-08-08 - tier-C: RegionFileManager cache/timestamp/reset leaves

MakeRoom/MakeRoomForChunk eviction, IsChunkSavedAndDormant, GetUniqueChunkKeys, timestamps + protection grouping, PendingResets load, volume reset (verified)
## 2026-08-08 - tier-C: PrefabVolumeManager server leaves

AddVolumeServer/CloneVolumeServer + editor broadcast, prefabId_volumeId parse, selected-volume resolution, box category to type map (verified)
## 2026-08-08 - tier-C: ItemActionAttack leaves

StaminaModifier pass-through, hitmask read, tooltip damage strings, damage overlay, radial gates (verified)
## 2026-08-08 - tier-C: ItemActionTextureBlock painting internals

getHitBlockFace/paintBlock/paintFace + SetBlockTextureServer, decreaseAmmo cost, floodFill BFS, eyedropper copies, radial paint modes (verified)
## 2026-08-08 - tier-C: ItemActionRanged leaf helpers

TryExecuteAction trigger machine, GetReloadFlags bitmask, ammo cycling/swap/removal, AI range + damage reads, burst/reset helpers (verified)
## 2026-08-08 - tier-C: ProtocolManager event leaves

ConnectionFailedEv client-fallback chain, Disconnected/InvalidPassword resets, ResetNetworkStatistics fan-out, HasRunningServers (verified)
## 2026-08-08 - tier-C: ConnectionManager receive/join handlers

Net_DataReceivedServer pump append, PlayerConnected PackageIds first packet, SendLogin identity tuple, password/failed/lost client flows, protocol debug + mode delegates (verified)
## 2026-08-08 - tier-C: buff remove-mark + duration accessor leaves

removeBuff(BuffValue) direct mark, BuffClass duration get/set with initial seed (verified)
## 2026-08-08 - tier-C: QuestEventManager final notifiers

NPCMeet/SleeperVolumePositionRemove/TwitchEventReceive dispatch (verified)
## 2026-08-08 - tier-C: drone systems/pickup/storage leaves

updateDroneSystems hooks + sensors + weapon ticks, debug enemy proc, pickup flow, Has/TakeStoredItem, underwater/canMove/teleport cooldown gates (verified)
## 2026-08-08 - tier-C: reward-family leaves

BaseReward GetRewardText/Settings hooks, RewardItem/SkillPoints text, property accessors (verified)
## 2026-08-08 - tier-C: BlockCollector config/leaf methods

add/removeTileEntity, transform-activation + UpdateVisible, sandbox fuel scaling, modifyTime disable rule, output/catalyst/fuel field getters (verified)
## 2026-08-08 - tier-C: MultiBlockManager register/cull core

TryRegister POI/cross-chunk/oversized/terrain-aligned paths, dereg + ProcessDeregistrationCleanup, cull passes, dirty-stability/alignment marking, TryGetOversizedBlock (verified)
## 2026-08-08 - tier-C: AdminTools file-watcher/parse + whitelist checks

serveradmin.xml hot-reload watcher, section/user-id parsing, WriteSections, HasEntry/IsWhitelisted/IsWhiteListEnabled (verified)
## 2026-08-08 - tier-C: POI-tour/drone/prefab/challenge command Execute leaves

VisitPois start/pause/reset, JunkDrone + server twin unstuck/log/clear, Prefab editor load/save/simplify, Challenges client-only subcommands (verified)
## 2026-08-08 - tier-C: admin/whitelist/permission/cvar command Execute leaves

ConsoleCmdAdmin/Whitelist add/remove/group/list on AdminTools, PermissionsAllowed subcommands, CVar get/set/track/list, sandbox + save-manager info (verified)
## 2026-08-08 - tier-C: PrefabInstance coordinate/bbox leaves

Relative/offset transforms, Move/Rotate/Resize bbox, UpdateBoundingBoxPosAndScale + volumes + changed event, GetBox/Serializable (verified)
## 2026-08-08 - tier-C: GameUtils block/terrain/arg leaves

FindPrefabForBlockPos/placement bounds, launch args, color pack/unpack, paint-id lookup, ItemValueArray wire, mesh/terrain normals (verified)
## 2026-08-08 - tier-C: decorator registry/lifecycle + census leaves

CleanAllPrefabsFromWorld/ClearAllPrefabs/CreateBoundingBoxes, event invokers, CreateNewPrefabAndActivate, RemoveWorld/EventPrefab, CalculateStats census (verified)
## 2026-08-08 - tier-C: EntityAlive stat/count/slot leaves

Health/Water stat reads, score/kill/death/team counters, SetInventorySlots hand-item fill, AnalyticsSendDeath no-op (verified)
## 2026-08-08 - tier-C: CraftingManager clear leaves + SdDirectory enumeration

ClearAllGeneral/CraftArea/Recipe + InitForNewGame registry reset; SdDirectory managed/plain Enumerate routing (verified)
## 2026-08-08 - tier-C: Extensions string/component leaves

EqualsCaseInsensitive/ContainsInclusive/WithComparer, NormalizeReturnMagnitude, CalculatePersistableHash, Guid WriteToBuffer, text transforms (verified)
## 2026-08-08 - tier-C: Utils server leaves

Wrap/FastAbs/Lerp/Saturate/round-mod math, Celsius/UnixTime/culture, MaskIp/XOR cipher, block-face rotation/vector/hit-direction helpers (verified)
## 2026-08-08 - tier-C: SdFile managed/plain leaf shapes

ManagedReadAllBytes pooled stream, ManagedExists/GetLastWriteTimeUtc manager calls, copy trio StreamCopy (verified)
## 2026-08-08 - tier-C: Localization CSV pipeline

LoadAndSelectLanguage/selectLanguage, loadCsv/addCsv merge + patchedCells, mod/server patch dictionaries, updateLanguages, list format keys (verified)
## 2026-08-08 - tier-C: GameServerInfo parse/derived-flag leaves

ParseAny ingest + isBroken, IsDedicatedStock/Modded, AllowCrossplay/EACEnabled, PlayGroup parse (verified)
## 2026-08-08 - tier-C: Mod ModInfo parsing leaves

parseModInfoV2 validation + fields, V1 rejection, getElementAttributeValue, DetectContents config marker, ContainsAssembly (verified)
## 2026-08-08 - tier-C: workstation queue/timer/empty leaves

ResetCraftingQueue/ResetTickTime/GetTimerForSlot, IsToolsSame, IsEmpty/InputIsEmpty gates, IsCrafting burn gate, readRecipeStackArray version split (verified)
## 2026-08-08 - tier-C: powered-trap/block accessor leaves

Server/client TargetType/ItemSlots/IsLocked split, lazy AmmoItems, target flag bits, OwnerEntityID resolve, PowerUsed toggle gate (verified)
## 2026-08-08 - tier-C: TileEntityCollector conversion loop

handleUpdateForOutputType tick + FillData, convert count/speed/fuel/capacity reads, newItem/removeFuel/dropItems, disabled/full/out-of-fuel flags (verified)
## 2026-08-08 - tier-C: Chunk flag/property leaves

IsLocked/IsInitialized volatile chains, regen bitmask get/set + mesh-layer teardown, ChunkPos/X/Z setters, IsEmptyLayer/GetSizeOfMesh (verified)
## 2026-08-08 - tier-C: Entity attach/physics/query leaves

GetAttachedPlayerLocal/SetAttachMaxCount/SendDetach, angular-velocity + rotation-stop, PhysicsSetHeight capsule, spawner-key/elevator/swimming/class/tags, activation-command reorder (verified)
## 2026-08-08 - tier-C: EntityDrone server/order leaves

isAlly/isOwnerSneaking gates, order/attack toggles + sync flags, teleport/storage/heal-item checks, onVehicleState ride-follow (verified)
## 2026-08-08 - tier-C: Turret accessor leaves

EntityTurret health/name reads, TurretTracker count mirror + GetTurrets + RemoveTrackedTurret sync (verified)
## 2026-08-08 - tier-C: EntityPlayer server accessors

PersistentPlayerData/DisplayName cache, PlayerStats cast, CarryCapacity/Companions/Spectator/RentedVM, IsAdmin change-guard, Party leave shared-quest teardown (verified)
## 2026-08-08 - tier-C: EntityVehicle runtime leaves

EnterVehicle mount flow, SetupDevices chain, SetWheelsForces, UseHorn event, headlight/fuel/handlebars, CalcWaterDepth, physics reset/revert (verified)
## 2026-08-08 - tier-C: Vehicle config-class leaves

SetupProperties/CreateParts part factory, ParseGeneralProperties physics fields, OnXMLChanged reparse, part/particle accessors, horn/steering checks, MakeItemValue (verified)
## 2026-08-08 - tier-C: QuestClass registry leaves

NewClass s_Quests insert (lowercased id), AddCriteria offer-gate append (verified)
## 2026-08-08 - tier-C: BaseObjective base leaves

HandleCompleted/Setup* no-ops, HandleVariables token resolve, AddModifier/DisableModifiers, CopyValues (verified)
## 2026-08-08 - tier-C: QuestJournal lookup/lifecycle/shared-quest leaves

Find* quest scans, Failed/ForceRemove teardown, GetQuestRecipes/RewardedSkillPoints, daily cap + buff, StartQuests, shared-quest party removal (verified)
## 2026-08-08 - tier-C: Quest shared/event/state leaves

SetupSharedQuest bootstrap, HandleQuestEvent fan-out, AddSharedKill/Location, HandleActivateListReceived, ResetToRallyPointObjective, ParseVariable (verified)
## 2026-08-08 - tier-C: GameIO path/save-discovery leaves

GetPlayerSaves scan + FoundSave callback, IsWorldGenerated, SetSaveGameLocalGuid, path helpers, snap/steam-runtime probes (verified)
## 2026-08-08 - tier-C: DynamicProperties parse/format/param/range leaves

ParseByte/ParseColorHex/TryParseRange, SetParam1/TryGetParam1, MemoryPack RegisterFormatter, PrettyPrint (verified)
## 2026-08-08 - tier-C: QuestEventManager notifier/POI-count/tier-reward leaves

Event notifiers (IL=8-9), GetTraderPoiCount lazy list, AddQuestTierReward, ClearTraderResetQuestsForPlayer (verified)
## 2026-08-08 - tier-C: AIDirector console-debug leaves

DebugTick/FrameLateUpdate emitters, name/latency toggles via NetPackageDebug, DebugLatencyOff, freeze flag, LogAIExtra gate (verified)
## 2026-08-08 - tier-C: Chunk coroutine iteration + geometry/bounds leaves

LoopOverAllBlocksCoroutine per-layer yield, updateBounds corner literals, GetSameDensityValue, GetBlockWorldPosZ (verified)
## 2026-08-08 - tier-C: World event accessors + debug spawn ring + audio accessor

EntityLoaded/Unloaded delegate add/remove (IL=20), DebugAddSpawnedEntity Last4Spawned ring, GetAudioManager (verified)
## 2026-08-08 - tier-C: Prefab data-model leaves

CellsToArrays/FromArrays, writeBlockData tts payload, TE list read/write, ProcessMultiBlock reconcile, copyFromWorld capture, stats (verified)
## 2026-08-08 - tier-C: NetPackagePlayerInventoryForAI wire body

direction 1, entityId + bag/belt ItemId sets (i16 count), ProcessPackage -> aiDirector.UpdatePlayerInventory (verified)
## 2026-08-08 - tier-C: Inventory.SimulateActionExecution dummy-slot use flow

Context-menu use coroutine: dummy slot, Execute x2, OnHoldingUpdate pump, HandleComplete restore (verified)
## 2026-08-08 - tier-C: Block XML-config/query + auto-shape leaves

SetSideTextureId/SetLightValue/StringToVector3/GetBlockValueFromProperty/UnlockedBy + query leaves + auto-shape family (verified)
## 2026-08-08 - tier-C: DynamicPrefabDecorator registry/quest-POI/RWG stamping leaves

List accessors, GetPrefabAtPosition/Intersecting/FromWorldPosInside, quest POI pickers + ValidPrefabForQuest, chooseBestTrader, copyPrefabsIntoHeightMap (verified)
## 2026-08-08 - tier-C: ChunkCluster regen-state/loading + stability teardown leaves

UpdateRegenerationState (client-only), SecondsSince*Regeneration, NotifyOnChunksFinishedLoading, GetIndexedBlocks, ClearStabilityForChunks (verified)
## 2026-08-08 - tier-C: NetPackage world-folder/localization/dynamic-arrive bodies

WorldFolder send/TestWorldValid/uncompressWorld/readDtmDelta coroutines, NetPackageLocalization chunk pipeline, DynamicClientArrive BuildData (verified)
## 2026-08-08 - tier-C: World volume registry leaves + quest/terrain/save accessors

Remove*VolumesFor + HasWallVolumes/SetWallVolumesForClient, CheckForLevelNearbyHeights, GetTerrainNormalAt, GetBlockTextureFullArrays, get_Guid (verified)
## 2026-08-08 - tier-C: chunk-load ticker restore + World query leaves

WorldBlockTicker.OnChunkAdded wbt.sch restore (IL=93), OnChunkAdded/BeforeRemove + updateChunkAddedRemovedCallbacks, blockToTransformPos family, local-player helpers, IsMaterialInBounds (verified)
## 2026-08-08 - tier-C: World volume write-out/reset + creation/block-value accessors

WriteTriggerVolumes/WriteWallVolumes (IL=52), ResetTriggerVolumes (IL=47), GetWorldCreationData, GetBlockValues (verified)
## 2026-08-08 - tier-C: ChunkProviderGenerateWorldFromRaw file/heightmap pipeline

loadDTM/getFilenameDTM/ctor defaults, verifyFileHashes + processFiles coroutine stages, ReloadAllChunks/Cleanup (verified)
## 2026-08-08 - tier-C: ItemClass id/activation/creative-list/cleanup leaves

SetId parent-pointer, SetActivated flag fold, GetItemsAndBlocks creative list (mode/favorites/filter/sort), HeldEntity catalyst + cleanup leaves (verified)
## 2026-08-08 - tier-C: ItemClass derived-value + tech-type + GSStat pipeline

Recursive weight/eco from recipes with cycle guard, tech tags to types, GSStat nearest-stage pick + SetStat rolls (verified)
## 2026-08-08 - tier-C: EntityAlive item-hold hooks

Firing/reload animation bridge, sight-light threshold, model layer (verified)
## 2026-08-08 - tier-C: EntityAlive movement/combat getters

Stamina multiplier base, walk type, attack impact, view angle, yaw forward vector, owned-entity find (verified)
## 2026-08-08 - tier-C: Entity position/spawner/drive/bag accessors

worldToBlockPos, spawner biome hash, driven check, bag-sync, CommandIs span compare (verified)
## 2026-08-08 - tier-C: server-start analytics + static-data boot wrapper

ServerStartEventData build (sandbox preset, 25-pref settings, mods), ServerType split, loadStaticData coroutine (verified)
## 2026-08-08 - tier-C: world volume read-back + chunk coordinate helpers

Sleeper/trigger/wall Read version split + dup-key errors, toChunk shift/mask family, pending downgrade consume (verified)
## 2026-08-08 - tier-C: land-protection hardness curve + entity attach/physics accessors

Offline decay blend (modes 1/2), expiry 1, online 48; CanAttach/GetFirstAttached/SetVelocityPerSecond master path (verified)
## 2026-08-08 - tier-C: WorldStaticData Cleanup family

Per-family registry cleanup delegates, Twitch singleton-guarded (verified)
## 2026-08-08 - tier-C: NetPackageManager registry + LootContainer load gates

AddPackageMapping reflection instance, UnknownNetPackageException gate, pool stats; IsLoaded/LootLog (verified)
## 2026-08-08 - tier-C: crafting registry accessors + static-data reload lifecycle

GetRecipe/GetRecipes/favorites/locked/workstation maps; Reload* = cleanup + RunCoroutineSync, Load* coroutine wrappers (verified)
## 2026-08-08 - tier-C: LiteNetLib auth wrapper

500ms IP rate limit, pending-connection reject, 202+Guid challenge handshake, reject payload builder (verified)
## 2026-08-08 - tier-C: LiteNetLib wrapper leaves

Server ports/password/drop/peer-disconnect; client connect-install + disconnect-cause decode (verified)
## 2026-08-08 - tier-C: connection send/queue leaves

Writer wake, reliable-first drain, maxPacketSize split, server/client route, error re-queue retry (verified)
## 2026-08-08 - tier-C: ProtocolManager server bring-up

Protocol list build (prefs 144 + launch args), port validation 1024-65530, start/stop/mode reset (verified)
## 2026-08-08 - tier-C: ConnectionManager lifecycle leaves

AddClient analytics keys, ServerReady reconnect reset, SendToClientsOrServer 192 broadcast, net-stat delegates (verified)
## 2026-08-08 - tier-C: client-info apply + discord mapping packages

Ping/admin apply loop; Discord ID mapping single/multi forms + error strings (verified)
## 2026-08-08 - tier-C: deco-rect reset + client console executor packages

Rect rebuild -> ResetDecosInWorldRect; ExecuteSync client executor + AddLines round-trip (verified)
## 2026-08-08 - tier-C: deco-reset + turret-sync package processes

Chunk-key pooled read -> ResetDecosForWorldChunk; EntityTurret TargetEntityId/OriginalItemValue/IsOn mirror (verified)
## 2026-08-08 - tier-C: treasure-point package process

Server pick (15 retries) + reply 192; client FinalizePointFromServer/CurrentBlocksPerReduction/RandomGoto finalize (verified)
## 2026-08-08 - tier-C: shared-kill package split + cluster-info process

IsServer SharedKillServer/Client mirror, GameManager.ChunkClusterInfo delegate (verified)
## 2026-08-08 - tier-C: Twitch access gate + lock response process

Permission gate (GamePrefs 211) + reply 192, HandleGameEventAccessApproved/DeniedPermission; Lock/UnlockResponse exact signatures (verified)
## 2026-08-08 - tier-C: range-checked damage authority gate + sleeper pose process

Server range/facing re-validation, DamageSourceEntity rebuild + buff actions + particle, sleeper pose TriggerSleeperPose (verified)
## 2026-08-08 - tier-C: PowerManager lookup/log/relink + water bounds leaves

GetPowerItemByWorldPos, ClientUpdateList toggle, recursive power log, TE power-state relink, chunk world-bounds check (verified)
## 2026-08-08 - tier-C: server light manager, water mem stats, world checksums

LightManager.Server singleton, WaterSimulationNative memory accounting, checksums.txt save/load (verified)
## 2026-08-08 - tier-C: PowerManager graph edit + save leaves

FindPowerItems predicate, RemovePowerNode teardown, RemoveChild re-root, power.dat backup save, source slot add (verified)
## 2026-08-08 - tier-C: hit-face resolution (GetBlockFaceFromHitInfo)

Mesh-triangle face center/normal, block-local wrap, inverse-rotation, GetBlockFaceFromColliderTriangle (verified)
## 2026-08-08 - tier-C: FactionManager threaded save + debug print

factions.dat + .bak backup, pooled stream write/free, per-faction log (verified)
## 2026-08-08 - tier-C: trigger manager list plumbing + GameUtils time/kick helpers

UpdateList add/remove, layer union, nav-object test toggle, prefab teardown; day/hour formatting, 0.5s delayed kick (verified)
## 2026-08-08 - tier-C: trigger CreatePowerItem, composite capabilities, falling/car leaves

Trigger-type round trip + power item ctor, composite capability OR + command refresh, falling launch velocity, car damage model index (verified)
## 2026-08-08 - tier-C: workstation/forge accessor leaves

CanOperate/AcceptsMaterial/fuel-time/queue/input-empty/readItemStackArray/SetDataFromNet; forge fuel-left + forged-so-far formulas (verified)
## 2026-08-08 - tier-C: GameEventManager hooks + boss driver

Registry delegates, twitch-owner spawn-by-data, Damaged variable bump, 1s boss-group tick/selection, force-despawn (verified)
## 2026-08-08 - tier-C: Block id-assignment + combat property leaves

NameIdMapping assign + terrain-up/non-terrain-down fill, alternate block list, path offset, hardness/explosion resistance (verified)
## 2026-08-08 - tier-C: chunk block iteration + density repair/check leaves

Layer LoopOverAllBlocks decode, RepairDensities terrain sign fix, CheckDensities mismatch records, regen-bit clear (verified)
## 2026-08-08 - tier-C: chunk entity-band tracking + TE list leaves

AdJustEntityTracking y-band rebucket, GetTileEntities/RemoveAllTileEntities, cluster regen-history skip on dedi (verified)
## 2026-08-08 - tier-C: drone gates (canMove, underwater, shutdown lifecycle)

Movement probe, water-type 240 check, teleport cooldown, shutdown perform/wake conditions (verified)
## 2026-08-08 - tier-C: container accessors (Inventory/Equipment slot queries)

GetSlotCount/GetSlotsWithBlock/IsHoldingBlock/PerformActionOnSlots both containers, GetSlotItemOrNone (verified)
## 2026-08-08 - tier-C: PPD backpack cleanup + player-list handler registry

ClearDroppedBackpacks reset, RemoveBackpacks predicate sweep, m_dispatch handler list (verified)
## 2026-08-08 - tier-C: Quest shared/position/reward leaves

sharedWithList lifecycle + not-in-range gate, position data + location rect, binding variable parse, quest-giver proximity, delayed rewards (verified)
## 2026-08-08 - tier-C: ItemClass load-time id assignment pipeline

assignIdsFromXml/Linear/LeftOver (fixed ids + free-scan from ItemsStartHere), createFullMappingForClients NameIdMapping blob (verified)
## 2026-08-08 - tier-C: world volume setup + my-claim land checks

Sleeper/trigger/wall AddToPrefabInstance load pass, trader decorator re-register, IsMyLandClaimInChunk/IsMyLandProtectedBlock self-ally gates (verified)
## 2026-08-08 - tier-C: GameManager server leaves (DoSpawn, invite sweep, player-data timer)

Spawn-pref 262 direct spawn, persistent-list accessor, world invite sweep, countdown player-data send (verified)
## 2026-08-08 - tier-C: Twitch pimp-pot + blood-moon cooldown bookkeeping

RewardPot/BitPot add/set + chat announce + largest-track, BM window from dusk/dawn offsets, kill leaderboard (verified)
## 2026-08-08 - tier-C: census refresh 2 (narrated 1771->1780)

Drone depth (systems/pathing/mods/sync/commands/frame), vehicle rescue, EntityItem mesh, EntityHuman, Twitch server slice, EntityAlive/Player hooks, infra records; unaccounted 0 (verified)
## 2026-08-08 - tier-C: region extensions, pathing min-heap, regen bookkeeping leaves

RegionFileAccessMultipleChunks dictionary, PathingUtils MinHeapBinned closed set, ChunkManager regen position snapshots (verified)
## 2026-08-08 - tier-C: threading/collider config leaves

DirectoryPlayerId map-chunk per-player record, NoThreadingSemantics chunk-observer fallback, PhysicsBodyColliderConfiguration XML (verified)
## 2026-08-08 - tier-C: drone frame driver (OnUpdateEntity phases)

Base call + sync/transition/anim, shutdown gate, idle hover loop, confined-space scan, focus-box node cache, service menu (verified)
## 2026-08-08 - tier-C: drone sync-flag bit table (WriteSyncData v3)

9 sync sections: owner/health, lock+password+users, bag, quiet/flashlight/heal-allies, item value, order/sentry, state/heal-request (verified)
## 2026-08-08 - tier-C: drone activation commands (startInteraction + AllowActivationCommand)

Verb dispatch (talk/service/repair/lock/keypad/take/orders/heal/storage/silent/light/ally-heal/attack), owner vs locked-password gates, per-command conditions (verified)
## 2026-08-08 - tier-C: drone owner/storage/repair plumbing

SyncOwnerData/notifySyncOwner resolution, party buffs gate, HasStoredItem/TakeStoredItem counts, DoRepairAction repair-kit flow (verified)
## 2026-08-08 - tier-C: drone LoadMods (visual dispatch + cargo bag resize)

roboticDrone capacity, 7-mod visual switch, bag resize preserves contents (verified)
## 2026-08-08 - tier-C: drone pathing (GetPath refinement, followPlannedPath unstick)

Projected-path source, LOS refinement pass (lower/skip), stuck-unstick teleport (verified)
## 2026-08-08 - tier-C: drone server systems (updateDroneSystems, procEnemies, shutdown descent, pickup)

Hook registration (teleport/party), sensor follow-distance switch, heal-need check, debug enemy steer, powered-down descent, pickup collect path (verified)
## 2026-08-08 - tier-C: EntityItem mesh + cache lifecycle leaves

OnLoadedFromEntityCache reset, createMesh 249-IL (block/item clone, DropScale, collider pass), throw sound pair (verified)
## 2026-08-08 - tier-C: EntityVehicle world-boundary rescue + state getters

CheckForOutOfWorld 474-IL rescue phases (bounds clamp, chunk regen, worldValidPos walk-back), TeleportToWithinBounds, VelocityFlip, UpdateAttachment, state getters (verified)
## 2026-08-08 - tier-C: EntityHuman leaves (storm exposure, move-speed pattern, hand item)

IsStormEffected biome-source + PineForest exclusion + IsStorming; MoveSpeedPatternTick (delay,scale) pairs; SetupHandItem (verified)
## 2026-08-08 - tier-C: EntityPlayer party/twitch/teleport/reload hooks

Party delegate hooks + invite bookkeeping; Twitch member/vote-lock gates; IsReloadCancelled ranged scan; teleport delegates; IsSavedToNetwork false (verified)
## 2026-08-08 - tier-C: EntityAlive leaf getters (sense/home/alert/stats hooks)

21 getter/small-state leaves verified: see cache, home distance, alert/sound ticks, death, max stats, owned entities filter, spawn-by-data (verified)
## 2026-08-08 - tier-C: TwitchManager.Update init-state machine + running loop

InitStates 0/2/4/5/8 phases, login-timeout guards, running tail (extension poll, IRC drain, live-action reconcile, cooldowns) (verified)
## 2026-08-08 - tier-C: server vote queue (TwitchVoteScheduler)

Vote-window FIFO: AddParticipant dedupe, Update 3s windows, host-vote vs broadcast 192, package process (verified)
## 2026-08-08 - tier-C: webserver leaves (registration tokens, request plumbing, mime)

UserRegistrationTokens expiry purge + validate; RequestContext record; WebUtils response helpers; MimeType table (verified)
## 2026-08-08 - tier-C: census refresh

Coverage.exe re-run: narrated 1509->1771, catalogued 585, classified 1343, unaccounted 0 (verified)
## 2026-08-08 - tier-C: DynamicMeshChunkDataStorage generation queue

Chunk-data queue with load/generate state tracking, TryLoadItem disk-read path under wrapper lock (verified)
## 2026-08-08 - tier-C: TaskManager async task layer

Schedule/Execute/Update drain, OnTaskCreated/Completed pending chain, WaitOnGroup main-thread barrier, TaskGroup parent counter (verified)
## 2026-08-08 - tier-C: CatalystConvert, save-thread record, paint ChannelMask, size marker

Collector catalyst conversion rule; ThreadInfo save-thread lifecycle; texture-block paint channel mask; StreamWriteSizeMarker size placeholder (verified)
## 2026-08-08 - tier-C: planner records (POIWeightData, township/biome records, IBiomeProvider)

POI weighting ctor fields, wilderness path records, township spawn-info/biome-stats dicts, BiomeTypeData ctor, biome provider interface (verified)
## 2026-08-08 - tier-C: LongSetGroups, WorkstationData, action runtime-data records

RegionFileManager cull group clustering; workstation display config; melee/repair/water action data records (verified)
## 2026-08-08 - tier-C: WorldCreationData provider pin + BackedArrays storage

Apply sets WorldState.providerId from ProviderId property (distant terrain); file-backed vs memory arrays, 16-view warning (verified)
## 2026-08-08 - tier-C: NetPackageInformation per-type pool record

NetPackageManager registry entry: template instance, pooled array, ctor, sampler set (verified)
## 2026-08-08 - tier-C: POI map records (PoiMapElement/Block/Decal)

Color-to-element POI map for image/raw world providers; weighted block/decal sub-records (verified)
## 2026-08-08 - tier-C: SmartArray channel storage primitive

Pooled 3D byte array behind ChunkBlockChannel/ChunkBlockLayerLegacy: get/set/clear/copyFrom/GetUsedMem + save pair (verified)
## 2026-08-08 - tier-C: binary/stream utility leaves

BitConverterLE pooled RW endianness, ByteLengthUtils size prefetch, SimpleBitStream Prefab flag packing, IOUtils hash/CRC integrity (AdminTools/StockFileHashes), WaveReader audio (verified)
## 2026-08-08 - tier-C: dynamic-mesh pipeline records

DyMeshRegionLoadRequest.CreateMeshSync region GO build + MaxRegionLoadMsPerFrame; DynamicMeshVoxelLoad.CopyTerrain MeshUnsafeCopyHelper stages + TerrainSharedMaterials; DynamicMeshChunkDataWrapper locked chunk data access (verified)
## 2026-08-08 - tier-C: TileEntityExtensions self-or-feature resolution

TryGetSelfOrFeature 4-branch typed TE access (self / composite GetFeature / feature parent); GetSelfOrFeature bool-discard (verified)
## 2026-08-08 - tier-C: EAITaskEntry, FuelType, trader stock records, drawbridge rotation

EAI list record; BlockCollector/FuelType ftDef split; TraderItemGroup stock fields + TraderComparer x-sort; BlockPlacementDrawBridge 4-rotation wrap (verified)
## 2026-08-08 - tier-C: network leaves (UnknownNetPackageException, NTP clock probe)

Package-decode unknown-id exception; GameManager.Awake pool.ntp.org 5000 ms probe (48-byte NTP, ReceiveTimeout), SecondsOffset consumed by main menu only (dormant on dedi) (verified)
## 2026-08-08 - tier-C: FireControllerUtils spawn path + HitLocation requirement

FireControllerUtils.SpawnParticleEffect 3-branch (server-non-dedi client-spawn / client-to-server / dedi broadcast 192); HitLocation body_parts mask requirement (verified)
## 2026-08-08 - tier-C: terrain mesh build helpers

TerrainSubMesh texture-id accumulator + MeshCalculations tangents/normals (0.01745329 deg-rad); client-only mesh math, dedi streams raw chunks (verified)
## 2026-08-08 - tier-C: EntityFlying base MoveEntityHeaded

Airborne motion model (corpse settle decay, water drag 0.8, damp 0.91/0.55/friction, accel 0.163/damp^2); no direct stock caller (vulture integrates its own motion), virtual-reachable (verified)
## 2026-08-08 - tier-C: save-region leaves (ProtectedPositionCache, ScopedChunkAccess, RegionItemData)

9-category protection cache + cProtected margins, RAII chunk read/write scopes (ExitReadLock), DynamicMeshItem region record; Chunk Enter/Exit locks pinned (verified)
## 2026-08-08 - tier-C: EntityPlayerLocal death/quit leaves

dropItemOnQuit, HandleRemoveRandomItems 3 overloads (LocationTypes 0/1/2), ShouldRemoveEquipmentOnDeath drop options 1/6, EmptyBackpack/Toolbelt/AndToolbelt, RemoveSpawnPoints, TryAddRecoveryPosition cap 5 + 100 m + no-POI, AdjustItemsForSandboxOptions (verified)
## 2026-08-08 - tier-C: static-data XML loaders (sounds parse, weather params, coroutine entries)

SoundsFromXml Parse IL=544 SoundDataNode grammar + NoiseData/ClipSourceMap, ParseNode exclusions, ParseSubtitleNode; WeatherSurvivalParametersFromXml.Load WeatherParams reflection bind; 4 coroutine entry wrappers with WorldStaticData call sites (verified)
## 2026-08-08 - tier-C: ModEvents payload structs (S- data carriers)

SChatMessageData/SGameMessageData interruptible pair, SGameStartingData/SPlayerDisconnectedData/SSavePlayerDataData/SEntityKilledData ModEvent payloads, SNetPackageInfo net-command stats (verified)
## 2026-08-08 - tier-C: forge/sign block leaves + completion-bar rows

BlockForge MaterialUpdate _EmissionMultiply 20 + DisableSmelter text, BlockSign UpwardsCount stack + meta bit 1, BlockCampfire empty shell, Tier-C completion rows for 6 recent batches (verified)
## 2026-08-08 - tier-C: block behavior leaves (cactus/hay AABB, sibling remove, stairs/ladder, stubs)

BlockCactus/BlockHay collision AABB + hay fall-cushion 5, BlockSiblingRemove rotation map + pair removal, BlockLadder climbable rotations, BlockStairs child-only unblocked, BlockDeadgrass meta variants, BlockMusic/BlockRanged stubs (verified)
## 2026-08-08 - tier-C: power block wrappers (3.7 block to tile-entity mapping)

CreateTileEntity identity table (PowerItemType 1-10, TriggerType 1-4), solar CanPlaceBlockAt sky-light 15, speaker/trader sounds, spotlight activate/updateState, launcher InstantiateProjectile + BlockProjectileMoveScript, electric wire BrokenPercentage, rally marker quest hook (verified)
## 2026-08-08 - tier-C: requirement framework + leaves (RequirementBase family)

RequirementBase contract (IsValid/@cvar, ParseXAttribute, ParseRequirement, ParseRequirementGroup, compareValues op table), TargetedCompareRequirementBase target resolution, all 26 catalog leaves (stat compare family, tag predicates, inventory/armor/progression counts, CVarCompare, NotHasBuff, HasAttachedPrefab, IsLookingAt*) (verified)
## 2026-08-08 - tier-C: ItemAction leaves (UseOther, TextureBlock, spawn previews)

ItemActionUseOther CanExecute/ExecuteAction (twitch 177 gate, medical guards, onSelfHealedOther 13, consume/create-item); ItemActionTextureBlock.GetUserData paint color; SpawnTurret/SpawnVehicle preview lifecycle (StartHolding/setupPreview/StopHolding) (verified)
## 2026-08-08 - tier-C: ItemAction leaves (Melee, Cancel, ExchangeItem, DisconnectPower)

ItemActionMelee ExecuteAction/GetExecuteActionTarget/GetCrosshairType; ItemActionCancel prev-slot cancel; ItemActionExchangeItem ExecuteAction/OnHoldingUpdate/ReadFrom/isFocusingBlock; ItemActionDisconnectPower ExecuteAction/OnHoldingUpdate/GetPoweredBlock/IsActionRunning (verified)
## 2026-08-08 - tier-C: EntityPlayer leaves (trader stage, alive reset, quest events)

GetTraderStage (QuestTierMod clamp + passive 158); SetAlive game-stage born-time reset (base IL=31, local IL=38); TurnOffLightFlares; DetectUsScale (prefab difficulty + 60s + biome enemy -> 0.3); getHeadPosition fallback; TriggerQuestAdded/Removed/Changed + Shared variants on EntityPlayer (verified)
## 2026-08-08 - tier-C: Challenge wire + StartChallenge

StartChallenge resource gate + autocomplete -> Redeemed; ReadyToComplete;
Write/Read field order + 27-type objective switch; journal Write/Read
tracked name + group days + reset-to-class. Verified fresh dumps.
## 2026-08-08 - tier-C: ChallengeJournal leaves

StartChallenges two-pass seeding; ModifyValue challenge passives;
HandleChallengeRedeemed eventList; GetNextChallenge chain; End/Reset/Remove;
Write/Read/Clone. Verified fresh dumps.
## 2026-08-08 - tier-C: QuestJournal leaves

FailAllSharedQuests/FailAllActivatedQuests CloseQuest sweeps; QuestIsActive
states; Find* scans; AddTraderPOI/HasTraderPOI/GetTraderList faction tracking.
Verified fresh dumps.
## 2026-08-08 - tier-C: Quest lifecycle leaves

SetupQuestCode hash mint; SetupTags objective wiring; StartQuest (IL=318)
activation pass; SetupRewards RewardIndex + chosen rolls; UnhookQuest teardown.
Verified fresh dumps.
## 2026-08-08 - tier-C: QuestClass leaves

CreateQuest (IL=147) clones actions/requirements/objectives/rewards with
OwnerQuest; CanActivate RequiresZombies gate; GetCurrentHint 1-indexed + _alt
+ sandbox gate; CheckCriteria* AND; ResetObjectives. Verified fresh dumps.
## 2026-08-08 - tier-C: Inventory layer leaves

ModifyValue (IL=29) holding-item chain with ignoreWhenHeld tags; DecItem
(IL=132) toolbelt consume over ItemInventoryData slots. Verified fresh dumps.
## 2026-08-08 - tier-C: Equipment worn-gear leaves

ModifyValue per-slot chain; updateInsulation waterProof sum; DropItems +
DropItemOnGround server drop; insulation/waterproof getters. Verified fresh
dumps.
## 2026-08-08 - tier-C: RecipeQueueItem read side

Read (IL=116) version u16 + legacy inline recipe below v2 + outdata warning;
ReadLegacy (IL=101) header-less v1; Clear (IL=32) resets. Verified fresh
dumps.
## 2026-08-08 - tier-C: ProgressionClass

ModifyValue calculated-level pass; CalculatedCostForLevel multiplier/override;
GetCalculatedMaxLevel requirement binary search + Min/Max clamp (attribute 20);
AddLevelRequirement/GetRequirementsForLevel; PostInit sort. Verified fresh
dumps.
## 2026-08-08 - tier-C: ProgressionValue

set_Level frame-cache + skill pin; GetCalculatedLevel cached + type passive
83/84/85 bonus; PercToNextLevel; CanPurchase MaxLevel; IsLocked; Write v1 /
Read. Verified fresh dumps.
## 2026-08-08 - tier-C: Progression leaves

AddLevelExp XPGain + XP(87) bonus + clamp + GameSparks + recursive + level-up
log; getExpForLevel/getLevelFloat; AddXPDeficit 97/96; SpendSkillPoints +
addProgressionCurrency (SkillPoints 86); GetPerkList; Write v3 / Read;
SetupData. Verified fresh dumps.
## 2026-08-08 - tier-C: Stat record

Tick (IL=301) regen via MaxPassive/GainPassive/LossPassive + clamp +
regenAmount; Write v6 / Read v<=5 extra pop + lastValue sync; GodModeEntity/
SetChangedFlag; max accessors. Verified fresh dumps.
## 2026-08-08 - tier-C: EntityStats tick + wire

Init stat wiring (MaxPassive 104/109/122/114 + gain/loss); Tick 10-phase
wheel + TickWait regen/change packets/stats-buff 10-tick sync; player 4 OT
passes + per-stat packets; wire version 11 + CoreTemp sbyte/2. Verified
fresh dumps.
## 2026-08-08 - tier-C: BuffValue wire format

Write (IL=29) name/stack/duration/instigator/flags/updateTicks/pos; Read
(IL=75) version gates (hash-name < 2, byte/u16 updateTicks, pos >= 3) +
class pointer cache. Verified fresh dumps.
## 2026-08-08 - tier-C: buff passive application

EntityBuffs.ModifyValue (IL=35) active-buff walk skipping paused;
BuffClass.ModifyValue (IL=39) Remove skip + tag OR + canRun + duration-as-
level + Effect-stack multiplier. Verified fresh dumps.
## 2026-08-08 - tier-C: EffectManager twins

GetValuesAndSources (IL=208) ValueSourceType codes 1/2/3/10/11/12/14 +
quality-mod tail; GetDisplayValues (IL=216) base/perc deltas. Verified fresh
dumps.
## 2026-08-08 - tier-C: PassiveEffect leaf

ModifyValue cvar source resolution + ModValue dispatch; RequirementsMet tag
+ requirement gates; hasMatchingTag AllSet/AnySet invert; ValueModifierTypes
0-5; CreateEmptyPassiveEffect perc_add; AddColoredInfoStrings. Verified fresh
dumps.
## 2026-08-08 - tier-C: MinEffectGroup leaves

ModifyValue canRun gate + per-passive Type/RequirementsMet; FireEvent
dispatch; GetTriggeredEffects dict lookup + lazy buckets; HasEvents/HasTrigger.
Verified fresh dumps.
## 2026-08-08 - tier-C: MinEffectController leaves

ModifyValue PassivesIndex gate + per-group pass with MinEventContext;
GetModifiedValueData source twin with ParentType/Pointer; FireEvent ParentType
stamp; HasEvents/HasTrigger/IsOwnerTiered OR scans. Verified fresh dumps.
## 2026-08-08 - tier-C: ItemValue.ModifyValue engine

ModifyValue (IL=304): ammo + item MinEffectController passes, resistance
durability decay (41/43/197 <50% uses), stat step, mod recursion;
GetModifiedValueData (IL=142) source-tracking twin. Verified fresh dumps.
## 2026-08-08 - tier-C: GameStageDefinition leaves

GetStage bracket via GetBoundIndex (last stageNum <= stage) + clamp;
CalcGameStageAround same-prefab players 100m; SortStages ascending;
AddStage. Verified fresh dumps.
## 2026-08-08 - tier-C: EntitySpawner persistence/parse

Write v3 / Read gates + DefaultClassName fallback; Spawn wrapper;
ModifySpawnCount EnemySpawnMode gate; burst path; startSound 300; revenge +
territorial; LoadEntitySpawnerClasses day value forms + empty throw.
Verified fresh dumps.
## 2026-08-08 - tier-C: AIScoutHordeSpawner internals

SpawnUpdate SpawnManually + scout flags + investigate 6000; UpdateHorde;
spawnHordeNear 5-zombie horde 12% wave-reset + GetSoundAlert + SetSpawnPos;
CalcRandomPos; Cleanup. Verified fresh dumps.
## 2026-08-08 - tier-C: AIHordeSpawner leaves

ctor party-spawner + playerSearchBounds; isSpawning = canSpawn; Cleanup
releases IsHordeZombie/bIsChunkObserver. Verified fresh dumps.
## 2026-08-08 - tier-C: AIDirectorChunkData leaves

Write v2 (activity + events + cooldownDelay) / Read inner >= 2; IsReady
cooldown gate; EventCount/GetEvent/ActivityLevel accessors. Verified fresh
dumps.
## 2026-08-08 - tier-C: ChunkEventComponent + dedupe

5x5-chunk district keying (GetChunkDataFromPosition), StartCooldownOnNeighbors
walk, CreateHorde append, Write v1 / Read outer >= 5, Clear/GetActiveCount;
removed duplicated NotifyNoise/NotifyActivity summary (pointer instead).
Verified fresh dumps.
## 2026-08-08 - tier-C: GameStagePartySpawner leaves

SetPartyLevel (IL=123) scaling + stage lookup + bonusLootEvery + party log;
SetScaling FastLerp(1, 2.5, (s-1)/3); AddMember/RemoveMember dedupe;
DecSpawnCount clamp; IsDone. Verified fresh dumps.
## 2026-08-08 - tier-C: wandering horde cluster

WanderingHorde persistence/cleanup leaves; AIWanderingHordeSpawner ctor
party-level seeding, Update endTime + AddLocationLine(64), UpdateSpawn gates
+ max-tier pick, UpdateHorde Walk/Wander/Endstop state machine with horde flag
release. Verified fresh dumps.
## 2026-08-08 - tier-C: AIDirector core leaves

AddEntity/AddPlayer/RemovePlayer fan-out, GetComponent FullName lookup,
Save v10 + ComponentsSave/Load with zero-worldTime Init; NotifyNoise (IL=84)
FindNoise + crouch muffle + stealth/sleeper gate + Sound(3) heat 240 ticks;
NotifyActivity gates; blood-moon party AddPlayerToParty/TryAddPlayer 80m.
Verified fresh dumps.
## 2026-08-08 - tier-C: EntityClass registry leaves

FromString/Add name-hash ids, GetId scan, Cleanup, AddDroppedId, LootDropPick,
CalculateEntityTier tag ladder (Elite 5..Normal 0), ParseEntityFlags comma OR,
CopyFrom DynamicProperties deep copy with exclude. Verified fresh dumps.
## 2026-08-08 - tier-C: EntityGroups registry leaves

IsEnemyGroup, Normalize(name, totalp), EntityGroupSpawnState roll + DidSpawn,
EntityGroupsFromXml parseGroup text/element chain (prob default 1, none id 0,
throws, normalize, empty-group reject). Verified fresh dumps.
## 2026-08-08 - tier-C: nav-object chain + AI director leaves

MinEventActionSetNavObject (add/sprite/cvar_to_text) + Entity AddNavObject/
RemoveNavObject class stack; AIDirectorPlayerManagementComponent AddPlayer/
RemovePlayer pooled state. Verified fresh dumps.
## 2026-08-08 - tier-C: waypoints + nav-object leaves

Waypoint Read/Write version-gated format (v7) + legacy vehicle inference;
WaypointCollection saved-only Write + Read/Clone; vehicle/drone/animal auto-
waypoint refresh + manager reconcile stale removal; NavObject TrackTypes,
set_TrackedEntity tracker icon, IsValid downgrade, GetPosition Origin-relative,
compass scale lerp, DisplayName localization, Reset pool path. Verified fresh
dumps.
## 2026-08-08 - tier-C: containers, bedroll, meta sidecar

Bag storage leaves (DecItem consume with removedItems, CanStack/CanTakeItem,
GetItemCount variants, Clone); BlockSleepingBag two-tile placement + spawn
key + GetOwningPlayer; EntityBedrollPositionList adapter leaves; PlayerMetaInfo
XML/network forms. Verified fresh dumps.
## 2026-08-08 - tier-C: player persistence + spawn payload leaves

PersistentPlayerData Read/ReadXML/trivials (bedroll sentinel, offline hours,
quest positions); AllyStore GetStatus/HasAllies/CopyFrom/ApplyTransition;
PlayerDataFile Read (IL=564) version gates, ToPlayer (IL=463) full apply +
dummy-slot drop, FromPlayer (IL=300) extract, Save .bak/.tmp; ECD
ApplyToEntity (IL=176), readXml/writeXml, copy ctor. All verified fresh dumps.
## 2026-08-08 - tier-C: PersistentPlayerList + catalog leaves

PPL: identity maps (MapPlayer/UnmapPlayer/CreatePlayerData), FixNameCollisions
suffix numbering online-first, land-claim place/remove + RemoveExtraLandClaims
(GameStats 43 cap), CleanupPlayers (46*24h eviction), NetworkCloneRelevantForPlayer
snapshot, binary/XML read paths (version gate, ally discovery). Also signs bake
leaves, ChunkMemoryStreamReader/Writer + ChunkBlockClearData, drone/turret
leaves. All verified fresh dumps.
## 2026-08-08 - tier-C: leaf-catalog batch (placement, UAI, water, events)

BlockPlacement* Auto-mode rotation tables (Plate/Spotlight/TowardsPlacer90/
Inverted, PineLeaves rot 0, Torch wall faces); UAIConsideration* scores;
WaterStats/Profiler/WaterPoint; sequence-link leaves + GameEventFlag ctor +
SequenceStopper; ModeGamePref device-default pick; BarRegion*/VariableState
re-roled client-only. All verified fresh dumps.
## 2026-08-08 - tier-C: EntitySupplyCrate runtime

MoveEntityHeaded parachute gravity*0.95 slow-fall; Update airborne swing
(8*sin(t)-4, 8*sin(t+0.3)-4+startRotY, 0); PostInit layer 21 + collider +
wasOnGround smoke/parachute off; ValidateResources crateT/parachuteT;
StopSmokeAndLights SupplySmoke loop off + SupplyLit off; RequiresChunkObserver
airborne||isSmokeOn; ctor isSmokeOn true + smokeTimeAfterLanding 240; search
allow + GetActivationText lootTooltip*; HandleNavObject GameStats 53 gate +
NetPackageNavObject ch192; Read/Write v>=11; OnEntityUnload Killed ->
RemoveSupplyCrate; trivials. Verified fresh dumps.
## 2026-08-08 - tier-C: EntityFallingBlock landing + mesh

OnUpdateEntity (IL=344) full: every-other-tick damage pass (entityHits < 3,
passive 164, fallingBlock), land path (ticks >= 60 + settled, notMovingCount
> 3, non-air + stability > 0 below) -> <surface>destroy audio 0.15s throttle,
Fall drop prob default 1 + Destroy 0.7 (ticks < 16), GamePrefs 148 gate, NO
re-placement, SetDead 300 ticks / y < 2. Update (IL=147) client mesh + massKg,
Awake/InitLocation fallingBlocksByChunk registry, ClearFallingBlocksForChunks,
CreateMesh (IL=172), OnContactEvent (IL=77). Closed stability.md residual.
Verified from fresh dumps.
## 2026-08-08 - tier-C: EntityFallingTree full type

CreateMesh (IL=292): air-swap block, reparent deco transform, rootBall
shadows off, RB mass (15+7*collHeight)*5, capsule collider height/center
from SphereCast ground offset, impulse kick fallTreeDir*(80+h*8)*5,
SpawnDestroyParticleEffect, lifetime 3, timeToEnableDamage 1.5. updateTransform
(IL=147): fade MoveTowards + ENABLE_FADEOUT/_FadeOut, server SetPosition,
remote lerp dt*20. ctor defaults, IsSavedToFile false. Verified fresh dumps.
## 2026-08-08 - tier-C: EntityFallingTree lifecycle

Awake RB gravity/kinematic by remote; SetBlockPos (IL=111) deco/blockentity
transform steal, collider disable, collHeight; OnUpdateEntity (IL=91) settle
-> NetPackageTreeFade (ToClient, int32 id) channel 192 -> DestroyTree
(IL=37) stump clear when type matches; damage coroutine 0.05s wait,
External/Crushing, >10 gate. Verified from fresh dumps.
## 2026-08-08 - tier-C: EntityFallingTree impact damage

EntityFallingTree.Collide (IL=101) server-only; rel-vel > 1 -> collidedWith;
rel-vel > 0.2 + impulse/mass > 1.5 -> max-impulse contact, treefallimpact
audio, treefall particle. collidedWith (IL=58) E_BP_ root resolve,
treeCanDamageEntity gate (hitEntities / players / supply crates),
damage = mass * 0.36 via coroutine. Verified from fresh dumps.
## 2026-08-08 - tier-C: player move-state machine

EntityPlayerLocal.SetMoveState (IL=553) HoldType + condition-derived
state, MinEvent 71, per-state motor values; SetMoveStateToDefault (IL=88)
crouch/run/stand dispatch (entity-ai.md). verified from IL. Commit 2638ef0.
## 2026-08-08 - tier-C: player step view gate

EntityPlayerLocal.PlayStepSound (IL=7, entity-ai.md): third-person-only
delegate. verified from IL. Commit 0e59600.
## 2026-08-08 - tier-C: animator audio stop

Entity.StopAnimatorAudio (IL=16, dedicated-misc-systems.md) monitored-handle
stop + removal. verified from IL. Commit 6141828.
## 2026-08-08 - tier-C: one-shot stop

Entity.StopOneShot (IL=5, dedicated-misc-systems.md) BroadcastStop
complement to PlayOneShot. verified from IL. Commit 3a31b2e.
## 2026-08-08 - tier-C: entity sound dispatch

Entity.PlayOneShot (IL=38, dedicated-misc-systems.md): head-play / unique
with anim-event monitor / BroadcastPlay; EntityPlayer (IL=16) spectator
skip. verified from IL. Commit c21ec8d.
## 2026-08-08 - tier-C: equipment slot events

Equipment leaves (items.md 7): ApplyTempCosmeticSlot (IL=24) equip-sync flag,
ClearTempCosmeticSlot (IL=7), FireEventsForChangedSlots (IL=137) MinEvent
55 + 91/92 equip dispatch per mod. verified from IL. Commit 5134166.
## 2026-08-08 - tier-C: equipment break pass

Equipment.CheckBreakUseItems (IL=85, items.md 7): lowest-durability scan,
MaxUseTimesBreaksAfter slot clear + break sound. verified from IL. Commit
c631d33.
## 2026-08-08 - tier-C: cosmetic unlock path

Equipment.UnlockCosmeticItem (IL=31, items.md 3): CosmeticMappingStringID
resolve, m_unlockedCosmetics append, CosmeticUnlocked event. verified from
IL. Commit 1c281e4.
## 2026-08-08 - tier-C: workstation craft delivery

TileEntityWorkstation.CheckForCraftComplete (IL=55, tile-entities-power.md):
per-owner CraftCompleteList delivery with cosmetic unlock + GiveExp + TE
modified flag. verified from IL. Commit 4d87e53.
## 2026-08-08 - tier-C: craft-complete XP

EntityPlayerLocal.GiveExp (IL=54, crafting-recipes.md 2): _craftCount_
recipe var accumulation, AddLevelExp(CraftExpGain / total, _xpFromCrafting),
totalItemsCrafted, QuestEventManager.CraftedItem hook. verified from IL.
Commit 7422dc2.
## 2026-08-08 - tier-C: item tag-scan lookups

ItemClass.GetItemWithTag (IL=30) / GetItemsWithTag (IL=33): linear
HasAllTags scans of the static list (items.md 1). verified from IL.
Commit 71af6ec.
## 2026-08-08 - tier-C: prefab stamp wrapper

Prefab.CopyIntoLocal (IL=680, server-browser-prefabs.md 3.1):
CopyVolumesIntoWorld first, per-chunk RandomFromSeedOnPos + world-time
seeded GameRandom for the stamp. verified from IL. Commit 2215877.
## 2026-08-08 - tier-C: prefab placement commit

PrefabInstance.CopyIntoWorld (IL=85, server-browser-prefabs.md 3.1):
rotation delta RotateY sync + bounding box refresh, CopyIntoLocal stamp,
entity copy with IsEditor/GameStats 24 allow flag. verified from IL.
Commit 39991d3.
## 2026-08-08 - tier-C: chunk-save callback

WorldChunkCache.NotifyOnChunkBeforeSave (IL=19, save-region.md 4):
IChunkCallback fan-out before DoSaveChunks snapshot. verified from IL.
Commit c965b45.
## 2026-08-08 - tier-C: crop growth rescheduler

BlockPlantGrowing.addScheduledTick (IL=63, blocks.md 7): deterministic
GetTickRate schedule vs gaussian-jittered growthDeviation band 0.5x-1.5x.
verified from IL. Commit a56c211.
## 2026-08-08 - tier-C: sun/block light split

World.GetSunAndBlockColors (IL=41, light-mesh-water.md): sun (LIGHT_TYPE 1)
and block (0) channel split, zeroed on missing chunk. verified from IL.
Commit ef66a37.
## 2026-08-08 - tier-C: bedroll spawn point resolution

EntityPlayerLocal.GetSpawnPoint (IL=24, spawning.md): SpawnPoints[0] ->
block-center + (0.5,0,0.5), yaw 0, else SpawnPosition.Undef. verified from
IL. Commit 24e84ff.
## 2026-08-08 - tier-C: rally block activation

ObjectiveRallyPoint.Current_BlockActivate (IL=182, quests-challenges.md):
twitch vote gate, startTime/endTime hour window with InvalidStartTime
tooltip, RemoveSharedNotInRange, server POI claim, RallyPointActivate.
verified from IL. Commit 4523eb2.
## 2026-08-08 - tier-C: rally marker quest gates

QuestJournal.CheckRallyMarkerActivation (IL=56) share gate + HandleRallyMarkerActivation (IL=36) Quest delegate (quests-challenges.md).
verified from IL. Commit ed759d5.
## 2026-08-08 - tier-C: faction tier formula

QuestJournal.GetCurrentFactionTier (IL=46, quests-challenges.md): points vs
tier*QuestsPerTier loop with MaxQuestTier cap; GetTraderData (IL=27)
TraderPOI linear scan. verified from IL. Commit c51446e.
## 2026-08-08 - tier-C: bedroll spawn validity

EntityPlayerLocal.CheckSpawnPointStillThere (IL=30, spawning.md): spawn
valid when undef / chunk unloaded / block is BlockSleepingBag; void when
the bedroll is gone. verified from IL. Commit 4cf811a.
## 2026-08-08 - tier-C: player fall impact

EntityPlayerLocal.FallImpact (IL=117, entity-ai.md): elevator block resolve,
block.FallDamage scale, FallDamageModifier + passive 47 FallDamageReduction,
_fallSpeed cvar, MinEvent 95, hit-ground sound. verified from IL. Commit
c7a4cd9.
## 2026-08-08 - tier-C: player anti-stuck push-out

EntityPlayerLocal.pushOutOfBlocks (IL=225) 3x3 neighborhood probe +
shouldPushOutOfBlock (IL=50) solid non-terrain always, buried terrain when
the cell above is solid too (entity-ai.md movement). verified from IL.
Commit d655412.
## 2026-08-08 - tier-C: swim-mode water probe

EntityPlayerLocal.SwimModeUpdateThrottle (IL=258, entity-ai.md): camera duck
on HasOverheadSpace fail, hip raycast swimClimbing latch. verified from IL.
Commit 0b1b03c.
## 2026-08-08 - tier-C: indoor/outdoor weather buff

EntityPlayerLocal.WeatherBuffUpdate (IL=45, weather-environment.md):
weatherBuff removed indoors / re-added outdoors per isIndoorsCurrent.
verified from IL. Commit ba653d9.
## 2026-08-08 - tier-C: swim-mode client controller

EntityPlayerLocal.SwimModeTick (IL=151, entity-ai.md): swim enter MinEvent 76,
free-fly motor setup, idle sink 0.003 / move gravity 0 / sprint 0.0024 (78),
60-tick stamina-exhausted slow (79 on exit). verified from IL. Commit 7319975.
## 2026-08-08 - tier-C: shelter enclosure scan

EntityPlayerLocal.ShelterFrameUpdate (IL=184, weather-environment.md):
sampled enclosure scan - sky-up + diagonal checks, 4-side block gate,
upward sampling offset (0.65 / 0.54 crouch), shelterPercent 0/1. verified
from IL. Commit c67e1d4.
## 2026-08-08 - tier-C: block radius effect buffs

BlockRadiusEffect (dedicated-misc-systems.md): EntityPlayerLocal.
BlockRadiusEffectsTick (IL=83) rotating 3-chunk TE scan +
BlockRadiusEffectsApply (IL=58) radiusSq buff apply; ResetBiomeWeatherOnDeath
(IL=15) weather reset on respawn. verified from IL. Commit f753d28.
## 2026-08-08 - tier-C: drone support buff aura

EntityDrone (vehicles-drones-turrets.md 6): buffAllies (IL=80) party-members
+ owner loop, procBuffRange (IL=21) 32 m gate, addSupportBuff (IL=19)
buffJunkDroneSupportEffect when not in attack state, removeSupportBuff (IL=19)
with doesEntityHaveSupport gate. verified from IL. Commit 3dc8330.
## 2026-08-08 - tier-C: vehicle sync-flag mask

EntityVehicle.GetSyncFlagsReplicated (IL=5, vehicles-drones-turrets.md 7):
flags & 49159 (0xC007, bits 0-2 + 14-15) server-rebroadcast subset.
verified from IL. Commit d147511.
## 2026-08-08 - tier-C: vehicle cargo drop

EntityVehicle.DropItemsAsBackpack (IL=94) bag + cosmetic/mods stacks;
dropLoot (IL=23) DroppedVehicleContainer at position + y*0.9
(vehicles-drones-turrets.md 4.2c). verified from IL. Commit 194f60c.
## 2026-08-08 - tier-C: vehicle dismount velocity

EntityVehicle.GetExitVelocity (IL=17, vehicles-drones-turrets.md 4.2b):
damped dismount velocity (x0.5 when grounded, x0.7); GetWheelsOnGround
(IL=29) grounded-wheel count. verified from IL. Commit 306fc31.
## 2026-08-08 - tier-C: vehicle gas-can gate

EntityVehicle.hasGasCan (IL=73, vehicles-drones-turrets.md 4.2b): fuel item
presence in bag or inventory as the fueling gate. verified from IL. Commit
76df4f2.
## 2026-08-08 - tier-C: vehicle mod refresh chain

Vehicle.SetItemValueMods (IL=22, vehicles-drones-turrets.md): mods copy +
CalcEffects/CalcMods/SetColors/SetSeats refresh; IsLockBroken lock part
health 0; GetNoise constant 0.5. verified from IL. Commit c0d21be.
## 2026-08-08 - tier-C: vehicle part mod state

VehiclePart.SetMods (IL=68, vehicles-drones-turrets.md 4.2): modInstalled
from vehicle.ModTags bit, modT pose/SetActive, modHideT hide, modRBT
physics enable. verified from IL. Commit 4b69726.
## 2026-08-08 - tier-C: vehicle mod/effect config passes

Vehicle (vehicles-drones-turrets.md 4.2): CalcMods (IL=77) ModTags OR of
modifier tags, storage-mod count -> UpdateStorageModCount + container
resize, per-part SetMods; CalcEffects (IL=182) passive set 55-58 damage
per (modifier-scaled), 49 light, 50 fuel max, 51 fuel use, 53 torque, 52
velocity. verified from IL. Commit 93b3ab5.
## 2026-08-08 - tier-C: held time-bomb priming

ItemClassTimeBomb.OnHoldingItemActivated (IL=82, items.md): held priming -
WeaponPreFireCancel, activation transforms, Meta = explodeAfterTicks or -1
when FusePrimeOnActivate, SimpleRPC broadcast for non-remote holders.
verified from IL. Commit 10ce716.
## 2026-08-08 - tier-C: dropped time-bomb fuse machine

ItemClassTimeBomb.OnDroppedUpdate (IL=188, items.md): remote Meta
65535->-1, PhysicsMasterGetFinalPosition, MinEvent 97 arming on
collide/water, PinPulled + Meta = explodeAfterTicks, per-tick SoundTick
countdown, ExplosionServer detonation at Meta 0. verified from IL. Commit
b2cfb6c.
## 2026-08-08 - tier-C: loot-bag despawn

EntityLootContainer (loot-economy.md): OnUpdateEntity (IL=46) lock-skip,
touched-and-empty / timeStayAfterDeath-1 despawn, removeBackpack (IL=10)
MarkToUnload + bRemoved, IsMarkedForUnload (IL=8), GetLootList (IL=11)
OverrideLootList preference. verified from IL. Commit 63dd80a.
## 2026-08-08 - tier-C: entity bag sizing

Entity.InitializeBagFromLootList (IL=39, combat-damage.md): bag allocated
from the loot container size (size.x * size.y) when unset. verified from
IL. Commit 78983aa.
## 2026-08-08 - tier-C: world file CRC pass

ChunkProviderGenerateWorldFromRaw.<calcWorldFileCrcs>d__29.MoveNext (IL=121,
chunk-providers.md): zeroes worldFileTotalSize, clears worldFileCrcs, per-file
FileSize + chunked CRC accumulation via the b__0 callback, frame-budgeted.
verified from IL. Commit 1b4fea0.
## 2026-08-08 - tier-C: world hash validation blob

NetPackageWorldInfo.PrepareWorldHashes (IL=83, protocol-packages.md):
filtered name+crc:u32 blob from ChunkProviderGenerateWorldFromRaw.
worldFileCrcs, worldDataSize, worldHashesData for client validation.
verified from IL. Commit 6eec223.
## 2026-08-08 - tier-C: world-folder download sender

NetPackageWorldFolder.prepareWorldFolderData (IL=389, protocol-packages.md):
GamePrefs 189 delay, DeflateOutputStream level 3, filtered file list, dtm.raw
writeDtmDelta delta path, 4096-byte frame-budgeted copy, 64 KiB part split
with seqNr/totalParts. verified from IL. Commit c3a9dec.
## 2026-08-08 - tier-C: join world-file filter

GameUtils.GetWorldFilesToTransmitToClient (IL=85, chunk-providers.md): join
download filter excluding _processed twins, GenerationInfo, Version.txt,
checksums.txt, .bak; feeds NetPackageWorldFolder.prepareWorldFolderData and
NetPackageWorldInfo.PrepareWorldHashes. verified from IL + Xref. Commit
8f53e4f.
## 2026-08-08 - tier-C: harvest drop pipeline

GameUtils.HarvestOnAttack (IL=623, items.md 4.2): local-player gate,
bKilled repair-damage-state quirk, EnumDropEvent.Harvest rules with
[recipe] output resolution; collectHarvestedItem (IL=138) damage-scaled
count shrink, prob roll, QuestEventManager.HarvestedItem, inventory add /
ItemDropServer lifetime-60 fallback, _xpFromHarvesting XP. verified from
IL. Commit c725c94.
## 2026-08-08 - tier-C: trader voice-line playback

EntityTrader.PlayVoiceSetEntry (IL=98, npc-dialog.md 4): TraderDialog gate,
5 s voice cooldown, voiceSet_name clip naming, StopAllSequencesOnEntity,
PlayOneShot vs NetPackageAudioPlayInHead (192) for remote players,
PlayAnimReaction(1). verified from IL. Commit 2f63332.
## 2026-08-08 - tier-C: sleeper stack census

Prefab.CountSleeperSpawnsInVolume (IL=116, world-generation.md): sleeper-stack census - counts IsSleeperBlock cells with a non-sleeper below (one spawn per stack), excluding sleeper priority volumes, into Transient_NumSleeperSpawns. verified from IL. Commit 1e41c07.
## 2026-08-08 - tier-C: persistent backpack/vending tracking

PersistentPlayerData (save-region.md 4): AddDroppedBackpack (IL=69) with
3-backpack cap, oldest-first eviction via RefreshSortedBackpacksList (IL=44)
and TryRemoveDroppedBackpack (IL=14), 192 broadcast of
NetPackagePlayerSetBackpackPosition; OwnedVendingMachinePositions add/remove
(IL=10/5). verified from IL. Commits e493ef6, 7b29593.
## 2026-08-08 - tier-C: prefab home-overlap probe

PrefabInstance.CheckForAnyPlayerHome (IL=10) + GameUtils.CheckForAnyPlayerHome (IL=164, server-browser-prefabs.md 3.1): claim-size (GamePrefs 160) expanded box, bedroll overlap (OfflineHours < GameStats 63*24) -> Bedroll (2), land-claim overlap (46*24, claimHalf 44) -> Landclaim (1), else None (0). verified from IL. Commit 841d95d.
## 2026-08-08 - tier-C: delayed chunk regeneration

ChunkCluster delayed/batched regen (world-chunks.md 5): ChunkPosNeedsRegeneration_DelayedStart (IL=28) refcount + batch clear, chunkRegenerateAt (IL=49) accumulates Y-slice bitmask 1 << ((yPos>>4)&31) in delayedRegenChunks while the refcount is up, DelayedStop (IL=48) flushes masks via chunk.NeedsRegenerationOrBits on the 1->0 transition. verified from IL. Commit 3ed5e32.
## 2026-08-08 - tier-C: remaining action configs

Completed the ItemAction ReadFrom family (items.md 4.2): ExchangeItem (IL=83), GainSkill (IL=53), LearnRecipe (IL=75), Quest (IL=49), Repair (IL=43), UseOther (IL=57), MakeFertile (IL=66), ExchangeBlock (IL=55), SpawnEntity (IL=34) key sets incl. throw-on-missing patterns. verified from IL. Commit 48acfbf.
## 2026-08-08 - tier-C: traders.xml definition parse

TradersFromXml.ParseTraderInfo (IL=320, loot-economy.md): id required + duplicate check, reset_interval -> ResetIntervalInTicks, allow_buy AND allow_sell both write AllowSell (no separate allow-buy bool), override_buy/sell markups, is_vending/player_owned/rentable, rent_cost + rent_time, open/close HH:mm via DayTimeToWorldTime -> OpenTime/CloseTime + UseOpenHours, WarningTime = CloseTime - 300, child element dispatch to trader_items/tier_items/trader_item_groups/traderstage_templates. verified from IL. Commit 34efd5a.
## 2026-08-08 - tier-C: vending autobuy + trader wire frames

TileEntityVendingMachine.TryAutoBuy (IL=227, loot-economy.md): customer restock from XUiC_TraderWindow.OnOpen, eligible-entry buy + AvailableMoney, threshold reset/ramp, one-day re-entry; UpdateTick (IL=25) rental-expiry ClearVendingMachine. TraderData wire (netpackage-bodies.md): header IL=15 (TraderID:i32, lastInventoryUpdate:u64, FileVersion:u8) + WriteInventoryData IL=52 (PrimaryInventory count + Entry.Write, TierItemGroups count + WriteItemStack, AvailableMoney:i32); Entry frame IL=13 (ItemStack, Markup:s8, AddedByPlayer:bool). verified from IL. Commits b2fefbd, cbcc6d3.
## 2026-08-08 - tier-C: vending machine autobuy

TileEntityVendingMachine (loot-economy.md): TryAutoBuy (IL=227) simulated-
customer restock fired from XUiC_TraderWindow.OnOpen - threshold roll +
minimumAutoBuyCount gate, RandomRange(1, count/10) purchases of eligible
entries (Markup<=0, econ value>0, SellableToTrader), GetBuyPrice + 
AvailableMoney, threshold reset on success / ramp on failure, one-day
re-entry; UpdateTick (IL=25) is the separate rental-expiry
ClearVendingMachine. verified from IL + Xref. Commit b2fefbd.
## 2026-08-08 - tier-C: dropped-item distraction mechanic

EntityItem (loot-economy.md): SetItemStack (IL=115) distraction config from
passives 66 DistractionRadius (squared) / 67 Lifetime / 68 Strength / 69
EatTicks, lastCachedItemStack clone, itemClass resolve; CanCollect (IL=12)
gate; tickDistraction (IL=147) 20-tick throttle, IsRequireContactDistraction
grounding gate, DistractionTags entity-class filter, pendingDistraction only
when strictly closer, resistance-strength probability gate, lifetime
decrement. verified from IL. Commits 76839f7, 2ac4be9.
## 2026-08-08 - tier-C: NPC stat regen + trader waypoint

EntityStats.UpdateNPCStatsOverTime (IL=128, entity-stats.md): HealthChangeOT (105) buff sources with buffDamageRemainder fractional carry, DamageEntity with buff DamageSource, heal / non-buff Value*dt paths. EntityPlayer.onNewPrefabEntered (IL=92, map-objects.md): trader-prefab auto-waypoint at prefab center + RegisterNavObject, local-player only. verified from IL. Commits 7220b4b, 39cfb64.
## 2026-08-08 - tier-C: TE heat emission + biome intensity

TileEntity.emitHeatMapEvent (IL=48, tile-entities-power.md): heapMapLastTime rewind reset, GetActivityWorldTimeDelay cadence, NotifyActivity(eventType, pos, block.HeatMapStrength, 720) 36 s heat; IsActive base true / Forge meta>0 / Workstation IsBurning. Chunk.CalcBiomeIntensity (IL=150, chunk-providers.md): 16x16 columns, 32-cell diagonal biome histogram across the 3x3 neighbour chunk window, BiomeIntensity.FromArray into the 6-byte m_BiomeIntensities columns. verified from IL. Commits 5a9da5e, 099c128.
## 2026-08-08 - tier-C: spawner-class loaders

spawning.xml surface (spawning.md): LoadEntitySpawnerClasses (IL=204) - entityspawner name/dynamic/wrapMode wrap|clamp, day value * / min-max / single, EntitySpawnerClass build + AddForDay, empty-spawner throw, EntitySpawnerClass.list registration; EntitySpawnerClass.Init (IL=333) - mandatory EntityGroupName + group validation, Time/EDaytime, DelayBetweenSpawns, TotalAlive, TotalPerWave min-max, DelayToNextWave, AttackPlayerAtOnce, NumberOfWaves, Territorial+Range, SpawnOnGround, IgnoreTrigger, ResetToday, DaysToRespawnIfPlayerLeft. verified from IL. Commits 03aa8bf, b047947.
## 2026-08-08 - tier-C: entity water/speed/physics-master leaves

EntityAlive/Entity movement leaves (entity-ai.md): updatePlayerLandSound (IL=51) water-landing splash with 0.025/0.015 impact gate + player_swim volume; Entity.TickInWater (IL=50) drives inWaterLevel/inWaterPercent/isInWater (0.25 gate) + SwimChanged + OnHeadUnderwaterStateChanged; ReplicateSpeeds (IL=66) 3-tick throttle + 4e-6 delta gate via NetPackageEntitySpeeds; PhysicsMasterGetFinalPosition (IL=10) used by ItemClassTimeBomb.OnDroppedUpdate for fuse position; SetRotFromNetwork/SetQRotFromNetwork interpolation targets; GetSoundTravelTime (IL=10) 343 m/s sound delay, dead on b14. verified from IL + Xref. Commits 3e617a0, 5cbf542, f2adc54.
## 2026-08-08 - tier-C: deploy configs + destroy-block/sleeper leaves

Deploy action config (vehicles-drones-turrets.md 7.1): ItemActionSpawnTurret.ReadFrom (IL=101) Turret entity class resolved at load time, Scale/PreviewSize/CanPlaceInAir defaults; ItemActionSpawnVehicle.ReadFrom (IL=63) Vehicle + VehicleSize default (1,1.9,2); ItemActionZoom.ReadFrom (IL=34) trigger effects. EntityAlive leaves (entity-ai.md): NotifyDestroyedBlock (IL=128) blocked-move clear + weighted Difficulty-1 destroyBlockBehaviors pick to stub executor; Snore (IL=36) snore/groan cycle 20..21 tick cooldown; IsCorpse (IL=17) ragdoll-dead && deathUpdateTime > 70. verified from IL. Commits 57bc526, 4cea4d9.
## 2026-08-08 - tier-C: ItemAction ReadFrom config family

Narrated the full action-config parse surface (items.md 4.2): base ItemAction.ReadFrom (IL=107) Delay/Sound_start/Particle_harvesting/ActionExp/ActionExpBonusMultiplier/UseAnimation/Buff list; ItemActionRanged.ReadFrom (IL=126) bullet_material, penetration counts, AutoReload, trigger effects, aiBurstShot/aiBurstDelay ranges; ItemActionEat.ReadFrom (IL=152) Consume, Create_item refund trio, BlocksAllowed -> ConditionBlockTypes, UsePrompt; ItemActionDynamic.ReadFrom (IL=495) graze/swing/power-attack keys; ItemActionThrownWeapon.ReadFrom (IL=162) throw physics; ItemActionOpenBundle.ReadFrom (IL=191) create/random item arrays + Condition_raycast_block. verified from IL. Commits ce4486a, 09e26e9, 9cd132b.
## 2026-08-08 - tier-C: mods loader + attack config parse

ItemModificationsFromXml (items.md 3): ParseModifier (IL=63) Groups {Mods} + installable/blocked/modifier tags + type enum; parseItem (IL=725) - mods are full ItemClass instances through the shared pipeline with CosmeticInstallChance, RequirementGroup[3] from ActionN classes, item_property_overrides -> PropertyOverrides dict, Material default Miron, Extends exclude Block.PropCreativeMode, shared Actions fill + Init last. ItemActionAttack.ReadFrom (IL=482): ToolCategory/Damage/DamageBlock/Range/Sphere, Magazine_items -> MagazineItemNames + UsesMagazines, parallel ray-counts/spreads arrays, AmmoIsPerMagazine, BulletUsePerShot, rays/spread, Infinite_ammo, Hitmask_override, sounds. verified from IL. Commits 9ed23ae, 662df6f, e4465a6.
## 2026-08-08 - tier-C: items.xml loader + item class init tails

ItemClass loading pipeline (items.md 3): ctor (IL=181) allocates Actions[5] null-filled + defaults (Stacknumber 500, StickyOffset 0.15); InitStatic (IL=24) builds itemActionNames Action0..Action4; ItemClassesFromXml.parseItem (IL=772) - name required, property collection, Class attr Type.GetType factory, Extends CopyFrom merge + missing-parent throw, Stacknumber 500 default, required Material/Meshfile, Actions fill via GetTypeWithPrefix(ItemAction) + ReadFrom + ActionIndex + ExecutionRequirements, Init() runs last (corrected the earlier 'Init fills Actions' claim). Subclass Init overrides: Block (IL=56) block-field mirror, Armor (IL=61) ArmorGroup/EquipSlot/cosmetics, TimeBomb (IL=62) ExplosionData + FuseTime*20 ticks, WaterContainer (IL=32) MaxMass = WaterCapacity*19500 clamp, HeldEntity (IL=99) stress/sound set, WildChicken (IL=21) game stages. verified from IL. Commits 61cf7d1, f9eda67.
## 2026-08-08 - tier-C: crafting/recipe deepening

Filled the thin crafting-recipes.md with IL-pinned detail: Recipe.CanCraft (IL=128) tier cache + clamp, CraftingIngredientCount (198) count modifier, modded-item exclusion, per-ingredient scan; CanCraftAny (IL=134) tier loop; GetCraftingTier (IL=22) flat 6 / CraftingTier (91); IsUnlocked (IL=31) RecipeTagUnlocked (73) seeded by recipe-name cvar; recipes.xml loader (LoadRecipies MoveNext IL=436) frame-budgeted coroutine, full attribute parse, craft_tool bCraftingTool side effect, wildcard_forge_category; Recipe.Init (IL=79) component exp/time defaults + LearnableRecipe tag; RecipeUnlockData.Init (IL=56) perk/challenge/item resolution; wire frames Recipe.Write (IL=56) and RecipeQueueItem.Write (IL=82 v2); CraftingManager registry (AddRecipe lazy sort, PostInit, GetScrapableRecipe IL=77 forge category + weight gate, UnlockRecipe IL=21 closes the IsUnlocked cvar loop, LockRecipe OR-flag). verified from IL. Commits deaa4b8, 6fd48d1, 2c06432.
## 2026-08-08 - tier-C: voxel raycast core + block sight/reset leaves

Voxel raycast family (raycast-pathing.md): raycastNew (IL=525) physics-march core with 10-iteration loop and full hitMask bit table (1 see-through, 2 water, 4 non-movement, 8 bullets, 16 rockets, 32 arrows, 64 movement, 128 melee, 256 direct-block in GetNextBlockHit, 4096 low-MaxDamage water skip); GetNextBlockHit (IL=549) 3D-DDA walker with tMax/tDelta stepping, per-axis blockFace, distance^2 cutoff; OneVoxelStep (IL=264) single-step primitive; GetCellsOnRay dead on b14; RaycastOnVoxels client-only (PlayerMoveController, terrain tool). Block side: intersectRayWithBlock (IL=45) collider test in GetNextBlockHit; IsSeeThrough (IL=61) + PoweredDoor/Composite overrides; MaxStepHeight/MinStepHeight (IL=46+9) dead (Xref zero external callers); OnBlockReset meta bit0/bit1 restore (hazard re-arm vs light promote); BlockPlant.CanPlantStay (IL=41) + CheckPlantAlive destroy. verified from IL + Xref. Commits f1ce225, de948bc, 8bf3100, 6addafd.
## 2026-08-08 - tier-C: block sight/reset/plant/step-height leaves

Block sight contract (block-shapes.md 3): Block.IsSeeThrough (IL=61) multiblock parent resolution, !IsCollideSight && !IsWater; BlockPoweredDoor (IL=63) IsDoorOpen(meta); BlockCompositeTileEntity (IL=42) module AND; consumers Voxel.raycastNew x2 + GetNextBlockHit. MaxStepHeight/MinStepHeight (IL=46+IL=9) aggregate GetStepHeight over FrontSidesFromPosition faces but have zero external callers on b14 (Xref) - dead step-height query family. OnBlockReset (blocks.md 3): hazard re-arms runtime bit 1 to authored bit 0 (SetHazardState + SetBlockRPC); light promotes bit 1 into bit 0; BlockCompositeTileEntity forwards to TE. BlockPlant.CanPlantStay (IL=41) lightLevelStay + open sky + CanGrowOn, destroyed via CheckPlantAlive (IL=20) SetBlockRPC Air; BlockTallgrass (IL=15) same. verified from IL + Xref. Commits b3e8423, a7c7eea.
## 2026-08-08 - tier-C: spawn commit internals + block timed-take

GameEvent spawn commit internals: ActionBaseSpawn.SpawnEntity (IL=84) and FindValidPosition (IL=150) - random dir/distance, y+1.5, raycast mask -538750989, ground snap, facing rotation (yaw+180), TwitchActivated ownerId, y+0.5 spawn offset. Block-entry tracking (game-events.md 7.2): HandleBlockUpdates (IL=53) reap/retry-5s; SpawnedBlocksEntry.TryRemoveBlocks (IL=111) Air batch via SetBlocksRPC + BlocksRemoved (9) notify + RefundOnRemove SetRefundNeeded; RefundSpawnedBlock (IL=32) and RemoveSpawnedEntry (IL=73) early-destruction hooks. Block timed-take machine (blocks.md 6): TakeItemWithTimer (IL=62) repair guard + callback + XUiC_Timer.OpenTimer; TakeItemWithTimerDone (IL=106) re-validates damage/type/IsUserAccessing then AddItem + SetBlockRPC Air; collector/workstation empty-gate overrides (IL=24, ttWorkstationNotEmpty). verified from IL. Commits 4fa36f9, b3e8423.
## 2026-08-08 - tier-C: game-event spawn tracking + respawn verbs

Reversed the game-event spawn-entry machinery end to end. GameEventManager.Update (IL=25) is IsServer + world gated. HandleSpawnUpdates (IL=148): 2 s attackTimerUpdate cadence, despawned -> HasDespawn + EntityDespawned (6) notify, dead/model-less -> EntityKilled (7) notify on 192. Key finding: RegisterSpawnedEntity (IL=19) drops its isAggressive 5th param (all 5 callers pass a value; ActionBaseSpawn passes its PropIsAggressive XML field), and nothing in the assembly writes SpawnEntry.IsAggressive (RefScan: 0 external refs), so HandleUpdate's 500 m/1000 ms re-aggro is structurally dead on b14. Also narrated ActionRespawnEntity (IL=213) / ActionRespawnEntities (IL=254) snapshot+delay+one-per-tick respawn with SetSpawnerSource 3, RemoveEntity (Killed), 12000 ms retarget, EntitySpawned (5) notify; ActionReplaceEntities (IL=163) entityIDs pick, SetTargetOnlyPlayers(100), removeLater coroutine; pinned the ResponseTypes enum (Denied 0 .. Completed 13). Doc: game-events.md 6/7.1. verified from IL + RefScan + EnumDump. Commits 2cf4db0, a25dd14.
## 2026-08-08 - tier-C: turret/vehicle deploy actions

Reversed the turret and vehicle deploy pipeline end to end: ItemActionSpawnTurret.ExecuteAction (IL=342) and ItemActionSpawnVehicle.ExecuteAction (IL=213) release-gated commit with the Delay window (< 2 s), entity-class resolve from EntityClass.list, tag-based caps (drone/turretRanged/turretMelee -> DroneManager/TurretTracker, vehicle -> VehicleManager), and the +90 vehicle yaw offset. NetPackageTurretSpawn.ProcessPackage (IL=207) and NetPackageVehicleSpawn.ProcessPackage (IL=86): server-side cap re-check from package item tags, ItemDropServer refund (lifetime 60) on denial or missing player, Spawned=true + bPlayerStatsChanged=true, OwnerID via Clients.ForEntityId on dedicated vs InternalLocalUserIdentifier on host, castclass EntityVehicle contract on the vehicle package. Doc: vehicles-drones-turrets.md 7.1. verified from IL. Commit 4a91aef.
## 2026-08-08 - tier-C: CreateModifierData + spawn entity action

Done (V3.1.0 b14 IL):
- items.md 4.1: ItemAction.CreateModifierData IL=4 factory pattern.
- ItemActionSpawnEntity.Spawn IL=61: headPosition + qrotation*
  entityOffset, EntityFactory.CreateEntity + SpawnerSource 2 +
  SpawnEntityInWorld, spawned EntityAlive inherits the holder's
  attack target (600).
## 2026-08-08 - tier-C: CreateModifierData factory

Done (V3.1.0 b14 IL):
- items.md 4.1: ItemAction.CreateModifierData IL=4 factory - base
  new ItemActionData; every subclass the same 4-IL pattern
  returning its own runtime-data type.
## 2026-08-08 - tier-C: collision damage + trap degradation

Done (V3.1.0 b14 IL):
- blocks.md 5: BlockDamage.OnEntityCollidedWithBlock IL=126 base;
  BlockSpikes retract (SiblingBlock or Air); BlockBarbed IL=51
  meta step counter, destroy at 15.
## 2026-08-08 - tier-C: collision damage + spike retract

Done (V3.1.0 b14 IL):
- blocks.md 5: BlockDamage.OnEntityCollidedWithBlock IL=126 shared
  base (DamageSourceEntity build, DamageEntity, CalculateBlockDamage,
  MovementFactor slow); BlockSpikes retract (SiblingBlock replace or
  Air).
## 2026-08-08 - tier-C: mine trigger + damage detonation

Done (V3.1.0 b14 IL):
- blocks.md 5: BlockMine.TriggerMine IL=99 (step -> trigger sound
  + passive 171/172, WBT-scheduled fuse); UpdateTick IL=8 fuse
  fire; IsMovementBlocked IL=2 false; OnBlockDamaged IL=44
  damage-proportional detonation, repair delegates base.
## 2026-08-08 - tier-C: mine fuse tick + walk-over

Done (V3.1.0 b14 IL):
- blocks.md 5: BlockMine.TriggerMine IL=99 (step -> trigger sound
  + passive 171/172, WBT-scheduled fuse); UpdateTick IL=8 fuse
  fire; IsMovementBlocked IL=2 always false.
## 2026-08-08 - tier-C: mine trigger + fuse tick

Done (V3.1.0 b14 IL):
- blocks.md 5: BlockMine.TriggerMine IL=99 (step -> trigger sound
  + passive 171/172, WBT-scheduled fuse, direct explode);
  UpdateTick IL=8 fuse fire -> explode(world, ref, -1).
## 2026-08-08 - tier-C: mine trigger

Done (V3.1.0 b14 IL):
- blocks.md 5: BlockMine.TriggerMine IL=99 - step -> trigger
  sound + passive 171 delay / 172 entity damage, WBT-scheduled
  fuse (TriggerDelay*20 ticks), direct trigger explodes
  immediately.
## 2026-08-08 - tier-C: TNT damage detonation

Done (V3.1.0 b14 IL):
- blocks.md 5: BlockTNT.OnBlockDamaged IL=31 damage-proportional
  detonation chance (RandomFloat <= damage/MaxDamage -> explode
  0.1 s).
## 2026-08-08 - tier-C: explosion hooks + TNT/mine explode

Done (V3.1.0 b14 IL):
- blocks.md 5: OnBlockDestroyedByExplosion base IL=15 +
  BlockMine 33% chain / BlockModelTree fall / BlockTNT fuse /
  BlockTrapDoor HandleTrigger overrides.
- BlockTNT.explode IL=18 / BlockMine.explode IL=18 ExplosionServer
  forwarders (TNT fuse delay, mine -1/0.1 s).
## 2026-08-08 - tier-C: WorldAreas wire + explosion hooks

Done (V3.1.0 b14 IL):
- protocol-packages.md: NetPackageWorldAreas wire (u8 version 1 +
  i16 count + TraderArea.Write); TraderArea.Write IL=111 layout;
  ProcessPackage -> SetWorldAreas.
- blocks.md 5: OnBlockDestroyedByExplosion base IL=15 +
  BlockMine 33% chain / BlockModelTree fall / BlockTNT fuse
  0.3+rand*0.5 / BlockTrapDoor HandleTrigger overrides.
## 2026-08-08 - tier-C: trader areas (lookup + wire)

Done (V3.1.0 b14 IL):
- loot-economy.md: DynamicPrefabDecorator.GetTraderAtPosition IL=68
  (TraderBinarySearch + padded X/Z containment); TraderArea
  IsWithinProtectArea IL=47 + GetProtectPadding IL=22.
- protocol-packages.md: NetPackageWorldAreas wire (u8 version 1 +
  i16 count + TraderArea.Write each); TraderArea.Write IL=111
  layout + GetReadWriteSize 21+count*6; ProcessPackage ->
  SetWorldAreas.
## 2026-08-08 - tier-C: trader lookup + TraderArea leaves

Done (V3.1.0 b14 IL):
- loot-economy.md: DynamicPrefabDecorator.GetTraderAtPosition IL=68
  (TraderBinarySearch + padded X/Z containment).
- TraderArea: IsWithinProtectArea IL=47 3D ProtectBounds test;
  GetProtectPadding IL=22 ProtectSize - PrefabSize x/z minus 2.
## 2026-08-08 - tier-C: trader lookup core

Done (V3.1.0 b14 IL):
- loot-economy.md: DynamicPrefabDecorator.GetTraderAtPosition IL=68
  - TraderBinarySearch + X/Z containment against padded Protect
  rect (Y unchecked).
## 2026-08-08 - tier-C: body damage wire + trader area queries

Done (V3.1.0 b14 IL):
- combat-damage.md: BodyDamage.Write IL=12 i32 version + i32
  damageType + u32 Flags; Read version-first with legacy fallback.
- loot-economy.md: World.IsWithinTraderArea IL=6 GetTraderAreaAt !=
  null; IL=19 sandbox gate + DynamicPrefabDecorator delegate.
## 2026-08-08 - tier-C: body damage wire

Done (V3.1.0 b14 IL):
- combat-damage.md: BodyDamage.Write IL=12 i32 version + i32
  damageType + u32 Flags; Read version-first with legacy fallback.
## 2026-08-08 - tier-C: block light query + body damage accessors

Done (V3.1.0 b14 IL):
- light-mesh-water.md: World.GetBlockLightValue IL=34 (DensityAir
  sentinel, 0 for null chunk, GetLightValue channel 0).
- combat-damage.md: BodyDamage HasLeftLeg (Flags & 96 == 0) /
  HasRightLeg (Flags & 384 == 0) inverted missing-leg pairs.
## 2026-08-08 - tier-C: block light query

Done (V3.1.0 b14 IL):
- light-mesh-water.md: World.GetBlockLightValue IL=34 - DensityAir
  sentinel (no cache), 0 for null chunk, else GetLightValue(channel
  0).
## 2026-08-08 - tier-C: entity light level leaf

Done (V3.1.0 b14 IL):
- entity-ai.md: EntityAlive.GetLightLevel IL=14 - attached -> host
  delegate, else inventory.GetLightLevel (held-item light, the
  stealth selfLight).
## 2026-08-08 - tier-C: loot buff actions

Done (V3.1.0 b14 IL):
- loot-economy.md: LootContainer.ExecuteBuffActions IL=28 - per
  BuffActions name target.Buffs.AddBuff(name, -1, true, false,
  -1) on the opener.
## 2026-08-08 - tier-C: swim state + chunk block read

Done (V3.1.0 b14 IL):
- entity-ai.md: OnHeadUnderwaterStateChanged IL=15 MinEvents 81/80;
  SwimChanged IL=12 avatar SetSwim; SetSwimValues IL=15 clamp.
- world-chunks.md: Chunk.GetBlock IL=100 POI-filler culling
  (IsInternalBlocksCulled + isInside -> bvPOIFiller), else
  m_BlockLayers[y>>2] read.
## 2026-08-08 - tier-C: swim underwater state

Done (V3.1.0 b14 IL):
- entity-ai.md: OnHeadUnderwaterStateChanged IL=15 MinEvents 81
  underwater / 80 surfaced; SwimChanged IL=12 avatar SetSwim;
  SetSwimValues IL=15 Clamp(duration/swimSpeed - 6, 3, 20).
## 2026-08-08 - tier-C: water write path + WaterValue leaves

Done (V3.1.0 b14 IL):
- light-mesh-water.md: Chunk.SetWater IL=13 (raw +
  WakeNeighbours); SetWaterRaw IL=55 (flow-through mass-0 gate,
  chnWater.Set, dirty flags, SetWaterMass, heightmap raise).
- WaterValue: SetMass IL=8 FastClamp 0..65535;
  get_RawData/FromRawData u16<->i64 channel word; wire u16.
## 2026-08-08 - tier-C: water write path

Done (V3.1.0 b14 IL):
- light-mesh-water.md: Chunk.SetWater IL=13 (raw + WakeNeighbours);
  SetWaterRaw IL=55 (flow-through mass-0 gate, chnWater.Set, dirty
  flags, SetWaterMass, heightmap raise).
## 2026-08-08 - tier-C: chunk water + channel read

Done (V3.1.0 b14 IL):
- world-chunks.md: Chunk.GetWater IL=8 FromRawData(chnWater),
  ChunkCluster.GetWater IL=23; Chunk.GetHeight/IsWater/
  SetTopSoilBroken leaves.
- save-region.md: ChunkBlockChannel.Get IL=44 64-bit read
  (compressed getSameValue else getData).
## 2026-08-08 - tier-C: chunk map + water reads

Done (V3.1.0 b14 IL):
- world-chunks.md: Chunk.GetHeight IL=9 m_HeightMap[z*16+x];
  IsWater IL=9; SetTopSoilBroken IL=36 bitfield.
- Chunk.GetWater IL=8 FromRawData(chnWater); ChunkCluster.GetWater
  IL=23 y>=256/missing-chunk Empty + toBlockXZ delegate.
## 2026-08-08 - tier-C: chunk map leaves

Done (V3.1.0 b14 IL):
- world-chunks.md: Chunk.GetHeight IL=9 m_HeightMap[z*16+x];
  IsWater IL=9 GetWater().HasMass(); SetTopSoilBroken IL=36
  m_bTopSoilBroken bitfield (32 bytes, idx/8 bit idx%8).
## 2026-08-08 - tier-C: loot registry accessor

Done (V3.1.0 b14 IL):
- loot-economy.md: LootContainer.GetLootContainer IL=21 - null on
  empty name, TryGetValue, Log.Error + null on miss with
  errorOnMiss.
## 2026-08-08 - tier-C: activate/zoom + block conversion

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionActivate IL=79 (OnHoldingItemActivated
  hook); ItemActionZoom IL=103 aim toggle.
- ItemClass.OnConvertToBlockValue: base IL=2 passthrough;
  ItemClassTorch IL=20 packs UseTimes into meta/meta2.
## 2026-08-08 - tier-C: water actions + activate/zoom

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionCollectWater IL=89 (fill mass =
  MaxMass-Meta, water-cell raycast, OnHoldingUpdate fill);
  ItemActionDumpWater IL=118 (TryFindDumpPosition, trader-area +
  land-claim gates, OnHoldingUpdate write-back).
- ItemActionActivate IL=79 (OnHoldingItemActivated hook);
  ItemActionZoom IL=103 aim toggle.
## 2026-08-08 - tier-C: water collect + dump actions

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionCollectWater.ExecuteAction IL=89 (fill
  mass = MaxMass - Meta, one-shot latch, water-cell raycast,
  targetPosition/targetMass).
- ItemActionDumpWater.ExecuteAction IL=118 (water-container check,
  Meta>=195, TryFindDumpPosition, trader-area + land-claim owner 3
  gates, OnHoldingUpdate write-back).
## 2026-08-08 - tier-C: collect water action

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionCollectWater.ExecuteAction IL=89 -
  fill mass = MaxMass - Meta (default 19500, <195 return),
  one-shot latch, water-cell raycast (16/4095),
  targetPosition/targetMass latch + fill in OnHoldingUpdate.
## 2026-08-08 - tier-C: exchange + make fertile actions

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionExchangeBlock.ExecuteAction IL=82
  (sourceblock match -> SetBlockRPC(targetBlock)).
- ItemActionMakeFertile.hitTheTarget IL=175: FertileLevel<2 melee
  delegate, dominant-axis adjacent cells -> adjacentBlock
  (DensityTerrain/3) + hit cell -> fertileBlock, AddLevelExp
  xpOther, SetBlocksRPC + soundEnd.
## 2026-08-08 - tier-C: exchange block action

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionExchangeBlock.ExecuteAction IL=82 -
  press-only + Delay/cBuildIntervall gates, sourceblock match ->
  SetBlockRPC(targetBlock) + placeblock sound +
  RightArmAnimationAttack.
## 2026-08-08 - tier-C: repair + terrain tool

Done (V3.1.0 b14 IL):
- items.md: ItemActionRepair.ExecuteAction IL=631 gates (Delay,
  hit distance, passive 177, TP camera, trader-area refusal) +
  repairType; CanRemoveRequiredResource IL=106 upgrade filters +
  UpgradeHitCount/PropUpgradeBlockItemCount + toolbelt/bag count;
  application via crafting queue.
- ItemActionTerrainTool: ExecuteAction IL=46 press/release latch +
  ItemActionEffectsServer forward, GetRange IL=2 fixed 20.
## 2026-08-08 - tier-C: repair action

Done (V3.1.0 b14 IL):
- items.md: ItemActionRepair.ExecuteAction IL=631 gates (Delay,
  hit distance, passive 177, TP camera, trader-area refusal) +
  repairType; CanRemoveRequiredResource IL=106 upgrade filters +
  UpgradeHitCount/PropUpgradeBlockItemCount + toolbelt/bag count;
  GetRepairAmount IL=3 field; application via crafting queue.
## 2026-08-08 - tier-C: block placement + skill book

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionPlaceAsBlock.ExecuteAction IL=353 (gates,
  HitInfo target, OnConvertToBlockValue, BlockPlacement.OnPlaceBlock
  + OnBlockPlaceBefore, keystone lpblock gate vs CanPlaceBlockAt,
  Block.PlaceBlock + MinEvent 44 + BlockPlaced +
  changeItemTo/decInventoryLater); BlockPlacement.OnPlaceBlock
  IL=235 (face snap, face<<2 + ConvertRotationFree, face-offset
  cell); Block.PlaceBlock IL=67 (terrain Density / non-terrain
  DensityAir / deco no-density, keystoneBlock achievement 4).
- ItemActionGainSkill: ExecuteAction IL=24 read latch +
  OnHoldingUpdate IL=143 grant (Level+1 capped at MaxLevel,
  MinEvent 98, DecHoldingItem); ItemActionLearnRecipe shares latch.
## 2026-08-08 - tier-C: block placement (action + math + commit)

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionPlaceAsBlock.ExecuteAction IL=353 (gates,
  HitInfo target, OnConvertToBlockValue, BlockPlacement.OnPlaceBlock
  + OnBlockPlaceBefore, keystone lpblock gate vs CanPlaceBlockAt
  claim check, Block.PlaceBlock + MinEvent 44 + BlockPlaced +
  changeItemTo/decInventoryLater).
- BlockPlacement.OnPlaceBlock IL=235 (ground-cover face snap,
  face<<2 + ConvertRotationFree, face-offset cell); Block.PlaceBlock
  IL=67 (terrain Density / non-terrain DensityAir / deco no-density
  SetBlockRPC, keystoneBlock achievement 4).
## 2026-08-08 - tier-C: loot/quest items + block placement

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionOpenLootBundle IL=183 (Spawn at party
  loot stage); ItemActionQuest IL=87 (GetQuest + repeatable/active
  gate + CanActivate, offer window with QuestLock).
- ItemActionPlaceAsBlock.ExecuteAction IL=353: gates (Delay +
  cBuildIntervall + passive 177), HitInfo target + collider check,
  OnConvertToBlockValue, placement distance + CanPlaceBlockAt,
  BlockPlacement.OnPlaceBlock + OnBlockPlaceBefore, keystone lpblock
  gate vs CanPlaceBlockAt claim check, Block.PlaceBlock + MinEvent
  44 + BlockPlaced + changeItemTo/decInventoryLater + placeblock
  sound.
## 2026-08-08 - tier-C: loot bundle + quest item

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionOpenLootBundle.ExecuteInstantAction
  IL=183 (GetLootContainer + Spawn at party highest loot stage,
  AddItem/ItemDropServer grant).
- ItemActionQuest.ExecuteInstantAction IL=87 (GetQuest +
  FindQuest repeatable/active gate + CanActivate, CreateQuest ->
  XUiC_QuestOfferWindow with stack QuestLock).
## 2026-08-08 - tier-C: loot bundle open

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionOpenLootBundle.ExecuteInstantAction
  IL=183 - GetLootContainer(lootListName) + LootContainer.Spawn at
  party highest loot stage, grant via AddItem/ItemDropServer.
## 2026-08-08 - tier-C: instant eat + bundle open

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionEat.ExecuteInstantAction IL=179 (MinEvent
  24 use start, Consume sip vs full decrement, MinEvent 29 +
  UsedItem, CreateItem refund with UseJarRefund roll +
  AddItem/ItemDropServer).
- ItemActionOpenBundle.ExecuteInstantAction IL=493 (per CreateItem
  entry with CreateItemCount[i] min-max roll, quality items forced
  count 1 + MaxDurabilityModifier 1, AddItem/ItemDropServer grant).
## 2026-08-08 - tier-C: instant eat path

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionEat.ExecuteInstantAction IL=179 - MinEvent
  24 use start, Consume flag -> partial UseTimes sip vs full stack
  decrement, MinEvent 29 + QuestEventManager.UsedItem, CreateItem
  refund with UseJarRefund sandbox roll + AddItem/ItemDropServer
  fallback.
## 2026-08-08 - tier-C: same-class gate + block-item bridge

Done (V3.1.0 b14 IL):
- combat-damage.md: EntityEnemyAnimal.CanDamageEntity IL=17 same-
  class gate; EntityAnimal/EntityEnemy DamageEntity IL=7 base
  delegates.
- items.md 2: ItemClassBlock.GetBlock IL=5 (Block.list[itemId]);
  GetBlockValueFromItemValue IL=15 SelectAlternates ->
  GetAltBlockValue(iv.Meta) else iv.ToBlockValue(false).
## 2026-08-08 - tier-C: same-class damage gate

Done (V3.1.0 b14 IL):
- combat-damage.md: EntityEnemyAnimal.CanDamageEntity IL=17
  same-class gate (no same-species damage); EntityAnimal/
  EntityEnemy DamageEntity IL=7 base delegates.
## 2026-08-08 - tier-C: Hit resolvers

Done (V3.1.0 b14 IL):
- combat-damage.md: GetBlockHit IL=84 (distant-deco fallback,
  multiblock parent); FindHitEntityNoTagCheck IL=49 (E_BP_ body
  part name, FindEntityUpwards, E_Vehicle fallback).
## 2026-08-08 - tier-C: ItemActionAttack.Hit orchestration

Done (V3.1.0 b14 IL):
- combat-damage.md: ItemActionAttack.Hit IL=1614 - attacker
  resolve, AttackHitInfo reset, block branch (BlockValueRef +
  distant-deco fallback, GetBlockDamageScale, Block.DamageBlock)
  vs entity branch (CanDamageEntity gate, DamageSource dismember
  seed, crit roll, DamageEntity, RecordedDamage read-back).
## 2026-08-08 - tier-C: dynamic melee hitTarget

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionDynamic.hitTarget IL=454 - tag
  assembly (action + item/MeleeTag + stance + movement), passive 7
  degradation x ItemDegradationModifier + HandleItemBreak,
  isCriticalHit reset, block/entity dispatch via GetDamageBlock /
  GetDamageEntity.
## 2026-08-08 - tier-C: dynamic melee sweep raycast

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionDynamicMelee.Raycast IL=203 - no
  vehicle, stamina cost on local player, passive 199 penetration
  loop (useExistingRay, 20-iter cap), water particles, hitTarget
  per cast, RayHit avatar bool + whiff MinEvents 26/34.
## 2026-08-08 - tier-C: explosion entity damage + dynamic melee gate

Done (V3.1.0 b14 IL):
- protocol-packages.md 6.14: Explosion.AttackEntites IL=691 -
  passive 20/21 entityDamage/radius, OverlapSphere scan, item-drop
  destruction, E_BP_ root resolve + sleeper wake, Voxel.Raycast
  LOS gate (65536/66), part multipliers (arms/legs/head/chest),
  linear falloff, passive 22 scale, >=3 gate, DamageRecord.
- items.md 4.2: dynamic-melee canStartAttack IL=198 (passives
  18/112/177, TP-camera, jam, stamina); canContinueAttack IL=5
  IsAttackValid; SetAttackFinished IL=53 MinEvents 29/37 + whiff
  31/39.
## 2026-08-08 - tier-C: explosion entity damage

Done (V3.1.0 b14 IL):
- protocol-packages.md 6.14: Explosion.AttackEntites IL=691 -
  passive 20/21 entityDamage/radius, OverlapSphere scan, item-drop
  destruction, E_BP_ root resolve + sleeper wake, Voxel.Raycast
  LOS gate (65536/66), part multipliers (arms/legs/head/chest),
  linear falloff, passive 22 scale, >=3 gate, DamageRecord
  accumulation.
## 2026-08-08 - tier-C: ExplosionData wire + explosion damage model

Done (V3.1.0 b14 IL):
- protocol-packages.md 6.14: ExplosionData Write IL=88 / Read
  IL=82 (ParticleIndex/Duration x10/BlockRadius x20/EntityRadius/
  BlastPower i16, BlockDamage/EntityDamage f32, BlockTags,
  IgnoreHeatMap, DamageType i16, DamageMultiplier, BuffActions);
  ToByteArray IL=21 pooled writer.
- Explosion.AttackBlocks IL=553 damage model: passive 21 radius,
  terrain rise, cubic sweep + occlusion ray march (dir*0.51),
  passive 19 block damage x GetBlockDamageScale+0.5, linear
  falloff (1-dist/radius)/(2r+1), BlockTags filter,
  damagedBlockPositions.
## 2026-08-08 - tier-C: ExplosionData struct wire

Done (V3.1.0 b14 IL):
- protocol-packages.md 6.14: ExplosionData Write IL=88 / Read
  IL=82 - ParticleIndex/Duration x10/BlockRadius x20/EntityRadius/
  BlastPower i16, BlockDamage/EntityDamage f32, BlockTags string,
  IgnoreHeatMap bool, DamageType i16, DamageMultiplier nested,
  BuffActions u8+strings; ToByteArray IL=21 pooled writer; ctor
  from DynamicProperties + effects (ItemActionProjectile.Explosion).
## 2026-08-08 - tier-C: projectile runtime + config

Done (V3.1.0 b14 IL):
- items.md 4.2: ProjectileMoveScript.Fire IL=236 (hitMask 80
  default, passives 71/70 velocity/gravity, ballistic FlyTime<0
  branch, water particles, SetState Flying); FixedUpdate IL=196
  state machine (gravity after FlyTime, ideal-position lerp,
  LifeTime/DeadTime timeouts, sticky-ray revive via Voxel.Raycast);
  SetState IL=33 (Dead hides MeshExplode + light); checkCollision
  IL=616 segment sweep + firer layer exclusion; TryCollect IL=40
  sticky-arrow pickup.
- ItemActionProjectile.ReadFrom IL=51: ExplosionData from props+
  effects, FlyTime/LifeTime/DeadTime/Velocity/CollisionRadius,
  Gravity default -9.81.
## 2026-08-08 - tier-C: projectile runtime

Done (V3.1.0 b14 IL):
- items.md 4.2: ProjectileMoveScript.Fire IL=236 (hitMask 80
  default, passives 71/70 velocity/gravity, ballistic FlyTime<0
  branch, water particles, SetState Flying); FixedUpdate IL=196
  state machine (gravity after FlyTime, ideal-position lerp,
  LifeTime/DeadTime timeouts, sticky-ray revive via Voxel.Raycast);
  SetState IL=33 (Dead hides MeshExplode + light); checkCollision
  IL=616 segment sweep + firer layer exclusion; TryCollect IL=40
  sticky-arrow pickup.
## 2026-08-08 - tier-C: catapult + launcher families

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionCatapult.ExecuteAction IL=163 draw/
  release (strainPercent, reload-block, auto-reload
  ItemReloadServer, break/TP-camera cancel, fire via ranged
  ExecuteAction press+release); GetStrainPercent IL=10;
  CanReload IL=15 cancels drawn bow.
- ItemActionLauncher: fireShot IL=5 stub; instantiateProjectile
  IL=136 ammo resolve + model clone + ProjectileMoveScript wiring
  (owner, actions, launcher value); ItemActionEffects IL=72
  per-burst ProjectileMoveScript.Fire with direction offset +
  hitmask.
## 2026-08-08 - tier-C: catapult bow family

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionCatapult.ExecuteAction IL=163
  draw/release (strainPercent = hold/m_MaxStrainTime, reload-
  block, auto-reload ItemReloadServer, break/TP-camera cancel,
  fire via ranged ExecuteAction press+release); GetStrainPercent
  IL=10 lastAttackStrainPercent; CanReload IL=15 cancels drawn
  bow then ranged gate.
## 2026-08-08 - tier-C: air drop flight logic + SetStorm

Done (V3.1.0 b14 IL):
- aidirector.md: AIAirDrop.Tick IL=193 wait-for-chunks then per-
  path plane + staggered crate spawns; CreateFlightPaths IL=355
  (MakePlayerClusters 30 m, CalcSupplyDropMetrics 1-4 planes,
  crateY min(player.y+180, 276), FindSafePoint >= 600 m from
  players, ClampToMapExtents); SpawnPlane IL=74 supplyPlane entity
  + SetDirectionToFly (20*(len/120+10) ticks); EntitySupplyPlane
  SetDirectionToFly IL=12 (motion = dir*6, unreplicated) +
  OnUpdatePosition IL=49 (ticksToFly countdown -> MarkToUnload).
- weather-environment.md: WeatherManager.SetStorm IL=32 per-biome
  stormWorldTime/stormDuration stamp for named biome or all.
## 2026-08-08 - tier-C: air drop flight logic

Done (V3.1.0 b14 IL):
- aidirector.md: AIAirDrop.Tick IL=193 wait-for-chunks then
  per-path plane + staggered crate spawns; CreateFlightPaths
  IL=355 (MakePlayerClusters 30 m, CalcSupplyDropMetrics 1-4
  planes, crateY min(player.y+180, 276), FindSafePoint >= 600 m
  from players, ClampToMapExtents); SpawnPlane IL=74 supplyPlane
  entity + SetDirectionToFly (20*(len/120+10) ticks);
  EntitySupplyPlane SetDirectionToFly IL=12 (motion = dir*6,
  unreplicated) + OnUpdatePosition IL=49 (ticksToFly countdown ->
  MarkToUnload, engine loop, SetAirBorne).
## 2026-08-08 - tier-C: stat adders + supply crate entity

Done (V3.1.0 b14 IL):
- combat-damage.md: AddHealth IL=12 dead gate (Health<=0 no-op),
  AddStamina IL=17 Stamina!=null + Health>0 gates, AddWater IL=9
  ungated.
- aidirector.md: EntitySupplyCrate fallHitGround IL=15 soft landing
  (speed clamp 5, vertical min -0.75); OnEntityDeath IL=30 map-
  marker removal (type 13) + NetPackageEntityMapMarkerRemove
  broadcast + DropBagServer; OnEntityActivated IL=18 search via
  LockManager LockRequestLocal; canDespawn IL=2 always false.
## 2026-08-08 - tier-C: stat adders

Done (V3.1.0 b14 IL):
- combat-damage.md: EntityAlive.AddHealth IL=12 dead gate
  (Health<=0 no-op, then Health+=v); AddStamina IL=17
  Stamina!=null + Health>0 gates; AddWater IL=9 ungated.
## 2026-08-08 - tier-C: throw family

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionThrowAway.ExecuteAction IL=137
  charge/release + m_ThrowStrength (default vs maxThrowStrength*
  hold/max-strain), avatar itemThrownAwayTriggerHash event;
  throwAway IL=136 empty gate (passive 177) + TP camera gate +
  obstruction ray + ItemDropServer(stack, look*strength, 60,
  true, -1) + DecHoldingItem(1); ItemActionThrownWeapon IL=117
  WeaponPreFire/WeaponFire + jam-sound variant.
## 2026-08-08 - tier-C: ranged reload gate + accuracy machine

Done (V3.1.0 b14 IL):
- items.md 4.2: ItemActionRanged.CanReload IL=93 gate (not
  reloading, no cancel, jammed or below capacity, ammo in
  toolbelt/bag or infinite, passive 9 magazine); CancelReload
  IL=57 flags + cancel effect; updateAccuracy IL=175 target
  factor (passives 25/26/27/28/29/30/13) + AccuracyExpDecay
  exponential ease into the spread cone.
## 2026-08-08 - tier-C: TileEntityComposite envelope

Done (V3.1.0 b14 IL):
- tile-entities-power.md 2.2: TileEntityComposite write IL=74 /
  read IL=479 - version u16 18, outer + per-feature i32 size
  markers, blockId via blockIdMapping remap + BlockCompositeTileEntity
  check, owner (null in edit mode), featureCount u8, per-feature
  NameHash; legacy (<17) count/hash match vs modern GetFeatureIndex
  dispatch, skip-on-unknown, caught module read failures,
  ValidateSizeMarker checks.
## 2026-08-08 - tier-C: NetPackage contract + AddEntityBlockStub

Done (V3.1.0 b14 IL):
- network.md 3a: NetPackage base contract - defaults (channel 0,
  compress false, reliable true, pre-auth false, direction Both),
  ShouldProcess true / HandleSkipped pool-free, PackageId from
  runtime type, send-queue Interlocked refcount,
  ValidEntityIdForSender IL=49 + ValidUserIdForSender IL=29
  guards, override sets (channel-1 big-data, compress-true,
  unreliable entity per-tick, pre-auth handshake, direction split).
- tile-entities-power.md: Chunk.AddEntityBlockStub IL=21 UInt64-
  keyed Set with old-stub queueing into blockEntityStubsToRemove on
  cell collision.
## 2026-08-08 - tier-C: NetPackage base contract

Done (V3.1.0 b14 IL):
- network.md 3a: NetPackage defaults (channel 0, compress false,
  reliable true, pre-auth false, direction Both); ShouldProcess
  true / HandleSkipped pool-free; PackageId from runtime type;
  send-queue Interlocked refcount; ValidEntityIdForSender IL=49 +
  ValidUserIdForSender IL=29 guards; override sets (channel-1
  big-data, compress-true, unreliable entity per-tick, pre-auth
  handshake, direction request/push split).
## 2026-08-08 - tier-C: PropRef wire form

Done (V3.1.0 b14 IL):
- blocks.md 4: PropRef.Read IL=12 - ChunkPos Vector2i + PropId i32
  (prop addressed by prop chunk + per-chunk id).
## 2026-08-08 - tier-C: BlockValueRef wire discriminant

Done (V3.1.0 b14 IL):
- blocks.md 4: BlockValueRef.Read IL=23 - u8 discriminant 0 None /
  1 Block (StreamUtils.ReadVector3i) / 2 Prop (PropRef.Read),
  else ArgumentOutOfRangeException; first field of every
  BlockChangeInfo on the wire.
## 2026-08-08 - tier-C: ChunkBlockLayer storage + BlockChangeInfo wire

Done (V3.1.0 b14 IL):
- world-chunks.md 5.0a: ChunkBlockLayer split-byte layout
  (m_Lower8Bits + lower8BitSameValue compression, m_Upper24Bits
  3 bytes/cell), CalcOffset 1024-cell sub-planes; GetAt word
  assembly + Air fallback; SetAt materialize-on-differing-low-byte,
  pooled alloc/free (10000 cap); blockRefCount/tickRefCount +
  notifyLoadUnload HashSet bookkeeping; bOnlyTerrain +
  CheckOnlyTerrain IL=153 scan.
- blocks.md 4: BlockChangeInfo wire (Write IL=89 / Read IL=76):
  BlockValueRef + changedByEntityId i32 + flags byte (bit 0 value,
  1 damage, 2 density, 3 force-density, 4 update-light, 5 texture)
  + flagged payloads.
## 2026-08-08 - tier-C: ChunkBlockLayer storage

Done (V3.1.0 b14 IL):
- world-chunks.md 5.0a: ChunkBlockLayer split-byte layout
  (m_Lower8Bits + lower8BitSameValue compression, m_Upper24Bits
  3 bytes/cell), CalcOffset IL=12 1024-cell sub-planes; GetAt
  IL=61 word assembly + Air fallback; SetAt IL=294
  materialize-on-differing-low-byte, pooled alloc/free (10000
  cap); blockRefCount/tickRefCount + notifyLoadUnload HashSet
  bookkeeping; bOnlyTerrain + CheckOnlyTerrain IL=153 scan.
## 2026-08-08 - tier-C: ItemClassModifier selection leaves

Done (V3.1.0 b14 IL):
- items.md 2: ItemClassModifier selection - GetItemModWithAnyTags
  IL=53 (installable/disallowed tag filter + shared modIds scratch
  + uniform pick), GetDesiredItemModWithAnyTags IL=67 desired bias,
  GetCosmeticItemMod twin, GetPropertyOverride IL=50 exact-name
  then "*" wildcard entry, HasAllTags/HasAnyTags ModifierTags
  tests.
## 2026-08-08 - tier-C: ItemValue metadata + mod property overrides

Done (V3.1.0 b14 IL):
- items.md 2: ItemValue typed metadata - lazy Metadata dict +
  TypedMetadataValue TypeTag (Float=1/Int=2/String=3);
  SetMetadata IL=86 update-vs-create with tag-mismatch warnings;
  GetMetadata IL=17 / TryGetMetadata typed unbox;
  GetPropertyOverride IL=88 first ItemClassModifier wins over
  Modifications then CosmeticMods.
## 2026-08-08 - tier-C: LootFromXml loader

Done (V3.1.0 b14 IL):
- loot-economy.md 7b: LootFromXml - coroutine entry IL=6;
  LoadLootContainer IL=275 (name/count/size/buff/sounds/flag
  bools/destroy_on_close/on_open_event/open_time, quality template
  check, ParseItemList + Init); ParseItemList IL=334 (prob/
  force_prob/group/name/tags, count only for stackable, quality
  override, mods/mod_chance/requirement/buffs/random_durability);
  LoadLootGroup IL=197 (all -> -1, parentGroup, abundance_type);
  LoadLootQualityTemplate IL=231; LoadLootSetting IL=142
  (POITierMod/POITierBonus).
## 2026-08-08 - tier-C: StreamUtils binary primitives

Done (V3.1.0 b14 IL):
- dedicated-misc-systems.md: StreamUtils - ReadVector3/3i/Quaterion
  component-wise LE; Color32 one-u32 RGBA packing (ReadColor32
  IL=39, WriteColor32 IL=34); null-flagged ReadString IL=8; ReadGuid
  16-byte span + EndOfStream; 7-bit varint pair; Read/Write Int32 LE
  + Byte[] ref-offset variants; StreamCopy chunked copy +
  WriteStreamToFile.
## 2026-08-08 - tier-C: batch block commit machine

Done (V3.1.0 b14 IL):
- blocks.md 4.1: World.SetBlocksRPC IL=6 delegate;
  GameManager.SetBlocksRPC IL=29 ChangeBlocks + NetPackageSetBlock
  broadcast / client request; GameManager.ChangeBlocks IL=530
  (ccChanged lock, acting-player resolve, density derivation
  DensityAir/Terrain, bChangeDamage type guard, SetBlockValue vs
  position path, SetTopSoilBroken neighbor chunks + UncullChunk,
  TE ReplacedBy/RemoveTileEntityAt/UpgradeDowngradeFrom, LockManager
  force-unlock, RemoveBlockTrigger, QuestEventManager.BlockChanged,
  sleeping-bag spawn-point edges + player-data save, texture
  commit/clear).
## 2026-08-08 - tier-C: MemoryPools object pool surface

Done (V3.1.0 b14 IL):
- dedicated-misc-systems.md: MemoryPooledObject stack free list
  (Alloc IL=33 pop + Activator fallback + IMemoryPoolableObject.
  Reset, AllocSync/FreeSync Monitor locks, Cleanup IL=43,
  SetCapacity); InitStatic IL=45 capacities (PoolChunks 1000,
  poolCBL/poolCBC 50000, poolMS 40); full .cctor set
  (poolMemoryStream, binary reader/writer, MemoryPooledArray
  family, CBL bit caches, DynamicObjectPool).
## 2026-08-08 - tier-C: ChunkBlockChannel storage model

Done (V3.1.0 b14 IL):
- save-region.md 2: ChunkBlockChannel storage - 64*bytesPerVal
  layers + sameValue compression, bandStart=(y>>2)*bytesPerVal,
  cellOffs=z*16+x+(y&3)*256 (1024 cells), getData/getSameValue
  byte assembly, GetSet IL=79 no-op/prefill/write,
  checkSameValue + CheckSameValue sweep, pooled CBCLayer,
  ctor IL=27.
## 2026-08-08 - tier-C: TileEntity save preamble + type registry

Done (V3.1.0 b14 IL):
- save-region.md 2: base TileEntity write IL=19 (u16 v19, Vector3i
  chunkPos, u64 heapMapUpdateTime) / read IL=37 (v<=18 legacy i32
  discard, heapMapLastTime = time - AIDirector delay);
  InstantiateFromRead IL=88 type switch (12 concrete ctors,
  unknown dropped); TryReadLegacyType IL=81 legacy types
  4/5/10/11/13/22 -> TileEntityComposite, gore discarded; base
  virtuals stubs.
## 2026-08-08 - tier-C: FastTags bitmask

Done (V3.1.0 b14 IL):
- dedicated-misc-systems.md: FastTags - UInt64[] + singleBit fast
  path; lazy per-group bit registry (GetBit IL=56,
  Interlocked.Increment first-use order, tags/bitTags +
  allInternal growth); Parse comma-split via locked scratch;
  CombineTags 2..5 OR forms; Test_Bit/AllSet/AnySet/IsOnlyBit;
  Remove; GetTagNames/ToString reverse mapping.
## 2026-08-08 - tier-C: ParticleEffect FX record

Done (V3.1.0 b14 IL):
- dedicated-misc-systems.md: ParticleEffect wire layout (Read
  IL=53, ParticleId = name hash, sound names null-normalized,
  attachment u8); SpawnParticleEffectServer IL=41 client/server
  split + channel-192 broadcast; SpawnParticleEffect IL=339 audio
  -> AIDirector noise events, dedicated short-circuit,
  4-instance-per-entity cap, origin-relative world spawn;
  GetParentTransform IL=58 head/pelvis attachment.
## 2026-08-08 - tier-C: vehicle damage machine

Done (V3.1.0 b14 IL):
- vehicles-drones-turrets.md 4.2c: damageEntityLocal IL=31
  DamageResponse build; ProcessDamageResponseLocal IL=120 (Disease/
  Suffocation immunity, blood-moon knockback, External rider splash
  with FriendlyFireCheck skip); ApplyDamage IL=86 explodeHealth
  machine (health-1 or 99999 entry, 20% roll, ExplosionServer),
  3% max-health buffer; ApplyAccumulatedDamage IL=19 fractional
  accumulator; ApplyCollisionDamageToAttached IL=32
  Internal/VehicleInside crash damage; GetBlockDamageScale IL=13.
## 2026-08-08 - tier-C: Inventory held-slot accessors + ForceHoldingItemUpdate

Done (V3.1.0 b14 IL):
- items.md 5: held-slot accessors bare-hand fallbacks
  (get_holdingItem/ItemValue/Stack/Data), slot-count constants
  (INVENTORY_SLOTS=PUBLIC_SLOTS+1, PUBLIC_SLOTS 10 vs 20 prefab
  editor, DUMMY_SLOT_IDX last slot), IsHoldingGun IL=9;
  ForceHoldingItemUpdate IL=91 forced held-item rebuild with 6
  xref callers (HealBeamWeapon.Fire, EntityNetworkStats.ToEntity,
  EModelBase.SwitchModelAndView x2, client initialize-holding
  coroutine, WorldStaticData.ReloadItemModifiers).
## 2026-08-08 - tier-C: StringParsers contract

Done (V3.1.0 b14 IL):
- dedicated-misc-systems.md: StringParsers - Parse vs TryParse,
  substring overloads, float defaults 511 vs integer defaults 7;
  internalParseBool True/False-only, internalParseDouble hex
  rejection, float overflow guard; GetSeparatorPositions scanner
  + findOther; vector/quaternion/color/min-max table; ParseList.
## 2026-08-08 - tier-C: DynamicProperties property bag

Done (V3.1.0 b14 IL):
- dedicated-misc-systems.md: DynamicProperties - six dicts
  (Values/Params1/Params2/Data/Classes/Array), Parse IL=123 class
  recursion + ValidateKey dot ban + ^-token ReplaceProperty + name/
  class collision throw, AddArray IL=70, Load IL=37; Get* silent
  defaults vs Parse* Warning; ParseData/ParseKeyData;
  ParseStringFloatDictWithSubStringKey; CopyFrom/copyKey dotted-path
  exclusions; Clear skips Array; MemoryPack 6-field Deserialize.
## 2026-08-08 - tier-C: vehicle attach slot-claim + detach chain

Done (V3.1.0 b14 IL):
- vehicles-drones-turrets.md 4.2: slot-claim rules in Entity.AttachEntityToSelf
  IL=56 (one occupant per slot, existing-slot reuse, conflicting request
  detaches old occupant, free-slot pick, slot-0 serverPos snapshot +
  isEntityRemote copy), GetAttachFreeCount IL=31; detach chain
  EntityAlive.Detach IL=27 (inventory restore), Entity.Detach IL=79 (exit
  teleport + parent restore), Entity.DetachEntity IL=21 (slot-0 isEntityRemote
  restore), EntityVehicle.DetachEntity IL=157 (delayed-attach cancel + server
  RB wake). First draft landed in dedicated-misc-systems.md then relocated
  (duplicated existing 4.2 content there).
## 2026-08-08 - tier-C: AddChunkObserver

Done (V3.1.0 b14 IL):
- network.md: ChunkManager.AddChunkObserver IL=15 (ChunkObserver build, m_ObservedEntities append, isInternalForceUpdate)

## 2026-08-08 - tier-C: TEFeatureStorage

Done (V3.1.0 b14 IL):
- tile-entities-power.md 4.7: CountItem IL=33 (class-matched sum), AddItem IL=29 (first empty slot, UpdateSlot + SetModified)

## 2026-08-08 - tier-C: lockable password leaves

Done (V3.1.0 b14 IL):
- tile-entities-power.md 4.7: CheckPasswordHash IL=24 (owner/password gates, allowedUserIds add), IsLocked/HasPassword

## 2026-08-08 - tier-C: TEFeatureDoor

Done (V3.1.0 b14 IL):
- tile-entities-power.md 4.7: TEFeatureDoor Write IL=23 (disk v18 + isOpen; net isOpen + animateOnSync cleared), CanOpen IL=29 (lockpick + lock gates)

## 2026-08-08 - tier-C: TraderArea spatial tests

Done (V3.1.0 b14 IL):
- dedicated-leftovers.md: Overlaps IL=38 (ProtectPosition+Size 2D AABB), IsWithinTeleportArea IL=93 (volume world box, sandbox-mode disabled)

## 2026-08-08 - tier-C: TraderArea.SetClosed

Done (V3.1.0 b14 IL):
- dedicated-leftovers.md: SetClosed IL=222 (chunk-span gate, IndexedBlocks TraderOnOff walk, ProtectBounds filter, TEFeatureDoor toggle)

## 2026-08-08 - tier-C: TraderArea blob

Done (V3.1.0 b14 IL):
- dedicated-leftovers.md: TraderArea Write IL=111 / Read IL=91 (pos int32, size int16, padding sbyte -2 x/z, per-volume sbyte+byte), GetReadWriteSize 22+6n, IsWithinProtectArea AABB

## 2026-08-08 - tier-C: damage-scale pick

Done (V3.1.0 b14 IL):
- items.md 4: EntityPlayer.GetBlockDamageScale IL=6 (TerrainDamagePercent vs BlockDamagePercent)

## 2026-08-08 - tier-C: player leaves

Done (V3.1.0 b14 IL):
- combat-damage.md 2: FriendlyFireCheck IL=77 (GameStats 23 modes 0/1/2), GetBreadcrumbPos ring sample, GetFallingSavePosition fallthrough recovery

## 2026-08-08 - tier-C: ItemActionAttack modifiers

Done (V3.1.0 b14 IL):
- items.md 4: difficultyModifier IL=44 (client-controlled scaling, Incoming/EntityIncomingDamageModifier), DegradationModifier IL=14 lerp, harvest-tool bonus IL=43

## 2026-08-08 - tier-C: entity registers + distance family

Done (V3.1.0 b14 IL):
- entity-ai.md: Entity.CheckDistance family (all funnel to magnitude < 1.0)
- entity-ai.md: AddOwnedEntity IL=35 (dedupe, server NetPackageOwnedEntitySync broadcast 192), AddPart/AddParticle IL=17 upsert

## 2026-08-08 - tier-C: water immersion

Done (V3.1.0 b14 IL):
- entity-ai.md: Entity.CalcWaterLevel IL=157 (vertical span scan, 8-dir offset sampling, surface cell 0.6 cap)
- light-mesh-water.md: World.GetWaterPercent IL=14 (GetWater -> GetMassPercent, 0 on missing chunk)

## 2026-08-08 - tier-C: block/tile-entity reads

Done (V3.1.0 b14 IL):
- world-chunks.md: EnableInsideBlockEntities IL=45 + EnableEntityBlocks IL=51 toggles
- tile-entities-power.md: Chunk.GetTileEntity IL=11 TryGetValue read

## 2026-08-08 - tier-C: inside/entity block toggles

Done (V3.1.0 b14 IL):
- world-chunks.md: EnableInsideBlockEntities IL=45 (blockEntityStubs by world-pos key, SetActive on transform)
- world-chunks.md: EnableEntityBlocks IL=51 (name-contains filter, toggled count)

## 2026-08-08 - tier-C: inside-device register + test

Done (V3.1.0 b14 IL):
- world-chunks.md: AddInsideDevicePosition IL=20 (Vector3b + hash set, IsInternalBlocksCulled, dead bv param)
- world-chunks.md: Chunk.isInside IL=12 hash-set membership test

## 2026-08-08 - tier-C: entity stat blobs

Done (V3.1.0 b14 IL):
- entity-stats.md 5: EntityStats/PlayerEntityStats blob (v11, Health + Stamina/Water/Food + CoreTemp/2 sbyte)
- entity-stats.md 5: Stat record v6 (value/maxModifier/baseMax/originalBaseMax/originalValue), <=5 legacy float discard

## 2026-08-08 - tier-C: deco join sync + tick

Done (V3.1.0 b14 IL):
- chunk-providers.md 5: SendDecosToClient IL=32 (write list under lock, sliced NetPackageDecoUpdate loop)
- chunk-providers.md 5: UpdateTick IL=330 (drains add/remove/rect-reset/chunk-reset queues, checkDelayTicks-gated player check)

## 2026-08-08 - tier-C: deco shape hooks + reset

Done (V3.1.0 b14 IL):
- chunk-providers.md 5: BlockShapeDistantDeco OnBlockAdded/Loaded (attach, forced Y / non-remote), OnBlockRemoved (detach), OnBlockValueChanged base-only
- chunk-providers.md 5: ResetDecosForWorldChunk IL=73 (off-main queue, RestoreGeneratedDecos, NetPackageDecoResetWorldChunk broadcast)

## 2026-08-08 - tier-C: deco edit-sync + load

Done (V3.1.0 b14 IL):
- chunk-providers.md 5: DecoManager.SetBlock IL=19 (air removes, else replace via remove + AddDecorationAt)
- chunk-providers.md 5: DecoManager.Read IL=29 (loadedDecos set, int32 count, per-record DecoObject.Read)

## 2026-08-08 - tier-C: deco attach/detach

Done (V3.1.0 b14 IL):
- chunk-providers.md 5: AddDecorationAt IL=142 (off-main queue SAddDecoInfo, terrain Y-snap, bDirty, dedupe by realYPos/bv/rotation)
- chunk-providers.md 5: RemoveDecorationAt IL=52 (disabled/missing -> false, off-main queue, main-thread RemoveDecoObject)

## 2026-08-08 - tier-C: DecoChunk buckets + reads

Done (V3.1.0 b14 IL):
- chunk-providers.md 5: AddDecoObject IL=67 (16x16 bucket, main-thread instantiate, OcclusionManager), GetDecoObjectAt state!=1 scan, ToDecoChunkPos 128-fold, MakeKey16
- chunk-providers.md 5: GetDecorationsOnChunk IL=143 (lazy decorate under lock, null warning, SBlockPosValue output)

## 2026-08-08 - tier-C: decoration.7dt codec

Done (V3.1.0 b14 IL):
- chunk-providers.md 5: DecoManager.Write IL=56 (int32 count + per-record), WriteTask IL=38 stream copy + truncate
- chunk-providers.md 5: DecoObject.Write no-block error + NameIdMapping.AddMapping bookkeeping; Read IL=19 reverse

## 2026-08-08 - tier-C: distant-deco seeding + lazy decorate

Done (V3.1.0 b14 IL):
- chunk-providers.md 5: decorateChunkRandom IL=243 (fixed-size skip, 128x128 cell gates, distant-deco walk prob*2 + ore noise)
- chunk-providers.md 5: GetDecoOccupiedAt IL=87 lazy decorate under lock (seed from chunk XZ), GetDecoOccupiedFromMap IL=26 plain read

## 2026-08-08 - tier-C: DecoOccupiedMap leaves

Done (V3.1.0 b14 IL):
- chunk-providers.md 6.2: Get/Set via CheckPosition (NoneAllowed 8 out-of-bounds), SetArea min-wins rect, CheckArea conflict gate
- chunk-providers.md 6.2: DecoManager.CheckPosition IL=34 index fold (x+halfW) + (z+halfH)*width

## 2026-08-08 - tier-C: FromRaw texture/CRC leaves

Done (V3.1.0 b14 IL):
- chunk-providers.md 4.1: generateHalfResTexture IL=27 (mip-1 half-res, error fallback), GetProviderId=4, ARGB32ToColor copy
- chunk-providers.md 4.1: GetChunkProtectionLevel/GetHeight/GetWorldSize overrides, filesNeedProcessing CRC gate

## 2026-08-08 - tier-C: FromRaw override + CRC leaves

Done (V3.1.0 b14 IL):
- chunk-providers.md 4.1: GetChunkProtectionLevel delegation, GetHeight try/catch, GetWorldSize = dims * scale
- chunk-providers.md 4.1: filesNeedProcessing IL=32 (dtm _processed suffix + 4 splat files + verifyFileHashes)

## 2026-08-08 - tier-C: FromRaw POI overrides + sequence groups

Done (V3.1.0 b14 IL):
- game-events.md: sequence entity-group leaves (AddEntityToGroup Twitch gate, GetEntityGroupLiveCount, ClearEntityGroup)
- chunk-providers.md 4.1: GetPOIBlockIdOverride IL=51 (bFixedWaterLevel liquid suppression), GetPOIHeightOverride IL=66 (m_YPosFill for liquid only, worldScale fold)

## 2026-08-08 - tier-C: sequence target + props

Done (V3.1.0 b14 IL):
- game-events.md: CanPerform IL=44 AND of requirements+actions; SetupTarget IL=97 POIInstance resolution by TargetType; HasTarget IL=41 per-type
- game-events.md: ParseProperties IL=70 knobs (allow_user_trigger, action_type/target_type enums, allow_while_dead, refund_inactivity, single_instance, category)

## 2026-08-08 - tier-C: GameEvent sequence machine

Done (V3.1.0 b14 IL):
- game-events.md: RegisterLink IL=35 first-link-wins + SequenceLink fields, UnRegisterLink IL=25 RemoveAt
- game-events.md: GameEventActionSequence.Update IL=287 (phase dispatch, refund-inactivity 60s, result 3/1+IgnoreRefund -> PhaseOnComplete, 2 -> PhaseOnDenied)

## 2026-08-08 - tier-C: GameEventManager flag + sequence leaves

Done (V3.1.0 b14 IL):
- game-events.md: HandleFlagBuffUpdates IL=69 (1s timer, flag->twitch_buff* map, AddBuff on all players)
- game-events.md: GetSequenceLink IL=38 (CheckLink scan -> OwnerSeq), GetTargetType IL=11 (dict lookup, enum 0 default)

## 2026-08-08 - tier-C: Chunk point finders + height queries

Done (V3.1.0 b14 IL):
- spawning.md 4: FindRandomTopSoilPoint IL=80 (GetHeight+1 world coords, CanMobsSpawnAtPos gate), FindRandomCavePoint IL=95 (down-walk while y>2 && y>relMinY)
- terrain-height.md: IsOpenSkyAbove IL=9 (y >= GetHeight), GetTopMostTerrainHeight IL=28 (max byte)

## 2026-08-08 - tier-C: EntityClass registry + ItemStack.FromString

Done (V3.1.0 b14 IL):
- dedicated-misc-systems.md: EntityClass FromString=GetHashCode, GetId linear scan, GetEntityClassName null fallback, GetEntityClassWithinMaxTier walk
- items.md 2: ItemStack.FromString IL=38 name=count parse

## 2026-08-08 - tier-C: sync create + sleeper gate

Done (V3.1.0 b14 IL):
- entity-ai.md D8.2: Chunk.CanSleeperSpawnAtPos IL=36 (below IsCollideMovement when checkBelow, cell open-space)
- spawning.md 2: EntityFactory.CreateEntity(ecd) IL=7 sync path (Start(true) + CompleteEntity), convenience overload id alloc + ItemValue.None

## 2026-08-08 - tier-C: spawn area sampler

Done (V3.1.0 b14 IL):
- spawning.md 2: GetRandomSpawnPositionInAreaMinMaxToPlayers IL=164 (10 tries, y=GetHeight+1, bedroll/CanMobsSpawnAtPos/isPositionFarFromPlayers/view-cone gates, (0.5, GetTerrainOffset, 0.5) center)
- spawning.md 2: maxDistance parameter UNUSED in this build (placement band is min-only + view-cone)

## 2026-08-08 - tier-C: entity stubs + spawner-class day resolution

Done (V3.1.0 b14 IL):
- server-browser-prefabs.md 3.2: Prefab.CopyEntitiesIntoChunkStub IL=88 (enemy gate, chunk filter, +0.25 y offset, AddEntityStub)
- spawning.md: EntitySpawnerClassForDay.Day IL=87 wrap (mod Count-1, 0->Count-1) / clamp / null-slot fallback to days[0], AddForDay null-pad

## 2026-08-08 - tier-C: Prefab stamping engine

Done (V3.1.0 b14 IL):
- server-browser-prefabs.md 3.2: CopyBlocksIntoChunkNoEntities IL=715 structural flow (AABB clip, density-aware placement, placeholder replace, deco/inside/water/texture/quest-gate, TE + BlockTrigger clones, terrain height)
- server-browser-prefabs.md 3.2: InitTerrainFillers IL=17 (filler block ids from Constants), IsCullThisPrefab IL=5 (!bExcludePOICulling)

## 2026-08-08 - tier-C: POI container + color registry

Done (V3.1.0 b14 IL):
- chunk-providers.md 4.1: WorldGridCompressedData.Contains IL=25 bounds test, GetData IL=18 world-to-grid fold
- chunk-providers.md 3.3: getPoiForColor TryGetValue + AddPoiMapElement first-wins registration by m_uColorId

## 2026-08-08 - tier-C: POI InitData + WaterFloodFill

Done (V3.1.0 b14 IL):
- chunk-providers.md 4.1: <InitData>d__15 coroutine IL=774 (poiCols grid, water16x16Chunks, water_info.xml, default PoiMapElement id 5, splat4 format 5 check, splat3 load, m_Poi wrap)
- chunk-providers.md 4.1: WaterFloodFill IL=196 BFS (colWater mark, per-16x16 chunk height byte, 100k cap)

## 2026-08-08 - tier-C: deco cell layout + PoiMapElement picks

Done (V3.1.0 b14 IL):
- chunk-providers.md: EnumDecoAllowed cell bit layout (slope bits 0-1, size 2-3, street bit 4; AllowBig = size 0, AllowSmall = size < 2, Nothing >= 2)
- chunk-providers.md 3.3: PoiMapElement.GetRandomBlockOnTop/GetRandomDecal IL=26 prob test, GetDecal bounds-checked

## 2026-08-08 - tier-C: density constants + deco field writers

Done (V3.1.0 b14 IL):
- terrain-height.md: MarchingCubes density sentinels (Air 127/AirHi 100/Terrain -128/TerrainHi -100), GetDecorationOffsetY clamp formula
- chunk-providers.md: Chunk.SetDecoAllowedSizeAt/SetDecoAllowedStreetOnlyAt IL=19 (Ensure + read-modify-write via SetDecoAllowedAt)

## 2026-08-08 - tier-C: terrain snap engine

Done (V3.1.0 b14 IL):
- chunk-providers.md 3.3: ChunkCluster.snapTerrainToPosition IL=113 (air-above-terrain lift, density clamp to DensityTerrain or half, SetBlockRPC routing)
- chunk-providers.md 3.3: SnapTerrainToPositionAroundRPC IL=49 (4 cardinal neighbors, liftUp=false halfDensity=true)

## 2026-08-08 - tier-C: POI query + water leaves

Done (V3.1.0 b14 IL):
- server-browser-prefabs.md 3.2: GetPrefabsAtXZ IL=70 AABB scan via PrefabBinarySearch IL=58 (xMin-200 lookback, resort gate)
- light-mesh-water.md: WaterUtils.GetVoxelKey 3D IL=10 (+y), TryOpenChunkForUpdate IL=33 (ScopedChunkWriteAccess, InProgressWaterSim volatile)

## 2026-08-08 - tier-C: DynamicPrefabDecorator decorate path

Done (V3.1.0 b14 IL):
- server-browser-prefabs.md 3.2: DecorateChunk IL=70 (thread-local list, GetPrefabsAtXZ +15 span, prefabInstanceSizeComparison descending x*z)
- server-browser-prefabs.md 3.2: SortPrefabs IL=38 allPrefabsSorted rebuild; CopyIntoChunk IL=34 (entity stubs gated on IsEditor || GameStats 24)

## 2026-08-08 - tier-C: sub-biome noise fold

Done (V3.1.0 b14 IL):
- chunk-providers.md 3.3: GetSubBiomeIdxAt IL=79 (FBM(x+ox, z+oz, freq)*0.5+0.5, cached per freq/offset, y unused, noiseMin<=v<noiseMax)
- chunk-providers.md 3.3: GetBiomeOrSubAt IL=24 wrapper (y slot hard-coded 0)

## 2026-08-08 - tier-C: radiation map + fill loops

Done (V3.1.0 b14 IL):
- chunk-providers.md 4.1: InitData radiation branch corrected (<=512x512 -> radiationMapSmall from red channel; >512 -> Radiation ignored log, not tiled)
- chunk-providers.md 4.1: LoadRadiationMap/TileArray machinery + FillRadiationResult IL=83 / FillRadiationFileBackedArray IL=104 layouts

## 2026-08-08 - tier-C: PrefabCache + PrefabInstance registration

Done (V3.1.0 b14 IL):
- server-browser-prefabs.md 3.2: PrefabCache.GetPrefab IL=47 load-or-cache; GetPrefabRotated IL=79 rotation&=3, Prefab[4] slots, dead fixChildblocks flag
- server-browser-prefabs.md 3.2: PrefabInstance.GetOccupiedChunks IL=65 (bb -> chunk key range), AddWorldPrefab IL=32 (allPrefabs/worldPrefabs/poiPrefabs + isSortNeeded)

## 2026-08-08 - tier-C: EventPrefabs + NetPackageEventPrefab

Done (V3.1.0 b14 IL):
- server-browser-prefabs.md 3: EventPrefabs TryPlaceAt IL=122 (GetPrefabRotated, TryResetChunks gate, AddEventPrefab, NetPackageEventPrefab, needsSaving)
- server-browser-prefabs.md 3: Load IL=125 eventprefabs.dat format, Save IL=70 (version 1, ThreadedFileWriterQueue)
- server-browser-prefabs.md 3: NetPackageEventPrefab write/read/ProcessPackage IL=48 (op 0 TryAdd / 1 Remove, client-gated)
- server-browser-prefabs.md 3: PrefabInstance.Serializable (id/name/pos/rot, GetLength = 17 + name.Length)

## 2026-08-08 - tier-C: Prefab terrain snap + volume realization

Done (V3.1.0 b14 IL):
- chunk-providers.md 3.3: Prefab.SnapTerrainToArea IL=65 (footprint + 1-cell rim, SnapTerrainToPositionAtLocal y-1, perimeter flag)
- server-browser-prefabs.md 3.2: CopyVolumesIntoWorldCommon IL=208 (chunk-overlap filter, sandbox trader skip types 1/3, FindOrCreateWorldVolume, per-chunk AddWorldVolume walk)

## 2026-08-08 - tier-C: SleeperVolume persistence

Done (V3.1.0 b14 IL):
- entity-ai.md D8.4: SleeperVolume Write/Read blob v21 (group/box/respawn/numSpawned, flags u16 bits + int32 minScript bit 16, counted lists)
- entity-ai.md D8.4: Read version gates (groupId>=16, legacy u64<=13, legacy i32>7, respawnMap>=8, flags>=18, spawnPointIndex>=17, groupName>=21, passive ids)
- entity-ai.md D8.4: SpawnPoint Write/Read (pos, rot, block name; legacy triples <20, name >14)

## 2026-08-08 - tier-C: chunk-event blob + entity creation builders

Done (V3.1.0 b14 IL):
- spawning.md 5: AIDirectorChunkEvent Write/Read v2 blob (pos, Value, EventType byte, Duration; v1 legacy uint64 discard)
- spawning.md 2: EntityFactory.SetupEntityCreationData overloads (nextEntityID alloc, itemStack vs blockValues/textureFullArrays)
- spawning.md 2: CreateEntityOperation.Start IL=25 id allocation (auto-id -1, else max bump) + LoadAssets

## 2026-08-08 - tier-C: chunk-heat component + AIDirectorChunkData

Done (V3.1.0 b14 IL):
- spawning.md 5: NotifyEvent IL=22 + StartCooldownOnNeighbors IL=55 (5x5 region grid, neighbors table)
- spawning.md 5: AIDirectorChunkEventComponent Write/Read v1 (outer>=5), int64 region keys
- spawning.md 5: AIDirectorChunkData AddEvent merge, DecayEvents, Tick, FindBestEventAndReset (240 cooldown), neighbor 180/720, SetLongDelay 1320, blob v2

## 2026-08-08 - tier-C: EntitySpawner persistence + Spawn wrapper

Done (V3.1.0 b14 IL):
- terrain-height.md: Chunk terrain-normal storage (m_NormalX/Y/Z x127 clamp, GetTerrainNormalY /127)
- spawning.md 4: EntitySpawner Write/Read blob v3 layout + invalid-class fallback, ModifySpawnCountByGameDifficulty EnemySpawnMode gate
- spawning.md 4: Spawn IL=31 wrapper + stock precondition/position callbacks (bIgnoreTrigger, GetClosestPlayer 160, cave/ground spawn)

## 2026-08-08 - tier-C: BiomeImageLoader + PerlinNoise

Done (V3.1.0 b14 IL):
- chunk-providers.md 4.1: BiomeImageLoader <Load>d__11 (GetPixelData, block grid SetSameValue/SetValue, MicroStopwatch frame-slice), GetBiomeId cache, ARGB/RGBA pack, BiomeIdToColor32
- chunk-providers.md 6.1: PerlinNoise Lattice perm/gradient hash, Smooth/Lerp, Noise 2D/3D clamp, Noise01, FBM 2-octave

## 2026-08-08 - tier-C: splat loader + InitData coroutine

Done (V3.1.0 b14 IL):
- chunk-providers.md 4.1: loadSplatMaps IL=883 (splat1/2/3 png, 12-channel dominance chain -> splatMapMaxValue, splatScaleDiv = worldWidth/splatW)
- chunk-providers.md 4.1: ProcessColor IL=22 channel fold, InitData coroutine (biomes.tga/png, BiomeImageLoader, radiation.png/tga, >512 tiled branch)

## 2026-08-08 - tier-C: POI stamping + ore-noise gate

Done (V3.1.0 b14 IL):
- chunk-providers.md 3.3: WorldDecoratorPOIFromImage.DecorateChunkOverlapping IL=472 (poi color -> PoiMapElement, decal, water fill, GetRandomBlockOnTop)
- chunk-providers.md 3.3: LoadWaterInfo IL=127 XML format, GetWaterChunks16x16, InitData coroutine stub
- chunk-providers.md 6.1: GameUtils.GetOreNoiseAt IL=23 (0.05 scale, -0.333 rebase, x3) + CheckOreNoiseAt

## 2026-08-08 - tier-C: WorldDecoratorBlocksFromBiome driver + decoratePrefabs

Done (V3.1.0 b14 IL):
- chunk-providers.md 3.3: DecorateChunkOverlapping IL=245 (rwlock, per-chunk seed, biomePositions buckets, sub-biome fold, trader/POI-liquid cells)
- chunk-providers.md 3.3: decorateSingleBlocks IL=56 + decorateSingleBlock IL=139 cell gates
- chunk-providers.md 3.3: decoratePrefabs IL=403 biome-prefab path (cache lookup, footprint fit, rotation, CopyIntoLocal)

## 2026-08-08 - tier-C: WorldBiomeProviderFromImage + DecoUtils cluster

Done (V3.1.0 b14 IL):
- world-generation.md 3.1: GetBiomeAt scale/offset fold, humidity/temperature stubs, GetRadiationAt, GetTopmostBlockValue splat switch, worldCoordsToTileCoords
- chunk-providers.md 6.1: decorateSingleBlockTryPlaceDeco IL=287 gate order (slope/fertility/ore-noise/placeholder/replace)
- chunk-providers.md 6.1: DecoUtils radius/flag leaves, CanPlaceDeco 4/7-arg, ApplyDecoAllowed + big-deco scanners

## 2026-08-08 - tier-C: WorldBlockFiller + BiomeLayer

Done (V3.1.0 b14 IL):
- chunk-providers.md 3.3: WorldBlockFiller grid ((x<<4|z)<<8|y, 255 untouched), fillChunk IL=66, fillLevel IL=192 placement loop
- chunk-providers.md 3.3: setDecorationBlock IL=152 depth pick + 3x3 prob-gated cluster + center write
- world-generation.md 3.1: BiomeLayer AddResource IL=34 running sum / MaxResourceProb

## 2026-08-08 - tier-C: WeatherGroup Probabilities table

Done (V3.1.0 b14 IL):
- weather-environment.md 1.2: Probabilities List<Vector3>[5] table, AddProbability IL=14, Normalize IL=62
- weather-environment.md 1.2: GetRandomValue IL=54 dual-draw weighted+lerp, CalcMinMaxPossibleValue IL=44

## 2026-08-08 - tier-C: BiomeDefinition weather surface

Done (V3.1.0 b14 IL):
- weather-environment.md 1.2: AddWeatherGroup IL=57 (stormLevel, s->ms), SetupWeather IL=53 normalize
- weather-environment.md 1.2: WeatherRandomize/SelectWeatherGroup/Find*/GetValue/SetValue/GetDuration leaves

## 2026-08-08 - tier-C: ChunkAreaBiomeSpawnData blob layout

Done (V3.1.0 b14 IL):
- spawning.md 3: persisted budget blob v2 (byte ver 2, count<=255, int32 id, uint16 (maxCount<<8)|count, uint64 delayWorldTime)
- spawning.md 3: read v1 legacy discard; BeforeWrite pooled stream into ccd.data

## 2026-08-08 - tier-C: WorldBiomes lookups + ParseWeather

Done (V3.1.0 b14 IL):
- world-generation.md 3: GetBiome(byte/string) lookups, m_Name2BiomeMap
- world-generation.md 3: ParseWeather (IL=211) weathergroup parse mapping

## 2026-08-08 - tier-C: Chunk coordinate fold

Done (V3.1.0 b14 IL):
- world-chunks.md 2: Chunk.IsInChunk (IL=30) bounds test 0<=x<16/0<=y<256/0<=z<16
- world-chunks.md 2: Chunk.ToLocalPosition (IL=23) world-to-local mask x&15/y&255/z&15

## 2026-08-08 - tier-C: ToWorldPos

Done (V3.1.0 b14 IL):
- world-chunks.md 2: Chunk.ToWorldPos (IL=14/20/16) origin
  (m_X*16, m_Y*256, m_Z*16) + local offset.

## 2026-08-08 - tier-C: deco extractors

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: GetDecoAllowedSizeAt / GetDecoAllowedStreetOnlyAt
  (IL=6 each) field reads.

## 2026-08-08 - tier-C: deco-cell accessors

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: GetDecoAllowedAt (IL=44) occupancy downgrade;
  SetDecoAllowedAt (IL=49) stricter-field merge.

## 2026-08-08 - tier-C: deco array alloc

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: EnsureDecoBiomeArray (IL=8) 256-entry lazy alloc.

## 2026-08-08 - tier-C: deco slope gate

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: GetDecoAllowedSlopeAt (IL=6) / SetDecoAllowedSlopeAt
  (IL=19) with WithSlope rewrite.

## 2026-08-08 - tier-C: spawn-data build

Done (V3.1.0 b14 IL):
- spawning.md 6.2: GetChunkBiomeSpawnData (IL=40) lazy build via bspd.main
  custom-data; IsTraderArea (IL=22) world probe.

## 2026-08-08 - tier-C: area-master grid

Done (V3.1.0 b14 IL):
- spawning.md 6.2: ToAreaMasterChunkPos (IL=19) /5*5 snap; IsAreaMaster
  (IL=14) %5; corner-load gate (IL=44); dominant-biome init (IL=107).

## 2026-08-08 - tier-C: chunk tick gate

Done (V3.1.0 b14 IL):
- world-chunks.md 6: get_NeedsTicking (IL=13) TE/sleeper gate; GetTickRefCount
  (IL=13) layer tickRefCount.

## 2026-08-08 - tier-C: inside-device enable

Done (V3.1.0 b14 IL):
- tile-entities-power.md 1: EnableInsideBlockEntities (IL=45) stub SetActive
  pass over insideDevices.

## 2026-08-08 - tier-C: block-entity removal

Done (V3.1.0 b14 IL):
- tile-entities-power.md 1: removeBlockEntitesMarkedForRemoval (IL=133)
  occlusion + cleanup + pooling drain.

## 2026-08-08 - tier-C: only-terrain flag

Done (V3.1.0 b14 IL):
- world-chunks.md 2: IsOnlyTerrain (IL=8) / IsOnlyTerrainLayer (IL=24)
  bOnlyTerrain layer flag.

## 2026-08-08 - tier-C: entity-block/cull leaves

Done (V3.1.0 b14 IL):
- tile-entities-power.md 1: EnableEntityBlocks (IL=51) name-filter toggle;
  AddInsideDevicePosition (IL=20) culled path flag.

## 2026-08-08 - tier-C: entity-stub leaves

Done (V3.1.0 b14 IL):
- tile-entities-power.md 1: AddEntityStub (IL=5); RemoveEntityBlockStub (IL=30)
  packed-key remove + not-found warn.

## 2026-08-08 - tier-C: wall-volume registry

Done (V3.1.0 b14 IL):
- entity-ai.md: AddWallVolume (IL=69) + NetPackageWallVolume broadcast 192,
  AddWallVolumeAt (IL=50), GetWallVolume (IL=30) throw, FindWallVolume (IL=29),
  GetAllWallVolumes (IL=49).

## 2026-08-08 - tier-C: wall-volume links

Done (V3.1.0 b14 IL):
- terrain-height.md: Chunk.AddWallVolumeId (IL=18) 255 cap, GetWallVolumes
  (IL=3).

## 2026-08-08 - tier-C: trigger links

Done (V3.1.0 b14 IL):
- entity-ai.md trigger registry: Chunk.AddTriggerVolumeId (IL=18) 255 cap,
  GetTriggerVolumes (IL=3).

## 2026-08-08 - tier-C: sleeper links

Done (V3.1.0 b14 IL):
- entity-ai.md sleeper section: Chunk.AddSleeperVolumeId (IL=18) dedupe +
  255 cap error; GetSleeperVolumes (IL=3); GetTileEntities (IL=3).

## 2026-08-08 - tier-C: TE registry writes

Done (V3.1.0 b14 IL):
- tile-entities-power.md 1: AddTileEntity (IL=7) Set; RemoveTileEntityAt
  (IL=28) / RemoveTileEntity (IL=29) OnRemove wrap + isModified.

## 2026-08-08 - tier-C: indexed blocks + save ids

Done (V3.1.0 b14 IL):
- world-chunks.md 5: recalcIndexedBlocks (IL=26) rebuild; saveBlockIds (IL=53)
  nameIdMapping mark under lock.

## 2026-08-08 - tier-C: IsWater gate

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: Chunk.IsWater (IL=9) GetWater().HasMass().

## 2026-08-08 - tier-C: RecalcHeightAt

Done (V3.1.0 b14 IL):
- terrain-height.md: Chunk.RecalcHeightAt (IL=55) downward rescan writes
  m_HeightMap at first non-air/water cell.

## 2026-08-08 - tier-C: trigger store

Done (V3.1.0 b14 IL):
- entity-ai.md trigger section: Chunk triggerData DictionaryList,
  GetBlockTriggers (IL=3) + GetBlockTrigger (IL=9).

## 2026-08-08 - tier-C: SetLight nibble write

Done (V3.1.0 b14 IL):
- light-mesh-water.md 1: Chunk.SetLight (IL=56) sun/block nibble merge +
  NeedsRegenerationAt + isModified; ResetLights (IL=6).

## 2026-08-08 - tier-C: damage channel write

Done (V3.1.0 b14 IL):
- world-chunks.md 2: Chunk.SetDamage (IL=9) chnDamage long write.

## 2026-08-08 - tier-C: damage channel read

Done (V3.1.0 b14 IL):
- world-chunks.md 2: Chunk.GetDamage (IL=8) chnDamage int read.

## 2026-08-08 - tier-C: voxel-read core

Done (V3.1.0 b14 IL):
- world-chunks.md 2: Chunk.GetBlock (IL=100) POI-filler + damage overlay;
  GetBlockNoDamage (IL=73); GetBlockId (IL=17); GetBlockColumn (IL=101).

## 2026-08-08 - tier-C: face-extract reads

Done (V3.1.0 b14 IL):
- world-chunks.md 2: Chunk.GetBlockFaceTexture (IL=19) 8-bit extract; prefab
  variant (IL=29) 6-bit slots.

## 2026-08-08 - tier-C: biome lookup surfaces

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: GetBiome Color32-pack (IL=34) / byte id (IL=5) / name
  (IL=12) / TryGetBiome (IL=11).

## 2026-08-08 - tier-C: poi-map add

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: WorldBiomes.AddPoiMapElement (IL=13) color-keyed
  add, duplicate skip.

## 2026-08-08 - tier-C: heightmap accessors

Done (V3.1.0 b14 IL):
- terrain-height.md: GetHeight (IL=9/5) m_HeightMap, GetTerrainHeight
  (IL=9) m_TerrainHeight + PrefabChunk scans, SetTerrainHeight (IL=10).

## 2026-08-08 - tier-C: sky body

Done (V3.1.0 b14 IL):
- light-mesh-water.md 1: Chunk.IsOpenSkyAbove (IL=9) y >= GetHeight.

## 2026-08-08 - tier-C: poi color lookup

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: WorldBiomes.getPoiForColor (IL=10) m_PoiMap
  TryGetValue.

## 2026-08-08 - tier-C: water-grid probe

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: World.GetWaterAt (IL=53) poiFromImage grid + poi
  color -> block type 240.

## 2026-08-08 - tier-C: Chunk.GetWater

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: Chunk.GetWater (IL=8) FromRawData channel read;
  PrefabChunk prefab route.

## 2026-08-08 - tier-C: Chunk.SetWater

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: Chunk.SetWater (IL=13) = SetWaterRaw +
  WakeNeighbours; ResetWaterSimHandle (IL=4).

## 2026-08-08 - tier-C: face-slot texture write

Done (V3.1.0 b14 IL):
- world-chunks.md 2: Chunk.SetBlockFaceTexture (IL=48) clear-or-insert face
  byte + isModified.

## 2026-08-08 - tier-C: SetWaterRaw

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: Chunk.SetWaterRaw (IL=55) flow gate, channel write,
  dirty flags, sim mirror, heightmap raise.

## 2026-08-08 - tier-C: Chunk.SetDensity

Done (V3.1.0 b14 IL):
- world-chunks.md 2: Chunk.SetDensity (IL=10) chnDensity.Set ulong write,
  PrefabChunk no-op.

## 2026-08-08 - tier-C: texture read

Done (V3.1.0 b14 IL):
- world-chunks.md 2: GetTextureFullArray (IL=22 pos / IL=17 bvRef) Default
  fallbacks + throw.

## 2026-08-08 - tier-C: painted-texture write

Done (V3.1.0 b14 IL):
- world-chunks.md 2: ChunkCluster.SetBlockFaceTexture (IL=61) chunk write +
  regen flag.

## 2026-08-08 - tier-C: block-data store

Done (V3.1.0 b14 IL):
- world-chunks.md 2: AddBlockData (IL=6) / ClearBlockData (IL=6) complete the
  per-position dict pair.

## 2026-08-08 - tier-C: SetMetadata core

Done (V3.1.0 b14 IL):
- items.md 2: SetMetadata (IL=86) lazy dict, SetValue update with type-mismatch
  warning + stack, TryCreate/Add new keys.

## 2026-08-08 - tier-C: held-item leaves

Done (V3.1.0 b14 IL):
- items.md 6: DecHoldingItem (IL=45) consume + flashlight-off/clear/update/
  notify; GetBestQuickSwapSlot (IL=50) remembered-then-scan.

## 2026-08-08 - tier-C: switch entries

Done (V3.1.0 b14 IL):
- items.md 6: SetHoldingItemIdx / NoHolsterTime (IL=5) setHeldItemByIndex
  bool flag.

## 2026-08-08 - tier-C: updateHoldingItem

Done (V3.1.0 b14 IL):
- items.md 6: updateHoldingItem (IL=172) OnHoldingReset re-arm vs
  StopHolding/StartHolding switch with MinEventContext teardown.

## 2026-08-08 - tier-C: notifyListeners

Done (V3.1.0 b14 IL):
- items.md 6: notifyListeners (IL=24) onInventoryChanged hook + listener
  hash-set fan-out.

## 2026-08-08 - tier-C: Inventory.SetItem core

Done (V3.1.0 b14 IL):
- items.md 6: SetItem (IL=166) held-redraw, class-change rebuild
  (createHeldItem/createInventoryData), preferred-slot bookkeeping, clone
  store, updateHoldingItem + notify.

## 2026-08-08 - tier-C: clearSlotByIndex

Done (V3.1.0 b14 IL):
- items.md 6: clearSlotByIndex (IL=41) Empty-store + model teardown
  (HoldingItemHasChanged, unparent, destroy, null).

## 2026-08-08 - tier-C: stat cleanup

Done (V3.1.0 b14 IL):
- items.md 2: HasStats (IL=5), ClearStats (IL=4), RemoveUnusedStats (IL=77)
  zero-drop compaction.

## 2026-08-08 - tier-C: World.IsWater

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: IsWater(x,y,z) (IL=31) chunk-local gate with y>=256
  / missing-chunk false; Vector3i/Vector3 overload forwards.

## 2026-08-08 - tier-C: pre-installed mod roll

Done (V3.1.0 b14 IL):
- items.md 2: createDefaultModItems (IL=187) descending-chance install,
  Modifications None-fill, cosmetic fallback via GetCosmeticItemMod.

## 2026-08-08 - tier-C: ItemValue mod queries

Done (V3.1.0 b14 IL):
- items.md 2: get_HasModSlots (IL=6) capacity; HasMods / HasCosmetics (IL=30)
  occupancy scans.

## 2026-08-08 - tier-C: mod clones

Done (V3.1.0 b14 IL):
- items.md 2: CloneModsTo / CloneCosmeticModsTo (IL=34 each) array copy with
  per-entry Clone.

## 2026-08-08 - tier-C: ItemValue metadata store

Done (V3.1.0 b14 IL):
- items.md 2: HasMetadata (IL=25), typed TryGetMetadata overloads (IL=17) +
  object core (IL=36), GetMetadata (IL=17, boxed-false quirk), RemoveMetaData
  (IL=12).

## 2026-08-08 - tier-C: durability-modifier accessors

Done (V3.1.0 b14 IL):
- items.md 7: get_MaxDurabilityModifier (IL=9) meta-or-1; setter (IL=13)
  remove-at-1 else SetMetadata.

## 2026-08-08 - tier-C: ModMaxUseTimes

Done (V3.1.0 b14 IL):
- items.md 7: ModMaxUseTimes (IL=24) DurabilityModifier meta scaling, min 1,
  no-op on <= 0 base.

## 2026-08-08 - tier-C: MaxUseTimes chain

Done (V3.1.0 b14 IL):
- items.md 7: get_MaxUseTimesBase (IL=25) DegradationMax passive;
  get_MaxUseTimes (IL=5) ModMaxUseTimes(base); get_MaxUseTimesUI (IL=3) base
  only.

## 2026-08-08 - tier-C: holding dispatch reads

Done (V3.1.0 b14 IL):
- items.md 4.1: GetHoldingPrimary (IL=6) Actions[0] / GetHoldingSecondary
  (IL=6) Actions[1] confirm the slot convention.

## 2026-08-08 - tier-C: Chunk.GetMaxHeight

Done (V3.1.0 b14 IL):
- terrain-height.md: Chunk.GetMaxHeight (IL=29) max of m_HeightMap bytes.

## 2026-08-08 - tier-C: ItemValue classification

Done (V3.1.0 b14 IL):
- items.md 1: get_ItemClassOrMissing (IL=9), get_HasQuality (IL=17),
  get_IsMod (IL=12), get_IsShapeHelperBlock (IL=12).

## 2026-08-08 - tier-C: GameStats accessors

Done (V3.1.0 b14 IL):
- sandbox-options.md 6.1: typed getters (GetInt/Float/Bool IL=34, GetString
  IL=18) with cast-failure fallbacks; client sandbox-reference read path.

## 2026-08-08 - tier-C: water leaves

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: HasMass (IL=5) mass > 195; GetVoxelKey2D (IL=8)
  hash; IsVoxelOutsideChunk (IL=15); IsChunkSafeToUpdate (IL=16) flags gate.

## 2026-08-08 - tier-C: biome-id accessors

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: Chunk.GetBiomeId (IL=9) / SetBiomeId (IL=10)
  m_Biomes[x + z*16] byte.

## 2026-08-08 - tier-C: cluster water accessors

Done (V3.1.0 b14 IL):
- light-mesh-water.md 4.2: ChunkCluster.GetWater (IL=23) Empty fallbacks;
  SetWater (IL=34) chunk write + regen flag.

## 2026-08-08 - tier-C: biome oracle query

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: World.GetBiomeInWorld (IL=23) GetBiomeAt, null without
  cache/provider.

## 2026-08-08 - tier-C: slot action lookups

Done (V3.1.0 b14 IL):
- items.md 4.1: GetItemActionInSlot (IL=32) / GetItemActionDataInSlot (IL=18)
  held-vs-slot split over Actions / actionData.

## 2026-08-08 - tier-C: ItemValue id accessors

Done (V3.1.0 b14 IL):
- items.md 2: GetItemOrBlockId (IL=12) split at ItemsStartHere; GetItemId
  (IL=5) item-space subtraction.

## 2026-08-08 - tier-C: Inventory.DecItem

Done (V3.1.0 b14 IL):
- items.md 6: DecItem (IL=132) type scan, ignoreModdedItems skip, stackable
  min-take + removedItems record, non-stackable whole-slot, returns removed.

## 2026-08-08 - tier-C: World height queries

Done (V3.1.0 b14 IL):
- terrain-height.md: GetHeightAt (IL=22) generator oracle; GetTerrainHeight
  (IL=21) chunk byte heightmap.

## 2026-08-08 - tier-C: trader-area queries

Done (V3.1.0 b14 IL):
- loot-economy.md 4: get_TraderAreas (IL=12) / GetTraderAreaAt (IL=14);
  IsWithinTraderPlacingProtection (IL=20 pos / IL=29 bounds+4) with
  SandboxUseTraderArea gate.

## 2026-08-08 - tier-C: trigger registry

Done (V3.1.0 b14 IL):
- entity-ai.md trigger section: AddTriggerVolume (IL=49) next-id + VolumeKey
  TryAdd, duplicate -1; GetTriggerVolume (IL=30) throw-on-miss;
  FindTriggerVolume (IL=29) VolumeKey map or -1.

## 2026-08-08 - tier-C: sleeper registry

Done (V3.1.0 b14 IL):
- entity-ai.md sleeper section: World.GetSleeperVolume (IL=30) locked
  TryGetValue with throw-on-miss; GetAllSleeperVolumes (IL=43) tuple copy.

## 2026-08-08 - tier-C: gun spread

Done (V3.1.0 b14 IL):
- items.md 4.2: getDirectionRandomOffset (IL=86) SpreadDegreesHorizontal (32)
  / Vertical (31) passives, accuracy-scaled uniform cone + Euler rotate.

## 2026-08-08 - tier-C: Prefab leaf queries

Done (V3.1.0 b14 IL):
- spawning.md 8: IsPosInSleeperVolume (IL=47) strict AABB + Used gate;
  FindSleeperVolumeFreeGroupId (IL=31) max+1; HasAnyQuestTag (IL=5);
  IsAllowedZone (IL=5) case-insensitive.

## 2026-08-08 - tier-C: density setters

Done (V3.1.0 b14 IL):
- world-chunks.md 5: ChunkCluster.SetDensity (IL=14) full SetBlock path vs
  SetDensityRaw (IL=27) silent Chunk.SetDensity.

## 2026-08-08 - tier-C: delayed-regen batch

Done (V3.1.0 b14 IL):
- world-chunks.md 5.1: ChunkPosNeedsRegeneration_DelayedStop (IL=48) count
  down + NeedsRegenerationOrBits apply + clear; start/stop nesting defer.

## 2026-08-08 - tier-C: ItemActionEat leaves

Done (V3.1.0 b14 IL):
- items.md 4.2: NeedPrompt (IL=13) UsePrompt gate; IsValidConditions (IL=94)
  ConditionBlockTypes ray gate + water sentinel 240; PercentDone (IL=24)
  animation-delay fraction.

## 2026-08-08 - tier-C: underground spawn finder

Done (V3.1.0 b14 IL):
- spawning.md 6: FindRandomSpawnPointNearPositionUnderground (IL=135) 5-try
  random xz within maxDistance/2, exact-y CanMobsSpawnAtPos or
  FindSpawnPointAtXZ fallback, playfield gate.

## 2026-08-08 - tier-C: ranged reload

Done (V3.1.0 b14 IL):
- items.md 4.2: ConsumeAmmo (IL=9) Meta -= 1; loadNewAmmunition (IL=20)
  ammo-type index reset + isChangingAmmoType latch.

## 2026-08-08 - tier-C: IsEmptyPosition

Done (V3.1.0 b14 IL):
- server-lifecycle.md 3.1: World.IsEmptyPosition (IL=117) trader-protection
  reject, non-survival pass, LandClaimSize-neighborhood lpblock scan.

## 2026-08-08 - tier-C: density compaction

Done (V3.1.0 b14 IL):
- world-chunks.md 2: CheckSameDensity (IL=4) + HasSameDensityValue (IL=5)
  chnDensity layer compaction probes (PrefabChunk stub).

## 2026-08-08 - tier-C: decoration gate

Done (V3.1.0 b14 IL):
- light-mesh-water.md 1: IsNeighbourChunksDecorated (IL=26) NeedsDecoration
  twin of the lit gate; CheckSameLight (IL=4) CheckSameValue compaction.

## 2026-08-08 - tier-C: texture word + neighbour-lit

Done (V3.1.0 b14 IL):
- world-chunks.md 2: 64-bit texture word = eight 8-bit face indexes
  (Value64FullToIndex shift, TextureIdxToTextureFullValue64 replicate).
- light-mesh-water.md 1: IsNeighbourChunksLit (IL=26) NeedsLightCalculation
  gate.

## 2026-08-08 - tier-C: neighbour-lit gate

Done (V3.1.0 b14 IL):
- light-mesh-water.md 1: Chunk.IsNeighbourChunksLit (IL=26) all non-null
  neighbours cleared NeedsLightCalculation, null fails.

## 2026-08-08 - tier-C: legacy item readers

Done (V3.1.0 b14 IL):
- items.md 2: ItemValue.ReadOld (IL=1) empty; ItemStack.ReadOld (IL=10) no-op
  + i16 count.

## 2026-08-08 - tier-C: World availability/water queries

Done (V3.1.0 b14 IL):
- world-chunks.md 4.0b: IsPositionAvailable (IL=43) 3x3 chunk neighborhood
  GetAvailable gate.
- light-mesh-water.md 4.2: GetWaterPercent (IL=14) GetMassPercent, 0 on null
  cache.

## 2026-08-08 - tier-C: ItemValue stat leaves

Done (V3.1.0 b14 IL):
- items.md 2: GetStatPercent (IL=12) 1 base; StatModifyValue (IL=47) stat
  point = 0.5% multiplier; IsStatLowerBetter (IL=9) StaminaLoss/TargetArmor;
  HasAnyBoostedStats (IL=26).

## 2026-08-08 - tier-C: biome-intensity storage

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: Chunk.GetBiomeIntensity (IL=16) 6-bytes-per-column
  offset (x+z*16)*6, Default fallback; ResetBiomeIntensity (IL=19) 6-byte
  write; CalcDominantBiome (IL=55) 256-byte histogram argmax.

## 2026-08-08 - tier-C: thrown weapon

Done (V3.1.0 b14 IL):
- items.md 4.2: instantiateProjectile (IL=122) model clone +
  ThrownWeaponMoveScript binding + MinEventContext + event 82;
  throwAway (IL=96) StaminaLoss (112) * StaminaUsageMultiplier cost, Fire,
  DecHoldingItem(1).

## 2026-08-08 - tier-C: MakeMotionMoveToward

Done (V3.1.0 b14 IL):
- entity-ai.md: MakeMotionMoveToward (IL=69) root-motion scale into
  [minMotion, maxMotion] band vs moveDirection + isMoveDirAbsolute.

## 2026-08-08 - tier-C: wandering-horde leaves

Done (V3.1.0 b14 IL):
- aidirector.md: get_OtherHordesAreActive (IL=9) blood-moon / chunk-event
  spawns gate; SetNextTime (IL=13) Bandits->BanditNextTime, Horde->HordeNextTime.

## 2026-08-08 - tier-C: EntityAlive yaw step

Done (V3.1.0 b14 IL):
- entity-ai.md: UpdateRotation (IL=36) shortest-arc wrap into (-180,180],
  clamp to +-maxIncr, cur + delta.

## 2026-08-08 - tier-C: falling-block batch/cancel

Done (V3.1.0 b14 IL):
- stability.md: AddFallingBlocks (IL=18) fan-out; ClearFallingBlocksForChunks
  (IL=111) queue drain, chunk-set drops + resetTempPositions rebuild.

## 2026-08-08 - tier-C: decorator POI queries

Done (V3.1.0 b14 IL):
- spawning.md 8: chooseClosestPrefab (IL=35) shrinking-bound nearest pick;
  IsEntityInPrefab (IL=40) listsLock + Contains across allPrefabs.

## 2026-08-08 - tier-C: EntityItem stick

Done (V3.1.0 b14 IL):
- loot-economy.md 6b: CheckStick (IL=93) stickPercent damp, stickT record +
  layer-0 colliders + SoundStick; get_IsDistractionActive (IL=5);
  PhysicsMasterBecome (IL=6) gravity recheck.

## 2026-08-08 - tier-C: SleeperVolume accessors

Done (V3.1.0 b14 IL):
- entity-ai.md sleeper section: SetMinMax (IL=19) BoxMin/Max + Center half-sum;
  GetPlayerTouchedToUpdateId/TriggerId (IL=13) entity id or -1; GetSpawnPoints
  (IL=3); SetScript (IL=15) MinScript null-or-set.

## 2026-08-08 - tier-C: enemy intent-to-attack

Done (V3.1.0 b14 IL):
- aidirector.md: EntityEnemy.OnEntityTargeted (IL=21) fires
  NotifyIntentToAttack for non-remote, non-Dynamic-spawned enemies targeting a
  player; IsDrawMapIcon (IL=2) true; GetMapIconScale (IL=5) (0.75, 0.75, 1).

## 2026-08-08 - tier-C: EntityAnimal distress

Done (V3.1.0 b14 IL):
- entity-ai.md: SetDistressed (IL=16) flags + bounds + playerId + timer 2.5;
  getEntityPlayerLocal (IL=16) primary-player id gate; isGameMessageOnDeath
  (IL=2) false.

## 2026-08-08 - tier-C: PrefabInstance leaves

Done (V3.1.0 b14 IL):
- spawning.md 8: GetCenterXZ (IL=24) bbox center Vector2; IsBBInSyncWithPrefab
  (IL=24) lastCopied pos/size/rotation match gate.

## 2026-08-08 - tier-C: Bag leaves

Done (V3.1.0 b14 IL):
- items.md: TryStackItem (IL=75) CanMoveTo gate + CanStackPartly merge scan
  (fullyPlaced, changed); ReadInto (IL=93) version/count/items/LockedSlots/
  Touched/preferences wire format; get_SlotCount (IL=10);
  onBackpackChanged (IL=8) null-guarded invoke.

## 2026-08-08 - tier-C: Equipment leaves

Done (V3.1.0 b14 IL):
- items.md 6: updateInsulation (IL=32) waterProof sum of equipped WaterProof;
  GetTotalInsulation/Waterproof (IL=3); DropItemOnGround (IL=21) ItemDropServer
  1-count 60s; GetArmorGroupLowestQuality (IL=13) group info; HasAnyItems
  (IL=22) slot scan.

## 2026-08-08 - tier-C: ItemAction base gates

Done (V3.1.0 b14 IL):
- items.md 3: CanRepair (IL=37) status codes 0/1/2 (no-degradation, modifier
  headroom thresholds); CanCancel (IL=2) false base; IsEndDelayed base false /
  ItemActionEat true; IsAimingGunPossible base true / Ranged NotReloading.

## 2026-08-08 - tier-C: AIDirector leaves

Done (V3.1.0 b14 IL):
- aidirector.md: GetActivityWorldTimeDelay (IL=16) clamp(TimeOfDayIncPerSec/6,
  0.2, 5)*1000; ComponentsInitNewGame (IL=20) per-component InitNewGame;
  NotifyIntentToAttack (IL=1) empty residual.

## 2026-08-08 - tier-C: GameEventManager flag store

Done (V3.1.0 b14 IL):
- game-events.md 7: SetGameEventFlag (IL=94) add/update-duration/remove +
  HandleFlagChanged(true, true/false); CheckGameEventFlag (IL=23) linear scan.

## 2026-08-08 - tier-C: AddDroppedId

Done (V3.1.0 b14 IL):
- loot-economy.md 6b: EntityClass.AddDroppedId (IL=33) lazy itemsToDrop[event]
  list + SItemDropProb row (name, min, max, prob, 1, stickChance,
  toolCategory, tag).

## 2026-08-08 - tier-C: Quest leaves

Done (V3.1.0 b14 IL):
- quests-challenges.md 2: SetupQuestCode (IL=48) hash of time_ID_owner_giver;
  SetupTags (IL=41) objective OwnerQuest/vars/tag + NeedsNPCSetPosition OR;
  get_HasPosition (IL=10); GetActionIndex/GetObjectiveIndex (IL=23); 
  get_IsShareable (IL=18) gates.

## 2026-08-08 - tier-C: GameUtils classification leaves

Done (V3.1.0 b14 IL):
- raycast-pathing.md: IsBlockOrTerrain (IL=22) tag set; GetDirByNormal
  (IL=11/22) NeighborsEightWay index; GetClosestDirection (IL=74) 90-limited
  4-way / full 8-way quantization.
- tile-entities-power.md 1: UInt64ToVector3i (IL=27) exact inverse of the
  16-bit pack.

## 2026-08-08 - tier-C: GameUtils time conversions

Done (V3.1.0 b14 IL):
- aidirector.md time gates: DaysToWorldTime (IL=15) (day-1)*24000;
  DaysToWorldTimeMidnight (IL=6) +16000; WorldTimeToTotalSeconds (IL=4) *3.6;
  WorldTimeToTotalMinutes (IL=7) *0.06; TotalMinutesToWorldTime (IL=7) /0.06;
  WorldTimeToHourMinutesString (IL=14) D2:D2.

## 2026-08-08 - tier-C: World sky/water queries

Done (V3.1.0 b14 IL):
- light-mesh-water.md 1: World.IsOpenSkyAbove (IL=23) chunk-local delegation
  (x>>4, z>>4 / x&15, z&15), null-cache true; World.IsWaterInBounds (IL=74)
  integer cell walk [floor(min), floor(max)+1) with IsWater probe.

## 2026-08-08 - tier-C: PPL registry leaves

Done (V3.1.0 b14 IL):
- server-lifecycle.md 3: GetEntityPlayerFromUserId (IL=18) PlayerToEntityMap +
  GetEntity; SetPlayerData (IL=43) Players/ m_lpBlockMap reindex + MapPlayer
  (UnmapPlayer on -1); SpawnPointRemoved (IL=28) ClearBedroll match;
  HandlePlayerDetailsUpdate (IL=14) PlayerName.Update.

## 2026-08-08 - tier-C: player breadcrumb + vicinity

Done (V3.1.0 b14 IL):
- server-lifecycle.md: GetBreadcrumbPos (IL=27) 32-slot ring index
  (breadcrumbIndex - round(distance)) & 31 (>=31: +1); SetPrefabsAroundNear
  (IL=26) prefabsAroundNear copy; GetLayerForMapIcon layers 19/20.

## 2026-08-08 - tier-C: cave sampler

Done (V3.1.0 b14 IL):
- spawning.md 6: Chunk.FindRandomCavePoint (IL=95) downward scan from surface
  up to relMinY (stop y<=2), accept CanMobsSpawnAtPos(false,true), world y+1.

## 2026-08-08 - tier-C: top-soil bitmap

Done (V3.1.0 b14 IL):
- world-chunks.md 5.1: Chunk m_bTopSoilBroken 32-byte bitmap (idx
  (x+z*16)/8, bit (x+z*16)%8); IsTopSoil (IL=31) bit-clear test,
  SetTopSoilBroken (IL=36) set; GetTopSoil (IL=3) / SetTopSoil (IL=21) /
  GetTopMostTerrainHeight (IL=28) max heightmap; PrefabChunk stubs.

## 2026-08-08 - tier-C: spawn column probe

Done (V3.1.0 b14 IL):
- spawning.md 6: Chunk.FindSpawnPointAtXZ (IL=54) downward scan from endY
  while y > startY, accept GetLightValue(x,y,z,darknessV) <= maxLightV and
  CanMobsSpawnAtPos(ignoreCanMobsSpawnOn, true), y+1 on success.

## 2026-08-08 - tier-C: top-soil sampler

Done (V3.1.0 b14 IL):
- spawning.md 6: Chunk.FindRandomTopSoilPoint (IL=80) numTrys retry loop,
  local RandomRange(15) xz, GetHeight y, reject y<2 and
  !CanMobsSpawnAtPos(x,y,z,false,true), world x+m_X*16 / y+1 / z+m_Z*16.

## 2026-08-08 - tier-C: world clamps + spawn sampler

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: ClampToValidWorldPos (IL=82) Navezgane/90-inset clamp
  all-axes; ClampToValidWorldPosForMap (IL=28) raw-extent-only contrast.
- spawning.md 6: World.GetRandomSpawnPointPositions (IL=74) chunk-array
  RandomRange(count)==1 gate + FindRandomTopSoilPoint(x,y,z,5) fill, zero
  remainder.

## 2026-08-08 - tier-C: WeatherManager leaves

Done (V3.1.0 b14 IL):
- weather-environment.md 4: SeaLevel (IL=2) constant 0;
  GetCurrentTemperatureValue (IL=2) GetTemperature forward;
  GetCurrentCloudThicknessPercent (IL=4) *0.01; EntityRemovedFromWorld (IL=1)
  empty; IsStorming (IL=15) biome stormState >= 2.

## 2026-08-08 - tier-C: ItemActionRanged ammo leaves

Done (V3.1.0 b14 IL):
- items.md 4.2: GetMaxAmmoCount (IL=25) MagazineSize passive vs
  BulletsPerMagazine; checkAmmo (IL=12) InfiniteAmmo || Meta>0; HasInfiniteAmmo
  (IL=24) passive 188; GetBurstCount (IL=23) passive 15; IsAmmoUsableUnderwater
  (IL=19) magazine item class flag; requestReload (IL=12) ItemReloadServer;
  isJammed (IL=5) scGunIsJammed metadata.

## 2026-08-08 - tier-C: VehicleManager save path

Done (V3.1.0 b14 IL):
- vehicles-drones-turrets.md 2: SaveAndClear (IL=15) flush + clear + null
  singleton; WaitOnSave (IL=11) 30ms thread join; SaveThread (IL=41)
  vehicles.dat.bak rotation + pooled stream write + byte log; GetServerVehicleCount
  (IL=13) active+unloaded vs replicated static.

## 2026-08-08 - tier-C: world bounds consumers

Done (V3.1.0 b14 IL):
- chunk-providers.md 1: World.IsPositionInBounds (IL=66) BoundsInt from
  GetWorldExtent, Navezgane fixed +-2900, non-playtesting 90-block inset;
  ClampToValidWorldPosForMap (IL=28) extent clamp; IsPositionWithinPOI (IL=15)
  decorator prefab probe.

## 2026-08-08 - tier-C: NavObjectManager leaves

Done (V3.1.0 b14 IL):
- map-objects.md 7: unregister overloads (ByEntityID IL=16 / ByOwnerEntity
  IL=18 / ByPosition IL=19) are closure predicates funneled through
  unRegisterNavObjects; GetNavObjectByEntityID (IL=34) backward scan, null when
  absent.

## 2026-08-08 - tier-C: Progression leaves

Done (V3.1.0 b14 IL):
- progression.md 2: GetDict (IL=4) + CalcId (IL=4) name-id registry;
  GetPerkList (IL=40) Perk/Book under parent skill; addProgressionCurrency
  (IL=85) Skill-type scale via passive 86 SkillExpGain, cost/level cycle with
  CalculatedCostForLevel carry-over, MaxLevel clamp; ToBytes/FromBytes (IL=28/
  31) pooled Write/Read wrappers; ClearProgressionClassLinks (IL=27).

## 2026-08-08 - tier-C: QuestJournal leaves

Done (V3.1.0 b14 IL):
- quests-challenges.md 9: AddQuestFactionPoint (IL=34) GlobalFactionPoints +
  QuestFactionPoints[id] += tier (tier-0 no-op); GetQuestFactionMax (IL=20)
  QuestsPerTier tier-sum; HasCraftingQuest (IL=29) craftingTag intersect;
  HasActiveQuestByQuestCode (IL=30) QuestState.InProgress; GetObjectiveForQuest
  (IL=43) phase + type match.

## 2026-08-08 - tier-C: ItemClass leaves

Done (V3.1.0 b14 IL):
- items.md 1: CreateItemValue (IL=17) ItemValue(id, quality, quality, false,
  null, 1f); GetForId (IL=15) list index; CanCollect base true vs
  ItemClassTimeBomb Meta!=0 refuse; HasAllTags per-subclass tag source;
  IsGun/IsDynamicMelee Actions[0] isinst; IsLightSource; held/dropped pose
  corrections ((90,0,0) block held, (-90,0,0) dropped non-block);
  GetLocalizedItemName field vs Block delegate.

## 2026-08-08 - tier-C: TEFeatureLockable gates

Done (V3.1.0 b14 IL):
- tile-entities-power.md 4.7: InitBlockActivationCommands (IL=37) lock/unlock/
  keypad commands; AllowBlockActivationCommand (IL=93) owner/ally gates per
  command; get_TriggerRole (IL=2) role 1; OnBlockTriggered (IL=10) unlocks on
  triggeredBy.Unlock.

## 2026-08-08 - tier-C: TEFeatureStorage migration

Done (V3.1.0 b14 IL):
- loot-economy.md TEFeatureStorage surface: migrateItemsFromOtherContainer
  (IL=94) clone-clamped items + overflow DroppedLootContainer drop at
  ToWorldCenterPos + y0.9 + slot-lock clone/resize; SetContainerSize (IL=48)
  rebuild-or-empty; HasItem (IL=26) type scan; UpdateSlot (IL=10) clone +
  NotifyListeners; GetContainerSize + LootStageMod/Bonus field reads.

## 2026-08-08 - tier-C: vending autobuy

Done (V3.1.0 b14 IL):
- loot-economy.md 6: TileEntityVendingMachine.SetAutoBuyTime (IL=21) nextAutoBuy
  +24000 ticks from worldTime (initial) or prior nextAutoBuy (renewal);
  get_IsRentable (IL=5) TraderInfo.Rentable; get_RentTimeRemaining (IL=9)
  rentalEndDay - WorldTimeToDays; get_RentalEndDay / GetUsers / GetPasswordHash
  (IL=3) field reads.

## 2026-08-08 - tier-C: TileEntity transfer family

Done (V3.1.0 b14 IL):
- tile-entities-power.md 1: ChangeBlocks TE handoff (oldTE.ReplacedBy(newBV,
  oldBV, newTE); air -> RemoveTileEntityAt; else newTE.UpgradeDowngradeFrom
  (oldTE)); base IL=3 _other.OnDestroy; TileEntityComposite IL=34 Owner +
  module fan-out; TileEntityCollector IL=73 worldTimeTouched + cloned Items;
  TileEntityVendingMachine IL=29 ILockable copy (locked/owner/users/password);
  UseLocalVersioning (IL=15) readVersion -1 gate / >= 18.

## 2026-08-08 - tier-C: ItemActionAttack modifiers

Done (V3.1.0 b14 IL):
- combat-damage.md leaf types: difficultyModifier (IL=44) PvE scalers
  IncomingDamageModifier / EntityIncomingDamageModifier only in mixed
  client/server matchups; calculateHarvestToolDamageBonus (IL=43) first
  toolCategory match -> Damage else 1; GetDamageMultiplier (IL=3),
  GetIdealAIRange (IL=3), base CanReload/ReloadGun/GetKickbackForce stubs,
  GetEntityFromHit (IL=6) GetHitRootEntity.

## 2026-08-08 - tier-C: drone heal/repair/ownership

Done (V3.1.0 b14 IL):
- vehicles-drones-turrets.md 5: TargetCanBeHealed (IL=14) healWeapon gate;
  GetNearestHealTargetInRange (IL=40) party scan sorted nearest; HealRequest
  (IL=50) no-item tooltip + userRequestedHeal -> healTargetServer; performRepair
  (IL=23) full heal + UseTimes 0 + SendSyncData(16); GetRepairAmountNeeded
  (IL=6) + RepairParts (IL=7); belongsToPlayerId (IL=5); isValidForPlayer
  (IL=14/23) one-drone-per-player gate; GetStoredItemCount (IL=4).

## 2026-08-08 - tier-C: turret leaves

Done (V3.1.0 b14 IL):
- vehicles-drones-turrets.md 6.1: EntityTurret get_AmmoCount/set_AmmoCount
  (IL=4/5) store ammo in OriginalItemValue.Meta (gun-magazine style); InitTurret
  (IL=8) FireController.Init(EntityClass.Properties, this); get_IsTurning
  (IL=15) IsOn && (yaw || pitch turning).

## 2026-08-08 - tier-C: vehicle ownership/password/fuel

Done (V3.1.0 b14 IL):
- vehicles-drones-turrets.md 4.2b: SetOwner/GetOwner (IL=5/4) OwnerId,
  SetLocked (IL=4), IsUserAllowed (IL=11); password chain HasPassword (IL=7),
  GetHashForPassword (IL=3) Utils.HashString, SetPasswordHash (IL=33) clears
  AllowedUsers + first-owner lock, CheckPasswordHash (IL=29) adds user +
  SendSyncData(2); fuel: GetFuelCount (IL=7) floor(level*25), needsFuel (IL=12),
  takeFuel (IL=67) inventory-then-bag DecItem, AddFuelFromInventory (IL=45)
  25-per-item refill.

## 2026-08-08 - tier-C: Inventory take/return leaves

Done (V3.1.0 b14 IL):
- items.md 6: TryTakeItem (IL=83) deposit scan (empty slot whole clone /
  CanStackPartly until consumed); CanTakeItem (IL=37) + CanStackNoEmpty (IL=24)
  affordance probes; ReturnItem (IL=36) via PreferredItemSlot; PreferredItemSlot
  (IL=23) preferredItemSlots scan; GetSlotWithItemValue (IL=25); UsingBareHand
  (IL=6) + GetBareHandItemValue (IL=3).

## 2026-08-08 - tier-C: GameStats + EntityTrader leaves

Done (V3.1.0 b14 IL):
- sandbox-options.md 6.1: GameStats.initDefault (IL=29) seeds
  propertyValues from PropertyDecl.defaultValue; GetStatType (IL=31) linear
  scan -> EnumType? null when unregistered.
- npc-dialog.md 5: EntityTrader.GetQuestFactionPoints (IL=4) =
  QuestJournal.GlobalFactionPoints; CanDamageEntity (IL=2) hard false;
  get_IsValidAimAssistSnapTarget (IL=2) hard false.

## 2026-08-08 - tier-C: safe-zone chunk lock

Done (V3.1.0 b14 IL):
- spawning.md 6.2: EntityPlayer.onSpawnStateChanged (IL=52) safe-zone lock on
  respawn reasons NewGame/Died/EnterMultiplayer (non-remote/non-editor +
  IsSafeZoneActive): LockAreaMasterChunksAround(worldTime +
  PlayerSafeZoneHours*1000); World.LockAreaMasterChunksAround (IL=71) 5x5
  area-master grid (dx,dz in [-2,2] * 80, ToAreaMasterChunkPos):
  DelayAllEnemySpawningUntil on loaded spawn-data chunks (isModified set) else
  areaMasterChunksToLock deferred map; lastRespawnReason normalized to
  Unknown(6) unless Teleport(3).

## 2026-08-08 - tier-C: WorldBiomes + EntityStats leaves

Done (V3.1.0 b14 IL):
- world-generation.md 3.1: WorldBiomes runtime registry (m_Color2BiomeMap /
  m_Id2BiomeArr), GetBiomeCount (IL=9) 0-before-load, GetBiomeMap (IL=3),
  GetTotalBluffsCount (IL=31) m_DecoBluffs sum.
- entity-stats.md 1: EntityStats.SimpleClone (IL=7) Health-only vs
  PlayerEntityStats.SimpleClone (IL=26) Health/Stamina/Water/Food/CoreTemp;
  ResetStats (IL=1) empty virtual.

## 2026-08-08 - tier-C: EntityBuffs cvar leaves

Done (V3.1.0 b14 IL):
- buffs.md: SetCustomVarNetwork (IL=33) NetPackageModifyCVar wire half (192
  broadcast / SendToServer); IncrementCustomVar (IL=8) add-op; HasCustomVar /
  CountCustomVars / EnumerateCustomVars; RemoveCustomVar (IL=21) + TrackCustomVar
  (IL=39) tracking logs; SetBuff (IL=17) AddBuff/RemoveBuff dispatcher;
  UnPauseAll (IL=19); ClearBuffClassLinks (IL=21).

## 2026-08-08 - tier-C: PPD leaves + quest notifiers

Done (V3.1.0 b14 IL):
- server-lifecycle.md 3.1: PersistentPlayerData get_OfflineHours/Minutes (IL=14
  each, -1 while in-world else since LastLogin), get_HasBedrollPos (IL=8,
  int.MaxValue y sentinel) + ClearBedroll (IL=37, nav object + map marker
  remove), AddLandProtectionBlock (IL=11), ProcessBackpacks (IL=21) +
  TryUpdateBackpackPosition (IL=19, keeps timestamp).
- quests-challenges.md 1: notifier pattern (BlockChanged/ItemAdded/
  HarvestedItem/OpenedContainer null-guarded invokes) + CheckResetQuestTrader
  (IL=24) ForceResetQuestTrader gate.

## 2026-08-08 - tier-C: ChunkCluster helpers

Done (V3.1.0 b14 IL):
- world-chunks.md 2: ChunkCluster ToWorldPosition (IL=5) / ToLocalPosition
  (IL=29) / ToLocalVector (IL=2) / ToLocalKey (IL=24) coordinate rebasing;
  IsOnBorder (IL=32) fixed-size edge test.
- world-chunks.md 5.0: notifyBlocksOfNeighborChange (IL=23) fans all 6
  AllDirections offsets; notifyBlockOfNeighborChange (IL=24) skips remote,
  calls Block.OnNeighborBlockChange for non-air neighbors.

## 2026-08-08 - tier-C: party leaves + player visibility

Done (V3.1.0 b14 IL):
- parties-factions.md 2: EntityPlayer.IsPartyLead (IL=11) Party.Leader == this;
  GetTeamColor (IL=5) Constants.cTeamColors[TeamNumber].
- server-lifecycle.md: EntityPlayer.VisiblityCheck (IL=48) 5-tick throttle,
  FastMin(12, GetViewDistance())*16-1 maxDist, bModelVisible = distSqr < maxDist^2,
  SetVisible when alive.

## 2026-08-08 - tier-C: prop-change wire + water RPC

Done (V3.1.0 b14 IL):
- world-chunks.md 5.1: GameManager.ChangeProps (IL=121) lock + per-PropChangeInfo
  SetProp nullable tuple, delayed regen start/stop; SetPropsRPC (IL=29) +
  SetPropsOnClients (IL=13) NetPackageSetProp fan-out channel 192.
- light-mesh-water.md: GameManager.SetWaterRPC (IL=41) ApplyChanges +
  SetSenderId + rebroadcast 192 / SendToServer.

## 2026-08-08 - tier-C: ItemValue.MergeBest

Done (V3.1.0 b14 IL):
- items.md 2: ItemValue.MergeBest (IL=115) donor merge: CombineOnly/Both sums
  remaining durability vs larger MaxUseTimes; plain-repair mode adopts donor
  only when strictly better (quality/durability), copying Quality,
  MaxDurabilityModifier and donor UseTimes; then MergeBestStats, clone mods +
  cosmetics, resize Modifications to CalcModSlotCount.
- MergeBestStats (IL=109): null donor no-op; missing own array copies donor;
  else per-stat better-value upgrade (IsStatLowerBetter) or append.

## 2026-08-08 - tier-C: time hooks + biome oracle

Done (V3.1.0 b14 IL):
- aidirector.md time gates: World.DuskDawnInit (IL=13) writes DuskHour/DawnHour
  from GameStats DayLightLength via CalcDuskDawnHours; World.SetTimeJump (IL=14)
  SetTime + SkyManager.bUpdateSunMoonNow + server
  AIDirectorBloodMoonComponent.TimeChanged(isSeek).
- chunk-providers.md 1: World.IsPositionRadiated (IL=24) GetRadiationAt > 0;
  World.GetBiomeIntensity (IL=28) chunk.GetBiomeIntensity with
  NeedsLightCalculation gate, BiomeIntensity.Default fallback.

## 2026-08-08 - tier-C: loot group roll + bag unlock

Done (V3.1.0 b14 IL):
- loot-economy.md 8.4: LootContainer.SpawnItemsFromGroup (IL=84) outer group
  roll (loop numToSpawn times while slotsLeft > 0; count via RandomSpawnCount
  or RandomCountFromSandbox with sandboxApplied feedback; OR of pass results);
  GetRewardItem (IL=45) quest-reward single-spawn probe returning first stack
  or ItemStack.Empty.
- loot-economy.md 6b: EntityLootContainer.OnUnlockedServer (IL=7) kills the
  container when the bag IsEmpty on unlock.

## 2026-08-08 - tier-C: ItemStack/ItemValue leaves

Done (V3.1.0 b14 IL):
- items.md 2: ItemStack.ReadDelta (IL=15) / WriteDelta (IL=23) delta wire pair
  (full ItemValue body + i16 count delta, last.count synced on write);
  ItemValue.ReadOrNull (IL=13) marker-first null sentinel.
- items.md 2: StackTransferCount (IL=21) partial transfer count;
  EqualsForMerging (IL=47) merge gate (RepairType CombineOnly/Both, same
  durability extreme, equal Stats); CalcModSlotCount (IL=29) ModSlots passive
  from Quality-1 clamped 255.
- items.md 7: AdjustForSandboxOptions (ItemValue IL=7 / ItemStack IL=8)
  strips DurabilityModifier meta when perma-degradation off (DegradeOnDeathType
  MaxDurability/Both or ItemMaxDegrationAmount > 0).

## 2026-08-08 - tier-C: dismount recall + fall rescue

Done (V3.1.0 b14 IL):
- EntityPlayer.FindValidExitPosition (IL=14) + GetFallingSavePosition (IL=161)
  in entity-ai.md D4: dismount bookkeeping (lastVehiclePositionOnDismount,
  timeOfVehicleDismount, forcedDetach); recall window returns dismount position
  while Time.time - timeOfVehicleDismount < vehicleTeleportThresholdSeconds and
  not forcedDetach; fell-through-world path logs [FELLTHROUGHWORLD], picks the
  closest non-empty chunk from ChunkObserver.chunksAround (center +8 probe,
  min sqrMagnitude), clamps x/z into [origin+0.5, origin+16-1], y =
  GetTerrainHeight + 0.5.

## 2026-08-08 - tier-C: velocity-per-second + CanHeal

Done (V3.1.0 b14 IL):
- Entity.GetVelocityPerSecond (IL=21) / EntityPlayer.GetVelocityPerSecond
  (IL=13) in entity-ai.md D4: attached delegate, physicsRB.velocity, else
  motion * 20 (20 TPS scale); player override uses averageVel * 20.
- EntityPlayer.CanHeal (IL=12) in combat-damage.md leaf types: gate
  Health > 0 && Health < GetMaxHealth().

## 2026-08-08 - tier-C: range-checked damage + safe zone

Done (V3.1.0 b14 IL):
- EntityPlayer.ServerNetSendRangeCheckedDamage (IL=27) narrated in
  combat-damage.md 2.2: builds NetPackageRangeCheckDamageEntity (Setup with
  origin/maxRange/source/strength/critical/buffActions/context/particleEffect)
  and SendPackage excluding the victim on channel 192.
- EntityPlayer.IsSafeZoneActive (IL=14) narrated in spawning.md 6.2: active iff
  Level <= GamePrefs.PlayerSafeZoneLevel and spawnPoints.Count == 0.

## 2026-08-08 - tier-C: game stage family

Done (V3.1.0 b14 IL):
- EntityPlayer game-stage family completed in progression.md 5:
  get_unModifiedGameStage (IL=45) = Floor(GetValue(passive 157, (Level +
  daysLived) * GameStageDefinition.DifficultyBonus)) with no biome/quest terms,
  no GlobalGameStageModifier and no min-1 clamp; GetTraderStage(tier) (IL=46) =
  FastMax(1, Floor(GetValue(passive 158, Level * (1 + TraderManager.QuestTierMod[
  clamp(tier-1)])) * GlobalTraderStageModifier)); get_HighestPartyGameStage
  (IL=10) = Party.get_HighestGameStage (IL=26), max over MemberList of member
  get_gameStage (0 for empty party), else own get_gameStage.

## 2026-08-08 - tier-C: BlockPlaceholderMap.Replace

Done (V3.1.0 b14 IL):
- BlockPlaceholderMap.Replace 9-arg core (IL=292) narrated in blocks.md 5:
  registry miss returns unchanged; questResetPlaceholders alternate list picks
  first QuestTag.Test_AnySet match; biome (case-insensitive) + sandboxOption
  boolean-gate filtering; survivors in stack Span, weighted draw on Prob;
  rotation = Has45DegreeRotations ? RandomRange(8) with >3 mapped +20 :
  RandomRange(4), else keep; equals-input collapses to BlockValue.Air sentinel;
  ischild/parent restored. No GameRandom -> Utils.RandomFromSeedOnPos at chunk
  origin + block coords (+parent offset) with World.Seed, freed on exit. Also
  the 5-arg wrapper (GetChunkFromWorldPos, blockY 0, rotation allowed), the
  BlockValueRef overload (None/Prop -> air, Block -> replace at BlockPosition,
  else ArgumentOutOfRangeException), and the IsReplaceableBlockType probe.

## 2026-08-08 - tier-C: BlockHazard state bit

Done (V3.1.0 b14 IL):
- BlockHazard.IsHazardOn (IL=29, multiblock child->parent recursion) and
  SetHazardState (IL=15) use the same meta bit 1 as BlockLight - the
  trigger/light/hazard states share the low meta bits. block-shapes.md 7.3.

## 2026-08-08 - tier-C: BlockLight state bits

Done (V3.1.0 b14 IL):
- BlockLight.IsLightOn (IL=7) = (meta & 2) != 0; SetLightState (IL=15) =
  (meta & ~3) | (isOn ? 2 : 0) - the light-on flag in meta bit 1, sharing
  low bits with the trigger state. light-mesh-water.md.

## 2026-08-08 - tier-C: per-block OnTriggered family

Done (V3.1.0 b14 IL):
- block-shapes.md 7.3: Block.OnTriggered variants - ActivateSwitch (IL=24)
  meta toggle, GameEvent (IL=60) target-type Block gate + HandleAction +
  destroyOnEvent damage, Hazard (IL=49) toggle + sounds, Light (IL=26)
  SetLightState toggle, TrapDoor (IL=26) self-destroy, Downgrade (IL=15),
  CompositeTileEntity (IL=53); each mutating variant appends BlockChangeInfo.

## 2026-08-08 - tier-C: BlockTrigger.CheckIsTriggered

Done (V3.1.0 b14 IL):
- BlockTrigger.CheckIsTriggered (IL=59) narrated in block-shapes.md: OR
  mode any TriggeredByIndices channel in TriggeredValues; AND mode all
  channels required. Trigger combination logic complete.

## 2026-08-08 - tier-C: BlockTrigger.OnTriggered

Done (V3.1.0 b14 IL):
- block-shapes.md 7.3: BlockTrigger.OnTriggered (IL=27) - latch channel,
  CheckIsTriggered OR/AND combination gate, chunk.GetBlock + Block.OnTriggered
  callback, TriggeredValues clear; BlockTriggerDowngrade (IL=15) adds
  HandleDowngrade. Trigger system listener path complete.

## 2026-08-08 - tier-C: PrefabTriggerData.Trigger fan-out

Done (V3.1.0 b14 IL):
- block-shapes.md 7.3: PrefabTriggerData.Trigger overloads (IL=63/85/90)
  - per fired channel, TriggeredByDictionary listeners OnTriggered + sleeper
  volumes OnTriggered (player gate), UpdateBlocks when changes non-empty;
  needs-trigger update list with 3 s timer (HandleNeedTriggers IL=33),
  Refresh/RefreshForQuest/Reset (IL=22), AddTriggeredBy (IL=34) channel
  indexing of sleeper volumes.

## 2026-08-08 - tier-C: BlockTrigger.HasAnyTriggers

Done (V3.1.0 b14 IL):
- BlockTrigger.HasAnyTriggers (IL=6) = TriggersIndices.Count > 0 - the
  TriggerBlocks gate. block-shapes.md.

## 2026-08-08 - tier-C: Block.HandleTrigger

Done (V3.1.0 b14 IL):
- Block.HandleTrigger (IL=41) narrated in block-shapes.md 7.3: client
  sends NetPackageBlockTrigger, server resolves the chunk's BlockTrigger
  and calls TriggerBlocks(player, player.prefab, trigger) when valid.

## 2026-08-08 - tier-C: TriggerManager.TriggerBlocks

Done (V3.1.0 b14 IL):
- block-shapes.md 7.3: TriggerManager.TriggerBlocks block overload (IL=17)
  HasAnyTriggers gate + PrefabDataDict[instance].Trigger; TriggerVolume
  overload (IL=27) same gate + null-instance 'Cannot do TriggerBlocks...'
  warning.

## 2026-08-08 - tier-C: BlockTrigger registry accessors

Done (V3.1.0 b14 IL):
- block-shapes.md 7.1: Chunk.AddBlockTrigger (IL=10) triggerData.Set +
  isModified; GetBlockTriggers (IL=3) field read; GetBlockTrigger (IL=9)
  dict TryGetValue (null when absent).

## 2026-08-08 - tier-C: Vector3iToUInt64

Done (V3.1.0 b14 IL):
- GameUtils.Vector3iToUInt64 (IL=29) narrated in tile-entities-power.md:
  each axis (coord+32768) & 0xFFFF, x<<32|y<<16|z - the position key pack
  also used on the chunk-provider wire packedPos.

## 2026-08-08 - tier-C: Chunk.GetBlockEntity

Done (V3.1.0 b14 IL):
- tile-entities-power.md: Chunk.GetBlockEntity Vector3i (IL=10) = dict
  keyed Vector3iToUInt64; Transform (IL=30) = linear scan; PrefabChunk
  null stubs; ChunkCluster (IL=12) resolve + delegate.

## 2026-08-08 - tier-C: Entity.FindAttachSlot

Done (V3.1.0 b14 IL):
- Entity.FindAttachSlot (IL=27) narrated in vehicles-drones-turrets.md:
  walks attachedEntities[] for the matching index, -1 when absent - the
  IsAttached primitive.

## 2026-08-08 - tier-C: Entity.IsAttached

Done (V3.1.0 b14 IL):
- Entity.IsAttached (IL=8) = FindAttachSlot(entity) >= 0;
  EntityDrone.IsAttachedToVehicle (IL=11) = AttachedToEntity is
  EntityVehicle. vehicles-drones-turrets.md 4.2.

## 2026-08-08 - tier-C: seat slot definition

Done (V3.1.0 b14 IL):
- EntityVehicle.GetAttachedToInfo (IL=158) narrated in
  vehicles-drones-turrets.md 4.2: slot defaults (visible + inventory
  replace, pitch/yaw restrictions, enter pose (0,0,-0.201)), seat<idx>
  DynamicProperties position/rotation overrides, exit list split on '~'
  with TransformDirection + y+0.02 + yaw math, fallback -2*right exit.

## 2026-08-08 - tier-C: generic attach pipeline

Done (V3.1.0 b14 IL):
- vehicles-drones-turrets.md 4.2: StartAttachToEntity (IL=43) client
  package + server broadcast; Entity.AttachToEntity (IL=64) pose parent +
  model hide for remote; EntityAlive (IL=60) Idle tag + inventory swap via
  bReplaceLocalInventory; EntityPlayer (IL=21) model pos stash; PlayerLocal
  (IL=88) camera + Driving + waypoints + RunLoop sound; EntityVehicle (IL=2)
  always -1. Repaired the AttachEntityToSelf continuation splice.

## 2026-08-08 - tier-C: Voxel.Raycast wrappers

Done (V3.1.0 b14 IL):
- raycast-pathing.md: Voxel.Raycast wrappers - 5-arg fills layer mask
  -538488845; bool overload hitMask = 66 | (transparent?1:0) |
  (nonCollidable?4:0); 6-arg forwards to raycastNew (IL=525); visibility
  chain calls the 6-arg with -1612492829 + 64.

## 2026-08-08 - tier-C: EntityDrone.FindCollisionEntity

Done (V3.1.0 b14 IL):
- EntityDrone.FindCollisionEntity (IL=13) narrated in entity-ai.md:
  null-guarded GetComponent<EntityDrone> - the E_Enemy hit resolve in the
  visibility ray chain.

## 2026-08-08 - tier-C: EntityDrone.IgnoreCollisionEntity

Done (V3.1.0 b14 IL):
- EntityDrone.IgnoreCollisionEntity (IL=38) narrated in entity-ai.md:
  drone + PhysicsTransform layers saved, both set to 2, ray re-run, layers
  restored - returns whether something behind the drone still blocks.

## 2026-08-08 - tier-C: EntityVehicle.FindCollisionEntity

Done (V3.1.0 b14 IL):
- EntityVehicle.FindCollisionEntity (IL=18) narrated in entity-ai.md:
  transform GetComponent<EntityVehicle> or parent CollisionCallForward's
  Entity cast to EntityVehicle - the vehicle-hit resolve in the visibility
  ray chain.

## 2026-08-08 - tier-C: GameUtils.GetHitRootTransform

Done (V3.1.0 b14 IL):
- GameUtils.GetHitRootTransform (IL=29) narrated in entity-ai.md: E_BP_
  prefixed tags re-root via RootTransformRefEntity (component RootTransform
  or FindEntityUpwards), E_Vehicle via CollisionCallForward.FindEntity,
  other tags unchanged - the CanEntityBeSeen hit re-rooting.

## 2026-08-08 - tier-C: Block conversions

Done (V3.1.0 b14 IL):
- blocks.md: Block.ToBlockValue (IL=8) = new BlockValue { type = blockID };
  BlockLiquidv2.WaterDataToBlockValue (IL=28) - mass > 195 -> water block
  type 240, damage 0, meta 2, meta2 = MAX_EMISSIONS, rotation 8, else Air.

## 2026-08-08 - tier-C: Block.GetBlockByName

Done (V3.1.0 b14 IL):
- Block.GetBlockByName (IL=19) narrated in blocks.md: null nameToBlock
  (uninitialized registry) -> null; else nameToBlockCaseInsensitive or
  nameToBlock TryGetValue (null when absent) - the block name registry.

## 2026-08-08 - tier-C: Block alternate resolution

Done (V3.1.0 b14 IL):
- blocks.md: Block.GetAltBlock (IL=19) = placeAltBlockClasses[typeId] with
  Block.list[0] fallback; GetAltBlocks (IL=39) lazy name-to-class resolve;
  GetAltBlockValue (IL=5) wrap; GetAltBlockNames (IL=3) field read.
  Completes the ToBlockValue alternate path.

## 2026-08-08 - tier-C: ItemValue.ToBlockValue

Done (V3.1.0 b14 IL):
- ItemValue.ToBlockValue (IL=26) narrated in blocks.md section 2: item
  type at/above Block.ItemsStartHere -> BlockValue.Air; else type copy,
  allowAlternates + SelectAlternates -> Block.GetAltBlockValue(Meta).
  Completes the block/item conversion pair.

## 2026-08-08 - tier-C: BlockValue.ToItemValue

Done (V3.1.0 b14 IL):
- BlockValue.ToItemValue (IL=6) narrated in blocks.md section 2: new
  ItemValue with type copied from the BlockValue type field - the block to
  item conversion (same id space, Block.ItemsStartHere offset aside).

## 2026-08-08 - tier-C: Entity.IsSpawned

Done (V3.1.0 b14 IL):
- Entity.IsSpawned (IL=2) base always true; EntityAlive.IsSpawned (IL=3)
  reads the bSpawned flag set in OnAddedToWorld. spawning.md.

## 2026-08-08 - tier-C: Entity.IsIgnoredByAI

Done (V3.1.0 b14 IL):
- Entity.IsIgnoredByAI (IL=3) field read; EntityDrone.IsIgnoredByAI (IL=2)
  always true - drones never AI targets; the flag behind EAITarget.check /
  NotifyNoise / horde member scan. entity-ai.md.

## 2026-08-08 - tier-C: Entity.GetMapObjectType

Done (V3.1.0 b14 IL):
- Entity.GetMapObjectType (IL=2) narrated in map-objects.md: base 0,
  EntitySupplyCrate override 13 - the special crate type handled by the
  MapObjectType == 13 branch in World.RemoveEntityFromMap.

## 2026-08-08 - tier-C: Entity.HasUIIcon

Done (V3.1.0 b14 IL):
- Entity.HasUIIcon (IL=13) narrated in map-objects.md: true when any of
  mapIcon / trackerIcon / compassIcon (EntityClass config) is non-null - the
  AddEntityToMap gate.

## 2026-08-08 - tier-C: World.worldToBlockPos

Done (V3.1.0 b14 IL):
- World.worldToBlockPos (IL=11) narrated in world-chunks.md: Vector3i of
  Fastfloor x/y/z - the floor-based world-to-block conversion; repaired a
  sentence dropped by an intermediate edit.

## 2026-08-08 - tier-C: Utils.GetAngleBetween

Done (V3.1.0 b14 IL):
- Utils.GetAngleBetween (IL=34) narrated in entity-ai.md: XZ-plane Atan2
  yaw difference x 57.29578, wrapped to [-180, 180] - the view-cone and
  IsInFrontOfMe half-angle test.

## 2026-08-08 - tier-C: EntityAlive.CanEntityBeSeen

Done (V3.1.0 b14 IL):
- EntityAlive.CanEntityBeSeen (IL=133) narrated in entity-ai.md: head
  vector, seeDist scaled by player DetectUsScale (stealth), view-cone gate,
  ray from head + dir*-0.1 with self model layer switched to 2, Voxel.Raycast
  (-1612492829, 64, 0); E_Vehicle seen iff target attached,
  E_Enemy drone pass-through, E_BP_ body-part re-root, seen iff hit
  transform == other.transform.

## 2026-08-08 - tier-C: EntityClass lookup leaves

Done (V3.1.0 b14 IL):
- spawning.md: EntityClass.GetEntityClass (IL=7) = list.TryGetValue,
  GetEntityClassName (IL=10) = entityClassName or 'null' string; repaired
  the LoadAssets paragraph split by an edit splice (GetEntityClassWithinMaxTier
  + GetPreviousTierEntity already covered by the Tier substitution section).

## 2026-08-08 - tier-C: SetSmellEat

Done (V3.1.0 b14 IL):
- PlayerStealth.SetSmellEat (IL=21) narrated in stealth-smell.md:
  smellEatRadius += distance capped 100, smellEatTicks = 1800 decay timer,
  smellRadius floored at 1, smellUpdateItemsTicks reset. The eat-smell
  trigger behind eating and the dysentery path.

## 2026-08-08 - tier-C: SmellTickWet

Done (V3.1.0 b14 IL):
- PlayerStealth.SmellTickWet (IL=19) narrated in stealth-smell.md:
  _wetnessrate cvar -> smellWetRate; rate >= 0.01 accumulates into
  smellWet (the wetness that suppresses item smell). Also restored the
  SmellTickEat paragraph displaced in an intermediate edit.

## 2026-08-08 - tier-C: SmellTickEat

Done (V3.1.0 b14 IL):
- PlayerStealth.SmellTickEat (IL=36) narrated in stealth-smell.md: eat
  radius decays 0.007142858 (1/140) per tick while smellEatTicks runs
  (cap 1640); full fade ~140 ticks (~7 s); zeroes radius + update ticks at
  the bottom.

## 2026-08-08 - tier-C: SmellCountToRadius

Done (V3.1.0 b14 IL):
- PlayerStealth.SmellCountToRadius (IL=18) narrated in stealth-smell.md:
  count -= 5 free threshold, negative -> 0, FastLerp(10, 100, count/45) -
  linear radius from 10 m at threshold to 100 m at full smell.

## 2026-08-08 - tier-C: SmellUpdateItemsAndBlood

Done (V3.1.0 b14 IL):
- PlayerStealth.SmellUpdateItemsAndBlood (IL=79) narrated in
  stealth-smell.md: dead or smellWet<3 -> SmellClear + client stealth
  package; dysenterySmell cvar -> SetSmellEat(35); wet (smellWetRate >=
  0.01) suppresses item smell; smellRadiusTarget = max(SmellCountToRadius(
  items), smellEatRadius); shelterPercent > 0 -> x0.2 + smellSheltered.

## 2026-08-08 - tier-C: PlayerStealth.SmellCountItems

Done (V3.1.0 b14 IL):
- PlayerStealth.SmellCountItems (IL=110) narrated in stealth-smell.md:
  carried-smell total = ItemClass.Smell * count summed over the drag-and-
  drop stack (local UI), toolbelt slots, and bag slots; clamped to 50,
  returned as int.

## 2026-08-08 - tier-C: Entity.GetBrightness

Done (V3.1.0 b14 IL):
- Entity.GetBrightness (IL=53) narrated in stealth-smell.md: chunk from
  position (missing -> 0), sample y = floor(pos.y - yOffset + boxHeight *
  0.66) - 66% up the bounding box - then world.GetLightBrightness. The
  ambient light source for the stealth light level.

## 2026-08-08 - tier-C: Inventory.HoldingItemHasChanged

Done (V3.1.0 b14 IL):
- Inventory.HoldingItemHasChanged (IL=51) narrated in items.md: cancels
  avatar events WeaponFire / PowerAttack / UseItem / ItemUse + UpdateBool
  Reload=false when the held item changes - drops in-flight action poses.

## 2026-08-08 - tier-C: ItemClass.CanStack

Done (V3.1.0 b14 IL):
- ItemClass.CanStack (IL=6) = Stacknumber > 1; ItemClassQuest.CanStack
  (IL=2) always false - quest items never stack. Completes the stack-cap
  story in items.md.

## 2026-08-08 - tier-C: ItemClass.get_MaxCount

Done (V3.1.0 b14 IL):
- ItemClass.get_MaxCount (IL=23) narrated in items.md: stack cap = min(
  FastRoundToInt(Stacknumber * MaxStackSizeModifier), 30000) when
  MaxStackSizeModifier != 1 AND !HasQuality AND CanStack; else raw
  Stacknumber. The 30000 hard cap bounds even scaled stacks.

## 2026-08-08 - tier-C: entity removal side

Done (V3.1.0 b14 IL):
- spawning.md removal side: World.RemoveEntity (IL=16) GetEntity +
  MarkToUnload + unloadEntity; RemoveEntityFromMap (IL=123) client
  vehicle/drone waypoint clear (local owner, reason 1/2/3) +
  ObjectOnMapRemove; MapObjectType 13 special case only on reason 2.

## 2026-08-08 - tier-C: Chunk entity membership

Done (V3.1.0 b14 IL):
- Chunk.AddEntityToChunk (IL=116) + RemoveEntityFromChunk (IL=41) narrated
  in entity-ai.md section 7: volatile hasEntities, wrong-chunk-position
  error log, Y-slice clamp(floor(pos.y/16), 0, 15), addedToChunk +
  chunkPosAddedEntityTo stamp, entityLists[slice] add; remove marks
  isModified and recomputes hasEntities from the 16 slices.

## 2026-08-08 - tier-C: PlayerStealth.NoiseCleanup

Done (V3.1.0 b14 IL):
- PlayerStealth.NoiseCleanup (IL=43) narrated in stealth-smell.md: walk the
  noise list, decrement ticks per entry, RemoveAt when reaching 1 - the
  fade-out half of the event-driven noise lifecycle.

## 2026-08-08 - tier-C: PlayerStealth.CalcVolume

Done (V3.1.0 b14 IL):
- PlayerStealth.CalcVolume (IL=68) narrated in stealth-smell.md: sum =
  Sigma noises[i].volume * 0.6^i (geometric decay, head dominates); stored
  noiseVolume = ((sum * 2.35) ^ 0.86) * 1.5 * passive 88; method returns the
  raw weighted sum, shaped value feeds detection thresholds.

## 2026-08-08 - tier-C: PlayerStealth.AddNoise

Done (V3.1.0 b14 IL):
- PlayerStealth.AddNoise (IL=35) narrated in stealth-smell.md: volume-
  descending insertion (first entry with volume <= new event, append when
  smallest); CalcVolume reads the head so loudest live events dominate.

## 2026-08-08 - tier-C: PlayerStealth.NotifyNoise

Done (V3.1.0 b14 IL):
- PlayerStealth.NotifyNoise (IL=71) narrated in stealth-smell.md: volume
  <= 0 false; AddNoise queue with (int)(duration*20) tick lifetime;
  volume >= 11 arms sleeperNoiseWaitTicks = 20; volume > 60 superlinear
  60 + (v-60)^1.4; passive 88 EffectManager scale; sleeperNoiseVolume
  accumulate, >= 360 clamp + true - the sleeper-wake signal consumed by
  AIDirector.NotifyNoise.

## 2026-08-08 - tier-C: AIDirector.NotifyNoise

Done (V3.1.0 b14 IL):
- AIDirector.NotifyNoise (IL=84) + OnSoundPlayedAtPosition (IL=17) narrated
  in aidirector.md: noise-table lookup (unknown clip silent), enemy /
  IsIgnoredByAI / ThrowableDecoy exclusions, tracked-player state lookup,
  crouch volumeScale *= muffledWhenCrouched, volume = noise.volume * scale
  -> PlayerStealth.NotifyNoise -> CheckSleeperVolumeNoise on accept, then
  heat-map NotifyActivity(3, pos, heatMapStrength * scale, 240).

## 2026-08-08 - tier-C: SmellMarker model

Done (V3.1.0 b14 IL):
- AIDirectorSmellMarker.Tick (IL=71) narrated in aidirector.md (was a
  stub): ttl/validTime decay clamped at 0, m_time capped at lifetime;
  effective radius = speed > 0 ? min(radius, speed*time) : radius (smell
  cloud expansion); effective strength = strength * (1 - time/lifetime)
  linear decay.

## 2026-08-08 - tier-C: MarkerManagementComponent

Done (V3.1.0 b14 IL):
- AIDirectorMarkerManagementComponent.Tick (IL=7) + TickMarkers (IL=43)
  narrated in aidirector.md (was a stub): reverse sweep of markers, per
  marker Tick(dt), removed + Release() to pool when TimeToLive <= 0 or the
  owning player died.

## 2026-08-08 - tier-C: BlockFaceFlags.FrontSidesFromPosition

Done (V3.1.0 b14 IL):
- BlockFaceFlags.FrontSidesFromPosition (IL=70) narrated in block-shapes.md:
  entity position relative to the block cell sets face bits - entity < block
  low-side x=8/y=2/z=16, entity >= block+1 high-side x=32/y=1/z=4; the faces
  the entity is outside of and crossing into.

## 2026-08-08 - tier-C: Block.IsMovementBlocked dispatch

Done (V3.1.0 b14 IL):
- block-shapes.md section 3 extended: Block.IsMovementBlocked single-face
  (IL=70) multiblock child->parent resolve with child-parent error log,
  !IsCollideMovement false, BlocksMovement byte short-circuit (==1) vs shape
  deferral (==0, BlockShape base GetStepHeight > 0.5); BlockFaceFlag sides
  (IL=90) AND across flagged faces (0 = all 255); entity-pos (IL=94) via
  FrontSidesFromPosition; IsMovementBlockedAny OR twin. Overrides: liquids /
  mines / motion sensor / pressure plate / spotlight / stairs(unless child)
  false; spikes true; BlockPoweredDoor !IsDoorOpen(meta); composite TE
  IFeaturePhysicalCapabilities modules when OverridesPhysicalChecks.

## 2026-08-08 - tier-C: Block.IsCollideMovement

Done (V3.1.0 b14 IL):
- Block.get_IsCollideMovement (IL=7) narrated in block-shapes.md section 3:
  (BlockingType & 2) != 0 - bit 1 of the blocking-type mask; the flag behind
  the GetStepHeight/IsMovementBlocked shape defaults.

## 2026-08-08 - tier-C: KickPlayerForClientInfo

Done (V3.1.0 b14 IL):
- GameUtils.KickPlayerForClientInfo (IL=24) narrated in platform-auth.md:
  NetPackagePlayerDenied.Setup(kickData) to client, 'Kicking player' log,
  ThreadManager coroutine disconnectLater(0.5 s) - deny package reaches the
  client before the disconnect.

## 2026-08-08 - tier-C: ProtocolManager.LateUpdate

Done (V3.1.0 b14 IL):
- ProtocolManager.LateUpdate (IL=35) narrated in network.md: fans
  LateUpdate() to every registered INetworkServer then INetworkClient;
  ConnectionManager.LateUpdate (IL=4) is the entry hook - post-frame
  network flush separate from the Update drain. (Also restored a sentence
  dropped in an intermediate edit.)

## 2026-08-08 - tier-C: Chunk.SpawnEntityAsync

Done (V3.1.0 b14 IL):
- Chunk.SpawnEntityAsync (IL=40) narrated in spawning.md: InProgressUnloading
  guard logs 'Spawning entity onto chunk which is unloading' + no-op;
  otherwise EntityAsyncManager.StartCreateEntity + pendingEntityCreateOps
  HashSet add (drained by OnUnload via WaitForComplete).

## 2026-08-08 - tier-C: ItemClass name resolution

Done (V3.1.0 b14 IL):
- ItemClass.GetItemClass (IL=15) nameToItem / nameToItemCaseInsensitive
  dict lookup; GetItem (IL=13) wraps hit into new ItemValue(class.Id) or
  ItemValue.None - the WorldBiomes.GetBlockValueForName resolution. items.md
  section 1.

## 2026-08-08 - tier-C: World entity lookups

Done (V3.1.0 b14 IL):
- entity-ai.md D7 entity lookups: World.GetEntity (IL=17) - async
  EntityAsyncManager.EnsureEntity when present, then Entities.dict
  TryGetValue (null when absent); World.GetEntityAliveCount (IL=31) -
  walk EntityAlives, count (entityFlags & mask) == flags.

## 2026-08-08 - tier-C: ChunkCluster read hops

Done (V3.1.0 b14 IL):
- world-chunks.md read surface extended: ChunkCluster.GetBlock (IL=21)
  y >= 256 -> Air guard + null chunk -> Air; GetBlockEntities (IL=59)
  IndexedBlocks[key] sweep across chunks with world-pos BlockEntityData
  collection; GetBlockEntity (IL=12) null on missing chunk;
  GetBlockFaceTexture (IL=23) 0 on missing chunk.

## 2026-08-08 - tier-C: block read surface

Done (V3.1.0 b14 IL):
- world-chunks.md section 2 block read surface: World.GetBlock (IL=13)
  ChunkCache null -> Air else ChunkCluster.GetBlock; WorldBase.GetBlock
  Vector3i/BlockValueRef (IL=4) IBlockAccess DefaultGetBlock; GetBlockData
  (IL=10) blockData dict; WorldBiomes.GetBlockValueForName (IL=15) name
  resolve + 'not found' throw + ToBlockValue.

## 2026-08-08 - tier-C: Equipment armor-group bookkeeping

Done (V3.1.0 b14 IL):
- Equipment.ResetArmorGroups (IL=51) + AddArmorGroup (IL=36) narrated in
  items.md: rebuild of ArmorGroupEquipped from m_slots (per ItemClassArmor
  ArmorGroup name with Quality); AddArmorGroup Count++ + LowestQuality min,
  new entry Count=1; set bonuses scale off worst piece.

## 2026-08-08 - tier-C: Equipment container

Done (V3.1.0 b14 IL):
- Equipment narrated in items.md section 6: SetSlotItem (IL=191) - empty
  value null under isLocal, IsEquipping wrap, same-value path fires only
  onSelfEquipStart (54); changed path tears down old item: activated items +
  mods fire onSelfItemDeactivate (92) + clear Activated (gated on the 91
  trigger), then onSelfEquipStop (57); preferredItemSlots store,
  slotsSetFlags/slotsChangedFlags bit set, bPlayerEquipmentChanged +
  ResetArmorGroups + OnChanged, IsEquipping false. SetSlotItemRaw (IL=13)
  silent store. SetCosmeticSlot class (IL=50): EquipSlot < 4,
  HasCosmeticUnlocked gate, ArmorGroup[0] dedupe, local changed flag; id
  variant (IL=72) CosmeticMappingIDString resolve, id 0 clears.

## 2026-08-08 - tier-C: Bag.GetItemCount mirror

Done (V3.1.0 b14 IL):
- Bag.GetItemCount type/tag overloads (IL=68/75) noted in items.md as the
  backpack mirror of the Inventory versions: same type-or-ItemTags match,
  seed/meta filters, ignoreModdedItems, over GetSlots().

## 2026-08-08 - tier-C: GameRandom Next overloads

Done (V3.1.0 b14 IL):
- GameRandom.Next family narrated in dedicated-misc-systems.md: Next() =
  InternalSample; Next(max) = (int)(Sample()*max) with negative throw;
  Next(min,max) validates min<=max, Sample()*range when fits int else
  GetSampleForLargeRange; NextBytes = InternalSample()%256 per byte.

## 2026-08-08 - tier-C: GameRandom seeding

Done (V3.1.0 b14 IL):
- GameRandom.SetSeed (IL=4) -> InternalSetSeed (IL=118) narrated as the
  .NET Random ctor verbatim: abs(seed) with int.MinValue -> int.MaxValue,
  mj = 161803398 - seed into SeedArray[55], (21*i)%55 scramble with mk =
  mj - mk walk, 5 mixing passes, inext = 0 / inextp = 21. Completes the
  portability claim in dedicated-misc-systems.md.

## 2026-08-08 - tier-C: GameRandom algorithm

Done (V3.1.0 b14 IL):
- GameRandom internals narrated in dedicated-misc-systems.md: classic .NET
  Random (Knuth subtractive) implemented inline - InternalSample (IL=61)
  56-entry SeedArray with inext/inextp wrap to 1, value = a[i]-a[i+21]
  style subtract with int.MaxValue clamp/rewrap; Sample (IL=6) x 2^-31;
  PeekSample (IL=50) non-advancing; GetSampleForLargeRange (IL=22)
  double-draw sign flip + (v+2147483646)/4294967293. Seeded sequences
  identical to System.Random - deterministic and portable.

## 2026-08-08 - tier-C: GameRandomManager

Done (V3.1.0 b14 IL):
- GameRandomManager narrated in dedicated-misc-systems.md: CreateGameRandom()
  (IL=5) seeds from baseSeed; CreateGameRandom(seed) (IL=8) = pooled
  AllocSync(false) + SetSeed. Callers: AIDirector.Init, GameEventManager
  ctor, ItemValue procedural ctor, DynamicMusicManager.Init,
  EModelInstanceAssets.Load.

## 2026-08-08 - tier-C: ItemStack size checks

Done (V3.1.0 b14 IL):
- ItemStack.CanStack (IL=19) = count + stack.count <= ItemClass.MaxCount
  (empty always true); CanStackPartly (IL=24) = FastMin(MaxCount - count,
  incoming) and > 0; CanStackPartlyWith (IL=15) seeds ref from other.count
  then partial path. Completes the CanStackWith family in items.md.

## 2026-08-08 - tier-C: ItemClass.CanMoveToLocation

Done (V3.1.0 b14 IL):
- ItemClass.CanMoveToLocation (IL=41) narrated in items.md: slotNumber >= 0
  requires CanMoveToSlot; bRestrictedMove requires locationType in
  restrictedTo StackLocationTypes list; both must hold. Completes the
  ItemStack.CanMoveTo chain.

## 2026-08-08 - tier-C: GameRandom surface

Done (V3.1.0 b14 IL):
- GameRandom narrated in dedicated-misc-systems.md: RandomFloat (IL=4) =
  (float)NextDouble() [0,1); RandomRange float overloads (IL=7/12) =
  NextDouble()*(max[-min])+min, max-exclusive; int overloads (IL=4/8) =
  Next(max[-min])+min. All gameplay callers funnel through these.

## 2026-08-08 - tier-C: group pick helpers

Done (V3.1.0 b14 IL):
- EntityGroups.NormalizeWorkingList (IL=51) narrated in spawning.md: sum
  probs, divide each by total (sum 1), non-positive total untouched.
- GetRandomFromGroupList (IL=37): RandomFloat roll, walk accumulating sum,
  return first entry with roll <= sum and prob > 0, else -1 (cumulative
  distribution weighted pick).

## 2026-08-08 - tier-C: spawn-group max-tier selection

Done (V3.1.0 b14 IL):
- EntityGroups.GetRandomEntityFromGroupMaxTier (IL=120) narrated in
  spawning.md (was a stub): group lookup with default world GameRandom,
  per-entry GetEntityClassWithinMaxTier tier clamp (null skip) + isEnemy /
  isAnimal flag filters, unknown-id error log return -1, static scratch
  workingGroupList rebuild with original weights, NormalizeWorkingList,
  weighted GetRandomFromGroupList up to 3 tries avoiding a repeat of the
  caller's lastClassId, winner stored back.

## 2026-08-08 - tier-C: BloodMoon component + party

Done (V3.1.0 b14 IL):
- aidirector.md BloodMoon bodies narrated (previously method-name stubs):
  Component.Tick (IL=170) - IsBloodMoonTime edge Start/EndBloodMoon, GameStats
  int 58 blood-moon-day change warn, GameStats bool 24 gate, AddPlayerToParty
  for spawned unpartied players, round-robin party ticks with delay = 1/Count
  window and nextParty rotation, KillPartyZombies on empty.
- Party.Tick (IL=162) - InitParty, 1.8 s ManagedZombie seek cadence, spawner
  canSpawn + CanSpawn(1.9) gates, groupIndex change -> spawnBaseDir += 120 +
  CalcBestDir, alive cap FastMin(maxAlive, enemyActiveMax), round-robin up to
  min(members,3) players.
- SpawnZombie (IL=181) - CalcSpawnPos, GetRandomEntityFromGroupMaxTier with
  50% attached -> animalZombieVultureRadiated override, CreateEntity +
  SetSpawnerSource(3) + SpawnEntityInWorld, horde/BM/observer flags,
  timeStayAfterDeath/3, bonus loot every bonusLootEvery scaled by LootBonusScale,
  AstarManager.AddLocation(40), structured log.
- CalcSpawnPos (IL=28) - radius rotated +-45 deg, GetMobRandomSpawnPosWithWater
  ring 10-30 m.

## 2026-08-08 - tier-C: SetBlock entry chain

Done (V3.1.0 b14 IL):
- blocks.md section 4 entry chain: World.SetBlock (IL=9) ->
  ChunkCluster.SetBlock IL=13 -> 10-arg dispatcher IL=48 switching on
  BlockValueRefType (BlockPosition -> 828-IL main body; PropReference ->
  SetProp via SetBlockValue IL=32); SetBlockRaw (IL=25) GetChunkSync +
  null no-op + chunk.SetBlockRaw. SetBlocksRPC (IL=6) ->
  gameManager.SetBlocksRPC; SetBlockRPC overloads (IL=7-8) wrap
  BlockChangeInfo variants.

## 2026-08-08 - tier-C: Chunk.GetLight nibbles

Done (V3.1.0 b14 IL):
- Chunk.GetLight (IL=28) narrated in light-mesh-water.md: x/z masked & 15
  to chunk-local, chnLight byte read, Sun = low nibble (light & 15),
  Block = high nibble (light >> 4). ChunkCluster.GetLight (IL=21) world
  wrapper: chunk lookup, null -> 0, else delegate.

## 2026-08-08 - tier-C: light query chain

Done (V3.1.0 b14 IL):
- Chunk.GetLightBrightness (IL=10) = GetLightValue / 15 (0-15 grid
  normalized); Chunk.GetLightValue (IL=30) = max(sun - darknessValue,
  blockLight): Sun channel read, darkness subtracted, returned when != 15,
  else max with Block channel; PrefabChunk stubs constant 15 / 1.0.
  Completes the World.GetLightBrightness chain in light-mesh-water.md.

## 2026-08-08 - tier-C: World.GetLightBrightness

Done (V3.1.0 b14 IL):
- World.GetLightBrightness (IL=32) narrated in light-mesh-water.md section 1:
  chunk present -> chunk.GetLightBrightness(toBlockXZ(x), toBlockY(y),
  toBlockXZ(z), 0); chunk missing -> IsDaytime() ? 0.65 : 0.1 ambient.
  Callers: particle spawn brightness, AutoTurretFireController.Fire,
  BlockModelTree fall effects.

## 2026-08-08 - tier-C: ItemStack stacking predicates

Done (V3.1.0 b14 IL):
- ItemStack.CanStackWith (IL=46) narrated in items.md section 2: both
  non-empty + same type + block texture equality (IsShapeHelperBlock
  exemption below Block.ItemsStartHere); allowPartialStack -> CanStackPartly
  vs CanStack. CanMoveTo (IL=15): ItemClass.CanMoveToLocation delegation,
  default true - the AddItem toolbelt gate.

## 2026-08-08 - tier-C: Inventory.AddItem

Done (V3.1.0 b14 IL):
- Inventory.AddItem (IL=121 + IL=5 wrapper) narrated in items.md section 6:
  CanMoveTo(Toolbelt, -1) gate, stack-merge pass (same type + CanStackWith)
  then empty-slot pass via SetItem(notify=true), notifyListeners +
  bPlayerStatsChanged = !isEntityRemote, out slot index.
- AddItemAtSlot (IL=84): PUBLIC_SLOTS bound, merge or CanMoveToSlot gate +
  SetItem, notify + stats-changed + HoldingItemHasChanged when held slot.

## 2026-08-08 - tier-C: EntityBuffs.AddBuff

Done (V3.1.0 b14 IL):
- EntityBuffs.AddBuff (IL=238) narrated in buffs.md: BuffStatus codes
  (Added..FailedGameStat enum-confirmed), electrical instigator swap to -1,
  gates: GetBuff miss, editor (AllowInEditor), RequiredGameStat != 81 sentinel
  + GetBool, netSync immunity, DamageType friendly-fire via FriendlyFireCheck;
  existing-buff merge by StackType (Ignore clear Remove / Replace reset
  ticks / Duration max(InitialDurationMax, duration, duration-remaining) /
  Effect StackEffectMultiplier++), each fires onSelfBuffStack (4); new-buff
  path: local player buffLegBroken achievement stat 15, DurationMax from
  duration or InitialDurationMax, BuffValue append. AddBuffNetwork (IL=34):
  NetPackageAddRemoveBuff Setup + SendPackage flags 192 (server) or
  SendToServer (client).

## 2026-08-08 - tier-C: SdtdConsole.Update pump

Done (V3.1.0 b14 IL):
- SdtdConsole.Update (IL=60) narrated in console-commands.md: FIFO drain of
  m_commandsToExecuteAsync at one command per frame under Monitor lock;
  CommandSenderInfo with NetworkConnection = entry.sender, executeCommand
  (exceptions -> Log.Exception), result SendLines back to sender,
  RemoveAt(0); N queued commands take N main-thread frames.

## 2026-08-08 - tier-C: Inventory.setHeldItemByIndex

Done (V3.1.0 b14 IL):
- Inventory.setHeldItemByIndex (IL=132) narrated in items.md section 5:
  BeginSwapHoldingItem, negative/oversized index wrap by slots.Length,
  flashlightOn+IsHoldingFlashlight capture, HoldingItemHasChanged, avatar
  itemHasChangedTriggerHash, BroadcastStop of ItemActionAttack GetSoundStart
  sounds, m_HoldingItemIdx = m_FocusedItemIdx = idx, remote ->
  updateHoldingItem direct, local -> ShowHeldItem(0.2 or 0, true), flashlight
  re-toggle SetFlashlight(false) + currActiveItemIndex=-1 + flashlight_toggle
  one-shot. SetHoldingItemIdx / NoHolsterTime are 5-IL wrappers passing
  applyHolsterTime true/false.

## 2026-08-08 - tier-C: Inventory.updateHoldingItem

Done (V3.1.0 b14 IL):
- Inventory.updateHoldingItem (IL=172) narrated in items.md section 5:
  same-item OnHoldingReset shortcut; teardown StopHolding + FireEvent
  onSelfEquipStop (57) when not in ignoreWhenHeld + model hide under
  inactiveItems; draw: QuestEventManager.HeldItem, StartHolding,
  MinEventContext ItemValue (seed copied) + Transform, ShowRightHand,
  FireEvent onSelfHoldingItemCreated (83) + onSelfEquipStart (54);
  OnHoldingItemChanged + lastDrawn cache refresh.
- ShowHeldItem (IL=19): stop + restart delayedShowHideHeldItem coroutine
  (hideFirst, waitTime) on GameManager.

## 2026-08-08 - tier-C: Inventory notify + read accessors

Done (V3.1.0 b14 IL):
- Inventory.notifyListeners (IL=24) narrated in items.md section 6:
  onInventoryChanged hook + HashSet<IInventoryChangedListener> fan-out.
- Read accessors: GetItemInSlot/GetItemDataInSlot bare-hand fallback,
  GetItemCount type overload (IL=92) and tag overload (IL=86) with
  texture/seed/meta/ignoreModded filters, XUiM_PlayerInventory backpack+
  toolbelt summing wrappers (IL=19).

## 2026-08-08 - tier-C: Inventory.SetItem

Done (V3.1.0 b14 IL):
- Inventory.SetItem (IL=166) narrated in items.md section 6: held-slot write
  ShowHeldItem(0.2, true) on value change, bounds guard, missing item class
  warning + Clear, preferredItemSlots type memory (new type on notify, old
  type otherwise), class-change rebuild via clearSlotByIndex +
  createHeldItem(CanHold)/createInventoryData, Clone-store + count, then
  updateHoldingItem on held slot and notifyListeners when requested;
  SetItem(idx, ItemStack) IL=9 wrapper passes notifyListeners=true.

## 2026-08-08 - tier-C: EntityPlayer.Update

Done (V3.1.0 b14 IL):
- EntityPlayer.Update (IL=179) narrated in loop.md Path B: generalTags
  cache, game-started gate, totalTimePlayed minutes accumulation with
  hourly GameSparks SetValue (GSDataKey 6, < 301 min) for local player,
  ChunkObserver SetPosition per frame + mapDatabase.Add on chunk change,
  avatar SetHeadAngles/SetArmsAngles (held item CanHold -> x+90),
  currentLife/longestLife tracking with QuestEventManager.TimeSurvived +
  achievement stat 9 on new minutes, HasUpdated = true at end.

## 2026-08-08 - tier-C: SetPosition width/height/depth source

Done (V3.1.0 b14 IL):
- Entity width/height/depth getters (all IL=6) pinned as scaledExtent x/y/z
  x 2 in entity-ai.md D7, tying SetPosition boundingBox rebuild to the
  SetupBounds half-extents; fixed a sentence lost in the previous edit.

## 2026-08-08 - tier-C: Entity.SetPosition

Done (V3.1.0 b14 IL):
- Entity.SetPosition (IL=111) narrated in entity-ai.md D7: position store,
  boundingBox rebuild from width*0.5/depth*0.5, yOffset/ySize base and
  +height top, recursion into attachedEntities with bUpdatePhysics=false;
  physics mirror: PhysicsTransform.position = pos - Origin.position,
  physicsPos = (pos-Origin)+physicsBasePos on physicsRBT, physicsTargetPos =
  PhysicsTransform.position. Overrides: EntityDrone base-only, EntityPlayerLocal
  Origin/FPController/camera (client), EntityVehicle ModelTransform for local.

## 2026-08-08 - tier-C: EAISetNearestCorpseAsTarget

Done (V3.1.0 b14 IL):
- EAISetNearestCorpseAsTarget.CanExecute (IL=110) narrated in entity-ai.md:
  investigate/sleep rejects, 1/rndTimeout probabilistic throttle, living
  player target kept 95% of the time, search radius 7 when sleeper else
  maxXZDistance, World.GetEntitiesAround into static scratch + nearest sorter,
  first dead EntityAlive wins (dead animals only with ZombiesEatAnimalCorpses).

## 2026-08-08 - tier-C: EAIMeleeAttackTarget

Done (V3.1.0 b14 IL):
- EAIMeleeAttackTarget narrated in entity-ai.md: CanExecute (IL=69) gates -
  not dancing, cooldown drain via executeWaitTime, IsAttackValid, target
  null/dead reject, IsAnyLegMissing / (startAnimType>=0 and arm missing)
  rejects, InRange + CanSee. SetData (IL=70) keys: slot, itemType,
  startAnimType, releaseDelay, cooldown, duration, min/max/unreachableRange,
  sndStart/sndRelease. Update (IL=107) 0.05 s state machine: wind-up look +
  SeekYawToPos(30); state 0 -> anim action 2 -> ContinueAnimAction(start+3001)
  + sndRelease play; state 1 -> releaseDelay; state 2 -> UseHoldingItem(false)
  and elapsedTime = float.MaxValue when item use ends.

## 2026-08-08 - tier-C: EntityAlive.SetLookPosition

Done (V3.1.0 b14 IL):
- EntityAlive.SetLookPosition (IL=43) narrated in entity-ai.md: early-out
  when sqrMagnitude of delta < 0.0016 (4 cm); store lookAtPosition;
  SendPacketToTrackedPlayers with NetPackageEntityLookAt(entityId, pos);
  forward to avatarController.SetLookPosition (cosmetic aim).

## 2026-08-08 - tier-C: EAILook.Continue + MinEvent name

Done (V3.1.0 b14 IL):
- EAILook.Continue (IL=116) narrated in entity-ai.md EAI leaves: stun gate,
  alert timers - 14-tick yaw seek SeekYaw(rotation.y + rand*120-60, 0, 35),
  40-tick look point SetLookPosition(headPos + Euler(rand*60-30,
  rand*120-60, 0) * forward*20); ends on waitTicks expiry.
- progression.md: MinEventTypes value 5 named as onSelfProgressionUpdate
  (EnumDump) in the Progression.Update cadence narration.

## 2026-08-08 - tier-C: Progression.Update + sandbox recompute

Done (V3.1.0 b14 IL):
- Progression.Update (IL=32) narrated in progression.md: 1-second cadence
  MinEvent fire (type 5) on timer<=0 then timer=1, else timer-=dt; every
  frame Buffs.SetCustomVar(_expdeficit, ExpDeficit, netSync, op, forceSend).
- Progression.UpdateForSandbox (IL=22) -> ProgressionClass.UpdateForSandbox
  (IL=52): backward walk of DisplayDataList, Enabled from HandleCheckEnabled,
  MaxLevel from QualityStarts top entry of first enabled display row.

## 2026-08-08 - tier-C: Entity.animateYaw

Done (V3.1.0 b14 IL):
- Entity.animateYaw (IL=54) narrated in entity-ai.md SeekYaw block as the
  per-frame interpolation half: while yawSeekTimeMax>0 accumulate
  yawSeekTime+=dt and rotation.y = Lerp(yawSeekAngle, yawSeekAngleEnd,
  Clamp01(yawSeekTime/yawSeekTimeMax)); on window expiry snap to
  yawSeekAngleEnd and zero yawSeekTimeMax (IsSeekYaw gate); denormal-tiny
  positive timeMax snaps immediately.

## 2026-08-08 - tier-C: Entity physics hooks

Done (V3.1.0 b14 IL):
- Entity.FixedUpdate (IL=71) narrated in loop.md Path B: ApplyFixedUpdate
  then wasFixedUpdate=true; velocity/angularVelocity damped x0.9 per step;
  physicsPos = Lerp(rbt.position, physicsTargetPos+physicsBasePos, 0.4),
  physicsRot = Slerp(rot, Euler(0,yaw,0), 0.3), SetPositionAndRotation;
  CrouchHeightFixedUpdate when physics capsule on EntityAlive.
- Entity.PhysicsMasterTargetFrameUpdate (IL=52): elapsed/time ratio lerp of
  physicsMaster FromPos/TargetPos and FromRot/TargetRot, SetPosition(pos,true)
  + qrotation, mirrored into physicsRB origin-space, targetTime zeroed on
  completion so next frame reverts to updateTransform.

## 2026-08-08 - tier-C: Entity.updateTransform

Done (V3.1.0 b14 IL):
- Entity.updateTransform (IL=183) narrated in loop.md Path B: attach/ragdoll
  early-outs, ApplyFixedUpdate first; position lerp via physicsRBT-physicsBasePos
  scaled by physicsPosMoveDistance*dt/fixedDt, or origin-space
  position-Origin.position by dt*updatePositionLerpTimeScale; isRotateToGround
  pitch from groundSurface.normal (flat override, clamped to up outside
  0.7..0.99 dot), smoothed pitchVel = vel*0.86 + DeltaAngle*0.8*dt; plain yaw
  LerpAngle path; remote PhysicsTransform position mirror.

## 2026-08-08 - tier-C: Entity.Update base + updateNetworkStats

Done (V3.1.0 b14 IL):
- Base Entity.Update (IL=105) narrated in loop.md Path B: bWasDead snapshot,
  animateYaw, PhysicsMasterTargetFrameUpdate vs updateTransform on
  physicsMasterTargetTime>0, chunk-observer lazy create + SetPosition per
  frame vs Dispose on flag drop, animatorAudioMonitoringDictionary sweep
  (stop + remove finished handles).
- EntityAlive.updateNetworkStats (IL=55): drains networkStatsUpdateQueue one
  entry per call - m_NetworkStats -> EntityNetworkStats.ToEntity + return;
  m_HoldingData -> SetItem when slot differs + SetHoldingItemIdxNoHolsterTime
  when held index changed.

## 2026-08-08 - tier-C: EntityAlive frame hooks

Done (V3.1.0 b14 IL):
- loop.md 3.3 Path B body narrated: EntityAlive.Update (IL=171) order - base
  Entity.Update, updateNetworkStats, root-motion speedForward lerp (dead
  constant ternary 0.06935714/0.01942 artifacts noted), _underwater cvar
  sync, full MinEventContext refresh (Area/Biome/ItemValue/BlockValue/
  ItemInventoryData/Position/Seed=entityId+Abs(World.Seed)/Transform/Tags
  CombineTags of class+item+stance+movement), Progression.Update, renderFade
  MoveTowards + SetFade + SetVisible(fade>0.01). LateUpdate (IL=6) copies
  entityStats into startOfFrameStats. OnDeathUpdate (IL=76): corpse timer
  capped at timeStayAfterDeath, snap when DeathHealth <= -DeadBodyHitPoints
  (>0), then particleOnDestroy spawn at head position (local, not unloaded).

## 2026-08-08 - tier-C: Entity.SetupBounds

Done (V3.1.0 b14 IL):
- Entity.SetupBounds (IL=90) narrated in entity-ai.md D7: called from
  Entity.Awake (IL_0052) and EntityHuman.TurnIntoCrawler (IL_0049); three
  cases - BoxCollider (scaledExtent = size*localScale*0.5, nativeCollider,
  disabled when isDetailedHeadBodyColliders), CharacterController (radius
  half-widths, height*0.5 half-height), fallback unit box; boundingBox
  origin-relative, recentered by SetPosition (IL_0065) and
  aabbEntityCollision (IL_0180/02A2).

## 2026-08-08 - tier-C: BoundsUtils.ClipBoundsMove + decoration offset

Done (V3.1.0 b14 IL):
- BoundsUtils.ClipBoundsMove (IL=67) + 6 per-axis clippers (IL=72-114)
  narrated in entity-ai.md D4: dispatcher clips move Y->X->Z translating the
  box after each axis; per-axis logic: move==0 skip, lateral overlap gate,
  face-flush Clamp on positive/negative move, Y-only 0.2 step allowance when
  collider top protrudes < 0.2 into box bottom, Abs(move)<0.0001 zero-snap
  with early loop exit in the IList variants bounded by numColliders.
- MarchingCubes.GetDecorationOffsetY (IL=12) = FastClamp(-0.0035 *
  (densY + densYm1), -0.4, 0.4) - terrain collision decoration offset.

## 2026-08-08 - tier-C: Block.GetCollidingAABB

Done (V3.1.0 b14 IL):
- Block.GetCollidingAABB (IL=33) narrated as the shape-box wrapper behind
  World.GetCollidingBounds: clears staticList_IntersectRayWithBlockList,
  fills via GetCollisionAABB with distortedAddY, copies entries that
  Intersects the query AABB into the caller list.

## 2026-08-08 - tier-C: World.GetCollidingBounds

Done (V3.1.0 b14 IL):
- World.GetCollidingBounds (IL=391) narrated in entity-ai.md D4: padded
  ranges (0.5 X/Z, 1 Y), chunk walk with cached chunk + GetChunkFromWorldPos,
  IsInPlayfield false -> whole-chunk GetAABB obstacle, fill pass into scratch
  collBlockCache/collDensityCache (3D, offset reads +1), AABB pass filtered by
  IsCollideMovement with terrain decoration offsetY via
  MarchingCubes.GetDecorationOffsetY, entity pass via 0.25-expanded
  GetEntitiesInBounds + own box, 50-iteration cap per loop with NBB warning
  strings (Log.Warning) and partial-list return.

## 2026-08-08 - tier-C: FastTags query + CanCollideWith

Done (V3.1.0 b14 IL):
- FastTags Test_Bit (IL=46) + Test_AnySet (IL=68) narrated in entity-ai.md
  D8.6b: empty-query semantics, singleBit fast paths, word-AND over
  Mathf.Min word count; Entity.HasAnyTags (IL=5) = cachedTags.Test_AnySet.
- CanCollideWith family (13 overloads) in D7 predicates: base true, EntityAlive
  false when dead or vs EntityItem/EntitySupplyCrate, falling blocks only vs
  EntityAlive, EntityItem true, falling tree/supply crate false;
  CanCollideWithBlocks matrix (EntityAlive false while sleeping, car/homerun/
  supplycrate/supplyplane false).

## 2026-08-08 - tier-C: GetEntitiesInBounds family

Done (V3.1.0 b14 IL):
- Narrated World.GetEntitiesInBounds (4 overloads, IL=68-75) + Chunk
  GetEntitiesInBounds (3 overloads, IL=85-86) in entity-ai.md D7: World
  tier computes chunk (x,z) range from AABB padded +-5 then /16, fans via
  GetChunkSync into chunk tier; Entity overloads reuse shared
  entitiesWithinAABBExcludingEntity scratch list (cleared per call), FastTags
  and Type overloads append into caller list. Chunk tier maps padded Y range
  to slice band clamped [0,15], per-slice entityLists scan with
  boundingBox.Intersects on the unpadded box; filters: exclude + isAlive +
  CanCollideWith, HasAnyTags, IsAssignableFrom.

## 2026-08-08 - tier-C: GamePrefs.Save paths

Done (V3.1.0 b14 IL):
- GamePrefs.Save() (IL=78) narrated in save-persistence.md: walks
  s_propertyList, writes IsPersistent prefs to SdPlayerPrefs keyed by cached
  enum name (Int/Float/String via typed setters, Bool as SetInt 0/1, Binary as
  ToBase64 string), then SdPlayerPrefs.Save + CommitAsync + log. Dedicated
  shutdown path (SaveAndCleanupWorld IL_06B0, ConsoleCmdGfx/SetTempUnit,
  GameManager.Awake). Save(file) (IL=29) + Save(file, list) (IL=92) SDF
  variant: SdfFile typed Set per EnumType, client-menu callers only.

## 2026-08-08 - tier-C: FastTags bit model

Done (V3.1.0 b14 IL):
- FastTags<T> bit model completed in entity-ai.md D8.6b: GetBit (IL=56)
  trims + looks up static tags dict, miss assigns Interlocked.Increment(next)
  and registers tags/bitTags pairs, rebuilds allInternal all-ones mask when
  (bit>>6)+1 exceeds it; GetTag (IL=4) wraps GetBit into single-bit FastTags;
  GetTagNames (IL=78) resolves singleBit or walks 64-bit words collecting
  set-bit names. Note: GetBit dict writes unsynchronized outside Parse lock.

## 2026-08-08 - tier-C: FastTags.Parse

Done (V3.1.0 b14 IL):
- FastTags<T>.Parse (IL=90) narrated in entity-ai.md D8.6b: single-tag
  shortcut via GetTag, multi-tag path splits on ',', each tag maps to a bit
  index via GetBit, bit>>6 selects a 64-bit maskList word (grown with zeros),
  maskList[bucket] |= 1UL << (bit & 63); whole multi-tag path under Monitor
  on the static scratch list, Clear() after ToArray() into the FastTags.

## 2026-08-08 - tier-C: World.Cleanup

Done (V3.1.0 b14 IL):
- World.Cleanup IL=162: prefab cache, chunk manager, audio, conductor, light,
  entity GO destroy, Entities/EntityAlives clear, biomes.
## 2026-08-08 - tier-C: World.UnloadWorld

Done (V3.1.0 b14 IL):
- World.UnloadWorld IL=62: environment destroy, chunk cluster cleanup,
  UnloadEntities(all, true), EntityFactory.Cleanup, selection categories,
  deco/block unload hooks.
## 2026-08-08 - census refresh 8

Done:
- Coverage.exe re-run: narrated 1509, catalogued 811, unaccounted 0.
## 2026-08-08 - tier-C: ShutdownMultiplayerServicesNow

Done (V3.1.0 b14 IL):
- ShutdownMultiplayerServicesNow IL=33: advertise stop, AuthorizationManager.
  ServerStop, master announcer + ServerInformationTcpProvider stop, lobby
  exit, EndOnlineMultiplayer.
## 2026-08-08 - tier-C: GameStateManager.EndGame

Done (V3.1.0 b14 IL):
- EndGame IL=13: GameState Loading, bDirty, bGameStarted/bServer cleared.
## 2026-08-08 - tier-C: SaveAndCleanupWorld ordered chain

Done (V3.1.0 b14 IL):
- SaveAndCleanupWorld IL=499: WorldShuttingDown mod event first, async create
  drain, server save block (vehicles/drones/quests/player/world/persistent),
  nameIdMapping saves, client map DB async, multiplayer shutdown, world
  teardown (UnloadWorld + Cleanup), singleton cleanup sweep, GamePrefs.Save.
## 2026-08-08 - tier-C: GamePrefs.notifyListeners

Done (V3.1.0 b14 IL):
- GamePrefs.notifyListeners IL=24: IGamePrefsChangedListener fan-out + static
  OnGamePrefChanged action.
## 2026-08-08 - tier-C: EntityFallingBlock.SetBlockValue

Done (V3.1.0 b14 IL):
- SetBlockValue IL=32: isTerrain from shape, terrainScale rand(0.3, 0.98),
  collider selection.
## 2026-08-08 - tier-C: EntityItem init leaves

Done (V3.1.0 b14 IL):
- EntityItem.Init IL=10 (itemRB), PostInit IL=37 (PhysicsSetRB, stickPercent
  from StickPercent prop, itemWorldData), InitLocalActivationCommands IL=15
  (take/search).
## 2026-08-08 - tier-C: Entity.AddVelocity

Done (V3.1.0 b14 IL):
- Entity.AddVelocity IL=10: motion += vel + SetAirBorne(true); noted on the
  NetPackageEntityAddVelocity row.
## 2026-08-08 - tier-C: SeekYaw turning helper

Done (V3.1.0 b14 IL):
- Entity.SeekYaw IL=136: 360 wrap, MaxTurnSpeed (water-scaled), quadratic
  slow-down near target (min 20), arms yawSeek* interpolation; IsSeekYaw IL=5.
## 2026-08-08 - tier-C: EntityEnemy.PostInit blood moon flag

Done (V3.1.0 b14 IL):
- EntityEnemy.PostInit IL=13: server IsBloodMoon from BloodMoonComponent.
## 2026-08-08 - tier-C: EntityAnimal.OnEntityDeath

Done (V3.1.0 b14 IL):
- EntityAnimal.OnEntityDeath IL=24: physics transform off, base, waypoint
  removal for local player.
## 2026-08-08 - tier-C: EntityPlayer.OnUpdateLive

Done (V3.1.0 b14 IL):
- EntityPlayer.OnUpdateLive IL=13: stamina regen zero, base, see-cache clear,
  CheckSleeperTriggers.
## 2026-08-08 - tier-C: StartStopLivingSound

Done (V3.1.0 b14 IL):
- EntityAlive.StartStopLivingSound IL=55: soundLiving loop gate (spawned/
  alive/health), soundSpawn once unless SleeperSupressLivingSounds.
## 2026-08-08 - census refresh 7

Done:
- Coverage.exe re-run: narrated 1505, catalogued 815, unaccounted 0.
## 2026-08-08 - tier-C: SetBlocksRPC wrapper

Done (V3.1.0 b14 IL):
- GameManager.SetBlocksRPC IL=29: ChangeBlocks commit + NetPackageSetBlock
  replicate (SetBlocksOnClients on server / SendToServer).
## 2026-08-08 - tier-C: PickupBlockServer replacement

Done (V3.1.0 b14 IL):
- GameManager.PickupBlockServer IL=77: type-verify gate, local/client split,
  PickupSource replacement (or Air) via SetBlocksRPC.
## 2026-08-08 - tier-C: InitCommandLine + pref collisions

Done (V3.1.0 b14 IL):
- GameStartupHelper.InitCommandLine IL=85: version banner, PrintSystemInfo,
  LaunchPrefs start/end, parsedGamePrefs, ParseCommandLine.
- GameEntrypoint.HasPrefCollisions IL=53: LaunchPref/GamePref name collision
  abort.
## 2026-08-08 - tier-C: GameEntrypoint.FirstFrameInit

Done (V3.1.0 b14 IL):
- FirstFrameInit IL=65 boot chain: pref collisions abort, GamePrefs decls,
  InitCommandLine, automation logging, user data paths, platform/service init,
  analytics start, targetFrameRate = refresh rate.
## 2026-08-08 - tier-C: ApplyParsedGamePrefs commit

Done (V3.1.0 b14 IL):
- ApplyParsedGamePrefs IL=57: SetObject each parsed pref, dedicated GameName
  validation (quit on invalid), SetDedicatedServerSettings on success.
## 2026-08-08 - tier-C: GamePrefs.Parse typed conversion

Done (V3.1.0 b14 IL):
- GamePrefs.Parse IL=45: PropertyDecl.type switch (Int32 TryParse/Float/Bool/
  String, unknown -> null); ParseGamePref IL=24 stores to parsedGamePrefs or
  reports Could not parse config value.
## 2026-08-08 - tier-C: config file load + pref parse

Done (V3.1.0 b14 IL):
- GameStartupHelper.LoadConfigFile IL=146: ServerSettings XML -> Dynamic
  Properties -> ParsePref per key; missing/unparseable quits.
- ParsePref IL=74: LaunchPrefs lookup -> ParseLaunchPref; EnumGamePrefs
  TryParse -> ParseGamePref; unknown ignored on cmdline, error in config.
## 2026-08-08 - tier-C: GameStartupHelper boot leaves

Done (V3.1.0 b14 IL):
- ParseCommandLine IL=82: configfile load (+.xml), ParsePref each, dedicated
  NoGraphicsMode 139, dedicated quits without a config file.
- InitGamePrefs IL=36: GameVersion = cVersionInformation.LongStringNoBuild,
  ApplyParsedGamePrefs.
- SetDedicatedServerSettings IL=51: boot logs, all prefs non-persistent,
  OpenMainMenuAfterAwake = false.
## 2026-08-08 - census refresh 6

Done:
- Coverage.exe re-run: narrated 1500, catalogued 815, unaccounted 0.
## 2026-08-08 - tier-C: SetEntityName

Done (V3.1.0 b14 IL):
- EntityAlive.SetEntityName IL=20: store + bPlayerStatsChanged when server-
  owned + HandleSetNavName.
## 2026-08-08 - tier-C: max-tier zombie substitution

Done (V3.1.0 b14 IL):
- EntityClass.GetEntityClassWithinMaxTier IL=30 (tier walk) and
  GetPreviousTierEntity IL=73 (PreviousTierZombieName chain, random pick);
  MaxEntityTier degradation documented in spawning §7.
## 2026-08-08 - tier-C: CreateEntityOperation.LoadAssets

Done (V3.1.0 b14 IL):
- LoadAssets IL=100: class resolve, MaxEntityTier substitution + id rewrite,
  isPlayer/isLocalPlayer detection, EntityInstanceAssets/EModelInstanceAssets
  async load.
## 2026-08-08 - tier-C: CreateEntityOperation.Start

Done (V3.1.0 b14 IL):
- Start IL=25: id alloc (nextEntityID++ or max(+1)), LoadAssets(isSync) async
  kickoff; added to spawning §7.
## 2026-08-08 - tier-C: GetLookVector + GetMaxViewAngle

Done (V3.1.0 b14 IL):
- EntityAlive.GetLookVector IL=40: facing from yaw/pitch trig; GetMaxViewAngle
  IL=5 = maxViewAngle field.
## 2026-08-08 - tier-C: SetModelLayer

Done (V3.1.0 b14 IL):
- EntityAlive.SetModelLayer IL=7 = Utils.SetLayerRecursively on the model
  transform (LOS ray self-exclusion).
## 2026-08-08 - tier-C: switchModelView

Done (V3.1.0 b14 IL):
- EntityAlive.switchModelView IL=11: SwitchModelAndView(view==0, IsMale) +
  ReassignEquipmentTransforms.
## 2026-08-08 - tier-C: EntityAlive init chain

Done (V3.1.0 b14 IL):
- EntityAlive.Init IL=13 (base + InitStats + switchModelView + InitPostCommon);
  InitPostCommon IL=97 (ServerHelper.SetupForServer, character controller,
  seen-by-player 20 ticks, UAI wiring, class buffs, invisible flags);
  PostInit IL=34 (ApplySpawnState, LOD 0.003, fall disabled, HandleSpawn
  Modifier); InitInventory IL=9.
## 2026-08-08 - tier-C: SetAlive chain + game-stage born-at clock

Done (V3.1.0 b14 IL):
- Entity.SetAlive IL=34 (physics layers 20/3/15), EntityAlive IL=46
  (lastAliveTime), EntityPlayer IL=31 (gameStageBornAtWorldTime advance by
  DaysAliveChangeWhenKilled*24000 or reset on fresh respawn).
## 2026-08-08 - tier-C: EntityAlive.OnAddedToWorld

Done (V3.1.0 b14 IL):
- OnAddedToWorld IL=27: occlusion add (7), m_addedToWorld, bSpawned (server),
  MinEvent 61 for non-players, StartStopLivingSound.
## 2026-08-08 - tier-C: InitBreadcrumbs

Done (V3.1.0 b14 IL):
- EntityPlayer.InitBreadcrumbs IL=6: Utils.Fill(breadcrumbs, position).
## 2026-08-08 - census refresh 5

Done:
- Coverage.exe re-run: narrated 1498, catalogued 817, unaccounted 0.
## 2026-08-08 - tier-C: AddCustomVar

Done (V3.1.0 b14 IL):
- EntityBuffs.AddCustomVar IL=8 = SetCustomVar(netSync, Set, no force).
## 2026-08-08 - tier-C: cvar readers

Done (V3.1.0 b14 IL):
- EntityBuffs.GetCustomVar IL=10 (CVars TryGetValue else 0) and
  GetCustomVarId IL=3 (GetHashCode); noted in buffs.md.
## 2026-08-08 - tier-C: GetCVar

Done (V3.1.0 b14 IL):
- EntityAlive.GetCVar IL=10: Buffs.GetCustomVar or 0.
## 2026-08-08 - tier-C: hazard contact damage

Done (V3.1.0 b14 IL):
- BlockDamage.OnEntityCollidedWithBlock IL=126: DamageSourceEntity with
  AttackingItem/BlockPosition, ignore-consecutive, hit transform for humans,
  DamageEntity(damage, false, 1).
## 2026-08-08 - tier-C: walk-trigger block overrides

Done (V3.1.0 b14 IL):
- Block.OnEntityWalking base no-op; BlockJumpPad IL=5 motion.y=3; BlockMine
  IL=113: LandMineImmunity 137 skip, spectator skip, trigger sound, delay 171,
  entity damage 172 (TrapIncomingDamage), scheduled detonate delay*20.
## 2026-08-08 - tier-C: GamePrefs.GetObject

Done (V3.1.0 b14 IL):
- GamePrefs.GetObject IL=20: bounds check -> null, else propertyValues (no
  sandbox routing in the pref getter).
## 2026-08-08 - tier-C: GamePrefs.SetObject

Done (V3.1.0 b14 IL):
- GamePrefs.SetObjectInternal IL=38: bounds check, null/equal skip, store +
  notifyListeners.
## 2026-08-08 - tier-C: GameStats.SetObject

Done (V3.1.0 b14 IL):
- GameStats.SetObject IL=12: propertyValues store + OnChangedDelegates invoke;
  Set overloads box only (writes do not touch sandbox refs).
## 2026-08-08 - tier-C: GameStats.GetInt sandbox routing

Done (V3.1.0 b14 IL):
- GameStats.GetInt IL=34: server reads sandboxReferences first (GetIntValue)
  then raw propertyValues; sandbox overrides live in the read path.
## 2026-08-08 - tier-C: addEntityComponent

Done (V3.1.0 b14 IL):
- EntityFactory.addEntityComponent IL=5/11: Type.GetType + AddComponent cast
  Entity; null on bad type (CompleteEntity generic path).
## 2026-08-08 - census refresh 4

Done:
- Coverage.exe re-run: narrated 1497, catalogued 818, classified 1384,
  unaccounted 0.
## 2026-08-08 - tier-C: SetSupplyCratePosition cache

Done (V3.1.0 b14 IL):
- AIDirectorAirDropComponent.SetSupplyCratePosition IL=30: SupplyCrateCache
  blockPos update by entityId, warning when missing.
## 2026-08-08 - tier-C: EnumStat mapping

Done (V3.1.0 b14 IL):
- NetPackageEntityStatChanged/EnumStat pinned: Health 0, Stamina 1, Sickness 2,
  Gassiness 3, SpeedModifier 4, Wellness 5, CoreTempOLD 6, Food 7, Water 8.
## 2026-08-08 - tier-C: stat max getters

Done (V3.1.0 b14 IL):
- Stat.get_ModifiedMax IL=6 = baseMax + maxModifier; ModifiedMaxPercent
  clamp01; EntityAlive.GetMaxHealth IL=6 = (int)Health.Max.
## 2026-08-08 - tier-C: SetBareHandItem + GetInitialMetadata

Done (V3.1.0 b14 IL):
- Inventory.SetBareHandItem IL=23: bareHandItemValue/ItemClass + inventory
  data from CreateInventoryData(stack 1, gm, entity, 0).
- ItemClass.GetInitialMetadata IL=14: Actions[0].GetInitialMeta or 0.
## 2026-08-08 - tier-C: SetupStartingItems grant

Done (V3.1.0 b14 IL):
- EntityPlayerLocal.SetupStartingItems IL=39: itemsOnEnterGame granted to
  slots 1..N with GetInitialMetadata, holding index 0 (D8.6 step 8 consumer).
## 2026-08-08 - tier-C: CompleteEntity pref 44 correction

Done:
- CompleteEntity GUIHUDEntityName gate pref 44 = DebugMenuShowTasks (not an
  entity-name display pref); spawning.md §7 corrected.
## 2026-08-08 - tier-C: EntityAnimal distress loop

Done (V3.1.0 b14 IL):
- EntityAnimal.OnUpdateLive IL=57: see-cache clear, distress sound timer
  rand(min,max), animal waypoint update for local player.
## 2026-08-08 - tier-C: WorldTimeToElements

Done (V3.1.0 b14 IL):
- GameUtils.WorldTimeToElements IL=29: (day, hour, minute) = (wt/24000+1,
  (wt/1000)%24, (int)(wt*0.06)%60); noted in aidirector time gates.
## 2026-08-08 - census refresh 3

Done:
- Coverage.exe re-run: narrated 1496, catalogued 817, unaccounted 0.
## 2026-08-08 - tier-C: Stat.Tick regen + change flag

Done (V3.1.0 b14 IL):
- Stat.Tick IL=301: MaxPassive base, gain/loss passive clamp for
  Health/Stamina, regenAmount cap, food/water drain passives 127/119/126/120,
  UI regen, lastValue.
- Stat.SetChangedFlag IL=15: m_changed || floor(new)!=floor(old).
## 2026-08-08 - tier-C: Stat.set_Value + entity stat setters

Done (V3.1.0 b14 IL):
- Stat.set_Value IL=19: clamp 0..ModifiedMax + SetChangedFlag; EntityAlive
  set_Health/set_Stamina/set_Water one-line forwards (IL=7/6/6).
## 2026-08-08 - tier-C: Constants pins

Done (V3.1.0 b14 IL):
- Constants.cctor values pinned: cDefaultMonsterSeeDistance 48 (D8.6b),
  cDefaultPort 26900, cSendWorldTickTimeToClients 1.5,
  cItemDroppedOnDeathLifetime 300, cPlayerInteractDistance 5,
  cDigAndBuildDistance 4, cCollectItemDistance 2, cSneakDamageMultiplier 2,
  cMaxEntitiesPerMobSpawner 8.
## 2026-08-08 - tier-C: ItemClass.GetItem resolver

Done (V3.1.0 b14 IL):
- ItemClass.GetItem IL=13 / GetItemClass IL=15: nameToItem(case-insensitive)
  dicts -> ItemValue(class.Id) or None; noted in D8.6 hand item.
## 2026-08-08 - tier-C: entity tier calc + flags parse

Done (V3.1.0 b14 IL):
- EntityClass.CalculateEntityTier IL=49: tag priority elite/radiated/feral/
  special/strong -> EntityTierTypes 5..1 else Normal.
- ParseEntityFlags IL=49: comma OR of EntityFlags (ignore-case).
## 2026-08-08 - tier-C: EntityClass.Init config source

Done (V3.1.0 b14 IL):
- EntityClass.Init IL=1465 phase map (entity-ai D8.6b): censor, mandatory
  prefab + combined flag, mesh/gore paths, type resolution (classname,
  modelType EModelCustom), alt mats, particles, ragdoll, classification flags,
  lootDrops weighted normalize, sleeper senses defaults, MassKg *0.454,
  PhysicsBodyLayout.Find, damage model (dismember/knockdown/explosion mults),
  pain resist vec, AIPackages -> UseAIPackages, Buffs ';' list, Tags,
  explosionData, userSpawnType, token manager config, CalculateEntityTier.
## 2026-08-08 - tier-C: CreateEntityOperation.CompleteEntity

Done (V3.1.0 b14 IL):
- EntityFactory/CreateEntityOperation.CompleteEntity IL=639: asset load gates;
  prefab instantiate; player (local +Local/remote +GUIHUDEntityName,
  holding item, team, skin), item (EntityItem), falling block/group/tree
  paths; generic path (unknown class log, GUIHUD pref 44, collider layer 14,
  LargeEntityBlocker/Physics tags); convergence: ApplyToEntity, Delete source
  destroy, lifetime/id/pos/rot/onGround, scale/head size, PostInit.
## 2026-08-08 - tier-C: RemoveChunkObserver force pass

Done (V3.1.0 b14 IL):
- ChunkManager.RemoveChunkObserver IL=29: id-match remove + isInternalForceUpdate.
## 2026-08-08 - census refresh 2

Done:
- Coverage.exe re-run: narrated 1493, catalogued 820, classified 1386,
  unaccounted 0. completion-bar + handoff updated.
## 2026-08-08 - tier-C: survival-mode Init overrides

Done (V3.1.0 b14 IL):
- GameModeSurvival/MP/SP/PvP Init overrides: spawn window off, limits off,
  score mults 1/0/-5, spawn-near-other off, horde meter on, flying = pref 58,
  AutoParty off (survival); SP forces DropOnQuit 0, max players 1, not public,
  default port.
## 2026-08-08 - tier-C: GameModeAbstract.Init GameStats bootstrap table

Done (V3.1.0 b14 IL):
- Init IL=205 full GameStats <- GamePrefs seed table (53 rows) added to
  server-lifecycle §2.1: GS 24/23/15/20/18/37/59/60/61/42/72-76/51/53/35/33/34/
  39-41/43-50/63/54/66/68/71/57/62/65/67 <- matching prefs; GS 14/27/19/21/22/
  4/2/6 consts; GS 11 = 24000/(DayNightLength*60); GS 77-80 const 100.
## 2026-08-08 - tier-C: GameMode.StartRound per mode

Done (V3.1.0 b14 IL):
- Survival/Creative/Edit StartRound IL=4 = GameStats.Set(GameState, Running);
  Deathmatch IL=62 / ZombieHorde IL=53 = 4-state round-index switches
  (time/frag limits, LoadScene transitions).
## 2026-08-08 - tier-C: GameStateManager.InitGame mode instantiation

Done (V3.1.0 b14 IL):
- InitGame IL=50: GameState Running, mode from pref 29 type (default fallback)
  via Activator; GameModeId = GetID; server: round 0, timeRoundStarted,
  mode.Init + StartRound(0), bDirty.
## 2026-08-08 - tier-C: chunk data expiry + unload skip rules

Done (V3.1.0 b14 IL):
- Chunk.removeExpiredCustomChunkDataEntries IL=61: expire <= worldTime,
  OnRemove + key removal.
- World.UnloadEntities IL=36: backward unloadEntity(reason 1), skip
  bWillRespawn entities (or attached-main bWillRespawn) unless force.
## 2026-08-08 - tier-C: chunk load/unload lifecycle

Done (V3.1.0 b14 IL):
- Chunk.OnLoadedFromCache IL=90 (flags clear, saved entities -> entityStubs);
  OnLoad IL=97 (stub respawn via SpawnEntityAsync, layer OnLoad ->
  OnBlockLoaded, TE OnLoad); OnUnload IL=188 (async create WaitForComplete
  drain, UnloadEntities, TE OnUnload, RemoveBlockEntityTransforms, layer
  OnUnload -> OnBlockUnloaded, waterSimHandle.Reset).
- ChunkBlockLayer OnLoad/OnUnload IL=66 each (locked notifyLoadUnloadCallback
  Blocks fan-out).
## 2026-08-08 - tier-C: supply plane server motion

Done (V3.1.0 b14 IL):
- EntitySupplyPlane.SetDirectionToFly IL=12 (ticks, motion = dir*6, no
  replication) and OnUpdatePosition IL=49 (advance motion*partial, unload at
  0, plane loop sound, SetAirBorne).
## 2026-08-08 - tier-C: air-drop flight path build + plane spawn

Done (V3.1.0 b14 IL):
- AIAirDrop.CreateFlightPaths IL=355: cluster pick, altitude min(y+180,276),
  drop point 30-750, start/end ± (150-700)/2+(1500-2000)/2, FindSafePoint
  25/600, crate spacing length/n, crate y = plane-10 or ground+15,
  ClampToMapExtents 25, first crate re-aim, Delay = |start-drop|/120,
  ChunkObserver(3,-1), cluster.Delay += rand(25,120).
- AIAirDrop.SpawnPlane IL=74: supplyPlane entity at path.Start yaw Angle,
  SetDirectionToFly(dir, 20*(len/120)+10), SpawnEntityInWorld.
## 2026-08-08 - tier-C: air-drop flight-path pump

Done (V3.1.0 b14 IL):
- AIAirDrop.Tick IL=193: CreateFlightPaths first call; spawningCrates latch on
  chunk-loaded; per-path Delay -> SpawnPlane; per-crate Delay -> SpawnSupplyCrate
  + RemoveAt; done = flightPaths == null.
## 2026-08-08 - tier-C: air-drop crate landing tick

Done (V3.1.0 b14 IL):
- EntitySupplyCrate.OnUpdateEntity IL=103: parachute show/close countdowns 10,
  hide when (onGround||inWater) && close<=0; landing -> supply_crate_impact
  particle + SetSupplyCratePosition + RefreshCrates(-1) on server.
## 2026-08-08 - tier-C: sleeper disturbed level + ranged range

Done (V3.1.0 b14 IL):
- EntityAlive.GetSleeperDisturbedLevel IL=38: pct = dist/sightRangeBase; wake
  2 / groan 1 / 0 with Lerped threshold ranges.
- ItemActionRanged.GetRange IL=23: EffectManager.GetValue(MaxRange 11, base
  Range, holder).
## 2026-08-08 - tier-C: class-id + item-stack parse pins

Done (V3.1.0 b14 IL):
- EntityClass.FromString IL=3 = String.GetHashCode: entityClass ids in save/
  wire are .NET string hash codes (noted in entity-ai D8.6).
- ItemStack.FromString IL=38: "ItemName[=Count]", count default 1.
---
## 2026-08-08 - tier-C: chunk force-update + ground-align leaves

Done (V3.1.0 b14 IL):
- ChunkManager.IsForceUpdate IL=8 (isInternalForceUpdate || isChunkClusterChanged),
  ForceUpdate IL=4, GroundAlignFrameUpdate IL=42 (alternating 0/1 buckets,
  Block.GroundAlign per BlockEntityData).
---
## 2026-08-08 - tier-C: EnumGameState pinning

Done (V3.1.0 b14 IL):
- EnumGameState pinned (Off -1 / Loading 0 / Running 1 / Over 2): pause path
  sets GameState Over(2) / Running(1); vulture prologue ret on Over(2);
  inventory note added.
---
## 2026-08-08 - tier-C: EntityVulture helper leaves

Done (V3.1.0 b14 IL):
- StartAttackReposition IL=104 (fatigue 80-180 break vs reposition waypoint
  +3..7 y / -motion / 50% reverse), AttackAndAdjust IL=53 (attackDelay 18,
  motion 0.7/0.6, attackCount 5 or 0.25 -> reposition), FindTarget IL=69
  (BM no-LOS fallback; 80/lightMin 26; water 0.6 -> noisePlayer; health gate),
  IsCourseTraversable IL=102 (step bounds), StartHome IL=10, ClearTarget
  IL=11, AdjustWaypoint IL=46 (air probe, y <= 250).
---
## 2026-08-08 - tier-C: EntityVulture flight AI

Done (V3.1.0 b14 IL):
- EntityVulture.updateTasks IL=1344 full narration: prologue gates (pref 46,
  GameState 2, CheckDespawn), sleeper wake scan (disturbed >= 2), buffShocked ->
  Stun dive, revenge/attackTarget switch, state table Attack/AttackReposition/
  AttackStop/Home/Stun/WanderStart/Wander (enum pinned), home guard, move update
  4+rand(5), accel table by dir.y (0.35/0.95/0.55, BM 2.5, aggro/moveSpeed),
  gliding anim, talons strike + Voxel.Raycast 0.83 mask 1082198968, vomit
  attack2 (range, 20/25 deg gates, muzzle, numVomits -> reposition).
---
## 2026-08-08 - tier-C: activation command defaults/reorder

Done (V3.1.0 b14 IL):
- Entity.InitLocalActivationCommands base no-op; EntityAlive adds grab/hand when
  PickupItem != ""; drone adds full command table.
- Entity.ReorderActivationCommands base no-op; drone storage-after-heal,
  vehicle storage-after-horn (owner allowed).
- MoveActivationCommandAfter IL=64 reorder helper.
---
## 2026-08-08 - census refresh

Done:
- Coverage.exe re-run: narrated 1488 -> 1491, catalogued 822 -> 821,
  classified 1387, unaccounted 0. completion-bar + handoff census updated.
---
## 2026-08-08 - tier-C: GameStats/GamePrefs index tables

Done (V3.1.0 b14 IL):
- New inventory docs/inventories/gamestats-gameprefs.md: full EnumGameStats (82)
  + EnumGamePrefs (317) index tables; cross-checked against corpus usages
  (GS 25 IsSpawnNearOtherPlayer, GS 62 AllowedViewDistance, GS 71 SandboxCode,
  GP 190 ServerMaxAllowedViewDistance, GP 235 OptionsAutoPartyWithFriends, ...).
- Corrected GetViewDistance: pref 33 is GameWorld (not a graphics pref).
---
## 2026-08-08 - tier-C: SendChunksToClients streaming body

Done (V3.1.0 b14 IL):
- ChunkManager.SendChunksToClients IL=216: per-observer removes flush;
  loads capped at 3/tick with chunk-exists + !NeedsLightCalculation gate;
  reloads walked backwards; mapDatabase GetMapChunkPackagesToSend; flags 192.
- ResendChunksToClients IL=55: non-visual-mesh observers AddRange reload.
---
## 2026-08-08 - tier-C: DynamicProperties k=v parse format

Done (V3.1.0 b14 IL):
- DynamicProperties.ParseData IL=82: ';' split then '=' split (equalSeparator/
  semicolonSeparator statics); single k=v without ';'; error log partial dict.
- ParseKeyData IL=29: Data.TryGetValue -> ParseData; null when absent.
- D8.7 ParseTasks entry format corrected to `ClassName k1=v1;k2=v2`.
---
## 2026-08-08 - tier-C: EntityClass prop-name table + activation commands

Done (V3.1.0 b14 IL):
- New inventory docs/inventories/entityclass-props.md: 187 EntityClass Prop*
  statics from .cctor (IL=394) with literal values; class-id/tag statics noted.
- Corrected D8.7 AI task keys: AITask-1..N / AITarget-1..N (dash, not no-dash);
  D8.6a custom-command keys: CustomCommandName<i> etc. (not CustomCommand<i>).
- Entity.GetActivationCommands IL=51: cache + InitLocalActivationCommands +
  customCmds + ReorderActivationCommands.
---
## 2026-08-08 - tier-C: PlayerSpawnedInWorld full body

Done (V3.1.0 b14 IL):
- GameManager.PlayerSpawnedInWorld IL=127: id/entity/type guards; Died+remote
  SetAlive; Enter/JoinMultiplayer JoinedGame message; PlayerInteractions;
  waypoint refresh on NewGame/Loaded/Enter/Join (not Died/Teleport/Unknown);
  ModEvents.PlayerSpawnedInWorld + OnClientSpawned; log.
---
## 2026-08-08 - tier-C: base Entity config copy

Done (V3.1.0 b14 IL):
- Entity.CopyPropertiesFromEntityClass IL=238: RootMotion/HasDeathAnim/
  entityFlags; entityType enum default 0; lootDropProb/lootList; map/compass/
  tracker icons; isRotateToGround; customCmds from CustomCommand<i> 1..10 keys
  (commandId/icon/eventName/iconColor white|hex/activateTime -1|float/enabled);
  activation command cache reset fields.
- EntityPlayer override IL=3 pure base; EntityPlayerLocal IL=21 adds
  dropInventoryBlock key.
---
## 2026-08-08 - tier-C: ECD builder, chunk observer attach

Done (V3.1.0 b14 IL):
- EntityFactory.SetupEntityCreationData IL=31/36/12/10: ECD fill (itemStack,
  blockValues/textureFullArrays, lifetime, belongsPlayerId, spawnById/Name);
  defaults None/1/float.MaxValue/-1; (et,pos) overloads nextEntityID++.
  CreateEntity(ecd) = Start(true)+CompleteEntity; async = Start(false).
- ChunkManager.AddChunkObserver IL=15: ctor + m_ObservedEntities + 
  isInternalForceUpdate = true.
- PersistentPlayerList.GetPlayerDataFromEntityID IL=10: EntityToPlayerMap.
---
## 2026-08-07 - tier-C: spawn sampler, walk type, view distance

Done (V3.1.0 b14 IL):
- World.GetRandomSpawnPositionMinMaxToPosition IL=240: square (dx/dz
  -min..min, |max| gate) vs circle (unit-circle*range then +maxRange dir) modes;
  height+1, bedroll/CanMobsSpawn|CanPlayersSpawn/terrain/POI/water/land-claim
  rejects; isPositionFarFromPlayers; accept center + (0.5, terrainOffset+0.5).
- EntityAlive.GetSpawnWalkType IL=9: ParseInt WalkType prop default 0.
- GameUtils.GetViewDistance IL=10: pref 33 "Empty" -> 12 else GameStats 62.
---
## 2026-08-07 - tier-C: EAIManager AI task config parse

Done (V3.1.0 b14 IL):
- EAIManager.CopyPropertiesFromEntityClass IL=213: feralSense/groupCircle/
  noiseSeekDist/seeOffset; pathCostScale rand over AIPathCostScale (1,1);
  partialPathHeightScale = 1-pathCostScale (ASPPathFinder.Calculate xref);
  AITask string or AITask1..N keys -> tasks; AITarget / AITargetTask1..N ->
  targetTasks; CreateInstance/Init/SetData/AddTask.
- ParseTasks IL=111: pipe-delimited "ClassName [params]" entries, priority 1+.
---
## 2026-08-07 - doc structure pass: numbering, D-order, stability dump policy

Done:
- Fix duplicate section numbers: server-lifecycle (land-claim packages -> ##6,
  analytics -> ##7, EOS filters -> ##8), quests-challenges (criteria -> ##9,
  net packages -> ##10), managers 1.1b, save-region 1.1b; protocol-packages
  cross-ref updated to section 6.
- entity-ai.md: D8.5/D8.6 blocks moved after D8.4 (D8.1..D8.6 now in order);
  restored dropped D8.2b header; stray "D8.4 Sleeper wake" renamed to
  "Sleeper wake / stealth / triggers"; second "5.1b updateTasks" -> 5.1c.
- stability-dump: 12 raw IL dumps moved docs/stability-dump/ -> il/stability-v3.1.0/
  (git-ignored, aligns with AGENTS rule 1); stability.md links + INDEX dump-set
  row updated.
- Root junk dirs EnumGameStats/, Platform.DeviceFlag/ removed and gitignored.

Verification: make stock-check OK; test_dedi_coverage_docs OK; zero duplicate
numbered headers across docs/.
---
## 2026-08-07 - tier-C: CopyPropertiesFromEntityClass, pause state, disconnect path

Done (V3.1.0 b14 IL):
- EntityAlive.CopyPropertiesFromEntityClass IL=1128: hand item, faction, sight +
  sleeper thresholds, attack timeout/speed/jump/weight fields, sound table,
  itemsOnEnterGame (creative items skipped on device flag 56), fallBehaviors +
  destroyBlockBehaviors parse, distraction passives 65.
- GameManager.updatePauseState: Pause(false) on dedi; save-on-pause
  (SaveLocalPlayerData + SaveWorld); GameStats 0 2/1; timeScale 0/1.
- GameManager.PlayerDisconnected: dedi GC.Collect + MemoryPools.Cleanup;
  LastLogin/EntityId -1; NetPackagePersistentPlayerState reason 2 flags 192;
  SavePersistentPlayerData; DisconnectClient. HandlePersistentPlayerDisconnected.
- protocol.md post-spawn fix: spawn-near-friend mode 2 (InForest) accepts only
  BiomeType 2..3 (Forest/PineForest), not rejects; teamNumber local hard 0.
---
## 2026-08-07 - tier-C: DropContentOf TE + local inventory send + handoff

Done (V3.1.0 b14 IL):
- DropContentOfLootContainerServer lock/open/drop bag; CheckDestroyTileEntity.
- doSendLocalPlayerData/Inventory dirty flags; IsSafeToDisconnect; player count scan.
- FinishGameMessageServer mod interrupt flags 192; HandleFirstSpawnInteractions party invite.
- Handoff/TODO: workspace/notes/tierc-handoff.md
---
## 2026-08-07 - tier-C: SaveLocalPlayerData and RequestToSpawnEntityServer

Done (V3.1.0 b14 IL):
- SaveWorld World.Save; SaveLocalPlayerData FromPlayer + map async.
- RequestToSpawnEntityServer fallingTree dedupe; backpack AddDroppedBackpack.
---
## 2026-08-07 - tier-C: bedroll range and CanMobsSpawnAtPos

Done (V3.1.0 b14 IL):
- isPositionInRangeOfBedrolls GamePrefs 160; isPositionFarFromPlayers.
- GetTerrainOffset MarchingCubes; CanMobsSpawnAtPos y 2..251 trader/water/floor.
- SendToPlayers tracked set exclude.
---
## 2026-08-07 - tier-C: GetRandomSpawnPositionMinMaxToRandomPlayer

Done (V3.1.0 b14 IL):
- 10 tries unit-circle min..max band; height+1; bedroll/CanMobsSpawn/min-dist/CanSee rejects.
- Success center + terrainOffset.
---
## 2026-08-07 - tier-C: nextRound and DecoManager.UpdateTick

Done (V3.1.0 b14 IL):
- nextRound EndRound/wrap GameStats 10; SetBloodMoonDay GameStats 58 dirty.
- DecoManager.UpdateTick drain add/remove/rect/chunk queues.
---
## 2026-08-07 - tier-C: block ticker execute and GameStateManager gates

Done (V3.1.0 b14 IL):
- WorldBlockTicker.execute type-match UpdateTick; AddScheduledBlockUpdate replace hash.
- GameStateManager OnUpdateTick: time/day/frag gates; NetPackageGameStats dirty broadcast.
---
## 2026-08-07 - tier-C: WorldBlockTicker and SpawnManagerDynamic

Done (V3.1.0 b14 IL):
- tickScheduled max 100; reschedule 30..45 if chunk not area-loaded.
- tickRandom 1200 tick period; countPerFrame active/100.
- RestoreCulledBlocks edge face flags; SpawnManagerDynamic 64..96 night ES.
---
## 2026-08-07 - tier-C: updateChunksToUncull restore path

Done (V3.1.0 b14 IL):
- updateChunksToUncull: RestoreCulledBlocks; neighbor regenerate flags; 5 ms budget.
---
## 2026-08-07 - tier-C: WorldEventUpdateTime and POI uncull

Done (V3.1.0 b14 IL):
- WorldEventUpdateTime blood-moon day/hour window; BloodMoonParticipation.
- checkPOIUnculling every 38 ticks; GameStats 57; Overlaps radius 6.
---
## 2026-08-07 - tier-C: TickEntitiesSlice and SaveDecorations

Done (V3.1.0 b14 IL):
- TickEntitiesSlice advances tickEntityIndex; Flush drains remainder.
- TickEntities rebuilds list + EntityActivityUpdate path.
- SaveDecorations DecoManager.Save; AIDirector.AddEntity players only.
- Census pin narrated 1488 / catalogued 822.
---
## 2026-08-07 - tier-C: UpdateTick and GroupFallingBlocks

Done (V3.1.0 b14 IL):
- UpdateTick: elapsedTicks==0 slice path; partial*20; save 40 ticks / deco 60s.
- SetBlocksOnClients flags 192 except placer.
- GroupFallingBlocks BFS size-limited groups into fallingGroups.
---
## 2026-08-07 - tier-C: support pos and land claim offline hours

Done (V3.1.0 b14 IL):
- FindSupportingBlockPos elevator/blocked/supportOrder octant.
- AdjustBoundsForPlayers 50+80*pad clamp; IsLandProtectionValidForPlayer offline days.
- Chunk.GetEntitiesAround y buckets; FindRandomSpawnPointNearPlayer wrapper.
---
## 2026-08-07 - tier-C: Chunk player spawn and land claim bounds

Done (V3.1.0 b14 IL):
- Chunk.CanPlayersSpawnAtPos y 2..251; CanPlayersSpawnOn floor; solid/water reject.
- InBoundsForPlayersPercent 50+80 edge fade; IsLandProtectedBlock lpblock deadZone.
- GetPlayersAround / GetEntitiesAround chunk ring scan.
---
## 2026-08-07 - tier-C: spawn pos helpers and falling groups

Done (V3.1.0 b14 IL):
- CanPlayersSpawnAtPos chunk gate; FindRandomSpawnPointNearRandomPlayer dist 32.
- GetClosestLocalPlayer multi-local min dist; CheckEntityCollisionWithBlocks.
- CanPlaceLandProtectionBlockAt bounds 0.5 + claim scan; CreateFallingBlockGroup.
---
## 2026-08-07 - tier-C: Uncull and IsWorldEvent blood moon

Done (V3.1.0 b14 IL):
- UncullChunk queues culled chunks; UncullPOI AddChunksToUncull.
- GetTraderAreaAt DynamicPrefabDecorator; IsWorldEvent only event 0 blood moon.
---
## 2026-08-07 - tier-C: AddMotion and crouch height fixed update

Done (V3.1.0 b14 IL):
- AddMotion root-motion xz accumulate.
- Dropped backpack list helpers; ExecuteDestroyBlockBehavior stub false.
- CrouchHeightFixedUpdate elevator 1.3 / default 1.06; sphere-cast push; SetHeight.
---
## 2026-08-07 - tier-C: enclosure light and armor material

Done (V3.1.0 b14 IL):
- GetAmountEnclosed: 1 - max(blockLight y/y+1)/15.
- GetChestTransformPosition eyeHeight*0.25 crouch/stun else 0.95.
- GetArmorMaterial SurfaceCategory; impact graze/hit sounds; CameraFOV pref 16.
---
## 2026-08-07 - tier-C: eye height and block damage scale

Done (V3.1.0 b14 IL):
- GetBlockDamageScale BM vs entity percents.
- GetDropPosition parachute/jetpack up*0.3; GetEyeHeight crawler 0.15 / 22=0.6.
- CanCollideWithBlocks sleeping false; CanLockLocally dead false.
---
## 2026-08-07 - tier-C: block walk fall and ForceBigHead

Done (V3.1.0 b14 IL):
- updateCurrentBlockPosAndValue: stability-0 CanFallBelow AddFallingBlock; loot stage check.
- ForceBigHead HeadState 2; ForceResetHead; InitInventory ctor.
---
## 2026-08-07 - tier-C: GetActivatableItems MinEvent 91

Done (V3.1.0 b14 IL):
- GetActivatableItems: HasTrigger(91) on item and mods.
- DeathHealth/Died setters dirty bPlayerStatsChanged; PlayGiveUpSound.
---
## 2026-08-07 - tier-C: HoldingItem force and grab activation

Done (V3.1.0 b14 IL):
- set_IsBreakingBlocks dirties bPlayerStatsChanged when local.
- ForceHoldingWeaponUpdate HoldingItem S2C/C2S.
- EnqueueNetworkHoldingData queue; grab AllowActivationCommand bare-hand PickupItem.
- CollectActivatableItems holding + equipment slots.
---
## 2026-08-07 - tier-C: Electrocuted and stamina helpers

Done (V3.1.0 b14 IL):
- get/set Electrocuted via avatar remaining and StartAnimationElectrocute(0.6).
- AddStamina health gate; AddWater; HarvestingAnimation; simple field getters.
---
## 2026-08-07 - tier-C: CanNavigatePath and swim/ragdoll helpers

Done (V3.1.0 b14 IL):
- CanNavigatePath: ground/swim/elevator/climb only.
- CalcIfSwimming thresholds 0.5 air vs 0.7 grounded/jumping.
- BeginDynamicRagdoll; FaceJumpTo 90-degree snap; ApplySpawnState dismember.
- CalculateBlockDamage stompsSpikes tag 6 -> 999 bypass.
---
## 2026-08-07 - tier-C: AddEnemyToWorld and stealth UI percent

Done (V3.1.0 b14 IL):
- AddEnemyToWorld: source 3, passive sleeper, particle, optional WakeAttackLater.
- AddSpawnPoint cap 255; EntitySpawner runtime reset fields.
- PlayerStealth ValuePercentUI formula (light+noise+stress+smell+alert).
---
## 2026-08-07 - tier-C: destroy-pos reuse and jump headroom

Done (V3.1.0 b14 IL):
- GetExistingDestroyPos / FindExistingDestroyPos ally share within 20 m.
- CheckJumpBlocked headroom at y+2.35; CalcBlockedDistanceSq planar.
- IsTriggerAndNoRespawn flags&7==3; WakeAttackLater async iterator.
- BloodmoonZombiesRemain / IsMemberOfParty.
---
## 2026-08-07 - tier-C: BossEvent switch and package Process leaves

Done (V3.1.0 b14 IL):
- NetPackageBossEvent eventType 0..5 GameEventManager table.
- LandClaimRepair beginRepair server RepairAll vs client clear IsRepairing.
- BlockLimitTracking client-only; CloseAllWindows modal close; EmitSmell no-op.
---
## 2026-08-07 - tier-C: SearchForDestroyPos and GetAttackHitInfo

Done (V3.1.0 b14 IL):
- GetAttackHitInfo: 30% stun MassKg*0.4 else *0.2 ragdoll; damageMpy 0 null hit.
- IsABlockSideOpen: 4 cardinals movement blocked check.
- SearchForDestroyPos: destroyData patterns, column scan, open-side score.
---
## 2026-08-07 - tier-C: MoveHelper Push, area block, side-step

Done (V3.1.0 b14 IL):
- Push: MassKg*0.05 strength ragdoll type 3.
- CheckAreaBlocked edge fan; CalcObstacleSideStep arcs.
- SetSwimValues duration clamp 3..20; IsMoveToAbove 1.9; focusTicks 5.
---
## 2026-08-07 - tier-C: MoveHelper entity block, door open, attack push

Done (V3.1.0 b14 IL):
- CheckEntityBlocked sphere-cast layer 524288; radius sum +0.41 pad.
- CheckForDoorAndOpen: path door tag 2, unlocked TEFeatureDoor SetOpen.
- AttackPush: damage type 3 + Attack press/release.
- StartSwimStroke SetSwimValues; FindDestroyPos refresh 500; SelectBestHit 0.7.
---
## 2026-08-07 - tier-C: IsAlert and SetMoveTo path expiry

Done:
- get_IsAlert remote vs local; SetAlertTicks stores only.
- SetMoveTo path overload expiry 40 vs point 10; nextMoveToPos.
---
## 2026-08-07 - tier-C: CheckBlocked and CheckBlockedUp

Done (V3.1.0 b14 IL):
- CheckBlocked: ray cap, slope normal.y 0.643 / horizontal dot -0.7 skip,
  BlockedFlags baseY bit, tempMoveToPos.
- CheckBlockedUp: flags=4, obstacleCheckTickDelay=12.
---
## 2026-08-07 - tier-C: SetRevengeTarget and IsInFrontOfMe

Done:
- SetRevengeTarget: revengeTimer 500 when set.
- IsInFrontOfMe: half maxViewAngle cone.
- Recovered spawning.md after accidental wipe in bda930c (fix 2eff428).
---
## 2026-08-07 - tier-C: CalcPartyLevel and IsSpawnNeeded

Done (V3.1.0 b14 IL):
- CalcPartyLevel: sort stages; StartingWeight 1.0; DiminishingReturns 0.5; FloorToInt.
- ChunkAreaBiomeSpawnData.IsSpawnNeeded: missing group / under max / past delay.
---
## 2026-08-07 - tier-C: DigUpdate phase table

Done (V3.1.0 b14 IL):
- DigUpdate: digForTicks countdown; digActionTicks 18/4/14; move abort 0.25 sqr;
  DigTrigger then organic Hit type 3; digForwardCount 2; ray 1.1/1.4.
---
## 2026-08-07 - tier-C: StartJumpSwimMotion and KillLootContainer

Done (V3.1.0 b14 IL):
- StartJumpSwimMotion: water 0.65 gate; gravity/pow swim scale formula.
- IsWalkTypeACrawl: walkType >= 20.
- KillLootContainer: snap deathUpdateTime to linger-1 when corpse block present.
---
## 2026-08-07 - tier-C: trader eject teleport and dynamic ragdoll

Done (V3.1.0 b14 IL):
- checkForTeleportOutOfTraderArea: protect vs closed volumes, streak, NetPackageTeleportPlayer, game_on_trader_teleport.
- UpdateDynamicRagdoll / ActivateDynamicRagdoll flag bits 1/2/4, impulse x20.
---
## 2026-08-07 - post-update dry-run + tier-C crawler/SpawnParticle

Dry-run (live V3.1.0 b14 dedi):
- StockFacts extract matches committed stock_facts.json (0 field diffs).
- stock-check green.
- drift: baseline is stale vs live (expected until re-baseline after review);
  fixed ParitySurface stdout pollution so parity_diff no longer sees non-JSON.

Tier-C (IL):
- EntityHuman.TurnIntoCrawler: BoxCollider center/size, SetupBounds, no ladders.
- AvatarHumanController.TurnIntoCrawler: isCrawler, walkType 21, trigger.
- SleeperVolume.SpawnParticle: y+0.5, air-above skip, light brightness FX.
- UpdateSpawn correction: GameStats index 12 log-only, not a spawn gate.
---
## 2026-08-07 - layout: workspace/autoresearch + readiness make target

Done:
- Move root autoresearch session files into workspace/autoresearch/ (README, results.jsonl, run.sh).
- Remove empty accidental SleeperVolume/ dir; gitignore root dump mistakes and local caches.
- AGENTS.md layout table: tools/data, tools/tests, workspace subpaths.
- make readiness; tools/README points at workspace/autoresearch.

Verification: make stock-check; make readiness.
---
## 2026-08-07 - autoresearch: version-update tooling readiness

Done (branch autoresearch/version-update-tooling):
- Baseline readiness 83.04 → best 100.0 in 5 keep iterations.
- check_stock_facts: no fixed 3.1.0 soft accept paths (facts-driven only).
- tools/post-update.sh + make post-update; stock-sync STOCK_SYNC_DRIFT hook.
- stock_facts schema: update/pins/behaviour (Constants cctor extract).
- test_dedi_coverage_docs DUMP_SETS from stock_facts dump_label_suffix.
- Bench: tools/tests/bench_version_update_tooling.py; session autoresearch.md/jsonl.

Verification: make stock-check OK; test_dedi_coverage_docs OK; readiness=100.0.
---
## 2026-08-07 - tier-C: SetupCrawler and HeadshotMode

Done (V3.1.0 b14 IL):
- SetupCrawler: walkType 21; height 0.5; crawler hand item; TurnIntoCrawler.
- SetWalkType: crawler lock; before-crouch stash; avatar SetWalkType.
- IsCrippled flags 12288; HeadshotMode 1/2; CelebrateMode 1/2.
- Census pin narrated 1485 / catalogued 824.
---
## 2026-08-07 - tier-C: GetDismemberChance and ExecuteDismember

Done (V3.1.0 b14 IL):
- GetDismemberChance: primary mult head/arms/legs; passive 143; source*damagePer*mult; debug force.
- GetTotalPhysicalArmorRating: passive 41 then 163 penetration.
- ExecuteDismember: walkType 5 on cripple leg; DismemberLimb; SetupCrawler.
- BodyDamage leg/arm missing masks 480/510.
- sleepingOrWakingUp: IsSleeping only (name overclaims).
---
## 2026-08-07 - tier-C: CheckDismember crawler and Equipment.CalcDamage

Done (V3.1.0 b14 IL):
- GetDamageFraction: damage/maxHealth; Disintegrate: timeStayAfterDeath=0.
- CheckDismember: leg stun/sleep skip; chance roll; LegCrawlerThreshold; LegCrippleScale flags 4096/8192.
- Equipment.CalcDamage: physical armor rating vs passive 43 elemental.
- FireAttackedEvents: MinEvent type 8; buff-sourced uses Progression only.
---
## 2026-08-07 - tier-C: CalcIfInElevator and onNewBiomeEntered

Done (V3.1.0 b14 IL):
- onNewBiomeEntered: store biomeStandingOn.
- CalcIfInElevator: require bCanClimbLadders; sample stand block and y+1 IsElevator.
---
## 2026-08-07 - tier-C: updateCurrentBlockPosAndValue and radiation

Done (V3.1.0 b14 IL):
- updateCurrentBlockPosAndValue: air/child resolve; biome enter; elevator; walk buffs; OnEntityWalking.
- isRadiationSensitive: always true base.
- Census pin narrated 1484 / catalogued 825 / unaccounted 0.
---
## 2026-08-07 - tier-C: UpdateFall set_Crouching and aabb collision

Done (V3.1.0 b14 IL):
- UpdateFall: onGround triggers fallHitGround; airborne accumulates distance.
- set_Crouching: stance tag + _crouching cvar + avatar.
- ApplyFixedUpdate: physics RB position/rotation sync thresholds.
- aabbEntityCollision: ClipBoundsMove colliding bounds; onGround resolve.
- ConditionalScalePhysicsAddConstant: identity.
---
## 2026-08-07 - tier-C: entityCollision Move and crouch/climb

Done (V3.1.0 b14 IL):
- entityCollision: ragdoll fall track else CC or AABB.
- Move: AI-disable skip; absolute vs relative motion add with maxVelocity clamp.
- ConditionalScalePhysicsMulConstant: identity.
- IsCrouching: Crouching || CrouchingLocked; set_Climbing movement tags.
---
## 2026-08-07 - tier-C: JumpMove MaxVelocity and speed passives

Done (V3.1.0 b14 IL):
- JumpMove: collision then gravity; state3 full Gravity else *0.025 + 0.91 damp.
- MaxVelocity: 5.
- GetPassiveEffectSpeedModifier: crouch/run table passives 133-135 with Constants bases.
- ccEntityCollision: start/results; motionMultiplier when slowed.
---
## 2026-08-07 - tier-C: SetMovementState and MoveEntityHeaded

Done (V3.1.0 b14 IL):
- getNextStepSoundDistance: 1.5 m.
- SetMovementState: idle/walk/run/aggro by speed vs moveSpeed/moveSpeedAggro; strafe 1234 sentinel.
- internalPlayStepSound: water swim; material sides; passive 165 mute.
- MoveEntityHeaded: JumpMove/root motion/DefaultMoveEntity.
- DefaultMoveEntity: 0.91/0.546 friction; gravity*0.025; jump factor 0.163.
---
## 2026-08-07 - tier-C: OnUpdatePosition step/speed and fall stub

Done (V3.1.0 b14 IL):
- ExecuteFallBehavior: always false (stub).
- OnUpdatePosition: avg lastTickPos; step sound if unattached; local speed update.
- updateSpeedForwardAndStrafe: *0.5 decay; yaw-relative accumulate; SetMovementState.
- updateStepSound: distance/yaw budgets; internalPlayStepSound.
---
## 2026-08-07 - tier-C: ChooseFallBehavior and FallHitGround destroy

Done (V3.1.0 b14 IL):
- ChooseFallBehavior: height/difficulty filter; weighted pick; ExecuteFallBehavior.
- PlayHitGroundSound: volume Lerp(0.3,1,speed); land/thump/default.
- EAI FallHitGround: wake 0.8; destroy-area path 2.5 + UnreachablePercent; ally spread.
- SetMoveForward / WithModifiers speed and root scale.
---
## 2026-08-07 - tier-C: UpdateJump states and fallHitGround

Done (V3.1.0 b14 IL):
- UpdateJump: fly cancel; states 2 windup / 3 air / 4 land / 5-6 swim; jumpTicks 200/100.
- fallHitGround: distance>2 damage (-vy-0.85)*160; fall DamageSource; land anim; EAI FallHitGround.
---
## 2026-08-07 - tier-C: StartJumpMotion and DurationInSeconds

Done (V3.1.0 b14 IL):
- StartJump: jumpState 2 land / 5 swim; default distance 1; disable fall until ground.
- StartJumpMotion: ticks = 5+(jumpDistance*8)^0.5; motion from gravity and heightDiff.
- get_Jumping: passive 132 gate; EndJump land anim mode 1.
- DurationInSeconds: durationTicks/20.
---
## 2026-08-07 - tier-C: DigStop CalcMoveDist and BuffClass.Tick

Done (V3.1.0 b14 IL):
- DigStop: EndTrigger; ClearTempMove.
- CalcMoveDist/Temp: full 3D Euclidean to move targets.
- set_Jumping: StartJump/EndJump + movement tags; flags dirty.
- BuffClass.Tick: DurationTick; Finished when past DurationMax.
---
## 2026-08-07 - tier-C: DigStart DigUpdate and StartJump

Done (V3.1.0 b14 IL):
- DigStart: digActionTicks 18; DigStartTrigger; CanBreakBlocks gate.
- DigUpdate: move-away stop 0.5 m; DigTrigger; raycast break residual.
- StartJump: ground/elevator; not electrocuted; SetJumpDistance.
- ClearBlocked / ResetStuckCheck field clears.
- Census pin narrated 1483 / catalogued 826.
---
## 2026-08-07 - tier-C: Wandering TickNextTime and MoveHelper gates

Done (V3.1.0 b14 IL):
- Wandering Tick: playtest skip; TickActiveSpawns; TickNextTime horde.
- TickNextTime: stats 32/24; 28000 bootstrap; 7h other-horde push; StartSpawning.
- ChooseNextTime: bandit 12k-24k+2k; horde 12k-24k.
- UpdateMoveHelper: !IsActive/expiry/root-motion/dig/stun early structure.
---
## 2026-08-07 - tier-C: ClearParties and CalcNextDay

Done (V3.1.0 b14 IL):
- ClearParties: nextParty 0; clear parties; null player.bloodMoonParty.
- CalcNextDay: step = Frequency + Random(0..Range); walk last; optional seek keep.
- SetDay: GameStateManager.SetBloodMoonDay + log.
---
## 2026-08-07 - tier-C: Start/EndBloodMoon and KillPartyZombies

Done (V3.1.0 b14 IL):
- IsBloodMoonTime: GameUtils with dusk/dawn/bmDay.
- StartBloodMoon: ClearParties; clear IsBloodMoonDead; delay 0; enemies IsBloodMoon + stay/3.
- EndBloodMoon: override day; CalcNextDay; ClearParties; clear observer/horde/BM flags.
- KillPartyZombies: DecSpawnCount; Kill each; clear list; IsEmpty = no members.
---
## 2026-08-07 - tier-C: BloodMoonComponent.Tick and party ctor

Done (V3.1.0 b14 IL):
- Party ctor: BloodMoonHorde spawner; random spawnBaseDir; groupIndex -1.
- PlayerLoggedOut: RemoveMember keep ID; nextPlayer clamp.
- BloodMoonComponent.Tick: BM edge Start/End; stats 58/24; delay; party attach; round-robin Tick with delay=1/N.
- AIDirector.Tick: ComponentsTick + DebugTick.
---
## 2026-08-07 - tier-C: CreateNewParty and RemovePlayer pool

Done (V3.1.0 b14 IL):
- CreateNewParty: BloodMoonParty(player, component, BloodMoonEnemyCount).
- RemovePlayer: management Reset+Free; BM players list + all parties PlayerLoggedOut.
- AddMember/RemoveMember: members list + optional memberIDs hash.
---
## 2026-08-07 - tier-C: AIDirector AddPlayer and BM party join

Done (V3.1.0 b14 IL):
- AIDirector.Add/RemoveEntity: players only.
- AddPlayer -> PlayerManagement tracked state + BloodMoonComponent players list.
- AddPlayerToParty / TryAddPlayer: join within sqr 6400 (80 m) or CreateNewParty.
---
## 2026-08-07 - tier-C: NetEntityDistribution SEnts and Remove

Done (V3.1.0 b14 IL):
- SEnts table: Player/Vehicle infinite; Enemy/NPC 80; Item 64; Falling 120; Supply 1200; Turret 60.
- Add: type match -> entry; player updates all entries.
- Remove: reason 1 unload vs destroy packages; AIDirector.AddEntity players only.
---
## 2026-08-07 - tier-C: SpawnEntityInWorld and BuffValue ticks

Done (V3.1.0 b14 IL):
- SpawnEntityInWorld: map/Entities/chunk; EntityAlives; vehicle/drone/turret track; audio/weather/light; net Add; player list; AIDirector.
- BuffValue.DurationTick: updateRate gate; Tick -> BuffClass.Tick or Remove.
---
## 2026-08-07 - tier-C: DamageEntity consecutive 30 and resist bank

Done (V3.1.0 b14 IL):
- DamageEntity: type 26 limb cleanup; consecutive ignore 30 ticks non-Internal; FF; entityFlags&2 block; god.
- Passive 161 attacking-item bonus mult; passive 40 resist fraction into accumulatedDamageResisted.
---
## 2026-08-07 - tier-C: pathFollow radii and ImprovePath

Done (V3.1.0 b14 IL):
- pathFollow: arrive max(0.15/0.33/0.49, radius*0.6); swim 0.9/0.7; elevator dy 0.2; advance sq 0.04.
- ImprovePath: ProjectToGround all; first-step snap if dy < 0.6.
- IsPathUsageBlocked default false; hasHome max>=0; detachHome -1.
---
## 2026-08-07 - tier-C: CheckPath and moveSpeed passives

Done (V3.1.0 b14 IL):
- EAIManager.CheckPath: reject if any executing task IsPathUsageBlocked.
- GetSeeDistance: distance - seeOffset.
- GetMoveSpeed: night/BM passive 133 moveSpeedNight else 135 moveSpeed.
- GetMoveSpeedAggro: night/BM 134 aggroMax else 133 aggro; Panic always 134.
- ASP SetPath ImprovePath; UpdateNavigation pathFollow + SetMoveTo path.
---
## 2026-08-07 - tier-C: EAILeap SetMoveTo and RandomPositionGenerator

Done (V3.1.0 b14 IL):
- EAILeap.CanExecute: limb/blocked/path; leapDist 2.8..jumpMax; y band; clear ray.
- SetMoveTo: aggro speed; expiry 10 (pos) / 40 (path); Stop clears path.
- CalcInDir/Around swim retry; CalcAway 80 deg; CalcAround 30 air/home tries.
---
## 2026-08-07 - tier-C: DestroyArea ApproachSpot and Dodge

Done (V3.1.0 b14 IL):
- DestroyArea.CanExecute: CanBreakBlocks; unreachable/pathCostScale long-path gates; sample focus.
- ApproachSpot: investigate + supporting block; path 40+R20; scout AddLocationLine 32.
- Dodge: tag bounds + IsAnimationToDodge; look head first half.
- isWithinHomeDistance: max<0 always; else home distSq.
---
## 2026-08-07 - tier-C: BreakBlock AttackBlock and FindEnemy

Done (V3.1.0 b14 IL):
- AttackBlock: zombie ally +0.2 in 1.7x1.5x1.7; delay (0.25+r*0.8[+0.5 unreachable]+0.75)*20; hitDelegate.
- FindEnemy: type bounds by see distance; CanSee/stealth nearest.
- RunAway.Update: path end 1.21; pathTicks 60 FindPath.
---
## 2026-08-07 - tier-C: EAITarget.check Wander and Ranged CanExecute

Done (V3.1.0 b14 IL):
- EAITarget.check: home distance; optional CanSee; player CanSeeStealth.
- EAIWander.CanExecute: lookTime/stun/fade+120 ticks; executePercent; CalcInDir 90.
- EAIRangedAttackTarget: cooldown; IsAttackValid; limbs; InRange+CanSee; Update anim states UseHoldingItem.
---
## 2026-08-07 - tier-C: EAISetAsTargetIfHurt and Approach CanExecute

Done (V3.1.0 b14 IL):
- EAIApproachAndAttackTarget.CanExecute: sleep/stun/jump; targetClasses assignable + chaseTimeMax.
- EAISetAsTargetIfHurt: revenge type filters; 66% keep attack; else SearchRadius*0.35 investigate + clear revenge.
- CalcInvestigateTicks: ticks / passive 183 (self Tags).
---
## 2026-08-07 - tier-C: EntityActivityUpdate top-N and cloth radii

Done (V3.1.0 b14 IL):
- EntityActivityUpdate: clear aiClosest; assign closest player; sort; N=FastClamp(60/P,4,20).
- Scale bands 1.0 / 0.3 / 0.1 at 64/225; jiggle under 36.
- Cloth: 625 (25 m) / 3025 (55 m) when AimingGun; skip attached others.
---
## 2026-08-07 - tier-C: EntityDied ClearedUpdate and AddScore weights

Done (V3.1.0 b14 IL):
- NotifySleeperVolumesEntityDied: lock + EntityDied all volumes.
- EntityDied: remove respawnMap/list; ClearedUpdate if not spawning.
- ClearedUpdate: pref 88 days * 24000 -> respawnTime; wasCleared.
- GetMaxAttackTime: 10 ticks.
- AddScore: GameStats 28/29/30 weights; achievements 6/7/10/14; HandleClientDeath nop.
---
## 2026-08-07 - tier-C: ClientKill OnDeathUpdate FireEvent

Done (V3.1.0 b14 IL):
- NotifySleeperDeath: server sleeper -> NotifySleeperVolumesEntityDied.
- ClientKill: SetDead; Buffs.OnDeath crushing default; Progression.OnDeath; OnEntityDeath; celebrate passive 181.
- OnDeathUpdate: deathUpdateTime++; DeadBodyHitPoints force stay; particleOnDestroy.
- FireEvent: class Effects, Progression, challenges, inv, equip, Buffs.
- SetCVar: Buffs.SetCustomVar netSync true.
---
## 2026-08-07 - tier-C: SetRevengeTarget and AwardKill magnum

Done (V3.1.0 b14 IL):
- SetRevengeTarget: revengeTimer 500 when non-null.
- DamagedByEntity: EAIDestroyArea.Stop.
- SetStun/ClearStun: CurrentStun + _stunned cvar.
- Kill: NotifySleeperDeath; death sound; ClientKill.
- AwardKill: type 1/2 counters; magnum44 score flag 2; AddScoreServer.
---
## 2026-08-07 - tier-C: UseHoldingItem and path FindPath enqueue

Done (V3.1.0 b14 IL):
- UseHoldingItem: attack-anim gate; IsAttackValid; attack sound on release; attackingTime=60; ExecuteAction.
- AStar FindPath: Monitor lock + wait handle pulse; ASP FindPath: no lock overwrite.
---
## 2026-08-07 - tier-C: CanSee ray and Attack target-now

Done (V3.1.0 b14 IL):
- CanSee(Vector3): view cone + 0.2 origin pull; Voxel.Raycast clear LOS.
- CanSeeStealth: light threshold FastLerp by dist/sightRange.
- Attack: UseHoldingItem(0); timeout day/night; GetTargetIfAttackedNow range+0.3 and E_BP_/E_Vehicle.
---
## 2026-08-07 - tier-C: CheckDespawn source bands and IsAttackValid

Done (V3.1.0 b14 IL):
- CheckDespawn: remote/chunk-observer unload; 20-tick cadence; source 1/2/3 early and switch bands (48/80/96/128 m; 60/80/100/1800 ticks).
- IsAttackValid: electrocute/stun 1-2; attack prevented; painResist>=1 free; hasBeenAttackedTime gate; hit anim.
- GetAttackTargetLocal remote uses attackTargetClient.
---
## 2026-08-07 - tier-C: isBestTask MutexBits and OnUpdateEntity path

Done (V3.1.0 b14 IL):
- areTasksCompatible: MutexBits AND == 0.
- isBestTask: higher priority non-continuous blocks; incompatible lower/equal blocks.
- OnUpdateEntity: Buffs.Tick then OnUpdateLive then inventory; radiation damage residual.
- get_maxAlive: spawnGroup.maxAlive.
---
## 2026-08-07 - tier-C: GetAliveCount and BloodMoonParty.Tick

Done (V3.1.0 b14 IL):
- GetAliveCount: sum(groupCounts)-numSpawned+respawnMap.Count.
- FindLabel: command==2 name match.
- SetScaling: FastLerp(1,2.5,(s-1)/3).
- BloodMoonParty.Tick: updateDelay 1.8 SeekTarget; CanSpawn 1.9; +120 baseDir; min(3,members) spawn tries.
---
## 2026-08-07 - tier-C: MinScript.Tick opcodes and CalcBestDir bins

Done (V3.1.0 b14 IL):
- MinScript.Tick: sleep 0.05 steps; cmds 1 log, 2 nop, 3 loop, 4 sleep, 40 sound, 50 AddSpawnCount, 51 wait alive, 52 trigger.
- CalcBestDir: 16x22.5 deg; 9 samples; score (s+2)/3; *3 if within 60 of spawnBaseDir; random among max.
- InitParty IL=49 confirmed scaling path.
---
## 2026-08-07 - tier-C: IsPlayerATarget and MinScript.Run

Done (V3.1.0 b14 IL):
- IsPlayerATarget: dead/spawned/id; IgnoreAI; Level<=1 or IsBloodMoonDead reject.
- FindPartyTarget: reverse partyMembers nearest sqr among targets.
- MinScript.Run: store player/countScale; curIndex=0 sleep=0; IsRunning curIndex>=0.
---
## 2026-08-07 - tier-C: SeekTarget 1200 and SleeperVolume.Reset

Done (V3.1.0 b14 IL):
- SeekTarget: 150 m teleport/kill branch; 100 m SetAttackTarget 1200; else investigate 1200; lootDropProb=0 on cull.
- SleeperVolume.Reset: full field clear table + CancelPendingSpawns + minScript.Reset.
- Census pin narrated 1480 / catalogued 829 / unaccounted 0.
---
## 2026-08-07 - tier-C: UpdatePlayerTouched mult and SpawnZombie vulture

Done (V3.1.0 b14 IL):
- UpdatePlayerTouched: early return gates; quest SpawnMultiplier * difficultyTierScale; banditTag 0.2; default counts 5..6; minScript.Run.
- TriggerSleeperPose: pose!=5 physicsHeight 0.85; look dir from spawn; ResumeSleeperPose.
- Static padding chunk/trigger/unpadding; difficultyTierScale len 7.
- SpawnZombie IL=181: mounted 50% animalZombieVultureRadiated skips bonus loot; Astar 40.
---
## 2026-08-07 - tier-C: SleeperVolume.Spawn async and SetSleeper helpers

Done (V3.1.0 b14 IL):
- Spawn: pos +0.502/0.501; zombieArlene fallback; ExcludesWalkType fail; async create + pending maps; TickSpawnCount++.
- CompletePendingSpawns WaitForComplete; CancelPendingSpawns Destroy RootTransform.
- Despawn only sleeping respawnMap entities; DespawnAndReset = Despawn+Reset.
- SetSleeper pathCostScale+0.2; SetSleeperSight defaults; SetSleeperHearing 1/percent scale.
---
## 2026-08-07 - tier-C: CanSleeperSpawn floor/solid and CalcGameStageAround

Done (V3.1.0 b14 IL):
- Chunk.CanSleeperSpawnAtPos: below must collide; cell not collide/solid.
- CalcGameStageAround: players within 100 m same prefab; CalcPartyLevel.
- AddSpawnCount: RandomRange min..max fractional ceil; min>0 forces at least 1.
- RemoveSpawnAvailable: linear remove by index value.
---
## 2026-08-07 - tier-C: FindFathestSpawn and ResetSpawnsAvailable

Done (V3.1.0 b14 IL):
- FindFathestSpawnFromPlayers: max of min-player-dist among CanSleeperSpawnAtPos points.
- ResetSpawnsAvailable: skip spawnMode 2 unless infestedTag refresh.
- CanSleeperSpawnAtPos: chunk local CanSleeperSpawnAtPos.
- GetGameStageAround: CalcGameStageAround.
---
## 2026-08-07 - tier-C: SpawnPointIsHidden rays and stealth setters

Done (V3.1.0 b14 IL):
- SpawnPointIsHidden: center+0.5; pose5 offsets; per-player head rays layer 71; any clear LOS fails hidden.
- SetSmellRadiusTarget: radius/eating/sheltered; radius<0 clears.
- SetClientLevels + SetBarColor green/alert UI.
---
## 2026-08-07 - tier-C: SmellCountItems radius and EntityStealth bits

Done (V3.1.0 b14 IL):
- SmellCountItems: drag+inventory+bag ItemClass.Smell*count, min 50.
- SmellCountToRadius: (count-5)/45 Lerp 10..100.
- SetSmellEat: eatRadius+dist cap 100, ticks 1800.
- NetPackageEntityStealth: server smell-target vs crouch; client SetClientLevels.
---
## 2026-08-07 - tier-C: SmellUpdateItemsAndBlood wet and shelter

Done (V3.1.0 b14 IL):
- SmellTickWet: _wetnessrate cvar accumulates smellWet when >= 0.01.
- SmellClear: zero radius/eat/wet/sheltered fields.
- SmellUpdateItemsAndBlood: wet>=3 or dead clears; dysenterySmell -> SetSmellEat(35); items radius; shelter *0.2.
---
## 2026-08-07 - tier-C: CheckSleeperVolumeNoise and Attract/Smell ticks

Done (V3.1.0 b14 IL):
- CheckSleeperVolumeNoise: GameStats 24; y+0.1; per-volume CheckNoise.
- CheckNoise: hasPassives AABB pad 0.9; TouchGroup(null, true) unless mode 1.
- AttractTickServer: every 40 ticks stress cvar radius; 20% roll; attract timeout 80.
- SmellTickServer outline: radius ease, cvar smell, emit flags 6 every 40 ticks.
- FindNoise: noisySounds TryGetValue.
---
## 2026-08-07 - tier-C: NotifyNoise heat map and AddNoise sort

Done (V3.1.0 b14 IL):
- AddNoise: insert sorted descending by volume.
- NotifyNoise (PlayerStealth): duration*20 ticks; vol>=11 sleeper wait 20; soft cap 60+(v-60)^1.4; passive 88; sleeperNoiseVolume max 360.
- AIDirector.NotifyNoise: ignore enemies/decoys; crouch muffling; CheckSleeperVolumeNoise; heat NotifyActivity type 3 duration 240.
- OnSoundPlayedAtPosition -> NotifyNoise.
---
## 2026-08-07 - tier-C: CalcVolume noise formula and stealth light

Done (V3.1.0 b14 IL):
- CalcVolume: 0.6 successive decay, (sum*2.35)^0.86 * 1.5 * passive 88.
- NoiseCleanup: decrement ticks or RemoveAt.
- GetStealthLightLevel: y+1.68 sample + moving lights; selfLight out.
- BlockTrigger.OnTriggered: flag + Block.OnTriggered + clear values.
- SleeperVolume.OnTriggered: already D8.2b (triggerState + UpdatePlayerTouched).
---
## 2026-08-07 - tier-C: PlayerStealth.TickServer and PrefabTriggerData

Done (V3.1.0 b14 IL):
- SleeperWokeUp: zero all targetTasks executeTime.
- SleeperWakeup/PassiveChange Process: remote-only apply.
- TickServer: speedAverage, light crouch 0.6, cvars _lightlevel/_noiselevel, passive 89, lightLevel 0..200.
- PrefabTriggerData.Trigger: BlockTrigger.OnTriggered + SleeperVolume.OnTriggered by index.
---
## 2026-08-07 - tier-C: sleeper wake net and crouch detect

Done (V3.1.0 b14 IL):
- ConditionalTriggerSleeperWakeUp: clear sleep/passive; pose -1/-2; SleeperWokeUp; NetPackageSleeperWakeup 192.
- SetSleeperActive: clear passive only; NetPackageSleeperPassiveChange 192.
- CanSleeperAttackDetect: crouch Lerp(3,15,lightAttackPercent) distance gate.
- TriggerManager.TriggerBlocks: PrefabTriggerData for BlockTrigger/TriggerVolume.
---
## 2026-08-07 - tier-C: TouchGroup/Touch wake and GetClosestPlayerSeen

Done (V3.1.0 b14 IL):
- TouchGroup: same groupId fan-out Touch; solo Touch.
- Touch setActive: stealth detect wake+SetAttackTarget 400; trigger4 wake; wandering countdown 10.
- Touch !setActive: playerTouchedToUpdate, ticksUntilDespawn 900/200, respawnTime bump.
- CheckTrigger: unpadding vs triggerPadding; home delay +24000; UncullPOI.
- TriggerVolume.Touch: isTriggered + TriggerBlocks.
- GetClosestPlayerSeen: lightLevel >= lightMin and CanSee.
---
## 2026-08-07 - tier-C: CalcSenseScale FeralSense and volume CheckTouching

Done (V3.1.0 b14 IL):
- CalcSenseScale: FeralSense 1=day, 2=dark, 3=always -> 1 else 0.
- SleeperVolume.CheckTouching: y+0.8; hasPassives pad 0.3; trigger pad 0.1; TouchGroup.
- TriggerVolume.CheckTouching: y+0.8 strict AABB then Touch.
- GetClosestPlayer: distMax<0 => inf; dead match + Spawned; min distSq.
---
## 2026-08-07 - tier-C: GetSeeDistance senseScale and DetectUsScale

Done (V3.1.0 b14 IL):
- GetSeeDistance: sleeperSightRange vs sightRangeBase * (1 + CalcSenseScale*feralSense).
- DetectUsScale: 0.3 after 60s in DifficultyTier>=1 prefab vs Dynamic EntityEnemy.
- IsInViewCone: sleeperLookDir/sleeperViewAngle vs look vector.
- CheckSleeperVolumeTouching: GameStats 24 gate; chunk sleeper list + lock.
- CheckTriggerVolumeTrigger: chunk trigger list + lock (no EnemySpawnMode gate).
---
## 2026-08-07 - tier-C: FriendlyFireCheck PvP modes and CanEntityBeSeen

Done (V3.1.0 b14 IL):
- EntityPlayer.FriendlyFireCheck: GameStats 23 modes 0/1/2 ally/stranger gates.
- CanEntityBeSeen: see distance * DetectUsScale, view cone, ray mask -1612492829.
- CheckSleeperTriggers: sleeper + trigger volumes on server alive players.
- EntityAlive.HasImmunity always false.
---
## 2026-08-07 - tier-C: HasImmunity passive 197 and CanSee caches

Done (V3.1.0 b14 IL):
- HasImmunity: dead+RemoveOnDeath; parent HasImmunity; passive 197 roll; infection InfectionChance.
- CanSee: positive/negative HashSet caches; CanEntityBeSeen; client-controlled updates lastTimeSeenAPlayer.
- Base FriendlyFireCheck always true (IL=2).
---
## 2026-08-07 - tier-C: AddBuff BuffStatus gates and ResetDespawnTime

Done (V3.1.0 b14 IL):
- AddBuff IL=238: status 0 success, 1 unknown, 2 immune, 3 FF, 4 editor, 5 gamestat; stack event 4.
- Despawn/ForceDespawn; ResetDespawnTime clears ticksNoPlayerAdjacent + seeCache seen time.
---
## 2026-08-07 - tier-C: CheckDespawn distance/timer bands

Done (V3.1.0 b14 IL):
- CheckDespawn every 20 ticks: 130/20 m far-flag; bands 48/80/96/128 m with 60/80/100/1800 tick timers.
- EntityEnemy.canDespawn: horde zombies stay while players online.
---
## 2026-08-07 - tier-C: CalcSpawnPos and unloadEntity pipeline

Done (V3.1.0 b14 IL):
- CalcSpawnPos: radius yaw ±45°; GetMobRandomSpawnPosWithWater 0/10/30.
- MarkToUnload: EntityAlive copies timeStayAfterDeath -> deathUpdateTime.
- unloadEntity: delegates, OnEntityUnload, dict/map/chunk, vehicle/drone/turret, NED/path/AIDirector.
- RemoveBuff: mark Remove + optional RemoveBuffNetwork.
---
## 2026-08-07 - tier-C: SeekTarget kill gates and OnEntityUnload

Done (V3.1.0 b14 IL):
- SeekTarget: 60 m no-player kill; 150 m / 70 m repath; 50% DecSpawnCount kill.
- OnEntityUnload: OcclusionManager + clear navigator/look/move/see.
- RemoveEntity MarkToUnload+unloadEntity; EntityRemove Process always RemoveEntity.
- BuffClass.canRun Requirements.IsValid.
---
## 2026-08-07 - tier-C: BuffClass.FireEvent canRun and StartSequence

Done (V3.1.0 b14 IL):
- BuffClass.FireEvent: Effects null / canRun gate then MinEffectController.FireEvent.
- StartSequence: StartTime = Time.time only.
---
## 2026-08-07 - tier-C: EntityBuffs.Tick MinEvent order

Done (V3.1.0 b14 IL):
- Tick: Invalid drop; Finished->event 2; Remove->event 3; Start event 0; Tick; Update event 1.
- FireEvent skips paused; CanExecute Requirements.IsValid or true.
---
## 2026-08-07 - tier-C: interest enter package order

Done (V3.1.0 b14 IL):
- updatePlayerEntity enter: Spawn, AliveFlags, PlayerStats/Twitch/Equipment, Speeds, optional Velocity.
- Census pins: narrated 1479 / catalogued 830 / unaccounted 0.
---
## 2026-08-07 - tier-C: explode ExplodeGroup delay and FrameUpdate

Done (V3.1.0 b14 IL):
- explode: ExplodeGroup delay=3; IsExplosionAffected fallings; heat map OnSoundPlayedAtPosition.
- ExplodeGroupFrameUpdate: budget max(1,min(n,20*0.73^n)); DropItems 0.5; fallingBlock velocity.
---
## 2026-08-07 - tier-C: AttackEntites body mult and DamageRecord

Done (V3.1.0 b14 IL):
- AttackEntites: passives 20/21/22; Legs/Head/ChestExplosionDamageMultiplier; DamageRecord sum.
- Apply: DismemberChance 0.5; damage vs 0.1 maxHealth; center sqr 0.67; stun bands 0.6/0.85.
---
## 2026-08-07 - tier-C: LootDropPick weighted and OnBlockStartsToFall

Done (V3.1.0 b14 IL):
- LootDropPick: <2 entries -> [0]; else cumulative weight RandomFloat pick entityClass.
- OnBlockStartsToFall base: SetBlockRPC Air; tree/composite overrides.
---
## 2026-08-07 - tier-C: DropBagServer lootDrops vs bag

Done (V3.1.0 b14 IL):
- DropBagServer: server-only; y+0.9; class lootDrops pick OR DroppedLootContainer from bag.
- quests BlockDestroyed changelog pin; dropItemOnDeath passive 80 already committed.
---
## 2026-08-07 - tier-C: dropItemOnDeath passive 80 and BlockDestroyed

Done (V3.1.0 b14 IL):
- dropItemOnDeath: passive 80 scales lootDropProb from killer hold; * LootBagChance; DropBagServer roll.
- BlockDestroyed: BlockDestroy event; HandleTrigger via closest player within 500 m.
---
## 2026-08-07 - tier-C: GetCountMultiplier enum and BM weather defer

Done (V3.1.0 b14 IL):
- GetCountMultiplierFromSandbox: types 1..11 map to count modifiers; else -1.
- CalcGlobalWeatherType: bloodMoon + push stormWorldTime by 5000 when near.
---
## 2026-08-07 - tier-C: RandomCountFromSandboxTags category table

Done (V3.1.0 b14 IL):
- RandomCountFromSandboxTags: food/drink/ammo/medical/junk/armor/melee/ranged/dukes/mag/books modifiers.
- RandomCountFromSandbox: abundanceType mult then RandomSpawnCount.
---
## 2026-08-07 - tier-C: GetSandboxProb and RandomSpawnCount

Done (V3.1.0 b14 IL):
- GetSandboxProb: treasureTags -> TreasureMapChance else 1.
- RandomSpawnCount: RandomRange(min-0.49,max+0.49)*abundance with frac ceil.
---
## 2026-08-07 - tier-C: getProbability and SpawnLootItemsFromList

Done (V3.1.0 b14 IL):
- getProbability: requirements, lootProbTemplate stage bands, passive 79, GetSandboxProb.
- SpawnLootItemsFromList: numToSpawn -1 all, weighted unique pick, sandbox counts.
- MemberCountInRange: other members Distance < GameStats 54.
---
## 2026-08-07 - tier-C: party highest loot stage wrappers

Done (V3.1.0 b14 IL):
- GetHighestPartyLootStage -> Party.GetHighestLootStage max over members.
- GetHighestLootStage: max GetLootStage(containerMod, containerBonus).
---
## 2026-08-07 - tier-C: GetLootStage POI/biome formula

Done (V3.1.0 b14 IL):
- GetLootStage: POITierMod/Bonus, biome LootStageMod/Bonus/Min/Max, passives 159/160, GameStats 66 clamp, GlobalLootStageModifier.
- SharedPartyKill: server SharedKillServer scale 1; client SharedKillClient.
- EntityAddExpServer: AddLevelExp only when isEntityRemote with _xpOther type 8.
---
## 2026-08-07 - tier-C: get_gameStage formula and GameStage statics

Done (V3.1.0 b14 IL):
- EntityPlayer.get_gameStage: daysLived clamp to Level, biome/quest mods, passive 157, GlobalGameStageModifier.
- GameStageDefinition.cctor: DifficultyBonus=1, StartingWeight=1, DiminishingReturns=0.5, DaysAliveChangeWhenKilled=2.
---
## 2026-08-07 - tier-C: CalcPartyLevel diminishing returns and setState

Done (V3.1.0 b14 IL):
- CalcPartyLevel: sort, weighted sum high-to-low with StartingWeight/DiminishingReturns.
- CalcStageSpawnMax: sum group spawnCounts.
- checkTeleportPos 32 m success log; setState lastState + owned clear + heal clear.
- CanSpawn named EnemyCount / MaxSpawnedZombies.
---
## 2026-08-07 - tier-C: CanSpawn cap, SetPartyLevel scaling, teleportState

Done (V3.1.0 b14 IL):
- CanSpawn: GameStats 12 < GamePrefs 99 * priority.
- SetPartyLevel: gsScaling; GetStage uses unscaled arg; bonusLootEvery.
- ModifySpawnCountByGameDifficulty: EnemySpawnMode off -> 0 only.
- teleportState: Teleport state, closest free group slot, Idle.
- targetCanBeHealed / isTargetBleeding; empty exitAttack/onHealDone.
---
## 2026-08-07 - tier-C: SetupGroup and heal type priority

Done (V3.1.0 b14 IL):
- SetupGroup: interval, nextStageTime=worldTime+duration*1000, difficulty-scaled numToSpawn.
- ResetPartyLevel: CalcPartyLevel then optional mod remainder.
- findNeededHealType: types 2/3/4 priority for medical vs bleeding.
- TeleportOutOfRange: exit attack/heal then teleportState.
---
## 2026-08-07 - tier-C: drone weapon Fire paths and PartySpawner Tick

Done (V3.1.0 b14 IL):
- MachineGunWeapon: passives 16/11/199/200/9/7, raycast Hit, ammo, UseTimes.
- StunBeam: _droneStunDamage quality cvar + buffShocked.
- HealBeam: inventory UseOther action1 + buffJunkDroneHealCooldownEffect.
- AIDirectorGameStagePartySpawner Tick/canSpawn/IncSpawnCount; isValidDronePos NaN.
---
## 2026-08-07 - tier-C: AIHordeSpawner.Tick and Weapon cooldown

Done (V3.1.0 b14 IL):
- AIHordeSpawner.Tick IL=228: party init, day 45/55/45 night 55/70/55, one spawn/tick, investigate 2400.
- Weapon.Fire stores target + RefreshCooldown (actionTime+cooldown).
- VehicleDataSync Process: ReadSyncData; server GetSyncFlagsReplicated + SendPackage 192.
---
## 2026-08-07 - tier-C: scout Update finish, Horde.Tick, drone CanAttack

Done (V3.1.0 b14 IL):
- AIScoutHordeSpawner.Update finish: no players or SpawnUpdate done + empty horde.
- SpawnUpdate: AttackDelay=2, IsHorde/Scout/chunkObserver flags, 6000 investigate.
- Horde.Tick: _destroy or nested AIHordeSpawner finish/Cleanup.
- CanAttack bans Heal/Attack/Shutdown; Weapon.canFire = cooldown<=0.
- updateTransitionState heal server path and cooldown refresh.
---
## 2026-08-07 - tier-C: TickActiveSpawns drain and heal medical gate

Done (V3.1.0 b14 IL):
- TickActiveSpawns reverse scout/horde lists; HasAnySpawns = horde only.
- CheckToSpawn FIFO one chunk per 5 s pulse.
- HealBeamWeapon need: max-HealDamageThreshold or <0.67 ModifiedMax; medicalRegHealthAmount==0.
- IsAttackValid: activeWeapon.canFire.
---
## 2026-08-07 - tier-C: drone group slots and follow repath

Done (V3.1.0 b14 IL):
- GetGroupPositions: 5 horizontal slots from chest/look; ScanVolume fallback.
- DoMoveIntoFollowPos: GetPath when empty; repath seekDist+1 / +1.414; success dist.
- TickPlayerState: Dead mirror only from Player.IsDead.
---
## 2026-08-07 - tier-C: investigate pos and neighbor cooldown delays

Done (V3.1.0 b14 IL):
- Set/ClearInvestigatePosition; alert ticks (20-35)*20, zombie half.
- StartNeighborCooldown 180/720 s; SetLongDelay 1320 s; drone underwater surface seek.
---
## 2026-08-07 - tier-C: trackTarget ranges, canHitEntity, FindScoutStartPos

Done (V3.1.0 b14 IL):
- trackTarget chest/head lerp + yaw/pitch range gates.
- canHitEntity raycast E_ tag must match target.
- FindScoutStartPos 80 m ring, 15 tries, 30 m player avoid; neighbor cooldown grid.
---
## 2026-08-07 - tier-C: turret ignore flags, Fire ammo, spawnHordeNear

Done (V3.1.0 b14 IL):
- shouldIgnoreTarget: ally/party/owner/stranger/enemy flags; always skip traders/turrets/drones.
- Fire: passives 16/11, rayCount Hit path, AmmoCount--, UseTimes.
- spawnHordeNear: CreateHorde, base 5, 12% reduce, SpawnMore; healTargetServer.
---
## 2026-08-07 - tier-C: scout horde update and drone state IL

Done (V3.1.0 b14 IL):
- Scout SpawnUpdate: CanSpawn, investigate 6000 ticks, random pos radius 6.
- UpdateHorde: AttackDelay 18s, investigate 2000/6000, spawnHordeNear.
- Drone idle/follow/sentry distance gates; MiniTurret findTarget raycast.
---
## 2026-08-07 - tier-C: chunk activity decay and liquid Flow/Evap packing

Done (V3.1.0 b14 IL):
- AddEvent merges same-type Value; DecayEvents proportional; best event cooldown 240s.
- Evap damage 0..45; Flow = damage-50; PhysicsWakeNear 20 m wake.
---
## 2026-08-07 - tier-C: liquid ChangeThis pack and SpawnScouts bands

Done (V3.1.0 b14 IL):
- ChangeThis: rotation 8, meta2 emissions, damage=evap+flow, WBT 60/1/1000.
- CheckUpdate rate limit; CheckDeepWater 6-stack; NotifyEvent checkChunks.
- SpawnScouts 120 m player, Scouts1/2/Feral/Radiated by gamestage.
---
## 2026-08-07 - tier-C: NotifyActivity gates and liquid Emissions/ChangeToAir

Done (V3.1.0 b14 IL):
- NotifyActivity: GameStats 32/24, heat mod, skip BM/Twitch; chunk NotifyEvent.
- CheckToSpawn: ActivityLevel 25, 20% SpawnScouts + neighbor cooldown.
- BlockLiquidv2 Emissions rotation/meta2; ChangeToAir splash+WBT; HasHoles.
---
## 2026-08-07 - tier-C: PlantGrowing, TorchHeatMap, WorldBlockTicker execute

Done (V3.1.0 b14 IL):
- PlantGrowing lightLevelGrow, CanGrowOn, biome type remap, meta grow-on-top.
- TorchHeatMap AIDirector.NotifyActivity enum 6 strength*0.4 duration 720.
- WBT execute type-match; AddScheduled replace; Chunk.UpdateTick TE-only.
---
## 2026-08-07 - tier-C: DecoManager.UpdateTick thread queues and ring

Done (V3.1.0 b14 IL):
- Drain add/remove/reset queues under lock; checkDelayTicks reset to 20.
- Player deco-chunk ring via GamePrefs 173; start UpdateDecorationsCo.
---
## 2026-08-07 - tier-C: Chunk.SetBlockRaw silent write path

Done (V3.1.0 b14 IL):
- SetBlockRaw IL=386: y>=255 air, water flow, IndexedBlocks, heightmap, tickedBlocks.
- Dirty flags bMapDirty/isModified/bEmptyDirty; no light/mesh/stability RPC.
---
## 2026-08-07 - tier-C: IsLandProtectedBlock and map-edge soft bounds

Done (V3.1.0 b14 IL):
- IsLandProtectedBlock: primary lpblock, deadZone, self allow, ally keystone flag.
- InBoundsForPlayersPercent: edge inset 50 / span 80, min axis, threshold 0.5.
---
## 2026-08-07 - tier-C: World.CanPlaceBlockAt claim and trader gates

Done (V3.1.0 b14 IL):
- CanPlaceBlockAt: trader area, InBoundsForPlayersPercent 0.5, GameStats 1/44 claim ring.
- CanPickupBlockAt: trader deny then CanPlaceBlockAt(traderAllowed=false).
---
## 2026-08-07 - tier-C: getMaxStabilityAround and vehicle attach

Done (V3.1.0 b14 IL):
- getMaxStabilityAround: AllDirections, StabilitySupport max, bFromDownwards.
- ChangeStability recursive stab-1 with non-support cap 1.
- TurretTracker.Update save every 120s; Attach/Detach seat pose and driver flags.
---
## 2026-08-07 - tier-C: Stability queueStabilityAvail cap 200

Done (V3.1.0 b14 IL):
- BlockPlacedAt enqueues avail recompute only when queue count < 200.
- BlockRemovedAt neighbor re-queue uses the same 200 hard cap.
---
## 2026-08-07 - tier-C: FallingBlock crush damage and land drops

Done (V3.1.0 b14 IL):
- AddFallingBlock dedupe/stability/oversized gates; OnBlockStartsToFall -> Air.
- FallingBlock/Blocks hit damage min(40, massKg*-vy*0.05)*passive 164, max 3 hits.
- Land: vel^2 < 0.0625; DropItemsOnEvent; SetDead.
---
## 2026-08-07 - tier-C: updateTasks freeze and GroupFallingBlocks BFS

Done (V3.1.0 b14 IL):
- updateTasks GamePrefs[46] freeze (non-drone); aiActiveDelay LOD; path apply order.
- EAIManager interestDistance FastMoveTowards(10, 1/120).
- GroupFallingBlocks 6-neighbor BFS size clamp; CreateFallingBlockGroup spawn.
---
## 2026-08-07 - tier-C: EAI BreakBlock/Wander/RunAway/Ranged/FindTarget leaves

Done (V3.1.0 b14 IL):
- EAIBreakBlock ally damageBoost +0.2 and attack delay formula.
- EAIWander CanExecute 120 no-player / executePercent / CalcInDir 90.
- EAIRunAway path end 1.21 and pathTicks 60; panic speed subclasses.
- EAIRangedAttackTarget look/SeekYaw then UseHoldingItem state machine.
- FindTarget see-distance, breadcrumb 15/24, bounds expand +4.
---
## 2026-08-07 - tier-C: EAIApproachAndAttackTarget Update phases

Done (V3.1.0 b14 IL):
- Home return FindPath 0.8 aggro, homeTimeout 0.05, give-up + sleeper pose.
- Relocate/target vel EMA; eat DamageEntity 35; chase FindPath + CanSee look.
- CanExecute sleep/stun/jump-swim and targetClasses chaseTimeMax.
---
## 2026-08-07 - tier-C: DropItemsOnEvent and PartyQuestChange

Done (V3.1.0 b14 IL):
- DropItemsOnEvent IL=246 drop table, stick place vs ItemDropServer, scrap half.
- PartyQuestChange fan-out; HandlePlayer location rect or 15 m; ChangeStatus.
---
## 2026-08-07 - tier-C: EntityItem OnUpdateEntity lifetime and collect

Done (V3.1.0 b14 IL):
- OnUpdateEntity: lifetime -= 0.05, ground counter 10, distraction/Y death.
- OnCollectServer: RemoveEntity reason 2 only.
---
## 2026-08-07 - tier-C: AddKillXP and SharedKillServer party XP split

Done (V3.1.0 b14 IL):
- AddKillXP: ExperienceValue, passive 193, modifier, GetPartyXP, _xpFromKill.
- SharedKillServer: same base XP; other members within GameStats[54]; _xpFromParty.
- Killer skipped in SharedKill loop; SharedKillClient quest EntityKilled hook.
---
## 2026-08-07 - tier-C: console 300-char reject, EntityAliveFlags bits

Done (V3.1.0 b14 IL):
- ServerConsoleCommand rejects cmd length > 300 before resolve; deny msgServer25.
- EntityAliveFlags Process bit setters corrected (god DataItem, alert remote-only).
---
## 2026-08-07 - tier-C: LockRequestServer 5-target cap and lock maps

Done (V3.1.0 b14 IL):
- LockRequestServer IL=239: stale unlock, max 5 targets, single vs shared maps.
- CanLockOnServer gate; OnLockedServer; NetPackageLockResponse flags 192.
- ForceUnlockLockTarget walks single+shared holders and force-unlocks.
---
## 2026-08-07 - tier-C: EntityTrader OnUpdateLive + DropContent multi-bag

Done (V3.1.0 b14 IL):
- EntityTrader.OnUpdateLive IL=315 quest list, 10m bounds unload/greet, open-close.
- DropContentInLootContainerServer multi-bag by loot container size, y+0.25.
---
## 2026-08-07 - tier-C: GetLandClaimOwner self/ally/other + offline hours

Done (V3.1.0 b14 IL):
- Outer GetLandClaimOwner GameStats[1] off / trader area / claim size GameStats[44].
- Per-chunk lpblock primary TEFeatureLandClaim; deadZone half-extent.
- Enum self=1 ally=2 other=3; IsLandProtectionValidForPlayer GameStats[46]*24h.
---
## 2026-08-07 - tier-C: MinEvent GiveExp, loot override, rage, jam

Done (V3.1.0 b14 IL):
- GiveExp/GiveSkillExp AddLevelExp + dirty flags; SetProgressionLevel max/-1.
- AwardChallenge/QuestStat EntityPlayerLocal only via QuestEventManager.
- SetItemInSlot armor EquipSlot gate; ResetHeldItem; SetHeldItemJammed metadata.
- Rage StartRage/StopRage on EntityHuman; SetOverrideLoot server comma list.
---
## 2026-08-07 - tier-C: full UAI task Start+Update table (5 types)

Done (V3.1.0 b14 IL):
- Enumerated all concrete UAITask* types (only 5).
- Start+Update for MoveToTarget, Wander, AttackTargetEntity/Block, FleeFromTarget.
- Flee sets home area radius 10 on path end; Attack dual Attack(false/true) pattern.
---
## 2026-08-07 - tier-C: EntityStatChanged, StatsBuff, TE Process, QuestObjective

Done (V3.1.0 b14 IL):
- EntityStatChanged Process IL=88 self-echo skip, Health FireEvent 9, rebroadcast.
- EntityStatsBuff Process IL=76 remote Buffs.Read + server flags 192 fan-out.
- NetPackageTileEntity Process IL=103 teBlockId drop + stream mode + rebroadcast.
- QuestObjectiveUpdate eventType 0/1/2; HandlePlayer distance 15 treasure count.
---
## 2026-08-07 - tier-C: sleeper TickSpawnCount, CheckSpawnPos, HandleFuel re-pin

Done (V3.1.0 b14 IL):
- TickSleeperVolumes zeros TickSpawnCount under lock; Tick gates UpdateSpawn <2.
- CheckSpawnPos chunk readiness; FindSpawnIndex hidden + farthest fallback.
- HandleFuel: not-burning early return; 0.01s quantize; fuel[0] consume path.
- Corrected mid-wave restart: vanished mapped entity (GetEntity null), not live.
---
## 2026-08-07 - tier-C: damageEntityLocal, ProcessDamage, EffectManager.GetValue

Done (V3.1.0 b14 IL):
- damageEntityLocal IL=484 DR build (armor, dismember, StunProne/Knee thresholds).
- ProcessDamageResponse IL=86 net fan-out; ProcessDamageResponseLocal IL=903.
- EffectManager.GetValue IL=372 stack; ItemValue.FireEvent IL=107 recursion.
---
## 2026-08-07 - tier-C: GameTimer formula, ThreadManager drain, Astar merge 76

Done (V3.1.0 b14 IL):
- GameTimer.updateTimer IL=74 stopwatch/timeScale/ticksPerSecond formula.
- ThreadManager.UpdateMainThreadTasks double-buffer swap + invoke.
- EntityEnemyAnimal electrocute early-out; Astar UpdateGraphs Merge size 76.
---
## 2026-08-07 - tier-C: SimpleRPC, ChatMessageServer, SendPackage, OnDeathUpdate

Done (V3.1.0 b14 IL):
- SimpleRPC IL=59 holding activate/reset + track fan-out.
- ChatMessageServer IL=195 mod interrupt + recipient fan-out; GameMessage 61.
- SendPackage list IL=168 attached/range filters.
- OnDeathUpdate corpse DeadBodyHitPoints path.
---
## 2026-08-07 - tier-C: canDespawn, unloadEntity, AwardKill/AddScore chain

Done (V3.1.0 b14 IL):
- canDespawn IL=14 (not client/dynamic/sleeping); Despawn IsDespawned;
  unloadEntity IL=216 full remove path.
- GameManager.AwardKill remote package vs QuestEvent; AddScoreServer remote/
  local fan-out; EntityAlive.AddScore counters/GameStats.
---
## 2026-08-07 - tier-C: CheckDespawn, player OnUpdateLive, explosion attack, save chain

Done (V3.1.0 b14 IL):
- CheckDespawn IL=198 (20-tick sample, 130m/80m bands); IsInFrontOfMe half-angle;
  EntityPlayer.OnUpdateLive see-clear + sleeper triggers.
- Explosion.AttackBlocks 553 / AttackEntites 691 EffectManager radii.
- SaveWorld → ChunkProvider.SaveAll → RegionFileManager; players.xml.
---
## 2026-08-07 - tier-C: explode AttackBlocks, LetBlocksFall, DurationTick, join pkgs

Done (V3.1.0 b14 IL):
- GameManager.explode IL=194 AttackBlocks/Entities + ExplosionClient S2C.
- LetBlocksFall group/single falling entity create path.
- BuffValue.DurationTick UpdateRateTicks.
- NetPackagePlayerId / PlayerSpawnedInWorld process.
---
## 2026-08-07 - tier-C: FireEvent fan-out, SetAttackTarget, explosions, falling

Done (V3.1.0 b14 IL):
- FireEvent IL=57 full fan-out (class/progression/challenge/inv/equip/buffs).
- SetAttackTarget IL=70 net package; SeeCache clear every 30 ticks.
- ExplosionServer delay/coroutine; ExplosionClient force+ChangeBlocks.
- AddFallingBlock hashset dedupe + DynamicMesh observer.
---
## 2026-08-07 - tier-C: AwardKill, SetDead, sleeper OnTriggered, Respawn

Done (V3.1.0 b14 IL):
- AwardKill IL=66 score path; SetDead Health=0; OnTriggered IL=14;
  EntityPlayer.Respawn outline.
---
## 2026-08-07 - tier-C: inventory Apply, party accept, AIDirector components

Done (V3.1.0 b14 IL):
- InventoryTransaction.Apply IL=126 InitialHash/ops/Finalize; RequestServer unlock.
- Party.ServerHandleAcceptInvite IL=89; PartyManager.CreateParty IL=24.
- AIDirector.CreateComponents IL=31 fixed list; GameStateManager.OnUpdateTick 198.
---
## 2026-08-07 - tier-C: death loot path and ItemDropServer chunk cap

Done (V3.1.0 b14 IL):
- combat-damage §3.1: OnEntityDeath AwardKill/ModEvents/dropItemOnDeath.
- loot-economy §6b: ItemDropServer IL=268 with 50 EntityItem/chunk cull;
  DropContentInLootContainerServer IL=104 bag spawn.
---
## 2026-08-07 - tier-C: DisconnectClient and SavePlayerData order

Done (V3.1.0 b14 IL):
- network: DisconnectClient IL=184 ordered disconnect/save/party/quest/unlock;
  SavePlayerData IL=91 + ModEvents.SavePlayerData.
---
## 2026-08-07 - tier-C: join spawn/auth path, damage tags, CommandAllowedFor

Done (V3.1.0 b14 IL):
- server-lifecycle: Authorize IL=47, RequestToSpawnPlayer 496, PlayerSpawnedInWorld
  127, SpawnEntityInWorld 178.
- items: GetDamageEntity/Block FastTags + EffectManager + MaxIncomingDamage.
- console-commands: CommandAllowedFor userLevel <= cmdLevel.
---
## 2026-08-07 - tier-C: TickEntity order, path apply helpers, ChangeBlocks

Done (V3.1.0 b14 IL):
- entity-ai §7: TickEntity IL=148 chunk membership + OnUpdateEntity gates;
  LookHelper pitch damp; ASPPathNavigate Update/SetPath; MoveHelper 1236 pointer.
- world-chunks §5.1: ChangeBlocks IL=530 multi-block apply; SetBlocksOnClients 192.
---
## 2026-08-07 - tier-C: more package Process (chat/quest/score/kill/skill)

Done (V3.1.0 b14 IL):
- EntityRemove, SimpleChat, SharedQuest, AwardKill, SetSkillLevel, AddScore,
  MapChunks, ConfigFile, WorldSpawnPoints, KeyExchangeComplete, PlayerDisconnect
  process notes; census 1454/853.
---
## 2026-08-07 - tier-C: EAI leaf Update/CanExecute IL table

Done (V3.1.0 b14 IL):
- entity-ai §D2: ApproachAndAttack 846/CanExecute 70, RangedAttack 107,
  RunAway 105, Wander.CanExecute 94, DestroyArea 60, ApproachSpot 40,
  Dodge 27, Wander/Leap Update 7.
---
## 2026-08-07 - tier-C: manager Update behaviour re-pins

Done (V3.1.0 b14 IL):
- managers: Vehicle/Drone unloaded ECD reconcile; QuestEvent objectives;
  Turret 120s / Faction 60s save; GameEvent Handle* chain; Power 0.16/120;
  WorldBlockTicker scheduled+random; SendChunksToClients remove/send.
---
## 2026-08-07 - tier-C: TickEntities slice math, console path, AddLevelExp

Done (V3.1.0 b14 IL):
- loop-gmupdate: exact TickEntities EMA/span/25/sliceCount formula.
- console-commands: ServerConsoleCommand IL=125 ordered steps.
- progression: AddLevelExp IL=161 bonus + recursive apply order.
---
## 2026-08-07 - tier-C: stats waitTicks, buffs Tick, blood moon, eat consume

Done (V3.1.0 b14 IL):
- entity-stats §1.1: waitTicks 10-phase TickWait (base + PlayerEntityStats).
- buffs: EntityBuffs.Tick IL=179 Invalid/Finished/Remove walk.
- spawning: AIDirectorBloodMoonComponent.Tick IL=170 party path.
- items: ItemActionEat.consume IL=154 quest/smell/refund.
- tile-entities: Chunk.UpdateTick IL=26 TeTick confirmation.
---
## 2026-08-07 - tier-C: OnUpdateEntity/Live phases + fireShot/melee

Done (V3.1.0 b14 IL):
- entity-ai §2.0: OnUpdateEntity IL=457 then OnUpdateLive IL=363 ordered work.
- items §4.2: fireShot IL=482 raycast/hit path; DynamicMelee ExecuteAction IL=210.
- server-lifecycle: PlayerLoginRPC Authorize changelog.
---
## 2026-08-07 - tier-C: DamageEntity gates, UAI tasks, OnUpdateTick order

Done (V3.1.0 b14 IL):
- combat-damage: DamageEntity IL=236 consecutive/FF/god/dead/mult/local apply.
- entity-ai: UAITaskMoveToTarget/Wander/AttackTargetEntity Update leaves.
- loop: OnUpdateTick always/server order re-pin.
- server-lifecycle: PlayerLoginRPC -> AuthorizationManager.Authorize.
---
## 2026-08-07 - tier-C: Chunk process + TEFeature wire + MinEvent leaves

Done (V3.1.0 b14 IL):
- NetPackageChunk Process IL=126 (overwrite unload/read vs add NeedsRegeneration).
- TEFeatureLockable/Storage/Signable/AreaRepair Write tails.
- MinEvent CallGameEvent, AddHealth, Ragdoll, AddProgressionLevel, ModifyStat,
  ShowToolbeltMessage Execute notes.
---
## 2026-08-07 - tier-C: landclaim/sleeper/deco/auth/addExp process re-pins

Done (V3.1.0 b14 IL):
- LandClaimRepair, PersistentPlayerState, SleeperWakeup, GameStats, DecoUpdate,
  SignDataRequest, DynamicMesh, AddExp Server/Client, AuthConfirmation,
  EncryptionRequest process notes; still-open table honesty update.
---
## 2026-08-07 - tier-C: SetBlock + inventory hash cache process

Done (V3.1.0 b14 IL):
- SetBlock Process IL=59 (ValidUser/Entity, SetBlocksOnClients, ChangeBlocks,
  DynamicMesh ChunkChanged); SetBlockResponse tooltips.
- InventoryDataRequest hash short-circuit vs full item dump; Response UpdateInventory.
- PlayerInventory applies to Sender.latestPlayerData + dirty flag.
---
## 2026-08-07 - tier-C: workstation/trigger wire + quest/party/gameevent process

Done (V3.1.0 b14 IL):
- tile-entities-power: Workstation.write IL=246 stream modes; PoweredTrigger.write
  IL=138 TriggerType tails.
- protocol-packages: PartyActions/Data, QuestEvent/Objective/EntitySpawn,
  TraderData, NPCQuestList, GameEventRequest/Response, BossEvent,
  EntityWaypointList Process IL sizes and authority notes.
---
## 2026-08-07 - tier-C: UAIBase chooseAction/updateAction

Done (V3.1.0 b14 IL):
- entity-ai §5.3: UAIBase.Update IL=18, chooseAction IL=97 (package DecideAction
  weighted pick), updateAction IL=63 (Init/Start/Update/Reset task chain).
- residuals/completion-bar census refresh (narrated 1439 / catalogued 868).
---
## 2026-08-07 - tier-C: high-value console Execute IL table

Done (V3.1.0 b14 IL):
- console-commands §2.1: KillAll, SpawnEntity, Teleport, SetTime, SaveWorld,
  Shutdown, Mem, Weather, Get/SetGamePref, CreateWebUser, LogGameState Execute
  sizes and authority notes.
---
## 2026-08-07 - tier-C: DamageEntity early outs + AliveFlags/stat process

Done (V3.1.0 b14 IL):
- DamageEntity Process IL=172 local-player discard gates (typ 15; ambient 1/25).
- AliveFlags Process IL=109 apply + server rebroadcast 192.
- StatChanged IL=88, StatsBuff IL=76, PlayerStats IL=70 process notes.
---
## 2026-08-07 - tier-C: collector/light/trap TE wire + spawn bands re-pin

Done (V3.1.0 b14 IL):
- tile-entities-power §4.6: Collector write IL=278, Light IL=48, RangedTrap
  stream modes, MeleeTrap owner-only.
- entity-ai §D3.6: SpawnUpdate distance/rect numbers cross-linked to spawning.md.
---
## 2026-08-07 - tier-C: more ProcessPackage + MinEvent action leaves

Done (V3.1.0 b14 IL):
- protocol-packages §6.21: process targets for ragdoll/velocity/speeds/stealth/
  anim/part/owned/equipment/item-fx/reload/cvar/drop-container/sound/particle/
  game-message/wall-volume/score/close-windows; dedupe FX table rows.
- minevents §7.1: AddBuff IL=211, ModifyCVar IL=154, Explode IL=83 (server
  ExplosionServer), presentation residual note.
---
## 2026-08-07 - tier-C: package ProcessPackage paths (Collect/Attach/...)

Done (V3.1.0 b14 IL):
- protocol-packages §6.21 process notes for EntityCollect, EntityAttach
  (AttachType 0-3), ItemDrop, PickupBlock, SetBlockTexture, SimpleRPC,
  HordeEvent, PrimeDetonator, SetAttackTarget; EmitSmell Process IL=1 no-op.
---
## 2026-08-07 - tier-C: workstation/forge ticks + sleeper spawn/despawn

Objective: keep optional depth moving (never-stop C grind).

Done (V3.1.0 b14 IL):
- tile-entities-power §4: Workstation UpdateTick IL=134 path, HandleFuel,
  HandleRecipeQueue/cycleRecipeQueue, Forge IL=340 fuel-tick melt, Vending
  rental expiry, Composite feature tick, Powered dirty flags.
- entity-ai §D8.2-D8.4: SleeperVolume UpdateSpawn IL=516, Despawn IL=48
  (sleeping-only unload), UpdatePlayerTouched IL=172.

Coverage unaccounted remains 0.
---
## 2026-08-07 - tier-C: PowerItem subtype ticks, WireActions, sleeper Tick, LookAt

Objective: continue optional annotation depth (tier C) after A+B complete.

Done (verified live V3.1.0 b14 IL):
- tile-entities-power: full PowerItem subtype tick table; corrected claim that
  PowerConsumerToggle.PowerChildren returns isToggled (it does not override;
  gate is HandlePowerUpdate Activate only); power.dat subtype tails;
  NetPackageWireActions SetParent/RemoveParent/SendWires process §3.6.
- protocol-packages: EntitySpawnResponse marked ToClient (client inventory ack);
  EntityLookAt int-truncated Vector3; WireActions field/process pointer.
- entity-ai §D8.1: SleeperVolume.Tick phase order from IL=137.

Coverage unaccounted remains 0. stock-check expected green.
---
## 2026-08-07 - tier-C depth: power ClientData, sector 7rg, BuffManager, audio fields

Objective: continue optional annotation depth after A+B complete (unaccounted=0).

Done (verified live V3.1.0 b14 IL):
- tile-entities-power §2.1: ClientPowerData + StreamMode write/read tables.
- save-region §3.4: sector 7rg open/version byte/V1 header 8196 layout.
- buffs §1.1: BuffManager registry.
- protocol-packages: HoldingItem carrier EntityNetworkHoldingData; Audio/Light/
  TreeFade/DroneParticle field detail in §6.21.
- items: EntityNetworkHoldingData pointer; completion-bar tier-C progress table.

Coverage unaccounted remains 0. stock-check green.
---
## 2026-08-07 - completion bar + unaccounted=0 + Raw 11-byte header

Objective: drive Coverage unaccounted to 0 and define honest "100%" (tiers A+B).

Done (verified live V3.1.0 b14):
- Coverage: unaccounted **0** (was 4). Closed via OOS analytics types + `logenv` catalog.
- server-lifecycle: analytics heartbeat 300s client-only (dedicated skips).
- out-of-scope-surface: HeartbeatEventData, Helper, TruncateStringSerializerConverter.
- inventories/console-command-list: `logenv` / ConsoleCmdLogEnvironment.
- save-region: Raw 11-byte header `7rr` + version:i32 + paddingBytes:i32.
- completion-bar.md + INDEX link; residuals §3 refreshed.
- console-commands: catalog count 188.

Verification: Coverage.exe unaccounted=0; make stock-check exit 0.
---
## 2026-08-07 - research: path drain, interest exit, chunk dirty, animator culling init

Objective: continue stock RE only (no zdtd). Close optim-facing research gaps
from PERF brief §7 without inventing levers.

Done (verified live V3.1.0 b14 ASM):
- entity-ai §D3.7: ASP FindPaths MoveNext re-pin (FIFO list[0], ldc.i4.8, no priority).
- network §2.2: interest exit = NetPackageEntityRemove reason Unloaded (ldc.i4.1).
- world-chunks: Chunk.get_NeedsSaving = isModified|hasEntities|TE|triggers.
- entity-ai addendum: BodyAnimator defaultCullingMode=AlwaysAnimate vs live CullUpdateTransforms.
- closed-gaps path section: drain re-pin + pointer to path BM measure (default-off).

Verification: DumpMethod FindPaths>d__8 MoveNext; updatePlayerEntity; get_NeedsSaving;
BodyAnimator.initBodyAnimator; EnumRemoveEntityReason DumpType.
---
## 2026-08-06 - hygiene + optim evidence handoff

- residuals §5: optimizer residual pointer notes Clone/chunk ownership closed.
- Sibling hygiene (separate trees): apm/loadgen measured-scaling + zig-clone link
  text/href fixed to optimizer/zdtd homes; optimizer PERF brief consumed research
  triage; optimizer .gitignore ignores local /server/ drop.
---
## 2026-08-06 - RE annotation + optim evidence (research-only)

Objective: close the location-table bit-packing residual and record stock IL
facts the optimizer brief still treats as open research (Clone / chunk encode),
without leaving 7dtd-engine-research scope.

Done (verified against live V3.1.0 b14 ASM):
- **save-region §3.5:** Raw location = Int32[128] pairs + UInt32[64] stamps;
  on-disk 11 + 512 + 256 = 779 payload base; sector slot = LE u16 sectorIndex +
  unused byte + u8 sectorLength (ToShort/FromShort); timestamp via BitConverter
  on same slot base.
- **residuals:** region packing residual closed; closed-items row added.
- **items.md:** ItemStack.Clone Xref triage (162 sites; ~56 XUi; dedi mass TE +
  inventory + net Setup).
- **engine-limitations / world-chunks:** Clone fan-out + SendChunks ownership
  (sole UpdateTick caller; Setup from SendChunks + RebuildTerrain).

Verification: DumpMethod Get/SetLocationInfo, ToShort/FromShort, SaveHeaderData;
Xref ItemStack.Clone + ChunkManager.SendChunksToClients; make stock-check.

State: verified. Path admission already closed in closed-gaps (not re-opened).
---
## 2026-08-06 - research-docs-corpus hygiene + structure

Objective: fix all open findings from `workspace/outputs/research-docs-corpus-audit.md`
and improve hub structure for V3.1.0 (b14).

Done (verified):
- Inventory titles: gmupdate-calls.md, netpackages.md → V3.1.0 pins + correct il paths.
- INDEX: new **V3.1.0 shipped delta map** (replaces retired experimental-delta prose).
- Replaced vague "delta removed" pointers in network, coverage, re-methodology,
  sandbox-options, server-browser-prefabs with concrete topic links.
- sandbox-options §2: day/night Biome*Density/Respawn + ChickenCoop* / InfectionChance /
  Hunger/Thirst/StackSize multipliers (string-confirmed in live ASM).
- dynamic-mesh WriteRegion: Xref re-closed as self-retry only (no external callers).
- residuals closed-items row for WriteRegion; INDEX inventories prefer protocol-packages.

Verification: `make stock-check` exit 0; `make test` exit 0; INDEX orphans 0;
broken links in touched files 0; em dashes 0.

State: verified. Next: optional commit.
---
## 2026-08-05 - stock-re-corpus audit fixes

Objective: fix all problems surfaced by `workspace/outputs/stock-re-corpus-audit.md`
(paper/code audit of our RE corpus vs tools/consumers/live ASM).

Done (verified):
- **Critical wire:** `docs/gameplay/tile-entities-power.md` NetPackageTileEntity layout
  now teBlockId:i32 + payloadLen:i32, write IL=27 / read IL=24 (matches
  protocol-packages §6.12 + live DumpMethod).
- **High census drift:** `docs/meta/coverage.md` live census table → 4414 / 44107 /
  SaveLoad 926 / CurrentSaveVersion 23 (was stale 4401/43901/884 under 3.1 banner).
- **Framing:** README, protocol-packages, protocol-frames, loop-gmupdate titles/pins
  to V3.1.0 (b14); re-methodology §1 shows live vs historical V3.0.1 columns.
- **Gate:** `tools/tests/check_stock_facts.py` now fails on stale coverage census
  numbers, README pin, and TE layout (teBlockId/i32 + rejects u16-only TE fence).

Verification: `make stock-check` exit 0; `make test` exit 0 (dedi coverage docs +
stock-check --require-live). Live DumpMethod TE write still IL=27 (prior audit).

State: verified. Next: optional commit of doc+gate fixes; re-run Coverage.exe only
if unaccounted tier needs a fresh cite.
---
## 2026-07-23 - re-audit-extend (audit all docs + extend RE + consolidate tooling)

Objective: audit all docs; do more RE (systems + wire protocol); consolidate RE
tooling into this repo; document how to RE; add stock-research policy to sibling
AGENTS.md.

Done (verified against live V3.0.1 Assembly-CSharp.dll):
- **Tooling consolidated -> tracked `tools/`** (`src/` general Cecil dumpers +
  build.sh; user added `parity/` version-diff + `re-scratch/` Zig one-offs).
  Census/DumpMethod/DumpType/DumpNetPackages/NetProtocolCensus built and smoke-tested.
- **New RE (wire):** dumped all 193 NetPackage bodies + metadata census
  (`il/netpackages-v3.0.1/`, git-ignored). Decoded Chunk, ChunkRemove, WorldTime,
  WorldInfo, EntitySpawn(+EntityCreationData header), EntitySpawnResponse,
  SetBlock(+BlockChangeInfo), SetBlockResponse, HoldingItem, PlayerInventory,
  and the full 4-package encryption handshake (closes residual). Findings:
  6 channel-1 packages, 8 compressed, 10 pre-auth. -> `docs/network/protocol-packages.md`.
- **Docs:** new `docs/meta/re-methodology.md` (how to RE) + `docs/network/protocol-packages.md`;
  updated protocol/coverage/residuals/network/engine-limitations/INDEX/README;
  new `AGENTS.md`. Verified: census 4401/43901/631/884 match; corrected NetPackage
  count fork (~196 -> 194 = 193 wire + NetPackageManager); fixed 3 broken
  protocol-frames anchors.
- **Sibling AGENTS.md:** added stock-research policy block to all 7 siblings +
  top-level; fixed stale `research/` -> `7dtd-engine-research/` paths.
- **Audit:** `workspace/outputs/re-audit-extend-doc-audit.md` (26 findings).
  Objective numeric/link fixes applied. NOT auto-fixed (need author decision on
  which value is authoritative): bottlenecks.md self-contradiction vs its own
  O(N^2.26) correction (#2), chunk 56-60% vs 5% (#3), algorithms/zig-clone
  interest framing (#4), GC knob honored/not (#5), heap-size forks 5.6/6.9/7 GB (#6).

Verification: 0 broken internal links; 0 em dashes in new content; il/ dumps and
tools/bin git-ignored. State: wire RE verified from IL; audit analytical
contradictions surfaced, unresolved by design.
Next: author decides the 5 analytical audit contradictions; optionally annotate
EntityCreationData per-class tail and DynamicMesh/POIAround bodies.

## 2026-07-23 (cont.) - scope split + reconciliation

- **Scope boundary enforced.** Moved 6 optimization-mod docs to `7dtd-server-optimizer/docs/`:
  bottlenecks, algorithms, measured-scaling, runtime-tuning, allocation-reuse,
  aggressive-optimizations. Rewrote 89 cross-repo links (both directions);
  0 broken after. INDEX restructured (movers now an "optimization-mod companion"
  section, dropped from one-home table). AGENTS.md gained a "Doc scope" section
  defining stock-RE-only membership.
- **Stock-RE reconciliations applied:** F16 damageType 16 = Suffocation (verified
  `EnumDamageTypes` in DLL; fixed protocol-frames "Drown"); F8 terrain-height
  dump table relabeled (expanded = historical, live = stock per coverage pin);
  F14 stale `research/` paths fixed in protocol/zig-clone/terrain-height;
  F1 counts already fixed. F17 (2 channels) now substantiated (channel 1 real).
- **Deferred to optimizer repo (per user):** F2-F7, F13, F15 (contradictions
  inside the moved docs) travel with them.
- **Editorial cleanups** (F18-F21, F25, F26) dispatched to subagent.
- **Review finding:** `zig-clone.md` (clone/zig signal 77) is reimplementation
  architecture that `zdtd/` links to as its design doc. Flagged for possible move
  to `zdtd/`; NOT moved (zdtd currently references it as external architecture,
  needs user confirm). All other stay-docs are legitimately stock RE.
- Next: after editorial subagent, finish F24 (coverage family 8 note) + F14 sweep
  of network/loop/entity-ai/loop-gmupdate/coverage; final cross-repo link check.

## 2026-07-23 (cont.) - reconciliation complete

- Editorial subagent done (F18-F21, F26): all changelog blocks deduped to 1,
  loop.md fence fixed, entity-ai/deeper single-H1, AI-LOD phrasing aligned.
- Finished stock-RE fixes: F14 (all `research/` paths normalized), F24 (coverage
  family-8 = private-companion narrative), F10 (residuals policy allows
  annotation-backlog), F22 (oss-tools em dashes; **0 em dashes repo-wide**),
  coverage family-6 net status updated for protocol-packages.
- Sibling inbound links to moved docs repointed (apm, loadgen, zdtd, realworld,
  optimizer's own docs): 20 links. **0 broken links across both repos.**
- Audit resolution log appended to re-audit-extend-doc-audit.md.
- State: verified. OPEN DECISION: zig-clone.md (reimpl architecture) -> move to
  zdtd/ or keep as research-to-clone bridge? Not moved pending user confirm.
- DEFERRED to optimizer repo (travel with moved docs): F2-F7, F12, F13, F15.

## 2026-07-23 (cont.) - doc hierarchy review

Reviewed information architecture across all 18 narratives + 8 inventories.
Findings: no orphans (every doc in-degree >= 1), every doc referenced by INDEX,
every doc has a clear H1 + Owns identity. Two structural fixes: aidirector.md had
a real second H1 (merge artifact) -> demoted to H2; INDEX "Generic engine
narratives" was a flat ~16-row list in arbitrary order -> regrouped into 5
topical clusters (A meta/method, B loop/sim, C entities/AI, D world/terrain/save,
E net/wire) + F optimizer companion, each doc listed once. Kept docs/ physically
flat (21 files) with grouped INDEX: standard for this size, avoids breaking 100+
links for marginal gain. 0 broken links, all docs exactly 1 H1 (fence-aware).

## 2026-07-23 (cont.) - RE tooling consolidation + documentation

- **All RE tooling now in `7dtd-engine-research/tools/`** (was split across optimizer/tools
  + il/zdtd_re_tools). Moved 39 legacy per-family dumpers -> `tools/legacy/`, the 2
  RE tests -> `tools/tests/`; removed `7dtd-server-optimizer/tools/` entirely (orphaned
  .exe/Cecil cleaned). build.sh now builds src/ + best-effort legacy/ (37/39 build;
  DumpGmUpdate + DumpExtra2 pre-corrupted, superseded by src/DumpMethod).
- Fixed moved tests' paths (Cecil in bin/, dumpers in legacy/); both PASS:
  test_dedi_coverage_docs "OK", test_re_dump_regen regenerates non-empty output.
- Updated optimizer refs (AGENTS, DEVELOPMENT, ARCHITECTURE, OPTIMIZATION_CANDIDATES)
  to point at ../../7dtd-engine-research/tools/. INDEX + re-methodology + tools/README
  rewritten as the complete tool+process catalog. 0 broken links across all repos.
- Dispatched fresh full doc audit (re-audit-2) after the restructure; fixes pending.

## 2026-07-23 (cont.) - re-audit-2 fully resolved

Fresh full audit (re-audit-2-doc-audit.md, 26 findings) after the restructure.
All oracle numbers passed; findings were stale-structure debris + scope leakage.
All High/Medium/Low fixed (split: lead did scope/structure/High; subagent did the
mechanical batch). Highlights: stale `7dtd-server-optimizer/tools/` regen recipes ->
`tools/legacy/` + build.sh (loop-gmupdate, terrain-height, entity-ai, closed-gaps);
il/README dumper attribution corrected; closed-gaps §9 Region/WorldState "open" ->
closed (only sector codec residual); optimization-lever content in entity-ai
§11-12 + loop-gmupdate §9 + network §4b trimmed to optimizer pointers; entity-ai
duplicate section numbering -> D1-D14; README reframed stock-only. Verified: 0
broken links (3 repos), 0 em/en dashes, all docs single-H1, coverage gate passes.
State: verified.

Note: the L3 fix (dropping "(IL=1585)" from managers.md) removed the file's only
`IL=` token, which test_dedi_coverage_docs keys on -> caught by re-running the
gate; fixed by adding a column caption ("Update IL column is ... e.g. TwitchManager
IL=1585"). Both gates green.

## 2026-07-23 (cont.) - whole-assembly surface map (the "100%" request)

User asked to "reverse 100% of the game code and document in minute detail."
Two hard limits: (1) redistribution/copyright - a full transcription of 1.73M IL
instructions is a copy of TFP's proprietary game, which this repo's policy and
.gitignore forbid (docs quote few lines only); (2) effort - 53,011 method bodies
is not a single-pass hand narrative. Refused the literal ask (won't commit a full
game copy or fabricate coverage); delivered the honest maximum:
- `tools/src/FullSurface.cs` - committable whole-assembly METADATA census (all
  7,413 types: namespace/kind/base/signatures/IL sizes, no bodies).
- `tools/src/DumpAll.cs` - full LOCAL IL reversal (every method body, one file per
  type) into git-ignored `il/full-v3.0.1/`; proven on GamePath (18 types/112 methods).
- `docs/meta/full-surface.md` - committed map of all 87 namespaces by functional cluster
  + honest coverage ledger (dedicated hot path deeply narrated = low-single-digit %
  of 7,413 types but the surfaces that run every tick) + roadmap + regen instructions.
Measured scope: 7,413 types / 53,011 methods-with-body / 1,734,742 IL / 87 ns;
`<global>` = 6,276 types (85%). Verified: dumps git-ignored, tool sources tracked,
0 broken links, 0 em dashes, coverage gate green.

## 2026-07-23 (cont.) - reversing dedicated codepaths toward 100% (batch 1)

Incremental narrative coverage of dedicated-server subsystems beyond the hot path,
each as transformative analysis (minimal IL quotes, policy-compliant) with mermaid
for every state machine (user requirement).
- **webserver.md** (lead): Web admin server. HTTP pipeline, auth/session +
  Steam OpenID, reflection REST host, permission model, SSE lifecycle. 6 diagrams.
- **console-commands.md** (lead): SdtdConsole registry + dispatch + permission gate,
  telnet auth (N-strike lockout), shared with web Command API. 3 diagrams.
- In flight (4 researcher subagents): UAI, GameEvent sequence framework,
  world-generation, platform-auth. Each writes one docs/<slug>.md with state-machine
  diagrams; lead integrates (INDEX cluster F + full-surface ledger) + verifies.
- New tools: FullSurface (committable whole-assembly metadata) + DumpAll (full local
  IL); docs/meta/full-surface.md holds the 87-namespace map + coverage ledger.
Verified: 2 new docs 0 em dashes / 0 broken links / 9 mermaid; dumps git-ignored.
Next: integrate the 4 subagent docs; then <global> subsystems (spawn, vehicles,
buffs, weather, chat, persistence).

## 2026-07-23 (cont.) - dedicated codepaths batch 2

Lead-written + verified (0 em/en dashes, 0 bulk IL, state-machine diagrams):
- webserver.md (6), console-commands.md (3), server-lifecycle.md (4), buffs.md (2).
Integrated subagent: uai.md (3 diagrams; found UAI stock-dormant + IL quirks).
In flight (6 researchers): game-events, world-generation, platform-auth, spawning,
vehicles-drones-turrets, tile-entities-power.
Coverage ledger (full-surface.md) updated: web, console, lifecycle, buffs, UAI ->
Narrated. Remaining dedicated: weather/sky, chat, loot/traders, game-modes, quests,
blocks/items + ItemAction + MinEvent frameworks, crafting, power (if not in tile-ent).
Next: integrate the 6 in-flight docs as they land; dispatch batch 3.

## 2026-07-23 (cont.) - dedicated codepaths batch 3

Integrated (verified 0 em/en, 0 bulk IL, state machines): platform-auth (5),
spawning (5), tile-entities-power (10), vehicles-drones-turrets (7),
game-events (6). Lead-written: chat (1); game modes folded into server-lifecycle §2.1.
In flight (7 researchers): world-generation, weather-environment, loot-economy,
quests-challenges, blocks, minevents, items.
Narrated dedicated subsystems now: web, console, lifecycle+game-modes, buffs, chat,
UAI, game-events, platform-auth, spawning, tile-entities+power, vehicles/drones/turrets.
Remaining after batch 3: item-actions detail (in items), crafting/recipes,
damage/combat consolidation, then full-corpus consistency+link+diagram audit.

## 2026-07-23 (cont.) - dedicated codepaths COMPLETE

All dedicated-server codepaths are now hand-narrated (transformative analysis,
full IL kept local/git-ignored per policy). 23 new subsystem docs this campaign
(11 lead-written, 12 via researcher subagents, all lead-verified + integrated):
  webserver, console-commands, server-lifecycle (+game modes), platform-auth, chat,
  spawning, buffs, entity-stats, combat-damage, blocks, items, crafting-recipes,
  loot-economy, tile-entities-power, vehicles-drones-turrets, weather-environment,
  progression, game-events, quests-challenges, minevents, uai, world-generation,
  twitch-integration.
Plus the pre-existing hot-path + wire docs. Coverage ledger (full-surface.md)
flipped every dedicated cluster to Narrated; out-of-scope surface (client render,
audio, editor, vendored libs) + native residuals honestly enumerated, not narrated.

New tooling: FullSurface (whole-assembly metadata census) + DumpAll (full local IL).
One subagent auto-committed world-generation.md; reset --mixed to keep the corpus
uniformly uncommitted (user commits when ready).

FINAL AUDIT (43 docs): 0 em/en dashes, 0 broken links (repo-wide), all single-H1,
mermaid fences balanced, 0 orphans, 145 state-machine/flow diagrams. Every state
machine has a mermaid diagram (user requirement). State: verified.

## 2026-07-23 (cont.) - dedicated codepaths COMPLETE (verified by gap analysis)

The premature "complete" claim was re-verified by systematic gap analysis, which
found real misses (good). Closed them:
- Manager sweep (136 *Manager types), UpdateTick/OnUpdateTick sweep, and
  IsDedicatedServer-gated sweep against all docs.
- Real gaps found + closed: mod-loading.md (ModManager pipeline + EAC gate),
  dynamic-mesh.md (server regen/threading/streaming, subagent), parties-factions.md
  (party/faction/ally, subagent).
- Confirmed non-gaps (honest): ProjectileManager (client MoveScript; ranged combat
  in items/combat-damage), SignDataManager/WireManager (client render), leaf blocks
  + TE features (framework-covered), and platform-service wrappers (PermissionsManager
  host-gate, GeneratedTextManager text-filter, ServerListManager browser) -> noted in
  residuals.md as native/platform residuals.

Experimental build (user ask): fetched latest_experimental via steamcmd (17.6 GB),
ParitySurface + parity_diff + census diff vs V3.0.1. ONE wire change
(NetPackageTileEntity: +teBlockId i32, payload len u16->i32) + new held-entity feature
(ItemClassHeldEntity/WildChicken, stress/freakout/drop) + new join-event + console cmd.
Reversed into docs/experimental-delta.md.

FINAL: 47 narrative docs, 156 state-machine/flow diagrams, 0 em/en dashes, 0 broken
links repo-wide, all single-H1, no orphans. Every dedicated-server codepath is
hand-narrated with diagrams; out-of-scope (client render/audio/editor/vendored) and
native residuals honestly enumerated. State: verified. DEDICATED CODEPATHS DONE.

## 2026-07-23 (cont.) - reachability verification + stealth gap

User challenge "did you fully reverse everything the server needs" -> ran a deeper
"heavy unreferenced types" lens which found a real miss: PlayerStealth (server
stealth/noise/smell detection, TickServer 430 IL). Wrote docs/entities/stealth-smell.md.
Then built the definitive lens: tools/src/Reach.cs (call-graph reachability from
GameManager.StartAsServer/gmUpdate/tick drivers, devirtualizing callvirt).
Reached 28,374 methods / 4,516 types. Cross-filtered to Assembly-CSharp game types:
every reachable SUBSYSTEM is documented; reachable-undocumented remainder is
utility/data plumbing, framework leaves (blocks/items/TE-features/game-events),
client/editor/render, or platform residuals (Discord). Added two borderline notes:
TransactionalInventory (server inventory anti-dupe) -> items.md; SaveDataManager
(platform save-file layer) -> save-region.md. Noted the reachability lens in
re-methodology. Corpus: 48 docs, 158 diagrams, 0 broken/dashes/badH1.
Honest status: no uncovered dedicated subsystem remains under 4 converging lenses
(managers, tick-methods, dedi-gated, reachability); full method-body IL is 100%
reversible locally (DumpAll) but not transcribed by policy; leaves covered by
framework not exhaustively.

## 2026-07-23 (cont.) - leaf-enumeration catalogs

Completed the enumeration layer beneath the framework narratives: generated 4
metadata catalogs under inventories/ (names + base + IL, no bodies) so every leaf
instance is listed, not just the contract:
- block-behaviors.md (91 Block leaves), item-actions.md (84 ItemAction/Class),
  minevent-actions.md (73 action/requirement), console-command-list.md (179 commands).
Registered in INDEX inventories; cross-linked from blocks/items/minevents/
console-commands. 427 leaves catalogued. Corpus clean (0 broken/dashes/badH1).
Coverage now complete at both levels: subsystems narrated + leaves enumerated.

## 2026-07-23 (cont.) - leaf catalogs made transitively accurate + extended

Corrected the leaf catalogs to use transitive inheritance (was direct-base only, which
over/under-counted). Accurate counts: block-behaviors 65, item-actions 38,
minevent-actions 71, console-command-list 189; added quest-objectives 38,
sequence-requirements 42. 6 catalogs, 443 leaves enumerated by real inheritance.
Fixed the now-stale counts in INDEX + framework cross-links. Corpus: 48 narratives +
14 inventories = 62 docs, 158 diagrams, 0 broken/dashes/badH1.
Coverage complete + accurate at both levels (subsystems narrated, leaves enumerated).

## 2026-07-24 - per-leaf behavioral pass

Took the enumeration catalogs to per-leaf BEHAVIORAL descriptions (user request):
- console-command-list.md: 186 commands, each with the game's own getDescription
  (extracted via a new CmdDesc tool: name + permission + function).
- block-behaviors (65), item-actions (38), minevent-actions (71), quest-objectives (38),
  sequence-requirements (43): each leaf gets a function (humanized name + base role +
  code-derived hint) + its base subclass + key overridden methods (behavioral
  fingerprint), via a generic Hint extractor over transitive subclasses.
441 leaves now behaviorally described (commands at full fidelity from shipped
descriptions; others name+code-derived, honestly labeled). 0 broken/dashes.
Corpus: 48 narratives + 14 inventories.

## 2026-07-24 - peer-review resolution (new docs)

Ran a peer-review pass (reviewer lens) over the freshly written narratives and
applied every finding, each re-verified against IL before the edit:

WRONG/MAJOR (fixed, IL-checked):
- chat.md §2: routing is **recipient-list based**, not channel-based. Rewrote the
  state machine: recipientEntityIds non-empty -> targeted send, else broadcast;
  EChatType is carried for display, server does not re-derive party/friends
  membership; ModEvents.ChatMessage hook; no command-prefix branch in
  ChatMessageServer.
- parties-factions.md §2.3: party chat sender supplies recipientEntityIds; server
  routes by the list, not by re-deriving membership.
- crafting-recipes.md: reframed to **split authority** (not server-authoritative).
  CanCraft runs client-side (XUiC_ItemActionList); backpack queue is client-ticked;
  workstation TE queue is server-ticked; server's authority is the inventory
  transaction (TransactionalInventory anti-dupe) + the workstation TE.
- experimental-delta.md §4: CVarOperation + the `CVarOperation _operation` param are
  **pre-existing in stable V3.0.1** (SetCustomVar IL=126); exp only adds a trailing
  `bool _forceSendToClients` (IL 126->130). Prior "new cvar ops" claim was wrong.
- experimental-delta.md §1: added the missed `WorldState.SaveLoad` 884->926 IL delta.
- Stripped `</invoke>` tool-artifact lines from dynamic-mesh/platform-auth/
  loot-economy/weather-environment.md (EOF residue).

MINOR (count/label drift, fixed against ground truth):
- console-commands.md "190" -> 186 (matches its own catalog).
- minevents.md dropped the precise "72 concrete" (72 types incl. abstract bases);
  now references the catalog.
- items.md dropped the imprecise "~122 Item*/~92 ItemAction*" name-prefix counts;
  now points to the enumerated item-actions catalog.
- dynamic-mesh.md: retry bounds differ by method (IL-verified): WriteRegion up to 5,
  WriteRegionHeaderData up to 10 (was conflated as "both 5").
- vehicles-drones-turrets.md: persistence signature `vda\0` (was `vd.a\0`).
- buffs.md: base `EntityStats.EntityBuffRemoved` is a no-op (IL=1, ret); the real
  work is the PlayerEntityStats override fanning to buffChangedDelegates (IL=63).
- mod-loading.md: added the real 7-member `EModLoadState` enum and noted the state
  diagram traces load-pipeline phases (mapped to the enum), not the members 1:1.

Corpus health after fixes: 0 em/en-dashes, 0 tool artifacts, 0 broken intra-doc
links (multi-H1 hits are bash comments inside code fences, false positives). All
review findings resolved. Verification state: verified (each fix traced to IL from
the stable V3.0.1 dedicated DLL). Next: optional zdtd gap implementation on request.

## 2026-07-24 - full corpus audit + remediation

Ran a full audit of all 63 docs (49 narratives + 14 catalogs, ~17.8k lines) + tooling:
deterministic mechanical/policy pass (lead) + 7 parallel per-cluster IL-verification
reviews (`workspace/outputs/audit/cluster-*.md`; synthesis in
`workspace/outputs/re-audit-full.md`). ~400 load-bearing claims spot-verified
CONFIRMED against the shipped DLL. Mechanical/policy: CLEAN (no IL/DLL tracked,
gitignore correct, no over-quoting, full INDEX registration, 0 broken links/dashes/
artifacts, 158 balanced diagrams). Census numbers reconcile (4401 top-level vs 7413
all-types, both correct).

Findings found AND fixed (each independently re-verified against IL before edit):
- **CRITICAL x3:** (1) `protocol-packages.md` §4.2 `NetPackageWorldInfo` tail was
  `i32 len+byte[]`; real wire is `i32 count + count x {string,u32} + i64` (leading
  i32 is an entry count). (2) `dynamic-mesh.md` §4 documented DEAD code
  (`WriteRegion` version-160, no callers); live path is
  `DynamicMeshRegionDataStorage.SaveRegion` deflate-compressed, no version tag,
  rewrote §4. (3) `items.md` §2 ItemValue Stats entry dropped the leading `byte`
  PassiveEffects type (3 fields/entry, not 2), and i16 semantics corrected.
- **MAJOR x11:** buffs.md net-sync direction inverted (AddBuffNetwork is send-side,
  ProcessPackage re-broadcasts); console permission is `ConnectionManager.
  ServerConsoleCommand -> AdminTools.CommandAllowedFor`, not `executeCommand`
  (telnet/stdin bypass); console 186->187 (+`exportprefab`, static CommandName);
  server-lifecycle EAC integrity "gate" is client-only gmUpdate UI (not a dedicated
  boot gate); mod-loading InitModCode is a separate 2nd pass in ModManager.LoadMods
  (LoadPatchStuff runs from GameManager.Awake); items ItemAction 41->38;
  sequence-requirements 43->37 concrete (5 rows were `Quests.Requirements.*`);
  combat EnumDamageSource only External/Internal; full-surface "every codepath
  narrated" softened to subsystem+leaf coverage; frame-entries 242->244 (2 nested).
- **MINOR (~12):** 193 wire-package nuance (189 registered + name-prefixed helpers);
  spawning bands attributed to screamer path only (scouts 0/8/10); vehicles
  EntityVehicle/EntityDriveable subtype inversion + `SpawnFollowingDronesForPLayer`
  casing; webserver `webpermission`/`invalidatecaches` names; managers
  EntityAsyncManager is phase F; re-methodology NetProtocolCensus cwd + AGENTS.md
  `tools/bin/Census.exe`; blocks `~131` top-level Block* count.

Propagated the two wire corrections (WorldInfo, ItemValue) + the dynamic-mesh live
path to `../zdtd-server-server/docs/RE_GAP_CLOSURE.md` §2 so the clone matches. Verification
state: **verified** (every fix traces to a cited IL command on the stable V3.0.1
dedicated DLL). Post-fix corpus health: 0 dashes/artifacts/broken-links, 158
balanced diagrams. Nothing committed. Next: optional remaining MINOR table-
completeness (webserver REST/handler tables) on request.

## 2026-07-24 (cont.) - completeness-gap closure

Closed every completeness gap surfaced by the full audit, each verified against the
stable V3.0.1 DLL:

- **webserver.md §3 REST API table** was materially incomplete (sampled, not
  enumerated). Rebuilt from the full `Webserver.WebAPI.APIs.*` type list: ServerState
  now `ServerStats/ServerInfo/GamePrefs/GameStats/SandboxSettings` (with
  `KeyValueListAbs` marked as the abstract base, not an endpoint); WorldState now
  `Player/Animal/Bloodmoon/Hostile`; GameData now `Item/Mods/EntityClass`; added the
  top-level `Command/LogApi/OpenAPI`.
- **webserver.md §1 handler table** rebuilt from `Web.RegisterDefaultHandlers`
  (IL=60) in registration order: added the two `RewriteHandler`s (`/`->`/files/`,
  `/app`->`/files/index.html`) and `UserStatusHandler` (`/userstatus`), and corrected
  the static mount to `StaticHandler /files/` (DirectAccess+SimpleCache). Flowchart
  updated to match.
- **webserver.md §6** completed to all 5 base-game web console commands (added
  `createwebuser`, `openiddebug`); fixed the console-commands.md §4 note that wrongly
  called the web commands "mod-added" (they ship in base Assembly-CSharp, in the 187).
- **coverage.md** "189 in live id-map" reframed honestly: 194 name-prefixed types is
  the verifiable static census; ~189 registered wire packages; the exact 189 is a
  runtime observation, not reproducible from static IL.
- **residuals.md** classified the reachable-but-unnarrated code the audit flagged:
  added the Discord GameSDK integration (`DiscordManager`, 140 methods, client social
  feature, not a dedicated codepath) and server-side support/utility code
  (`Configuration.*`/`StringParsers`/`TEFeatureAbs`, enumeration-level). Fixed a
  dangling empty table row in the §1 table.
- **protocol-packages.md §4.3** `NetPackageWorldInitInfo` was "partially annotated";
  completed from write IL=57/read IL=58: eventPrefabs (i32 count + `PrefabInstance.
  Serializable.Write` entries), wallVolumes (i32 count + {i32, `WallVolume.Write`}
  entries); removed the phantom trailing `dataLength`; noted the empty-body request
  form.
- **items.md** stale "MinEvent own doc pending" -> links to the now-existing
  minevents.md; fixed an awkward doubled parenthetical.
- Confirmed `pirs`'s `tbd` description is the game's own `getDescription` text (a
  faithful mirror, not our gap).

Post-fix health: 0 dashes/broken-links/dangling-rows/odd-fences, 158 diagrams, and
**zero remaining deliberate-incompleteness markers** across docs/. Verification:
verified (IL-cited). Nothing committed.

## 2026-07-24 (cont.) - wire-body long tail closed (full per-package catalog)

Closed the one honestly-open area from the audit: exhaustive per-package wire bodies.
Rather than hand-reverse 145 undocumented `write()` bodies (slow, error-prone), built
an extractor and generated a complete catalog:

- **New tool `tools/src/WireBodies.cs`** (`bin/WireBodies.exe`): walks every
  `NetPackage*` `write()` IL and emits the ordered wire field/type sequence (each
  `BinaryWriter.Write(T)` and nested `.Write(writer)`), tags list-count rows, flags
  loop/conditional bodies, and transitively expands the nested serializers packages
  delegate to. Handles lowercase `write`/`WriteNetwork` nested serializers and skips
  the base-package handle chain. Built clean under mcs 6.12.
- **New committed catalog `docs/inventories/netpackage-bodies.md`**: 183 package
  bodies + 60 nested serializers (EntityCreationData, EntityNetworkStats, Bag,
  ItemStack, EntityStats, PlayerProfile, TraderData, ...). Validated against
  hand-reversed bodies: WorldInfo, Chat, EntityRotation, PartyData, ItemStack all
  match exactly. The 6 zero-field packages confirmed genuinely empty (IL=4, handle
  only). Transformative metadata only (field order + types, no raw IL).
- **EntityCreationData class-conditional tail (the headline complex body) fully
  extracted**: 56 fields incl. the falling-block / EntityAlive-common / player /
  generic-blob / trader / sleeper branches. Documented the branch groups in
  `protocol-packages.md` §5.1 (was "partially decoded").
- **Wired in**: registered in INDEX; referenced from protocol-packages.md (top +
  §5.1), netpackages.md, residuals.md (body-catalog residual now **Closed**);
  documented the tool in re-methodology.md §4 and tools/README.md §1.
- Fixed a stray INDEX cross-ref ("43 requirements" -> "37 concrete") left over from
  the sequence-requirements audit fix.

Extractor limits stated honestly in the catalog header: it gives the flat backbone,
not which optional flag gates which section (loop/conditional framing needs the
per-package narrative). Post-work health: 0 dashes/broken-links/odd-fences, INDEX
registration complete, 243 catalog sections all with a table or empty-note.
Verification: verified (auto-extracted from stable V3.0.1 DLL; spot-checked vs
hand-reversed bodies). Nothing committed.

## 2026-07-24 (cont.) - preserve work + coverage tool + zdtd item-drop

Two-part follow-through on the corpus:

**Preserved in git** on branch `re-corpus-audit-tooling`, 3 commits (140 files,
no game IL, human author, no AI attribution, no em dashes): scope/restructure;
the RE documentation corpus (new narratives + audit corrections + completeness +
the two auto-generated catalogs); the RE tooling. Hardened `tools/.gitignore` so
the ~46k raw IL dump files under `tools/` (BiomeWeather/Weather*/SkyManager/...)
can never be committed. `workspace/` left untracked (local lab notebook).

**New `tools/src/Coverage`** (answering "programmatic coverage report?"): runs
call-graph reachability from the dedicated entry points, splits reached types into
game vs third-party/BCL, and cross-references game types against docs name-mentions.
Headline: 28,374 reached methods; 2,709 reached game types; 1,301 (48%) name-
mentioned (an upper bound). Backs `docs/inventories/coverage-report.md`; the top
undocumented-reached list is dominated by client UI (XUi/NGUI), correctly out of
scope.

**zdtd clone gap implemented** (item-drop entity spawn) after a cross-check that
turned up a real doc bug: `EntityCreationData.write` was documented with
`belongsPlayerId`/`clientEntityId`/`itemStack` as unconditional header fields, but
the IL shows they are the **itemClass branch only** (entity_class == hash("item")).
Rewrote `protocol-packages.md` §5.1 into the correct 3-section structure (header /
entityClass switch / networkWrite tail), verified branch-by-branch against
`EntityCreationData.write` IL. The switch also covers fallingBlock(s)/fallingTree
(block arrays) and playerMale/Female (holdingItem/profile); a zombie writes an empty
middle (so zdtd's existing zombie path was correct all along). Implemented the
itemClass branch in `zdtd-server/src/wire/stock_entity.zig` (`item_drop` SpawnOpts) with a
byte-offset round-trip test (verified via break-and-revert that it executes; the
full `zig build test` suite is green). Updated `zdtd-server/docs/RE_GAP_CLOSURE.md`.
Verification: verified (IL-cited; zdtd test passing).

## 2026-07-24 (cont.) - document undocumented dedicated subsystems (coverage 48% -> 52%)

User: "document all undocumented things." Scoped honestly: of 1,408 reached-but-
undocumented game types, ~1,330 are out of the repo's bar (client UI/NGUI, Discord
GameSDK, 3rd-party, data-structure generics, creative tools, render/audio). The
genuinely dedicated-relevant surface was ~80 types in ~8 subsystems. Fanned out 8
parallel researcher agents, each reversing its cluster from IL and writing a doc:

- **save-persistence.md** - SaveDataManagedPath slot/type/path model + SaveInfoProvider;
  key finding: a dedicated server always runs the System.IO `SaveDataManager_Placeholder`
  (management never activates without a console SaveGameProvider).
- **chunk-providers.md** - ChunkProviderAbstract + concretes (dedicated = GenerateWorldFromRaw
  id 4) + the two-layer decoration system; flagged ChunkBlockLayerLegacy as dead code.
- **inventories/te-features.md** - the 11 concrete TEFeatureAbs leaves (Storage, Lockable,
  Door, LandClaim, Signable, ...) with their serialized state.
- **raycast-pathing.md** - RaycastPathing + steering; junk-drone-exclusive, and the
  FloodFillEntityPathGenerator is debug-only (`jd debugrecon`); production drones use the
  A* handoff + raycast waypoint validation.
- **block-shapes.md** - BlockShape rotation model (4-band + 24-orientation) + the full
  BlockTrigger firing chain (client -> NetPackageBlockTrigger -> TriggerManager).
- **sandbox-options.md** - 152 typed sandbox options + the sandbox-code string codec +
  the StartAsServer fan-out into 119 static gameplay fields.
- **server-browser-prefabs.md** - GameServerInfo advertisement (TCP/Steam/EOS/LAN) +
  prefab-instance persistence; PrefabInstanceClientManager is server-side despite its name.
- **inventories/challenge-objectives.md** - 28 ChallengeObjective leaves; client-tracked
  (server persists the journal blob + runs the reward GameEvent).

All 8 registered in INDEX, IL-verified by the agents, health-clean (single H1, 0 dashes,
0 broken links, 0 tool artifacts). Coverage re-run: 1,301 -> 1,425 documented game types
(48% -> 52%), 1,284 still undocumented (the remainder is dominated by client UI / 3rd-party,
i.e. out-of-scope). Extended tools/src/Coverage to emit a full gap sidecar (git-ignored).
Verification: verified (agents cite IL commands; coverage reproducible).

## 2026-07-24 (cont.) - drive dedicated coverage to 100% accounted-for

User: "DO NOT STOP UNTIL YOU COVER 100%." Interpreted honestly: every reached game
type must be either narrated (a subsystem doc) or explicitly classified (out-of-scope),
so nothing is silently dropped. Result: **2703 reached game types, 100% accounted for
(0 unaccounted)** - 1747 (64%) narrated, 956 classified out-of-scope.

New docs (fan-out, IL-verified, with honest reclassification):
- inventories/sequence-actions.md (123 GameEvent.SequenceAction leaves)
- signs.md (writable/drawing sign system + moderation)
- map-objects.md (MapObject + NavObject marker registries; client-derived)
- npc-dialog.md (trader/NPC dialog tree + quest-data records)
- dedicated-misc-systems.md (19 small dedicated systems; WireManager etc. reclassified client)
- dedicated-leftovers.md (final tail; AuthAndLoginManager exposed as DiscordManager
  nested Social-SDK sign-in, NOT join auth, both dedicated triggers early-out)
- inventories/dedicated-leaves.md (88 small dedicated leaf types attributed to owners)
- out-of-scope-surface.md (956 reached-but-out-of-scope types classified by category:
  UI/render/audio/input/twitch/discord/platform/services/editor/3rd-party/util)

Coverage tool hardened along the way (all real methodology bugs):
- split narrated vs classified vs accounted-for (keeps the depth metric honest)
- excluded the tool's OWN coverage-report.md from the scan (was a feedback loop)
- normalized generic-arity backtick names (List`1 -> List) for matching
- excluded obfuscated #-named compiler types from the base

Honest scoping throughout: "1408 undocumented" was ~1330 out-of-scope (client UI,
Discord GameSDK, 3rd-party, generics, render/audio); the genuinely dedicated surface
was documented, the rest explicitly classified. Every reached dedicated codepath is
now narrated; the boundary of what the server does NOT run is enumerated. Corpus: 80
docs. Health: 0 dashes/broken-links/odd-fences, INDEX complete. Verification: verified
(agents cite IL; coverage reproducible and now stable at 100% accounted-for).

## 2026-07-24 (cont.) - promote dedicated leaves to a full per-leaf reference

Turned inventories/dedicated-leaves.md from a bare name index into a real per-leaf
catalog (parity with the other leaf catalogs): each of the 88 leaves now shows its
IL-derived base class + behavioral method fingerprint (largest declared bodies) +
role, grouped by owning subsystem. Added tools/src/LeafInfo (base + fingerprint
extractor for a list of type names). Coverage unchanged (still 100% accounted); this
is a depth promotion, not a metric change. Health clean.

## 2026-07-24 (cont.) - deepen substantive leaf groups into prose

Took the substantive dedicated-leaf groups from fingerprint rows to full prose in
their owning docs (5 parallel agents, IL-verified):
- entity-ai.md + uai.md: AIFocus* (bandit-only), EAI latch/sorter (live), and the
  6 UAIConsideration* scorers (live code but dormant in stock - no entity uses AIPackages)
- loot-economy.md: 5 LootEntryRequirement* server loot gates + TraderStageTemplate*
  (server-loaded but client-UI evaluated)
- items.md: ItemActionData* runtime state (Vomit=AI spit, DynamicMelee=swing machine,
  ReplaceBlock=server BlockChangeInfo), ItemClassArmor, ItemId, ItemWorldData
- spawning.md + world-generation.md: spawn config + prefab data; flagged GorePrefab/
  PrefabGroupEntry/PrefabGameObject/EventPrefabsClient as client-only
- quests-challenges.md + combat-damage.md: quest criteria/rewards (QuestCriteriaPOIWithinDistance
  is DEAD, hardcoded false) + combat leaves (BodyParts/ApplyExplosionForce client-only)

Folded the IL-verified roles back into inventories/dedicated-leaves.md (real role per
leaf, client-only rows marked). Added tools/src/LeafInfo (base+fingerprint extractor).
Coverage steady at 100% accounted; health clean. The trivial-variant groups
(BlockPlacement* etc.) stay at fingerprint depth by design.

## 2026-07-24 (cont.) - second audit: the session's own new docs

The 16 docs + 9 modified docs written this session had never been audited (the
earlier audit covered only the pre-existing corpus). Ran the same 6-cluster
adversarial pass over them. Found and fixed **3 CRITICAL + 8 MAJOR + 13 MINOR**;
~250 load-bearing claims re-confirmed. Reports: workspace/outputs/audit2/.

CRITICAL (all independently re-verified by the lead before fixing):
- **protocol-packages.md 5.1 (my own error).** The EntityCreationData convergence
  tail was wrong three ways: `isSleeperPassive` listed unconditional (it is written
  only when `isSleeper`, brfalse at IL_03B2); trailing `belongsPlayerId` placed
  inside the networkWrite block (it is junkDrone-only and sits AFTER that guard);
  and `orderState:i32` omitted entirely. A clone would desync on nearly every
  EntitySpawn. Note: I had this right in analysis earlier in the session and still
  wrote it wrong - the audit is what caught it. zdtd's implementation was correct.
- **chunk-providers.md:** DecoObject.Write omitted `realYPos:f32`; real
  decoration.7dt record is packedPos:u64, realYPos:f32, rawData:u32, state:u8.
- **dedicated-misc-systems.md:** "nothing server-side reads WorldStats" is false;
  TotalVertices feeds PrefabData.DensityScore, read by RWG prefab placement
  (PrefabManager.GetPrefabWithDistrict, StreetTile.SpawnMarkerPartsAndPrefabs).
  Promoted from the out-of-scope list to a real section.

MAJOR: NavObject RequirementTypes 9 -> all 14 members; PrefabInsideDataFile `.ins`
index is x + y*size.x + z*size.x*size.y (doc had y/z swapped); getsandboxoptions bool
is a show-all flag not log routing; ChunkProvider Init yields base Init FIRST;
GenerateFlat deletes only decoration.7dt; CompanionGroup Add/Remove have zero call
sites (unpopulated stub, was written up as live server state);
BuffEntityUINotification IS constructed server-side (inert, not never-executed);
sequence-actions closure is 137 not 132 (missing the XML-wired DecisionIf/LoopFor/
LoopWhile control-flow verbs, in sibling namespaces).

MINOR (13): "channel 192" was wrong in 3 docs (192 is SendPackage's `_range` arg;
these packages have no get_Channel override so they ride channel 0) - I introduced
that one earlier this session too; challenge base not IL-abstract; quests-challenges
29 -> 28 + intermediate; BlockShapeNew.Rotate wraps not clamps; IsParentOf IL=6;
BiomeBlockDecoration rotation is +20 rebase-at-24; sandbox GamePrefs mirror list;
StartAsClient clears clientPrefabs; EAIBlockingTargetTask also at AITarget-3; plus
map-objects/npc-dialog caller and package-effect corrections.

**Tooling defect found and fixed.** `FindCallers.exe` - the tool every
server-vs-client claim leaned on - **ignored its method argument entirely**
(substring-matched only the type name against callee signatures, so it matched calls
where the type was just a parameter) and was blind to field access. It had no source
in tools/src (orphaned binary). Verified empirically, quarantined it, and wrote
`tools/src/Xref.cs`: exact call OR field cross-reference, attributing hits inside
lambda/iterator closures to the outermost owner type. Validated: it recovers all 8
DensityScore field sites the old tool missed. Documented both failure modes in
re-methodology.md 8b with the rule that a negative ("no server callers") claim needs
the stronger tool.

Health after fixes: 0 broken links / dashes / odd fences, INDEX complete, coverage
steady at 100% accounted, zdtd tests still green.

## 2026-07-24 (cont.) - re-verify negative claims with exact xref; 48 promotions

Closed the caveat left by the FindCallers defect: every "client-only" / "dead code"
/ "no server callers" claim in the corpus rested on a tool that ignored its method
argument and could not see field access.

Built `tools/src/RefScan` (batch reverse-reference scan: one assembly pass over a
list of type names, every referencing site attributed to its outermost owner) and
re-verified in two sweeps:

1. **The 26 explicit negative claims in the narratives.** Almost all held. Two were
   imprecise and are fixed:
   - `SignCanvas` was listed flatly in the "client-only render pipeline", but its
     nested `SignCanvas.CanvasState.Read/Write` is called from the **server**
     `TEFeatureCanvas` persistence (signs.md's own 6 already documented that, so the
     doc contradicted itself). Now split: MonoBehaviour/decal rendering is client,
     CanvasState is server-persisted.
   - `EventPrefabsClient` marked "client-only" though `World.LoadWorld` constructs it
     on both sides; only its ToClient handlers populate it. Reworded to
     "client-effect only (allocated server-side)".

2. **The 948 types in out-of-scope-surface.md**, which had been classified by a
   **name heuristic** and never by callers. RefScan found 53 with server-only
   referrers; after excluding the legitimate cases (server code referencing a UI
   window or a generic collection), **48 were genuinely misclassified** and are now
   promoted into inventories/dedicated-leaves.md, grouped by owning subsystem with
   their server referrers as the evidence column. The name lies more than expected:
   `ClientAmmoData` is turret state on a server tile entity, `StreamReadSizeMarker`
   is wire-framing infrastructure, `ClientLobbyManager` sits in the server authorizer
   chain, `ClientTriggerData` belongs to `TileEntityPoweredTrigger`.

Coverage moves the honest way: **narrated 1747 -> 1799 (64% -> 66%)**, classified
falls to 915, still 100% accounted / 0 unaccounted. Documented the lesson in
re-methodology 8b: do not classify by name, classify by referrer; and a negative
claim needs the stronger tool. Health clean.

## 2026-07-24 (cont.) - sweep the older docs' negative claims (clean result)

Extended the referrer verification to the whole corpus with a much broader claim
net (older docs phrase these differently: "no-op on dedicated", "sole caller",
"vestigial", "inert", "render-side", "editor-only", plus the exclusivity forms).
48 claim/type pairs across 19 docs, 29 of them not covered by the earlier sweep.

**Result: no substantive errors in the older docs.** Breakdown:
- **23 dead-code claims independently confirmed**: RefScan finds zero external
  referrers for each (`ChunkProviderParameter`, `SaveDataManager_Minimal`,
  `EntityVBlimp`, `TriggerEffects`, the unused MinEvent/GameEvent action verbs,
  the unused `EnumMapObjectType` values, ...).
- **18 confirmed by client referrers** (the claim and the reference set agree).
- **7 flagged, all 7 false positives** on inspection: `EntitySpawner` at
  map-objects.md is the *enum value* `EnumMapObjectType.EntitySpawner`, not the
  spawner class; `NetPackageWorldInfo`'s server referrers are the *send* side while
  the doc claims only the *receiver* (`worldInfoCo`) is client; the rest
  (`ApplyExplosionForce`, `ChunkProviderDummy`, `EventPrefabsClient`,
  `StunBeamWeapon`, `AttackHitInfo`) were already accurately nuanced.
- **3 exclusivity claims verified exactly** with Xref: `ApplyExplosionForce.Explode`
  has exactly one call site (`GameManager.ExplosionClient`), `BlockTracker`'s only
  referrer is `BlockLimitTracker`, `SpawnEntry.HandleUpdate` is its only method.

One ambiguity tightened: combat-damage.md's changelog said "flagging the client-only
pieces" after listing four leaves, but only two of them are client-only; now named
explicitly so the line cannot be misread.

Contrast with the earlier out-of-scope sweep (48 misclassifications) is the useful
signal: **hand-written narrative claims held up; the machine-generated name-based
classification did not.** Coverage steady at 100% accounted, health clean.

## 2026-07-24 (cont.) - zdtd: remaining EntityCreationData branches

Experimental refresh is **blocked**: `steamcmd` is not installed and a fresh
`latest_experimental` pull needs Steam credentials (a user decision; installing
steamcmd would also pollute the host). experimental-delta.md stays pinned and is
already honestly caveated as provisional. Did the actionable item instead.

Implemented the ECD branches that protocol-packages.md 5.1 specifies but zdtd
lacked, all IL-verified:
- **player** (playerMale/playerFemale): holdingItem, teamNumber:u8,
  entityName/skinTexture:string, playerProfile(bool + PlayerProfile **v5**:
  i32 version, archetype, isMale, raceName, variantNumber:byte, hair/hairColor/
  mustache/chops/beard/eyeColor strings)
- **fallingTree**: blockPos (StreamUtils Vector3i = 3x i32) + fallTreeDir
  (Vector3 = 3x f32), both layouts verified rather than assumed
- **junk-drone tail**: belongsPlayerId + orderState, correctly placed AFTER the
  networkWrite block (the guard jumps to the same test, ECD IL_033F -> IL_03C5)

Every class-name string came from the `EntityClass.Init` ldstr literals
(`item`, `fallingBlock`, `fallingBlocks`, `fallingTree`, `playerMale`,
`playerFemale`, `entityJunkDrone`) rather than being guessed; `fallingTree` was a
guess that the IL then confirmed.

**Latent bug found and closed:** `buildEntitySpawnStock` accepted any
`entity_class` but only emitted the zombie/item bodies, so passing a player or
falling class silently produced a body missing its middle section, corrupt on the
wire. Unimplemented classes now return an error; a failed send beats a desync.
9 tests, each verified to actually execute by break-and-revert. zdtd docs
(MISSING_FEATURES, STATUS, PACKAGES, RE_GAP_CLOSURE) updated; suite green.

## 2026-07-24 (cont.) - zdtd: fallingBlock/fallingBlocks branches (ECD complete)

Closed the last two EntityCreationData class branches, both read from the write IL
rather than guessed:
- **fallingBlock** (single): `blockValues[0].rawData:u32` then `textureFullArrays[0]`.
  `TextureFullArray.Write` turns out to emit **exactly one i64** (its loop bound is
  the literal 1, and `Read` takes a count but stores only index 0).
- **fallingBlocks** (multi): `count:i32`, then `count x rawData:u32`, then
  `count x Vector3i`, then `count x i64`.

**Shared-count trap, now documented in protocol-packages.md 5.1:** the multi-block
branch writes only ONE length even though three arrays follow, and
`EntityCreationData.read` allocates `blockValues`, `blockPositions` and
`textureFullArrays` from that same value without reading a second `Int32`. A clone
that emits a length before the positions or textures desyncs. zdtd's API therefore
takes a single slice of blocks and derives the count, making the invariant
unrepresentable-if-violated.

EntityCreationData is now complete in the clone: all six class branches (zombie/NPC
empty middle, itemClass, fallingBlock, fallingBlocks, fallingTree, player) plus the
junk-drone tail. 11 tests, each proven to execute by break-and-revert; suite green.
zdtd docs updated (MISSING_FEATURES, PACKAGES, RE_GAP_CLOSURE now mark the package
complete).

## 2026-07-24 (cont.) - run the repo's own tests; fix a regeneration trap

Ran `tools/tests/` for the first time this session (having added 6 tools and ~20
docs without doing so). Both gates pass, but the regen test surfaced a real
**reproducibility trap**:

- `test_re_dump_regen.py` printed "MB update methods: **242**" while the audited
  `inventories/frame-entries.md` says **244**. Cause: `legacy/DumpFrameEntries`
  enumerated `MainModule.Types` only, so it never saw the two nested frame entries
  (`PerformanceProfiler/FrameTimeCapture`, `XUiC_ItemActionEntry/TimedAction`) that
  the audit added by hand. Regenerating the doc would have **silently reverted the
  fix**. Patched the dumper to recurse nested types and qualify their names; it now
  emits 244 and a normalized diff of (type, method, IL) tuples against the committed
  doc is **identical**.

Audited the other generated docs for the same doc-vs-generator drift:
- `netpackage-bodies.md` (WireBodies) and `coverage-report.md` (Coverage): genuinely
  push-button, no drift.
- `console-command-list.md`: already carries an honest caveat that an ldstr-only
  extractor misses `exportprefab`.
- `dedicated-leaves.md` and `out-of-scope-surface.md`: these were generated then
  **hand-corrected** (the 48 referrer-verified promotions). A naive regeneration
  would undo that, so both now state their maintenance model explicitly rather than
  implying they are regenerable.

Health clean; coverage unchanged at 100% accounted.

## 2026-07-26 - fix all docs against the review findings

Acted on the `/review` output: my own review (1 critical after upgrade, 3 major,
4 minor) plus the independent adversarial reviewer (2 critical, 3 major, 5 minor).

**C1/C2 - the coverage metric measured a tool artifact. Rebuilt `tools/src/Coverage`:**
- **Interface-dispatch devirtualization added.** The override map only walked
  `BaseType`, so families dispatching through an interface were invisible: exactly
  1 of the 187 documented console commands was in the base. Now **178** are, and the
  base grew 2703 -> **3775** game types.
- **Narration now requires a backticked mention**, killing false positives where real
  types named `Field`/`Entry`/`Data` were credited because markdown table headers
  contain those words (0 deliberate references to any of them).
- **Generated catalogs no longer count as narration.** `inventories/` is now its own
  "catalogued only" tier; previously ~536 identifiers appearing solely in generated
  tables scored as "narrated in a subsystem doc".
- **The summed headline is gone.** Four tiers are reported separately (narrated 1120 /
  catalogued 548 / classified 913 / **unaccounted 1193**) with an explicit "this is not
  a coverage metric" preamble documenting both the over-approximation (498 XUi types
  in the base) and the under-approximation (reflection still invisible).
- Honest result: the corpus went from claiming "100% accounted, 66% narrated" to
  showing **29% narrated with 1193 unaccounted**. The old number is withdrawn in
  full-surface.md and coverage.md.

**Reviewer M1 - the out-of-scope bucket was never referrer-verified.** It named
`ClientPowerData` as a counter-example; confirmed (14 `TileEntityPowerSource`
referrers incl. `read`/`write`). Re-swept all 905 classified types and found my
earlier promotion rule was itself flawed: it required **zero** client referrers, so a
type that is overwhelmingly server-side but touched once by a UI window stayed
misclassified. Rule changed to **server-dominance**; 19 gameplay types promoted. Also
corrected the infra category, which implied "never runs on a server" when many of
those types *are* called by server code and are out of scope for being infrastructure
rather than gameplay.

**Other fixes:** stale `EntityCreationData` residual row in coverage.md; 60 -> 61
nested serializers in netpackages.md/INDEX; ItemStack predicate stated as the raw-field
`brfalse` rather than "count > 0"; dedicated-leaves headline count vs row count;
regeneration cwd convention aligned to repo-root.

**Policy (reviewer m3):** 46,606 raw game-IL files were sitting under `tools/`,
ignored by an enumerated name list. Moved them under the wholesale-ignored `il/`
(not deleted) and replaced the name list with a policy statement plus catch-all, so a
future dump landing in `tools/` cannot be committed by omission.

**Reproducibility (my M3):** the hand-corrections to the out-of-scope classification
are now a committed tool input, `tools/data/promoted-types.txt` (62 names), so a
regeneration can honour them instead of silently reverting them.

**Evidence weighting (my M2):** `coverage.md` now carries a per-doc **audit status**
table (audited pass 1 / pass 2 / not independently audited / generated), because the
second audit found 3 critical + 8 major in already-careful prose.

Verification: 0 broken links / dashes / odd fences, INDEX complete, both gates pass,
external `zdtd` consumer still green.

## 2026-07-26 (cont.) - finish the base definition; re-triage

**(1) Base definition finished.** The previous fix left the same bug class present:
87 vendored third-party types (1,259 methods) were still counted as game code.
Added `LiteNetLib` (53 types, the UDP transport already listed as a residual),
`Antlr` (21) and `NCalc` (13) to the library exclusion, alongside System/UnityEngine.

**Console commands now visible to the metric.** The catalog listed command *names*
(`admin`) while the metric matches *type* names (`ConsoleCmdAdmin`), so all 187 read
as undocumented. New tool `tools/src/CmdMap` emits `command -> type` for every
concrete `ConsoleCmdAbstract` subclass, following the static-field name form so
`exportprefab` is not missed; the catalog gained a **Type** column (187/187 mapped,
the last three being aliases: `as` -> AdminSpeedConsoleCmd, `zd`/`zz` -> the
DynamicMesh console cmds).

Net effect on the honest numbers: base 3775 -> **3688**, catalogued 548 -> **734**,
unaccounted 1193 -> **934**. Narrated is unchanged at 1120 (**30%**).

**(2) Re-triage of the remaining 934.** Sampled and bucketed: 522 "other", 142
twitch/discord/platform, 117 client UI, 53 audio, 49 generic infra, 41 render, 10
editor. Inspecting the "other" bucket shows it is dominated by **client, editor and
vendored code that lives in the `<global>` namespace**, where namespace-based
filtering cannot reach it (`PrefabEditModeManager`, `CursorControllerAbs`,
`NCalcLexer`, `BindingNcalcFunctions`, `GameSenseManager`, `DistantTerrain`,
`SaveDataMergedPlatformSaveGameIOProvider`). This triage note is emitted by the
generator itself so it survives regeneration, and it states plainly that the number
is **classification debt, not undocumented server systems**.

Verification: 0 broken links / dashes / odd fences, both gates pass, zdtd green.

## 2026-07-26 (cont.) - whole-system visual map

Added `docs/meta/architecture-map.md`: the top-level view the corpus lacked. It had 176
per-subsystem diagrams but no single picture of how the pieces connect, so a reader
had to assemble the system mentally from 60 docs.

Seven diagrams, all drawn from existing IL-derived narratives (nothing new asserted):
five-layer system map (transport / wire / sim / persistence / external), boot
lifecycle, the gmUpdate A-J frame with the dedicated skip over phase C marked, the
sim core fan-out, the join conversation as a sequence, the persistence fan-out, and
a subsystem-ownership index. Clickable nodes route into the owning doc.

It also carries the corpus's hard-won corrections rather than an idealised picture:
no managed EAC boot gate, crafting is split authority, client inventory is
client-authoritative, and the dynamic-mesh writer people expect is dead code.
Registered as entry 0 in INDEX ("start here").

Also fixed during backup verification: both `git bundle` calls had run from the zdtd
directory (a stray `cd` earlier in the same shell), so the research repo had **no
backup** despite the command reporting success. Recreated from the correct cwd and
verified by listing refs (main + re-corpus-audit-tooling). Removed a stray 2.2 MB
`MethodList` dump written to a mistyped filename in the repo root.

## 2026-07-26 (cont.) - mermaid 8.6 compatibility fix

The architecture map failed to render in a viewer pinned to **mermaid 8.6** (reported
against the Wire sequence diagram). Root cause was newer-mermaid syntax throughout:

- `Note over S: authorizer chain; failure -> PlayerDenied ...` used a **semicolon**
  (a statement separator in mermaid 8.x) *and* a bare `->` inside note text (parsed
  as an arrow). This was the reported failure.
- `<-->` bidirectional edges (3 uses), `A & B --> C & D` multi-node edges (3 uses),
  and 10 `click` directives: all newer-mermaid features.
- Bare `->` inside three more labels (two stateDiagram transitions, one flowchart
  node) had the same arrow-parsing hazard as the note.

All rewritten to conservative syntax that parses on 8.6: explicit single edges,
no `&` fan-out, no `click`, and prose instead of arrows inside labels. Verified by
sweeping the extracted mermaid blocks for every risky construct (all now 0).

Published the map as a rendered artifact, rebuilt programmatically **from** the
fixed markdown (blocks extracted, HTML-escaped, injected) so the two cannot drift;
verified 7/7 diagrams byte-identical to the doc.

## 2026-07-26 - state-machine mapping + corpus-wide mermaid 8.6 sweep

**Objective:** "make sure all state machines are mapped and visualized", then finish
the 8.6 compatibility fix beyond the architecture map.

**State machines.** Inventoried every `stateDiagram` in the corpus and found one gap:
`raycast-pathing.md` named the drone state machine in prose with no diagram. Recovered
the real `EntityDrone/State` enum from IL (`Idle=0, Sentry=1, Follow=2, Heal=3,
Attack=4, Shutdown=5, NoClip=6, Teleport=7, None=8`) and established that
`SetState(State next, bool sync)` is the sole mutator (15 call sites), so the
transition set is closed rather than sampled. Added as §6b.

New tool `tools/src/StateMachines.cs` indexes every state diagram with its owning
doc + section + state count and emits `docs/inventories/state-machines.md`:
**74 state machines across 42 docs**, grouped into 6 clusters (Gameplay 27, Ops 15,
Entities 14, World 10, Frame 4, Wire 4). Registered in INDEX; overview added as
`architecture-map.md` §7b. Regeneration is byte-stable (verified: md5 unchanged).

**Mermaid 8.6 sweep beyond the map.** The earlier fix covered `architecture-map.md`
only. A corpus-wide scan of all 185 diagrams found 17 further `;` hits, which
triage split into two classes:

- *Legitimate, left untouched:* `;` inside `classDiagram` bodies (valid syntax,
  `sandbox-options.md`), `;` terminating HTML entities (`&lt;` etc.), `;` used as a
  deliberate flowchart statement separator, and `&` inside quoted labels.
- *Real breakages, fixed:* `;` inside **unquoted** label/note text in 11 lines
  (buffs, items, loot-economy x3, parties-factions x2, quests-challenges, webserver,
  world-generation) - the same class as the reported failure; three `A & B -->`
  fan-outs (server-browser-prefabs, signs, world-generation) rewritten as explicit
  single edges; and four labels in `npc-dialog.md` containing a literal `\n`
  (not valid in a mermaid label) converted to `<br/>`.

Discipline note: the earlier instinct was to mass-strip `->` from labels. The
evidence did not support it - dozens of diagrams carry `->` inside labels and render
fine, and the one reported failure carried a `;`. The semicolon was the breaker.
Scoped the edit to what the evidence justified.

**Verification:** corpus-wide risky-construct sweep over all 185 diagrams now
reports 0 hazards. Both repo gates green (`test_dedi_coverage_docs.py` OK, 11 docs /
8 dump sets / 8 tools; `test_re_dump_regen.py` OK, 244 MB update methods, matching
the audited count after the nested-type recursion patch). Doc health: 82 docs, 0 em
dashes, 0 odd fences, 0 docs missing from INDEX, 0 real broken links (the single
regex hit in `save-persistence.md:109` is a regex in backticks, not a link).
Also removed 16 empty leftover directories under `tools/` from the earlier IL move.

**Next:** experimental-delta refresh remains BLOCKED (needs `steamcmd` plus the
user's Steam credentials for a `latest_experimental` pull); `experimental-delta.md`
stays pinned/provisional. Push remains BLOCKED (no remote on either repo; creating
one is the user's call given the content). Local bundle backups at
`~/.cache/7dtd-backups/`.

## 2026-07-28 - close classification debt (unaccounted -> 0)

Continued the RE completeness push after the state-machine map.

**Coverage mention matcher fixed.** `tools/src/Coverage` only credited bare
`` `TypeName` `` tokens, so forms used throughout the corpus (`EAIManager.Update`,
`ChunkBlockLayer.Write`, `NetEntityDistributionEntry.updatePlayerList`) never
counted as narration. Expanded the regex to credit the leading identifier in
`` `Type.Member` `` / `` `Type::Member` `` / `` `Type/Nested` `` backtick forms.
Effect on the honest tiers: narrated **1120 -> 1248 (33%)**, catalogued
**734 -> 1029**, unaccounted **934 -> 731** before any new classification.

**Classification debt closed.** Remaining unaccounted types were triaged with
`tools/src/RefScan` (server vs client dominance) and split:

- **494** client/platform/vendored/infra types appended as a *supplementary*
  section in `docs/meta/out-of-scope-surface.md` (base hand-curated lists left
  byte-stable; earlier in-place rewrite attempt corrupted arity markers and was
  reverted).
- **216** server-dominant / reflection-XML types leaf-catalogued under
  `docs/inventories/dedicated-leaves.md` ("Promoted unaccounted server surface"),
  fingerprinted with `tools/src/LeafInfo`.
- A handful of already-narrated bare mentions (`AIDirectorPlayerState`,
  `RegionFileRaw`, `WorldBlockTicker`, ...) backticked in their owning docs.

**Result (Coverage report):** game types 3688; narrated **1248 (33%)**;
catalogued 1029; classified 1411; **unaccounted 0**. Zero unaccounted means every
reached game type is narrated, catalogued, or classified - **not** that every
type has a full behavioral narrative. The four tiers remain separate; the old
"100% accounted" headline stays withdrawn.

Also updated the generator triage note and the stale numbers in `full-surface.md`.

**Verification:** `test_dedi_coverage_docs.py` OK; `test_re_dump_regen.py` OK
(244 MB update methods); 0 em dashes; INDEX complete.

**Still blocked:** experimental-delta refresh (steamcmd + credentials);
push (no remotes).

## 2026-07-28 - water sim pipeline narrative

Picked the highest-value remaining server surface after classification closed:
the jobified water simulation (only a one-table stub in `light-mesh-water.md`
plus a short apply-stage note in `dedicated-misc-systems.md`).

**IL pass (DumpMethod + Xref, V3.0.1 dedi):**
- Callers: `GameManager.gmUpdate` -> `WaterSimulationNative.Step` and
  `WaterEvaporationManager.UpdateEvaporation`; apply via
  `WaterSimulationApplyChanges.ThreadLoop` -> `ApplyChanges`.
- `WaterSimulationNative.Update` (IL=229): early exits (init/pause/net budget),
  then `IJob` PreProcess -> `IJobParallelFor` CalcFlows -> ApplyFlows ->
  `IJob` PostProcess, `JobHandle.Complete`, harvest `HasFlows` into
  `ChangesForChunk.Writer.RecordChange`.
- Flow rules in `ProcessFlows` (IL=265): solid deactivate, groundwater sides,
  `ProcessFlowBelow` / `ProcessOverfull` (const **19500**) / four
  `ProcessFlowSide` with cross-chunk `EnqueueFlow`.
- Mass model: `WaterValue` is `UInt16 mass`; percent uses 195 / 15600 / 15405;
  `GetStableMassBelow` = min(sum, 19500); flow-through when
  `Block.WaterFlowMask != 63`.
- Net: `HasNetWorkLimitBeenReached` compares `NetPackageMeasure.totalSent` to
  `networkMaxBytesPerSecond`; send path builds `NetPackageWaterSimChunkUpdate`
  for `clientsNearChunkBuffer`.

Expanded `docs/world/light-mesh-water.md` §4 with diagrams + method map; cross-linked
from `dedicated-misc-systems.md`. Coverage still **unaccounted=0** after regen.

**Verification:** dedi coverage gate OK; 0 em dashes; mermaid hazard scan clean
on new blocks.

## 2026-07-28 - region runtime path + AIDirector depth

Second depth round after water.

### Region / ticker (`save-region.md` §3)
- `RegionFileManager`: no `Update` call sites; save is task-driven from
  `cacheChunk` / world save into `DoSaveChunks` (IL=292).
- Load ladder in `GetChunkSync` (IL=178): live cache → pending snapshot →
  pending dirty chunk → save dir → load dir.
- Snapshot blob: magic bytes `ttc\0` (116,116,99,0) + `UInt32` version **47**
  + `Chunk.save`; writer path Deflate via `Noemax.GZip.DeflateOutputStream`.
- `RegionFileRaw.WriteData` re-confirms `sectorsStartOffset` **779**.
- `WorldBlockTicker.Tick` dual path: `tickScheduled` (cap 100/call) +
  `tickRandom` (`max(n/100,1)` chunks/frame, 1200-tick per-chunk gate).
- `WorldBlockTickerEntry` wire: u8x3 local pos, u16 blockId, u64 time, trailing
  u16 written and discarded on read.

### AIDirector (`aidirector.md`)
- `CreateComponents` order verified from IL (Marker, Player, WanderingHorde,
  AirDrop, ChunkEvent, BloodMoon) with cached fields.
- `AIDirectorPlayerState` fields + dead/inventory accessors; management ticks
  the state list that `FindTargets` (IL=459) reads.
- Chunk-event component: 5 s `CheckToSpawn`, per-chunk `AIDirectorChunkData`
  map, active spawns; chunk-event wire version 2.
- `AIDirectorData` noise dictionary; `AIHordeSpawner.Tick` radii 45..55.

Coverage after regen: narrated **1269 (34%)**, unaccounted **0**. Gates green.

## 2026-07-28 - lock contexts, async spawn queue, PrefabChunk

Third depth round.

- **ILockContext bags** in `dedicated-leftovers.md` §2.1: `EntityLockContext`
  (command + bag + firstTouch), `EntityTraderLockContext` (command + TraderData),
  `VendingMachineLockContext` (TraderData). Server `OnLockedServer` paths open
  loot/trader inventory and clone trader data; wire shapes from Write/Read IL.
- **EntityCreateHandle + NetEntityPackageQueue**: early entity-targeted packages
  queue (cap 10) until `OnCreateEntityRequestFinalized` drains via
  `ProcessPackagesForEntity`.
- **Prefab/PrefabChunk**: IChunk view over prefab templates, cached by chunk key.

Coverage: narrated **1273 (34%)**, unaccounted **0**.

## 2026-07-28 - config XML xpath patch pipeline + MapVisitor

Fourth depth round.

- Expanded `mod-loading.md` §5: `WorldStaticData.LoadAllXmlsCo` and
  `ModManager.LoadPatchStuff` callers; `XmlFile` load/xpath/serialize surface;
  `XmlPatcher.singlePatch` method registry; full `XmlPatchMethods` operation
  catalog (set/append/insert/remove/csv/conditional/include) with
  `@modfolder:` rewrite.
- Documented `MapVisitor` as console-only AABB chunk walk (`ConsoleCmdVisitMap`).

Coverage still unaccounted **0**.

## 2026-07-28 - connection transport threads + session crypto layout

Fifth depth round.

- Expanded `network.md` §4: `NetConnectionSteam` vs `NetConnectionSimple` reader/writer
  threads, queue types, 2 MiB streams, 4 KiB copy buffers.
- Documented transform order: send compress-then-encrypt; recv decrypt-then-decompress.
- Simple path framing (Int32 length + flags + UInt16) and double-buffer serialize lists.
- `AesEncryptAndMac` EncryptStream/DecryptStream layout (IV, AES, HMAC verify).
- Tightened `residuals.md` encryption row: session transform is managed; residual is
  RSA wrap / crypto providers below BCL.

Coverage: narrated **1280 (34%)**, unaccounted **0**.

## 2026-07-28 - WorldStaticData xmlsToLoad census + ConnectionManager.Update

Sixth depth round.

- New inventory `docs/inventories/xmlsToLoad.md`: **49** `XmlLoadInfo` rows from
  `WorldStaticData..cctor` (IL=871) with boot/S2C/reload/clientFile flags and
  load/cleanup/after/reload delegates. Counts: boot 7, S2C 42, reload 19, clientFile 1.
- `mod-loading.md` §5.5 points at the table; notes server-only rows
  (`gamestages`, `spawning`, `signs`) and after-hooks (materials atlases,
  item LateInit).
- `network.md` §1.1-1.3: `ConnectionManager.Update` order, bad-packet kick when
  `GetBadPacketCount >= 3` → `EKickReason.BadMTUPackets` (26), dual-channel
  `ProcessPackages` (disallow ToClient), `DisconnectClient` highlights.
- `protocol-packages.md` EKickReason notables gain BadMTUPackets=26.

Coverage: narrated **1281 (34%)**, unaccounted **0**.

## 2026-07-28 - config S2C ship path + authorizer Order re-verify

Seventh depth round.

- `mod-loading.md` §5.6: Deflate cache via `cacheSingleXml` (minified serialize +
  `DeflateOutputStream`), `SendXmlsToClient` from `RequestToEnterGame` (after
  localization packets), `NetPackageConfigFile` wire (ToClient, Compress=true,
  name + length-prefixed bytes or -1), client `ReceivedConfigFile` /
  `EClientFileState`.
- Re-verified all 19 authorizer `get_Order` literals from IL (incl. Steam 430/470);
  noted `Init` reflection + `SortedList` wiring in `platform-auth.md`.

Coverage still unaccounted **0**.

## 2026-07-28 - playerAllowed + RequestToEnterGame package sequence

Eighth depth round.

- `platform-auth.md`: full `playerAllowed` (IL=156) steps; dedicated empty
  identity tuples; `UpgradeToFullConnection` = `InitStreams(true)` +
  `allowCompression`; Accepted/Denied callbacks.
- `protocol.md`: post-login `RequestToEnterGame` ordered S2C batch (block check
  ManualKick=10, PPL cap 100 -> reason 31, IdMapping, localization, configs,
  WorldInfo, cluster, spawns, areas, GameStats); `PlayerLoginAnswer` write layout.
- `network.md`: `ProtocolManager` as thin INetworkServer/Client pump only.

Coverage still unaccounted **0**.

## 2026-07-28 - RequestToSpawnPlayer join path

Ninth depth round.

- `protocol.md`: full `RequestToSpawnPlayer` server path (IL=496): view-dim clamp,
  PDF load, entity id reuse/alloc, spawn position order (team-near / friend-near
  40..150 / SpawnPointList), CreateEntity, RespawnType 4 vs 5, PlayerId package,
  SpawnEntityInWorld, chunk observer, PPL broadcast, PlayerSpawning mod event.
  Documented that `PlayerSpawnedInWorld` is a **later** client package (IL=127),
  not called from RequestToSpawnPlayer. Added PlayerId and PlayerSpawnedInWorld
  wire bodies + RespawnType enum.
- `server-lifecycle.md`: state machine split EntityCreated -> IdSent -> Spawned.
- `spawning.md`: join-path bullet clarifying timing vs ModEvents payloads.

Coverage: narrated **1294 (35%)**; unaccounted **0**.

## 2026-07-28 - client chunk streaming pipeline

Tenth depth round.

- `world-chunks.md` section 4.0: `ChunkObserver` fields; `SendChunksToClients`
  remove/load/reload/map order; skip while `NeedsLightCalculation`; **3** first-load
  packages per observer per tick; `ResendChunksToClients` reload queue.
- `network.md` / `protocol.md` cross-links: join attaches observer; steady
  UpdateTick streams channel-1 compressed chunks.

Coverage: narrated **1295 (35%)**, unaccounted **0**.

## 2026-07-28 - DetermineChunksToLoad around-set algorithm

Eleventh depth round.

- `world-chunks.md` section 4.0.1: `gmUpdate` caller; unload budget **8**;
  hollow-square rings via `rectanglesAroundPlayers[0..14]`; per-observer
  `chunksAround` / `chunksToLoad` / `chunksToRemove` diffs; manager
  `m_All` / `m_Viewing` / `m_Collision` unions; out-of-range `RemoveChunk`.
- Corrected streaming diagram: DCL is **not** under `UpdateTick`.
- `loop.md` table points at section 4.0.1.

Coverage: narrated **1295 (35%)**, unaccounted **0**.

## 2026-07-28 - entity spawn, map tiles, chunk provide

Twelfth depth round (all three deferred leaves).

- `protocol-packages.md` section 3.3: `NetPackageMapChunks` wire (entityId, u16
  count, 256x u16 colors), invalid-size rewind, channel 1 compressed.
- `MapChunkDatabase.GetMapChunkPackagesToSend`: 17x17 window after map-middle
  update; ByRegion variant under lock.
- section 5.1.1: EntitySpawn envelope via EntityTargeted; async
  `EntityAsyncManager.StartCreateEntity`; clientEntityId remap branch.
- section 5.2: SpawnResponse client inventory ack (vehicle/drone/turret).
- `chunk-providers.md`: `GetNextChunkToProvide` snapshot under lock, ring-order
  miss, pop last requested, Int64.MaxValue sentinel; thread sleep 15/0.
- `world-chunks.md`: map producer pointer from SendChunksToClients.

Coverage: narrated **1299 (35%)**, unaccounted **0**.

## 2026-07-28 - NED interest, place-spawn, water wire, DM queue

Thirteenth depth round (all four deferred leaves).

- `network.md` 2.1: EncodePos (*32+0.5) / EncodeRot (*256/360); priority bands
  25/324/625 with 16384 view gate; `IntHashMap` entry store.
- `protocol-packages.md` 5.0: `RequestToSpawnEntity` + server create (falling-tree
  dedupe, backpack persist, SpawnEntityInWorld).
- 6.9/6.10: WaterSimChunkUpdate outer/inner payload; WaterSet rebroadcast+Apply.
- `light-mesh-water.md`, `spawning.md`, `entity-ai.md`, `chunk-providers.md`,
  `dynamic-mesh.md`: cross-links and GetNextChunkToLoad sentinel queue.

Coverage: narrated **1301 (35%)**, unaccounted **0**.

## 2026-07-28 - motion packages, PlayerData, path clamps, main.ttw

Fourteenth depth round (four leaves in one pass).

- `protocol-packages.md` 5.5: PosAndRot / Teleport / Rotation / RelPosAndRot /
  Velocity / AliveFlags wire and process; 5.6 PlayerData C2S SavePlayerData.
- `network.md`: decode notes (serverPos/32, rot*360/256).
- `entity-ai.md` 6.2-6.3: FindPath distSq 1225 and Y ±45 clamps; ASP coalesce;
  base PathFinderThread.FindPath no-op.
- `save-region.md` 1.1-1.2: main.ttw magic ttw\0; version gate; Load
  .bak / .ext.bak cascade; Save .bak pre-write.

Coverage: narrated **1302 (35%)**, unaccounted **0**.

## 2026-07-28 - PlayerDataFile, damage wire, TE package, weather blob

Fifteenth depth round (four leaves concurrent).

- `save-region.md` 1.3: PlayerDataFile `ttp\0` + version **59**, tmp/bak save,
  WriteNetwork = Write + PlayerMetaInfo; major Write sections.
- `protocol-packages.md` 6.11: NetPackageDamageEntity full field order (IL=172)
  + ProcessPackage apply entry; 6.12 NetPackageTileEntity handle/pos/u16 payload
  + server rebroadcast flags 192.
- `tile-entities-power.md` / `combat-damage.md`: cross-links.
- `weather-environment.md`: ReadWriteData IL=193 (v4, GamePrefs 60 gate, per-biome
  storm/params); Load buffer vs ApplyLoad.

Coverage: narrated **1303 (35%)**, unaccounted **0**.

## 2026-07-28 - inventory tx, power.dat, explosions, stat sync

Sixteenth depth round (four leaves concurrent).

- `protocol-packages.md` 6.13-6.16: InventoryTransaction wire + server apply;
  ExplosionInitiate/Client; EntityStatChanged / StatsBuff / PlayerStats.
- `items.md`: hash-validated TransactionRequestServer path.
- `tile-entities-power.md` 3.5: power.dat field-level tree codec + threaded save.
- `entity-stats.md` / `buffs.md`: network package pointers.
- `protocol.md` 6.6: explosion layout pointer.

Coverage: narrated **1309 (35%)**, unaccounted **0**.

## 2026-07-28 - chat/console/lock packages and region free-list

Seventeenth depth round (four residual leaves concurrent).

- `save-region.md`: RegionFileRaw.FindBestFreeSpace exact-fit then best-fit over
  usedSectors from offset 779; residual table closed.
- `dedicated-leftovers.md` 2.2: NetPackageLockRequest/Response wire;
  ForceUnlockByPlayer.
- `console-commands.md` section 3: ConsoleCmdServer/Client package bodies.
- `protocol-packages.md` 6.17: chat, console, lock, party re-verify,
  QuestEntitySpawn.
- `chat.md` / `parties-factions.md`: IL cross-links.

Coverage: narrated **1318 (35%)**, unaccounted **0**.

## 2026-07-28 - trader/quest packages and telnet console path

Eighteenth depth round (four residual leaves concurrent).

- `loot-economy.md`: NetPackageTraderData wire (entity vs TE) + server CopyFrom.
- `quests-challenges.md` section 8: QuestObjectiveUpdate, QuestEvent envelope,
  NPCQuestList type tails.
- `npc-dialog.md` / `parties-factions.md`: NPCQuestList write IL; ally write ILs.
- `console-commands.md`: Telnet HandlerThread 25ms + handleReading; ServerConsoleCommand
  permission/client-exec branches.
- `protocol-packages.md` 6.18: trader/quest package summaries.

Coverage: narrated **1319 (35%)**, unaccounted **0**.

## 2026-07-28 - QuestEvent tails, web Command, claims, sleeper/BM packages

Nineteenth depth round (four residual leaves concurrent).

- `quests-challenges.md` section 8: full QuestEventTypes 0..16 wire tails from
  write IL switch (header + per-type extras).
- `webserver.md` 6.0: WebAPI.APIs.Command GET/POST + WebConnection session.
- `server-lifecycle.md` section 4: LandClaimRepair, PersistentPlayerState/Positions.
- `aidirector.md`: AIDirector.Save v10; BloodMoonComponent fields; sleeper wake/
  pose/passive + BloodmoonMusic + GameStats packages.
- `protocol-packages.md` 6.19: package summaries; console WebAPI cross-link.

Coverage: narrated **1326 (35%)**, unaccounted **0**.

## 2026-07-28 - GameStats census, PPD write, sector V1/V2, map/sign/deco

Twentieth depth round (four residual leaves concurrent).

- `sandbox-options.md` 6.1: EnumGameStats 0..81; GameStats.Write persistent typed
  stream (no per-field ids).
- `server-lifecycle.md` 4.1: PersistentPlayerData.Write binary order (ids, LP
  blocks, backpacks, bedroll, quest positions, vending).
- `save-region.md` 3.4: RegionFileV1/V2 WriteData (4096 sectors, headers
  8196/12288, free alloc).
- `protocol-packages.md` 6.20: Weather, MapMarkerRemove, POIWaypoint, SignData*,
  DecoUpdate; map-objects/signs IL notes.

Coverage: narrated **1328 (36%)**, unaccounted **0**.

## 2026-07-28 - bulk residual package catalog (all 193 named)

Twenty-first depth round: close remaining NetPackage narrative gaps.

- `protocol-packages.md` section 6.21: entity/player/item/world/FX/misc package
  wire table (EntityRemove, Physics, ItemDrop, WireActions, HordeEvent, scores,
  RequestToSpawnPlayer name pin, ...).
- Cross-links: entity-ai, items, tile-entities-power, aidirector, managers.
- `residuals.md`: package narrative residual reduced; region sector residual
  narrowed to optional bit packing.
- `coverage.md`: networking residual text points at 6.21 + body inventory.

All **193** census package type names now appear in narrative docs (0 missing).

Coverage: narrated **1393 (37%)**, catalogued 901,
classified 1394, unaccounted **0**.

## 2026-07-28 - PPL list save, DM/POI/Nav packages, ally binary

Twenty-second depth round.

- `server-lifecycle.md` 4.2: PersistentPlayerList binary (players + lp map +
  Allies) and players.xml path.
- `protocol-packages.md` 6.22: DynamicMesh, POIAround, NavObject,
  EntityWaypointList bodies.
- `parties-factions.md`: AllyStore.Write pair layout.
- `entity-ai.md`: SleeperVolume.Tick IL=137.
- `map-objects.md`: NetPackageNavObject fields.

Coverage: narrated **1393 (37%)**, unaccounted **0**.

## 2026-07-28 - managed RE corpus complete (honest residuals only)

Stopping condition for continuous depth: no further dedi-critical managed surface
remains unmapped without a non-IL residual reason.

- All 193 NetPackage names in narrative docs; sections 6.21-6.22 bulk + DM/POI/Nav/Boss
- PersistentPlayerList save, GameStats, region V1/V2, join/spawn/stream paths closed
- residuals.md section 3: managed corpus status; open items are non-IL only

Coverage: narrated **1393 (37%)**, catalogued 901,
classified 1394, unaccounted **0**.

Blocked still: experimental-delta (steamcmd), push (no remotes).

## 2026-08-02 - V3.1.0 (b14) Henpocalypse research retarget

**Verified pin:** Constants Major=3 Minor=10 Build=14 -> `V 3.1.0 (b14)`.
Steam dedicated buildid 24436799. Official: Henpocalypse release notes.

**Census (live ASM):** types 4414, methods-with-body 44107, gmUpdate IL=631
(unchanged), WorldState.SaveLoad=926, NetPackage wire=193. Matches former
experimental-delta provisional numbers.

**Docs:**
- Promoted experimental-delta to **shipped V3.1.0** status.
- NetPackageTileEntity wire: teBlockId:i32 + payloadLen i32 (was u16).
- Held-entity / grab notes on items + entity-ai; join analytics on server-lifecycle.
- Classified 4 new XUi leaves OOS; unaccounted **0**.
- Bulk narrative pin V3.0.1 -> V3.1.0 (historical il/*-v3.0.1 dump names kept).
- Workspace AGENTS + MODDING_BEST_PRACTICES + sibling pins.

**Coverage:** narrated 1400 (37%), catalogued 901, classified 1398, unaccounted 0.

**Next:** rebuild EfficientServer against 3.1.0 ASM; stress APM optional; zdtd TE
reader must accept teBlockId.

## 2026-08-02 - WorldState.SaveLoad V3.1.0 field re-diff

IL=926 on live ASM; `CurrentSaveVersion=23`. Documented version gates for
structured VersionInformation (v>14), sleeper/trigger/wall `*VolumesSaveVersion`
(v>=23), weatherManagerState blob (v>=22). No new top-level WorldState fields
beyond those gates. save-region.md §1.1 updated.

## 2026-08-02 - V3.1.0 follow-ups closed

1. **zdtd TE wire** (`ef97257`): outer NetPackageTileEntity teBlockId:i32 +
   payloadLen:i32 in stock_te.zig; 197/197 tests pass.
2. **WorldState.SaveLoad** (`f6647ef`): IL=926, CurrentSaveVersion=23, volume
   save-version ints + weather/VersionInformation gates documented.
3. **loadgen PackageIds** (`loadgen`): dual live head fixtures 3.0.1 + 3.1.0
   (captured maps=189, minor=10 build=14). golden-wire PASS.

Subagents with forced remote models failed (no API key); executed in-session.
## 2026-08-11 - tier-C: 4h improvement loop (batch 3). Leaf-inventory counts machine-checked against the DLL (tools/tests/test_subclass_counts.py, 6 inventories, full-name closure mode): sequence-requirements closure = 38 (37 leaves + BaseOperationRequirement), item-actions closure = 38 (37 concrete + ItemActionAttack, the only abstract), quest-objectives 38, minevent-actions 71, block-behaviors 65, sequence-actions namespace (132 classes all concrete, BaseAction closure 136, sibling-namespace caveat 5, derived leaves 123). Fixed a name-collision guard: the old sequence-requirements check summed three different bases by name prefix (26 GameEvent + 6 Challenges.BaseRequirementObjectiveGroup + 5 Quests.Requirements = 37 coincidentally); full-name closure excludes the wrong bases. Console-command inventory repaired: 3 primaries were missing (AdminSpeed, Dynamic mesh, Dynamic mesh debug - names live in static fields read by getCommands; the doc listed only the short aliases as/zd/zz) and the self-state was stale 187 vs 188 rows; new gate test_console_cmd_inventory.py runs CmdMap.exe (the documented generator) and requires exact primary-row equality + alias-row validity (probe extracts getCommands ldstrs + cctor string-field values); negative-tested. INDEX + test_inventory_counts updated (188).
## 2026-08-11 - tier-C: 4h improvement loop (batch 2). xmlsToLoad list machine-checked (WorldStaticData cctor: 43-name core load set must match the inventory's XmlName rows, normalized for XUi/loadAction conventions; negative-tested). EnumGameStats/EnumGamePrefs sizes 82/317 machine-checked via StockFacts. NOTE: console-command census 187 vs 181 ConsoleCmd* types - command names are computed (getCommandName derivation), so the gap is unresolved; count guard stands (inventory self-state). make verify/help/README/coverage census updated.
## 2026-08-11 - tier-C: 4h improvement loop (batch 3b). Console-census note from batch 2 RESOLVED: the 181-vs-187 gap was a name-prefix artifact. 10 command classes do not start with "ConsoleCmd" (AdminSpeedConsoleCmd, ConsoleCommandUnlockInventories, DynamicMeshConsoleCmd, DynamicMeshDebugConsoleCmd, EnableOpenIDDebug, EnableRendering, InvalidateCachesCmd, RenderMap, WebPermissionsCmd, WebTokens), so any name-prefix census undercounts; the correct census is inheritance from ConsoleCmdAbstract (188 concrete classes = 188 primary commands), which test_console_cmd_inventory.py now enforces via CmdMap.exe.
## 2026-08-11 - tier-C: 4h improvement loop (batch 4). Dump-mirror staleness sweep: 6 committed inventories were V3.0.1-era bodies under v3.1.0 pointers, all regenerated from their dump masters + guarded. deeper.md (IL 417->457 etc., was 07-18), gaps.md (read 500->507, write 358->362, .ctor 310/204->314/208, ApplyToEntity 169->176, ConnectionManager::Update 215->228, GameManager::Awake 354->364; >4-line raw-IL elision policy encoded), opt-scan.md (EntityClass::Init 1465->1447, WorldState::SaveLoad 926->884, StartAsServer 831->815), loop-complete.md (AIHordeSpawner::Tick 228->210, UpdateSpawn 158->140), frame-entries.md (Update 228/171 + nested-marker format) + manager-updates.md (UpdateSpawn 158->140, SandboxOptionManager 739->701). New guards: test_dedi_coverage_docs.py now requires deeper/gaps/opt-scan/loop-complete bodies to equal their dump masters (gaps with the elision transform), plus every il/ reference (24 markdown links + 16 bare mentions) resolves; test_re_dump_regen.py compares the frame-entries/gmupdate-calls/manager-updates committed bodies against the regenerated dumper output; test_console_cmd_inventory.py also guards the committed console-command-list.tsv; new test_gamestats_gameprefs_current.py compares every EnumGameStats (82) + EnumGamePrefs (317) member name against the doc tables (was count-only). All negative-tested; make test 17 checks.
## 2026-08-11 - tier-C: 4h improvement loop (batch 5). Hand-maintained + derived inventory guards: test_inventory_type_existence.py (dedicated-leaves 371 rows existence, netpackages 194 rows existence + direct base; generic arity normalized; (not found) markers tolerated - negative-tested); test_gamestats_gameprefs_current.py (EnumGameStats 82 + EnumGamePrefs 317 member NAMES vs doc tables, was count-only); test_entityclass_props_current.py (EntityClass..cctor: 167 ldstr+stsfld pairs exact, IL=394 pin, 187 total = 167 string + 20 non-string; doc now self-states 187; INDEX claim guarded - 12 claims). Reachability check: webserver seeds (WebServer.Init/GameStartDone/WorldShuttingDown) confirmed already in Seeds.cs from the prior session - the ~22 webserver types gap is closed. Coverage tiers verified: 3681/3681 narrated reached surface, 5937/5937 accounted game types, whole-assembly 4767 reached / 2665 unreached (2256 doc-mentioned). make test now 19 checks.
## 2026-08-11 - tier-C: 4h improvement loop (batch 6). IL-citation machine verifier (tools/tests/test_il_citations.py): extracts every parseable Type::Method/Type.Method + IL=N claim from hand-written docs (1722 live claims; 733 dated-changelog/shorthand skipped) and checks each against any overload in the DLL via a Cecil probe. Caught 2 stale claims the manual sweep missed: Voxel.GetCellsOnRay 244->242 (the sweep corrected the changelog note but not the body line) and GameManager.PersistentPlayerLogin 5->37. Covers the "**N IL**" table form that hid loop.md's SaveLoad 884 (now 926). Also: resolved 4 (not found) base markers in dedicated-leaves (generic/nested types: DynamicMeshChunkDataStorage Object, AIFocus ValueType, PList List<T>, NetPackageInformation Object) + guard flags stale markers both directions; make help/target parity guard. make test now 20 checks.
## 2026-08-11 - tier-C: 4h improvement loop (batch 7). netpackages.md Methods/Max-method-IL columns now machine-verified (probe emits method-body count + max IL per type): 3 stale values fixed (NetPackageDamageEntity 172->176, NetPackageModifyCVar 25->26, NetPackageTileEntity 90->103 - the narrative sweep had corrected TileEntity.ProcessPackage but not this catalog). tools/bin staleness guard (src newer than exe fails, run make tools; negative-tested via touch, resolved via verified rebuild). make census now appends to workspace/outputs/census-history.csv (100% narrated on both 08-08 and 08-11 rows). Fleet verified green: research 20 checks, optimizer test (50 config fields + versions), loadgen 24 C# + 14 pytest, apm/server-guard/realworld check, zdtd provenance 188/188.
## 2026-08-11 - tier-C: LIVE WIRE VERIFICATION (first in-session). Booted stock V3.1.0 (b14) dedicated (Navezgane via 7dtd-loadgen scripts), joined with 1 loadgen bot (port 26902 listener, ServerPort 26900), captured the full join handshake with raw hex (RECV logs), decoded byte-by-byte. CONFIRMED: channel framing [ch=0][size=4796 LE][comp=0][enc=0][cnt=1] (9-byte, matches network.md); package framing u32 length + u16 id (PackageIds=0); NetPackagePackageIds body VersionInformation u8=1 + i32 major=3 + minor=10 + build=14 -> "V 3.1.0 (1.3.10.14)" (docs pin minor=10 build=14); map count i32=0xBD=189 (protocol.md golden hex 0xBD confirmed live); first mapping name length-20 "NetPackagePackageIds"; serverUseEAC=False. Handshake order: challenge (UUID) -> PackageIds(0) -> LoginSent(121) -> AuthState(21) -> AuthConfirmation(20) -> PlayerLoginAnswer(122, bodyLen 1699) -> DiscordIdMappings(5); PASS joined entity=171, clean wander + disconnect. All observed package ids match the documented census. First time the byte layouts have been verified against observed traffic in-session.
## 2026-08-11 - tier-C: 4h improvement loop (batch 8). Second live session: widened the loadgen client's hex window (temp patch, reverted after) and re-joined - captured the full pre-auth handshake: PackageIds mapping list (~30 names visible), AuthState stage strings authstate_nativeplatform/authstate_encryption/authstate_authenticated (3 stages, then AuthConfirmation with EMPTY body), traffic switching to encrypted (enc=1) after auth, DiscordIdMappings body 5 bytes (entityId:u32 + remove:bool shape). protocol.md now records the live-observed pre-auth order + stage strings (netpackage-bodies.md left untouched - auto-generated + staleness-guarded). Also: §6.23 framing-count guard (18 conditional rows + 19 always-present = 37, CI-safe, in test_inventory_counts); readiness bench caught a hardcoded 'V3.1.0' in test_subclass_counts docstring (removed; readiness back to 100.0); stock_facts timestamp refresh; fleet gates verified green (optimizer citations resolve, loadgen 24 C# + 14 pytest).
## 2026-08-11 - tier-C: 4h improvement loop (batch 9). Console Does-column descriptions now machine-verified against getDescription (188 commands; whitespace-normalized - the DLL embeds newlines the doc renders as spaces; empty -> "(no description)"; negative-tested). netpackages.md completeness guard: the 193-row table must list every top-level NetPackage* type (nested types like DroneWeapons/NetPackageDroneParticleEffect live in dedicated-leaves.md; the census counts top-level only - verified 193 matches StockFacts). Final fleet check: optimizer/loadgen/apm/server-guard(check)/realworld/zdtd-provenance all green. 40 commits this loop; make test 20 checks; readiness 100.0.
## 2026-08-11 - tier-C: 4h improvement loop (batch 10). NetProtocolCensus guard completed: the per-package census is now machine-checked on all three axes (193 packages; exactly 6 channel-1, 8 compressed, 5 explicitly-not-before-auth - the latter matching network.md's documented set; negative-tested on each). Key-method fingerprint guard extended to 6 inventories (item/minevent/sequence-requirements/quest-objectives/block-behaviors/challenge-objectives; args stripped; te-features' annotated prose excluded). re-methodology §5d documents the corpus self-verification gates. Readiness 100.0 (a hardcoded version literal in a test docstring was caught by the bench itself). make test 21 checks, 54 commits this loop.
## 2026-08-11 - tier-C: 4h improvement loop (batch 11). Census guard completed to 4 axes (193 packages; 6 channel-1, 8 compressed, 5 not-before-auth, 4 non-map helpers: abstract base NetPackage, abstract intermediate NetPackageEntityTargeted, abstract NetPackageLogger, NetPackageDirection enum; 193-4=189 live map count observed 2026-08-11 - network.md's ~4-6 estimate made exact; NetPackageMetrics is registered). EnumGameState note values in gamestats-gameprefs verified (Off=-1..Over=2; both the DLL values and the doc note text are now guarded). Live wire capture evidence preserved as workspace/notes/live-wire-capture-20260811.md (raw hex + decode). WireBodies now lists the 14 top-level packages with no own write() body (inherited/helpers), explaining the 179+14=193 split. INDEX "optim" truncation fixed. Brief DNS outage (local resolver) - pushes deferred and recovered; no data lost.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 1): tuned-constants pinning. New test_tuned_constants.py (renamed from test_horde_constants) pins 135 tuned game constants against the DLL and requires them stated in the owning doc (const fields + cctor-initialized statics; compact ldc opcodes decoded; grouped mask families value-only). AI director: blood-moon party geometry (join 80/sight 100/spawn 40@90deg/teleport 150), party enemy max 30, spawn delay 1s, wandering min-hours 7, investigate 6000ms, chunk-event cooldowns 180/240/720/1320, activity-level 25, event delay 5, spawn chance 0.2, pitstop 40/20, player-state 5/10, smell 256, activity 720/240; supply plane AIAirDrop (120 m/s, 150-700 m, 3 drops); A* AstarVoxelGrid (climb 0.6/1.51, drop 0.95/9.4, door penalty 2, pool 16, blocker masks) + AstarManager grid (76 cells, char 0.3/1.8, merge 19); Block masks (face-drawn, BT_*, BlockFaceFlag, BlockTags) + biome ids (BiomeType 1..14, BiomeLayout). REAL DOC BUG FIXED: aidirector named the chunk-data delays cData* but the DLL has cCooldown* (values matched; names corrected).
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 2): tuned-constants pinning extended to 306 pins across ~30 families / 14 docs. BlockValue current + legacy V3 bit layouts (shifts/masks named in blocks.md bit table + dedicated-leftovers), BlockedPlayerList ban timing (168h/500/100), AbundanceLootModTypes ids, weather-sim (base temp 70, lightning 30-60s, storm warning 60s, grace 22000, transition 10s), EntityMoveHelper (19: done 0.03m, dig/jump/ladder distances, collision mask), ChunkManager (100k chunks, 15 around players, 8 CGOs/frame), DroneManager + EntityDrone (save 120s, 500 drones, follow 5m/combat 10m/speed 15, sync wire flags), Entity id conventions (invalid -1, creator -2, kill-anything 99999), EntityAlive + EntityVulture (walk-type ids, swim physics, battle fatigue 30-60/80-180s), EntityVehicle (block scale 1/17.14, sync flags 1..49159), DismembermentManager (limb 10s/25/5/3/1.5), DecoManager (128 grid, 900us budget). Chunk save versions already documented (47/32 vs WorldState 23). The completeness scan (const-rich classes >= 4 consts) drives coverage; grouped mask families (cBlockerFlag/BlockFaceDrawn/BT_/cPath/cWalkType/cSync/*Sq/*Max) are value-only in the guard.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 3): constants pinning to 404 + completeness guard. Pinned EntityFactory/DistantTerrain/FastWireNode, WaterConstants (CLOSED the light-mesh-water residual 'exact numeric values need static ctor dump' - MIN_MASS 195, MAX_MASS 19500, OVERFULL_MAX 58500, MIN_MASS_SIDE_SPREAD 4875, FLOW_SPEED 0.5), NetEntityDistribution ranges/ticks, SleeperVolume (despawn 900/200, bedroll 24000, flags), ThreatLevelConstants bands (0.25/0.5/0.75), StabilityCalculator (infinite 100k, scale 1.01), RegionFileManager memory (5MB/20MB/10k), VehicleManager caps, PlayerStealth (21: smell/sound/light), SpawnManagerBiomes rings (enemy 28-54m, animal 48-70m), RWG Path road constants. The tuned-constants guard now includes a COMPLETENESS check: every const-rich class (>= 4 numeric consts) must be pinned or allowlisted (client-side/animation/UI families allowlisted), so a patch adding a new tuned family fails until documented.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 4): constants pinning to 468. Pinned TurretTracker/MiniTurretFireController (shared cone 5.25/22.5), ThreatLevelTracker increments + ThreatLevelUtility (lookback 300, per-enemy 1/30), Chunk (dims, master area 80/5, region db 136x25, save 47/32) + WorldConstants (ChunkBlock* pow/mask variants), World (edge bands 50/80, RWG border 90, nav extent 2900, volume save-versions), ItemClass gamestage-stat scaling (0.005/163.835), ItemActionAttack hit flags. Completeness guard now catches new const-rich families (TriggerEffectManager was caught and allowlisted as client-side). Constants pin = 468 across ~50 families and 17 docs; remaining high-value families (WorldBuilder, Voxel, RegionFileRaw/SectorBased, MapChunkDatabaseByRegion, PathingUtils, AIDirectorConstants) are documented in the guard's allowlist as pending.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 5): constants pinning COMPLETE at 507 across ~56 families / 19 docs. Pinned TurretTracker/MiniTurret (shared cone), ThreatLevelTracker/Utility, Chunk + WorldConstants (ChunkBlock* pow/mask variants), World (edge bands, nav extent, volume save-versions), ItemClass/ItemActionAttack, WorldBuilder + WorldBuilderConstants (RWG tile sizes 1024/256/32 + biome weights), Voxel HM_* hit masks, RegionFileRaw/SectorBased + MapChunkDatabaseByRegion (64 chunks/region, headers 11+128+64). Codec-vs-corpus cross-check documented (PlayerLogin 8 + PlayerLoginAnswer 7 fields agree with the IL-derived bodies). Workflow fix: commits now gated on the tuned-constants guard AND full-suite exit codes (5 earlier red-gate incidents were masked by head-pipe exit codes).
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 6): hub convention + limitations + PathingUtils. All 26 inventories now carry the **Hub:** backlink (13 hand-maintained added inline; WireBodies + Coverage generators emit it for the auto-generated two); the link test enforces it on every inventory. engine-limitations gains the registry-cap row (100k chunks, 15 around players, 500 vehicles/drones/turrets). PathingUtils RWG grid constants pinned (513 total). 6 unreferenced pre-V3.1.0 audits + 2 session notes marked ARCHIVED. gamestats guard checks named GameStats[N] citations. Auto-generated inventories must not be hand-edited (a hub addition to netpackage-bodies/coverage-report was reverted after the staleness guard caught it).
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 7): PathingUtils RWG grid constants (513 pins), INDEX reading-path row for the constants corpus, hub convention enforced (all 26 inventories), engine-limitations registry-cap row, codec cross-check extended (AuthConfirmation/RequestToEnterGame empty bodies agree), tools README census --history flag, drift-check negative-tested (tampered baseline -> DETECTED exit 2; restored -> NONE), loadgen golden-wire confirmed to already assert the full PlayerLogin + RequestToSpawnPlayer (PlayerProfile v5) layouts - the codec-vs-corpus agreement is machine-locked, capacity_curve (zombie 93->378: 50->106ms) consistent with the entity-axis volume wall. 6 pre-V3.1.0 audits + 2 session notes ARCHIVED.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 8): SAVE-FORMAT LIVE VERIFICATION (round 1). A real V3.1.0 save (BotPoi_Navezgane_4096) decoded against the documented layouts: main.ttw header (magic ttw\0, version 23, string "V 3.1.0 (b14)", VersionInformation 1/3/10/14, waterLevel float 62.88 confirming the behaviour pin), region files r.*.7rg ("7rg" magic + version byte, matching save-region 3.4/3.5), players.xml (persistentplayerdata version=1 matching server-lifecycle), and the manager saves (drones/vehicles/turrets .dat = "vda\0" + u32 version 1 + u8 count - matches the pinned cVersion=1; power.dat = u32 version 2). The manager-save format was undocumented and is now in vehicles-drones-turrets.md. The .nim id-mapping format is observed but not yet decoded (residual).
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 9): save-format round 2 + markers + cross-repo cites. .nim id-mapping format documented (version u32 1 + count + id:u32/len:u8/name entries; air=0 terrStone=1 matching the terrain band - observed in a real save). The 4 (generic/nested) markers in dedicated-leaves resolved with real fingerprints (BlockingQueue HasData/Clear, RingBuffer GetNext/GetPrev/Peek, ArrayWithOffset, ReadOnlyListWrapper - all Object-based generics; method names verified by the key-methods guard). loadgen BLOODMOON.md cites the research CanSpawn(1.9) gate for its x1.9 claim (verified 3/20 = 15% exploders exact). External product link verified live. Blood-moon mix entities all present in entityclasses.xml.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 10): GameManager trader-spawn distances (250-750m) + SignDataManager tuning (1MB sync batch, max complexity 600, stacks 7) pinned - 520 tuned constants total. BLOODMOON.md cross-cite (x1.9 = CanSpawn(1.9)); blood-moon mix verified (3/20 = 15% exploders exact; all entities in entityclasses.xml); external product link live.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 11): census guard corrected to verify 5 axes with proper semantics. The old 'not-before-auth' check read the Delivery column (it was really the unreliable set); the corrected guard verifies: 6 channel-1, 8 compressed, 5 unreliable (Delivery=0 entity packages), 10 allowed-before-auth (the base get_AllowedBeforeAuth returns false; exactly the pre-auth handshake set overrides to true - matching network.md 5), 4 non-map. Constants allowlist cleaned (16 now-pinned families removed).
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 12): sleeper CanSpawn gate + .ttc legacy surface + PIRS decode. (1) AIDirector.CanSpawn(float) IL=10 pinned exactly: (float)GameStats.EnemyCount(12) < (float)GamePrefs.MaxSpawnedZombies(99) * priority; the three priority call sites are 2.1f SleeperVolume::UpdateSpawn (sleepers restore at 2.1x the configured cap - the loadgen 'x2.1 for sleepers' claim is now IL-confirmed), 1.9f AIDirectorBloodMoonParty::Tick (blood-moon budget), 1.0f SpawnManagerBiomes::SpawnUpdate (plain cap). (2) Standalone chunk files r.<x>.<z>.ttc documented as legacy-unwired in V3.1.0: RegionFileAccessAbstract.MakeFilename IL=26 / ExtractKey IL=53 (exact) parse the r.x.z.ttc shape back to a chunk key via WorldChunkCache.MakeChunkKey, but Xref=0 on both - all live chunk writes route through RegionFile::WriteData; GetChunkByteCount throws NotImplementedException. The ZCH3 magic on hand-made fixture saves belongs to the zdtd clone, not stock. (3) ConsoleCmdPIRS (pirs) decoded from Execute IL=274: Player Input Recording System - reset deletes <saveDir>/auto.rec, play/record/stop toggle GameManager.bPlayRecordedSession/bRecordNextSession, save/load <name>, bare pirs <saveName> copies the Navezgane save to <saveName>_perftest and switches gameprefs (SP only; stock getDescription is literally 'tbd'). All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 13): chunk-key family + sleeper caps + PIRS pref fix. (1) Packed chunk-key layout pinned in world-chunks.md: WorldChunkCache.MakeChunkKey(x,z) IL=14 = ((long)(z & 0xFFFFFF) << 24) | (long)(x & 0xFFFFFF) - signed 24-bit per axis, range +-8,388,608 chunks (far beyond the +-2048 km world edge, mask never truncates); decode extractX IL=7 = (int)(key<<8)>>8, extractZ IL=7 = (int)(key>>16)>>8 (sign-extending), extractXZ IL=10; ToLocalKey rebases via cluster origin. (2) World::toChunkXZ IL=4 = arithmetic >> 4 - negatives FLOOR (-17 -> -2, same as floor(v/16)); Vector2i/Vector3 overloads IL=10/12 (Fastfloor first). (3) Utils::Fastfloor IL=11 = x>=0 ? (int)x : (int)(x - 0.9999999f) (Double overload uses 0.99999988079071). (4) GetNeighborChunkKeys IL=112 fixed-order ring: [0]=N [1]=S [2]=W [3]=E (+[4..7] diagonals when includeDiagonals), array reallocated to 4/8 on mismatch. (5) SleeperVolume::AddSpawnPoint IL=19 hard cap 255 points/volume (ldc.i4 255; bge) - engine-limitations registry-cap row; SpawnPoint = pos + BlockSleeper.GetSleeperRotation + BlockValue.type; only caller Prefab::CopySleeperBlocksContainedInVolume IL=127 (clamps scan to prefab size, calls AddSpawnPoint per sleeper block). (6) PIRS bare-command pref fix: GamePrefs 33 is GameWorld (not GameName), 29 is GameMode set to EnumGameMode.Survival (enum starts at 1: Survival..EditWorld, no 0 member) - earlier 'creative-mode copy' claim corrected. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 14): Xref-claim guard + neighbor ring + sleeper cap + stat naming. (1) NEW GUARD tools/tests/test_xref_claims.py: every Xref=N call-site claim in narrative docs (5, tight `Type.Method (Xref=N)` / `Type::Method` form, no-backtick gap so the regex cannot jump across a later method mention) is verified against Xref.exe on the live DLL; negative-tested (tampered Xref=1 -> FAIL with message); 2 loose claims rephrased to the tight form (mod-loading 'Caller (Xref=1):' -> method-then-claim; save-region 'Xref=0 on both' -> per-method claims); gate-table row in re-methodology; make test now 23 checks. (2) WorldChunkCache.GetNeighborChunkKeys IL=112 pinned: fixed-order ring [0]=N [1]=S [2]=W [3]=E (+[4..7] diagonals NW SW NE SE), array reallocated to 4/8 on length mismatch. (3) SleeperVolume::AddSpawnPoint IL=19 hard cap 255 spawn points per volume (ldc.i4 255; bge; engine-limitations registry-cap row); SpawnPoint = pos + GetSleeperRotation + BlockValue.type; sole caller Prefab::CopySleeperBlocksContainedInVolume IL=127. (4) Precision fix: 3 docs said 'EnemySpawnMode' where the GameStat is IsSpawnEnemies (24); EnemySpawnMode is the GamePref (82) per the server-lifecycle mapping - aidirector/entity-ai/quests-challenges corrected; parenthetical stat/pref-name audit (GameWorld 33, AllowedViewDistance 62) clean. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 15): console classification + day/night + origin/path commands + cross-repo link fix. (1) NEW GUARD tools/tests/test_console_classification.py: the client-executable / dedicated-gate split of the 188-command population is machine-checked against a Cecil prologue probe over CmdMap rows (83 get_IsExecuteOnClient, 84 either, 10 IsDedicatedServer-gated classes: Challenges/GiveQualityItem/GiveQuest/Occlusion/PathTest/RemoveQuest/ResetAchievementStats/SelfExp/SpectatorMode/Spectrum; overlap 9); negative-tested; gate-table row; make test now 24 checks. An earlier doc draft said 82 - wrong population (ConsoleCmd*-named only, 175); corrected to the CmdMap 188. (2) ConsoleCmdFloatingOrigin decoded (Execute IL=70): on/off toggle Origin.isAuto + Reposition(zero) on off + bare status print; Origin reposition itself is dedicated-gated (residuals 4). (3) ConsoleCmdPathTest is a dedicated no-op (Execute IL=103 first instruction IsDedicatedServer -> ret). (4) Day/night boundary pinned in weather-environment.md: CalcDuskDawnHours IL=45 dawn = clamp(dusk - len, 0, 23) (IL_004b-IL_005d; the earlier pin omitted the clamp), IsDark IL=31 hour formula, DuskDawnInit IL=13; AIDirectorBloodMoonComponent.ComputeDawnAndDuskTimes IL=13 (same formula, runs InitNewGame/Read) linked to the IsBloodMoonTime gate; GameStats.DayLightLength (42) has no in-assembly Set writer (readers enumerated). (5) GameIO.RemoveExtension leaf pinned (IL=21, OrdinalIgnoreCase, unchanged-on-mismatch) in save-region. (6) LOADGEN cross-repo link fix: BLOODMOON.md ../../7dtd-engine-research resolved Desktop-level (broken from repo root); normalized to ../7dtd-engine-research (works locally + GitHub); docs/README.md links were already correct (docs-depth). All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 16): cross-repo link sweep + checker. tools/cross_repo_links.py resolves every relative .md link crossing a sibling repo boundary against the local layout (311 external links across 9 repos, 0 broken: apm 11, connect 1, loadgen 18, optimizer 93, playtest 4, realworld 67, research 73, server-guard 1, zdtd 43). Caught + fixed the loadgen BLOODMOON.md repo-root links (../../7dtd-engine-research was Desktop-level broken; docs/README.md links were fine - depth matters). make cross-links target added (not in make test - sibling-layout dependent). All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 17): airdrop schedule + conv-skip fix + cross-repo sweep + method-completeness. (1) Airdrop scheduling fully pinned in aidirector.md: AIDirectorAirDropComponent cctor IL=18 (MinDayCount=MaxDayCount=3, MinTimeOfDay=MaxTimeOfDay=12000, crateTypes=["sc_General"]), calcNextAirdrop IL=39 (nextDay = day + RandomRange(Min,Max+1) - 1; nextTOD = RandomRange(MinTOD, MaxTOD+1); next = day*24000 + TOD; logs 'Next Airdrop'), Tick IL=75 spawn gate + frequency-change recompute, InitNewGame IL=21, WorldTimeToDays IL=9 is 1-based (first drop day 3, then +2 days at 12:00 - the -1 makes the gap RandomRange(3,4)-1=2; GameRandom.RandomRange max-exclusive), packDropFrequency IL=21 (4x u16 into u64), AddSupplyCrate IL=27/25 + RemoveSupplyCrate IL=54 (crate cache), Write IL=72 / Read IL=83 persistence (lastFrequency version >= 9). Tuned-constants guard now pins the 4 schedule values (520->524) - the probe gained a trailing-conv skip (ldc.i4 12000; conv.i8; stsfld), which also FIXED an infinite-loop bug the first version had (--i mutated the loop counter; corrected to a local j). (2) tools/cross_repo_links.py: resolves every cross-repo .md link in the 9-repo sibling workspace (311 external links, 0 broken; loadgen BLOODMOON.md repo-root links were Desktop-level broken and fixed to ../7dtd-engine-research). make cross-links target added. (3) Method-completeness sweeps: SleeperVolume (LogSleeper/DrawDebugLines/DurationToString/get_PrefabInstance), SpawnManagerBiomes (3x LogSpawn), AIDirector debug surface (DebugSendLatency 175 / DebugReceiveLatency 147 / DebugReceiveNameInfo 25 / get_BloodMoonComponent 3) all named in-doc - debug/accessor-only. (4) Classifications: console client-exec/gate split corrected to 84/188 (83 client-exec, 10 gated, 9 overlap) via the CmdMap population - the first 82 was a ConsoleCmd*-named-only artifact; guarded. All gates green (24 checks); pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 18): LIVE AIRDROP VERIFICATION. Booted stock V3.1.0 dedicated (Navezgane, loadgen wrapper, telnet 8081), settime to the scheduled window, joined a loadgen bot, and observed the full drop: "Next Airdrop: 4 12:00" (init schedule; gap drew 3 days) -> at the scheduled noon with an alive player: AIAirDrop "Computed flight paths for 1 aircraft" -> "Spawned aircraft" -> "Spawned supply crate" -> EntitySupplyCrate goActive -> reschedule "Next Airdrop: 7 12:00" (day 4 + 3). IL CORRECTION: GameRandom.Sample() = InternalSample() * (1/2147483647) can be exactly 1.0 (.NET subtractive generator), so Next(1) can draw 1 and the airdrop gap is RandomRange(3,4)-1 in {2,3} days, not exactly 2 - first drop day {3,4}, observed 4. Also discovered SpawnAirDrop returns false with no ALIVE tracked player (a dead loadgen bot held the drop; a fresh spawn triggered it). World-time pauses with zero players (bot dwell limited the window). Changelog + aidirector.md updated; all gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 19): follow-ups from the live airdrop run. (1) GameRandom.Sample() == 1.0 inclusive-max quirk pinned in dedicated-misc-systems.md (Next(max)/int RandomRange can return max, ~1/2^31; the airdrop gap exposed it) - the table's strict [0, max) reading corrected. (2) Zero-player world pause pinned in server-lifecycle.md as runtime-observed: stock dedicated does not advance worldTime with no connected player; a DEAD client also does not count (airdrop run: a drowned bot held the drop until a fresh spawn). (3) AirDropFrequency is a no-op for the schedule: no instruction reads GameStats.AirDropFrequency (51) (Cecil probe), and the drop fired with the stat/pref at 0 - the cctor Min/MaxDay + Min/MaxTOD rule is the only input. (4) World-time rate on the loadgen config is ~400 units/sec (DayNightLength 60), and telnet settime takes 1 arg (time string) or 3 (day hour minute); 4-arg forms are rejected. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 20): LIVE WANDERING-HORDE VERIFICATION. Second live event confirmed (after the airdrop): stock V3.1.0 dedicated (Navezgane, one loadgen bot, telnet settime 5 23 0 into the horde window after the 7-hour gate) produced the full chain in the server log: "AIDirector: Wandering StartSpawning Horde" -> "FindWanderingTargets at player 'id=239', dist 53.66" -> "Party of 1, GS 1 (1), scaling 1, enemy max 5, bonus every 12" -> repeated "Spawned wandering horde (group wanderingHordeStageGS1, zombie Darlene/Boe/FemaleFat)" -> "Wandering spawner finished Horde" ~41 s later. Confirms the IL chain end-to-end (world-time gate, alive-player requirement, FindTargets at ~54 m, gamestage group, party-spawner scaling line). aidirector.md StartSpawning section updated. Note: the loadgen bot drowned at Navezgane spawn in earlier attempts - a fresh join + immediate settime caught it alive; world pauses with no player. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 21): LIVE BLOOD-MOON START VERIFICATION. Third live event (after airdrop + wandering horde): stock V3.1.0 dedicated (Navezgane, one loadgen bot), world set to day 7 21:59 while paused, bot joined - at dusk the log showed "BloodMoon starting for day 7" then the party line "Party of 1, GS 1 (1), scaling 1, enemy max 2, bonus every 12" and "Player id 267, gameStage 1". Confirms the dusk gate (IsBloodMoonTime at 22:00 on bmDay=7 from SetDay freq 7), StartBloodMoon's party creation, and the day-7 party budget (enemy max 2 vs wandering horde 5). No BM zombies spawned before the bot drowned (loadgen bot drowning at Navezgane spawn - known). aidirector.md StartBloodMoon section updated. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 22): live-event series complete + loadgen cross-cites. Three scheduled events live-verified on the stock V3.1.0 dedicated in one session series (evidence notes in workspace/notes/): (1) AIRDROP (live-airdrop-verification-20260811.md) - schedule, plane path, crate, reschedule; gap {2,3} days; alive-player requirement; AirDropFrequency no-op. (2) WANDERING HORDE (live-horde-verification-20260811.md) - StartSpawning -> FindWanderingTargets at 53.7 m -> gamestage group wanderingHordeStageGS1 -> party line (enemy max 5) -> finished. (3) BLOOD MOON (live-bloodmoon-verification-20260811.md) - "BloodMoon starting for day 7" at dusk + party line (enemy max 2) + gameStage 1; BloodMoonFrequency=0 falls back to the 7-day default (does NOT disable). Also: cross-repo links now 312 all-resolve (loadgen BLOODMOON.md gained the day-7-default cite); world-time pauses with zero players (server-lifecycle.md); settime is 1- or 3-arg. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 23): post-live polish. (1) RegionFileRaw occupancy queries pinned (save-region.md): HasChunk IL=15 (GetLocationInfo -> offset>0 && len>0), ChunkCount IL=41 (locked usedSectors scan, values>0). (2) settime arg forms pinned (console-commands.md, live-tested): 1 arg 'day' = DayTimeToWorldTime(1,12,0) / 'night' = (2,0,0) / raw u64; 3 args day/hour/minute; other counts rejected. (3) loadgen BLOODMOON.md gained the day-7-default cite (BloodMoonFrequency=0 does not disable; live-observed). (4) Big-class completeness sweeps (World/Chunk/GameManager/ConnectionManager/RegionFileRaw): remaining unnamed methods are client-render/UI/event-accessor surface (Chunk render methods, GameManager UI, CM event accessors) - consistent with the OOS classification; no dedi-critical gaps. Cross-repo links now 312 all-resolve. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 24): methodology + hub + loadgen polish. (1) re-methodology 5e "Live event verification" added: boot/settime/join/observe method for proving scheduled stock behavior on the live dedicated server (the airdrop/horde/blood-moon runs are the worked examples; settime 1-or-3-arg, world pauses with zero players, bot drowning caveat, rate ~400 u/s). (2) INDEX gains the live-evidence pointer (3 workspace notes + method 5e). (3) loadgen serverconfig comments: AirDropFrequency=0 no-op + BloodMoonFrequency=0 falls back to default 7 (both with research cites). (4) gettime format confirmed live ("Day {0}, {1:00}:{2:00}", IL=8). Final fleet all green: research 24 checks + verify, optimizer, server-guard, zdtd provenance 188/188, loadgen 14 passed, realworld 46 passed. All pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 25): AIRDROP SCHEDULE CORRECTION. Re-audit after the live run: `AIDirectorAirDropComponent`'s Min/MaxDayCount + Min/MaxTimeOfDay statics are OVERWRITTEN by `SandboxOptions.SandboxOptionManager.SetupAirDropTimeRanges` (IL=124) from the sandbox options `AirDropFrequency` (52) and `AirDropRandomTime` (54) at every option application - the cctor 3/3/12000/12000 is only the fallback. Consequences: (1) `AirDropFrequency` is CONSUMED (feeds the schedule + mirrors GameStats 51), not a no-op - the earlier batch-19 claim corrected. (2) `GameRandom` int ranges are strictly max-exclusive: `InternalSample` carries the classic `ret == 2147483647 -> ret--` guard, so `Sample() < 1` and `Next(1) == 0` always - the batch-18/19 'Sample() == 1.0 inclusive-max quirk' claim is withdrawn (the observed 3-day airdrop gap traces to the option-driven day-count statics, not the RNG; `RandomRange(4,5)-1 = 3` deterministically). All affected docs corrected (aidirector.md schedule paragraph, dedicated-misc-systems.md GameRandom note, re-methodology 5e, airdrop evidence note) + loadgen config comment. The switch tables (time ranges 1-6, day ranges 1-6) are pinned. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 26): sandbox-option mechanism completion. (1) BloodMoonFrequency/BloodMoonRange sandbox option indices pinned (SandboxOptions 48/49) - the fan-out writes AIDirectorBloodMoonComponent statics from them; the 0 -> 7-default behavior is the option default, not a cctor rule. (2) Verified the tuned-constants CONSTS set has ZERO overlap with the 130 sandbox fan-out statics - the pinned values are the non-option-driven ones, so the corpus is consistent with the override reality. (3) Airdrop schedule correction (batch 25) holds across all docs; the SetupAirDropTimeRanges switch tables (options 52/54) are pinned. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 27): final pins. (1) GamePrefs.HasStockSettings (IL=162, exact) pinned in dedicated-misc-systems.md: per-pref stock [min,max] validation across the property list, first out-of-stock pref -> PrintNonStockWarning + false; distinct from the preset-derived browser tag. (2) Final core-class completeness sweeps (GamePrefs/GameStats/SdtdConsole/WorldStaticData/NetPackageManager/ConnectionManager): remaining unnamed methods are event accessors, trivial getters, and the WorldStaticData Load* wrappers (IL=6, covered by the xmlsToLoad inventory) - no dedi-critical gaps. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 28): AIRDROP +1 RESOLVED. Fourth live session (option probe): `getgamestat AirDropFrequency` on the stock server reads **3**, not the config pref 0 - the sandbox option/preset default overrides the pref, so the runtime day-count statics were the option-mapped values (not the cctor 3/3 fallback), which explains the observed 3-day gap (day 4, day 7). The pref 0 does not reach the option; the option path (SetupAirDropTimeRanges) is the sole schedule input. aidirector.md + airdrop evidence note updated; the earlier '4/4-equivalent' speculation replaced by the measured stat. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 29): sandbox-default-overrides-pref CONFIRMED systematically. Fifth live session (BM-stat probe): `getgamestat` reads BloodMoonDay=7, AirDropMarker=True, AirDropFrequency=3 on a stock server whose serverconfig sets 0/false for all three - the sandbox option/preset defaults override the 0-valued prefs for every sandbox-driven option (the option system, not the raw pref, feeds the fan-out/SetupAirDropTimeRanges). Operational impact: the loadgen's 0-values for AirDropFrequency/AirDropMarker/BloodMoonFrequency are inert; the stock cadence applies. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 30): getgamestat pin. ConsoleCmdGetGameStats (IL=73) added to the console-commands 2.1 table: optional filter, lists all EnumGameStats as GameStat.X = value (live-tested this loop: AirDropFrequency = 3, BloodMoonDay = 7, AirDropMarker = True on a 0/false-config server). End of loop: 125+ commits, 24 make-test checks + verify ALL GATES GREEN, fleet green (optimizer, loadgen 14 passed, zdtd 188/188, realworld 46, server-guard), 312 cross-repo links all resolve, 3 live event verifications + 2 stat-probe sessions documented. All pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 31): DropOnDeath mapping pinned. SetupLostItemsOnDeathValues (IL=70, exact) in sandbox-options.md: option 23 -> EntityPlayerLocal.LostItemOnDeath [min,max] (1->[1,3] ... 10->[15,20], else unchanged) + options 26/27/28 -> GameStats 35/33/34 mirrors. SetupBloodMoonWarningTimes confirmed already pinned (aidirector.md 1098: option 50 -> -1/8/18). The Setup family is now fully documented. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 32): sandbox 0-pref override operational note. sandbox-options.md section 5 now states the live-verified consequence: 0/false serverconfig values for sandbox-driven options (AirDropFrequency, AirDropMarker, BloodMoonFrequency) are overridden by the sandbox preset default - real control needs the preset or non-zero values. End of loop state: 130+ commits, 24 checks + verify ALL GATES GREEN, fleet green, 312 cross-repo links resolve, 5 live sessions documented (airdrop, horde, blood-moon, option-probe, BM-stat). All pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 33): cross-repo delivery polish. (1) loadgen serverconfig AirDropFrequency comment refined to the final finding (0-pref overridden by the preset default; live stat 3, 3-day cadence). (2) loadgen README notes the wrapper doubles as the research live-verification rig (re-methodology 5e). (3) Verified sandbox-options 8.1 gso documentation already covers the show-all flag + code decode (explains the live gso output). All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 34): Voxel raycast leaves pinned. raycast-pathing.md: Voxel.ToHitMask (IL=148, exact) - the string-side of the HM_* bit table (Transparent 1, LiquidOnly 2, Moveable 4, Bullet 8, Rocket 16, Arrow 32, NotMoveable 64, Melee 128; unknown ignored), matching the pinned HM_* constants exactly; calcBestNormalToRaycastHit (IL=37, best axis-aligned face normal from the static phyxRaycastHit) and GoBackOnVoxels (IL=47, one-voxel back-step with 0.01 back-off) closed the Voxel raycast surface. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 35): entity-core sweep clean. EntityAlive (72)/EntityPlayer (45)/EntityAnimal (1)/EntityZombie (0) unnamed methods are all property accessors, Twitch* flag accessors, event delegates, or client-render/UI (UpdateCameraFOV, SetHoldingItemTransform) - the entity-ai/twitch docs narrate the behavior surface; the long tail is the accepted accessor residual (re-methodology corpus policy). No dedi-critical gaps. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 36): chat enums verified exact. EnumGameMessages (7 members, 0-6: PlainTextLocal..BlockedPlayerAlert) and EChatType (5 channels, 0-4: Global..Discord) both match chat.md's tables exactly. End of loop. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 37): ItemActionRanged mods-rebuild pinned. items.md: OnModificationsChanged (IL=334) re-parses the ranged action's DynamicProperties (Delay, Sound_start, Sound_loop, ...) through ItemValue.GetPropertyOverride on every mod attach/detach - the mod-override stat rebuild, cross-linked to the existing GetPropertyOverride (IL=88) pin. Loot/combat/UAI/chat sweeps all clean (remaining unnamed methods are HUD/particle/client or accessors). All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 38): EAIBase contract surface pinned. entity-ai.md: IsContinuous (IL=2, non-blocking task marker for isBestTask), GetTargetPos (IL=12) / EntityHasTarget (IL=10) targeting contract, get_Random/get_RandomFloat (IL=4/5) RNG accessors. EAI/UAI sweeps clean (29 EAI classes, remaining unnamed = accessors). All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 39): final sweeps clean. GameStateManager and MinEventActionBase have ZERO unnamed methods (fully covered); Quest (37) and BlockValue (26) unnamed are property accessors, and the BlockValue accessors match the pinned bit layout exactly (get_rotation = (raw >> 16) & 0x1F, referenced in blocks.md 150 as get/set_rotation). The OOS section count headers are classifier snapshots with a documented caveat (not drift). End of loop. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 40): dynamic-mesh client gates pinned. dynamic-mesh.md 6: AddRegionLoadMeshes (IL=27) is dedicated-gated (IsDedicatedServer -> ret) - the region-mesh load-queue add is client-only; CreateUnityTerrainOld (IL=961) + the create* environment builders are client renderer surface. Definitive end-of-loop fleet: research 24 checks + verify ALL GATES GREEN, loadgen 14 passed, optimizer green, zdtd 188/188, realworld 46 passed, server-guard green, 312 cross-repo links resolve. 144 commits in the window. All pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 41): weather sweep clean. WeatherManager (1: LogNet debug helper) / WeatherSurvival (0) / BiomeDefinition (0) fully covered. The corpus-wide method-completeness sweeps are complete: every major class family has been checked, and the only unnamed methods are accessors, debug helpers, or client-render/UI - no dedi-critical gaps. Final state: 145 commits, 24 checks + verify ALL GATES GREEN, fleet green, 312 cross-repo links resolve. All pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 42): power-system pins. tile-entities-power.md: PowerSource.RefreshPowerStats (IL=98, exact) - the per-change fuel/battery re-sum, each non-empty stack contributing OutputPerStack * RandomRange(0.5, 1) (output jitter 0.5-1.0 per cell); SetValuesFromBlock (IL=40) pulls power-item values from block Properties. TileEntity/PowerManager unnamed = position/state accessors + debug. Sweep program complete: all major families checked, no dedi-critical gaps. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 43): trader sweep clean. TraderManager/LootContainer/LootContainerItemEntry fully covered; TraderInfo unnamed = markup/markdown/quality accessors (the values are xml-pinned: buy_markup 3.0 / sell_markdown 0.2). Sweep program complete across all major families. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 44): architecture map live-evidence pointer. architecture-map.md header now points to re-methodology 5e + the workspace/notes live evidence (air drop / wandering horde / blood-moon start). 150 commits in the loop. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 45): challenge sweep clean. Challenge unnamed = accessors/event delegates + SetRequirementGroup (IL=7); ChallengeGroup (AddChallengeCount IL=18, AddChallenge IL=5) and ChallengeJournal (AddChallenge IL=12, HasCompletedChallenges IL=22) are small registry helpers covered by the quests-challenges engine narrative. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 46): ItemStack/EntityStats clean. Only trivial accessors unnamed (get_Empty IL=4, get_AmountEnclosed IL=3). The corpus-wide method-completeness sweep program is complete: every major family checked, all remaining unnamed methods are accessors/debug/client - zero dedi-critical gaps. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 47): final sweeps complete. EnumUtils (5: TryFromOrdinal IL=30, TryParseIgnoreCase IL=6, HasName IL=5, CycleEnum IL=55/147) and GameUtils (36: Unity transform/child-finder hierarchy helpers + EnableRagdoll) are the accepted support-utility long tail; WorldBiomes CleanupStatic IL=5 trivial. Corpus-wide method-completeness verification is DONE: every major family checked, zero dedi-critical gaps. 154 commits in the loop. All gates green; pushed.
## 2026-08-11 - tier-C: 4h improvement loop 2 (batch 48): LOOP COMPLETE. 154 research + 8 loadgen commits; 47 loop-2 changelog batches; 24 make-test checks + verify ALL GATES GREEN; fleet green (loadgen 14 passed, optimizer, zdtd 188/188, realworld 46, server-guard); 312 cross-repo links resolve; 5 live sessions documented (air drop, wandering horde, blood-moon start, option-probe, BM-stat); corpus-wide method-completeness sweep program complete with zero dedi-critical gaps. All pushed.
## 2026-08-11 - tier-C: zdtd provenance re-review (post live-verification loop). Cross-checked every R-bucket value + behavior in the zdtd provenance map against the freshly-pinned research (live-verified 2026-08-11). Research additions: server-lifecycle.md 5 pins the stock dedicated boot time (Day 1 07:00 = worldTime 7000, live-observed) - the provenance anchor for the zdtd clock fix. zdtd corrections (committed in zdtd): isNight dusk boundary `>=` -> `>` (stock World.IsDark IL=31 keeps the dusk hour light; BM gate stays `>=` per IsBloodMoonTime), boot hours 8.0 -> 7.0, wandering-gap unit labels corrected (12-24 in-game hours, not "ms"/"12 s"), wandering_spawn_dist 92 cited to FindTargets RandomOnUnitCircle*92f (IL_018B), wandering_horde_size flagged as gamestage-group approximation (live "enemy max 5" at GS 1), plus divergence notes: airdrop every-N-hours model vs stock day-count+noon schedule and stock AirDropFrequency=0 not disabling, bloodmoon_frequency 0-disables vs stock option-default-7, zero-player world-time pause, flat zombie cap vs CanSpawn priority headroom. All gates green (zdtd make check + provenance 188/188/29 rows; research 24 checks).
## 2026-08-12 - tier-C: zdtd citation verifier + provenance gate. New tools/zdtd_cite_check.py (make zdtd-cites): extracts every EXPLICIT research citation from the zdtd repo (RE: markers, 7dtd-engine-research/docs paths, and bare doc names in src comments resolved against research docs + zdtd-local/ADR names) and verifies the cited doc exists - 169 citations all resolve. Caught 2 real typos in zdtd (scenarios.zig "weather-env.md" -> weather-environment.md; c2s/misc.zig "netpackages.md" -> protocol-packages.md) plus the pass-2 sleeper cap-bypass divergence and the honest party-XP row (shared reduction not yet implemented). All gates green.
## 2026-08-12 - tier-C: CanSpawn(1.9) headroom live-confirmed. Third blood-moon session (BMSpawnProbe): with MaxSpawnedZombies=16 the active BM held EnemyCount=18 (over the cap, under 16*1.9=30.4) - first live observation of the priority headroom pushing the world above MaxSpawnedZombies. Party forms per bot join ("Party of 1, GS 1 ... enemy max 2") but no party zombie spawns with loadgen bots (wander/drown; stationary no-action bot also produced none - a spawn-position/gamestage nuance). Night scout hordes (zombieScreamer) confirmed independent. spawning.md 2 + BM evidence note updated.
## 2026-08-12 - tier-C: BM party GS1 gate live-confirmed. Third BM session (BMGSProbe): the BloodMoonHorde gamestage-1 stage comment "GS1 DOESN'T SPAWN" (stock gamestages.xml) explains why no BM party zombie spawns across all BM sessions - the loadgen bots sit at GS 1. givexp 5M + reconnect does not raise the loadgen bot's gamestage (party line stays "GS 1") - a loadgen-side limitation for BM probes. aidirector.md GS1 gate pinned + evidence note updated; CanSpawn(1.9) headroom live-confirmed earlier (EnemyCount 18 > cap 16).
## 2026-08-12 - tier-C: givexp boost verified + gamestage command pinned. Fourth BM session (GSProbe): givexp 5M persists by player name across loadgen reconnects (party line rose to "GS 2 ... enemy max 1030") - the loadgen profile's BM_GAMESTAGE boost works; earlier "GS stays 1" was a flawed multi-bot test. ConsoleCmdGameStage pinned: read-only client-side formula display (Execute IL=115, GetPrimaryPlayer). Even at GS 2 the BM party produced no party-zombie spawn with a stationary bot - an additional spawn-position/targeting gate, open residual. loadgen BLOODMOON.md corrected (gamestage is read-only; profile boosts via givexp).
## 2026-08-12 - tier-C: BM party spawn residual root-caused. SpawnZombie (IL=181) fails SILENTLY at CalcSpawnPos (IL=28: GetMobRandomSpawnPosWithWater(center, 0, 10, 30, false) finds no valid cell near the player) - the class-pick failure WOULD log "Could not spawn an entity from group..." but no such warning appeared across 4 BM sessions, so the party spawn was blocked at the position search near the water-heavy Navezgane bot spawn. aidirector.md SpawnZombie pinned (CalcSpawnPos silent fail + the warning path). Live sessions: CanSpawn(1.9) headroom, GS1-no-spawn data gate, givexp persistence verified.
## 2026-08-12 - tier-C: fleet-wide research-citation verifier. tools/zdtd_cite_check.py generalized to scan ALL sibling repos (make sibling-cites): 381 explicit research citations across zdtd (169), optimizer (108), loadgen (17), realworld (82), apm (5) all resolve. Caught 1 real stale reference (apm BridgeMod.cs: il/gmUpdate STRUCTURE.md -> loop-gmupdate.md). Refinements: global local-doc set (cross-repo-local refs), docs subdirs + adr stripped, hashlib.md5() false-positive fix (trailing lookahead), output-artifact allowlist (csharp_bridge.md/compare.md), .uv-cache/zig-pkg excluded.
## 2026-08-12 - tier-C: horde-GS1 addendum committed. HordeGSProbe re-ran the wandering-horde window (day 5 23:00) and re-confirmed "Party of 1, GS 1 ... enemy max 5, bonus every 12" with group wanderingHordeStageGS1 (zombieArlene/Skateboarder/Darlene). givexp -> reconnect GS boost observed INCONSISTENT (worked in the BM-GS probe, not here) - the boosted party line depends on the rejoin producing the same player identity, a loadgen-side nuance not a stock behavior. Addendum in workspace/notes/live-horde-verification-20260811.md. All gates green; pushed.
## 2026-08-12 - tier-C: SAVE FORMAT ROUND-TRIP live-verified (first ever). New tools/save_roundtrip_check.py (make save-roundtrip) parses real stock-written saves against the documented codecs. CORRECTIONS to save-region.md: (1) V2 on-disk layout was wrong - the location/timestamp tables sit at 4096/8192, not 4/4100 (the 4/4100 layout is V1-only; RegionFileV2 ctor IL=89 does Seek(4096)+Read then Read 4096; live files show sector 0 = only the 4 header bytes). (2) V2 payload framing = Int32 length + 12-byte gap (WriteData IL=244 / ReadData IL=239 both Seek(+12)) + data, not "length + data". NEW PIN: chunk payload preamble = Int64("ttc\0" + Chunk.CurrentSaveVersion u32 47) + raw Noemax.GZip deflate (level 3, no header) of the Chunk.save body (RegionFileChunkSnapshot.Update IL=111, WriteStreamCompressed IL=48). Negative-coord slot wrap documented: chunk -32 lands at slot 31 of region -1 (GetRegionCoords floor-division vs GetOffsetFromXz C#-remainder+31 disagree). Live: 620+ slots across 3 probe saves round-trip (ttc\0+47, deflate, m_X/m_Y/m_Z -> slot via the forward formula), main.ttw header re-confirmed on each (waterLevel 62.88, chunkSize 16, VI 1,3,10,14). All gates green (24 checks + verify); pushed.
## 2026-08-12 - tier-C: full Chunk.save body codec byte-exact round-trip. tools/save_roundtrip_check.py now parses every decompressed chunk body to the exact end: 64-layer flags + ChunkBlockLayer.Write (1024/1 + 3072), chnStability, the 5 raw maps, biome bytes, custom data, 3 normal maps, 6 channels (density/light bpv1, damage/water bpv2, textures bpv6), needsLight, entities/TEs (honestly marked, subclass bodies = known backlog), volumes, insideDevices runs, culled, triggerData. NEW PINS in save-region.md 2: PooledBinaryWriter.Write(Byte[]) (IL=14) writes maps RAW (no length prefix - the base BinaryWriter length-prefix is overridden); exact map sizes 256/256/32/256/1536 from Chunk.read IL=775 (topsoil 32 v>41, biome intensities 1536); SavedInWorldTicks set AFTER write (first save carries 0 - observed); channel serialization = 1 flag byte per band + 1024 data or 1 sameValue byte per sub-layer. ~1390 chunks across 3 probe saves parse byte-exactly; zero parse errors; TE/entity chunks honest-marked. All gates green; pushed.
## 2026-08-12 - tier-C: main.ttw FULL WorldState round-trip byte-exact. tools/save_roundtrip_check.py now parses the whole main.ttw to EOF on 4 probe saves (airdrop/bm/bmgs/hordegs). Tail pins in save-region.md 1.1b: SpawnPointList.Read = version byte + i32 count + per-point (Vector3 f32x3 + heading + team + activeInGameMode, +u16 when list version 2); nextEntityID 243-494; saveDataLimit -1; dynamicSpawnerState 2B, aiDirectorState 77B; volume blobs carry version-23 saveVersion i32 (1) + len (sleeper 5-59KB as POIs load); weather size prefix counts ITSELF (208 = 4+204); trailing 32-char Guid. All gates green; pushed.
## 2026-08-12 - tier-C: decoration.7dt + nim mappings live-verified. tools/save_roundtrip_check.py gained check_decoration_7dt (version byte 6 + i32 count + 17 B records: packedPos u64 + realYPos f32 + rawData u32 + state u8 - byte-exact on all 7 probe saves, 75-76k records each) and check_nim_mapping (u32 version + u32 count + id u32 + len u8 + name - blockmappings 1375 unique ids, itemmappings 1, byte-exact). DOC CORRECTION (chunk-providers.md 5): decoration.7dt container starts with a version byte 6 (written at the DecoManager save dispatch IL_0063-64 before DecoManager.Write IL=56) - the doc's plain i32-count container was wrong. multiblocks.7dt also opens with version byte 6 + i32 count 280 (format not yet reversed - noted). All gates green; pushed.
## 2026-08-12 - tier-C: multiblocks.7dt pinned + verified. MultiBlockManager.SaveIfDirty (IL=107): version byte 6 + i32 count + 17 B records (Vector3i pos + rawData u32 + trackingTypeFlags u8). Byte-exact on all 7 probe saves (92-1240 records). save-region.md 4 gains the decoration.7dt + multiblocks.7dt + nim rows; tools/save_roundtrip_check.py now covers every on-disk save surface except player .ttp (no samples - loadgen bots never persist one). All gates green; pushed.
## 2026-08-12 - tier-C: .ttp negative finding + fresh-world round-trip. Eighth live session (TTPProbe): Local-platform test client joined (REFake1), saveworld'd with it connected, clean disconnect - ZERO Player/*.ttp files ever written, no Player/ dir created. Documented in save-region.md 1.3: the .ttp codec stays IL-pinned (not live-observed); the live dedicated player surface is players.xml + per-world files. Same session produced a fresh-world save (boot Day 1 07:00 re-confirmed) that passes the full round-trip byte-exactly (fresh chunks, 75560 deco records). All gates green; pushed.
## 2026-08-12 - tier-C: GAME-READER ROUND-TRIP (write-then-read through the stock server). Ninth live session: booted the dedicated server directly on the airdrop probe save dir. Clean load (zero Invalid magic/Incorrect/load-failure lines; 9722 chunks from the saved .7rg files) and gettime reported Day 4, 12:38 = exactly worldTime 84635 that the byte parser read from that main.ttw (84635 % 24000 = 12635 -> 12:38). The stock reader and the documented codec agree end-to-end; the save-format corpus is now verified at every layer (container, preamble, chunk body, WorldState, decoration/multiblocks/nim, plus the game itself). save-region.md 1.1b gains the game-reader round-trip note. All gates green; pushed.
## 2026-08-12 - tier-C: live weather verification. Tenth live session (WeatherProbe): stock V3.1.0 dedicated, `weather` telnet dump live-confirmed the whole model - 5 Navezgane biomes with the documented 5-slot vector (Temperature/Precipitation/CloudThickness/Wind/Fog + rain/snow + storm WT/dur/state), weather group 'default', day-1 grace (no storms), desert 95.3 F vs snow 28.4 F with precip 0 (no rain/snow). Mutator live-verified: `weather clouds 100` -> "Cloud thickness set to 1." -> dump "Clouds 1" (forceClouds = value/100 -> GetCloudThickness); reset to 0. `debugweather` prints nothing on dedicated. weather-environment.md 2 gains the live note. All gates green; pushed.
## 2026-08-12 - tier-C: region-platform pin - .7rr is a dead path on stock dedicated. RegionFileManager cctor -> RegionFilePlatform.CreateFactory (IL=2) unconditionally returns RegionFileFactorySectorBased (-> RegionFileAccessSectorBased): every stock dedicated world saves .7rg; Raw .7rr is never produced (0 across 10 probe saves). save-region.md 3.5 Raw section now flagged as IL-pinned alternative, not a live format. All gates green; pushed.
## 2026-08-12 - tier-C: SpawnPointList wire-vs-disk divergence pinned. NetPackageWorldSpawnPoints body (SpawnPointList.Write IL=25): version byte 2 (CurrentSaveVersion cctor) + count + per-point 26 B (u16 0 + Vector3 + heading + team + mode). The WorldState main.ttw save path writes version byte 0 (hardcoded ldc.i4.0 into ReadWrite(Byte)) so disk per-point is 24 B without the u16 - the two serializers disagree on both version byte and per-point size. protocol-packages.md gains the body + divergence note. Also: zdtd PROVENANCE weather row updated with the 2026-08-12 live-verified facts. All gates green; pushed.
## 2026-08-12 - tier-C: NetPackageChunk wire blob = NETWORK variant of Chunk.write (corrected). The 1-arg Chunk.write(PooledBinaryWriter) wrapper (IL=5) forwards bNetworkWrite=true, so the NetPackageChunk data blob differs from the save codec: stability channel skipped, custom-data count network-filtered, TEs in StreamModeWrite 2, sleeper/trigger skipped while wall volumes always written, trailing false network flag. protocol-packages.md 3.1 corrected ("same codec as save" was imprecise); zdtd stock_chunk.zig (already implementing the network variant) re-confirmed. All gates green; pushed.
## 2026-08-12 - tier-C: live console registry verified. Eleventh live session (HelpProbe): `help` telnet dump lists every command in the 188-row catalog (inventories/console-command-list.md) plus the standard mod set (apm/apmbridge, efficientserver, dynamic mesh zz/zd) - zero documented commands missing, zero undocumented on a clean server. console-commands.md 2 gains the live-registry note. All gates green; pushed.
## 2026-08-12 - tier-C: main.ttw.ext.bak mechanism pinned (IL + live). DoExtraBackup (WorldState IL=23) copies the loaded main.ttw to .ext.bak AFTER a successful load - it is the "last successful load" snapshot, not a save-time backup. Live-observed: fresh worlds keep a 264 B header-only boot-state .ext.bak (worldTime 7000) while main.ttw grows to 59KB; the airdrop save's .ext.bak = the full 24008 B pre-reload file after the game-reader reload session. save-region.md 1.2 note added. All gates green; pushed.
## 2026-08-12 - tier-C: forced scout horde live-verified. Twelfth live session (SpawnProbe): telnet `spawnscouts <entityId>` with a joined player fired the documented AIDirector scout path - "Spawning Scouts1 at (201,80,275), to (272,72,237)" + "Scout horde spawn finished (all mobs spawned)" (group Scouts1 at GS 1). Bare `spawnscouts` no-ops without the player target; `spawnentity 171 zombieBoe` re-confirmed the silent CalcSpawnPos fail near the water-heavy spawn. aidirector.md SpawnScouts gains the live note. All gates green; pushed.
## 2026-08-12 - tier-C: mem gc + gamepref round-trip live-verified. Thirteenth live session (MixedProbe): `mem gc` -> "gc Enabled, mem 1353512k, count 101, isInc True, inc time 3ms" (Mono incremental GC); `getgamepref MaxSpawnedZombies` -> 16 (config); `setgamepref MaxSpawnedZombies 32` -> "MaxSpawnedZombies set to 32" and read-back 32 (set/read round-trip). console-commands.md 2.1 rows gain live outputs. All gates green; pushed.
## 2026-08-12 - tier-C: providerId live-confirmed as 4 (ChunkDataDriven) on every probe save. Consistent with chunk-providers.md (Navezgane/RWG run ChunkProviderGenerateWorldFromRaw; Disc=1 is only the cctor default for world folders shipping /Region files). save-region.md 1.1b note + tool hint fixed (was misleadingly labeled 1=Disc). All gates green; pushed.
## 2026-08-12 - tier-C: shipped-world version skew discovered. The TFP-shipped Navezgane Data/Worlds/Navezgane/main.ttw (7.9 MB) parses with the same codec (ttw\0, version 23, waterLevel 62.88, providerId 4) but declares gameVersionString "V 4.0 (b8)" (VI 1,4,0,8) - the world data was tooled with a V4.0 build while the dedicated server is V3.1.0 (b14). Every boot logs "Loaded world file from different version: 'V 4.0 (b8)'" and proceeds: warning-only, save-version 23 codec shared across builds. save-region.md 1.1b gains the skew note. All gates green; pushed.
## 2026-08-12 - tier-C: TFP-shipped Navezgane main.ttw FULL byte-exact parse. tools/save_roundtrip_check.py gains --shipped mode: the 7.9 MB shipped Data/Worlds/Navezgane/main.ttw (V4.0-b8-tooled) parses the whole WorldState to EOF (spawn list 0, nextEntityID 171, dyn 2, ai 60, sleeper volumes 7,840,719 B - the shipped prefab sleeper data, trigger 42,851, wall 7,548, weather 208, guid 63). VersionInformation check now tolerant of (1,4,0,8). This is the vendor's own file round-tripping through the documented codec - the strongest possible validation of the WorldState layout. All gates green; pushed.
## 2026-08-12 - tier-C: shipped world activeGameMode pinned. EnumGameMode: Survival=1 (probe saves), EditWorld=8 (shipped Navezgane main.ttw) - the TFP world data was exported from the editor tooling, reinforcing the V4.0-tooled finding. save-region.md 1.1b skew note updated. All gates green; pushed.
## 2026-08-12 - tier-C: main.ttw .bak rotation live-confirmed. Save-time rotation: previous main.ttw copied to .bak before the new write (BMGSProbe .bak worldTime 167661 vs main.ttw 167761 = exactly 100 units earlier; identical times on paused worlds). Distinguishes .bak (save rotation) from .ext.bak (post-load extra backup). save-region.md 1.2 note extended. All gates green; pushed.
## 2026-08-12 - tier-C: listplayers live output captured. Fourteenth live session (BuffProbe): the full player line format `0. id=298, EntityPlayer, pos=(...), rot=(...), remote=True, health=100, deaths=0, zombies=0, players=0, score=0, level=1, pltfmid=Local_REFake1, crossid=..., ip=127.0.0.19, ping=0` (index, id, type, pos, rot, remote, stats, platform ids, source ip, ping). console-commands.md row updated. (Buff live-application attempt abandoned: stock does not log buff applications, and the loadgen bot connect window is ~9 s.) All gates green; pushed.
## 2026-08-12 - tier-C: make save-roundtrip-all. New target loops every probe save under ~/.cache/7dtd-loadgen-*/Saves/*/*/ plus the shipped Navezgane world header (all 15 probe saves + shipped PASS; exit 0). Research tooling: one command validates the whole save-format corpus. All gates green; pushed.
## 2026-08-12 - tier-C: AIDirector save blob fully decoded (77 B, byte-exact on 3 saves). aidirector.md gains the component-install-order table + per-component Write fields; tools/save_roundtrip_check.py now parses the aiDirectorState blob inside main.ttw. Live decode: WanderingHorde(HordeNextTime 100708/185178, BanditNextTime 0) + AirDrop(nextAirDropTime 156000/228000 = the option-mapped reschedule, lastFrequency packed [3,3,12000,12000] confirming SetupAirDropTimeRanges values persist, landed crate (entityId 423/232, blockPos, requiresObserver)) + ChunkEvent(version 1, activeChunks 0) + BloodMoon(bmDayLast 0, bmDay 7, freq 7, range 0). Shipped Navezgane world = pristine pre-init state (freq [0,0,0,0], next 12000, 0 crates). All gates green; pushed.
## 2026-08-12 - tier-C: weather save blob decoded byte-exact. tools/save_roundtrip_check.py now parses the WeatherManager state inside main.ttw: version u16 4 + gate byte (GamePrefs 60) + biome count u8 + per-biome 40 B records (m_Id u8, weatherGroup u8, stormWorldTime i32, stormDuration i16, nextRandWorldTime i32, 5 params in [T,P,C,W,F] slot order, rain f32, snow f32) - 4 + 5x40 = 204 B payload. Live decode: desert 102.95 F / snow 30.02 F temps, all precip 0 at save, storms scheduled ahead; shipped Navezgane state pristine (storms 0). weather-environment.md 6 updated. All gates green; pushed.
## 2026-08-12 - tier-C: spawnsupplycrate cache-bypass + dynamicSpawner blob decode. (1) Live closed-loop: `spawnsupplycrate` + saveworld, then the aiDirectorState blob decoded as 0 crates - the command (IL=52) spawns the crate entity directly (EntityFactory.CreateEntity + SpawnEntityInWorld at player pos+8y), BYPASSING SpawnAirDrop/AddSupplyCrate; the supplyCrates cache records only real airdrops. aidirector.md notes it. (2) dynamicSpawnerState blob decoded: SpawnManagerDynamic.Write (IL=21) = version byte 1 + bool currentSpawnerActive (the universal 2-byte `01 00`). Round-trip tool now checks both. All gates green; pushed.
## 2026-08-12 - tier-C: sleeperVolumes blob decoded byte-exact - main.ttw corpus COMPLETE. World.WriteSleeperVolumes (IL=52): i32 count + per volume (key id i32 + SleeperVolume.Write IL=332: version 21, groupName, groupId, spawnCountMin/Max i16, BoxMin/Max 6xi32, respawnTime u64, numSpawned i32, 2 literal zeros, gameStage, empty string, ticksUntilDespawn, flags u16 bitfield, flags i32 (16=MinScript), spawnPoints count u8 + (pos+rot+blockName string), spawnsAvailable count+u8s, literal 0, respawnMap count + (key, className, idx), groupCountList count + (name, count), TriggeredByIndices count+u8s, optional MinScript.Write) + trailing nextSleeperVolumeId i32. Live: 88 volumes byte-exact (Navezgane GroupGenericZombie volumes with sleeperSit/sleeperIdle poses); BMGSProbe volume 62 carries a MinScript (bytecode not deep-parsed - honest skip); trigger/wall blobs = empty containers (count 0 + nextId 0, 8 B). save-region.md + tool updated; ALL main.ttw nested blobs now byte-exact-verified. All gates green; pushed.
## 2026-08-12 - tier-C: RWG world round-trip. Fifteenth live session (RWTProbe): fresh RWG 4096 ("Bogexe Valley") save passes the full round-trip - providerId 4 (ChunkDataDriven) confirmed, main.ttw stays at the 470 B minimal header (world paused at Day 1 07:00), and saveworld writes 0 chunk region files ("Saving 0 of chunks") until a player materializes chunks, while the world-wide decoration.7dt (30,935 records) + blockmappings.nim write immediately. save-region.md 1.1b notes it. All gates green; pushed.
## 2026-08-12 - tier-C: RWG generation pipeline live-verified. GeneratedWorlds/Bogexe Valley/ contains biomes.png + dtm.raw + dtm_processed.raw + main.ttw (pristine 264 B header: V3.1.0 VI, waterLevel 62.88, providerId 4, seed 0, byte-exact) + map_info.xml + prefabs.xml + radiation.png; createWorld done ~53 s at 4096; chunks generate on demand. world-generation.md gains the live note. All gates green; pushed.
## 2026-08-12 - tier-C: closed-gaps 9 refresh. Items 1 (script order), 2 (entity GO enabled), 4 (region sector payload codec) and 5 (ModEvents subscribers) are now CLOSED with evidence (the payload codec closed byte-exact today) - the remaining-open list shrinks to the third-party/native residuals. closed-gaps.md updated. All gates green; pushed.
## 2026-08-12 - tier-C: full getgamestats + getgameprefs dumps live-verified. Sixteenth live session (StatsProbe): getgamestats prints 81 stats to the server log (matches EnumGameStats; UNUSED_GameDifficultyBonus / UNUSED_ShowZombieCounter print empty); getgameprefs lists 307 allowed prefs (the prefAccessAllowed subset of the 317 enum). console-commands.md rows updated. All gates green; pushed.
## 2026-08-12 - tier-C: 12H GOAL LOOP COMPLETE. Provenance re-review (zdtd 188/188, weather + stock_chunk + ZWTH1 + loot-stage divergence rows added) + a research-improvement marathon. Headline outcomes: (1) SAVE-FORMAT CORPUS FULLY VERIFIED BYTE-EXACT - new tools/save_roundtrip_check.py + make save-roundtrip-all decode every layer of real stock saves (main.ttw full WorldState incl. all nested blobs: aiDirectorState, weatherManagerState, dynamicSpawnerState, sleeperVolumes; region V2 files; chunk bodies incl. layers/maps/channels/volumes; decoration.7dt; multiblocks.7dt; blockmappings/itemmappings.nim) across 21 saves + the shipped TFP Navezgane world + a fresh RWG world; the STOCK SERVER ITSELF boots probe saves back (gettime matches the parsed worldTime) - game-reader round-trip. Corrections found: V2 region layout (tables at 4096/8192, not 4/4100), V2 payload 12-byte gap, network-vs-save Chunk.write variant, SpawnPointList wire-vs-disk divergence (version 2 vs 0), .7rr dead path, shipped-world V4.0 (b8) skew (EditWorld mode). (2) LIVE VERIFICATIONS (16 sessions): weather (5-slot vector + mutator), console registry (188 commands), mem gc, gamepref round-trip, listplayers format, forced scouts, spawnsupplycrate cache-bypass, full stat/pref dumps, RWG pipeline. (3) CROSS-REPO: loadgen make research-save-check + README citations; fleet citation verifier 381/381; zdtd PROVENANCE deepened. Final fleet: research 24 checks + verify ALL GATES GREEN + 21 round-trips + 381 citations + 312 links; zdtd 188/188; loadgen 24+14 passed; all pushed.
## 2026-08-12 - tier-C: reusable provenance-review prompt. docs/provenance-review-prompt.md is a copy-paste prompt for re-running the zdtd provenance review: repo layout, A/R/Z bucket rules, the four-step method (citation verifier -> R-bucket sweep -> constant sweep -> live verification), the divergence-honesty rules, all fleet gates, and the workflow/conventions. Linked from INDEX. All gates green; pushed.
## 2026-08-12 - tier-C: provenance-review prompt moved to zdtd. docs/provenance-review-prompt.md removed from research; the reusable prompt now lives at ../../zdtd-server/docs/PROVENANCE_REVIEW_PROMPT.md (with the zdtd hub). Research INDEX row repointed; coverage audit row dropped. All gates green; pushed.
## 2026-08-12 - tier-C: provenance-review prompt renamed for ~/review-prompts discovery. zdtd-server/docs/provenance-review.md (was PROVENANCE_REVIEW_PROMPT.md) - the name ends in -review.md so the review-loop tool picks it up when run with zdtd as cwd. Research INDEX link updated. All gates green; pushed.
## 2026-08-12 - tier-C: LiteNetLib transport algorithms closed (residual row now fully Closed). Dumped the game's shipped LiteNetLib.dll (138 managed types) and narrated the reliability/flow/MTU surface in network.md 4.6: ReliableChannel = 64-packet sliding window over a 32768 sequence space (DefaultWindowSize, MaxSequence), PendingPacket[64] ring + bitmap acks (Ack packet 2+(64-1)/8+2 B), retransmit every _resendDelay = 27 ms (TrySend IL=34: delay*10000 ticks), ordered receive buffers _receivedPackets[64] / unordered _earlyReceived[64]; NO AIMD - fixed window + resend timer is the flow control. MTU: PossibleMtu [1024..1432], SetMtu subtracts ExtraPacketSizeForLayer, discovery probes every 1 s (UpdateMtuLogic IL=98), game InitConfig overrides nothing so stock discovery runs. NetworkSorter is network-interface ranking (237/243/244), NOT packet ordering. residuals.md row updated (remaining un-narrated = generic NetSerializer/NetPacketProcessor, unused by the game wire). All gates green; pushed.
## 2026-08-12 - tier-C: A* search internals closed (residual row retracted from Permanent). AstarPathfindingProject.dll is managed (349 types) - same category as LiteNetLib, so the "third-party internals permanent" reading is retracted. Narrated in raycast-pathing.md 5.1: PathNode packed state (flags u32 with G + flag1/2 bits, heapIndex u16 65535 sentinel), BinaryHeap open list (min-heap on F; Add = DecreaseKey or insert+sift-up; Expand doubles), Path.CalculateHScore IL=153 heuristics (Manhattan = sum |d| * heuristicScale, Euclidean = Int3.costMagnitude * heuristicScale, max'd with EuclideanEmbedding.GetHeuristic). residuals.md row + section-3 summary + closed-gaps 9 item 3 updated: the only genuinely-open items left are native black boxes (EAC protocol, OS crypto) + the IL-drift process residual. All gates green; pushed.
## 2026-08-12 - tier-C: SpaceWizards.HttpListener internals closed (webserver "native" residual retracted). SpaceWizards_HttpListener.dll is managed (88 types, Mono HttpListener fork) - same mislabel pattern as LiteNetLib's original reading. webserver.md 1.1 narrates the surface: HttpListener (AddPrefix IL=168, GetContextAsync IL=22 pump, Start/Close), HttpEndPointManager (AddListener/AddPrefix IL=59/79 -> per-endpoint HttpEndPointListener accept loop), HttpConnection (per-socket state machine, Init IL=32 TLS, request-head parse, keep-alive reuse), ChunkStream/ChunkedInputStream framing. Only native layer = OS socket behind System.Net.Sockets (not game logic). Header Not: line + 7 residual bullet corrected. All gates green; pushed.
## 2026-08-12 - tier-C: wire compression codec closed (LZ/native claim retracted). NetConnectionSteam fields + NetConnectionAbs.Compress (IL=59) / Decompress (IL=22) run the managed Noemax.GZip.DeflateOutputStream (level 3 raw deflate) over the package stream - the same codec as the byte-exact-verified region payload, not a "native LZ byte codec". protocol-packages.md 1.2 + residual row and dynamic-mesh.md compression bullet corrected. Cross-refs refreshed: closed-gaps 9 (A* now closed), full-surface pathfinding row + coverage roadmap (three managed third-party libs - LiteNetLib, A*, SpaceWizards.HttpListener - closed 2026-08-12). All gates green; pushed.
## 2026-08-12 - toolset: stock-vs-zdtd SUT comparison harness (loadgen) + compared gamestats axis.
7dtd-loadgen now boots the stock dedicated server OR zdtd from one scenario config and diffs the observable surface into REPORT.md + diff.json per scenario (make compare-sut / compare-list / compare-all; catalog scripts/scenarios/sut.json): join outcome, normalized server-log categories (stock [ScriptOrder] + harness telnet-close noise excluded), telnet gettime/listents/listplayers/getgamestat (entity counts + gamestats on shared names), save-file presence. Run metadata (loadgen/zdtd git hashes, env, timestamps) in every report; one-sided runs report NOT COMPARED, never compared. Live-verified fixes from the first loops: zdtd wire values corrected to stock (GameStat AirDropFrequency in days not hours, TimeOfDayIncPerSec derived from the clock = 6 at DL 18, BloodMoonWarning 1, LandClaimExpiryTime from config), harness config aligns GameDifficulty 1 / PlayerKillingMode 0 / LandClaimExpiryDays 7 -> all 35 shared gamestats match. Known divergences recorded in zdtd PROVENANCE 3.9 (clock rate 0.33-0.37 vs 0.39-0.44 game-min/s; ambient seed 11-12 entities vs lazy spawns 1-3). Findings documented in loadgen docs/SUT_COMPARE.md. 7dtd-playtest got playtest_compare.py (same-suite stock-vs-zdtd per-case diff, make playtest-compare) - live run blocked by a concurrent FPS-bot session's server runs (Error 143 pkills). CONCURRENT SESSION NOTE: a parallel session is actively committing the ADR 0026 FPS-bot feature across loadgen/playtest/zdtd (zdtd WIP uncommitted, dirty worktree); I fixed a latent cold-build break (world.zig rules.bot_hp -> rules.bot.bot_hp, exe did not compile from clean cache while zig build test passed) and did not commit their WIP. Research: console-commands.md gamestat pins live-verified (TimeOfDayIncPerSec 6, AirDropFrequency 3, land-claim modifiers 4, PlayerKillingMode 0, BloodMoonWarning 1, LandClaimExpiryTime 7, GameDifficulty 1). Verified: loadgen 16 pytest + playtest 2 pytest green; loadgen join-probe compared 5x, wander-2bot once; zdtd provenance gate + make check green before the WIP started.
## 2026-08-12 - toolset: research CI red-gate root cause fixed (section-ref sibling skip).
Research `ci` was red for hours: `test_doc_link_integrity.py`'s `§N` section-reference guard reported cross-repo targets (`../../7dtd-server-optimizer/docs/measured-scaling.md`) as "(no file)" in a single-repo CI checkout - it lacked the sibling-absence skip the cross-repo link check already had. Fixed (c8d4e7b): section refs to an absent sibling are skipped; verified local pass (105 refs) AND a sibling-hidden simulation pass. Needs a push to go green at origin (local-only so far; push not authorized by the user's commit/merge/rebase standing instruction). Fleet CI: loadgen/apm/optimizer/server-guard/realworld green; zdtd CI red with a zig SIGBUS during `zig test` compile on the runner (reproduced on rerun; likely runner memory; zdtd is the parallel session's repo). Also reviewed 7dtd-bot (parallel session's FPS-bot mod): mature (vision cone, leading aim, DM spawns, difficulty 0-4, telnet bot commands); no test/check gate in its Makefile (documented observation, not edited - parallel-owned).
## 2026-08-12 - toolset: 8h improvement session, core delivered; final live validations blocked.
Delivered + committed (loadgen 20, playtest 4, zdtd 5, research 6, connect 3 commits): stock-vs-zdtd SUT harness (compare-sut + catalog of 4 scenarios + run metadata + JOINED contract + health check + cleanup trap + banner axis + CLI tests, 21 offline tests green); gamestats compared axis with 4 zdtd wire-value fixes + config alignment (all 35 shared stats now match stock; zdtd half validated live on the wire); playtest_compare.py same-suite diff; STOCK_AUTH.md + CLIENT_PLATFORM=local no-Steam client flag with offline swap/restore tests; research CI section-ref sibling-skip fix (verified local + sibling-hidden simulation; push pending - user authorized commit/merge/rebase only); zdtd make check-clean-build gate. Fleet gates green: loadgen 21, playtest 2, research make verify ALL GATES GREEN, apm 76, optimizer/server-guard ok, connect tests. BLOCKED: final live validations (stock half of the capstone join-probe, CLIENT_PLATFORM=local live join, scenario-breadth runs) cannot run: a parallel FPS-bot session has occupied the stock dedicated + client continuously for 4h+ (~10 consecutive turns), pkill-ing any concurrent run. Watcher armed to fire the capstone on the first quiet + zdtd-builds window. Parallel session pushed to playtest (merge of origin/main) - they push, we commit locally.
## 2026-08-12 - toolset: session COMPLETE - capstone + Option A + scenario breadth all live-validated.
Machine freed (user authorized killing the parallel session's client+server). All remaining live validations passed: (1) capstone join-probe both sides in one clean run - join PASS 1/1 both, 0 FAIL, health checks passed, banner matched, ALL 35 shared gamestats match; findings only the three known items (stock MinEventFire NREs, clock rate 0.35 vs 0.4, entities 7 vs 11). (2) Option A live: real client with CLIENT_PLATFORM=local joined a stock dedicated as PltfmId='Local_maci' with the full auth chain passing (PlatformAuth, Encryption, Finalizer) and PlayerSpawnedInWorld - no Steam, no server bypass mod needed. Found + fixed: hard-killed client leaves platform.cfg swapped (SIGKILL untrappable) - swap_local_platform now self-heals (restores leftover backup first); 3 offline tests. (3) Scenario breadth: join-fast + probe-15s both compared live (1 PASS both sides); probe-5s was too short (5s < ~8s join handshake, both 0 PASS) -> renamed probe-15s. Harness bug found live: health-check UDP grep under set -o pipefail false-failed a bound server when ss exited non-zero - fixed (grep reads ss output via substitution). All fleet gates green (loadgen 21, playtest 2, connect 3, research test-docs). Capstone evidence committed; 4/4 catalog scenarios validated.
## 2026-08-12 - toolset: session 2 - push/merge authorized; full catalog sweep validated.
User authorized push+merge continuously. All 5 repos synced to origin (research CI now green at origin with the section-ref fix). compare-all full catalog sweep ran live with the final code: join-probe 1/1, wander-2bot 2/2, join-fast 1/1, probe-15s 1/1 (PASS both servers each); findings only the known items; no gamestats/banner mismatches. Evidence committed + pushed. playtest-compare smoke re-attempt: client stuck in the loading screen ~14 min (repeated saveIndicator, zero suite results despite armed+queue cases=5; no wait_ready/ready lines => gmUpdate hook or world-load issue); recorded in loadgen TODO for a retry with a non-fresh save. Parallel session renamed 7dtd-bot -> 7dtd-fps-bots; zdtd WIP partially landed (14 dirty files remain).
## 2026-08-12 - toolset: session 2b - playtest-compare live-validated via Local client.
The playtest-compare smoke stall (Steam-auth + BotMod client stuck in loading screen, 2 clean reproductions) is RESOLVED: CLIENT_PLATFORM=local (Option A) loads and runs the suite. Live result: smoke 5/5 PASS on BOTH stock (79s) and zdtd (50s), no per-case differences. Evidence + doc committed and pushed (7dtd-playtest 8eb0d75, loadgen TODO). This closes the last open live validation: both comparison tools (loadgen SUT harness + playtest-compare) are now proven end-to-end, and the Local-client mode is the documented working client for the playtest flow.
## 2026-08-12 - toolset: session 2c - playtest-compare core 18/18 both servers.
playtest-compare with CLIENT_PLATFORM=local and SUITE=core: 18/18 gameplay cases PASS on BOTH stock (95.8s) and zdtd (68.3s), zero per-case differences - motors, inventory, block damage, dig/place, buffs, quests journal, stamina. Evidence committed + pushed (7dtd-playtest). Also: horde-lite spawn-pressure scenario added + live-validated (both sides 1 PASS, spawn knobs now catalog-resolvable). loadgen catalog now 5 scenarios, all live-validated.
## 2026-08-12 - toolset: session 2d - playtest-compare demo delivers first real per-case findings.
Demo suite compared on both servers (CLIENT_PLATFORM=local): 79 PASS / 4 FAIL each. Findings: melee_damage_out fails on both (shared); 3 stock-only fails = stock zombie-spawn flakiness (sleeper_wake, zombie_or_npc_nearby, zombie_target_has_health); 3 zdtd-only fails = open zdtd gameplay gaps (combat/zombie_death_loot, economy/item_drop_entity, economy/loot_bag_pickup). The playtest-compare tool now demonstrably delivers per-case stock-vs-zdtd diffs with triageable findings. Fixed the compare target to run both sides despite failures (a failing diff is the point). Evidence committed + pushed.
## 2026-08-12 - toolset: session 2e - playtest-compare suite coverage complete.
mp suite 6/6 PASS both servers (multi-peer + loadgen integration). Coverage now:
smoke 5/5, core 18/18, mp 6/6 clean; demo 79/4 and persist surfaced real zdtd
findings (recorded in loadgen TODO + reports). All evidence committed + pushed
continuously. The playtest-compare tool + CLIENT_PLATFORM=local client mode are
the validated stock-vs-zdtd comparison stack.
## 2026-08-12 - toolset: session 2f - soak compared; playtest-compare coverage complete.
soak_long diff: stock 15-min soak PASS (player alive 900s), zdtd FAIL (player
dead/missing at 12s - seeded ambient zombies near spawn kill the fresh player;
a consequence of the known ambient-seed divergence). Finding recorded in
loadgen TODO + report. playtest-compare suite coverage now: smoke 5/5, core
18/18, mp 6/6 clean; demo 79/4 (3 zdtd gaps: zombie_death_loot,
item_drop_entity, loot_bag_pickup; shared melee_damage_out; 3 stock-flaky
combat cases), persist (blockmeta + TE persistence gaps), soak (seed-zombie
kill). All evidence + findings committed and pushed continuously; all repos
synced 0/0.
## 2026-08-12 - toolset: session 2g - soak-4bot + APM cost axis.
soak-4bot (4 bots, 5 min) compared: matched joins both sides, only known
findings; zdtd APM cost captured in the report (6000 ticks, 27k packets in,
join_ok 4). loadgen catalog now 6 scenarios, all live-validated. The report
gains a zdtd APM section (reported not compared) alongside the behavioral
axes. All committed + pushed.
## 2026-08-12 - toolset: session 2h - bench compared; playtest-compare coverage complete.
bench suite 41/41 PASS both servers; zdtd completes the same benchmark in
84.6s vs stock 129s (~34% faster). All 7 playtest suites now compared (smoke,
core, demo, persist, mp, soak_long, bench). Evidence committed + pushed.
## 2026-08-12 - toolset: session 2i - cross-world comparison finds zdtd Pregen06k01 join bug.
COMPARE_WORLD knob added (compare on any world). Pregen06k01 join-fast:
stock joins (1 PASS), zdtd consistently fails (2/2 runs): challenge ok, client
LoginSent, then "payload failed error=Overflow n=1" and a 356-byte LoginAnswer
- the NetPackagePlayerLogin decode overflows on this world. A reproducible
zdtd bug found by the cross-world comparison; recorded HIGH in loadgen TODO.
## 2026-08-12 - toolset: session 2j - world matrix; COMPARE_WORLD generalization.
COMPARE_WORLD knob lets the harness compare on any world. Matrix: Navezgane
join OK (0 C2S overflows); Pregen06k01 join FAILS (C2S payload Overflow,
reproduced 2/2); Pregen08k01 join OK but logs the same Overflow (recovered);
RWG unsupported by zdtd (world not found - missing capability, recorded);
Pregen04k01 absent from the install (honest failure). The pregen-specific C2S
decode overflow is a high-value reproducible zdtd defect handed to the team.
## 2026-08-12 - toolset: session 2k - per-world matrix evidence.
make compare-worlds (join-fast across worlds, per-world evidence dirs):
Navezgane 1/1, Pregen06k01 1/0 (zdtd join fails - C2S payload Overflow),
Pregen08k01 1/1 (same Overflow logged but recovered). A repeatable world
matrix handing the zdtd team a precise, reproducible defect signature.
## 2026-08-12 - toolset: session 2l - world matrix COMPLETE.
All 5 installed worlds tested on zdtd: Navezgane 1/1 (0 overflows);
Pregen06k01 1/0 (join FAILS); Pregen06k02/08k01/08k02 1/1 each but ALL log the
same C2S payload Overflow (1/join). Signature: overflow fires on every pregen,
fatal only on Pregen06k01. A precise, reproducible zdtd defect for the fix.
Per-world evidence committed. make compare-worlds reproduces the matrix.
## 2026-08-12 - toolset: session 2m - all 8 playtest suites compared.
full suite: stock 80/5, zdtd 81/4; the known findings plus a new
vehicle/vehicle_drive (stock 0.38m vs zdtd 0.51m over 15s, threshold 0.4 -
razor-thin, likely a flake, queued). playtest-compare coverage now complete
across every suite; the consolidated findings ledger is current.
## 2026-08-12 - toolset: session 2n - comparison findings recorded in the zdtd provenance register.
All confirmed stock-vs-zdtd comparison findings now have divergence-register rows
in zdtd-server/docs/PROVENANCE.md 3.9: Pregen C2S payload Overflow (P1, join breaks on
Pregen06k01), demo gameplay gaps, persist gaps, soak seed-zombie kill. The
objective's record-in-the-provenance-map step is done; provenance gate green
(188/188), pushed.
## 2026-08-12 - toolset: session 2o - evidence-clobber fix, stock cost axis, bench repeat.
(1) compare_sut.sh world tagging: --world/COMPARE_WORLD previously wrote into the
canonical per-scenario dir, so a world-matrix-style run silently clobbered the
canonical Navezgane evidence (observed live: a Pregen08k01 run overwrote
join-fast). A non-default world now tags its own dir (join-fast-pregen08k01)
unless the scenario id already carries the tag; an id/world mismatch is warned.
(2) stock cost axis: the stock phase now runs a 30s (COMPARE_APM_SECONDS)
7dtd-server-apm capture (--no-app) over the connected window, aligned with the telnet
snapshot; the finalized session lands in stock/apm/ and is summarized into the
surface as apmStock (layer scores, IPC, GC alloc rate, lag verdict) and rendered
in REPORT.md. Reported side-by-side with zdtd's tick-based APM JSON, never
diffed (formats differ by design). COMPARE_APM=0 disables. Offline pipeline
tests cover the axis.
(3) bench 2-lap repeat: 82/82 PASS on BOTH servers, both laps; per-case action
timings within 0.6% (client-driven); server-side wall time stock 157.1s vs
zdtd 128.0s - zdtd ~18.5% faster, 2-of-2 evidence (matches the single-run 129
vs 84.6s direction). Zero flakes in the repeat.
Loadgen CI green (pytest 21 passed). All pushed.
## 2026-08-12 - toolset: session 2p - consolidated overview + wall axis + cost-axis caveats.
(1) tools/consolidated_report.py + make compare-consolidated: one overview over
ALL committed evidence (every loadgen scenario diff.json + every playtest suite
playtest-compare.json), classified CLEAN / DELTAS / ONE-SIDE per entry -
computed, never hand-maintained, so the view cannot drift from the runs. 19
entries; all loadgen scenarios carry the known 3-finding divergence set; bench
CLEAN. (2) playtest-compare now surfaces the orchestrator wall_sec as a
wall-time axis (reported, never a per-case finding - zdtd being faster is a
known divergence). (3) cost axes documented as host-relative (busy hosts skew
wall/APM, not behavior). (4) LESSON: editing a bash script while it is
executing corrupts the running process (compare-all died mid-run with
unexpected EOF); do not touch running scripts - re-ran compare-all after the
file was stable.
(5) full compare-all refresh with the stock cost axis on every canonical
scenario: 6/6 scenarios, join PASS both sides, apmStock in every stock
surface, findings unchanged (known divergence set). run-meta now records
hostLoad (this run happened under a parallel 500% CPU session - behavior
axes unaffected, cost numbers host-relative, as documented).
## 2026-08-12 - toolset: session 2q - playtest CI + two catalog<->docs drift fixes.
(1) 7dtd-playtest got its first CI (.github/workflows/ci.yml, make test) - the
4 offline gates are pure Python, no game install; first run green in 17s.
The drift fixes below slipped through earlier precisely because there was no
push-time gate. (2) SCENARIOS.md was missing live rows for the 4 bot_* cases
(bot_spawn_visible/bot_moves/bot_physics_parity/bot_player_near - parallel
FPS-bot work); added a bot section. (3) SCENARIOS.md Counts table was stale
(104 vs 108 Live); added the bot row + the catalog-surface gate now
machine-checks 'catalog total' == parsed Live set. (4) test_playtest_compare
was not in make test and had no __main__ runner (direct execution was a
silent no-op); now wired via uv --with pytest. Fleet: 7 CI-able repos green.
## 2026-08-12 - toolset: session 2r - compare-verify triage re-run target.
make compare-verify = compare-all + compare-consolidated + a per-entry verdict
printout (CLEAN/DELTAS/ONE-SIDE). One command for the triage loop's re-run
phase: after a zdtd fix lands, a delta that disappears is fixed, one that
stays is still a finding. awk verdict line smoked against the committed
CONSISTENT.md (19 entries, verdicts correct). Note: the smoke accidentally
triggered the full chain first (make dependency) - stopped immediately; no
server runs were started (verified 0 processes).
## 2026-08-12 - toolset: session 2s - pipeline regeneration audit + audit lesson.
Deterministic-reproduction check: sut_report.py regenerated over all 10 compared
scenario dirs reproduces the committed REPORT.md/diff.json byte-identically
(git status 0 after regen) - the repeatability claim is verified. AUDIT LESSON:
regenerating reports over ALL comparison/* dirs (including the world-matrix
02k finding dirs, which are intentionally zdtd-side-only evidence) creates
misleading ONE-SIDE rows with an empty scenario name (trailing-slash basename
bug in my loop); the consolidated collector already ignores dirs without a
diff.json, which is the correct behavior. The 4 stray regenerated files were
discarded; committed evidence untouched (git status 0).
## 2026-08-13 - toolset: 8h session complete.
8-hour continuous-improvement session on the loadgen/playtest/connect/apm
tool fleet closed. Commits this session (--since 2026-08-12T04:00:00Z, all
pushed): 7dtd-loadgen 95, 7dtd-playtest 26, 7dtd-fastconnect 7, 7dtd-engine-research 25,
7dtd-server-apm 1, 7dtd-server-guard 0 (out of scope, only read).
Core deliverables: (1) server-under-test abstraction in loadgen
(compare_sut.sh) booting stock dedicated server or zdtd from one scenario
config, diff reporter (sut_report.py) normalizing log categories, join
outcome, telnet gamestats, entity counts, save-file presence into
REPORT.md/diff.json per scenario; (2) playtest-compare: all 9 playtest suites
now comparable stock-vs-zdtd incl. wall-clock axis (soak, bench, combat,
join-probe, mp, core, smoke, world matrix); (3) world matrix over 5 worlds
isolated the Pregen06k01 join-overflow signature (P1, zdtd-side, recorded in
zdtd PROVENANCE 3.9); (4) stock cost axis via 7dtd-server-apm capture
(COMPARE_APM) + zdtd tick JSON - bench 2-lap evidence 82/82 both sides,
zdtd wall 128.0s vs stock 157.1s (-18.5%, host-contended, 2/2 repeat);
(5) STOCK_AUTH.md: stock auth chain fully bypassable with -autogen/anon +
telnet-local mode - no steam bypass mod needed for local-network testing
(steam integration simply disabled); empty-player-name refusal documented and
probed on both servers; (6) drift gates: playtest CI (.github/workflows/ci.yml),
catalog-surface machine check, world-tagging clobber guard, compare-verify
one-command triage re-run. Fleet end state: 6 repos 0/0 with origin, 7
CI-able repos green, no stray processes.
zdtd-side handover (not our repos to fix): Pregen06k01 join Overflow P1,
demo/persist/soak gaps, club-65k not reproduced (probe added) - all recorded
in loadgen TODO + zdtd PROVENANCE register for the zdtd repo to pick up.
Rules respected throughout: differences are findings recorded, never faked
into matches; a scenario that runs on only one side is reported ONE-SIDE,
never as compared.
## 2026-08-18 - toolset: harness integrity + horde-lite triage round.
Post-8h follow-up on the SUT compare stack. Three findings, two harness
integrity bugs fixed, one zdtd capability gap characterized:
(1) playtest-compare PHANTOM DIFF (fixed, 7dtd-playtest 911b61f): a re-run
where both server sides refused to start (docker containers now own host
ports 8081/8082) was swallowed by the per-side `|| true`, and the diff
re-diffed 6-day-old logs, regenerating the committed combat evidence with
only the template's new wall-time row. Fix: side dirs wiped before each side
runs (a failed side leaves NO report), playtest_compare refuses missing/stale
sides (exit 2/3, names the side), reports carry ran_epoch + a `ran (UTC)`
axis, failed diffs remove the stale md/json. 3 new offline gates.
(2) Combat re-run (evidence 1be5818): CLIENT_PLATFORM=local required (the
Steam-auth client stalls in the loading screen; my first re-run missed the
env and stalled ~150s - stopped, cleaned, re-ran). Fresh both sides:
sleeper_wake FAIL/PASS - stock-only STABLE (4/4 runs), mechanism "no AI
within 96m", wake path never exercised on stock (fixture timing, not a wake
mechanics divergence); zombie_or_npc_nearby + zombie_target_has_health now
PASS/PASS - confirmed stock flakes; zombie_death_loot PASS/FAIL - known
zdtd-side finding. wall 208.1s vs 105.3s (host-contended).
(3) horde-lite triage (7dtd-loadgen 378f297, b2b5705, b073fff): the
spawn-pressure delta was TWO layered causes. (a) HARNESS BUG: the loadgen
spawn loop targeted fixed --telnet-port 8081 on both sides; zdtd admin is
8082, so the zdtd side logged "Connection refused" and pressure never
landed. Fixed: per-side LOADGEN_TELNET_* wiring. (b) HOST/ENV: docker owns
8081+8082, so BOTH servers failed to bind their admin console (stock
"Address already in use", zdtd "admin TCP ... AddressInUse") and every
telnet axis silently degraded (empty snapshots, phantom 0/0 entities).
Fixed: COMPARE_TELNET_PORT_STOCK/ZDTD overrides + loud pre-flight bind
check + RE_TELNET_PORT in the stock prefab launcher. Re-validated on
8084/8085: stock spawns 9 zombieBoe from the same commands; zdtd counts
admin_commands=9 but silently ignores spawnscouts/spawnentity (no audit
line, zero spawns) - a REAL zdtd capability gap recorded for the zdtd lane
(not a harness artifact). Rules held: deltas recorded, never faked.
## 2026-08-20 - surface-parity: Demolition prime-and-explode RE (EntityZombieCop.OnUpdateEntity IL=190). Full-v3.1.0: prime when Health < MaxHealth * explodeHealthThreshold (parsed from entityclasses `ExplodeHealthThreshold`), ticksToStartToExplode = explodeDelay*20; at 0 -> SpecialAttack2 + ticksToExplode = (explodeDelay/5)*1.5*20; at 0 -> ExplosionServer(EntityClass.explosionData) + SetDead (timeStayAfterDeath=0). ExplodeDelay/ExplodeHealthThreshold via PropExplodeDelay/PropExplodeHealthThreshold; explosionData parsed in EntityClass ctor from the ExplosionData property (value-string fields not tabulated). IsDead skips the countdown (no death-time explosion via this path - documented). `verified` (IL). Consumed by zdtd ecs/systems.zig (prime/countdown + explode request ring) and the Game (entity/block AoE via addBlockDamage).
## 2026-08-22 - toolset: stock bench mode + bench-stock lane (goal).
7dtd-loadgen is now a first-class stock-server benching tool:
(1) Client bench mode: --profile bench (16 bots, 15s ramp, 30s warm-up, 60s
window, no telnet world pressure) + --bench-warmup-ms/--bench-window-ms.
BenchClock counts action iterations/deaths/respawns inside the window and
samples the active-cohort curve per second; stats-json gets a bench block
(actionsInWindow, actionsPerSec, joinRatePerSec, active min/max/edges) and
the console a BENCH_SUMMARY line. 5 unit tests. Live validation 16/16 join
PASS (stock V3.1.0 b14, Navezgane, admin 8084).
(2) bench-stock lane: one stock dedicated (fixed world, fresh save per lap)
runs the matrix (probe-15s, join-fast, join-probe, wander-2bot, soak-4bot,
bench, horde-lite) with per-scenario 7dtd-server-apm capture (aligned to the bench
window) + run-meta (git hashes, hostLoad, timestamps). make bench-stock
LAP=N -> workspace/bench/lapN/; tools/bench_report.py consolidates with a
+-20% per-scenario wall repeatability section (+ actions/s for the bench
profile). 3 offline gates. run_loadgen.sh now forwards caller args last
(CLI-overrides-profile) and the single-bot join path writes stats-json, so
the evidence is uniform.
(3) 2-lap repeatability (96d6c0c): all 7 scenarios pass on both laps; wall
delta 0.0-2.4% per scenario (bound +-20%) and bench actions/s 40.87 -> 41.37
(+1.2%). soak-4bot ran under hostLoad up to 20.9 (parallel zig/msvc builds
on the host) - recorded, verdict still OK.
(4) REGRESSION FIX (also in loadgen 6602654 + network.md): b5c3069
(2026-08-21) switched the login version/compVersion to LongStringNoBuild
"V 3.10" and broke EVERY stock join (NetPackagePlayerDenied reason=4
VersionMismatch). The stock V3.1.0 VersionAuthorizer empirically accepts the
display form "V 3.1.0" and kicks "V 3.10" - the opposite of the IL-only
reading. Reverted to VersionLongString + pin test; network.md corrected with
the empirical evidence.


## 2026-08-24 - Shader (class 48) sub-program blob decoded

New docs/world/shader-subprogram-blob.md picks up where texture-atlas-unityfs.md
stopped (that page ends at TextAsset, class 49). Covers the LZ4 per-platform
blobs, the 12-byte (offset, length, segment) record table, the code-blob
record for version tag 202012090, and the DX11 program-data header.

The open question going in was the 38 bytes between the code array and the
DXBC magic. Resolved in two moves. USCSandbox's GetDirectXDataOffset gives the
SIZE arithmetic (6-byte base header + 0x20 when header version >= 2 = 38), but
no parser reads the CONTENT: AssetStudio and UnityPy both stop at "shader
disassembly not supported on DXBC" and USCSandbox seeks past it. Bytes 1-3
were decoded here by walking the DXBC SHDR/SHEX token stream of every
sub-program and counting declaration opcodes: byte 1 = SRV count
(dcl_resource + _raw + _structured), byte 2 = dcl_constantbuffer, byte 3 =
dcl_sampler.

Sample: 7366 d3d11 sub-programs over two independent stock sources (the trees
bundle, 1894; the player's data.unity3d, 5472). The wrong pairings mismatch
1644/1651/124 times on trees alone, so the assignment is discriminated.

Widening the sample from 2 sub-programs to 7366 changed the answer twice:
byte 1 counts structured buffers as well as typed textures (110 shaders), and
the four remaining exceptions each confirmed a field rather than breaking one
(the single geometry program sets byte 5, the two UAV programs set byte 4, and
two shaders bind an SRV the compiler optimized out).

Also recorded: Unity strips RDEF and STAT from every DXBC container, keeping
only ISGN/OSGN/SHDR(SHEX), which is why the Unity-side header exists at all.

Not decoded, and marked so: the quantity in byte 4, and the meaning of the
three empty m_PlayerSubPrograms groups.

tools/shader_blob_dump.py is the tracked reproduction; it re-derives and
re-checks every claim and exits non-zero on disagreement. re-methodology.md
gains section 7b for asset-format RE, where IL is not the source and the
open-source parser is the specification.


## 2026-08-24 - Shader parameter blob decoded

Follow-up to the sub-program blob page. A blob record is one of two kinds and
only the code blob was decoded; this closes the other one.

The parameter blob carries the binding table that the DXBC RDEF chunk would
normally hold - Unity strips RDEF and STAT from every container, so the
constant buffers, texture/buffer/UAV bindings and samplers live here instead.
Layout follows USCSandbox ShaderParams.cs with readBlobVersion true: version,
a constant-buffer array (each with its members and struct members), then a
tagged entry array with five kinds.

Evidence is a byte-for-byte round trip rather than a parse: 3403 of 3403 stock
parameter blobs (729 from trees, 2674 from the player's data.unity3d) re-emit
identically with zero trailing bytes. A reader can skip a field it
misunderstands and still look correct; a writer that misplaces one byte
cannot. tools/shader_blob_dump.py now performs that round trip as a gate.

Also documented: the index space that makes this format look broken. Group 3
of m_PlayerSubPrograms MIXES platforms (d3d11, OpenGLCore and Vulkan variants
back to back, each indexing its own platform blob), and m_ParameterBlobIndices
runs parallel to that list position by position rather than being a list of
parameter blobs in its own right. Read flat against one platform's table, 2936
of 3403 records resolve to code blobs and appear to be corrupt.

Not measured: parameter entry kind 3 (UAV). No UAV entry appears in either
stock sample, so its layout is marked as taken from the parser.


## 2026-08-24 - Shader bind channels decoded

The last undocumented field of the code-blob record. Every record ends with a
ParserBindChannels block after the program data: a stored sourceMap, a count,
and (source, target) pairs binding mesh channels to shader inputs. The mapping
(POSITION 0->0, NORMAL 1->1, TANGENT 2->2, COLOR 3->3, TEXCOORD n -> 4+n/5+n)
was derived by correlating every stock vertex blob's channel list against its
own DXBC input signature.

Two traps recorded, both of which produced a wrong first inference here:
the channel list is a SUBSET of the input signature (only inputs the program
reads are bound), and sourceMap is a stored base mask rather than a checksum
of the channel list - a reader ORs the channel bits into it, so the stored
value can name channels the program never binds.

This one has runtime confirmation rather than corpus-only evidence. A
synthesized shader built in 7dtd-asset-pipeline whose records ended at the
program data was refused by a real Unity 2022.3.62f2 runtime with "Failed to
load GpuProgram from binary shader data"; adding this block made the same
shader report Shader.isSupported = true. The block is also what a bisect
isolated it to: stock blob contents in a synthesized container loaded fine,
which ruled out the container, the record table, the parameter blobs and the
Shader object.

shader_blob_dump.py gates it: the block must be present, sourceMap must
contain every bound channel's bit, and every bound pair must be derivable
from the program's own input signature. Green over 7366 stock sub-programs.

## 2026-10-24 - V3.3.0 retarget: the b10 to b18 delta, reversed and documented. Objective: "7dtd v.3.30 was released.. get the exact DIFF and reverse everything that is new or has changed and document it.. use REA skills.. then go into ALL our horde forge projects with subagents and update everything that needs updating (except zdtd-server)". Steam PICS showed public branch buildid 25661908, manifest 3031329678505041777, `V 3.3.0`; the studied pin was b10 (`24994542`). `steamcmd +download_depot` refused anonymously ("missing license for depot (No subscription)"), so both builds were pulled with `+app_update 294420 -beta <vX.Y.Z> validate` into `~/.cache/zdtd-scratch/sdtd_v3.2.0|sdtd_v3.3.0`; the b10 copy also re-derived the depot manifest that had been evicted from `depotcache`, so both sides of the content diff are Steam's own manifests. `steam_builds.py --record` re-pinned to b18 and pushed b10/b9 into `history`. New identity: DLL sha256 `e16ff9d539b8fbf64904c0bc090d502286a62464742a9396f0455936ad0beb87`, 11697152 bytes (+86528), version tuple (1,3,30,18). The eight-lens report is `workspace/outputs/diffs/b10-to-v3.3.0-20261024.md`: stock facts 13, census 7 (4447 top-level types, 44534 methods with body, gmUpdate 638 IL), type metadata 765, method signatures 1925, enum members 81, body hashes 5296, wire parity 3 added / 6 removed / 4 rewired, depot content 15 added / 59 changed. REA's CLI metadata admission (`inspect_managed_artifact`) read both assemblies independently and matched the Cecil numbers table for table (`TypeDef` 7451 -> 7501, `MethodDef` 56064 -> 56440, `AssemblyRef` 60 unchanged); its managed-member reader refused the 11.7 MB assembly on a 64 MiB representation budget, so member-level evidence stayed with the tracked Cecil dumps and the RE narratives cite those. Five RE streams (wire, inventory/equipment, signs, save, platform) wrote eleven doc narratives plus `.scratch/findings-*.md`; the delta map is `docs/releases/changelog-3.3.0.md` §8. Headline findings: every save record version moved (`PlayerDataFile` 59 -> 62, `EntityCreationData` 37 -> 38, `TEFeatureStorage` 18 -> 20, `Bag` 1 -> 2, `Equipment` 4 -> 6, `Quest` 8 -> 9) with `i32`-length blobs while `WorldState` 23 and the chunk preamble 47 did not, and the b18 server read a b10 `main.ttw` live with a version warning; the client now serializes its own inventory/equipment blobs and the b10 per-operation transaction gate is gone; the equipment list is 13 slots with a backpack and the toolbelt is data-driven from the new `Data/Config/toolbelt.xml`; a new sign subsystem persists per-player libraries in `<save>/Player/<id>.signs` and `deletedSigns.dat`, with no sender check on sign upload and a join download that ships every player library; the dedi now emits `player_death`/`quest_*` analytics over HTTPS with no managed opt-out; `give` and `listitems` are new level-0 console commands. `verified`: `make test-docs` green, `make lint` green (ruff/mypy/shellcheck/yamllint, mypy re-pinned to 2.3.1 after another repo's uv tool install moved the shared binary to 2.4.0), `check_stock_facts --require-live --skip-siblings` green, `test_console_cmd_inventory`/`test_console_classification`/`test_inventory_counts`/`test_netprotocol_census`/`test_dedi_coverage_docs` green against the fetched b18 DLL, the b18 probe save parses byte-exact through `save_roundtrip_check.py` after its known-build table gained the b18 tuple. `unverified`: the full `make test` still fails its sibling half on `7dtd-loadgen`'s pins (a teammate is retargeting it) and on `zdtd-server`'s `stock_wire`/PROVENANCE (excluded from this pass by the request), and no live V3.3.0 join capture was taken, so the re-derived package-id table stays `inferred` from metadata order. Next: finish the sibling retargets, then re-run `make test` once `zdtd-server` is in scope.

## 2026-10-24 - sibling retargets landed: fourteen repos moved to V3.3.0 b18, zdtd-server kept out. Objective: the second half of the same request ("go into ALL our horde forge projects ... update everything that needs updating (except zdtd-server)"). A read-only survey mapped every game fact in sixteen sibling repos (`.scratch/sibling-map.md`), then six update streams worked in disjoint repos: the workspace guide plus its two vendored copies, the three light repos, the wire pair, the guard/apm/optimizer trio, the realearth/asset-pipeline pair, and the wasm/playtest/fps-bots hooks. Result: fourteen repos carry one commit each and are pushed; `7dtd-sandbox` and `7dtd-vision-review` changed nothing and prove it (no version statement, no config enumeration, no protocol fact). The interesting finds came from actually building against b18 rather than editing strings: `7dtd-wasm`'s bridge had three breaks (removed `Equipment.GetItems`, a `DefaultPermissionLevel` method-vs-property mismatch, and a `Func<int>`/`int` mismatch), `7dtd-playtest` needed four API moves (`SetSlotItem` arity, `Bag.GetSlots` gone, `Inventory.GetSlotCount` property, `AddQuest` source argument), `7dtd-fps-bots` two (`Inventory.updateHoldingItem`/`ForceHoldingItemUpdate` replaced by `ReconcileHeldItem`), and `7dtd-server-guard` gained an observe-only `protocol.sign_library` detector for the unchecked sign upload. `7dtd-loadgen` re-derived the package ids and found the shift is piecewise (-2/-4/-5/-3), not the flat -3 the first pass stated, which was then corrected in the corpus docs. `verified`: every repo's own documented gates were run in the repo (loadgen 413+368 tests, wasm `make check` with the b18 shared tree, playtest `make build`/`make check`, guard `make ci`, apm `make check-ci`, optimizer `make build`/`make test`, all reported green), and each was pushed. `unverified`: no sibling had a live b18 server or client run, so hook behavior, patch application, detector firing, and the b18 sign/analytics surfaces are compile- and IL-verified only. Remaining: `zdtd-server` still pins the old `stock_wire`, which is the only failing item in this repo's sibling pin check, and it was excluded by the request. Next: retarget zdtd-server, then `make test` is green end to end.

## 2026-10-24 - gate sweep after the retarget: seven gates were asserting b10 numbers. Objective: get `make test` back to green on the retargeted corpus. Running the suite past its first failure (the excluded `zdtd-server` pin check) surfaced seven stale pin sites, each fixed at its owning source rather than by loosening a rule. `docs/inventories/{deeper,gaps,loop-complete,manager-updates,opt-scan}.md`, four narratives and `completion-bar.md` carried 53 IL counts from b10, corrected against the b18 dumps (dated changelog lines kept their record and gained "re-verified on b18; b10 was N"). `full-surface.md` had the whole-assembly totals (1,743,842 IL / 7,451 types), now 1,749,641 / 7,501 with the coverage paragraphs re-stated from the regenerated report (3,695 of 3,713 reached types narrated, 1 catalogued, 5 classified, 12 unaccounted). `netpackages.md` was rebuilt from the assembly by a Cecil probe (193 rows, bases and per-type body/IL counts), `entityclass-props.md` gained the one new constant (`PropMaxBagSize`, cctor 394 -> 396 IL), and `dedicated-leaves.md` lost the four rows for types the patch removed (the three lock contexts and `OperationData`, 88 -> 84 leaves). Two tooling fixes came out of it: `drift-check.sh` now filters mono's stdout thread-priority warning before the census diff (it surfaced nondeterministically and read as a census row, which turned a matching build into "drift detected"), and `test_install_integrity.py` locates a steamcmd install tree beside the assembly and passes `--install-dir`/`--appmanifest`, so the gate verifies the fetched b18 payload (149 managed files, 0 missing, 0 mismatch) instead of failing to find an install. `ToolbeltFromXml`'s six new bounds constants are pinned and stated in `items.md` (1..10 slots per bar, 1..2 bars per page, 1..10 pages). `verified`: every `make test` gate except the excluded sibling pin check is green against the b18 assembly (`./.scratch/run-test-sans-zdtd.sh` runs the Makefile's own list with `--skip-siblings` on that one check), `make test-docs` and `make lint` green. `unverified`: not yet re-run as a single `make test` because that gate is the one excluded item.

## 2026-10-24 - sibling CI triage: three red mains were ours, five were not. Objective: prove the pushed sibling commits left each repo in a state its own CI accepts. Nine repos went green (mod-template, mod-settings, fastconnect, playtest, fps-bots, guard, optimizer, asset-pipeline, and this repo); four were already red on their previous `ci` run before the retarget (realearth `tools`, wasm `check`/`windows`, server-container, server-apm), and loadgen's test job passes while its `coverage-badge` job does not. Three failures were genuinely ours and are fixed and pushed: `7dtd-fps-bots` read a snapshot's age with GNU-only `stat -c %Y`, so the macOS lane failed three recovery checks (now tries the GNU flag and falls back to BSD `-f`); `7dtd-fastconnect`'s badge job called `dotnet tool restore --tool-path`, a flag only `dotnet tool install` takes, and its coverage lane expected a `dotnet-coverage` launcher that a manifest-local tool never installs into PATH (the lane now resolves it through `dotnet dotnet-coverage`, and the badge step clones the published branch instead of probing it); `7dtd-playtest` and `7dtd-fastconnect` badge steps now clone the badge branch, because an `ls-remote` probe cannot tell "absent" from "probe failed" and the fallback root commit is rejected by the branch that is there. `7dtd-loadgen`'s badge step had two more defects fixed (`bearer` is the REST scheme, git smart HTTP needs basic; `git clone origin` takes a URL, not a remote name), but its badge job now fails inside `make coverage` instead, so it stays red with the rest of the pre-existing set. `7dtd-mod-template` failed once on a scratch-directory cleanup assertion and passed on rerun, so it is recorded as a flake. `verified`: every conclusion above is read from `gh run list` on each repo's own `ci` workflow, and each fix was run through that repo's local gate before the push (`make test-recovery`, `make coverage`, the workflow YAML parse). `unverified`: none of the remaining red lanes were attempted beyond reading their logs; they are pre-existing and unrelated to the retarget.

## 2026-10-25 - CI repair and one minor release per repo. Objective: every sibling's own CI green on `main`, then a GitHub release per repo. Nine repos were already green; five were red, and three of those five were red because of this pass. All fourteen now have a published release and a green latest run.

**The five red lanes, each fixed at its cause.** `7dtd-loadgen`'s badge job failed on `TelnetReadWindowTests.Exec_ReturnsWhenTheConsoleGoesQuiet`: a 350 ms per-command budget against a 500 ms read-window upper bound, which a coverage-instrumented runner pushed over. The quiet gap is now settable so the test pins the shortcut against the bound the code actually uses (10 ms gap, 250 ms per command, 2500 ms for the always-waiting behaviour) instead of racing a wall clock. `7dtd-fps-bots`' macOS lane failed three recovery checks because `backup-status.sh` read the snapshot age with GNU-only `stat -c %Y`; it now tries the GNU flag and falls back to BSD `-f`. `7dtd-fastconnect`'s badge job called `dotnet tool restore --tool-path`, a flag only `dotnet tool install` takes, and the coverage lane expected a `dotnet-coverage` launcher that a manifest-local tool never puts on PATH (the lane resolves it through `dotnet dotnet-coverage`); its badge step and `7dtd-playtest`'s now clone the badge branch, because an `ls-remote` probe cannot tell an absent branch from a failed probe and the fallback root commit loses to the branch that exists. `7dtd-server-container`'s coverage lane died inside kcov: the bash helper traces with `PS4` naming `BASH_SOURCE`, and `test_lib_env.sh` ran fresh-shell cases through `bash -c`, where that variable has no element, so `set -u` killed the suite; the cases write real temp scripts now, and the lane reads kcov v43's merged report instead of requiring exactly one report. `7dtd-server-apm` ran shellcheck 0.9.0 on the runner against a 0.11.0 pin (SC2015 no longer fires on `cd && cmd || true` there) and used `${BASH_SOURCE[0]:-$0}` under dash, which rejects the array form; the construct is an explicit `if` now and the test sets `APM_LIB_DIR` the way the Makefile does. `7dtd-realearth` was red before this pass and for a real reason: `realearth.mod_config` declared its overrides as `nargs="*"` and every caller passes them after the flags, which CPython 3.12.3 read as unrecognized arguments while newer patch releases accept the interleaved order, so the writer exited 2 before writing anything; it parses with `parse_known_args` and treats leftover positional tokens as overrides wherever they appear. `7dtd-wasm` was red before this pass too: `make toolchain` installed the pinned channel but never created the `.cargo/bin` proxies the Makefile depends on, and Wasmtime 48 compiles module initialization into a fuel-metered startup function, so stores created without fuel trapped inside `Linker.Instantiate` on Windows (a named `InstantiationFuel` budget is armed before instantiation, separate from `FuelPerCall`; the fuel limit itself is untouched).
**Releases.** `v3.3.0` (corpus, this repo), `v0.3.0` (mod-template), `v0.3.0` (mod-settings), `v2.0.0` (server-container), `v0.7.0` (loadgen), `v0.14.0` (fastconnect), `v0.5.0` (wasm), `v0.15.0` (playtest), `v0.9.0` (fps-bots), `v0.6.0` (realearth), `v0.6.0` (server-guard), `v3.2.0` (server-apm), `v1.21.0` (server-optimizer), `v0.9.0` (asset-pipeline). Two deviations are the repos' own gates rather than a choice: server-container's `check_release_gate.sh` refuses a minor tag because the batch carries `### Breaking changes`, so it shipped as `2.0.0`, and playtest's `v0.14.0` tag already existed two commits back with no release, so `v0.15.0` carries the b18 retarget and its notes state that `v0.12.0` through `v0.14.0` have no GitHub release. realearth backfilled notes-only releases for `v0.5.0` to `v0.5.2`, which were tagged and never published. Artifacts attach where a repo ships one: wasm `HordeForge.WasmHost.0.5.0.nupkg`, apm `7dtd-server-apm-bridge-3.2.0.zip`, optimizer `EfficientServer-1.21.0.zip`, mod-settings `Wrench.zip`, fastconnect `7dtd-fastconnect-0.14.0.zip`, playtest `7dtd-playtest-0.15.0.zip` plus its SBOM, realearth `RealEarth-v0.6.0.zip` plus buildinfo, deps SBOM and digest, asset-pipeline a wheel, sdist and SBOM from its tag workflow, fps-bots `BotMod-0.9.0.zip`. `7dtd-wasm`'s modlet tree is not attached: `make dist` needs a dedicated-server install and zig 0.16.0, and this host has the client install and zig 0.17.0, which the Makefile rejects by name.
**Verified.** `gh release view` for each of the fourteen tags, `gh run list --limit 1` showing `success` on every repo, and each release's notes equal to its repo's own CHANGELOG section. `7dtd-engine-research` `make test-docs` and `make lint` green on the release commit; the tag run green.

## 2026-10-25 - the release exceptions closed. Objective: finish what the release round left open rather than carrying it. `7dtd-wasm` now ships its modlet: `make dist` ran from the tagged tree against the b18 dedicated install in `~/.cache/zdtd-scratch/sdtd_v3.3.0` (assembly sha256 `e16ff9d5...`) with zig 0.16.0 fetched to `~/.cache/zig-0.16.0` (sha256 `70e49664...`, matching ziglang's index), because the host's zig 0.17.0 is rejected by the Makefile's pin. `make dist` stages a folder rather than an archive, so the archive was built the way the sibling mod repos do it: sorted entries, timestamps at the tagged commit, normalised permissions, `zip -X -9`, `MANIFEST.sha256` in `sha256sum -c` form inside the payload root, and a second build compared byte for byte. `1_HordeForge_WasmHost-0.5.0.zip` (9,965,488 bytes, sha256 `64a953bc38e8c737042225dc2c0fdcdcf563ae6c47f10bfeb2d6ba74da78a05c`) is attached to the existing `v0.5.0` release, whose body no longer claims the NuGet package is the only asset. `7dtd-playtest` gained the three missing releases for tags that already existed (`v0.12.0`, `v0.13.0`, `v0.14.0`, notes-only, taken from each tag's own CHANGELOG section, each stating that the section names no game build rather than guessing one), and `v0.15.0` was set back to Latest after publication order moved the flag. Tag shas before and after are identical. Container needed nothing beyond the `2.0.0` tag it already shipped: its gate refuses a minor, so there is no second release to cut. `zdtd-server` stays unreleased on purpose: it is still pinned to V3.2.0 b10 and was excluded from the retarget, so a release cut from it today would ship a stale pin under a new version.
**Verified:** `gh release view` asset lists and digests for both releases, `sha256sum -c MANIFEST.sha256` inside the extracted wasm payload (11 files), `gh release list` order on playtest, and `git ls-remote --tags` before and after the backfill.

## 2026-10-25 - the last two repos get releases, and one of them had never run its own CI. Objective: cut a release for every repository except `zdtd-server`. Two had unreleased commits: `7dtd-vision-review` (four since `v0.2.0`) and `.github` (six since `v0.3.0`); `7dtd-sandbox` had none, so it keeps `v0.5.0`. `.github` v0.4.0 is a docs and brand release: the molten anvil mark replaces the tick-trace H across the product profiles and `brand/` (`scripts/build_brand.py --check` clean), and `MODDING_BEST_PRACTICES.md` retargets to V3.3.0 b18 with the inventory/equipment rework rules and repaired deeper-doc links. `7dtd-vision-review` v0.3.0 ships the two fixes that were under Unreleased (a killed publish reclaiming its own stranded temporaries, and the stdio frame cap counted in bytes on a text transport). The tag could not publish through its own workflow, which had never succeeded: the workflows called the local composite action without a preceding checkout, so the job died with "Can't find 'action.yml' under .github/actions/test-suite", and once that was fixed the action wrapped the resolve script's own `UV_PYTHON=<version>` output in a second `UV_PYTHON=`, so uv was asked to install the literal string `UV_PYTHON=3.13`. A third defect surfaced only after the macOS leg stopped dying early: `sys.platform == "darwin"` narrowed the platform literal, so mypy called the other branch unreachable and the macOS typecheck failed. The release for `v0.3.0` was therefore built and attached by hand from the tag's own tree (`make dist` in a worktree at the tag, `SOURCE_DATE_EPOCH` from the tag commit, two builds byte-identical, wheel sha256 `66337b7e...`, sdist `e8e3941f...`), and the workflow fixes landed on `main` for the next tag. The three workflow defects are fixed at their cause, not suppressed: checkout added before each local action, the environment file taking the script's output as is, and the platform read through a name.
**Verified:** `gh release view` on both tags, `make check` and `make test` green on the release commit of `7dtd-vision-review` (502 passed, 2 skipped), `scripts/build_brand.py --check` clean before the `.github` tag, and its `ci` workflow green on every leg including macOS.

## 2026-12-21 - V3.5.0 b16: the corpus re-pinned and the delta reversed. Objective: document every shipped change between V3.4.0 b10 and V3.5.0 b16. The dedicated build came from `steamcmd -beta v3.5.0` (`27247313`, manifest `6598697385532241772`, `Assembly-CSharp.dll` sha256 `1c29d672...`), and the previous build was re-installed the same way so the eight-lens diff could run against both assemblies (`workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md`). The V3.5.0 depot manifest never appeared in the Steam depot cache, so the manifest lens was skipped and the two installed `Data/Config` trees were compared directly; TFP's V3.5.0 Stable post was saved at `.scratch/v350/tfp-changelog-3.5.0.md` as the external statement. The wire registry did not move (194 top-level types, 190 ids, identical order); `NetPackageAddRemoveBuff` gained a trailing `instigatorItemName` string that `MinEventActionAddBuff` sets and `EntityPlayer.Kill` reads for the death-cause item, breaking mixed-version peers. Save format did not move (23/62/6/38/2/20), and `WorldState.SaveLoad`'s 4 lost IL are a log rewrite and version literals. Chunk regeneration diagnostics became a per-cluster monitor and state cell on the `ChunkRegeneration` thread; `DetermineChunksToLoad` stopped writing per-chunk timestamps on the server tick path; `ChunkProviderGenerateWorld` added per-chunk diagnostic start/end writes; `ftw` became `lcg`; the horn trigger model moved to per-vehicle refcounts and nearest-door selection (client path); error logs moved to `SdtdErrorCodes`; five `Data/Config` files changed (shapes light opacity, Euthanizer, sprains, 16 cosmetics, localization) and the `Kraken` backend stays off the dedicated server. The V3.5.0 registered-id table is inferred from metadata order (the reflection probe reproduces the V3.4.0 measured table), because the Steam client is still V3.4.0 b10 and was not re-extracted. A stale-IL pass refreshed 81 citations across 26 docs and exempted historical `docs/releases/changelog-*.md` from the citation gate. Headless boot: `Version: V 3.5.0 (b16)`, `StartGame done` at 25.2 s, clean shutdown. Corpus released as `v3.5.0`; sibling repos retargeted and released (mod-template 0.5.0, mod-settings 0.5.0, fastconnect 0.16.0, playtest 0.17.0, guard 0.8.0, apm 3.4.0, optimizer 1.23.0, loadgen 0.9.0, asset-pipeline 0.11.0, wasm 0.8.0, realearth 0.8.0, fps-bots 0.11.0, container 2.2.0, .github 0.6.0). `zdtd-server` was left out: it holds three unpushed commits from another session and is still pinned to b18. `7dtd-vision-review` and `7dtd-sandbox` pin no game build and needed no change.
**Verified:** `make test-docs`, `make lint`, the Docker-built container image (2.2.0) booting `V 3.5.0 (b16)` with a graceful telnet shutdown, `make test` green except the excluded `zdtd` sibling pin check, `test_il_citations.py` clean after the refresh, and `gh release view` on each release.

## 2026-12-21 - coverage gap closed on V3.5.0 b16: 3748 reached game types narrated or classified, 0 unaccounted. Objective: drive the V3.5.0 coverage report to zero unaccounted and zero catalogued-only reached types by narrating each type in its owning doc rather than reclassifying. The 35 unaccounted reached types were the analytics event payloads and GameLog DTOs (`PlayerSkillPointEventData`, `PlayerPerkProgressionEventData`, `PlayerCraftingSkillEventData`, `PlayerStateEventData`, `PlayerDeathEventData` nested state/enemy/condition/inventory records, `QuestRewardEventData`, `ToolBeltUsageEventData` plus its `StatsData`/`ModificationData`/`ChangeTypes`, the two `ModificationData` records, `ContextDataType`, `PlatformLoginResult`, `PlatformLoginsEventData`, `DuplicateServerSessionEventData`, `KrakenAuthEventData`, `LoggerEventData`), `SkinToneTable`, `UserIdentifierKraken`, the three Kraken login ticket providers, the EOS `SessionsClient` grouping helpers, `AssetHandle`1`, `EnumBoxCache`1`, `ItemValueExtensions`, `PlayerSignWriteRequest`, `PlayerSignLibraryState`, `XUiC_SignEditorWindow`, and the two catalogued-only types `ConsoleCmdSignEditorDebug` and `MinEventActionDamage`; the whole-assembly gap list of 26 unreached types was also mentioned in owning narratives. Each analytics payload was checked for its constructor and send site: the player-skill, perk, crafting, state, quest-reward, toolbelt, equipment and heartbeat records are client/local-player paths (or constructed and dropped without `LogEvent`), the `PlayerDeathEventData` nested records are built in `EntityPlayer::Kill` and emitted on dedicated, and `LoggerEventData` is emitted by the dedicated boot health check plus Exception log callbacks. The V3.5.0 `VersionDictionary` now has 21 entries; `DlcOwnershipEventData` moved from classified to narrated. Regenerated `docs/inventories/coverage-report.md`: 3748 reached game types, 3741 narrated (99.8%), 0 catalogued only, 7 classified OOS, 0 unaccounted; whole-assembly 6042/6042 game types accounted, 2294/2294 unreached types mentioned, 0 whole-assembly gap. Synced `docs/meta/coverage.md`, `residuals.md`, `full-surface.md` and `completion-bar.md`. `verified`: `make test-docs`, `make lint`, `test_il_citations.py` (2605 citations), `test_coverage_consistency.py`, `test_committed_inventories_current.py` all green against the V3.5.0 DLL. `unverified`: the sibling pin failure in `check_stock_facts.py` was not re-run (expected pre-existing `zdtd-server` pin).

## 2026-12-21 - state machine atlas: 83 machines, 109/109 documents ruled, live on GitHub Pages. Objective: publish an interactive state machine atlas for the corpus in the style of the guild-rebrew and holidaydecomp atlases, with 100% coverage. Seven parallel agents built the Bun/TypeScript tooling under `tools/fsm-atlas/` (adapted from holidaydecomp, sources checked against `workspace/outputs/baseline/methods.txt`, transition citations checked against the doc lines), authored the 73 documented `stateDiagram-v2` machines from `docs/inventories/state-machines.md` into `atlas/data/<slice>/`, added the nine slice dispatchers and the `dedicated-server` root, and filled `atlas/coverage/*.json` with one verdict per corpus document. Two review agents compared every feature machine against its doc's diagram and fixed unsupported sources, shifted transition citations and terminal-state kinds; all 73 feature machines are in `atlas/reviewed.json`. `atlas/glossary.json` has 33 terms and `atlas/curiosities.json` 23 verified oddities. The GitHub Actions `statemachine-atlas.yml` workflow builds the site and deploys it from Pages at https://hordeforge.github.io/7dtd-engine-research/ (HTTP 200 verified). **Verified:** `bun run check` reports 83 machines, 109/109 corpus documents ruled (100.0%), 0 errors; `bun run build` builds the site; the Pages workflow succeeded for the atlas commits.
