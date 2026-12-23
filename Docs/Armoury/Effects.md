# What the guns show when they fire

The moving green fluid in the Capstan, the pulse in the Black Lacquer, the steam at the muzzle, the wake, and the hit.
They compile and run in Unreal (first film 23 Dec 2026). The previews use the same shader files and the same liquid code as the game.

## What each effect stands for

| Effect | Why it looks that way |
|---|---|
| Muzzle | Dry steam near 35 bar and no powder, so never a flame. Clear at the mouth, white once the air chills it, and coloured by the charge only while hot |
| Silver thread | The fishbone of `Docs/Rainbook/Vespers.md`. The jet swells and is squeezed back again and again; each squeeze is a bright rib. First rib about .67 d sqrt(p0/pa), 40 mm for a 10 mm bore at 35 bar |
| Pulse | The heat of the ampoule just spent runs along the cracks to the steam drum in .145 s. It swells with the two reeds and dies with the charge |
| Green fluid | The Capstan's glass feed tube and the two windows of its tank hold liquid. The hopper holds dry capsules |
| Hit, Capstan | The steel capsule splits. Drops come from `SteamShot::Splash`; a splat stays on walls and fades in 20 s |
| Hit, Black Lacquer | A plain steel ball: dust only |

Choices, not facts: the ooze is as thick as thin syrup (1.1e-4 m2/s), the fog is drawn 3.2 times stronger than solved, and the
reeds are 180 and 189 Hz so that the light beats nine times a second. A single 180 Hz tone would stand still at 60 frames a second.

## Liquids in small glasses

`Source/Torrid/GunFluid.h` swaps each liquid for a damped pendulum, one for each way it can slosh.

- Wave rate and the box that stands for a lying cylinder: F. T. Dodge, *The New Dynamic Behavior of Liquids in Moving Containers*, Southwest Research Institute, 2000, eq. 1.42 and 1.43. <https://www2.swri.org/www2/fluid-slosh/dodge-sp-106-update.pdf>
- Damping from the liquid's thickness: the same book, eq. 2.6a.
- Surface tension, which rules in a 4 mm ampoule: R. A. Ibrahim, *Liquid Sloshing Dynamics*, eq. 1.45.
- Bubbles climb at Stokes' speed.

| Glass | Along | Across | Damping | Bubbles climb |
|---|---|---|---|---|
| Feed tube, ooze | 5.2 Hz | 8.0 Hz | .205 | 6.0 mm/s |
| Tank window, ooze | 6.5 Hz | 4.3 Hz | .163 | 8.4 mm/s |
| Ampoule, brine | 30.9 Hz | 30.9 Hz | .060 | 51.3 mm/s |

So the ooze rolls once or twice and settles, while the brine shivers. `python Tools/armoury/fx/test_fluid.py` checks the rate and damping
against the formulas, that the surface ends level with the world, and that 30, 60 and 144 frames a second agree within a tenth.
The model has not been compared with a full flow solver, and waves that break are only shown as froth.

## Muzzle steam

`Tools/armoury/fx/cloud.py` takes the blowdown from `plume.py` (.243 g in 2.4 ms for the pistol, .199 g in 1.6 ms for the Capstan) and solves a
three-dimensional air flow around it, on 5 mm cells in a box 1.12 m long. A smoke ring runs ahead and the jet breaks up behind it. The game
keeps 48 moments of the volume, so it can be seen from any side. Left out: the pressure wave. Cells are as wide as the bore's radius, so
the first 5 cm are coarse; the silver thread is drawn there instead. Air is 10 C and 95 % damp, a wet night street. Drier air clears it faster.

## What the first Unreal film changed

- The muzzle steam's lower half was blue, with a hard straight line. The steam is drawn on the far sides of a box, and each side was lit by its own normal: the floor by the sky, the far wall by the street. Now every pixel is lit as if it faced the eye.
- The ooze and the ampoules looked grey, because the glass's reflection of the street lay on top. The liquid is now drawn over the glass, and `Veil` lets 18 % of what lies behind it show through.
- The pulse was lost against the lit street. `PulseGain` makes its teal three times louder and leaves its white alone; the slow pulse at rest comes out half again as strong.

- The steam stood there at full size in its first frame. That is true to the solver, which has it two thirds of a metre out after 7 ms, but it reads as a puff from nowhere. It is now shown slowed down, so it leaves the barrel over about five frames (see below).
- The first shot of a session had no steam for four frames. Unreal prepares a material when it is first drawn, so each effect is now drawn once, too small and faint to see, as soon as a gun is in hand.

These causes are read from the film, not measured in the editor.

## Light and lingering steam

Set against a reference video on 23 Dec 2026. There a shot lights the walls for two frames and leaves a haze for half a second. Ours lit nothing and its steam was gone in a tenth of a second.

- **The charge's light.** Each shot switches on one shadowless light 25 cm ahead of the muzzle, teal for the Black Lacquer and green for the Capstan. It is the charge seen through its own steam, not a flame. Its falloff is bounded, `(1-(d/10 m)^2)^4`, because half a metre of lit steam does not blind the gun beside it as a point would. It starts at 48 lux (Black Lacquer) or 8 (Capstan, which fires six times a second and would make the street flicker) and falls by e every 30 ms, averaged over the frame, so the frame rate does not change it. These come from a measurement: at 6 lux the far left wall went from 32.3 to 33.5 of 255, at 60 to 45.6 and at 240 to 72.6. At 60 the front of the pistol burns out for one frame and the hand does not. `-GunLight=2` doubles it, `-GunLight=0` turns it off.
- **Steam for .7 s.** In the first Unreal film with it (trial7) the steam was thick for a tenth of a second and hard to see against the bright street after that. The solver's time is now slowed further: the picture hangs near the solver's 13 ms until .2 s, and only then thins out. It drifts, curls and is drawn up to four times thicker than solved. The cloud spreads by up to a third and rises up to 5 cm. All of that is a choice for the eye, not the physics.
- **The target stays readable.** The far end of the jet lies over the target, so it thins first and the thick part hangs by the barrel. Preview, 960x540, one Black Lacquer shot: the thickest part hides 85 % at .25 s, 73 % at .3, 40 % at .4 and 16 % at .5, while round the crosshair at most about 20 % is hidden. Three quick shots hide about 40 % there, and the Capstan held down about 20 %. `scene.py --cover` draws this; its `hand` view uses the holds and kicks of `SteamPistol.h` and sends the steam where the eye looks.

The light and the .7 s have been seen in Unreal. The thicker steam has not.

## Building it

1. `python Tools/armoury/fx/cloud.py lacquer l.npz --life .45`, the same for `capstan`, then `pack.py l.npz T_GunCloud_Lacquer` and `T_GunCloud_Capstan`. The PNGs go in `Art/Armoury/FX`, outside git.
2. `Tools\ImportGunFX.ps1`, then `Tools\ImportGunFX.ps1 -Verify`, which is the first time the shaders are compiled as HLSL.
3. `SteamPistol.cpp` calls `TorridGunFX` after posing a gun and `TorridGunAir` once a frame. `-NoGunFX` turns everything off.

Previews: `scene.py` writes a scene from the game's numbers, `shoot.js` renders it with the shader files themselves.
Films take about two seconds a frame on a processor alone.
