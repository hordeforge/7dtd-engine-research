# Local research dumps

## Quick start

Find the retained Unity extracts in the [asset dump index](#unity-asset-dumps).
From the research checkout, confirm Git ignores the local asset dump directory.

```sh
git check-ignore -v il/asset-dumps/
```

## Dedicated-server IL dumps

Regenerable Mono.Cecil output from this repo's `tools/src/` + `tools/legacy/` dumpers (see [`../tools/README.md`](../tools/README.md)) against the local dedicated `Assembly-CSharp.dll`.

**Do not start here.** Human docs: [`../docs/INDEX.md`](../docs/INDEX.md) → [`coverage.md`](../docs/meta/coverage.md).

Do not redistribute game assemblies or treat bulk IL as a product artifact.

Dump sets: dedi-complete, deep, deeper, gaps, frame-entries, gmUpdate,
loop-complete, opt-scan, terrain-*, realearth-surfaces, plus the src/-generated
netpackages / surface / full sets. Full table: docs INDEX.

### Version policy: latest release only

These dumps track the **latest stock release**, currently **V3.5.0 b16**. When
the game updates, regenerate every set against the new dedicated
`Assembly-CSharp.dll` and delete the previous version's sets in the same change,
so there is only ever one corpus and a citation cannot silently refer to an old
one.

The V3.4.0, V3.3.0 and V3.2.0 sets are retained through the b10→b16, b18→b10 and
3.2.0→3.3.0 diffs (evidence in
[`changelog-3.4.0.md`](../docs/releases/changelog-3.4.0.md),
[`changelog-3.3.0.md`](../docs/releases/changelog-3.3.0.md) and
[`changelog-3.2.0.md`](../docs/releases/changelog-3.2.0.md)) and are expected to be
deleted once those deltas are absorbed. The V3.1.0 sets were removed on
2026-10-24 and the V3.0.1 sets on 2026-08-06. Assemblies no longer installed
are not recoverable on this machine, which is the reason to regenerate before
deleting, never after.

Regenerate with the dedicated assembly path in `$ASM`:

```sh
ASM=".../7 Days to Die Dedicated Server/7DaysToDieServer_Data/Managed/Assembly-CSharp.dll"
mono tools/bin/DumpNetPackages.exe "$ASM" il/netpackages-v3.5.0
mono tools/bin/DumpType.exe "$ASM" il/netpackages-v3.5.0 \
     EntityCreationData ItemValue ItemStack BlockChangeInfo
mono tools/bin/FullSurface.exe "$ASM" il/surface-v3.5.0
mono tools/bin/DumpAll.exe     "$ASM" il/full-v3.5.0
for t in DumpDediComplete DumpDeep DumpDeeper DumpGaps DumpFrameEntries \
         DumpLoopComplete DumpOptScan DumpTerrain DumpRealEarthSurfaces; do
  mono "tools/bin/legacy/$t.exe" "$ASM" "il/<set>-v3.5.0"
done
```

`DumpNetPackages` emits only `NetPackage*` types, so the four companion types
above have to be dumped explicitly or citations to `EntityCreationData` break.

**Sanity check after a regeneration:** `EntityCreationData_il.txt` must contain
`stressAmount`. That field is the V3.1.0 addition which takes the written field
count from 35 to 36; if it is absent, the dump came from an older assembly.

### Single-file working dump

Some citations use the form `asm.il:NNNN`, which is a single-file dump of the
same assembly kept outside the repo:

```
/home/maci/.cache/zdtd-scratch/asm.il
```

| Field | Value |
|---|---|
| Bytes | 134838448 |
| Lines | 2818835 |
| MD5 | 2e95dd525785cd95d0c2a4fcee7445fb |
| Source | dedicated `Assembly-CSharp.dll`, V3.1.0 b14 |

Line numbers are valid only against that exact file. When a citation does not
resolve, check the MD5 before concluding the claim is wrong. Citations written
before 2026-08-06 may still carry V3.0.1 line numbers, which drift from this
dump by roughly 3500 lines in the NetPackage region.

## Unity asset dumps

Keep retained stock Unity extractions under `il/asset-dumps/<subject>/<dump>/`.
Keep each extraction together with its original manifest (when emitted), CAB
files, streamed sidecars and exports. The existing `il/*` rule ignores the
entire subtree. Track the provenance in Markdown and keep the payloads local.
The dedicated IL version policy above applies to the managed dump sets. Asset
extracts retain their own source-build evidence.

Bundle paths below are relative to the client install's
`Data/Addressables/Standalone/`.

| Local path under `il/asset-dumps/` | Source bundle and retained subject | Source build |
|---|---|---|
| `prefab-meshes/probe-mesh/` | `automatic_assets_entities/outdoordecor.bundle`, `swingSet_1` Mesh JSON (class 43), with an additional CAB and sidecar from `automatic_assets_entities/lootcontainers.bundle`. See [blocks](../docs/world/blocks.md#where-a-model-blocks-prefab-is-placed). | Archived extraction; exact build unresolved |
| `weapon-animation/probe91/` | `automatic_assets_other/items.bundle`, `WeaponController` AnimatorController JSON (class 91). See [client rendering and animation](../docs/meta/client-side-surface.md#client-render--avatar--presentation-22). | Archived extraction; exact build unresolved |
| `terrain-textures/terrain-size/` | `terraintextures_assets_all.bundle`, seven pine forest and burnt forest Texture2D metadata objects (class 28). See [texture atlas evidence](../docs/world/texture-atlas.md#4-the-atlas-images). | V3.4.0 b10 client, verified by byte match |
| `crafting-meshes/unityz-test/` | `automatic_assets_entities/crafting.bundle`, 240 Mesh exports in OBJ and GLB, including workstation and sign geometry. See [signs](../docs/gameplay/signs.md#8-blocks-canvas-placement-authored-text-and-moderation). | Archived extraction; exact build unresolved |
| `crafting-meshes/unityz-test2/` | Same CAB, sidecar and OBJ exports as `unityz-test`, with 73 GLBs that differ byte for byte. Both runs are retained. | Archived extraction; exact build unresolved |
| `weather-particles/effect-textures/` | `effects_assets_all.bundle`, `p_dust_storm` Texture2D PNG (class 28). See [weather particles](../docs/gameplay/weather-environment.md#7-a-groups-particleeffect-read-from-the-shipped-prefab). | V3.4.0 b10 client, verified by byte match |
| `weather-particles/effect-textures-json/` | `effects_assets_all.bundle`, `Snowstorm_sunlit` Material JSON (class 21), whose `_MainTex` references the same texture. | V3.4.0 b10 client, verified by byte match |

The Steam client remains V3.4.0 b10 and was not re-extracted for the V3.5.0 pin,
so the client-sourced rows above keep the last known V3.4.0 b10 build.
The archived extracts match both the CAB and the sidecar in an earlier stock
extraction cache whose manifest records the source bundle path. The available
cache manifest does not record the game build. For terrain and weather,
`unityz` re-extraction from Steam client build `26309840` matched both the CAB
and its sidecar. The [release identity table](../docs/releases/changelog-3.4.0.md#1-identity)
maps that build ID to V3.4.0 b10. All retained CABs report Unity
`2022.3.62f2`; that engine version alone cannot identify the game build.
