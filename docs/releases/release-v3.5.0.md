# 7dtd-engine-research v3.5.0

**Hub:** [`INDEX.md`](../INDEX.md). **Corpus pin:** V **3.5.0 (b16)**.

Corpus re-pinned to **7 Days to Die V3.5.0 (b16)**, Steam build `27247313`,
depot manifest `6598697385532241772`, `Assembly-CSharp.dll` sha256
`1c29d6724fb11d904658e9b3a866243f160f1810b9e2a4d4d861612a48fe667a`
(11809792 bytes). The previous pin, V3.4.0 b10, stays in the pin's history and
its Steam branch still resolves. The Steam client was not re-extracted: it is
still V3.4.0 b10, and the corpus says so wherever a client build is named.

## The delta, reversed and documented

`docs/releases/changelog-3.5.0.md` carries the b10 to b16 delta with
instruction evidence. The short version:

- **Wire**: the registry did not move, 194 top-level `NetPackage*` types and
  190 registered ids with identical metadata order. One package layout changed:
  `NetPackageAddRemoveBuff` gained a trailing `instigatorItemName` string,
  written only by `MinEventActionAddBuff`, stored on the buff value and used for
  the death cause item id. Old and new readers disagree on the payload length,
  so a mixed-version peer disconnects. The V3.4.0 measured table still
  describes V3.5.0; the V3.5.0 map is inferred because no V3.5.0 join was
  captured.
- **Save format did not move**: current save version 23, `PlayerDataFile` 62,
  inner 38 and 47, `Bag`, `Equipment` and `TEFeatureStorage` bodies unchanged.
  `WorldState.SaveLoad` shrank from 926 to 922 IL for a rewritten catch log and
  the ignored version literals. A b10 save loads on b16.
- **Chunk regeneration diagnostics were rewritten**: `ChunkCluster.ChunkState`
  and the static timestamp dictionaries gave way to `ChunkRegenerationState` and
  a per-cluster lock, state cell and timestamp, updated from the background
  `ChunkRegeneration` thread (the old code returned early on a dedicated
  server). `ChunkManager.DetermineChunksToLoad` stopped writing per-chunk
  timestamps into a static concurrent dictionary on the server tick path, and
  `ChunkProviderGenerateWorld` added per-chunk diagnostic start/end writes.
  Selection and generation decisions are unchanged.
- **Console**: `ftw`/`fellthroughworld` (`ConsoleCmdLogFellThroughWorldDebugInfo`)
  is gone; `lcg`/`logChunkGenerationState` replaces it, with `ftw` as a
  subcommand. The registry has 190 rows in both builds and no permission changed.
- **Vehicle horn triggers** were reworked on the client side: a per-vehicle
  refcount dictionary, nearest admissible door selection, `TraderDoorController`
  keyed by Transform, and cleanup on world unload, entity unload, chunk pooling
  and block entity lifecycle. This matches the TFP fixes for nearest gates and
  honk surviving travel and save reload.
- **Logs** moved to `Log.Exception(ex, message, subsystem, SdtdErrorCodes)`
  across save, chunk, prefab and vehicle paths, with no logic change there.
- **Data**: 5 changed `Data/Config` files. `shapes.xml` sets `LightOpacity="0"`
  on 106 shapes (greenhouse light), `progression.xml` and `buffs.xml` rework the
  rank-5 Euthanizer and split sprained and broken arms, `items.xml` adds 16 DLC
  cosmetic armor rows, `Localization.csv` adds 26 rows. `xmlsToLoad` and every
  `behaviour` number are unchanged. Twitch Drops grants arrive through the new
  `Kraken` platform backend, which the dedicated server does not load.
- **Known issue not fixed**: the chunk-decoration NRE has no matching body
  change in the shipped assembly; the decoration methods hash the same as b10.

## Evidence committed with the pin

- `workspace/outputs/diffs/v3.4.0-to-v3.5.0-20261221.md`, the eight-lens report.
  The depot-manifest lens was not measured because the V3.5.0 depot manifest is
  not cached on this host; the two installed `Data/Config` trees were compared
  directly instead (V3.4.0 verified against its cached manifest, V3.5.0 by a
  fresh `steamcmd validate`).
- `workspace/outputs/parity/parity_v3.5.0.json`, the refreshed
  `workspace/outputs/baseline/` and census row, and every regenerated inventory
  under `docs/inventories/`.
- `tools/data/stock_facts.json`, `xml_pins.json` and `steam_builds.json` for the
  new build.

## Verification

`make test-docs`, `make lint` and the DLL-backed gates against the fetched b16
assembly are green except the `zdtd-server` sibling pin check, which is excluded
from this pass on purpose. Headless dedicated boot reaches `StartGame done` at
25.2 s and exits through `Shutdown handler: cleanup`; the log names
`V 3.5.0 (b16)`. Every regenerable inventory was re-emitted from the new build
and the IL citation gate passes with `changelog-*.md` records exempted.

## Known limits

The V3.5.0 registered-id map is inferred, not wire-measured, until a V3.5.0
client can join. The chunk-decoration NRE throw site is not located. Whether a
dedicated server ever creates a `TraderDoorController` is undecoded. The
`LogCurrentChunkGeneration` end-chunk X/Z defect is logged as found.
