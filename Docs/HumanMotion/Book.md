# How People Move: a working book for Torrid

Written for Torrid in our own words. Each number says where it comes from: **[n]** is a source listed at the end,
**(ours)** was measured by `Tools/human_motion` from 18 people in the Carnegie Mellon motion capture database, and
**(craft)** is animators' practice that we have not measured. Where the three disagree, trust the measurement for the
body and the craft for the story.

Most of the sources were read as abstracts or excerpts, not cover to cover. Check the paper before leaning on a figure
for anything this book doesn't use it for.

## Chapter 1: What makes movement look alive

A body in motion is one connected machine that pays for every movement. People see this without being taught. In one
study, viewers rated recorded walkers shown as dots of light, played at the speed they were recorded and at others. The
most natural were always the ones where the speed of the walk and the way of walking belonged together [1]. A slow walk
played faster is not a fast walk.

**The Whole-Body Rule.** Never change one number of a walk alone. Speed, step length, step rate, arm swing, knee bend,
hip rise and lean change together. If a system can only scale playback, keep the change small.

How small is not settled. A later study found that viewers reliably picked out sped-up dot walkers only at about 56%
faster or 53% slower [2]. The two studies asked different questions. "Which looks more natural" is the stricter one and
is the one a game faces, so treat 10% as free, 25% as the limit, and make a new clip beyond that (craft; not measured).

**The Four Signs of a Fake.** In the order to check them:
1. *Contact.* A foot slides, floats or sinks. Viewers catch slides of about 2 cm when the ground has marks on it,
   and sideways slides under 2 cm even on plain ground [3]. City paving is ground with marks on it.
2. *Weight.* The hips do not rise and fall with the legs, or they fall sharply as the heel lands.
3. *Order.* Everything starts and stops on the same frame.
4. *Sameness.* Every step, every person and both sides are copies.

**Realism is not the average.** The average of many people is smooth and symmetrical, and nobody walks like it. Aim for
"inside the range of people", never "nearest to the middle".

## Chapter 2: The walk cycle in numbers

A **stride** is heel strike to the next heel strike of the same foot: two steps. **Stance** is the part with the foot
down, **swing** the part in the air, **double support** the two moments when both feet are down.

Healthy adults at their own pace: 1.43 m/s, 118 steps a minute, stride 1.44 m (the women in the study), stance 60.6% of the stride,
double support 21% [4]. The walk below comes from our captures, for a leg of 0.90 m (ours). Our method finds toe-off a
little late, so its stance and double support read higher than a force plate's; compare characters only with this table.

| | slow, 0.95 m/s | normal, 1.35 m/s | brisk, 1.75 m/s |
|---|---|---|---|
| steps a minute | 87 | 107 | 115 |
| stride | 1.30 m | 1.53 m | 1.76 m |
| stance (our method) | 68% | 66% | 64% |
| thigh swing, back to front | −17° to 29° | −19° to 31° | −23° to 34° |
| most knee bend, at 76–78% | 68° | 71° | 73° |
| hips rise and fall, twice a stride | 2.3 cm | 2.9 cm | 4.5 cm |
| hips sway side to side, once a stride | 7.4 cm | 5.3 cm | 2.8 cm |
| hips turn about the upright axis | 9° | 9° | 15° |
| arm swing at the shoulder | 13° | 26° | 49° |
| elbow, least to most bend | 26° to 38° | 20° to 44° | 14° to 62° |
| feet apart, side to side | 12 cm | 13 cm | 11 cm |

The rise and sway agree with a separate laboratory study: from 0.7 to 1.6 m/s the body's centre rises more (2.7 to
4.8 cm) and sways less (7.0 to 3.9 cm) [5].

**The Eight Moments of a stride** (percent of stride, near foot):

| moment | when | what must be true |
|---|---|---|
| Heel strike | 0% | leg nearly straight, toes up about 28° (ours), the hips near their lowest |
| Loading | 0–12% | knee gives 10–20° to take the weight, the foot lowers flat |
| Mid-stance | 12–30% | leg passes under the body, hips highest near 25–30% |
| Late stance | 30–50% | heel leaves the ground, thigh reaches well behind the body |
| Push-off | 50–62% | the *far* heel has landed; the knee starts to bend *before* the toe leaves |
| Early swing | 62–75% | knee bends most, foot at its steepest |
| Mid-swing | 75–87% | the toe passes low over the ground |
| Late swing | 87–100% | the knee straightens, then the thigh stops and eases back before the heel lands |

**The Two Knee Waves.** The knee bends twice: a small wave as weight arrives and a big one in swing. If the knee has one
wave, or a third, the walk is wrong. A knee locked straight in loading reads as a march.

**Fast is not quick.** People speed up by taking longer steps *and* more steps. Past roughly 2 m/s, about 135–140 steps
a minute, they would rather run [6][7]. The useful measure is speed against leg length, v²/(g·leg), and the change comes
near 0.5 [7]. A character moving at 2.2 m/s in a walk is moving at a speed where most people have started to jog.

## Chapter 3: Contact and weight

**The Rolling Foot.** The foot is a rocker: heel, flat, ball, toe. During stance the point that carries weight stands
still and the ankle moves *over* it. So do not lock the ankle. Lock whatever part of the sole is pressed down, and let
the ankle's path follow from the pitch of the foot. This is how `walker.py` keeps the soles from sliding.

**Hips come from the legs.** The body goes over the standing leg like an upside-down pendulum. What sets the rise and
fall is leg length, the roll of the foot and the length of the step. The pelvis tilt and the first knee wave come at the
wrong moment to lower it; they soak up the shock [8]. Practical order: place the feet, roll them, then let the hips ride
as high as the standing leg allows. Never key a bounce and then drag the feet to it.

**Weight tests.**
- At heel strike the hips slow down smoothly. A sharp dip there is the commonest fault in hand-made walks.
- The hips move over the standing foot before the other foot lifts.
- The pelvis drops a little on the side of the leg that is *swinging*, about 4–5° (ours). Reversed, it reads as a limp.
- A heavy load or armour lowers the hips, widens the feet, lengthens double support and shrinks the arm swing (craft).

**Fix order for sliding feet.** First match step length to real speed. Then roll the sole. Use leg IK last, only for the
rest. Viewers preferred a corrected foot to a sliding one however large the correction was [3], but locking hides a
wrong stride; it doesn't mend one.

## Chapter 4: The upper body

**Arms swing because legs do.** Each arm swings with the opposite leg. It costs almost no shoulder effort, and it cancels
the twist that the legs put into the body. Holding the arms still raised the energy used by 12%, and swinging them with
their own leg by 26% [9]. So the swing is a pendulum driven from the trunk: loose, a bit late, and bigger with speed.

**The Drag Chain.** Pelvis, then chest, upper arm, forearm, hand. Each one follows the last. The forearm is most bent at
the front of the swing, at about 50–60% of the stride (ours). A straight, stiff arm that swings as one piece reads as a
toy soldier.

**Counter-turn.** The pelvis turns with the swinging leg and the shoulders turn against it. Both are small: 9° and 7° at
a normal pace (ours). Large shoulder turns are swagger, not walking.

**The Quiet Head.** The body moves so that the eyes can stay still. People hold the head level within about 20° through
walking, running and hopping [10], and in walking its nod turns opposite to its rise so the gaze stays put. If the head
copies the chest, the character looks like a bust on a cart. In our captures the head nods only 2–3° a stride (ours).

## Chapter 5: Variation

**No two steps match.** Stride time varies by about 2% in healthy adults [11], 2.4% in a study of 545 people [4]. The
changes are not random jitter: a stride resembles the strides around it, over hundreds of steps, and the pattern vanishes
when people walk to a metronome [11]. So vary slowly. Smooth drift that lasts several strides looks human; fresh noise
on every frame looks like a fault.

**No two sides match.** Left and right differ by about 2% in swing time [4]. Give each character a fixed, small lean to
one side of their movement and keep it for life.

**The Three Layers of variety**, from slow to quick:
1. *Who:* fixed for a person. Lean, arm carriage, toe-out, bend, lopsidedness.
2. *How they are:* minutes. Mood, load, tiredness, weather.
3. *This step:* drift in time, width and arm swing.

A crowd needs layer 1 most. Playing one clip at different start times is not variety.

**Loops.** One perfect stride on repeat is heard as a machine. Loop at least 6–8 strides (craft).

## Chapter 6: Starting, stopping, turning

**Starting.** Before the first foot lifts, the body has already begun. Pressure moves *back* and *towards the foot that
will step*; that tips the body forward and over the standing leg [12]. On screen: a small lean, a shift of the hips over
the standing foot, then the heel comes up. A character that leaves the ground from a balanced pose looks pulled.

**Stopping.** Stopping takes a braking step in front of the body. The trunk carries on a little and settles. Feet
come level last, and often not quite level (craft).

**Turning: The Order of the Turn.** Eyes, head, chest, pelvis, feet. In young adults walking into a 90° turn the eyes led
the reference step by about 400 ms and the head by about 50 ms, with trunk and pelvis after [13]. The body also prepares
during the step before [14].

**Step turn and spin turn.** With the outer foot in front, people step round: wide and stable. With the inner foot in
front, they spin on it. Some people use the step turn at any time because it is steadier [15]. Give the step turn as the
default and the spin only for quick reversals. Never turn the root under a planted flat foot.

**Slow in corners.** Hands slow down where their path curves, roughly with the cube root of the radius [16]. A walking
path looks right with the same habit: slow into the corner, lean in, speed up out of it (craft).

## Chapter 7: Standing still

Nobody stands still. Three things happen at once:
- **Sway**, always. Slow, mostly below 0.5 Hz, and a few millimetres to a couple of centimetres [17].
- **Breath.** Chest, then shoulders, then a trace in the arms. About 12–18 a minute at rest (general knowledge, not
  checked for this book).
- **Resettling.** In half an hour of free standing, people shifted their weight from side to side about every 200 s, and
  made a quick fidget and return about every 50 s [18].

**The Rested Pose.** Weight on one leg, hip pushed out over it, the other knee soft, shoulders tilted the opposite way,
head level (craft). Equal weight on both feet is attention, or a robot.

An idle needs a long quiet base, with rare events on top at uneven times. Constant motion is as false as none.

## Chapter 8: Hands and gestures

**The Smooth Reach.** A hand moving to a target goes nearly straight and its speed rises and falls as one bell. The
smoothest possible path fits this well [19]:
`x(t) = start + (end − start)·(10p³ − 15p⁴ + 6p⁵)`, with p from 0 to 1. Use it instead of a plain ease curve.

**Time follows difficulty.** Small or far targets take longer (Fitts's law [20]). Grasping has a late, slow approach.

**Lead and follow.** The eyes arrive first, then the hand. The wrist leads the fingers, which trail and settle [21].

**Gestures belong to words.** The stroke of a gesture lands on or just before the stressed word, with a windup before and
a relaxed return after (craft). One clear gesture for a thought beats constant waving.

## Chapter 9: The animator's principles, checked against bodies

Lasseter carried the hand-drawn principles over to 3D [21]. What each one means for a realistic game:

| principle | use here |
|---|---|
| Timing | the first choice; weight is read from time before shape |
| Slow in and out | from muscles and mass; but a foot *lands*, it does not ease into the floor |
| Anticipation | real in starts, jumps, throws; keep it small, and cut it for a player's own input |
| Follow-through and overlap | the Drag Chain; offsets of 1–4 frames at 30 fps (craft) |
| Arcs | joints turn, so ends move in arcs; the wrist's path is a good test |
| Squash and stretch | on people, only as the spine, knees and coat |
| Exaggeration | push the *pose*, keep the physics |
| Secondary action | must never hide the main action |

**Work layer by layer from the hips out,** not whole pose to whole pose: in 3D the curves between poses matter as much
as the poses [21].

## Chapter 10: Machines that walk

Dryhands must be clearly mechanical. Take the rules above and break them **on purpose, one by one, and in the open**:

| people | Dryhand |
|---|---|
| joints overlap | joints move in turn, each starting as the last one stops |
| speed eases in and out | constant speed between stops, a short hard stop, a tiny ring after it |
| hips ride the leg's arc | hips stay level, or step between two heights |
| foot rolls heel to toe | flat sole set down and picked up whole |
| arms swing loosely | small swing linked to the legs by gears, exactly in time |
| the head stays level by itself | the head turns in clicks |
| steps drift | every step equal; the *rate* sinks as the spring runs down |

Two rules stay unbroken even so: feet never slide, and weight stays over the standing foot. A machine that slides looks
like a bug. A machine that never varies looks like a machine.

**The uncanny middle.** The worst choice is almost human. Judge a Dryhand by how *far* it is from people.

## Chapter 11: From capture to game

**The pipeline.** Capture → joint angles → the character's own bones → contact solve → loop → engine.

- **Carry over angles, not positions.** Then rebuild the feet, because other bones give other foot positions.
- **Compare at equal effort.** Divide lengths by leg length and speed by √(g·leg), or a tall body looks odd to the measure
  for being tall.
- **Low harmonics carry a walk's outline, not its life.** Nine sine waves draw a stride closely enough for the eye and for
  a distance score. Critics still caught walks rebuilt that way: how the small quick parts of all joints belong together is
  what goes missing. Use the waves to *change* a captured stride, not to replace it (ours).
- **Averages shrink.** People peak at slightly different moments, so the mean curve is too flat. Give the size back.
- **Changing clips.** *Inertialization* cuts at once to the new clip and lets the old difference fade, instead of
  blending two clips; it was made for Gears of War 4 [22]. Change clips when the same foot is in the same phase.
- **Motion matching** searches many captures for the frame that best fits the pose and the path ahead [23]. It needs a lot of data. Clips with matched phases are enough for a few speeds.
- **Stride warping** in Unreal stretches a stride to the real speed [24]. A help for small gaps, not a second gait.

**Licences.** CMU's database may be used in a product that is sold, but not resold as data. 100STYLE is CC BY. LAFAN1 and
Bandai Namco's sets bar commercial use, and SFU's and AMASS do too: measure with them at most, never ship.

## Chapter 12: Judging, and the self-play loop

**A number first, eyes last.** Use numbers to throw out bad walks and people to pick among good ones.

**The Two-Number Judge.** *Distance* is how far the whole stride is from typical people at that speed. *Worst parts* is how
odd the three oddest joints are. You need both: a walk with its hips on rails has a perfect distance, because 33 of its 34
parts are right (ours).

**Test the judge before the walk.** Feed it real people it has not met, and spoiled captures. If it passes a knee that
bends 60% as far as it should, know that before you trust it.

**The Loop.**
1. Make many walks.
2. Train a critic to tell them from people.
3. Read *why* it can tell. That is the to-do list.
4. Change the settings until the critic and the judge are fooled.
5. Train a new critic. Keep the old ones too, or the walker goes round in circles.
6. Stop when new critics are guessing.

**The Untouched Control.** Before trusting a critic, give it real walks and call them ours. It must score 50%. Our first
critic "caught" untouched real people 90% of the time, so nobody could have passed it. It had learnt who was in the cast,
not what was fake. The cure is the same people on both sides: learn on some people's walks against ours made from those
people, then test on other people the same way. One walk against one walk, never against an average of many (ours).

**Keep the Steps Whole.** Our first walker rebuilt people from averages and a few main directions, and critics caught it
about 90% of the time whatever we tuned. The next kept one person's captured steps whole and changed only their speed, by up
to 0.3 m/s. Critics scored about 50%. Mixing in a quarter of someone else's habits brought it to 53 to 57%, a half to 57 to
61%. Tuning sixty joint settings against the critic only made walks *easier* to catch. So: pick the right person, move their
steps as little as possible, and let the feet be solved again on the new body (ours).

**The Shared Blind Spot.** If the real walks reach the critic through your own tools, it can't see what those tools do wrong.
Ours bent every standing knee 11 degrees too much, in both casts, and the critics said "can't tell". People saw it at once.
Compare each capture with itself after every step of the pipeline, and show the raw capture to eyes too (ours).

**The Sealed Exam.** Put some people aside before the first walk. Use them once, at the end. A result on people you tuned
against proves nothing.

**What it can't tell you.** A critic sees joints. It doesn't see cloth, skin, faces, the camera or the story. Finish with
the walk on the real body in the real street, beside the real person, and ask someone who doesn't know which is which.

## Sources

1. Troje and Lau, "Perceived naturalness of human motion depends on internal consistency", Journal of Vision, 2012. https://jov.arvojournals.org/article.aspx?articleid=2141113
2. Misumi and others, "Detecting unnaturalness in biological motion with altered playback speeds", Journal of Vision, 2025. https://jov.arvojournals.org/article.aspx?articleid=2810924
3. Pražák, Hoyet and O'Sullivan, "Perceptual evaluation of footskate cleanup", SCA 2011. https://mprazak.info/assets/sca2011.pdf
4. Rößler and others, COmPLETE cohort reference values, Gait & Posture, 2024. https://doi.org/10.1016/j.gaitpost.2024.01.005
5. Orendurff and others, "The effect of walking speed on center of mass displacement", JRRD, 2004. https://doi.org/10.1682/jrrd.2003.10.0150
6. Chase and others, "Cadence as an indicator of the walk-to-run transition", Human Movement Science, 2023. https://pmc.ncbi.nlm.nih.gov/articles/PMC10526715/
7. Kram, Domingo and Ferris, "Effect of reduced gravity on the preferred walk-run transition speed", J. Exp. Biology, 1997. https://doi.org/10.1242/jeb.200.4.821
8. Gard and Childress, "What determines the vertical displacement of the body during normal walking?", 2001. https://doi.org/10.1097/00008526-200109000-00009
9. Collins, Adamczyk and Kuo, "Dynamic arm swinging in human walking", Proc. R. Soc. B, 2009. https://pmc.ncbi.nlm.nih.gov/articles/PMC2817299/
10. Pozzo, Berthoz and Lefort, "Head stabilization during various locomotor tasks in humans", Exp. Brain Research, 1990. https://link.springer.com/article/10.1007/BF00230842
11. Hausdorff, "Gait dynamics, fractals and falls", Human Movement Science, 2007, https://pmc.ncbi.nlm.nih.gov/articles/PMC2267927/ ; the 2% figure: Hausdorff, 2009, https://pmc.ncbi.nlm.nih.gov/articles/PMC2719464/
12. Yiou and others, "Balance control during gait initiation", 2017. https://pmc.ncbi.nlm.nih.gov/articles/PMC5696609/
13. Baker and others, head-first strategies in walking turns, Frontiers, 2020. https://doi.org/10.3389/fspor.2020.00022
14. Xu, Carlton and Rosengren, "Anticipatory postural adjustments for altering direction during walking", 2004. https://doi.org/10.3200/jmbr.36.3.316-326
15. Hase and Stein, "Turning strategies during human walking", J. Neurophysiology, 1999. https://journals.physiology.org/doi/full/10.1152/jn.1999.81.6.2914
16. The two-thirds power law, in Richardson and Flash, J. Neuroscience, 2002. https://www.jneurosci.org/content/22/18/8201
17. Yamamoto and others, "Universal and individual characteristics of postural sway", 2015. https://pmc.ncbi.nlm.nih.gov/articles/PMC4393163/
18. Duarte and Zatsiorsky, "Patterns of center of pressure migration during prolonged unconstrained standing", Motor Control, 1999. https://journals.humankinetics.com/view/journals/mcj/3/1/article-p12.xml
19. Flash and Hogan, "The coordination of arm movements", J. Neuroscience, 1985. https://www.jneurosci.org/content/jneuro/5/7/1688.full.pdf
20. Fitts, "The information capacity of the human motor system", 1954. https://doi.org/10.1037/h0055392
21. Lasseter, "Principles of traditional animation applied to 3D computer animation", SIGGRAPH 1987. https://doi.org/10.1145/37401.37407
22. Bollo, "Inertialization", GDC. https://www.gdcvault.com/play/1025331/Inertialization-High-Performance-Animation-Transitions
23. Ubisoft La Forge, "Introducing Learned Motion Matching", 2020. https://www.ubisoft.com/en-us/studio/laforge/news/6xXL85Q3bF2vEj76xmnmIu/introducing-learned-motion-matching
24. Epic Games, "Pose Warping in Unreal Engine". https://dev.epicgames.com/documentation/en-us/unreal-engine/pose-warping-in-unreal-engine

Motion data: the data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from
NSF EIA-0196217.
