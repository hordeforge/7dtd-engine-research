# Controller input on the V3.4.0 PC client

**Hub:** [Gameplay systems](../INDEX.md#gameplay-systems-docsgameplay).
**Evidence grade: IL-confirmed.** Read from the V3.4.0 (b10) PC reference client
paired with dedicated build 26310339. The client Assembly-CSharp SHA-256 is
`fceec27300ffd3a1f97b097e43b60f3b07597f441e7ecbc6e1b59eebb234c705`.
The client has since auto-updated to V3.5.0 b16 (build `27246757`, `Assembly-CSharp.dll` sha256 `fc9a4c122c3b7fadd16f8337df67f39877eb6d55eeab9ac6fe2c1e372000751f`, 12038144 bytes); these method names were not
re-verified on V3.5.0.
The method names below are the verification points. Timing and response have
no hardware-run evidence here. See the [client surface](../meta/client-side-surface.md)
for the controller types and the [preference inventory](../inventories/gamestats-gameprefs.md)
for their preference IDs.

## Physical controls

InControl names the four face buttons Action1 (south), Action2 (east), Action3
(west), and Action4 (north). The game uses separate action sets for on foot,
vehicle, UI and permanent actions. The table summarizes the ordinary PC
controller assignments, omitting debug actions and alternative device names for
the same physical control. Sources are each action set's
`CreateDefaultJoystickBindings` and `CreateActions`.

| Control | On foot | Vehicle | UI |
|---|---|---|---|
| South | Jump | Hop | Submit |
| East | Toggle crouch | Inventory | Cancel |
| West | Reload | Brake | Half stack |
| North | Activate | Activate | Inspect |
| Left stick click | Run | | Left stick action |
| Right stick click | Camera function | Toggle steering mode | Right stick action |
| Left bumper | Previous toolbelt slot | Horn | Previous window page |
| Right bumper | Next toolbelt slot | Turbo | Next window page |
| Left trigger | Secondary | Reverse | Previous category |
| Right trigger | Primary | Forward | Next category |
| D-pad left | Swap slot | Headlight | Navigation left and hotkey |
| D-pad right | | | Navigation right and hotkey |
| D-pad up | Inventory | Scroll up | Navigation up and hotkey |
| D-pad down | Quick menu | Scroll down | Navigation down and hotkey |
| Start / Menu | Menu | Menu | Apply |
| Back / View / touchpad button | Scoreboard | Scoreboard | Back |

`PlayerActionsLocal.ConfigureJoystickLayout` maps the horizontal and vertical
axis of each logical vector independently. Each negative direction is bound to
the opposite direction on the same physical stick.

| Layout index and name | Strafe | Forward | Yaw | Pitch |
|---|---|---|---|---|
| 0 Standard | LX | LY | RX | RY |
| 1 Southpaw | RX | RY | LX | LY |
| 2 Legacy | RX | LY | LX | RY |
| 3 Legacy Southpaw | LX | RY | RX | LY |

The vehicle set steers with the left stick and looks with the right stick. Its
longitudinal axis combines the triggers as forward minus reverse. The UI set
uses the left stick for cursor directions and the right stick for camera
directions and vertical scrolling. D-pad navigation is a separate action set
within the UI bindings.

## Deadzones and timing

`PlayerMoveController.UpdateControlsOptions` passes **look** then **move** preference
to `PlayerActionsLocal.SetDeadzones`. `UpdateDeadzones` assigns them to the
physical **left** then **right** stick respectively, independently of layout.
Both defaults are 0.10. `InControl.TwoAxisInputControl` defaults to the
circular deadzone. `InControl.DeadZone.Circular` preserves direction, gives
zero below the lower radius, and remaps the remaining radius linearly up to
the upper radius, 1 by default. A magnitude below 0.00001 is treated as zero.
Primary and secondary actions set their press threshold to 0.25.

`InControl.OneAxisInputControl.Commit` clocks repeats in unscaled real time.
A press starts the first-delay timer. An update at or after its deadline emits
one repeat and schedules the next deadline from that update. Release clears
the timer. The first delay defaults to 0.8 s and the subsequent delay to
0.1 s. Activate, reload and flashlight specify a 0.3 s first delay through
their action builders. A consumer can use the press, release, held state or
repeat separately. For example, `PlayerMoveController` checks activate,
reload and toolbelt step on their press edge.

## Controller options

`GamePrefs` declares controller input enabled, Standard layout, horizontal
and vertical sensitivities of 0.35 and 0.25, normal pitch, acceleration of 4,
zoom sensitivity of 0.5, vehicle sensitivity of 1, and hold-to-aim as the PC
defaults. Sprint lock defaults to Toggle, index 1. The short sprint tap window
is 0.2 s and longitudinal movement at magnitude 0.35 cancels autorun.

`XUiC_OptionsController` exposes the deferred sensitivity bounds used by the
menu declaration. Look sensitivities run from 0.05 to 1 and the zoom and
vehicle modifiers from 0.05 to 2. Cursor sensitivity runs from 0.1 to 1.
Other ranges, increments and the visible options come from the XUi
declaration. The generic tab stages preferences for Apply. The binding tabs
build their rows from the action sets, and the layout tab reflects the
selected bindings.

`PlayerMoveController.UpdateLookSensitivity` scales each look sensitivity by
10. The controller rotation branch multiplies by unscaled delta time
capped at 1/30 s and its look delta scale of 100. The acceleration input
integrates half the acceleration preference times stick magnitude and delta
time, capped at the magnitude, and returns to zero at neutral. Zero
acceleration fixes the curve input at 1. The movement controller evaluates an
authored curve at that input, applies the zoom or vehicle modifier, and has
additional FOV and aim-assist terms. The curve's serialized points are outside
this IL finding.
