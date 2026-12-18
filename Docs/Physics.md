# Rig physics and steam

Torrid poses every model by hand in code. Nothing has collision, nothing is a
rigid body, Chaos is never enabled. The rig physics pipeline keeps that rule.
It is an additive, opt-in layer that sits on top of a pose a caller already
set, and a model with no profile is never touched.

## What it does

`UTidePhysics` is the `Mechanics` component on `ATidePawn`
(`Source/Torrid/TidePhysics.h`, `.cpp`). For every bound rig it runs, per frame:

- **Mount sway.** A damped rotary spring on pitch and roll plus a vertical bob,
  driven by the root's measured acceleration (the pendulum rule, tilt = a/g),
  the work gesture (a slow lean) and travel over setts (a faint tremble).
  Fixed 240 Hz substeps, semi-implicit Euler, soft limits, so it is stable at
  any frame rate and deterministic for the benchmark films. The result is
  applied as a rotation and lift of the body relative to its rest pose, and
  only that: the caller's pose is captured and re-captured whenever it changes.
- **Boiler.** Pressure builds with firing and idle gain, leaks, is spent by
  exhaust strokes, and opens a safety valve at `BurstAt` that reseats at
  `BurstTo`, with a kick on the mount when it opens. Pipe temperature follows
  pressure and work, and condensation falls as the pipes cool.
- **Outlets.** Four kinds of port in the root frame (metres, X forward, Z up):
  `vent` breathes with the pressure head, `exhaust` fires on a crank phase or on
  `Pulse()`, `burst` fires when the valve opens, `drip` sheds droplets at the
  condensation rate.
- **Steam.** CPU particles, 96 vapour puffs and 40 drops per rig at most, drawn
  as camera-facing quads in one fixed-size `UProceduralMeshComponent` section
  with the material `/Game/Workshop/Steam/M_Steam` (translucent, lit through
  the translucency volume so it greys in shade, cubic radial falloff from UV
  broken up by world-space noise, vertex alpha, depth fade). The look was tuned
  against the `-ServiceFilm` capture, after the first pass read as flat white
  discs: re-run `Tools/ImportSteam.ps1` after pulling a change to
  `Tools/import_steam.py`. Buoyancy follows heat, a gusting
  west wind and a swirl push the puffs, they grow, cool and thin; drops fall
  under gravity. Nothing is emitted beyond 60 m from the eye.
- **Sound.** Through `UTideAudio`: a positioned hiss loop whose level follows
  the leak and the valve, and `SteamBurst`, `SteamChuff`, `SteamDrip` cues at
  the port positions within 26 m (drips within 11 m). The four clips are
  synthesised in `TidePcm::Synthesize` when no WAV exists under
  `Content/AudioSource`, so no asset or spend is needed; drop a real WAV with
  the same name to replace one.

Everything degrades to the old behaviour: no `Config/TidePhysics.json` or a
malformed one means `Ready()` is false and every `Bind` returns -1; a missing
`M_Steam` means the simulation runs but draws nothing (one warning); the
switches below turn parts off.

## Switches

| Switch | Effect |
| --- | --- |
| `-NoRigPhysics` | Layer off entirely. Bind returns -1. |
| `-NoVapour` | Sway and boiler still run, no particles are emitted. (`-NoSteam` is the existing Steam-platform switch every tool passes, so it is deliberately not used.) |
| `-PhysicsCheck` | Runs `SelfTest()` and exits (not in Shipping). |

## Binding a model

```cpp
// once, after the model is built
int32 Rig=Pawn->Physics->Bind(TEXT("SM_Vey_Sweep"),RootComponent,BodyComponent);
// optional: an outlet only the caller knows
Pawn->Physics->AddPort(Rig,Port);      // TideRig::FPort, root frame, metres
// every frame, after the caller set its own pose
Pawn->Physics->Drive(Rig,{Work,Motion,CrankRadians,bNear});
// a stroke the caller times itself (machines that own their piston cadence)
Pawn->Physics->Pulse(Rig,Strength);
// when the model goes away
Pawn->Physics->Unbind(Rig);
```

A caller that already sets the body's transform every frame should not let the
layer write it a second time: the services hang their whole gear train (hundreds
of hidden link meshes) off the body, and a second write moves every link again.
The first like-for-like benchmark measured that as 18 to 40 ms of game thread per
frame. Such callers fold the sway into their own single write instead:

```cpp
FQuat Tilt; double LiftCm;
Pawn->Physics->Sway(Rig,Tilt,LiftCm);   // from then on the layer never writes Body
Body->SetRelativeLocationAndRotation(Pose.GetLocation()+FVector(0,0,LiftCm),Tilt*Pose.GetRotation());
```

The service automata and the coach both do this. The layer's own write is only for
bodies the caller poses once and leaves.

`Root` is the frame the profile's ports are written in. `Body` is what rocks
on the mount; it may be the root itself. `Drive` inputs: `Work` 0..1 effort at
the station, `Motion` travel speed in m/s, `Crank` any angle in radians,
`Near` whether steam and cues should run. `Step()` is called by the pawn's
tick after `Animate`, so callers never step it.

Bound today: the four service automata (`ServiceRun.inl`, profiles
`SM_Vey_Dew/Sweep/Porter/Mole`, Dew gets an extra drip at its tap) and the
copper coach (`CopperCoachRun.inl`, `SM_Cu_Coach`, exhaust on the existing
`PortPiston` chuff via `Pulse`).

## Profile schema (`Config/TidePhysics.json`)

```json
{ "version": 1, "profiles": [ {
  "model": "SM_Vey_Sweep",
  "mount":  { "mass": 30, "stiffness": 42, "damping": 5, "limit": 7, "bob": 0.015 },
  "boiler": { "firing": 1.0, "idle": 0.14, "leak": 0.04, "load": 0.06,
              "burstAt": 3.2, "burstTo": 1.6, "burst": 1.0, "ambient": 0.4 },
  "cues":   { "hiss": "SteamHiss", "burst": "SteamBurst", "chuff": "SteamChuff", "drip": "SteamDrip" },
  "ports": [
    { "kind": "exhaust", "at": [-0.33, 0.12, 0.21], "dir": [-1, 0, 0.3],
      "rate": 3, "size": 0.05, "speed": 1.6, "life": 1.1, "spread": 0.3, "sync": 0.0 }
  ] } ] }
```

- `mount`: `stiffness` is omega squared (rad/s), `damping` is 2 zeta omega,
  `limit` degrees, `bob` metres.
- `boiler`: pressure in bar above the street. `firing` gain at full work,
  `idle` pilot gain, `leak` standing loss per bar, `load` cost of one stroke,
  `burst` kick strength, `ambient` 0 warm and dry to 1 cold and damp.
- `ports`: `rate` is per second at full head for vent and drip, per stroke for
  exhaust and burst. `sync` is the crank phase 0..1 that fires an exhaust;
  negative means only `Pulse()` fires it. Cue names may be "" to silence one.
- The file is staged in packaged builds (`Torrid.Build.cs` RuntimeDependencies).
  Every value is range-checked on load; one bad row disables the whole file
  and logs why, so a typo can never put a machine in a bad state.

Tuning rule of thumb: gain tails off as `1 - P/(2.5 BurstAt)`, so with work
cycling the valve opens about once or twice per work cycle and pressure never
reaches zero. `python -B Tools/test_physics.py` prints the measured range for
every profile at 30, 60 and 144 Hz; `--offline` gives the same rows in seconds
from the Python port, so a profile can be tuned on any machine. The port leaves out
puff positions, wind and sound, and the C++ `-PhysicsCheck` stays authoritative.

## Steam material

`Tools/ImportSteam.ps1` builds `M_Steam` with the editor's Python
(`Tools/import_steam.py`, same helpers as `Tools/materials.py`), under
`/Game/Workshop/Steam`, which `DirectoriesToAlwaysCook` already covers.
`Tools/ImportSteam.ps1 -Verify` renders a check and logs `VEY_STEAM_OK`.
Content is gitignored, so a fresh checkout runs the import once.

## Tests

```
python -B Tools/test_physics.py --offline       # Python port of the self-test, no Unreal (Tools/physics_model.py)
python -B Tools/test_physics.py                 # -PhysicsCheck in the editor executable
python -B Tools/test_physics.py --service       # plus the service route check and its rig lines
python -B Tools/test_physics.py --standalone Builds/<Name>/Windows
python -B Tools/test_service.py --strict        # InspectService now fails on an unhealthy rig
```

`SelfTest` runs every profile for 240 s at 30, 60 and 144 Hz with scripted
work, travel and accelerations, and fails on any non-finite or out-of-range
state, a reset, a valve that never opens, a mount that never moves or never
settles, or a profile that makes no steam. `InspectService` reports
`rig physics` for a service whose rig is unbound or unhealthy, and logs
`VEY service rig <kind> <handle> <report>` for the film check.
