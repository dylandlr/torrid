# Torrid's own crosshair

dyl, 25 December 2026: "study crosshair design and UI design for video games and create a novel and unique crosshair the same way
dishonored and fallout have their own". dyl chose The Last Drop, and then asked to "test out making a few of them into high quality
triple A studio level crosshairs". All three are in the game's code. The Last Drop is the one a player sees.

`Source/Torrid/VeySight.h` holds the designs and their motion in plain C++. `VeySightCanvas.h` puts them on the HUD's canvas.
`Tools/test_vey_sight.py` checks both the motion and the triangles without Unreal; `--picture FILE.png` draws every state.

**Compare them in play:** the slash key goes through the three in any build but the shipping one. `-Sight=Water` or `-Sight=Mended` starts with another.
`-SightTour=2` goes through them by itself every two seconds; `Tools/sight_film.py` films it.

## The three

| | The Last Drop | Still Water | Mended |
|---|---|---|---|
| Idea | a glass drop of brine under the point | the needle of the game's seal under a waterline | a broken lacquer ring repaired with gold |
| Load | how full the glass is | how long the water runs, up to a bead at each end | how many pieces are left |
| A shot would land | two brush strokes close on the point | the water lies flat and takes the gun's colour | the ring pulls tight |
| Hit | a ring in three strokes | the needle splits, gold | four gold cracks |
| Target down | a crown of three gold drops | a gold oval on the water | three gold arcs alone |
| Trigger on empty | the glass breaks, red | the water droops, red | the empty places jump apart, red |
| Loaded again | a ring leaves the glass | the beads ring out | a thin ring goes outward |
| Blade | Mended's blade, two faces and a gold crack | two still blades of water | two curved blades |
| Something to use | a brass ring opens | two brass strokes | two brass pieces |

## Rules all three keep

- **The point is the truth.** It is always at the exact middle, never moves, and nothing covers the 2.4 units round it. The test checks this.
- **No false spread.** The guns have no random spread and there is no aiming down sights, so nothing opens as if a shot could go astray.
- **Colour never speaks alone.** Every message also has a shape. Pale is rest, the gun's own colour (teal, or green for the Capstan) is "it will land", on the last shot too,
  gold is a hit, red is only for an empty gun.
- **Short.** A hit is over in 0.42 s or less and a target down in 0.45 s, so ten shots a second don't pile up.
- **Quiet streets.** Without a weapon there is nothing on the screen until something can be used.
- **One dark edge** under each mark keeps it readable on lamps, sky and pale walls.

## Drawing

The canvas has no smoothing, so each line carries its own soft edge of one pixel as triangles with fading corners. Sizes are HUD units
(the screen is 900 high), so 1080p and 4K get the same mark with the same one-pixel edge. Springs take fixed steps of 1/240 s: the motion is
the same at any frame rate. A reaction starts when one of the game's countdowns goes up, never from what happened before the sight was on.

## With the steam guns (PR 24, joined with the crosshair on 25 December 2026)

`BellHUD` has these lines after `Aim.Focus=`. They bring the sight each gun's ammunition, reload and empty trigger, and stop it from promising a hit through a wall. `Tools/test_armoury.py` checks that a merge has not dropped them.

```cpp
// The guns take aim by angle alone. A shot stops at the first wall, so look for one before the sight promises a hit.
if(B.Street && B.Focus>=0)
{
    static uint64 Looked=0;static int32 Mark=-1;static bool Hidden=false;
    if(Mark!=B.Focus || GFrameCounter>=Looked+4)
    {
        FVector Spot,Face;
        Looked=GFrameCounter;Mark=B.Focus;Hidden=P->ShotWall(P->Position,B.Cicadas[Mark].At,Spot,Face);
    }
    Aim.Focus=!Hidden && !B.Cicadas[B.Focus].Rests; // not one at rest on the roost: life size, too small to make out
}
Aim.Held=B.Weapon==SteamGun::RotarySlot?VeySight::EHeld::Capstan:B.Weapon<2?VeySight::EHeld::Lacquer:VeySight::EHeld::Blade;
if(SteamGun::Loads(B.Weapon))
{
    const auto& Kit=SteamGun::Kit(B.Weapon);
    Aim.Ammo=double(B.Weapon?B.Drum:B.Clip)/Kit.Shots;
    Aim.Reload=B.Load>0&&!Kit.Dry(B.Load)?FMath::Max(0.,1-B.Load/Kit.LoadSeconds()):-1;
    Aim.Dry=Kit.Dry(B.Load)?1:0; // the wait between an empty trigger and the reload
}
```

In the first film the sight lit up on the copper globe the cicadas roost on. A cicada was clinging to its far side, and the shot really would
have reached it: `ShotWall` looks only at the street's own procedural meshes, and the globe (`SM_Vey_Roost`) is a static mesh. So the block above
is not enough by itself. Since 95e7175 on PR 24 `ShotWall` knows the globe, so both the shot and the sight stop at it. On main nothing needs this: there a
Starling's shot always reaches the moth it is on.

## Seen in the game

Built with both steam guns and filmed on 25 December 2026 (39519e4 on PR 29's 12df614, no errors): exactly in the middle, soft edges, load and
reload shown, the old cross gone, nothing in a quiet street, the ring at a prompt. Changed because of those films, then built and filmed again
from 3671544 the same day: the wall check above (still without the roost), the load stays longer in view after a kill, a stronger nearly empty
Still Water, a pale line on the red marks, a paler ring for things to use, and "will land" keeps the gun's colour on the last shot.

These second films show the four changes to the marks. They also show the red "empty" mark at the start of a pistol reload with two shots left:
`float(2.15)` is above 2.15. PR 24's `Kit.Dry`, used in the block above, allows for
that since 95e7175.

A third build the same day (3671544 and 95e7175 on 12df614, with the block above, no errors) shows the rest: no promise on the bare roost, no red mark when a
part-used pistol reloads, and a ring that reads on a tan wall. 8 cicadas fell to 9 shots, as before.

Main itself (c9deaab with this branch, e1cbe86) was built the same evening, no errors: the Ninth Bell's own test passes, and its picture has the drop
in the middle and no old cross.
With the pull request that adds a street film with the display on (817b410), the same code was filmed in the street: the drawn blade has its pale mark under
the dot, and a prompt swaps it for the ring. On a cream sign the ring is at its weakest; its dark edge keeps it readable at 720 lines.

## Not checked

A shot fired at the roost, and a cicada shot off its near side. The slash key by hand, frame cost, and the feel in play. A critic judged stills in four rounds; its order was The Last Drop, Still Water, Mended.
