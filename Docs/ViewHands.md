# First-person camera and hands

The player's own eye and bare hands, reworked on 23 December 2026 to play closer to Dishonored.
Seen in Blender only so far. Nothing here has been compiled or run in Unreal yet.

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

**Framing.** Hands come in from the lower corners with the back of the hand to the eye, and the middle stays clear.
They drop out of the picture five seconds after the last action or run. A run brings up two closed fists. Each finger bends about its own width. Bent about the palm's width, the index cones out and the fist looks like a claw. The clips bend the wrists 30 to 41 degrees. `FArm::Straight` takes out 65 percent at rest and in a run and 45 percent in the seed clip, by swinging the forearm. The hand and the seed stay where they are.
The Toll is drawn back for a tenth of a second and then thrown, palm to the street.

**Two lenses.** The city is seen at 75 degrees by default instead of 86, in steps from 67 to 91.
The hands always use 70, through Unreal's first-person field of view, so the setting no longer changes their size.
The settings page used to show `70+6n` while the street used `78+4n`. Both now read `ViewHands::WorldFov`.
The bell trial keeps its own camera.

**The eye.** It is lowest on the step sound, passes over each foot, leans into a strafe, dips on kerbs and stops, and
opens 4 degrees in a run. It settles level when the player stops; the old bob froze wherever the last step left it.

**The hands lag the head.** They trail a turn by up to about 5 degrees, on springs that are solved exactly, so that
30 and 240 frames a second look alike. They also breathe, and give when the player starts, stops or lands.

**Head movement: Still** turns all of this off, for the eye and for the hands. The framing stays.

## Switches

- `-LegacyView` brings back the old camera and framing, for a comparison.
- `-WorldHandFov` draws the hands with the city's lens, in case the first-person lens misbehaves.

## Seen in Unreal

Compiled and filmed on 23 December 2026, on the same 14 second walk with the old and the new view.

1. A closed finger lifts 3.28 cm in the log. `WRONG WAY` there would mean that the importer turned the axes.
2. The hands keep their size and place at field of view 67, 75 and 91.
3. No sleeve's open end was seen in the street takes, with the plain or the embroidered sleeve.

Not looked at: hands and seed together from close up, long open views with the nearer near plane, and play by hand rather than from a script.

The guns' arms are a separate pair and are not on this lens. A gun, its glass, its steam and its arms have to change together.

To film the same walk before and after: `python Tools/view_film.py new --stairs` and `python Tools/view_film.py old --stairs --more=-LegacyView`.

## Walls

The hands are drawn at 0.35 scale from the eye, with the near plane at 3.5 cm instead of 10. They look the same, but stay in front of a wall. Seen in Unreal against a shop front, on the same walk: at full scale the left hand went into the wall, at 0.5 it still did in places, and at 0.35 with the old near plane the sleeves were cut open. With both changes only a post sticking out of the wall still covers a hand, in 2 of 30 frames looked at. No added flicker was found in one still street view; long open views have not been checked.
