# Vehicle park, mount and drive lifecycle

Generated from [`data/gameplay/vehicles-drones-turrets-vehicle-mount-drive.json`](../../data/gameplay/vehicles-drones-turrets-vehicle-mount-drive.json). Do not edit.

[Atlas](../../README.md) / [gameplay](README.md) / [7 Days to Die dedicated server](../meta/dedicated-server.md) / [Gameplay slice dispatcher](gameplay-overview.md)

An EntityVehicle parks under PhysicsFixedUpdate, mounts a rider through AttachEntityToSelf, enters Driving when the rider is in seat 0, returns to Mounted when input stops, parks on DriverRemoved, unloads when its chunk unloads and materializes again through VehicleManager.Update, or is destroyed.

[Open in the simulator](https://hordeforge.github.io/7dtd-engine-research/#/m/vehicles-drones-turrets-vehicle-mount-drive)

Reviewed: a second reader compared every transition with the corpus document.

| Kind | Level | States | Transitions | State variable |
| --- | --- | ---: | ---: | --- |
| lifecycle | 2 (Feature) | 5 | 9 |  |

![Vehicle park, mount and drive lifecycle](../../svg/gameplay/vehicles-drones-turrets-vehicle-mount-drive.svg)

```mermaid
stateDiagram-v2
    state "Parked" as s0
    state "Mounted" as s1
    state "Driving" as s2
    state "Unloaded" as s3
    state "Destroyed" as s4
    [*] --> s0
    s0 --> s0: physics-tick
    s0 --> s1: attach-rider
    s1 --> s2: driver-seat
    s2 --> s2: drive-input
    s2 --> s1: input-stop
    s1 --> s0: driver-removed
    s0 --> s3: chunk-unload
    s3 --> s0: chunk-load
    s0 --> s4: removed
    s4 --> [*]
```

## States

| State | Value | Kind | Meaning | Sub-machine |
| --- | --- | --- | --- | --- |
| Parked |  | initial | The vehicle is unoccupied in the world, under physics gravity and sleeping when settled. |  |
| Mounted |  | normal | A rider is attached to a seat; the rider controller is disabled and seat IK targets are active. |  |
| Driving |  | normal | The rider is in the driver seat with hasDriver true and steering drives the wheel motors and brakes. |  |
| Unloaded |  | normal | The vehicle left the world with its chunk area and stored its EntityCreationData in vehiclesUnloaded. |  |
| Destroyed |  | final | The vehicle was removed or destroyed and no longer exists. |  |

## Transitions

| # | From | Event | Guard | To | Meaning | Actions | Calls | Source |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Parked | physics-tick |  | Parked | PhysicsFixedUpdate applies gravity and sleeps the rigidbody once settled while parked. |  | `EntityVehicle::PhysicsFixedUpdate` | [`docs/gameplay/vehicles-drones-turrets.md:215`](../../../docs/gameplay/vehicles-drones-turrets.md#L215) |
| 1 | Parked | attach-rider |  | Mounted | AttachEntityToSelf seats the rider, applies seat pose, disables the rider controller and sets IK targets. |  | `EntityVehicle::AttachEntityToSelf` | [`docs/gameplay/vehicles-drones-turrets.md:216`](../../../docs/gameplay/vehicles-drones-turrets.md#L216) |
| 2 | Mounted | driver-seat |  | Driving | The rider is in the driver seat and hasDriver becomes true. | `hasDriver = 1` |  | [`docs/gameplay/vehicles-drones-turrets.md:217`](../../../docs/gameplay/vehicles-drones-turrets.md#L217) |
| 3 | Driving | drive-input |  | Driving | MoveByAttachedEntity turns steering into wheel motor and brake input while driving. |  | `EntityVehicle::MoveByAttachedEntity` | [`docs/gameplay/vehicles-drones-turrets.md:218`](../../../docs/gameplay/vehicles-drones-turrets.md#L218) |
| 4 | Driving | input-stop |  | Mounted | The driver hands off or stops input and control returns to the mounted state. | `hasDriver = 0` |  | [`docs/gameplay/vehicles-drones-turrets.md:219`](../../../docs/gameplay/vehicles-drones-turrets.md#L219) |
| 5 | Mounted | driver-removed |  | Parked | DriverRemoved runs MountEvent false, clears hasDriver and re-sleeps the vehicle. | `hasDriver = 0` | `EntityVehicle::DriverRemoved` | [`docs/gameplay/vehicles-drones-turrets.md:220`](../../../docs/gameplay/vehicles-drones-turrets.md#L220) |
| 6 | Parked | chunk-unload |  | Unloaded | The chunk area unloads and the vehicle is stored in vehiclesUnloaded as EntityCreationData. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:221`](../../../docs/gameplay/vehicles-drones-turrets.md#L221) |
| 7 | Unloaded | chunk-load |  | Parked | The chunk reloads and VehicleManager.Update materializes the vehicle again. |  | `VehicleManager::Update` | [`docs/gameplay/vehicles-drones-turrets.md:222`](../../../docs/gameplay/vehicles-drones-turrets.md#L222) |
| 8 | Parked | removed |  | Destroyed | The vehicle is removed or destroyed and leaves the lifecycle. |  |  | [`docs/gameplay/vehicles-drones-turrets.md:223`](../../../docs/gameplay/vehicles-drones-turrets.md#L223) |

## Events

| Event | Label | Notes |
| --- | --- | --- |
| `physics-tick` | PhysicsFixedUpdate tick | The vehicle rigidbody runs gravity and sleeps when it settles while parked. |
| `attach-rider` | Rider attached to seat | AttachEntityToSelf attaches a rider entity to a seat slot. |
| `driver-seat` | Rider in driver seat | A rider occupying seat 0 becomes the driver and hasDriver is set. |
| `drive-input` | Driver steering input | The driver sends steering input handled by MoveByAttachedEntity. |
| `input-stop` | Driver input stops | The driver hands off or stops giving input and control returns to the mounted seat state. |
| `driver-removed` | Driver removed | DriverRemoved detaches the driver with MountEvent false and re-sleeps the vehicle. |
| `chunk-unload` | Chunk area unloads | The chunk area unloads and the vehicle is stored in vehiclesUnloaded as EntityCreationData. |
| `chunk-load` | Chunk reloads | The chunk reloads and VehicleManager.Update materializes the vehicle again. |
| `removed` | Vehicle removed or destroyed | The vehicle is removed or destroyed and leaves the lifecycle. |

## Variables

| Variable | Role | Type | Initial | Range or values | Notes |
| --- | --- | --- | ---: | --- | --- |
| `hasDriver` | internal | bool | 0 |  | True while a rider occupies the driver seat and controls the vehicle. |

## Sources

| Function | Evidence | Document |
| --- | --- | --- |
| `EntityVehicle::AttachEntityToSelf` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityVehicle::DriverRemoved` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityVehicle::MoveByAttachedEntity` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `EntityVehicle::PhysicsFixedUpdate` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |
| `VehicleManager::Update` | source | [`docs/gameplay/vehicles-drones-turrets.md`](../../../docs/gameplay/vehicles-drones-turrets.md) |

## Notes

- AttachEntityToSelf locks interaction when no free seats remain and seat 0 sets hasDriver, Vehicle.SetColors, FireEvent(0), SetVehicleDriven and TriggerUpdateEffects.
- DriverRemoved is also called from UpdateAttachment when the attached main entity vanished while hasDriver was true.
