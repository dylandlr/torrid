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

- The steam stood there at full size in its first frame. That is true to the solver, which has it two thirds of a metre out after 7 ms, but it reads as a puff from nowhere. Its first tenth of a second is now shown slower, so it leaves the barrel over about five frames, and it is back in step after a quarter of a second.
- The first shot of a session had no steam for four frames. Unreal prepares a material when it is first drawn, so each effect is now drawn once, too small and faint to see, as soon as a gun is in hand.

These causes are read from the film, not measured in the editor.

## Building it

1. `python Tools/armoury/fx/cloud.py lacquer l.npz --life .45`, the same for `capstan`, then `pack.py l.npz T_GunCloud_Lacquer` and `T_GunCloud_Capstan`. The PNGs go in `Art/Armoury/FX`, outside git.
2. `Tools\ImportGunFX.ps1`, then `Tools\ImportGunFX.ps1 -Verify`, which is the first time the shaders are compiled as HLSL.
3. `SteamPistol.cpp` calls `TorridGunFX` after posing a gun and `TorridGunAir` once a frame. `-NoGunFX` turns everything off.

Previews: `scene.py` writes a scene from the game's numbers, `shoot.js` renders it with the shader files themselves.
Films take about two seconds a frame on a processor alone.
