# First-person camera and hands

The player's own eye and bare hands, reworked on 23 December 2026 to play closer to Dishonored.
The first version was compiled and filmed in Unreal. The resting pose, walk and power gestures were then reworked from real
Dishonored screenshots, and that version has been seen in Blender only.

| File | What it does |
| --- | --- |
| `Source/Torrid/ViewHands.h` | All the numbers and motion. Plain C++ with no engine types. |
| `Source/Torrid/ViewArms.inl` | Puts that motion on the hand skeleton. |
| `BoroughCamera`, `Court.cpp` | Step the motion once a frame and move the eye. |
| `HandStudy.inl`, `FViewer::Draw` | Reads the same state for the hands. |
| `Tools/test_view_hands.py` | Checks both files outside Unreal. Needs only Python and g++. |

## What changed and why

**One arm, one job.** An action used to play on both arms, so a left-handed one left the right hand frozen, open, in the
middle of the picture. Each arm now has its own clip and crosses over in 0.18 s. The free arm goes on with the walk.

**Framing, from the real game.** Official Dishonored screenshots were measured. In fractions of the picture, from the top left:

| | Dishonored | Here, at rest |
| --- | --- | --- |
| Right hand: index knuckle | .51, .81 | .53, .79 |
| Right hand: middle knuckle | .57, .73 | .57, .77 |
| Right wrist | .77, .92 | .78, .97 |
| Left index fingertip | .26, .75 | .25, .75 (read off the render) |
| Windblast: middle fingertip | .19 to .23, .05 to .10 | about .20, .03 |

So the two hands are not mirror images. The right forearm crosses the lower right corner with the back of the hand up
(`RestR`). The left hand is half open, low on the left, thumb lowest (`RestL`). In Dishonored the right hand holds a sword; here it is a
closed fist until the blade is out (below). The hands stay up. The first version hid them five seconds after an action.
Measured by eye from about ten pictures, so take the second decimal as rough.

**Standing still.** The old idle was a 3.6 second clip, played the same on both hands, and a closed fist didn't move at all. Now
the clip only gives the pose and `ViewHands::FIdle` moves it. Nothing in it repeats: over ten minutes no stretch of the motion
matches any other from 2 to 120 seconds later (highest correlation 0.19), and the two hands don't move alike (0.03).

- Breath: about 13 a minute, each one of its own depth, in faster than out, with a rest after it. After a run it is faster and
  deeper, and settles over about 10 seconds.
- Drift: each arm wanders by less than a centimetre and a few degrees, and each finger bends by its own few degrees. Neighbouring
  fingers follow one another a little late. A hand round a handle only loosens. An empty fist stays shut: one degree lifts the thumb off the index.
- Stance: every 4 to 10 seconds the weight shifts and both arms lean the same way, by unequal amounts.
- Fidgets: a hand makes one every 7 to 18 seconds, never both at once and never the same one twice running. The open hand
  stretches, ripples its fingers, rubs the thumb, turns its palm or twitches a finger. The fist re-grips from the little finger,
  rocks, or beats twice from the wrist. An action takes the arm over in 0.18 s as before and ends the fidget; walking off fades it out.

The two fingers above the resting thumb stop softly before they reach it. On the posed skin the left hand keeps 0.4 cm between
thumb and index at the worst of the poses checked, and the fist's fingers press at most 0.2 cm into each other. With
"Head movement: Still" the arms hold still and only the fingers move. Atelier's hand clips weren't used: they are three second
gestures for the whole body, so they would loop as well.

**Closing and opening.** The fingers take longer than the arm: 0.26 s to close and 0.38 s to open, thumb first. Before, the fist
opened with the arm's crossfade and most of it happened in 0.1 s. The left hand's fast actions keep 0.18 s.

**Walking.** The hands hold the resting pose and bob with the stride. One arm goes forward
as the other goes back, the hands reach the bottom of a step at slightly different times, and no two steps carry equally far. The stride clip is no longer used in first person: it swung each
hand through a third of the picture.

**Run and seed.** Both are choreographed in `ViewFlow.h` since 24 December 2026, with a study behind them: [ViewMotion.md](ViewMotion.md).
What this page says about the shape of the fist, walls and the blade still holds for them.

**Hands.** Each finger bends about its own width. Bent about the palm's width, the index cones out and the fist looks like a claw.
The clips bend the wrists 30 to 41 degrees; the arm solver below takes that out by placing the elbow. The Toll is drawn back for a tenth of a second and then thrown, palm to
the street, high on the left as Windblast is. Slip comes up to where the rat swarm's hand is.

**Shoulders and torso.** Before, each arm was moved as one stiff piece by its wrist, and nothing held the other end. Measured, the
resting left shoulder was 11 cm to the right of the eye, and in a run the two shoulders changed sides. `ViewTorso.h` now fixes both
shoulders on a torso that turns with the view: 9.4 cm behind the eye, 19 to each side and 23 below, from Oakum's own joints. The upper
arm is 28.2 cm and the forearm 27. The clips and `ViewHands.h` still say where a hand goes. The solver then places the elbow, so that the
forearm runs into the hand as straight as it can. A shoulder gives a few centimetres with a reach, as a collar bone does, and never leaves
its side. `Solve` lets a bare hand turn slightly to keep the wrist within its limit. `Hang` keeps the hand exactly as it is, which is
the one for a gun. `FWristTwist` still runs last, and the test checks that it moves no bone's position.
The forearm bone takes 30 percent of the hand's roll, at most 45 degrees. `-LooseArms` brings the old arms back for a comparison.
Built and filmed in Unreal at a25c00c: both arms leave the picture on their own side in every action. The resting right wrist looked too
bent there (29 degrees), so its hand was turned to follow the forearm, which leaves 15.

**The closed hand.** The fist is a pose of its own (`ViewHands::Fist`, `FArm::Fist`), used by the right hand at rest and both hands in a
run. Before, `Curl` only added bend to the clip's fingers. That can't make a fist: the fingers stayed fanned with gaps between them,
the tips never reached the palm and the thumb hung beside the index. The angles are fitted on the skin by `Tools/fit_fist.py`. On the
posed mesh, neighbouring fingers press at most .1 cm into each other (.2 cm while idling). The thumb laps over the front of the
index and middle fingers with its nail outwards, fitted separately on the same skin and set by hand. Three earlier thumbs failed: straight
along the index it stuck out like a pointer, with a 77 degree bend about the palm's width its end folded sideways, which left a stub, and
lying lower across the fingers it left a dark slot under the index's tip. The
index's end joint is bent 54 degrees, so that the finger fills the hollow the player looks into.

**The thumb.** Its two outer joints bend about the width of its nail, which on this hand is mostly the palm's normal: about (.38,-.35,.86)
at the middle joint, 70 degrees away from the other fingers' axis. `Bend` therefore has a `Lean` for the thumb. The clips tuck the open
hand's thumb under the palm, where the player sees it end on, as a short cone. `Lay` puts it beside the index with the nail in sight.
The same share turns the little finger's knuckle 15 degrees back and closes its other two joints by 10 and 4 (`Crook`): its tip used to show
alone under the thumb's base, and two judges took it for a lump. Built and filmed in Unreal on 24 December: it is gone.
`Aside` swings it a little further out while the fist closes (`Shutting`), so that the fingers pass it. While the fist opens the thumb
leaves first and needs no swing; with one it looked like a thumbs-up after every run. It has to be shut by the time the hand has turned
over, or it hangs under the fist for a frame or two after the seed and the reach. That is why `Closing` starts it at .2 and why the
fingers follow each other closely. On the skin, in every fidget, 70 drift samples, the run and both changes, the thumb presses at most .12 cm
into the fingers; with the first thumb it was .59.
In a run the fists are seen from behind, and there this thumb stood out sideways past the index, like a hitchhiker's. `Snug` leans its
first joint 18 degrees further back, which draws the tip 1.5 cm in. Only `Sprint` asks for it: at rest a lowered thumb opens the dark gap
under the index again. Bending the whole thumb instead pushed its tip .5 cm into the fingers.
The bones sit a little lower than the targets, because the skin over the knuckles stood too high in the first film. The
little finger closes first and the thumb last, so it folds over the others and not through them. The right hand is rolled 20 degrees
less than before, because straight from behind a shut fist looks like a mitten; now the curled index shows. Judge it through the
game's own lens and close up. A long lens and a contact sheet each passed a fist that was wrong.

**Walls.** The player is stopped 22 cm from a building's face, and shutters and posts stand up to 20 cm out from it, so the eye can come
within a few centimetres of one. No scale keeps a hand out of that. Each hand is therefore lowered out of the picture as its own side
closes in, from 26 cm of clear ground down to 8 (`Tucked`): back first, then down, in about a quarter of a second. It comes
back only when the wall has been gone for 1.2 seconds, and more slowly. Before, it followed the distance directly, and along a row of posts
the hands popped in and out within three frames of the film. A hand at rest goes down 15 cm, a running fist 24 and a gesture 34, which is
what each needs to leave the picture; with 15 for all, gestures poked up over the bottom edge for a few frames. A moving player's wall is
seen .2 seconds of walking earlier (`Lead`), or a post reaches the hand before it is down. `BoroughCamera` measures it on the map that
stops the player. An arm in the middle of an action is lowered too, and both
hands go down together while they hold the seed: the film of f2c2750 showed a post slicing a palm that wasn't. The old square has no such map.

**A blade in the right hand.** dyl asked for one on 24 December 2026. The blade itself is made elsewhere; this is how he holds it. It was fitted
in Blender. dyl chose the design called Mended. `ViewBlade.inl` puts it in the game when `SK_Mended` is in
`/ThenarHands/Mended` or `/Game/Workshop/Armoury/Mended`, and sets `FView::Armed`; without them the hand is the plain fist it was. Caps Lock puts it away and takes it
out, `-NoBlade` leaves it out, `view_film.py --blade` films it. Built and filmed in Unreal on 24 December.
The grip was refitted to the thicker hand and filmed with it in Unreal on 25 December: the fingers close cleanly on Mended.

Four more blades share Mended's handle: Heron, Reeds, Crescent and Tide. `-Blade=Heron` puts that one in the hand if it is installed, and
Mended if it isn't. For a film: `view_film.py heron1 --blade --stairs --more=-Blade=Heron`. In Blender, on the posed skin, Heron, Reeds and
Tide pressed in no deeper than Mended (1.4 mm at rest, 2.3 in the run). Crescent's handle widens sooner towards the pommel, so there the index
went 3.6 to 4.3 mm in on the hand with real sizes and 2.6 to 3.2 on the plain one, on the side away from the eye. Those are
the numbers of the grip before 25 December; the other blades aren't measured in the new one. At rest Crescent's tip
stands 5 cm further ahead of the eye than Mended's, which is under 2 cm at the size the hands are drawn, so the distance kept from walls stays.

- Hold: reversed, read off four Dishonored screenshots. The pommel points to the middle of the lower edge, the blade leaves on the little
  finger's side and runs out of the picture at the right. The hand itself stays where the fist was (`RestB`).
- Grip: `Hilt`, fitted on the skin by `Tools/fit_grip.py` round a handle 2.7 by 3.4 cm. Every finger, the thumb and the palm touch it, and
  nothing goes more than .17 cm in. Fitted again on 25 December 2026 for the hand with a man's thickness, index 6.2 cm round: in the
  grip before, that hand sank .54 cm into the handle. The skin is measured as the game poses it, bent-joint shapes and all. On Mended's own
  mesh it goes .20 cm in at most (.17 before) and the index stands .08 clear. This grip belongs to that hand: round the thinner one the
  handle sits loosely, the index .2 cm off it. `HiltAt`, `HiltAlong` and `HiltBack` say where the handle lies in the hand. Another handle size
  needs another fit.
- Idle: the same movement as the fist, but the fingers open only .3 as far.
- Run: `RunB` turns the back of the hand up. With the fist's own pose the pommel swung to .57 of the picture's width; now it stays past .61.
- Drawing and putting away: the hand dips out of the picture in .27 s and is back at .73 s, with the blade or without (`Dip`, `Carry`).
  In the first film it took .16 and .44 s, and in two frames the blade seemed to vanish. The seed and the reach need an empty hand,
  so they put it away by themselves, still in .16 s because the action waits for the hand. It comes back at the slower speed.
- No folding: dyl asked on 24 December for the folding to go. The blade comes up and goes down fully open, in the pose it was modelled in.
- Walls: the visible blade reaches 22 cm from the eye, against 16 for a hand. For the right hand a wall therefore counts as 10 cm nearer
  (`BladeReach`). In a sweep from 12 to 40 cm of room, standing and running, whatever was in sight ended at least 9 cm short of the wall.

**Two lenses.** The city is seen at 75 degrees by default instead of 86, in steps from 67 to 91.
The hands always use 70, through Unreal's first-person field of view, so the setting no longer changes their size.
The settings page used to show `70+6n` while the street used `78+4n`. Both now read `ViewHands::WorldFov`.
The bell trial keeps its own camera.

**The eye.** It is lowest on the step sound, also in a run with its longer steps, passes over each foot, leans into a strafe, dips on kerbs and stops, and
opens 4 degrees in a run. It settles level when the player stops; the old bob froze wherever the last step left it.

**The hands lag the head.** They trail a turn by up to about 5 degrees, on springs that are solved exactly, so that
30 and 240 frames a second look alike. They also breathe, and give when the player starts, stops or lands.

**Head movement: Still** turns all of this off, for the eye and for the hands. The framing stays.

## Nothing to fight

dyl, 25 December 2026: "we also need to work out a non fighting mode first person POV where hands and arms and legs and torso can be seen only when
looking downwards".

Putting the blade away (Caps Lock) is that mode. The hands sink out of the picture in about two thirds of a second and stay out, standing, walking and running. Then the
first-person arms are no longer drawn, and the player's own body has its arms and its whole coat: they show by looking down. An action still
brings up the hand it needs, and it goes down again. Taking the blade out brings the hands back. `FView` in `ViewHands.h` decides:

- `Eased()`: the blade is away. `Calm()`: and no action holds a hand up. `Sunk()`: and both hands are out of sight, so they aren't drawn.
- `Own`: 0 to 1, how far the body's arms are back. The two pairs are never in the picture together: the body's arms swing back behind him
  within .14 s before the others come up, and forward again in .3 s after they have gone.
- The body stands 21 cm behind the eye instead of 31. Nearer, the player looks into his own collar; further back, the chest is gone.
- In a run, with the blade out or away, it stands 23 cm behind the furthest the clip carries his neck: 34 cm for the old run (11 cm), 45 for the
  captured one (22 cm). `MeasureRun` in `PlayerRigger.inl` reads that from the clip, so a new run can't open the coat again: on 25 December 2026 the
  captured run did, because the distance was a number fitted to the old one. It grows with the run's own weight in his pose, and never
  moves with the view, or the boots would slide.

Checked in Blender on every second frame of the walk and the run and every eighteenth of the stand, at 25 cm, and 31 for the run too: nothing of the body is higher than 70
degrees under the horizon. The widest lens sees 32 degrees down in a run.

Only where there is a blade to put away and a body with arms (`-Rigger`, tailored). `-NoCalm` gives the empty fists back, `-Calm` starts with
the blade away, `view_film.py --calm` films it. Built and filmed in Unreal
on 25 December 2026: nothing of the body shows ahead, and all of it shows looking down. The hands left in .13 s then, too fast to read; since then they go more slowly. The hollow coat at a run came from the distance above; the new one is checked in Blender and not yet filmed.

## The hand with real sizes

The hand dyl chose on 24 December 2026 is `SK_ThenarFlex` (PR 25, `Docs/HandStudy.md`): today's hand with corrected shapes, on the same 51 bones. It takes
today's angles everywhere: `Fist`, its `Snug`, `Hilt`, `Lay` and `Crook`. The first two versions had thicker fingers and angles of their own;
neither came into the game, and those angles are gone from the code. With `-PlainHands`, or without the mesh, the plain hand is drawn. In the
running fist no digit passes more than 1 mm into another, by the hands branch's sweep. Built and filmed in Unreal on 24 December, without errors.

## The second set of finger motion

`-TendonHands`, or the semicolon key in play, changes the fingers to a second set. The first stays the default. Its model is a tendon-driven
robot hand, [1X's NEO hand](https://www.1x.tech/discover/neos-hands): every joint has its own cord, a push moves it, and it stops where it touches.
Only that principle is used, no footage and no data. `FTendon` in `ViewHands.h`:

- **Closing.** Each finger joint runs on its own spring, the middle joint first and the knuckle last. It stops at the fitted fist or grip, and the
  speed it lands with presses the skin for a moment.
- **Hanging open.** The open hand's fingers hang on slack cords. They trail behind the hand, the tips most: about 5 degrees either way in a walk.
  Standing, each finger also stirs by itself, no two together.
- **Letting go.** As the fist opens, the fingers spring out past where they rest and swing back. The first pull of a closing takes up the slack.
- **Each finger by itself.** Standing, the left hand rolls shut from the little finger to the index and opens again, 1.2 s after the player stops and
  then every 7 s. A reach ends in a grasp, one finger after the other. The index goes less far than the others, or it meets the thumb.
- **Holding.** Closed fingers hardly stir. After a jolt they squeeze a little harder, a moment late.

The end poses are the first set's `Fist` and `Hilt`, so a fault in those poses is in both sets. The clips, the arms and the camera are the same too.
The cords run 50 ms behind, so they are pulled that much sooner. The thumb keeps the first set's timing: on a cord it went 5 mm into the index.
Deepest place on the posed skin of the first `SK_ThenarFlex`: 2.0 mm, against 1.5 mm in the first set, over a rest, a run, a reach and the blade.
The springs alone looked almost the same as the first set from the player's eye. The roll and the grasp are what one sees. Built and filmed in Unreal on 24 December 2026: the roll is clear, the grasp is quick, a walk looks the same in both sets.

## Switches

- `-TendonHands` starts with the second set of finger motion.
- `-LegacyView` brings back the old camera and framing, for a comparison.
- `-WorldHandFov` draws the hands with the city's lens, in case the first-person lens misbehaves.

## Seen in Unreal

This is the first version, before the screenshots. Compiled and filmed on 23 December 2026, on the same 14 second walk with the old and the new view.

1. A closed finger lifts 3.28 cm in the log. `WRONG WAY` there would mean that the importer turned the axes.
2. The hands keep their size and place at field of view 67, 75 and 91.
3. No sleeve's open end was seen in the street takes, with the plain or the embroidered sleeve.

Not looked at: hands and seed together from close up, long open views with the nearer near plane, and play by hand rather than from a script.

The guns' arms are a separate pair and are not on this lens. A gun, its glass, its steam and its arms have to change together.

To film the same walk before and after: `python Tools/view_film.py new --stairs` and `python Tools/view_film.py old --stairs --more=-LegacyView`.
`--idle` films a long stand with one reach. `--sleeve` carries the left arm out to where its elbow and upper sleeve show, which play never does. `--wrist` brings the left wrist close to the eye and turns it, then holds the arm out with the inside up so that the straps show, 9 s at 2560 by 1440.

## Walls

The hands are drawn at 0.35 scale from the eye, with the near plane at 3.5 cm instead of 10. They look the same, but stay in front of a wall. Seen in Unreal against a shop front, on the same walk: at full scale the left hand went into the wall, at 0.5 it still did in places, and at 0.35 with the old near plane the sleeves were cut open. With both changes only a post sticking out of the wall still covers a hand, in 2 of 30 frames looked at. No added flicker was found in one still street view; long open views have not been checked.
