# Shots, fluids and containers: reading notes

Read on 23 December 2026 for the two steam guns. Real flight (step 1) is now built, see the end. The rest is not. "Computed" means worked out from the formula beside it, not measured.

## What the guns did before

- `Tools/armoury/steam.py` solves the shot inside the barrel: choked steam flow, work on the shot, recoil. Black Lacquer throws 4.2 g at 166 m/s, the Capstan 2.6 g at 168.5 m/s.
- Outside the barrel there is no projectile. `BellStep` (`NinthBell.cpp`) picks the target nearest the crosshair and takes its health away on the frame the trigger is pulled.
- The streak in `BellRender` always takes 82 ms to arrive, whatever the distance. So the moth is hurt, and heard, before the streak reaches it.
- The brine level in each ampoule is a bone that only rises and falls. It does not tilt. The Capstan's shot pile is a set of settled Bullet simulations.
- `UTidePhysics` already has fixed 240 Hz steps, a sway spring, a boiler and steam puffs. Nothing in it is a liquid.

## Flight through air

- Drag is `F = 1/2 rho Cd A v^2` ([NASA Glenn](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-of-a-sphere)). Without gravity this gives `v = v0 exp(-k x)` and `t = (exp(k x) - 1) / (k v0)`, with `k = rho Cd A / 2m`. NASA gives the [forms with gravity](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/flight-equations-with-drag/).
- `Cd` for a ball at Mach 0.5 is about 0.48 to 0.52 at a Reynolds number of 10,000, in the drag table of [Krumins 1972](https://ntrs.nasa.gov/citations/19720017345). Ours is near 110,000, outside the part of the table I could read, so 0.5 is an estimate. It matters little at these ranges. The game uses Clift and Gauvin's fit instead, which gives 0.49 and is good to a Reynolds number of about 200,000 ([Du and others](https://arxiv.org/abs/2409.00333)). Below Mach 0.6 compressibility hardly matters ([Capecelatro and Wagner](https://arxiv.org/abs/2303.00825)); our shots start at Mach 0.49.
- Computed for Black Lacquer, 10 mm ball, `Cd` 0.5:

| Distance | Time | Speed left | Drop |
| --- | --- | --- | --- |
| 7 m, a usual moth | 43 ms, 2.6 frames at 60 | 160 m/s | 9 mm |
| 10.3 m, a miss | 64 ms | 157 m/s | 20 mm |
| 30 m | 197 ms | 140 m/s | 190 mm |
| 60 m | 430 ms | 119 m/s | 906 mm |

- In the square, drop and drag cannot be seen, but the delay can. Both matter for a gun used across the city.

## The engine's own projectile

Read in the installed 5.9 source, `ProjectileMovementComponent.h` and `.cpp`.

- It has gravity scale, bounce, friction, buoyancy, homing and sub-steps, and integrates with velocity Verlet.
- It has no air drag. `ComputeAcceleration` adds only gravity, pending force and homing. `ComputeVelocity` and `ComputeAcceleration` can be overridden to add drag.
- Torrid's models have no collision (`Docs/Physics.md`), so this component would find nothing to hit. A small solver of our own that sweeps against the moths fits the project better.

## A shot into a container of liquid

This is called hydrodynamic ram. It has four stages: shock, drag, cavity, exit ([Varas and others](https://e-archivo.uc3m.es/rest/api/core/bitstreams/324f8e64-c28e-45df-bf47-a05b2648190c/content), [Alam and others](https://arxiv.org/abs/2609.05494)).

- Varas fired 8 g, 12.5 mm steel balls at 600 and 900 m/s into water-filled boxes 150 mm wide. The ball slowed as `m dv/dt = -1/2 rho A Cd v^2` with `Cd` 0.4. A cavity opened behind it, and the exit wall split in a cross because the water had already loaded it. That took under half a millisecond.
- A part-full box behaves differently. The cavity throws the surface up into the lid. At 900 m/s that broke the top as well.
- Our shot is far slower than that. [Nishida and Tanaka](https://doi.org/10.1016/j.ijimpeng.2005.06.010) are closer: steel balls at 40 to 200 m/s into water-filled aluminium tubes. Water made the wall easier to pierce. I read the abstract only.
- Computed for Black Lacquer in water, `Cd` 0.4: 166 m/s falls to 114 after 10 cm, 79 after 20 cm and 54 after 30 cm. It would cross a small tank and could stop in a large one. Wall losses are left out.
- A ball entering an open surface leaves an air cavity that pinches off after `1.726 sqrt(r/g)`, whatever its speed ([Truscott and Techet 2009](https://web.mit.edu/ahtechet/www/papers/TechetJFM2009a_uncorrectedproof.pdf)). They tested low speeds. For a 10 mm ball that is about 39 ms, then a jet rises.

What a player could see, in order: a hole and a spray back at the entry, a pale cavity and a lift of the surface, a bigger split and burst at the exit, then steady leaks.

## A fluid shot in the air

- A bare drop breaks up once its Weber number `rho_air U^2 d / sigma` passes about 11, and past about 350 it is torn to mist ([Kulkarni](https://arxiv.org/abs/2306.10421)). A 1 cm drop at 168 m/s is near 4,500. It is flat after about 0.3 characteristic times `(d / U) sqrt(rho_liquid / rho_air)` and mostly mist by 2 to 6 ([Ullman and others](https://arxiv.org/abs/2504.09007)). For us one such time is about 2 ms, or a third of a metre. **Free green fluid would never reach a moth.**
- So the Capstan throws a capsule: a steel shell with a 1 mm wall round 0.32 cc of green brine. That adds up to the 2.6 g its solver uses, and explains why the shot is too light for solid steel.
- On impact the shell splits and the fluid splashes. A splash needs `We^0.5 Re^0.25` above about 50; ours is far above it. Fewer drops are large, `N(r) ~ exp(-r / r0)`, and a smooth plate throws a thin crown where a rough one spits low and early ([Xu](https://arxiv.org/abs/physics/0702080)).

## Leaks

- Speed from a hole is `sqrt(2 g h)`, where `h` is the liquid above it ([University of Texas](https://farside.ph.utexas.edu/teaching/336L/Fluidhtml/node55.html)). Under gauge pressure `p` it is `sqrt(2 (p/rho + g h))`.
- A sharp-edged hole passes about 0.61 to 0.64 of `area x speed` ([University of Arkansas](https://peer.asee.org/the-draining-of-a-tank-a-lab-experiment-in-fluid-mechanics.pdf)).
- Computed: 1.0 m/s with 5 cm above the hole, 3.1 m/s with 50 cm, 14 m/s from a tank at 1 bar gauge. A leak stops when the level reaches the hole, so the height of the shot decides how much is lost.
- Steam leaves at the speed of sound while the tank is above about 1.8 times the outside pressure. `steam.py` already has this as `flow()` ([NASA Glenn](https://www.grc.nasa.gov/www/k-12/airplane/mflchk.html)). Very hot water would also flash to steam, which I have not read up on.

## Liquid that sloshes

- The first slosh mode in an upright round tank acts like a pendulum. Its length is `L = R / (1.84 tanh(1.84 h / R))`, so `w^2 = (1.84 g / R) tanh(1.84 h / R)`. The moving mass is `m = M R tanh(1.84 h / R) / (2.2 h)` ([Farid and Gendelman](https://arxiv.org/abs/1603.06931), after Abramson).
- Computed, with depth equal to radius: 2.1 Hz for a 20 cm wide tank, 4.0 Hz at hopper width, 10 Hz in an 8 mm tube.
- [Dodge and Garza](https://ntrs.nasa.gov/citations/19670003782) found the simple law holds down to a Bond number (weight against surface tension) of about 10, with a correction. An 8 mm tube of water is near 2, and our ampoules are narrower. Surface tension holds the brine there, so a slight tilt is right and a splash is wrong.
- `UTidePhysics` already solves this kind of spring. A liquid surface needs one more pair of angles and a material that cuts the liquid at a tilted plane.

## Engine fluids

- Niagara Fluids ships with 5.9 and is marked beta in its own `.uplugin`. Epic says its 2D simulations suit games, and 3D ones suit hero effects or cinematics and [can be baked to flipbooks](https://dev.epicgames.com/documentation/en-us/unreal-engine/niagara-fluids-reference-in-unreal-engine). No budget is given, so it needs measuring here.
- The Water plugin is marked experimental, and is not needed for this.
- For the guns, use solved numbers to drive cheap particles, and bake one or two splashes. Do not run a live 3D fluid.

## Order of work

1. **Real flight time.** One small solver for both guns: position, velocity, drag, gravity, fixed steps, a sweep against each moth. The streak, the hit, its sound and the damage all come from it. This also lets the Still spell slow a shot in the air. Aim help may need a small lead, since moths move.
2. **Hits that carry momentum.** Push the moth by `m v`, scale sparks by the energy left, and let shallow hits glance.
3. **Containers.** A struck tank gets a hole at the hit point, an entry spray, an exit burst, and leaks from the leak law until the level falls to the hole. Start with one prop in the square.
4. **Sloshing.** Tilting liquid in large glass, and a slight tilt in the ampoules.
5. **Baked splash.** One splash and one steam burst, only if step 3 looks thin.

Checks for step 1: the numbers in the flight table to 1%, the same answer at 30, 60 and 120 frames a second, no shot passing through a moth, and the same number of shots to clear each wave as now.

## Not settled

- `Cd` at our exact speed and size, and the shape of the Capstan's shot (2.6 g is light for a steel ball of its 10.5 mm bore).
- The Annual Review paper on water entry and Varas's aluminium tests were read only in part or in summary.
- How any of this looks or what it costs in Unreal.

## Built: real flight

`Source/Torrid/SteamShot.h`, checked by `Tools/test_armoury.py` without the engine.

- Each shot has a position, a velocity, drag and gravity, solved with fourth-order steps. 30, 60 and 144 frames a second agree to a tenth of a millimetre.
- It leaves the muzzle toward whatever the eye is looking at. The sights allow for drop out to 25 m; past that the shot falls below them.
- Streak, hit, sound and damage all happen on arrival. Damage is full while the shot keeps 80% of its energy (18 m for Black Lacquer, 11 m for the Capstan) and falls with the energy after that.
- A moving target is met by the exact first touch of two moving balls, so nothing is passed through between frames.
- Walls: `SteamShot.cpp` looks at the triangles of the visible procedural meshes. The cicadas' copper roost is in it as a ball of 46 cm radius. Other static props, such as lamps, machines and the gilded cicadas beside the roost, are not in it yet, so shots pass through those.
- The clock trial is as hard as before: a simulated win takes the same number of shots and 0.1 s longer.
- `FBellRun::Shots` and `Strikes` hold what effects and sounds need. `Splash()` gives the capsule's drops, with its mass kept and at most a third of its energy.

## The gun test in the city streets

`Source/Torrid/StreetGuns.inl`. The title's "Gun practice" and V beside a hall with cicadas start it. The old trial in the
square stays for the story, and `-Court` brings it back as practice and for `-LacquerShots` films.

- Targets: the twelve municipal cicadas (`StormRig.inl`), on the paths they already fly. They leave the roost every 2.5 s
  instead of about every minute, and fly five times their size (40 cm, not 8 cm; at three times they could not be made out in the films). `-CicadaScale=1` gives the true size.
- The two leaders take 50 damage, one ball or two capsules, and the ten scouts 25. The leaders come first, so the first shot can down one.
- A hit gives the cicada the shot's momentum. At 60 g, a pistol ball at 160 m/s throws it at 11 m/s, a capsule at 7 m/s. It
  falls with drag (12 m/s at the most), bounces off the real street and walls, and lies there until the next flight.
- The sights take a cicada within about 1.3 degrees of the crosshair and lead it by the shot's own flight time. A shot
  further off goes where it points and usually misses.
- `python Tools/armoury/trial.py` plays the rules outside Unreal, with cicadas crossing at 5 m/s, 11 m away.
