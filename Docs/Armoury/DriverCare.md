# The Driver's visual design study

dyl, 26 December, on the gun with its three marks made: "do a whole visual design study to see if we can enhance this texturally, aesthetically and
design wise, just to really give it that love and care".

![Before and after](Concepts/Sevenpenny/Driver_design_study.jpg)

The shape and the mechanism are unchanged. The study is `Tools/armoury/driver_care.py`; its result is `care` in
`Concepts/Sevenpenny/driver_climb.json`.

## What was wrong

Seen close up, in order of harm:

1. The frame, the largest surface, was one dead black with nothing on it.
2. The engraving was three small fans in a thin box. It looked like a sticker.
3. The water windows were flat grey and green paint.
4. The bone was a plain slab with a stray screw.
5. Wear was the same thin bright line on every edge, so it told nothing.
6. Barrel, hammer and trigger had cloudy smudges that no real use would make.
7. The red on the rod was a flat fill.
8. The lamps left flat metal black: nothing stood in front of it to be reflected.

## What the sources say

- Engravers who worked for Colt and others in the 19th century filled whole surfaces with scrolls that followed the edges of each part, on a ground of
  punched dots ([The Met on Ernst's pattern book](https://www.metmuseum.org/art/collection/search/25115),
  [Rock Island Auction](https://live.rockislandauction.com/riac-blog/gun-engraving-is-arms-artistry)).
- Colour on fine guns comes from heat: case hardening ([Shooting Sportsman](https://shootingsportsman.com/color-case-hardening/)), and steel that goes
  straw, violet, then blue ([Athlon Outdoors](https://athlonoutdoors.com/article/fire-blueing-an-charcoal-bluing/)). A steam gun has its own reason for it.
- Weapon artists ask for wear with a cause, never even, and for planes and highlights that face the player
  ([Patrick Sutton](https://80.lv/articles/weapon-art-tips-for-design-texturing-and-presentation),
  [NeueN](https://80.lv/articles/crafting-personalized-worn-colt-navy-revolver-with-blender-substance-3d)).
- From the lore book thread's own reading of Dishonored's props (reference only): one dark material leads, the eye goes to one small patch of mechanism,
  and objects show their user's repairs.

## The rounds

| Round | Tried | Result |
| --- | --- | --- |
| 1 | Frame in case colours or charcoal blue; scrolls, stepped rays or river lines; chequered, fan-carved or pricked bone | Rays read as a chequerboard and the pricked scene was crude: both dropped. River lines were the least borrowed |
| 2 | River lines that part round the wheel, hinge and gauge; Oakum's repairs | Both kept. Colours all over the frame looked like camouflage from a distance: dropped |
| 3 | Blue frame coloured only by the steam's heat, with fan, chequered bone or scrolls, beside the old gun | One blind judge, 60 points: fan and repairs 44, scrolls 39, chequered 37, old gun 34 |
| 4 | The judge's five faults | Lines die away into plain steel, staples twice as thick, fan stops short of the crack, real wear, chipped rod, calmer screws |

Round 4 has not been judged blind again; dyl is its judge.

## The rules it leaves

- **Each metal has one job.** Blue-black steel is the frame and leads. Brass holds steam. Copper is hot. Bright steel moves or guides the shot. Bone is for the hand.
- **The ornament is the river.** The lines are the streamlines of water flowing past the wheel, the hinge and the gauge, broad where it strikes them and
  gone within a few centimetres. On the barrel they are steam leaving the breech.
- **Colour comes from heat.** Straw, brown and plum appear only by the steam cylinder and the breech.
- **Wear has a cause.** The holster and the hand rub the guard's bow and the back of the frame; soot lies where cylinder meets barrel.
- **Oakum looks after it.** The left slab cracked and is held by three brass staples, none quite alike. A waxed cord hangs from the ring.
- **Everything readable is useful.** Sight glasses with a dark stripe that looks broad through water and thin through steam, chambers numbered 1 to 7, figures on the gauge, and
  a proof line on the rib: "PROVED AT VEY . 58 BAR", the least pressure that turns the cylinder.

The cracked grip, the cord and the proof line are Claude's ideas, not dyl's; `mend: 0` takes the first two off.

## Checked

Turning, firing, opening, ejecting and the gauge: no part passes through another with the new glasses, staples and medallion on.

## Not done

- The colours, engraving and wear are computed in Blender. They still have to be baked to 4K maps, and seen in Unreal's light.
- The guard, the butt cap and the cylinder's front are still plain.
- The drawn insides of the lock are not in the model yet.
- The spent chambers in the film still switch by the old windows; the film has to be adapted to the new ones.

The climb to the AAA bar (DriverClimbAAA.md) replaced parts of this study: the grip staples and the water lines on the frame are gone, sun rays stand round the wheel instead, and the proof line moved to the barrel's flat.
