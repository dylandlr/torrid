# The run and the seed: a study of fluid motion

dyl, 24 December 2026: "running and seed touch animation both need major overhaul and a study on animation fluidity".
The motion is in `Source/Torrid/ViewFlow.h`; `ViewArms.inl` puts it on the arms and `Tools/test_view_hands.py` checks it.

## What was wrong

Measured on the first-person arms at 60 frames a second, with the clips the game played until now.

- **Run.** 263 steps a minute. The step was 1.36 m at every speed, so a run was a walk played fast. Both fists went up and down one
  straight line in the picture, exact mirror images, every stride the same, with wrist and fingers rigid. The eye rose and fell 2.3 cm.
- **Stop.** The fists were dropped within 0.18 s from up to 150 cm/s, and then crept to rest.
- **Seed.** The left hand shot up in 0.13 s at some 140 cm/s and then stood still for most of a second. The right came in at one
  speed with an open hand, and went back the way it came. The finger pressed the palm beside the seed, 2.4 cm off. The eye took no part.

## What the sources say

- **Steps.** Strides a minute = 75.01 + 3.006 v for 256 runners between 1.6 and 4.7 m/s (van Oeveren and others, 2019). At the game's 5.96 m/s
  that gives 186 steps a minute, 1.92 m each. This is beyond the measured speeds, so it is an extension.
- **Arms in a run.** Shoulder and elbow don't work in step: the elbow opens as the arm goes one way and has two bends in each cycle
  (Hinrichs 1982; Yegian and others 2019). Upper and lower arm run almost half a cycle apart (van Wegen 1998). The hands come in towards the midline in front.
- **Reaching.** The hand's speed is a bell, and its path the one with the least jerk (Flash and Hogan 1985). At a small target it brakes for
  longer than it speeds up (Milner and Ijaz 1990).
- **Changing over.** A cross-fade averages two motions and forgets the hand's speed. "Inertialization" carries the difference and the speed
  over and lets them die away (Bollo, "High Performance Animation in Gears of War 4", SIGGRAPH 2017).
- **First person.** Talks on Mirror's Edge Catalyst, Destiny and Overwatch agree on this much: the camera stays calm and the hands carry the
  rhythm; motion runs in arcs, overshoots and settles; pauses stand against quick moves; no two steps are the same.

## What it does now

**One step for eye, arms and ear.** `FView::Steps` counts footfalls and is whole as a foot lands. `StepLength` gives the walk
(1.5 m/s) .805 m, 112 steps a minute, and the run 1.92 m, 186. The step sound asks `Footfall`. The Court's step is fixed at 152 cm by its own sound, so there `FWalk::Step` says so.

**The walk.** 1.36 m a step was a run's step at a walking pace. People walk with a step in proportion to how often they take one, about .0065 m
for each step a minute at any comfortable speed (Int J Rehabil Res 34:265, 2011; Sekiya and others, J Hum Mov Stud 30, 1996; Murakami and
Otaka, J Phys Ther Sci 2017). Oakum's is .0072, which gives him the 161 cm stride of his
new walking clip (#55) at 1.5 m/s. So step = sqrt(.0072 x 60 v), never under .45 m; from 3.5 m/s the run's rule gives the longer step and takes over.
At 1.5 m/s the head of a walker moves close to twice a second (Hirasaki and others 1999), and now the eye does. Because the steps come faster,
eye and arms move about 15 % less in each: the eye goes up and down 2.2 cm, about as fast as before at 2.23 m/s and 1.36 m.
Built and filmed in Unreal on 25 December: with .0065, .76 m a step; in the film the street moves 1.9 times a second.
The change to .805 m is not filmed.

**The run** (`Running`). Rebuilt on 25 December 2026 from captured runners, see the last section. Each arm is a pendulum: the hand goes back
and forth over one low arc, thumb up, fist drawn in, elbow bent, and comes up into the lower corner of the picture in turn with the other.
It lingers at the ends. The hand with the blade swings four fifths as far and is jolted harder, and the blade lies back along the forearm.
The run builds up over four tenths of a second. The eye moves 1.7 cm.

**The seed** (`FSeed`). Rebuilt on 25 December 2026, see the last section. It lasts 2.3 s, which was 1.6 s:

| s | left hand | right hand | eye |
|---|---|---|---|
| 0 to .3 | comes up half on its side, loosely closed round the seed | starts out, wrist first | goes to the seed |
| .3 to .7 | rolls open from the little finger to the index | turns over on the way; thumb and index open to two thirds of their reach | |
| .7 to .98 | gives a little as it is touched | comes down on the seed from above the palm, slowly; thumb there first, then the index; holds before it lifts | nods |
| .98 to 1.7 | springs up, loosens, half closes and goes | lifts the seed in an arc and turns its flat side to the eye; thumb and index rub it once | comes up with it |
| 1.7 to 2.3 | out of the picture | takes the seed away, down to the right | |

The clip gives only the seed's size (`FSeed::Key`). Every finger joint has whole poses of its own (`FSeed::Whole`), so the empty fist and the clip leave
nothing in them. The right hand's place is worked out from the left palm until it lifts, and the seed hangs on the bones (`FViewArms::Carry`): in
the left palm, then between the right hand's fingers.

**Between motions** (`FGlide`). Into and out of a run and a seed nothing is cross-faded: the hand keeps the speed it had, less the new
motion's own, and both the distance and the speed die away on the least-jerk curve in 0.3 to 0.46 s. Other actions still cross over in
0.18 s. Walls lower the hands as before, and "Head movement: Still" stills the eye and the sway but not the run and the seed themselves.

## Numbers

Preview in Blender, same input for both, wrists at 60 frames a second. "Change" is the largest difference in speed between two frames.

| | before | now |
|---|---|---|
| Steps a minute in a run | 263 | 186 |
| Stop: change, left / right (cm/s) | 33 / 44 | 8 / 10 |
| Seed: peak speed, left / right (cm/s) | 143 / 119 | 65 / 40 |
| Seed: change, left / right (cm/s) | 51 / 36 | 14 / 14 |
| Fingertip to seed at the press | 2.4 cm beside it | on it |

The first build in Unreal (24 December) showed two faults that the numbers had missed. The thumb stood out like a thumbs-up for a tenth of a
second as the fist closed for a run; now it folds with the fingers. And the finger crossed the seed on its way in, rose, and came down again; now
it comes in above the palm. The bare right fist also looked open while he stood, because the idle motion lifted the thumb off the index. It stays shut now.

A blind judge then saw five moments from the films of the old and the second new version, as frames without names. It preferred the **old** one
in four: the start of the run, the run, the stop, and narrowly the first half of the seed. Only the end of the seed went to the new one.
It liked the new, slower rhythm. The rest had plain causes, which were measured and changed:

- The hands swung too low. The left was below the picture 26 % of the time and the right 42 %, against 0 and 17 % before. Now 0 and 3 %.
- A run that stopped dropped the left hand out of the picture and brought it back. Now it stays in.
- The hand never closed over the seed, so the seed vanished from an open palm. Now it closes first.
- The blade left within two frames, and the right hand came up as fast. Both take longer now.
- The finger hovered too high and too long over the seed.

That version was built, filmed and judged the same way against the same old film: the **new** motion won four of five. It lost the first half
of the seed: the right hand came into the picture within three frames, then waited ten above the seed. Now it rises over five frames and moves
all the way to the touch, the finger is clear before the palm closes, and the closed hand goes lower before it opens again. Filmed and judged a third time, the seed alone: the new motion won both halves, the first one narrowly, so
it now wins all five.

That judge saw the fist open again at the edge of the picture, without the seed, and the left fingers close against the finger that was
still leaving. Since then the palm closes a little later and the fist goes out of sight before it opens. This last step was built and filmed in Unreal
on 25 December.

These numbers show smoothness, not looks. Looks were judged from frames and films.

## The second study of the run, 25 December 2026

dyl: "study some running running animations for first person and get them implemented".

**Measured.** Six people running at 2.7 to 4.2 m/s in the CMU motion capture database (subjects 2, 9, 35, 104, 127 and 128).

- The wrist travels 25 to 52 cm forwards and back over a low arc, 17 to 18 cm either way in the first harmonic. It rises 3.6 to 6.4 cm twice in a stride,
  lowest in the middle, and 2.5 to 4 cm once. So a swing over one arc, not a loop: our first version was an ellipse with the back of the hand up.
- The forearm swings by some 70 degrees. The elbow is tightest in front, 41 to 72 degrees between the bones, with the fist 20 to 30 degrees in towards the middle.
- One stride differs from the next by 12 to 13 %, left from right by up to 25 %.
- The hands stay 28 to 60 cm under the eyes. A real runner looking ahead doesn't see them.

**Read.** At a sprint the shoulder goes 34 degrees forwards and 76 back (Lusby and Atwater 1983). The arms follow the trunk like weights on springs
(Pontzer and others 2009). DICE put motion capture on the head for Mirror's Edge and dropped it, because the arms were hardly in the picture; every clip
was then worked over by hand and the camera kept as still as it would go. On Destiny the camera shifts but doesn't turn, and the middle of the picture stays clear.

**So** the arc is that of a runner (127_06: 4.2 m/s, 185 steps a minute; ours is 186), lifted and shortened until its front half is in the picture.
The shoulders stay where the torso has them, and that decides the rest: a forearm swinging as far as a runner's would break the wrist
(2.8 times its limit in the first try), so it stands at 48 degrees and swings by 4.

| In a run, preview in Blender | Now |
|---|---|
| Left hand in the picture | 64 % of the time |
| Right hand, with the blade and without | 65 %, 54 % |
| Neither hand | never |
| Highest point of a hand's middle knuckle, from the bottom of the picture | .59 |
| Wrist, against its limit | 1.03 at most |

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. No capture is in this repository.

## The study of taking an item, 25 December 2026

dyl, on a picture of the finger pressing the seed: "i dont like this item selection animation. it looks very robotic."

**What was robotic.** One stiff finger pointed at a thing in a flat palm, pressed it like a button, and left. All fingers of a hand turned by one number,
both hands stopped at the same moment, and nothing was taken.

**Read.**

- The hand moves fastest at some 41 % of the way, and thumb and index are furthest apart at some 60 %. Towards small things the last part is slower
  (Smeets and Brenner 1999, "A new view on grasping"). The fingers begin to close at about three quarters of the time (Jeannerod 1984).
- Thumb and index each go to their own place on the thing, on their own path; the opening between them follows from that (Smeets, van der Kooij and Brenner 2019).
- First-person animators say the same from the other side: overlap, so that no two parts start or stop together; an arc for every path; a hand that is never
  quite still; and the thing itself shown plainly, near the middle, for long enough to read (Duffin, GDC 2013, and others).

**So** the seed is taken. The pinch was fitted on the hand's own skin by `Tools/fit_pinch.py`: the pads of thumb and index at the seed's rim, the middle finger
behind it, ring and little finger following. The left fingers open wider while the right hand is among them.

| Preview in Blender | |
|---|---|
| Fastest, left and right hand | 63 and 88 cm/s |
| Fastest joint | 267 degrees a second |
| Seed between palm and fingers while both have it | in one place within .4 cm |
| Deepest that one hand goes into the other | .32 cm for a tenth of a second, .14 cm from .90 s, clear from 1.0 s |

**The item is hidden for .40 s while it is taken**, behind the hand that takes it; .50 s in the first version. A search over the way the hand comes, its lean
about the line between the pads, the place on the palm or the fingers and how far the left fingers bend found no grip at the rim that hides less than two
thirds of it. Grips that show it pinch its flat sides or put one hand into the other. So it is lifted sooner and turned to the eye faster instead.

**Known.** The wrists would have to turn further than they can (1.6 times the limit) while the left hand is at the lower edge of the picture. Built and
filmed in Unreal on 25 December 2026 (caab553): the hands are as in the preview. The seed's own dark brown is hard to tell from skin in the shade.
