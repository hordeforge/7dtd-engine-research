# Block shapes and block triggers (dedicated V3.4.0)

**Owns:** the `BlockShape` delegate family (the per-block geometry object that
answers rotation, bounds, movement blocking, and mesh-emission questions for a
`BlockValue`), the rotation-band model behind the `rawData` rotation bits, the
`BlockShapeNew` fbx part-name / face-mode encoding and the neighbour cull that
the mesh generator applies to it, the `BlockFace` / `BlockFaceFlags` face math,
the `BlockEntityData` spawned-object record, and the `BlockTrigger` POI wiring
system (per-chunk trigger records,
`TriggerManager` / `PrefabTriggerData` fan-out, `NetPackageBlockTrigger`, and
the trigger-consuming `Block` virtuals).
**Not:** the `BlockValue` word layout, `Block` flyweight registry, and the
damage / upgrade / tick lifecycle (owned by [`blocks.md`](../world/blocks.md)); the chunk
mesh/light/water pipeline that actually consumes `renderFull`/`renderFace`
(owned by [`light-mesh-water.md`](../world/light-mesh-water.md)); sleeper volume ticking
(owned by [`spawning.md`](../gameplay/spawning.md)); wire framing (owned by
[`protocol-packages.md`](../network/protocol-packages.md)); block XML content and client
rendering. The creative-mode `BlockTool*` types (`BlockToolSelection` etc.) are
client editor tools and are explicitly out of scope here.
**Evidence:** `BlockShape` + 17 subclasses, `BlockTrigger`, `TriggerManager`,
`PrefabTriggerData`, `NetPackageBlockTrigger`, `BlockFaceFlags`, `BlockFaces`,
`BlockEntityData`, and the trigger virtuals on `Block` and its subclasses; dump
locally with `tools/src/DumpMethod` (git-ignored).
**Hub:** [`INDEX.md`](../INDEX.md). **Method:** [`re-methodology.md`](../meta/re-methodology.md).

Two systems share this doc because they meet in the same place: the shape
decides what a voxel *is* geometrically, and the trigger decides what a voxel
*does* when a POI's wiring fires. Both hang off the flyweight `Block` instance
described in [`blocks.md`](../world/blocks.md).

---

## 1. What a BlockShape is

Every `Block` owns exactly one `BlockShape` instance (`BlockShape.block` back
reference, set in `BlockShape::Init`). It is the strategy object for geometry:

- `Block::.ctor` starts every block with a `new BlockShapeCube()`.
- `BlocksFromXml::CreateBlock` then replaces it from XML: the `Shape` property
  value is resolved by reflection as type `"BlockShape" + value`
  (`ReflectionHelpers.GetTypeWithPrefix("BlockShape", ...)` +
  `Activator.CreateInstance`); a block *without* a `Shape` property gets a
  `BlockShapeNew` with the default `Model` `@:Shapes/Cube.fbx`.

So, exactly like the block-class and placement-class lookups, the shape family
is an open reflection namespace: any type named `BlockShape*` is reachable from
`blocks.xml`.

The shape answers four questions for the engine:

| Question | Entry points |
|---|---|
| How do the `rawData` rotation bits (16..20, see [`blocks.md`](../world/blocks.md)) map to an orientation, and what does "rotate" mean? | `GetRotation`, `RotateY`, `Rotate`, `MirrorY`, `GetRotatedBlockFace` |
| What physical extent does the cell have? | `GetBounds`, `GetStepHeight`, `IsMovementBlocked` |
| What mesh does the cell emit? | `renderFull`, `renderFace`, `renderDecorations`, `getFacesDrawnFullBitfield`, `isRenderFace` (consumed by the mesh generators in [`light-mesh-water.md`](../world/light-mesh-water.md); `MeshPurpose` = `World/Drop/Hold/Local/Preview/SimplifiedCollisionOnly`) |
| Anything special on add/remove/load? | `OnBlockAdded/Removed/Loaded/Unloaded/ValueChanged`, `OnBlockEntityTransformBefore/AfterActivated` (forwarded from the `Block` lifecycle hooks) |

Shape-level flags set during `Init` from block properties: `IsSolidCube`,
`IsSolidSpace`, `IsRotatable`, `IsTerrain()`, `IsOmitTerrainSnappingUp`,
`IsNotifyOnLoadUnload`, `LightOpacity`, `SymmetryType`, `Has45DegreeRotations`,
plus the `bounds` / `boundsArr` AABBs.

## 2. The rotation model

The 5 rotation bits allow values 0..31, but shapes interpret them in **bands**,
and each shape family cycles a different subset. All rotation state lives in the
`BlockValue`; the shape only does arithmetic on it.

```mermaid
flowchart TD
  subgraph rot["rotation bits 16..20 of rawData (0..31)"]
    B0["0..3<br/>yaw N/E/S/W"]
    B1["4..7<br/>45-degree yaw band"]
    B2["8..23<br/>tipped orientations<br/>(up-axis on a side / inverted)"]
    B3["24..27<br/>free 45-degree band<br/>(BlockShapeNew CalcRotation)"]
    B4["28..31<br/>quaternion table only"]
  end
  CUBE[BlockShapeCube / RotatedAbstract] -->|cycles inside 4-state bands<br/>0-3, 4-7, 8-11, 12-15| B0
  NEW[BlockShapeNew / ModelEntity] -->|24-orientation lookup tables| B2
  NEW --> B3
  PLANT[BlockShapeBillboardPlant] -->|"rotation & 3, 20-degree steps"| B0
```

Observed per-family behavior (all from IL):

- **Base `BlockShape.RotateY`** is the dumb fallback: `rotation = (rotation +
  n) & 15`.
- **`BlockShapeCube.RotateY`** and **`BlockShapeRotatedAbstract.RotateY`**
  never leave the current band: they increment/decrement with wraparound inside
  0..3, 4..7, 8..11 (and 12..15 for `RotatedAbstract`). Placing decides the
  band; rotating in play only spins the yaw within it.
- **`BlockShapeNew`** owns the full 24-orientation model (4 yaw x 6 up-axis
  directions). `RotateY` is a table lookup, `rotations[n-1, rotation]`;
  `Rotate` **wraps** around the 0..23 cycle (`>23 -> 0`, `<0 -> 23`, not a clamp);
  `CalcRotation` treats rotation >= 24 as the free
  45-degree band and cycles 24..27. A static `Quaternion[32]`
  (`rotationsToQuats`) maps every rotation value to its quaternion
  (`GetRotationStatic`), and `convertRotationCached[rotation, face]` backs
  `GetRotatedBlockFace` (world face -> shape-local face).
- **`BlockShapeModelEntity`** reuses `BlockShapeNew.GetRotationStatic` for its
  quaternion, so model blocks share the same 24+4 rotation vocabulary.
- **`BlockShapeBillboardPlant`** masks rotation to 0..3 and renders at
  `AngleAxis(20 * rotation, up)`: four slightly-twisted plant orientations, not
  90-degree steps.
- **`BlockShape.MirrorY`** defaults to two `RotateY` steps (a 180-degree turn);
  only `BlockShapeModelEntity` implements a real mirror mapping.

`GetRotation` matters on the dedicated server even without rendering: it feeds
multiblock child layout, `BlockShapeModelEntity.GetRotatedOffset`, and the
face-flag rotation below.

### 2.1 The 32-entry `rotationsToQuats` table, from IL

The table is not data: `BlockShapeNew..cctor` (`IL=309`) builds all 32 entries with
`Quaternion.AngleAxis`, so the values can be written down exactly. `up`, `right` and `forward` are
`UnityEngine.Vector3`'s own axes, and every two-factor entry is
`AngleAxis(first, axis) * AngleAxis(second, up)` in that operand order, which in Unity applies the
second rotation first.

| index | construction |
|---|---|
| 0..3 | `AngleAxis(0, 90, 180, 270, up)` |
| 4..7 | `AngleAxis(180, right) * AngleAxis(180, 270, 360, 450, up)` |
| 8..11 | `AngleAxis(90, right) * AngleAxis(180, 270, 360, 450, up)` |
| 12..15 | `AngleAxis(90, forward) * AngleAxis(0, 90, 180, 270, up)` |
| 16..19 | `AngleAxis(270, right) * AngleAxis(0, 90, 180, 270, up)` |
| 20..23 | `AngleAxis(270, forward) * AngleAxis(0, 90, 180, 270, up)` |
| 24..27 | `AngleAxis(45, 135, 225, 315, up)` |
| 28..31 | `Quaternion.identity` |

Three facts fall out of the table and matter to any consumer:

- **28..31 are the identity**, not four more orientations. The 24-orientation model is indices 0..23;
  28..31 exist so a lookup never has to range-check. A consumer that treats 28..31 as rotations
  turns a cell by nothing and reports a plausible-looking zero.
- **The 45-degree band is the yaw only** (24..27); there is no tipped entry in it, which is why
  `CalcRotation` treats rotation >= 24 as the free band rather than extending the 24-cycle.
- The same cctor sets `centerOffsetV = (-0.5, -0.5, -0.5)` and builds `rotations[3, 28]` by calling
  `CalcRotation(i, i, rotation)` for every pair, so the cache is the table of that arithmetic and
  not a second source.

**Symmetry (`SymType_*`) is a rotation table, not mirrored geometry.** A shape prefab may carry
child GameObjects named `SymType_0`, `SymType_2`, `SymType_3` and `SymType_4`; loading them sets
`MeshData::symTypeOverride` to that number, and a non-`-1` override is copied into
`BlockShape::SymmetryType` (`BlockShapeNew` IL `0x0131`..`0x0140`).

`BlockShapeNew::MirrorStatic(EnumMirrorAlong axis, Int32 rotation, Int32 symType)` (`IL=289`)
**returns a rotation index** in every arm. Its five arms, decoded:

| symType | arm |
|---|---|
| 0 | `return rotation`: a shape with no symmetry treats a mirror as a no-op |
| 1 | `q = GetRotationStatic(rotation)`; negate `q`'s component on the mirror axis **and its `w`**, post-multiply `AngleAxis(180, forward)` for the forward axis or `AngleAxis(180, up)` for the up axis (the right axis takes neither), then `return ConvertRotationFree(0, q, false)` |
| 2 | face permutation: `face = RotToBlockFace(rotation)`, then swap 2 with 4 (up axis), 0 with 1 or 3 with 5 (right axis), or set a mirror flag for faces 2 and 4 (forward axis), and convert the local rotation with that flag |
| 3, 4 | the same `ConvertRotationFree(rotation, AngleAxis(180, up or forward), flag)` composition with their own per-axis switches |

Two consequences matter more than the arms themselves.

- **`getVisualMesh(i)` is `visualMeshes[i]`, a plain array index, and `visualMeshes` holds the
  `LOD*` parts.** `MirrorStatic` never selects a mesh: a shape's symmetry is carried entirely by the
  rotation index it returns. The `SymType_*` children are **empty marker GameObjects** (39 bytes
  each in the shape bundle), not meshes at other indices, which is why `shape_meshes` skips them
  when it collects the drawn faces.
- **The mirror is applied at prefab-stamp time.** `Prefab` computes
  `rotation = (byte)MirrorStatic(axis, blockValue.rotation, block.shape.SymmetryType)` while
  walking a prefab's cells and writes that rotation into the cell (IL `0x0095`..`0x00B3` in
  `Prefab.il.txt`), so a prefab mirrored across an axis gets a converted rotation per cell rather
  than a mirrored mesh or a flipped prefab.

A shape whose `SymmetryType` is 0 therefore does **not** mirror at all: a prefab pairing the same
shape at two rotations across a mirror axis is not a mirrored pair, and any reader that expects
one is reading the data wrong.

## 3. Collision and movement (the server-relevant contract)

The dedicated server's AI consumes shapes through `Block.IsMovementBlocked` /
`GetStepHeight` (callers: `AstarVoxelGrid.CheckHeights/RecalculateCell`,
`EntityMoveHelper`, `RandomPositionGenerator`; multiblock children resolve to
their parent first). The shape defaults are:

```text
BlockShape::GetStepHeight    -> block.IsCollideMovement ? 1f : 0f
BlockShape::IsMovementBlocked -> GetStepHeight(bv, face) > 0.5f
```

`Block.get_IsCollideMovement` (IL=7) is the flag read: `(BlockingType & 2) != 0`
(bit 1 of the blocking-type mask selects "blocks movement").

**`Block.IsMovementBlocked` dispatch (V3.2.0 b9):** the single-face overload
(IL=70) resolves multi-block children first (`isMultiBlock && bv.ischild` ->
`GetParentPos` -> read the parent block; a parent that is itself a child logs
`IsMovementBlocked {0} at {1} has child parent, {2} at {3}` and returns true,
else recurses on the parent). A non-colliding block (`!IsCollideMovement`)
returns false. Then a zero `BlocksMovement` byte defers to
`shape.IsMovementBlocked(bv, face)` (`BlockShape` base IL=7:
`GetStepHeight(bv, face) > 0.5`, `BlockShapeGrass`/`Water`/`BillboardCross`
hard-false), while `BlocksMovement == 1` short-circuits true. The
`BlockFaceFlag` sides overload (IL=90) requires **every** flagged face to be
blocked (`sides == 0` means all 255); the `Vector3` entity-position overload
(IL=94) derives the sides from `BlockFaceFlags.FrontSidesFromPosition`; the
`IsMovementBlockedAny` twin (IL=94) flips the AND into an OR (any blocked
face). `FrontSidesFromPosition(blockPos, entityPos)` (IL=70) builds that
`BlockFaceFlag` mask from the entity's position relative to the block cell:
`entity < block` sets the low-side face bit (x=8, y=2, z=16), `entity >=
block+1` the high-side bit (x=32, y=1, z=4) - the faces the entity is
outside of and crossing into. Notable per-block overrides: liquids, mines,
motion sensors, pressure
plates, spotlights, stairs (unless a child) are never blocked; `BlockSpikes`
always; `BlockPoweredDoor` (IL=66) blocks when `!IsDoorOpen(meta)`; and
`BlockCompositeTileEntity` (IL=44) lets `IFeaturePhysicalCapabilities`
modules of the tile entity override the base result when
`OverridesPhysicalChecks` is set.

**Sight twin: `Block.IsSeeThrough` (IL=61) and `IsCollideSight`.**
`IsSeeThrough(world, pos, bv)` is the line-of-sight gate consumed by
`Voxel.raycastNew` (two sites) and `Voxel.GetNextBlockHit` - it decides which
blocks stop sight rays for AI / stealth. It mirrors the movement dispatch:
multiblock children resolve to the parent (a child parent logs
`IsSeeThrough {0} at {1} has child parent, {2} at {3}` and returns true),
then the base answer is `!IsCollideSight && !world.IsWater(pos)` - water
counts as *not* see-through (blocks sight), and `get_IsCollideSight` is the
flag read like its movement twin. Overrides: `BlockPoweredDoor` (IL=63)
resolves the multiblock parent (own error text, `should be a parent but is
not! (1)`) and answers `IsDoorOpen(meta)` - an open door is see-through;
`BlockCompositeTileEntity` (IL=42) ANDs all `IFeaturePhysicalCapabilities`
modules' `IsSeeThrough` when `OverridesPhysicalChecks` is set, else base.
Per-block collider testing inside the same ray walk is
`Block.intersectRayWithBlock` (IL=45, sole caller `Voxel.GetNextBlockHit`):
it fills a static bounds list via `GetCollisionAABB(bv, x, y, z, 0, list)`
and returns true on the first `Bounds.IntersectRay`, reporting the cell
origin as the hit point.

**Dead step-height helpers:** `Block.MaxStepHeight` / `Block.MinStepHeight`
(each a 2-arg IL=46 overload plus a 3-arg IL=9 overload) aggregate
`GetStepHeight` over the faces selected by a `BlockFaceFlag` mask (faces
2..5, bit test against `stepSides & 31`) with max / min aggregation and a
`>= 0` clamp; the 3-arg form derives the mask via
`BlockFaceFlags.FrontSidesFromPosition(blockPos, entityPos)`. Xref finds no
caller of either family outside its own overload delegation on V3.2.0 b9 -
the vehicle/entity step-height query they appear built for is not wired up
in the stock binary.

Overrides refine this: `BlockShapeGrass`, `BlockShapeWater`, and
`BlockShapeBillboardCross` hard-return not-blocked / step 0;
`BlockShapeRotatedAbstract` returns a per-rotation `maxAABB_Y[rotation]`;
`BlockShapeModelEntity` with custom bounds returns its AABB height.
`GetBounds` returns the shape's `Bounds[]`, with `BlockShapeNew` substituting a
per-rotation entry (`boundsRotations[rotation]`) and `BlockShapeRotatedAbstract`
computing rotated boxes per rotation value.

Mesh emission (`renderFull` / `renderFace` into `VoxelMesh[]`) is shared engine
code; the server runs it for chunk colliders (see
[`light-mesh-water.md`](../world/light-mesh-water.md)), which is why every shape also
implements `CalculateCollisionHash` (folds collider geometry into an
`IncrementalHash` via `Block.GetCollisionCollisionHash`, using the
`IncrementalHashExtensions.AppendDataNoAlloc` helper; no in-assembly caller
beyond that, so treat the hash consumer as external/residual).

## 4. Shape subclass catalog

Full hierarchy as present in the dedicated assembly:

| Shape | Base | Role |
|---|---|---|
| `BlockShape` | (abstract root) | contract + flags + default full-cube answers (`getFacesDrawnFullBitfield` = 255) |
| `BlockShapeCube` | BlockShape | legacy plain cube; the pre-XML default from `Block::.ctor`; band-limited yaw (0..11) |
| `BlockShapeTerrain` | Cube | marching-cubes terrain; the only `IsTerrain() == true` shape; density-driven faces |
| `BlockShapeWater` | Cube | water cell; never blocks movement, step height 0, own face rules |
| `BlockShapeNew` | BlockShape | the model-driven shape library (XML `Model`/`ModelOffset`/`SymType`, fbx-sourced `MeshData`); 24+4 rotations, per-rotation bounds, per-face occlusion (`GetFaceInfo`, `EnumFaceOcclusionInfo`), collider-triangle to `BlockFace` mapping; despite the name, the standard shape for nearly all building blocks |
| `BlockShapeRotatedAbstract` | BlockShape | abstract base for hand-built vertex shapes; 16 rotation states, per-rotation AABBs (`createBoundingBoxes`, `rotateVertices`) |
| `BlockShapeBillboardRotatedAbstract` | RotatedAbstract | abstract; billboard with rotation support |
| `BlockShapeBillboardPlant` | BillboardRotatedAbstract | crops: grid/spin quad meshes, 4 x 20-degree rotations, tiny colliders |
| `BlockShapeBillboardAbstract` | BlockShape | abstract; draws no neighbor faces (`getFacesDrawnFullBitfield` = 0), decoration render path |
| `BlockShapeBillboardCross` / `Diagonal` / `Complex` | BillboardAbstract | crossed / diagonal / multi-quad decorative billboards; `Cross` never blocks movement |
| `BlockShapeGrass`, `BlockShapeGrassShort` | BillboardAbstract / Grass | grass tufts; never block movement, step height 0 |
| `BlockShapeInvisible` | BlockShape | no geometry at all; base for model entities |
| `BlockShapeModelEntity` | Invisible | whole-cell Unity prefab: `OnBlockAdded/OnBlockLoaded` create a `BlockEntityData` and hand it to `Chunk.AddEntityBlockStub`, plus `registerSleepers` -> `Prefab.TransientSleeperBlockIncrement`; damage-state model swapping (`GetDamageStateIndex`, `UpdateDamageState`, `UseRepairDamageState`); removal unhooks the stub and `SleeperVolumeToolManager.UnRegisterSleeperBlock` |
| `BlockShapeDistantDeco`, `BlockShapeDistantDecoTree` | ModelEntity | additionally register with `DecoManager` so the block exists as a distant decoration |

### 4.1 `BlockShapeTerrain` has no cube path

`BlockShapeTerrain` (V3.4.0 b10, decompiled `Assembly-CSharp`) derives from
`BlockShapeCube` but overrides every draw entry, so a cell whose block states
`Shape="Terrain"` is never rendered as a box:

* **Geometry is the cell's surface, not its faces.** The class holds six
  face-centre points, `(0.5,0,0.5)`, `(0.5,0.5,0)`, `(1,0.5,0.5)`,
  `(0.5,0.5,1)`, `(0,0.5,0.5)`, `(0.5,1,0.5)`, and `renderFull` emits eight
  triangles through them into `VoxelMeshTerrain` (`_meshes[5]`), the bottom
  four coloured `COLOR_BOTTOM` and the top four `COLOR_TOP`. The eight
  triangles form the octahedron joining the six face centres, which is the
  per-cell unit of the smooth terrain surface.
* **No side quads.** `isRenderFace` returns false for every face unless the
  cell carries a decal (`hasdecal`), and then only for `decalface`; the
  full-face bitfield is 0. `renderFace` draws just that decal quad, moved out
  along the face by the cell's height above its vertices.
* **Submesh keying.** The emitted triangles go into one submesh keyed
  `(top_texture << 16) | south_texture` from `Block.GetSideTextureId`, so two
  terrain blocks sharing those ids share a draw call.
* **Placement flag.** The constructor sets `IsOmitTerrainSnappingUp`, so the
  shape is not snapped up when placed, which is what lets a placed terrain
  block keep an authored height instead of taking the ground's.

Consequence for a reading of a frame: a terrain-shaped cell that looks like a
cube is a cell some other shape or the block's own mesh drew, not this shape.
The shape also answers `IsTerrain() == true`, the flag the id pipeline and the
entity-decoration offset read through `block.shape.IsTerrain()`
([blocks.md](blocks.md), [entity-ai.md](../entities/entity-ai.md)).

### 4.2 Shape model parts, face modes, and the neighbour cull

A `BlockShapeNew` model is a face-slot list, not a mesh with all faces. Each
LOD0 child of the model names the block face it belongs to and how that face
interacts with the cell on the other side of it. The mesh generator then runs
two emission passes: a neighbour-driven pass for the culling modes, and an
owner-driven decorations pass for the free modes. This subsection decodes both.

**Evidence.** Offsets are from `il/full-v3.1.0/_global/BlockShapeNew.il.txt`,
`MeshGenerator.il.txt` and `BlockShape.il.txt` (the only bulk dump set here that
carries `_global`). `BlockShapeNew::ParseModel` (IL=334), `isRenderFace`
(IL=166), `getFacesDrawnFullBitfield` (IL=37), `renderDecorations` (IL=150),
`MeshGenerator::CreateMesh` (IL=1083) and `MeshGenerator::DrawSide` (IL=396)
were re-dumped from the shipped V3.4.0 client `Assembly-CSharp.dll` and are
instruction-for-instruction identical; `BlockShapeNew::renderFace` is the one
size that moved (V3.1.0 IL=2291, V3.4.0 IL=2283) with its Transparent branch at
the same addresses. Part names are from
`Data/Addressables/Standalone/shapes_assets_all.bundle`, read with `unityz`.

#### Part-name encoding

`ParseModel(MeshData, Arrays, Vector3)` (IL=334) walks the model root's children:

| Child name | Effect |
|---|---|
| `Solid` | sets `MeshData.IsSolidCube`; no mesh |
| `LOD0` | its children are the face parts (below) |
| `Collider` | its children fill `colliderMeshes` by face character; mode suffixes are not parsed |
| `SymType_0`, `SymType_2`, `SymType_3`, `SymType_4` | sets `MeshData.symTypeOverride` (see §2.1) |
| `World` | ignored |

For a LOD0 child, character 0 selects the face (`CharToFaceIndex`, IL=37,
called at IL_00B1); the mesh is stored in `visualMeshes[face]` (IL_00D2..0x00D7). When
the name is longer than two characters, characters from index 2 onward are read
as mode characters (IL_0162 checks the length, IL_016F starts the loop at index
2) and each recognized one overwrites that face's slot, so the last recognized
character wins. Index 1 is not checked; the corpus convention is `_`. A name
with no mode character leaves the slot at the enum default, `None`.

Face characters (IL_0001..0x0049, values are `BlockFace`):

| Char | Face | Value |
|---|---|---:|
| B | Bottom | 1 |
| E | East | 5 |
| M | Middle | 6 |
| N | North | 2 |
| S | South | 4 |
| T | Top | 0 |
| W | West | 3 |
| any other | ignored | -1 |

Mode characters (IL_0182..0x020F; enum values are verified from the V3.4.0
client `EnumList`):

| Char | `EnumFaceOcclusionInfo` | Value |
|---|---|---:|
| none | None | 0 |
| P | Part | 1 |
| F | Full | 2 |
| A | Remove | 3 |
| G | Continuous | 4 |
| Y | RemoveIfAny | 5 |
| O | OwnFaces | 6 |
| H | HideIfSame | 7 |
| T | Transparent | 8 |

`Arrays` (`BlockShapeNew/MeshData/Arrays::.ctor`) allocates seven slots for
`meshes`, `colliderMeshes` and `faceInfo`, one per `BlockFace` including
`Middle`. A slot can therefore be `None` **and** have no mesh, which matters
below: the default value alone does not say whether a part exists. `M`
(`Middle`, value 6) is never requested by the six-face pass; only the
decorations pass iterates it, so an `M` part is a free model piece. A `Full`
`M` slot would set bit 6 (64) in the faces-drawn mask, which no consumer tests.

#### The two emission paths

| Mode | `isRenderFace` answer | Emitted by |
|---|---|---|
| None (0) | 0 | owner decorations pass, unconditionally when the slot mesh exists |
| Part (1) | conditional, see below | neighbour-driven pass |
| Full (2) | 1 | neighbour-driven pass |
| Remove (3) | 0 iff the adjacent cell's mating mode is Remove | neighbour-driven pass |
| Continuous (4) | 0 iff the adjacent cell is a non-child `BlockShapeNew` with the same `Block.MeshIndex` and a Full mating mode | neighbour-driven pass |
| RemoveIfAny (5) | 1 iff the adjacent cell is air | neighbour-driven pass |
| OwnFaces (6) | 0 iff the adjacent block type equals the own block type | owner decorations pass, gated |
| HideIfSame (7) | 0 iff the adjacent block type and rotation both equal the own | neighbour-driven pass |
| Transparent (8) | 1 (the switch has eight arms, 0..7; 8 takes the default) | owner decorations pass, into output mesh 2 and face slot 2 |

`isRenderFace(BlockValue bv, BlockFace face, BlockValue adj)` (IL=166) first
returns 0 for a multi-block child (IL_0000..0x000A) and for a face whose
`visualMeshes` slot is null (IL_001E..0x0029). It then reads
`faceInfo[convertRotationCached[bv.rotation, face]]` (IL_0032..0x003A) and
switches at IL_003C. The mating face is `OppositeFace(face)` rotated by the
**adjacent** cell's rotation (`convertRotationCached[adj.rotation,
OppositeFace(face)]`).

- **Part** (IL_00A6): returns 0 only when the adjacent cell is not a child, the
  two blocks share `Block.MeshIndex`, the adjacent shape is a `BlockShapeNew`,
  and either (a) both rotations and both `ShapeName`s match and the adjacent
  mating slot is Part, or (b) the adjacent mating slot is Full. Every other
  case returns 1, including a different shape, a different rotation, a
  different mesh index, a child neighbour, or a non-`BlockShapeNew` neighbour.
- **Remove** (IL_0068): returns 0 only when the adjacent shape is a
  `BlockShapeNew` and its mating slot is Remove; otherwise 1.
- **Continuous** (IL_0143): returns 1 for a child neighbour, a different
  `Block.MeshIndex`, or a non-`BlockShapeNew` neighbour; otherwise returns 0
  when the adjacent mating slot is Full, else 1.
- **RemoveIfAny** (IL_01A4): returns 1 when the adjacent cell is air, else 0.
- **OwnFaces** (IL_01AF): returns 0 when the adjacent block type equals the own
  type, else 1.
- **HideIfSame** (IL_01C1): returns 0 when both the block type and the rotation
  match, else 1.
- **None** (IL_0066) returns 0 and **Full** (IL_01E3) returns 1. The final
  `IL_01E3: ldc.i4.1; ret` is also the default arm taken by Transparent.

The decorations pass is `BlockShapeNew::renderDecorations` (IL=150), reached
from `MeshGenerator.CreateMesh` at IL_0A8B through `Block.RenderDecorations`
(IL=12) only when the cell is not a child and `shape.IsRenderDecoration()` is
true (`BlockShapeNew` returns 1, IL=2). It loops over the seven slots, skips a
null `visualMeshes` slot (IL_0024..0x002C), and acts on the slot's mode:

- **None** and **Transparent** (IL_003B..0x004C): call `renderFace` for that
  face unconditionally. For Transparent, `renderFace` itself (V3.4.0 IL=2283,
  IL_002C..0x003C) rewrites the output to `MeshIndex = 2` and `face = North`
  (2), so every Transparent part is drawn from the North slot of mesh 2
  whatever face it was authored on.
- **OwnFaces** (IL_0065..0x014A): fetch the neighbour in the face's direction
  (`OffsetIForFace`). If the neighbour is not a full solid cube (non-child,
  `IsSolidCube`, not terrain), gate on `(neighbourMask &
  OppositeFaceFlag(face)) != 0`; a full solid cube skips that test and counts
  as true. The face is drawn only when the gate passes and
  `isRenderFace(bv, face, adj)` is true.
- Every other mode is skipped here (IL_014F); those modes belong to the
  neighbour-driven pass.

`GetFaceInfo(bv, face)` (IL=10) is the editor-facing accessor: it returns
`faceInfo[GetRotatedBlockFace(bv, face)]`. The mesh path does not call it.

#### `getFacesDrawnFullBitfield`

`BlockShapeNew::getFacesDrawnFullBitfield` (IL=37) builds a mask over the seven
slots:

```text
mask = 0
for i in 0..6:
  local = convertRotationCached[bv.rotation, i]
  if faceInfo[local] == Full: mask |= 1 << i
```

Bit `i` is world face `i`, and for the six cube faces `1 << i` is exactly the
`BlockFaceFlag` bit (Top 1, Bottom 2, North 4, West 8, South 16, East 32), so
the result doubles as a `BlockFaceFlag` mask. A `Full` Middle slot would set
bit 64, which no consumer reads.

| Shape | Mask |
|---|---|
| `BlockShape` base (IL=2) | 255, all six faces |
| `BlockShapeBillboardAbstract` (IL=2) | 0 |
| `BlockShapeInvisible` (IL=2) | 0 |
| `BlockShapeTerrain` (IL=2) | 0 |
| `BlockShapeWater` (IL=2) | 0 |
| `BlockShapeNew` | only the faces whose part carries `F` (Full), rotated into world faces |

The mask is a property of the **neighbour**, not of the face's owner. It is
consumed by `MeshGenerator.CreateMesh` (IL_06C2) as the gate below and by
`renderDecorations` (IL_0112) for OwnFaces. `BlockLiquidv2.HasHoles` reads the
same mask to decide water holes.

#### The `MeshGenerator` decision chain

`MeshGeneratorMC2` is the marching-cubes terrain mesher, not the block mesher.
It calls `MeshGenerator::CreateMesh` first (IL_000C) and then meshes density
cells; it never reads a `BlockShape`. The block-shape pass is entirely in
`MeshGenerator`:

| Entry point | Chain |
|---|---|
| `MeshGeneratorMC2.CreateMesh` (IL=606) | `MeshGenerator::CreateMesh` at IL_000C |
| `DynamicMeshChunkProcessor` | `MeshGenerator::GenerateMesh` at IL_008D |
| `MeshGenerator.GenerateMesh` (IL=67) | `CreateMesh` at IL_0033 |
| `ChunkCluster` | `GenerateMesh` at IL_011D |

Inside `CreateMesh` (IL=1083), for each cell C:

1. `mask = C.shape.getFacesDrawnFullBitfield(C.bv)` at IL_06C2.
2. Four side gates, each of the form "if C's face g is **not** Full, draw the
   neighbour across g's mating face":

| C's face checked | Mask bit | DrawSide face | Neighbour fetched | Face drawn | IL |
|---|---:|---|---|---|---|
| South | 16 | North (2) | south | neighbour's North | IL_06F0, IL_0702 |
| North | 4 | South (4) | north | neighbour's South | IL_0707, IL_0718 |
| West | 8 | East (5) | west | neighbour's East | IL_071D, IL_072E |
| East | 32 | West (3) | east | neighbour's West | IL_0733, IL_0745 |

3. Top: if `mask & 1` is clear (IL_074A), fetch the cell above and call
   `aboveShape.isRenderFace(aboveBV, Bottom, C.bv)` (IL_0780); on true,
   `renderFace` draws the above cell's Bottom at `drawPos + up` (IL_080D).
4. Bottom: if `mask & 2` is clear (IL_0812), fetch the cell below and call
   `belowShape.isRenderFace(belowBV, Top, C.bv)` (IL_0848); on true,
   `renderFace` draws the below cell's Top (IL_0922).
5. Decorations at IL_098A, as above.

`DrawSide` (IL=396) turns its face argument into the direction **opposite** the
face normal (IL_0031..0x005C), fetches that neighbour, calls
`neighbourShape.isRenderFace(neighbourBV, face, midBV)` (IL_01D2..0x01E7), and
calls `renderFace` with the neighbour's value and the same face (IL_02CF). So
the pass over C never draws C's own face: it draws the mating face of the
neighbour across C's face. A face of cell X toward cell Y is emitted by Y's
pass, gated by Y's mask bit for the mating face, and then decided by X's
`isRenderFace` with Y as the adjacent block.

The apparent "cull against a full cube" is the special case where the
neighbour's mask is 255. A shaped neighbour can also set a bit, but only on a
face whose part carries `F`; every other shaped face leaves the gate clear and
the owner's mode decides.

#### Worked example: the measured ramp shapes

Shipped LOD0 part lists (verified with `unityz` on the V3.4.0 client bundle;
the model is the `Model` property in `Config/shapes.xml`):

| Shape | Model | LOD0 parts |
|---|---|---|
| cube | `Cube.fbx` | B_F, E_F, N_F, S_F, T_F, W_F |
| cubeHalf | `cube_half.fbx` | B_F, E_P, N_P, S_P, T, W_P |
| ramp | `ramp.fbx` | B_F, E_P, S_F, T, W_P |
| rampIncline | `ramp_incline.fbx` | B_P, E_P, S, T, W_P |
| rampInclineOutsideCnr | `ramp_incline_outside_CNR.fbx` | B, E_P, N, S_P, T |
| rampOutsideCornerFull | `ramp_outside_corner.fbx` | B_F, E_P, N, S_P, T |

`cubeHalf` shows the point immediately: its `T` part has no mode character, so
it is `None`, but it has a mesh. It is therefore drawn by the decorations pass
unconditionally. A `None` slot with no authored part is skipped before the mode
test. `None` is not "never render"; it is "never render through the
neighbour-driven pass".

Rotation 3 is `AngleAxis(270, up)` in `rotationsToQuats` (§2.1).
`convertRotation` applies the inverse quaternion to the world face normal, so
at rotation 3 the world face is looked up in this local slot (inferred by
arithmetic on the verified quaternion table):

| World face | Local slot | Part slot name |
|---|---|---|
| Top | Top | T |
| Bottom | Bottom | B |
| North | East | E |
| West | North | N |
| South | West | W |
| East | South | S |

Applying that to the four measured shapes at rotation 3:

| World face | rampIncline | rampInclineOutsideCnr | rampOutsideCornerFull | ramp |
|---|---|---|---|---|
| Top | T None (mesh) | T None (mesh) | T None (mesh) | T None (mesh) |
| Bottom | B_P Part | B None (mesh) | B_F Full | B_F Full |
| North | E_P Part | E_P Part | E_P Part | E_P Part |
| West | no N part (null) | N None (mesh) | N None (mesh) | no N part (null) |
| South | W_P Part | no W part (null) | no W part (null) | W_P Part |
| East | S None (mesh) | S_P Part | S_P Part | S_F Full |

The measured north/east boundaries of the outside-corner cells are therefore
Part faces (`E_P` on the world North, `S_P` on the world East), not `None`
faces. Whether stock emits each one depends on the neighbour's mask bit for its
mating face and on the Part rule against that neighbour's shape, rotation and
`Block.MeshIndex`. The neighbours' rotations are not part of the recorded case,
so the four exact boundary decisions are **not decoded** here; the per-shape
mode table above is the decoded input those decisions need. What is decoded is
that stock emits the part mesh (`E_P`/`S_P`), never a synthesised full cell-face
quad, for a shaped cell.

The `None` top-versus-`None` hip contradiction resolves the same way: a `None`
slot with a mesh renders (the top `T`), and a slot with no mesh is skipped
before its default `None` is read. In the measured shapes the world South slot
of `rampInclineOutsideCnr` and the world West slot of `ramp` are exactly such
absent slots. If an observed hip face is not an absent slot, the remaining
unknown is which shipped part fills that slot at that rotation, not a missing
method: `renderDecorations` (IL=150) has no other suppression for `None`.

#### Algorithm for a reimplementation

Given cell X, its block shape and rotation, and face `f`, X emits face `f` as
follows (all steps verified against the IL above):

```text
if X.isChild: return false
slot = convertRotationCached[X.rotation, f]
if X.visualMeshes[slot] is null: return false
m = X.faceInfo[slot]
if m == None or m == Transparent:
    return true                      # owner decorations pass, no neighbour input
N = neighbour(X, f)
if m == OwnFaces:
    gate = isFullSolidCube(N) or
           (N.shape.getFacesDrawnFullBitfield(N.bv) & (1 << OppositeFace(f))) != 0
    return gate and X.shape.isRenderFace(X.bv, f, N.bv)
# Part, Full, Remove, Continuous, RemoveIfAny, HideIfSame
if (N.shape.getFacesDrawnFullBitfield(N.bv) & bit(opposite(f))) != 0:
    return false                     # neighbour claims the mating face as Full
return X.shape.isRenderFace(X.bv, f, N.bv)
```

`isRenderFace` for the culling modes is the table above; the inputs it reads are
X's block, rotation and slot mode, and N's block type, shape (`ShapeName`,
`MeshIndex`, class), rotation and the rotated mating slot. A full solid cube
neighbour is the mask-255 case and culls every face of X handled by the
neighbour-driven pass (`Part`, `Full`, `Remove`, `Continuous`, `RemoveIfAny`,
`HideIfSame`); it does **not** cull X's `None` or `Transparent` faces, which the
decorations pass emits unconditionally, and it is a gate pass for `OwnFaces`.

The decision is per owner, not per boundary: the plane between two shaped cells
can carry X's face (emitted by N's pass) and N's face (emitted by X's pass).
Neither cell "wins", and two coincident faces with opposite winding are normal
output; backface culling makes them invisible from outside. The gate applies in
both directions: X's `Part`/`Full`/... face is suppressed when N marks its
mating face Full, and N's face is suppressed when X does, which is how two Full
faces of the same material meet without interior geometry.

## 5. BlockFace and BlockFaceFlags

`BlockFace` enumerates `Top=0, Bottom=1, North=2, West=3, South=4, East=5,
Middle=6, None=255`. `BlockFaceFlag` is the bitmask twin: `Top=1, Bottom=2,
North=4, West=8, South=16, East=32`, with composites `All`/`Solid=63` and
`Axials=60`.

**Hit-face resolution (`GameUtils.GetBlockFaceFromHitInfo`, IL=385):** the
raycast-hit-to-face mapping: with a readable `MeshCollider` it fetches the
mesh vertices/triangles, computes the face center and the un-normalized
cross-product normal from the hit triangle, then shifts the three vertices
into block-local space (wrapping each axis by +/-16 across chunk borders,
accounting for multiblock parents), and for a `BlockShapeNew` block
rotates the vertices back by the inverse of `shape.GetRotation` before
`GetBlockFaceFromColliderTriangle` picks the face (255 = none). This is
the face the placement/`GetRotatedBlockFace` flows consume.

`BlockFaceFlags` is a static helper: face-to-offset vectors, opposite faces,
nearest-face-for-direction, yaw-for-face, and string (de)serialization via a
face character table. The server-relevant core is `RotateFlags(mask, rotation)`:
each of the six face bits is shifted through a `faceRotShiftValues[rotation * 6
+ face]` lookup so a per-face mask follows the block's rotation. `None`, `All`,
and rotations above 23 pass through unchanged (the free 45-degree band does not
remap faces). Its callers pin down what the masks are for: the **water flow
mask** (`BlockValue.rotatedWaterFlowMask`, `Chunk.SetBlockRaw`,
`WaterDataHandle.InitializeFromChunk`, `MeshGenerator.FacePermitsFlow`) and the
parsed cover/water masks from `StringParsers.ParseWaterFlowMask` /
`ParseCoverFaceMask`. `BlockFaces.RotateFace` does the same job geometrically:
face -> unit normal -> rotate by `BlockShapeNew.GetRotationStatic(rotation)` ->
rebucket to the nearest face.

## 6. BlockEntityData

`BlockEntityData` is the plain record that represents "this voxel has a spawned
GameObject": fields `blockValue`, `pos`, `transform`, `bHasTransform`,
`renderers` (+ lazy `GetRenderers`), a shared `MaterialPropertyBlock`, and a
temperature flag. It is created by `BlockShapeModelEntity` (and by door/model
block code paths), stored per chunk via `Chunk.AddEntityBlockStub`, and passed
back through `BlockShape.OnBlockEntityTransformBefore/AfterActivated` when the
engine activates the transform (the *after* hook is also where ground-align
registration happens via `ChunkManager.AddGroundAlignBlock`). On a dedicated
server the renderer/material half stays inert; the record is still the handle
that ties a cell to its stub and lets shape code find/destroy it.

## 7. The BlockTrigger system

### 7.1 Data model

A `BlockTrigger` is **wiring metadata for one voxel inside a POI**, stored per
chunk in a `DictionaryList<Vector3i, BlockTrigger>` (`Chunk.GetBlockTriggers`,
`GetBlockTrigger(localPos)`, `Add/RemoveBlockTrigger`), not inside the
`BlockValue` word. Fields:

| Field | Meaning |
|---|---|
| `LocalChunkPos`, `chunkKey`, `chunk` | position; `ToWorldPos()` = chunk origin (x*16, y*256, z*16) + local |
| `TriggersIndices : List<byte>` | channels this block **fires** when activated |
| `TriggeredByIndices : List<byte>` | channels this block **listens** on |
| `TriggeredValues : List<byte>` | channels currently toggled on (latched inputs) |
| `UseOrForMultipleTriggers` | OR vs AND combination of listened channels |

**Registry accessors (V3.2.0 b9):** `Chunk.AddBlockTrigger(td)` (IL=10)
stores into `triggerData` keyed by `LocalChunkPos` and marks `isModified`;
`GetBlockTriggers()` (IL=3) returns the `DictionaryList`; `GetBlockTrigger(pos)`
(IL=9) is the `triggerData.dict` `TryGetValue` (null when absent).
`BlockTrigger.HasAnyTriggers()` (IL=6) is `TriggersIndices.Count > 0` - the
gate in `TriggerManager.TriggerBlocks`.
| `NeedsTriggered : TriggeredStates` | `NotTriggered=0 / NeedsTriggered=1 / HasTriggered=2` deferred-fire latch |
| `ExcludeIcon`, `Unlock`, `TriggerDataOwner` | editor icon suppression, unlock flag, owning `PrefabTriggerData` |

Channel indices are bytes; the prefab editor presents them as trigger layers.

Persistence: triggers are authored into prefabs (`Prefab.readTriggerData` /
`writeTriggerData`), copied into world chunks when a POI is stamped
(`Prefab.CopyIntoRPC`, `CopyIntoLocal`, `CopyBlocksIntoChunkNoEntities`), and
saved with the chunk (`Chunk.read` / `Chunk.write` call `BlockTrigger.Read` /
`Write`; the record is versioned, current writer emits version 5). During
`Prefab.CopyIntoLocal` each trigger also gets
`Block.OnTriggerAddedFromPrefab`, which lets the block normalize its word (for
example `BlockActivateSwitch` sets meta bit 0 to "on" only when the trigger has
no `TriggeredBy` wiring, then `World.SetBlock`s the result).

**`.tts` layout (pinned from IL).** `Prefab.readTriggerData(PooledBinaryReader)`
(IL=102, `Prefab.il.txt`) reads the section after the block payload:

```
i16 count
repeat count times:
  i16 length
  Vector3i pos                       StreamUtils.ReadVector3i
  byte[length] body                  copied to a sub-reader, then BlockTrigger.Read
```

A trigger whose cell is loaded and whose block does **not**
`AllowBlockTriggers` is dropped (IL_00A3-IL_00D2): the file may carry wiring on a
block class that cannot use it, and the reader filters rather than trusts. Each
accepted trigger joins `Prefab.triggerData` keyed by `LocalChunkPos` and goes
through `HandleAddingTriggerLayers`.

**`BlockTrigger.Read` (IL=100, `BlockTrigger.il.txt`)** is the body, versioned
by its own `u16` header (`Write` IL=93 always emits version 5):

| Bytes | Field | Present |
|---|---|---|
| `u16` | `currentVersion` | always |
| `u8` | `NeedsTriggered` (`TriggeredStates`) | version >= 2 |
| `u8 n`, `n x u8` | `TriggersIndices` | always |
| `u8 n`, `n x u8` | `TriggeredByIndices` | always |
| `u8 n`, `n x u8` | `TriggeredValues` | always |
| `bool` | `ExcludeIcon` | version >= 3 |
| `bool` | `UseOrForMultipleTriggers` | version >= 4 |
| `bool` | `Unlock` | version >= 5 |

Channel indices and counts are one byte each, so a cell fires or listens on at
most 255 layers. The world chunk save writes the same record, which is why the
chunk format carries a `TriggerVolumeWorldStateSaveVersion` of its own.

**Reaching the section.** `Prefab.loadBlockData` (IL=111) is the whole payload:
four magic chars, `u32 version`, `readBlockData` (IL=665), `readTileEntities`
(IL=108), `readTriggerData` (IL=102), then the separate `.ins` file. There are no
length prefixes between the three, so a consumer that wants the triggers has to
walk the block payload to the byte. `readBlockData` reads the size, the cell
array, the density cells, the damage values and then two `SimpleBitStream`s with
their bodies; `SimpleBitStream.Write/Read` (IL=33/24) are `i32 byteCount` and that
many bytes, with the flags packed least-significant bit first, and each set bit
means one `TextureFullArray.Read` or `WaterValue` body follows. The version gates
in `readBlockData` change which of those streams exist, so the walk is
version-specific and the method is the reference.

### 7.2 Runtime registration

`World.triggerManager` (a `TriggerManager`) keys everything by POI:
`PrefabDataDict : Dictionary<PrefabInstance, PrefabTriggerData>`. When a player
ticks inside a POI (`EntityPlayer.PrefabTick` -> `AddPrefabData`), the
`PrefabTriggerData` scans the POI's occupied chunks and indexes every
`BlockTrigger` into `TriggeredByDictionary : channel -> List<BlockTrigger>`
(listeners), plus `TriggeredByVolumes : channel -> List<SleeperVolume>` for
sleeper volumes that listen on channels, and refreshes all triggers
(`BlockTrigger.Refresh` -> `Block.OnTriggerRefresh`).

### 7.3 Firing

```mermaid
flowchart TD
  ACT["client activates block<br/>Block.OnBlockActivated"] --> HT[Block.HandleTrigger]
  HT -->|IsClient| NP["NetPackageBlockTrigger<br/>(ToServer only)"]
  NP --> PP[ProcessPackage: re-enter<br/>Block.HandleTrigger on server]
  HT -->|server| GT["Chunk.GetBlockTrigger(pos)"]
  TV["TriggerVolume.Touch<br/>(player enters volume)"] --> TB
  GT --> TB["TriggerManager.TriggerBlocks"]
  TB --> PT["PrefabTriggerData.Trigger(player, source)"]
  PT -->|"for each channel in source.TriggersIndices"| L["TriggeredByDictionary[channel]<br/>each listener BlockTrigger.OnTriggered"]
  PT -->|same channels| SV["SleeperVolume.OnTriggered"]
  L --> BC["collected List&lt;BlockChangeInfo&gt;"]
  BC --> UB["UpdateBlocks -> World.SetBlocksRPC<br/>(committed + replicated)"]
```

**`TriggerManager.TriggerBlocks` dispatch (V3.2.0 b9):** the block-trigger
overload (IL=17) early-outs on `!trigger.HasAnyTriggers()`, then routes
`PrefabDataDict[instance].Trigger(player, trigger)`. The `TriggerVolume`
overload (IL=27) gates the same way, warns
`Cannot do {0} for TriggerVolume at {1}. No prefab instance assigned` for a
null instance, and otherwise routes
`PrefabDataDict[instance].Trigger(player, volume)`.

**`Block.HandleTrigger(player, world, pos, bv)` (IL=41)** is the server-side
entry: a client forwards `NetPackageBlockTrigger.Setup(pos, bv)`; the server
resolves `chunk.GetBlockTrigger(world.toBlock(pos))` and, when a trigger
exists and the player is valid, calls
`world.triggerManager.TriggerBlocks(player, player.prefab, trigger)`.

**`PrefabTriggerData.Trigger` fan-out (V3.2.0 b9):** all three overloads -
`(player, Byte index)` (IL=63), `(player, BlockTrigger source)` (IL=85), and
`(player, TriggerVolume volume)` (IL=90) - share one shape: for each fired
channel (the byte, the source's `TriggersIndices`, or the volume's), every
listener in `TriggeredByDictionary[channel]` gets
`BlockTrigger.OnTriggered(player, world, channel, changes, source)` (source
null for the byte/volume overloads), and every
`TriggeredByVolumes[channel]` sleeper gets
`SleeperVolume.OnTriggered(player, world, channel)` (only when the player is
valid); when the collected `BlockChangeInfo` list is non-empty,
`UpdateBlocks(changes)` commits + replicates. Support plumbing:
`set_NeedsTriggerUpdate(true)` (IL=26) registers the POI on the manager's
update list with a **3**-second timer (`HandleNeedTriggers` IL=33 then fires
triggers whose `NeedsTriggered == 1`, marking them 2);
`RefreshTriggers` / `RefreshTriggersForQuest(tags)` / `ResetTriggers`
(all IL=22) walk the `Triggers` list calling `BlockTrigger.Refresh` (with
`FastTags.none` or the quest tags) or zeroing `NeedsTriggered`;

**Manager list plumbing (`TriggerManager`):** `AddToUpdateList(data)`
(IL=10) dedupe-adds a `PrefabTriggerData` to the `UpdateList`;
`RemoveFromUpdateList` (IL=11 by data, IL=26 by `PrefabInstance`) removes
it (the instance overload sweeps backwards matching `PrefabInstance`);
`GetTriggerLayers` (IL=71) unions every data's `TriggeredLayers` +
`TriggeredByLayers` across `PrefabDataDict` (the editor layer list);
`HandleNavObjects(enabled)` (IL=25) calls
`SetupTriggerTestNavObjects` / `RemoveTriggerTestNavObjects` on every
data; `RemovePrefabData(instance)` (IL=16) removes the trigger-test nav
objects and the dict entry - the POI-teardown path.
`AddTriggeredBy(volume)` (IL=34) indexes a sleeper volume under each of its
`TriggeredByIndices` channels.

**`BlockTrigger.OnTriggered(player, world, index, changes, triggeredBy)`
(IL=27)** is the listener callback: it latches the fired channel
(`SetTriggeredValueFlag((byte)index)`), then `CheckIsTriggered()` combines the
latched channels (OR or AND per `UseOrForMultipleTriggers`); only when the
combination fires does it run
`chunk.GetBlock(LocalChunkPos).Block.OnTriggered(player, world, ToWorldPos(),
bv, changes, triggeredBy)` and then clear `TriggeredValues`.
`BlockTriggerDowngrade.OnTriggered` (IL=15) adds `HandleDowngrade` (the block
downgrades itself).

**`BlockTrigger.CheckIsTriggered()` (IL=59)** implements the channel
combination: in OR mode (`UseOrForMultipleTriggers`) it is true when **any**
`TriggeredByIndices` channel sits in `TriggeredValues`; in AND mode it is true
only when **all** of them do.

**Per-block `OnTriggered` behaviors (V3.2.0 b9, all call the empty base
IL=1 first):** `BlockActivateSwitch` (IL=24) toggles `meta` (`(meta & ~2) |
1`); `BlockGameEvent` (IL=60) requires the game event's target type to be
**Block** (else error log), runs
`GameEventManager.HandleAction(onTriggeredEvent, player, ...)` and, with
`destroyOnEvent`, `DamageBlock(MaxDamage - damage, ...)`; `BlockHazard`
(IL=49) toggles the hazard state with Start/StopSound at the block center;
`BlockLight` (IL=26) toggles the light (`SetLightState(world, pos, bv,
!IsLightOn)`); `BlockTrapDoor` (IL=26) destroys itself
(`DamageBlock(MaxDamage - damage)`); `BlockTriggerDowngrade` (IL=15) adds
`HandleDowngrade`; `BlockCompositeTileEntity` (IL=53) delegates into the
composite tile-entity modules. Every mutating variant appends a
`BlockChangeInfo` for the block position.

**Shared state bit:** `BlockHazard.IsHazardOn(world, pos, bv)` (IL=29, with
multiblock child-to-parent recursion) and `BlockLight.IsLightOn` both test
`(meta & 2) != 0`, and `BlockHazard.SetHazardState` (IL=15) / 
`BlockLight.SetLightState` both write `(meta & ~3) | (isOn ? 2 : 0)` - the
trigger, light, and hazard states all live in meta bit 1.

`BlockTrigger.OnTriggered(player, world, channel, changes, source)` is the
receiver-side state machine:

```mermaid
stateDiagram-v2
  [*] --> Latched: SetTriggeredValueFlag(channel)<br/>toggles channel in TriggeredValues
  Latched --> Fired: CheckIsTriggered() true
  Latched --> Waiting: CheckIsTriggered() false
  Fired --> [*]: Block.OnTriggered(...)<br/>then TriggeredValues.Clear()
  Waiting --> Latched: next pulse on any channel
```

- `SetTriggeredValueFlag` **toggles**: a second pulse on the same channel
  un-latches it (a switch flipped back off).
- `CheckIsTriggered` in AND mode (default) requires every `TriggeredByIndices`
  channel to be present in `TriggeredValues`. In OR mode
  (`UseOrForMultipleTriggers`) the IL returns triggered as soon as at least one
  listened channel is *absent*, which for two-plus wired switches means any
  single pulse fires (the other channels are still off); read literally it also
  means a single-channel OR trigger fires on the *release* toggle. Documented
  as observed; the semantics are only sane for the multi-switch case the flag
  name implies.
- On fire, the block at the trigger's cell gets `Block.OnTriggered` and the
  latch clears, so wiring is re-armable.

Block-side consumers opt in with `AllowBlockTriggers` (base returns false):
`BlockActivate`, `BlockActivateSingle`, `BlockActivateSwitch`,
`BlockQuestActivate`, `BlockGameEvent`, `BlockHazard`, `BlockLight`,
`BlockTrapDoor`, `BlockTriggerDowngrade`, `BlockCompositeTileEntity`.
Representative `OnTriggered` overrides:

| Block | Reaction to a fired trigger |
|---|---|
| `BlockActivateSwitch` | sets meta bit 0 ("on") and appends a `BlockChangeInfo` |
| `BlockGameEvent` | fires its `onTriggeredEvent` through `GameEventManager` (target type must be `Block`, see [`game-events.md`](../content/game-events.md)) |
| `BlockTriggerDowngrade` | `HandleDowngrade`: swap to the `DowngradeBlock` via the placeholder map, preserve rotation, copy paint faces with `SetBlockTextureServer`, `SpawnDowngradeFX`, emit `BlockChangeInfo` (density-aware for terrain) |
| `BlockHazard` / `BlockLight` / `BlockTrapDoor` | arm/toggle their meta state the same `BlockChangeInfo` way |

All changes are batched and committed once per firing via
`World.SetBlocksRPC`, so a single lever flip that opens three doors is one
replicated block-change list.

### 7.4 Deferred and reset paths

- **Deferred fire:** triggers saved with `NeedsTriggered=1` (used by the quest
  reset flow) are fired by the manager, not a player. `RefreshTriggers` puts
  the `PrefabTriggerData` on the manager's update list with a 3-second timer
  (`needsTriggerTimer`); `TriggerManager.Update` (ticked from
  `GameManager.gmUpdate`, see [`loop-gmupdate.md`](../loop/loop-gmupdate.md)) counts it
  down and `HandleNeedTriggers` calls `Trigger(null, blockTrigger)` for each,
  marking them `HasTriggered`. `Block.OnTriggered` implementations therefore
  tolerate a null player.
- **POI reset:** `World.ResetPOIS` and
  `QuestGeneratorController.SetGeneratorState` ->
  `PrefabInstance.RefreshTriggersInContainingPoi` ->
  `TriggerManager.RefreshTriggers`: reset all `NeedsTriggered` states, re-run
  `Block.OnTriggerRefresh` per trigger (e.g. `BlockActivateSwitch` re-derives
  its on/off meta from generator/switch power via the `CheckPowerState`
  coroutine; `BlockQuestActivate` schedules `resetTriggerLater`), then process
  deferred fires.
- **Scripted:** `MinScript.Tick` can pulse a raw channel via
  `TriggerManager.Trigger(player, prefab, byte)` (the MinEvent side, see
  [`minevents.md`](../content/minevents.md)); the GameEvent actions named
  `ActionBlockTriggerFall` / `ActionBlockTriggerMines` are unrelated to this
  system despite the name (they belong to [`game-events.md`](../content/game-events.md)).

## 8. Out of scope (client / editor)

Reached in the assembly but not part of dedicated gameplay, listed for
completeness: the `BlockTool*` creative/editor tools (`BlockToolSelection` and
friends), `XUiC_TriggerProperties` (the in-game prefab editor UI that edits
`TriggersIndices` / `TriggeredByIndices` and calls `BlockTrigger.TriggerUpdated`
-> `Block.OnTriggerChanged`, both no-ops on the base class),
`PrefabEditModeManager.HighlightBlockTriggers`, `ConsoleCmdPlaceBlockShapes`
(dev shape-gallery command), `CoverClippingTool.BlockShapeInfo`, and the
`NGuiWdwDebugPanels` face-debug readout.

## Related docs

| Doc | Role |
|---|---|
| [`blocks.md`](../world/blocks.md) | `BlockValue` word (rotation bits), `Block` flyweight and lifecycle hooks that forward to the shape |
| [`light-mesh-water.md`](../world/light-mesh-water.md) | The mesh/water pipeline that consumes `renderFull`/`renderFace` and the flow masks |
| [`world-chunks.md`](../world/world-chunks.md) | Chunk storage the trigger dictionary and entity block stubs live in |
| [`save-region.md`](../world/save-region.md) | Chunk read/write that persists `BlockTrigger` records |
| [`spawning.md`](../gameplay/spawning.md) | Sleeper volumes that listen on trigger channels |
| [`quests-challenges.md`](../content/quests-challenges.md) | Quest reset flow that drives `RefreshTriggers` / `NeedsTriggered` |
| [`game-events.md`](../content/game-events.md) | `BlockGameEvent.OnTriggered` target; the unrelated `ActionBlockTrigger*` actions |
| [`loop-gmupdate.md`](../loop/loop-gmupdate.md) | Ticks `TriggerManager.Update` |
| [`protocol-packages.md`](../network/protocol-packages.md) | `NetPackageBlockTrigger` framing (ToServer only) |
| [`re-methodology.md`](../meta/re-methodology.md) | How this was reversed |

## Changelog

- **2026-12-01:** Added §4.2, the `BlockShapeNew` part-name and face-mode rule: the LOD0 `<face>_<mode>` encoding (B/E/M/N/S/T/W, P/F/A/G/Y/O/H/T), the nine `EnumFaceOcclusionInfo` values with the `isRenderFace` answer per mode, `getFacesDrawnFullBitfield` (only Full parts set a bit), the `MeshGenerator.CreateMesh` / `DrawSide` / `renderDecorations` decision chain, and the algorithm a reimplementation follows. Corrected the block mesher identity: `MeshGeneratorMC2` is the terrain mesher and delegates to `MeshGenerator` at IL_000C. Worked example over the shipped `rampIncline`, `rampInclineOutsideCnr`, `rampOutsideCornerFull` and `ramp` parts at rotation 3. The None top/None hip contradiction resolves as a null slot, not a mode gate.
- **2026-08-11:** Trigger leaves IL re-verified: GetTriggerLayers IL=71, HandleNavObjects IL=25, RemovePrefabData IL=16, AddTriggeredBy IL=34, BlockTrigger.OnTriggered IL=27 / CheckIsTriggered IL=59, BlockTriggerDowngrade.OnTriggered IL=15, per-block OnTriggered: ActivateSwitch IL=24, GameEvent IL=60, Hazard IL=49, Light IL=26, TrapDoor IL=26, Downgrade IL=15, Composite IL=53, BlockHazard.IsHazardOn IL=29 / SetHazardState IL=15 (exact).
- **2026-08-11:** Collision/sight IL re-verified: get_IsCollideMovement IL=7, IsMovementBlocked IL=70/90/94, FrontSidesFromPosition IL=70, BlockPoweredDoor IL=66, BlockCompositeTileEntity IL=44, IsSeeThrough IL=61 (Door IL=63, Composite IL=42), intersectRayWithBlock IL=45, Max/MinStepHeight IL=46/9, GetBlockFaceFromHitInfo IL=385 (exact).
- **2026-08-11:** Trigger IL re-verified: Chunk.AddBlockTrigger IL=10, GetBlockTriggers IL=3, GetBlockTrigger IL=9, HasAnyTriggers IL=6, TriggerBlocks IL=17/27, HandleTrigger IL=41, PrefabTriggerData.Trigger IL=63/85/90, set_NeedsTriggerUpdate IL=26, HandleNeedTriggers IL=33, RefreshTriggers/RefreshTriggersForQuest/ResetTriggers IL=22, AddToUpdateList IL=10, RemoveFromUpdateList IL=11/26 (exact).
- **2026-08-10:** Movement-block IL sizes re-verified: Block.get_IsCollideMovement
  IL=7, BlockShape.IsMovementBlocked IL=7, Block.IsMovementBlocked(BlockFaceFlag)
  IL=90, Block.IsMovementBlocked(Vector3) IL=94 (all exact).
- **2026-08-08:** Named IncrementalHashExtensions.AppendDataNoAlloc in the collision-hash path.
- **2026-08-08:** Sight contract: Block.IsSeeThrough (IL=61) multiblock parent
  resolution + !IsCollideSight && !IsWater; BlockPoweredDoor (IL=63)
  IsDoorOpen(meta); BlockCompositeTileEntity (IL=42) module AND; consumed by
  Voxel.raycastNew / GetNextBlockHit; Block.intersectRayWithBlock (IL=45)
  GetCollisionAABB + Bounds.IntersectRay. Dead step-height helpers: MaxStepHeight
  / MinStepHeight (IL=46 + IL=9) aggregate GetStepHeight over
  FrontSidesFromPosition faces, no external callers on b9 (Xref).
- **2026-08-07:** BlockHazard state: IsHazardOn (IL=29) multiblock recursion +
  meta & 2; SetHazardState (IL=15) same bit-1 pattern - trigger/light/hazard
  share meta bit 1.
- **2026-08-07:** Per-block OnTriggered family: switch meta toggle (IL=24),
  game event + destroyOnEvent (IL=60), hazard toggle + sounds (IL=49), light
  toggle (IL=26), trapdoor destroy (IL=26), downgrade (IL=15), composite TE.
- **2026-08-07:** BlockTrigger.CheckIsTriggered (IL=59): OR = any channel
  latched, AND = all channels latched.
- **2026-08-07:** BlockTrigger.OnTriggered (IL=27): channel latch +
  CheckIsTriggered combination gate + block callback + latch reset;
  BlockTriggerDowngrade adds HandleDowngrade.
- **2026-08-07:** PrefabTriggerData.Trigger fan-out (IL=63/85/90): channel
  listeners + sleeper volumes, UpdateBlocks on changes; needs-trigger update
  list (3 s timer), Refresh/RefreshForQuest/Reset (IL=22), AddTriggeredBy
  (IL=34) volume indexing.
- **2026-08-07:** BlockTrigger.HasAnyTriggers (IL=6) = TriggersIndices.Count > 0
  - the TriggerBlocks gate.
- **2026-08-07:** Block.HandleTrigger (IL=41): client -> NetPackageBlockTrigger,
  server resolves chunk trigger + TriggerBlocks(player, player.prefab, trigger).
- **2026-08-07:** TriggerManager.TriggerBlocks dispatch (IL=17/27):
  HasAnyTriggers gate + PrefabDataDict route; volume variant null-instance
  warning.
- **2026-08-07:** BlockTrigger registry accessors: AddBlockTrigger (IL=10)
  Set + isModified, GetBlockTriggers (IL=3), GetBlockTrigger (IL=9)
  TryGetValue.
- **2026-08-07:** BlockFaceFlags.FrontSidesFromPosition (IL=70): entity
  relative to block cell sets face bits (low x=8/y=2/z=16, high x=32/y=1/z=4).
- **2026-08-07:** Block.IsMovementBlocked dispatch: multiblock child->parent
  resolve, BlocksMovement byte short-circuit vs shape deferral, sides/entity
  overloads (AND/OR), per-block overrides (liquids/mines/stairs/spikes/door/
  composite TE physical-capabilities modules).
- **2026-08-07:** Block.get_IsCollideMovement (IL=7) = (BlockingType & 2) != 0 -
  the flag behind the GetStepHeight / IsMovementBlocked defaults.
- **2026-07-24:** Initial reversal: shape factory and rotation-band model
  (Cube/RotatedAbstract 4-state bands, BlockShapeNew 24+4 lookup tables,
  billboard 20-degree rotations), collision/step-height contract and AI
  consumers, full shape subclass catalog, `BlockFaceFlags.RotateFlags` water
  flow/cover mask math, `BlockEntityData` stub record, and the complete
  `BlockTrigger` system (chunk storage, prefab persistence v5,
  `TriggerManager`/`PrefabTriggerData` channel fan-out, toggle-latch AND/OR
  firing semantics, deferred `NeedsTriggered` timer, POI reset path, consumer
  block table).
