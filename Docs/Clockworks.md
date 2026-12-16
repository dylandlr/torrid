# Crick and the Borrowed Knock

*Mechanical work and small impossibilities in TORRID · The Last Rain*

[Watch the six-second study with sound](../Previews/Crick.mp4) · [Inspect the animated model](../Previews/Crick.glb) · [Open the Blender scene](../Art/Crick.blend) · [Forty component briefs](../Art/Clockworks.csv)

![Crick taking a reading from a street pressure tap](../Previews/Crick.jpg)

The spoon is still a finger’s breadth from the pipe when somebody taps it from inside.

Crick stops. A grain of salt climbs the little wooden washer. Then the brass touches, the sound comes a second time and the inspector counts out a bill.

## What exists

The film, rig, model and sound are original local studies. The six-second action has a separate shoulder, elbow, compensated wrist, fluted spoon, moving salt, lens, sunshade, ratchet and bypass tab. Each is editable in [the builder](../Tools/crick.py). The black market and its four records are playable in [Greater Vey](GreaterVey.md). The automata, new clue reactions, seats at the workbenches and schedules below are proposed additions. The [editor street preview](HandCamera.md) places one animated Crick at its pipe. The portable game does not include that machine.

## A job for a kettle

After the canal dried, the city took the dial heads off its unused tide gauges. The water office mounted them on parcel carts and requisitioned every kettle wider than a clerk’s hand. They already had handles. A porter could lift one over a high threshold. Steam from a district main turns the winding shoe at the kerb. A spring carries the machine between stops. Every recovered drop of condensate goes back into the main.

Crick’s replacement shoulder came from a different pot. The inspector lists to port and the Office declined to straighten it. The dip lets its brass spoon reach the last low intake at Ash Stairs. The felt on one wheel was sewn with red thread by somebody who had run out of green. A joke at the depot says the machines are the only people on the street who get their cups without showing a door number.

The machine listens for the ring of a full collector. It has no speech. Its response to somebody standing in its way is to give its handle a small, expectant tilt. Leave the turn open for pedestrians. The machine can always wait.

### The piece nobody ordered

In [Vey’s history](Vey.md#the-forest-under-the-street), the subterranean orchard fed the cisterns and was cut to build the ferries. Much of its wood now lives in handles, rollers and binding strips. The Keeper guards the last seed. Keep that seed singular.

A fitter cut Crick’s insulating washer from the end of a retired ferry batten. Sometimes the wood gives back **the next sound a quarter of a second early**. Always a sound that the same tool is already committed to making. A dead cross-grain washer can do it. Living branches stay ordinary. Dust responds once, at the old tide line. Shut the mechanism down and nothing happens.

A toolmaker blames a split in the grain. The miners have a different test. They hold two pieces of the same board at opposite ends of a room and give only one of them a spoon. The player can see both pieces, but a passing shift cart always crosses the line of sight just as the second piece answers. Keep the two explanations alive. No spell cost, disembodied instructions or generic magical highlight. This clue need never explain why the great clock could hold the storm.

## Playable sequence to build

Start beside the [Ash Stairs meter bridge](../Previews/GreaterVey.jpg) at Kettle Mile. The tram landing and brass drain cover are separate anchors. Use the bridge’s site and edge identifiers from [the street generator](../Source/Torrid/Borough.cpp) together with [its lane name](../Source/Torrid/BoroughGates.inl). A matching sign elsewhere in the region must not summon another Crick.

1. **Follow the red stitch.** A strip of clean stone in the dust leads from the inspector’s wheel to a pressure tap. Six ivory marks, a pause, six, a pause, five. A dull second click comes out of the return pipe. Look at the dial and the eighteenth tab drops sideways. At the tram cover the same side outlet passes through the kerb. The existing descent stays available immediately.
2. **Read the dry intercept.** The collector records eighteen issues. The stamped card in the coffer has a piece of violet thread through its last punch. On a second hearing the player can pick out that buried click among the iron grate sounds. Keep the cue away from dialogue.
3. **Listen at the nameless market.** The broker uses the return line to take one cup from the delivery. Crick stays outside. A second, stationary indicator, driven by the common pipe, makes the same mistake at the market weigh house. Its impression strip survives even if the player misses the sound. The local issue slips and sack of pears remain the second record.
4. **Find the cost.** In the shelter a backlit impression on a wash slip briefly appears before the roller descends. In the old pear cut a mineral cast preserves the same fork as the little washer. Frame the eighteen marks against the stain on the stump. Keep the count on the linen and the miners’ measurements intact.
5. **Return to the market.** Preserve the existing choice. Public registration moves the eighteenth tab into line and pins eighteen claims where an official can read them. The clerk knows where the families live. File a repair order and that cup still takes the side exit, but the names stay out of sight. On the next exterior visit the player can tell what happened before reading the papers again.

These additions only interpret [the existing four levels](../Source/Torrid/BoroughBelow.inl). Leave the day of sale, the Keeper’s debt, Iri’s late infant and the Last Rain endings independent. The numerical echo can trouble a player without proving these are the same children.

### Hooks and safeguards

| Existing state | Proposed physical response | Required test |
| --- | --- | --- |
| Kettle Mile, close street detail | Resolve one persistent site key for the inspector and one reachable dock | Walk to the bridge from both sides and move the local origin during a visit |
| Floor 101, coffer at (−4.65, 17.90) m | Violet thread and delayed pipe reflection | Approach from either bridge. Original interaction and blue route stay clear |
| Floor 102, coffer at (0, 20.58) m | Weight indicator on the side of the existing weigh house near (−4.89, 21.21) m | Keep all six vendor poses and the centre crossing free |
| Floor 103, coffer at (2.80, 15.40) m | Pressure impression on a separate sheet at the wash area | No added prompt over the roll or the amber exit |
| Floor 104, coffer at (−6.10, 20.40) m | Deadwood and salt detail beside the stump | View all eighteen cuts in a still frame. Enter and leave with the sound muted |
| CompleteCase and no settlement | Strip and public/private samples side by side | Only the four original records enable the decision |
| drypublic or temporary Decision 1 | Eighteenth tab stays level. Last sound matches the preceding five | Save, reload, revisit both rooms and listen again |
| drysecret or temporary private decision | Eighteenth tab drops into the bypass. Thread covers the names | Reload from an older save. Repeated visits never subtract resources |
| Visitor session | Read the temporary decision from the living borough instance | Returning to title leaves the story save untouched |

The four rooms are shared by the existing drains. Give the station’s portable inspector a unique identity, and let the pipe and desk indicators do the storytelling below. On streaming out, discard the actor. On streaming back, recover the pose from the clock and the existing verdict. Never advance the case from animation events. All clues remain obtainable through the ordinary cache actions. The field strip is a redundant visual account for players who miss a visit or cannot hear a high click.

## Shift sheet

Use elapsed game time. These are short repeating work observations, independent of the solar clock. Entering an area late samples the correct pose. Freeze the work with the game. A blocked route yields at a marked recess, then a skipped loop restarts only after the pedestrian is clear. Keep machines silent during dialogue, film and reading. Treat the current [pedestrian assignments](../Source/Torrid/BoroughWalkers.inl) as reserved corridors.

| Machine and home | Proposed work cycle in seconds | What the player can learn |
| --- | --- | --- |
| **Crick** at Ash Stairs | Every 72 s. Wind 0–12, roll along a reserved 4 m kerb 12–22, test 22–28, hold the result 28–43, reverse to the shoe 43–53, clear the pressure line 53–72 | The missing cup is a diversion. A second impression appears by the grate when the machine goes home |
| **The shade tailor** above High Narrows | Every 96 s. Traverse 0–18, unfold 18–29, hold 29–69, pleat 69–78, return 78–96 | A patched awning throws parallel lines over an erased rent account. A tenant has left a copy behind the seam |
| **The shift printer** in Tower Exchange | Every 48 s. Feed 0–8, roll 8–14, exhibit 14–38, stack 38–48 | The latest ticket names an actual tenant and floor. Use the lift to check which tenants share a letter slot |
| **The chalk sweep** at Cold Foundry and the Salt Apron | Every 60 s. Comb 0–14, collect 14–24, return 24–38, empty 38–50, rest 50–60 | An unswept crescent marks where the chassis went round an old covered service step. The first brush stroke uncovers its edge |
| **The bell apprentice** in Brassworks | Every 46 s, the inspector’s estimate of a pin minute. Lift 0–11, strike 11–12, wait 12–44, catch 44–46 | The repaired striker arrives late. The clock inspector and an apprentice disagree which bell is wrong |
| **The sounder** on the crew quay | Share [the 360 s harbour shift](../Source/Torrid/HarbourLife.cpp). At 36 the crow turns, at 44 the reed answers Brack’s tuning visit, at 278 the horn opens during the relay test, at 310 it folds | The Gilt Crows can stop a lift. Tide Hounds can call a depth. The two callbacks share a spring, a reminder of who repaired the pier |
| **The last cooper** at the Salt Apron | Every 180 s. Fins breathe at 0, 40 and 80, a saucer mutes the expected fourth tone at 120, the dry ring settles 124–180 | A condenser grew round a vanished orchard trellis. A branch-shaped gap in its housing fits the endgrain in the mine |

Keep the existing [quay heron](../Source/Torrid/Market.cpp) unique. Its optional new folded coverts and lens shutter follow its current animation. The Keeper stays the sole speaking porcelain figure. On an ordinary street, make one worker legible before placing another.

## Production decisions

Use the silhouetted gold heron, the brass horse and the cold shadows of [the trailer shot briefs](../Art/Shots.json) for the mechanical finish. Read the [portrait palette](../Art/StoryArt.md) in small areas of chalk enamel, dried vermilion repairs and teal shadow. The warmest gold belongs on touched metal. The palest salt sits in creases. Exposed horizontal areas collect red dust. No uniform wear pass. Give the market machinery hand-me-down household fittings and keep the high offices obsessively aligned. Show the speed of information moving through counter windows stacked several storeys high.

[The catalogue](../Art/Clockworks.csv) contains 28 modelled, 8 procedural and 4 possible generated components. P0 proves the inspector and its branch reaction. P1 distributes ordinary workers. P2 adds uncommon jobs, P3 unique silhouettes. Each row’s source is an integration target, never a claim that the component already ships. CT_09 and PC_07 in [the city kit](../Art/CityKits.csv) receive the dock and witness disk respectively.

| Assembly | Parts made once | Interchangeable parts |
| --- | --- | --- |
| Three-wheel chassis | Tray, tyres, trailing caster, winding heart, ownership plate | Crank and spoon for Crick, or comb and pannier for the sweep |
| Suspended workers | Dedicated rail, bogie and service shoe | Fan and pleater over shops, printer head at a service window |
| Pressure desks | Ratchet, impression slot, support and strip | Crick’s indicator, a fixed market register or the lobby’s route tape |
| Working monuments | Art-directed housing, free pivot and clear travel envelope | Throat reeds and condenser lungs stay separable. Keep the existing heron rig independent |

### Paid sculpt shortlist

Use the still, a clean turntable and one local material reference per sculpt. Request only the isolated solid. Keep joints, moving lips, gauges, wordmarks, paper and small readable markings under direct control in Blender. No people, backing wall, floating decoration, baked cast shadows or invisible holes at the contact surfaces. Review a clay silhouette at arm’s length before committing another run.

| ID | What a sculpt should solve | Reject if |
| --- | --- | --- |
| CLK_SHELL | Only if the present kettle fails close inspection, try a stronger asymmetrical dent beneath three staple repairs on a recovered enamel bell | The cover replaces the lens, fuses the handle, or erases the list. Skip entirely if the editable local shell wins |
| CLK_CHIME | A flawed cast-bronze blank with a snapped lug and a line of wax inclusions | The tongue or pivot is fused to the casting |
| CLK_BLISTER | A hollow salt relief recording the negative space of three slender roots, one scar visible in oblique light | It reads as fresh vegetation or a second living tree |
| CLK_MOULD | A single monumental olive condenser shell built around the fork-shaped hole of a lost orchard frame | The negative space fills in or the access opening moves |

No credits were used for the inspector. The local study includes prototypes of the chassis, dial, badge, power indicator, arm, washer, spoon, salt and receiver. The final winding mechanism, paper output, actual service shoe, traffic logic and public-verdict variation still need production work.

### Build and inspect

From the project root, use the local Blender installation and the project’s existing FFmpeg executable. The first command creates the editable scene and beauty still. The second renders one frame at a time to an isolated scratch directory and pipes the sequence into a 24 fps H.264 film with locally synthesised stereo audio. The third creates the portable object study. No paid service is involved.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender -b -t 5 --factory-startup --python-exit-code 1 -P Tools/crick.py
& $blender -b -t 5 --factory-startup --python-exit-code 1 -P Tools/crick.py -- --movie
& $blender -b -t 5 --factory-startup --python-exit-code 1 -P Tools/crick.py -- --glb
```

- **Take.** At 24 fps the dry wooden tap at frame 30 leads the brass contact at 36 by 250 ms. The needle advances every four frames from 40 through 108. The last tab tips away with a second, lower sound. The arm comes off the pipe after frame 114. Frame 145 is the next first pose. The MP4 plays frames 1–144. All audio is procedural and is present in the MP4 only.
- **Sockets.** Positive X is forward and the axle root sits on the wheel plane. The receiver in the shot is outside the robot hierarchy. Its local face centre is at (40.820, −15.620, 33.886) cm relative to the robot root. In the game place AM_Dock at the centre of a 64 × 80 × 90 cm recess, with its rear shoe 40 cm behind it. Fold the arm before parking and verify the swept path outside the shoe. No fixture should project into a stair landing, footpath, vendor slot or cab lane.
- **Scale.** The Blender scene uses centimetres. The GLB root converts into metres. Strip the scene’s studio collections on transfer and check the 18 cm front wheel against the editor ruler. The GLB intentionally shows the listening gesture in free space. Use the still or film to see what the plated rim touches.
- **Final conversion.** Rebuild the rolling assembly with one joint per animated rigid cluster. Collapse static fasteners, stamp and trim inside each cluster, bake high-frequency relief once and preserve the silhouettes of the handle, spoon and wheels. Start with one 2K shell sheet and one 2K metal and fabric sheet, a masked aperture and a separate 1K inspection insert. Aim for at most 48,000, 16,000 and 3,500 visible triangles across the three working distances, with sockets and contact points identical. Validate cost with a streetful of moving workers and the player’s hands before setting density.
- **Animation acceptance.** Compare the trolley at 24, 30, 60 and 120 fps on flat stone and a sloping kerb. Wheel angle in radians equals actual surface travel divided by wheel radius. The trailing wheel yaws before a reverse. Quantise the tab motion to elapsed time. If the tap is occupied, retract before swinging the chassis. Add a close, optional caption for the dry knock, ringing contact and the stray lower note. Preserve the wet-hand mystery even for a silent playthrough.

### Portable model checks

The isolated **17,539,120-byte GLB** was opened in a fresh Blender scene. It imported 632 nodes and 12 embedded 1,024 × 1,024 PNG maps. The folded pose measures approximately 64.3 cm by 37.3 cm by 56.1 cm high. The wrist centre rises from 18.4 to 33.9 cm and remains in contact through the count. The exported clip spans exactly six seconds and animates 28 nodes. The [round-trip view](../Saved/Logs/CrickReview.jpg) shows the model after reimport.

All 593 mesh parts have UV coordinates and tangents. Four sets of original seamless surface maps cover forged metal, enamel, felt and pearwood. Each supplies grain multiplied by the local colour, a tangent-space normal and a packed roughness texture. Eighteen materials share those sets. The film’s Blender shaders use continuous object coordinates. The portable model uses projected UV grain and can show differences in mottling and across projection seams. These are review materials. The 224,086-triangle machine still needs consolidated draw calls, final unwraps, LODs and game integration before repeated street placement.
