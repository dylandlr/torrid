# What the guns show when they fire

The moving green fluid in the Capstan, the pulse in the Black Lacquer, the steam at the muzzle, the wake, and the hit.
They compile and run in Unreal (first film 23 Dec 2026). The previews use the same shader files and the same liquid code as the game.

## What each effect stands for

| Effect | Why it looks that way |
|---|---|
| Muzzle | Dry steam near 35 bar and no powder, so never a flame. Clear at the mouth, white once the air chills it, and coloured by the charge only while hot |
| Silver thread | The fishbone of `Docs/Rainbook/Vespers.md`. The jet swells and is squeezed back again and again; each squeeze is a bright rib. First rib about .67 d sqrt(p0/pa), 40 mm for a 10 mm bore at 35 bar |
| Pulse | The heat of the ampoule just spent runs along the cracks to the steam drum in .145 s. It swells with the two reeds and dies with the charge. A shell of teal light spreads from the glass over the lacquer with it |
| Golden lightning | It leaves the ampoules with the pulse and runs into the gold cracks: they lie where earlier strikes split the lacquer. See below |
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

- **The charge's light.** Each shot switches on one shadowless light, teal for the Black Lacquer and green for the Capstan. It is the charge seen through its own steam, not a flame. It falls by e every 30 ms, averaged over the frame, so the frame rate does not change it. In trial8 it hung 25 cm ahead of the muzzle at 48 lux: it burned the barrel's edge and the steam white, and the far left wall only went from 26.3 to 30.4 of 255. It now hangs 3.5 m ahead, where the walls are nearly as near to it as the gun, with a flatter falloff, `(1-(d/11 m)^2)^2`, and a tenth of the glare on metal. Facing a wall nearer than that, it hangs half way to the wall and is dimmer. In trial9 the Black Lacquer had 64 lux and turned the whole street teal: the left wall rose by 75 steps of 255, and by 33 at `-GunLight=0.3`. The reference video has 17, so it is 11 lux now; trial11 measured 15. The Capstan has 4.5 lux, about the same light on the wall as before, because it fires six times a second and the street would flicker. In trial20 a shot fired up under the arcade turned its pale canvas green (62 to 100 of 255), so the light now fades to a quarter as the gun points up from 6 to 30 degrees. Trial21: 62 to 76 for the Black Lacquer and 62 to 67 for the Capstan (62 to 82 before), so a faint tint is left. `-GunLight=2` doubles it, `-GunLight=0` turns it off.
- **Steam for .7 s.** In the first Unreal film with it (trial7) the steam was thick for a tenth of a second and hard to see against the bright street after that. The solver's time is now slowed further: the picture hangs near the solver's 13 ms until .2 s, and only then thins out. It drifts, curls and is drawn up to four times thicker than solved. The cloud spreads by up to a third and rises up to 5 cm. All of that is a choice for the eye, not the physics.
- **The target stays readable.** The shot goes where the eye looks, so the far end of the jet would hang over the target. It thins first, and the whole cloud swings 7 degrees away from the line of sight, to the gun's side. In quick fire each new shot blows the older steam apart (`Spent`, a fall by e every 80 ms), so only the newest cloud is thick. Trial8, before this, had 40 % of a 200 pixel box round the crosshair covered in Black Lacquer quick fire and 26 to 30 % with the Capstan. The preview gave 22 and 17 % for that version and gives 7 and 4 % now. It shows the guns smaller than the game does, so read it as about a third of what it was. `scene.py --cover` draws this; its `hand` view uses the holds and kicks of `SteamPistol.h`.
- **Shape from the first frame.** The cloud's first two frames were a flat white blob in trial8. They now have lobes of light and shade, and the light no longer sits inside the steam.

Seen in Unreal: the .7 s and the steam's thickness. Not yet seen: the light's new place, the swing, the thinning in quick fire and the first frames' shading.

## Golden lightning

The lore reason for the gold: the charge strikes out of the ampoules into the lacquer, and the cracks it left were filled with gold.

- **It ends in real cracks.** `GpFork` has nine bolts, each to a place where the baked gold comes nearest to the glass, measured on the model. A tenth runs over the back of the gun and finds no gold, because that strike has not split the lacquer yet.
- **Only some of them strike.** Besides the bolt over the back, each shot takes its own few, so the bolts stay a hint and the black stays black. They reach the ends of the gun in about .05 s, strike again at .075 s and are gone by .2 s. The gold flares and cools over about .3 s.
- **At rest** the slow pulse is about twice as strong as before, every 1.8 s, and a faint strike goes with it. In a reload it strikes once, as the new rail's latch shuts.
- It lights the gun's own surface only. `GunLight` is unchanged, so the street should not change colour.
- `PulseBolt` carries it: seconds since the strike, which strike it is, its strength. The pistol's material must be rebuilt for it: `Tools\ImportLacquer.ps1`, then `-Verify`.

Seen in Unreal in trial12 (46f5786): the bolts start one frame after the shot, are strong for about six frames and meet the cracks. The street and the aim did not change. The gold looked pale, almost cream, in the street light, and the bolt over the back skipped some shots. Since then the bolts are a deeper gold, the gold keeps a faint ember of its own, and that bolt goes with every shot. Seen in trial13 (b5a4f57): every shot has the bolt over the back and it reads as gold.

The cracks themselves still looked cream there. The street's sky light is about three times as strong in blue as in red, so the baked gold came back at a blue to red ratio of .72. The material parameter `Gild` (.95, .58, .20) now deepens the gold leaf alone, on the pistol and on Mended, and the flare is lower so that it no longer burns to white.

Seen in trial14 (4c83fc1): the cracks read as a soft gold at rest and deep gold in the reload. Just after a shot a white ring still stood round the barrel. It is no part of the gun: it is the bolt to the crack on the far side, drawn over the teal pulse, and gold on teal adds up to white. The pulse now gives way under a bolt and the bolts have less blue in them. Seen in trial15 (179b46b): the long bolt and the flare are a deeper gold, but the ring stayed pale, because the sky on the lacquer adds its own light. That bolt is gone now, and the far crack it ran to is out of the player's sight anyway. Seen in trial16 (0bbc163): the ring is gone on all nine shots. On the third shot of a clip a side fork of another bolt still reached the top as a thin pale line. All short bolts now fade out before the top; that is seen only in the preview.

On Mended the same `Gild` made the handle and guard real gold, but the thin cracks in the bright steel leaned orange. Mended now has (.95, .65, .22), not seen in Unreal yet.

## Building it

1. `python Tools/armoury/fx/cloud.py lacquer l.npz --life .45`, the same for `capstan`, then `pack.py l.npz T_GunCloud_Lacquer` and `T_GunCloud_Capstan`. The PNGs go in `Art/Armoury/FX`, outside git.
2. `Tools\ImportGunFX.ps1`, then `Tools\ImportGunFX.ps1 -Verify`, which is the first time the shaders are compiled as HLSL.
3. `SteamPistol.cpp` calls `TorridGunFX` after posing a gun and `TorridGunAir` once a frame. `-NoGunFX` turns everything off.

Previews: `scene.py` writes a scene from the game's numbers, `shoot.js` renders it with the shader files themselves. The view `near` is the first-person eye, zoomed in on the gun; `--back R G B` sets the background.
Films take about two seconds a frame on a processor alone.
