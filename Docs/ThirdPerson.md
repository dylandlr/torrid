# Third person

A playable view over Oakum's right shoulder, with the steam gun in their own hands. It is not the F6 test camera: those views film the character, this one is for playing.

## Use

| Control | What it does |
| --- | --- |
| F2 | Switch between first and third person |
| Left stick held in, then right stick pressed | The same on a pad |
| Caps Lock | Put the blade away and take it out again, as in first person. A gun always puts it away |
| `-ThirdPerson` | Start in it |

It needs the full character. `Play Torrid.cmd` loads it when its models are on the PC, with `-HandsStudy -Rigger -Weave -RiggerEdition=OakumLeather -ClockHelmet`. With the plain player F2 says so and nothing changes. It works in the streets, indoors, in the court, and in both gun tests (the street cicadas and the bell). Menus, the camera, the inventory, vehicles, the market, the vault and the deck keep first person and give the view back afterwards.

## Rules it keeps

- **The rules never see the camera.** A shot leaves along the player's own eye line exactly as in first person. The camera turns so that the crosshair lies on that line where it meets the target. Every moth or cicada ahead counts, the nearer the line the more, so the picture does not twitch as a flock crosses. With none, it is the wall behind, or 12 m when no gun is out.
- **The gun never leaves the hand.** Guns are drawn before the body is posed, so `Settle` moves the gun to the final hand before anything is rendered. The clip, kick, trigger and reload times are the gun's own.
- **Longer arms keep their hold.** The new body, now the default (`PlayerBuild.inl`; `-OldBuild` for the old one), resizes the arms and hands after `Settle`, which would pull the hands off the gun. `Refit` runs after it: the gun stays where it is aimed, and both arms are solved again with their new lengths, so the knuckles and the reloading fingertip touch it where they did. The blade has no aim, so it goes with the hand. Filmed in Unreal with both guns and the blade.
- **The camera never goes through a wall.** It comes in at once and goes out gently. Beside a wall on the right it moves over the head or to the other shoulder. With under 40 cm of room it shows first person until there is 72 cm. A street post never pulls it in: the camera moves over the head to see past it.
- **Thicker hands get their own holds.** The hands made from the first-person ones (`SK_Rigger_BodyHands`, #63) are thicker than the hand the holds were fitted on, and sank up to 9 mm into the pistol's grip and 7 mm into the Capstan's. The body wears them by default (`-OldHands` for the gloves), and then `Refit` also turns and moves each hand by up to 6° and 7 mm and opens or closes the fingers by a few degrees (`Eased` in `ThirdPerson.h`). The deepest point is then 2.5 mm on the pistol and 3.8 mm on the Capstan, both at the little fingertip; the thin hands had 5.3 and 5.5 mm there. The trigger finger touches the trigger and the thumb the hopper. The blade needs no change (1.7 mm). Measured outside Unreal, then filmed in Unreal with both guns from the front and the side: grips, clip and hopper hold. On 26 December both guns became 1.10 times as large (`FGun::Size`) and all four holds were fitted again: the deepest point is 1.7 mm on the pistol, 3.1 mm on the Capstan and 2.1 mm on the hopper. That is measured outside Unreal and not filmed yet.
- **People and street machines never fill the picture.** Whoever is within 35 cm of the camera, or stands between it and Oakum or the crosshair, is not drawn until they are clear. Their shadow stays, and nothing else in the game notices.
- **Head movement: Still** turns the camera's glide off.

The Sunbell, Crescent and Mallet of the trial (slots 1 to 3) have no fitted grip. The street test has only the steam guns; in the bell, choosing one of the three shows first person until a steam gun is chosen again.

## Files

| File | What is in it |
| --- | --- |
| [ThirdPerson.h](../Source/Torrid/ThirdPerson.h) | Camera, stance and arm maths, in plain C++ |
| [ThirdPerson.cpp](../Source/Torrid/ThirdPerson.cpp) | The key, the state and the engine's axes |
| [ThirdPersonView.h](../Source/Torrid/ThirdPersonView.h) | What other files may call |
| [test_third_person.py](../Tools/test_third_person.py) | Both of the above outside Unreal: `python -B Tools/test_third_person.py` |

Other files call it in one place each: `Animate` in Court.cpp, `BoroughCamera`, `FView::Draw` in SteamPistol.cpp, and `Travel` and `Pose` in PlayerRigger.inl.

## Numbers and why

| Number | Reason |
| --- | --- |
| Aiming 46 cm right, 122 cm back, 8° narrower | Four framings were rendered in Blender through this code. Farther back the pistol was lost behind the hand, nearer the coat filled the corner |
| Walking 34 cm right, 205 cm back | Shows Oakum to below the belt |
| Pistol 69.5 cm out, Capstan 62.8 cm (61 before it grew) | Hill climbed over twelve aims and a whole reload for an arm that reads as two straight bones with one elbow. Level aim folds the elbow 23° and 94° and the wrist 9° and 14°. The first try was 50° and 132°, with 27° and 20° at the wrist, and dyl saw it at once from the side |
| Collarbone lifts .22 of what the arm rises past 35°, up to 22°, and comes 11° ahead | A raised arm on a still collarbone folds the coat under the shoulder plate |
| The left hand's earlier pinch on the Black Lacquer's clip | First person now brings that hand up palm over. On a whole arm that twists the forearm 180°, and it flipped from one side to the other in mid-reload |
| Blade tip hangs 22° or more | The grip is first person's, across the palm and out behind the little finger. On a hanging arm it pointed straight back, and a back swing lifted it 28° at the camera. The elbow gives up to 30° and the wrist up to 16°. Over a whole walk and run it then stays clear of the coat and legs |
| Drawn and put away in front of the belt, .24 s there and .3 s back | From behind, the body hides the hand while the blade comes and goes. There is no scabbard, so from the side or the front it still appears at once |
| Hips within 48° of the aim | The walk only goes ahead and back, so the hips follow the feet and the spine turns the rest |

Trap: the body mesh names its sides as a viewer sees them, so its `hand_L` is the character's right hand. `Measure` goes by where the hand is.

## Not done

- The walking camera's picture ends at the hips, so from behind the blade shows mostly in a run.
- The camera has not been checked with Dryhands: the filmed streets had the older citizens.
- The boots showed holes from the side. The fix is in (PR 48), but each folder has to run `Tools\ImportBootSides.ps1` once to get its material.
- In a run the step sound follows the first-person step length, not the body's own feet, so the two can drift apart.
- It was last built and filmed on 26 December 2026, at 916e8ef, on main at 9ce0c3b with the steam guns: a walk, the captured run, the blade put away and drawn, and both guns with the crosshair, with 0 errors. The put-away hand meets no scabbard: the blade goes in front of his belly, where the body hides it from this camera. Only a side camera shows it vanish. The body turns more slowly now (#70), but with a gun out he still turns at once. With `-OldHands` that blade grip is up to 2 mm loose. With `-OldBuild` the coat covers part of the hand and the blade's handle on the back swing of the new walk. People, posts and the street's robot porter no longer fill the picture, and a Black Lacquer shot no longer rims the sleeve in cyan. The left hand's slower reach for the Capstan was filmed from the side at e417021 and is one continuous movement. The steam of a shot goes straight ahead of the gun in this view; first person's swing to the side looked wrong from behind. People and the porter still vanish at once; a fade needs their materials changed.
- People in the camera's way go in a single frame, while they are still large. A fade needs a change to their materials.
- Oakum's left arm may enter a wall when running close along it.
- Nobody has played it by hand. Feet sliding has not been judged.
- The body has no crouch, so sneaking lowers the camera and not Oakum.
- From the shoulder camera Oakum's back hides most of a reload.

## Films

`python Tools/third_film.py walk NAME`, `lacquer NAME` and `capstan NAME` film the real game into Saved/ThirdFilm/NAME.
`--more=-GunWalk` walks, sidesteps and runs during the gun test. `--more=-ThirdOrbit=90,-BareShots` looks at the body from its
right side (180 is the front), because a bent arm can hide from the camera behind the shoulder. `-ThirdNear=110` puts that camera so many cm away, for a
close-up. These switches are left out of shipping builds. `--more=-LegacyWalk,-LegacyStand` films the old walk and stand.
