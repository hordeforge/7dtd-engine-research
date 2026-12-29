# Entity movement: MoveHelper chain and physics surface

**Owns:** walker steering, animation displacement, motor collision, gravity and friction.

**Hub:** [`INDEX.md`](../INDEX.md).

For grounded walkers, `MoveHelper` supplies an animation command or a physics
input. The character controller moves the entity using a displacement.
This document also describes the
one-time **setup** that builds that CharacterController: `Entity.InitPostCommon`
-> `AddCharacterController()` constructs the grounding capsule from the model
and drives it through a `KinematicCharacterMotor` (the Kinematic Character
Controller package), not Unity's built-in CC. Animal classes reach the engine's
movement through that motor, so a creature that moves erratically is usually a
motor/capsule interaction rather than a `moveSpeed` override. `verified` from
full-v3.2.0 dumps unless marked.

## CharacterController setup (once, at spawn)

`EntityAlive.Init` -> `InitPostCommon()` -> `AddCharacterController()`
(Entity.il.txt, IL=257) is where the grounding capsule is built and the motor
attached (see [`entity-ai.md`](../entities/entity-ai.md) D8.6c for the init chain):

```text
InitPostCommon()
 └─ AddCharacterController()                     IL=257
     ├─ PhysicsTransform must resolve, else returns (no CC at all)
     ├─ EntityPlayer: read the existing Unity CharacterController
     │   (center/height/radius), wrap it in CharacterControllerUnity,
     │   add ColliderHitCallForward (server side)
     ├─ animal / non-player: read-or-build a CapsuleCollider on the node
     │    - present: center/height/radius from the CapsuleCollider
     │    - absent:  AddComponent<CapsuleCollider> with defaults
     │                center=(0,0.9,0), height=1.8, radius=0.3
     │    - physicsCapsuleCollider set: height = physicsBaseHeight,
     │                center.y = height/2
     │    - an old CharacterController on the node: read its
     │                center/height/radius, Destroy it, warn "{0} has old CC"
     │    - m_characterController = new CharacterControllerKinematic(this)
     ├─ if height > 0: SetSize(center, height, radius) (height/center divided
     │    by physicsHeightScale), store physicsBaseHeight/physicsHeight,
     │    PhysicsSetHeight(height)
     ├─ SetStepOffset(stepHeight)                 (-> motor.MaxStepHeight = step + 0.01)
     ├─ scaledExtent = (radius*lsx, halfHeight*lsy, radius*lsz);
     │    boundingBox = BoundsForMinMax(-scaledExtent, scaledExtent)
     └─ nativeCollider.enabled = false
```

The node must be a **direct child of the model root named `Physics`** and it
must be **active**. `CharacterControllerKinematic` is only constructed when
`PhysicsTransform` resolves, and the motor it adds binds its own
`CapsuleCollider` in Awake: an inactive node defers that Awake forever, so the
capsule is never bound and `SetCapsuleDimensions` NREs on a null `Capsule`. A
generated creature therefore carries an **active** `Physics` node, which is the
real-animal standard (animalDeerStag has an active `Physics` child with a
`CapsuleCollider` at the root).

Because the `Physics` node is active, the stock `GameObjectAnimalAnimation`
avatar controller cannot wrap this model. Its `Awake` (GameObjectAnimalAnimation.il.txt,
IL=61) finds its figure by `GetChild(reverse-first-active)`: it iterates the
model root's children from the last down to the first and takes the first active
one, so an active `Physics` sibling that is the highest-index active child is
picked as the figure, and that child carries no `Animation`. The stock
`Awake` then calls `anim.Play("Idle1")` and caches the `Attack1`/`Attack2`
states. A generated entity therefore drives a mod-owned controller that finds
the figure by name (the writer's `figure` node), not by active-child order.

### The collision capsule does not follow animated bone translation

The stock model has two independent transform branches. `Entity.PhysicsInit`
selects the root's named `Physics` child, and `AddCharacterController`
configures the motor once from that node's capsule. Separately,
`GameObjectAnimalAnimation.Awake` selects the figure child and plays its legacy
`Animation` clips. No instruction in either path recomputes capsule center or
height from a posed `SkinnedMeshRenderer`, and `CharacterControllerKinematic`
subsequently reads size from the motor capsule, not from renderer bounds.

That separation has a concrete diagnostic consequence. A position curve on a
pelvis or body bone changes the visible skin without moving the root-level
collision capsule. Legacy position-curve values are local positions, so a
curve must retain the bone's rest translation and add its bob, dip, or hop to
that value. A zero-based curve on a bone whose rest local Y is `0.60` moves the
whole visible body down about 0.60 m while the collision capsule remains where
it was authored. The resulting entity can spawn, report an enabled renderer,
and collide while its legs are buried in terrain.

Evidence is the paired stock paths above (`Entity::AddCharacterController`,
IL=257; `GameObjectAnimalAnimation::Awake`, IL=61). A 2026-08-31 live-client
probe supplied the complementary rendered measurement: the source mesh AABB
had minimum Y about `-0.02`, while `SkinnedMeshRenderer.BakeMesh` after the
idle clip had minimum Y about `-0.60`. Restoring the clip's `0.60` pelvis
translation is the asset-side correction; moving or enlarging the capsule
would only hide the animation error and misalign collision in other poses.

Ground placement must also use the loaded voxel column. `World.GetHeightAt`
queries the terrain generator and can differ from edited or POI terrain;
`World.GetHeight(int,int)` reads `Chunk.GetHeight`, and stock spawn samplers
start entities at that block Y plus one. A live road-column probe measured
60.05 from the generator but 61 for the loaded standing surface. Reassigning a
spawned entity to the former every update buried it by almost one block even
though its posed skin and capsule bottoms both sat at local Y about -0.02.
See [`terrain-height.md`](../world/terrain-height.md#height-api-inventory-harmony-targets).
That loaded height is still a voxel ceiling. Slopes and partial blocks can have
a lower collider surface inside the occupied cell, so a harness that forces Y
each frame must raycast that surface or it will create invisible one-metre
bumps. Normal engine motion leaves this job to the character motor; the issue
arises when a visual harness teleports the entity to a synthesized Y.

The 2026-08-31 corrected d3d11 run measured this on the same moving entity. At
one road sample, `World.GetHeight + 1` returned 62 while the downward physics
ray hit the surface at 61. Grounding against the hit kept the posed visual
bottom at 61.032 and reported `groundReady=True`; the independent capsule ray
reported `collisionReady=True`. The suite completed `pass=1 fail=0`, and the
looked-at movement was signed off without the previous excessive rise.

### CharacterControllerKinematic (the kinematic motor wrapper)

`CharacterControllerKinematic.ctor` (IL=60) replaces the Unity CC for
non-player entities with the Kinematic Character Controller package:

- `KinematicCharacterSystem.EnsureCreation()`; cache `cs`; set
  `AutoSimulation = false`, `Interpolate = false`.
- `motor = PhysicsTransform.gameObject.AddComponent<KinematicCharacterMotor>()`,
  then configure it:
  - `StepHandling = 2` (StepHandlingMethod),
  - `AllowSteppingWithoutStableGrounding = true`,
  - `InteractiveRigidbodyHandling = false`,
  - `LedgeAndDenivelationHandling = false`,
  - `MaxStableSlopeAngle = 63.8`.
- bridge `cc = new CC()`; `cc.entity = entity`; `cc.motor = motor`;
  `motor.CharacterController = cc`; `motor.ForceUnground(0.1)`.

The size/step accessors all funnel into the motor: `SetSize(center, height,
radius)` -> `motor.SetCapsuleDimensions(radius, height, center.y)`
(`CharacterControllerKinematic::SetSize`, IL=8); `SetHeight(h)` clamps
`h = FastMax(h, radius*2)` then `SetCapsuleDimensions(radius, h, h*0.5)`;
`SetCenter` recomputes from the current radius/height; `SetStepOffset(s)` ->
`motor.MaxStepHeight = s + 0.01`; `GetRadius`/`GetHeight` read the motor's
`Capsule` collider directly.

`Move(dir)` (IL=17) is the per-tick drive: if `dir.y >= 0.011` the motor is
`ForceUnground(0.11)`; `cc.vel = dir / 0.05`; then `Update()` runs `CC.Move()`
and ORs `CollisionFlags.Down` (4) into the flags when
`GroundingStatus.FoundAnyGround` is set. `IsGrounded()` reads `flags & 4`.
`enableOverlapRecovery` throws `NotImplementedException`; `Rotate` is empty;
`SetSkinWidth` is a no-op (`GetSkinWidth` returns 0.08).

An oversized capsule plus the `MoveEntityHeaded` ground-friction lerp can fling
or climb an entity, so capsule dimensions and motor configuration remain a
separate concern from animation pose. The engine reads the capsule off an
**active** `Physics` node and the motor binds that same capsule in its Awake.

## Grounded zombie speed and displacement

**Verified** in the [V3.5.0 b16 client](../meta/coverage.md) (Steam build
`27246757`) using `DumpMethod`. The listed movement bodies also match the
retained V3.4.0 b10 managed dump. The [dedicated change ledger](../inventories/v3.5.0-delta-ledger.md)
records no change to those calculations. The offsets below are method-relative.

The conversion to metres per second starts with the **displacement** sent to
the motor. No fixed multiplier converts a zombie's XML `MoveSpeed` to that
displacement. For an owning, grounded, non-swimming zombie outside a jump,
ragdoll or hit override, the Animator supplies the horizontal step.
`EntityClass::Init` (`IL_064B..0686`) reads `RootMotion` and
`Entity::CopyPropertiesFromEntityClass` (`IL_0012..0018`) copies it. The
client's `entityclasses.xml` enables it through inheritance on every record
whose resolved `Class` is `EntityZombie` or `EntityZombieCop`. The flag
alone cannot prove the active rig produces a nonzero delta.

### Selecting the command

`EntityZombie` derives from `EntityHuman`. Its speed selectors override the
generic `EntityAlive` methods. `EntityAlive::CopyPropertiesFromEntityClass`
(IL=1125, `IL_044C..04BD`) starts `MoveSpeed` at 1. Missing `MoveSpeedNight`
and both missing aggro endpoints inherit the walk value. When the low end
of `MoveSpeedRand` exceeds -1 the spawn rolls once in that range. For aggro
minimums below 1 it adds the roll, floors at 0.1 and caps at the maximum
(`IL_0533..05BE`). This changes the lower endpoint only.

`EntityHuman::GetMoveSpeedAggro` (IL=136) chooses the first applicable
[game preference](../inventories/gamestats-gameprefs.md) in this order
(`IL_0000..006E`).

| Condition | Preference |
|---|---|
| Blood moon | `ZombieBMMove` (75) |
| Feral | `ZombieFeralMove` (74) |
| Dark | `ZombieMoveNight` (73) |
| Biome spawn in a storm outside Pine Forest | `ZombieBMMove` (75) |
| Otherwise | `ZombieMove` (72) |

With a smell target, the index becomes `max(index, AISmellMode - 1)`
(`IL_0070..0090`, preference 282). Each [speed tier](../gameplay/sandbox-options-page.md#5-the-65-value-sets)
selects a factor from the following arrays. `EntityHuman::.cctor` (IL=25)
uses `RuntimeHelpers.InitializeArray`. Each `ldtoken` identifies five
little-endian singles in the managed `FieldRVA` table. The table shows the
decoded factors and the corresponding field store offsets.

| Array | Walk | Jog | Run | Sprint | Nightmare | Token / store |
|---|---:|---:|---:|---:|---:|---|
| `moveSpeeds` | 0 | 0.35 | 0.7 | 1 | 1.35 | `IL_0007 / 0011` |
| `moveRageSpeeds` | 0.75 | 0.8 | 0.9 | 1.15 | 1.7 | `IL_001D / 0027` |
| `moveSuperRageSpeeds` | 0.88 | 0.92 | 1 | 1.2 | 1.7 | `IL_0033 / 003D` |

For `moveSpeedRagePer` at or below zero use the normal factor. Up to and
including 1, linearly blend normal to rage. Above 1 take the super-rage
factor. For the result `k < 1` the command is `minAggro * (1-k) + maxAggro * k`.
For `k >= 1` it is `maxAggro * k`. Apply `moveSpeedPatternScale`, then
`RunSpeed` (passive 134). See `IL_0091..0135`. The pattern starts at scale 1
(`EntityHuman::.ctor`, `IL_0001..0006`). `MoveSpeedPatternTick` (IL=46)
steps through delay/scale pairs. `EntityZombieCop::GetMoveSpeedAggro`
(IL=14) returns zero during the explosion countdown, the upper endpoint
when primed, and otherwise delegates to this selector.

`EntityHuman::GetMoveSpeed` (IL=89, `IL_0001..00C7`) has different priority.
Blood moon uses night speed with passive 133. Otherwise a smell target,
an affected storm or an alert uses the aggro result times 0.85, 0.8 or
0.65 respectively, first match winning. Darkness then uses night speed
with passive 133. Daytime uses walk speed with passive 135.
`IsStormEffected` (IL=22) requires a biome spawn, a known biome other
than Pine Forest and an active storm there.

### From command to animation

1. `EntityMoveHelper::UpdateMoveHelper` (IL=1236) starts the scale at 1
   (`IL_0050..0055`). Turning, blockage, focus and injury can change it
   (`IL_049B..053E`). The active path passes speed, scale, strafe angle and
   climbing state at `IL_0DA7..0DC4`. `EntityAlive::SetMoveForwardWithModifiers`
   (IL=64) uses a yaw-rotated unit forward direction and stores
   `speedModifier = speed * scale`. When the old modifier exceeds 0.2 it
   also rescales pending horizontal root motion by the new/old ratio
   (`IL_0065..00A5`).
2. `EntityAlive::OnUpdateLive` (IL=363, `IL_01A9..01D6`) temporarily
   multiplies `landMovementFactor` (initially 0.1, `.ctor` at `IL_0025`)
   by `GetSpeedModifier()` around `MoveEntityHeaded`. `EntityHuman` delegates
   at `IL_0128` outside its walk-type-21 jump path.
3. **After** the move, the owning root-motion branch of
   `EntityAlive::MoveEntityHeaded` (IL=229, `IL_0163..0217`) computes the
   dry-ground forward target. For a relative unit direction it is
   `direction.z * 2.5 * landMovementFactor`, so straight ahead at unit
   steering scale it is one quarter of the selected command. Directions
   longer than one divide the factor by their magnitude. Above 0.3 immersion
   the factor instead lerps toward `0.01 + (factor - 0.01) * 0.1`, using
   `(immersion - 0.3) * 1.428571`. Swimming uses `5 * landMovementFactor`.
4. With forward smoothing enabled, a target change greater than 0.05
   refreshes the step to `abs(target - speedForward) / 0.18`
   (`IL_021A..0258`). `EntityAlive::Update` (`IL_0015..0079`) moves toward
   the target by step times frame delta. Below or at absolute speed 0.01942
   it uses a starting step of 0.06935714. When the previous absolute speed
   exceeded 0.01942 and the new absolute speed falls inside that band,
   this update writes positive 0.01942.
5. `AvatarZombieController::Update` (IL=197, `IL_0116..01B0`) sends
   `speedForward` to `Forward` (hash assigned in `AvatarController::StaticInit`,
   `IL_00F9..0103`). Without a movement-state override it compares **forward
   squared** in order against aggro minimum squared, walk speed squared
   and 0.001. Strictly exceeding a threshold chooses 3, 2 or 1 respectively,
   otherwise 0. `EntityAlive::SetMovementState` (`IL_0016..005A`) also
   includes the strafe component for the entity's own state.

### From animation to distance

`AvatarRootMotion::OnAnimatorMove` (`IL_0028`) calls
`AvatarController::NotifyAnimatorMove` (`IL_0007`).
`EntityAlive::NotifyRootMotion` (`IL_0002..0012`) adds each
`Animator.deltaPosition` to the accumulator. At `IL_00CD..0130`,
`MoveEntityHeaded` replaces the grounded horizontal motion with that sum,
preserves the previous vertical component by addition, then clears the sum.
`DefaultMoveEntity` skips `Entity::Move` on this grounded root-motion
path (`IL_011C..016B`) and calls `entityCollision(motion)` at `IL_0295`
before horizontal drag (`IL_0300..031E`).

`Entity::entityCollision` (`IL_00EF..0103`) dispatches to `ccEntityCollision`
with a character controller. `ccEntityCollisionStart` applies any slowdown
to the displacement, stores `hitMove` and calls the controller's `Move`
(`IL_0054..00E3`) unless stuck. `CharacterControllerKinematic::Move` divides
the supplied displacement by 0.05 seconds to set `CC.vel` (`IL_0023..002E`).
That is the requested velocity. Travel after collision requires measuring
the resulting positions. The animator state, clip deltas and blending at
a given input are **not decoded** by these methods. See the [live animator
observations](entity-ai.md#addendum-2026-07-23-root-motion-delivery--the-enabled-toggle-wedge).

### Forward blend points and clip speed

**Verified** against the same V3.5.0 b16 client with `unityz show`. The
`ZController` object (`-6455304815483538643`) in
`zombies_assets_entities/zombies/common.bundle` maps each base-layer state
through `m_BlendTreeConstantArray` and `m_AnimationClips` to file 7,
`animations_assets_animations/zombie.bundle`. Bundle names are relative to
`Data/Addressables/Standalone`. Both inputs were read from this build.

The upright trees below have axes `(Strafe, Forward)`. Every point has
`Strafe = 0`. The first three forward coordinates are 0 (idle), 0.01942
(walk) and 0.3375 (run). T2, T3, T6 and T7 repeat their run clip at 0.65
with node `m_Duration` about 0.666667 instead of 1. All six states have
`m_Speed = 1`. Numbers beside the clip indices are the class-74
`m_MuscleClip.m_AverageSpeed.z` measurements, rounded to six decimals.

| State | Walk clip (index) | Forward rate | Run clip (index) | Forward rate |
|---|---|---:|---|---:|
| Fat Walk T1 | `walkForwardFat` (6) | 0.674211 | `runForwardFat` (7) | 2.932089 |
| Fit Walk T2 | `walkForwardFit` (12) | 1.116125 | `runForwardFit` (13) | 4.154221 |
| Twitch Walk T3 | `walkForwardA` (16) | 1.326758 | `runForwardA` (3) | 5.666387 |
| Cripple Walk T5 | `walkForwardB` (20) | 0.825622 | `runForwardC` (21) | 3.440390 |
| Insane Walk T6 | `walkForwardC` (23) | 1.098678 | `runForwardB` (24) | 4.074888 |
| Relax Walk T7 | `walkForward` (2) | 0.515091 | `runForwardA` (3) | 5.666387 |

Crawler Walk T21 has a separate idle and uses clip 9 (`runForward`,
0.529032) at both 0.08 and 0.45. The second moving point has node
`m_Duration = 0.5`.

**Units and limits.** These are authored clip-space rates per second.
For clip 3, `m_StopX.t.z - m_StartX.t.z` is 8.310702 and the clip lasts
1.466667 seconds, consistent with the stored rate. That shortcut fails
on clip 13, where 6.151529 over 1.333333 seconds gives 4.613647. The stored
average is a separate field. None of these rates measures the retargeted
actor on a particular avatar. An interpretation as world metres per second
would assume unit scale, unchanged root projection, known playback speed
and blend weights, and an unobstructed motor. The exact weights, per-avatar
scale and distance after collision remain **not decoded**. The forward
filter and consumption of a previously accumulated animation step explain
why the command and displacement need not change together. The code does
not establish a fixed end-to-end delay.

`EntityMoveHelper_UpdateMoveHelper_il.txt` (deeper-v3.2.0) maps the behavior
half: stuck checks (`ResetStuckCheck`), jump (`StartJump` when blocked up /
`CanEntityJump`), dig (`DigStart`/`DigUpdate`), `CheckAreaBlocked` /
`CheckBlockedUp` / `CheckEntityBlocked` / `CheckWorldBlocked`,
`CalcObstacleSideStep`, `Push`, `CheckForDoorAndOpen`, root-motion gates,
swim strokes, yaw slew (`SeekYaw` / `MoveTowardsAngle`), and 9
`GameRandom::get_RandomFloat` rolls for the stochastic branches.

## Motion integration

For a grounded walker without root motion, `DefaultMoveEntity` passes
`landMovementFactor * (0.163 / friction³)` into `Entity.Move`
(`IL_0135..0166`). The latter (IL=138) handles the horizontal impulse.

1. Zero the direction's y, normalize.
2. `velocity = Clamp(maxVelocity - Max(0, Dot(motion, dir)), 0, _velocity)`
   (`IL_0038..005C` for absolute input, `IL_00EE..0112` for relative).
3. `motion += dir * velocity` (per axis, `ConditionalScalePhysicsAddConstant`).
   The non-absolute variant decomposes dir into transform forward/right/up.

`DefaultMoveEntity` (EntityAlive.il.txt:6101):

1. Default friction factor `0.91` (air).
2. If `onGround`, base `0.546`; for a live `EntityPlayer` on ground, resolve
   the block at the feet (`block = GetBlock(floor(x), floor(bb.min.y), z)`;
   if air or `MaterialBlock.IsGroundCover`, re-read one below), then
   `friction = Clamp(1 - blockMaterial.Friction, 0.01, 1)`.
3. The dry path multiplies horizontal motion by friction after collision.
   Outside an elevator it subtracts `World.Gravity` from vertical motion
   before applying the 0.98 drag (`IL_0300..0355`). The default gravity
   decrement of 0.08 applies to a per-tick displacement (World.il.txt:96).
   A swimming entity uses the separate branch at `IL_029B..02FE`.

Two CharacterController implementations carry the collide-and-slide. An
`EntityPlayer` gets `CharacterControllerUnity` (Unity's CC, read out of the
player prefab and wrapped); a non-player walker gets `CharacterControllerKinematic`
(the KCC motor that drives the capsule off an active `Physics` node, above).
Either way the collider does capsule collide-and-slide against world blocks,
`stepOffset` step-up (zombies climb a full block; the step height is
entity-class data), and ceiling/floor contact. The server's client-visible
output is the entity position per tick, which the client interpolates.

### MoveEntityHeaded motion-lerp (landMovementFactor)

The [animation command](#from-command-to-animation) follows the movement
step. The separate flying helper uses 0.546 for damping on its colliding
path. Its 0.12 and 0.35 speed scales apply to flight, so they cannot
calibrate ground movement.

## Consumed by zdtd (surface parity)

`ecs/systems.zig` `stepToward` + `applyGravity` (2026-08-20):

- Axis-separated collide-and-slide over the block grid via the Game
  `blockSolidAt` hook, with a body capsule ~(radius 0.35, height 1.8) and a
  1 mm inset so a face-tangent body slides along walls instead of gluing.
- Step-up of `step_height` (1.0) before declaring a move blocked.
- Gravity per the stock formula: `vy = (vy + gravity*dt) * 0.98` with
  `gravity = -1.6` blocks/s^2, ground snap onto the first solid cell below.

Not ported (documented gaps): jump, dig-through, swimming strokes, elevator,
entity-to-entity push, door-opening, root-motion gates, and the exact
per-class step height (rules floors are policy, entityclasses collider data
is not in the corpus).
