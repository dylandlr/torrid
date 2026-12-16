# Five readings across Vey

[Open the field guide](AshStairs.html) · [Watch the 17-second street visit](../Previews/AshWalk.mp4) · [Standalone Windows launcher](../Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd)

Download the [Windows edition](../Builds/Torrid-Ash-Stairs-Windows.zip), extract it and run **Play Ash Stairs.cmd** inside Torrid. See the [Windows checks](AshWindows.md). The [editor shortcut](../Play%20Ash%20Stairs.cmd) still runs the Unreal 5.9 editor game in a dedicated user directory. The earlier [Greater Vey edition](../Play%20Greater%20Vey.cmd) is unchanged. No fal login is needed to play.

## The trail

A machine knocks before its spoon touches the main. A ferry memorial records a dispute over wages. The public aquarium kept a register. The foundry took a mould from the vanished orchard. The salt at the eastern edge of town is warm. The same lost cup turns up in each of these trades.

Use **Q** once per location, in any order. A second visit repeats a reading without increasing the count. The fifth reveals the connection. The trail lasts while this regional visit is open. Returning to the title resets it. The trail does not write a save, open the quest journal or change the Eighteen Cups verdict.

| Key outdoors | Site | Look for |
| --- | --- | --- |
| 1 | Kettle Mile | Crick at Mira Lockley's intake, with the three tenancies on the same pavement |
| 2 | Old Chimes | The pilot, the empty bowl and 43 marks |
| 3 | Glass Hill | The cuttlefish on Tide House's pressure gauge |
| 4 | Cold Foundry | The pear fork on the old condenser |
| 5 | Salt Apron | A mineralised stump behind the split rock |

These shortcuts move you to the viewing positions. **J** opens the regular tram map. Standard tram arrivals can be further from the landmarks. Travel on foot with WASD, run with Shift, use E at doors and lifts, use the arrow keys to choose a floor and press E to confirm. C returns outside. Press H to inspect the seed and F8 to compare the view without hands. The earlier [hand controls](HandCamera.md) still work. M ends the visit.

## What went into the scene

The three frontages share a surveyed 32.4 m span on the starting block. [The exporter](../Tools/ash_exchange.py) retains the artist's Blender proportions and local type. [Street placement](../Source/Torrid/AshMarket.inl) reserves frontage before generating neighbouring lots. The stalls and doors have walk clearances. The shopfront painting changed the door, so the reference stays in the studio. The lettering and geometry in the street come from the authored row.

[Carpentry and fittings](../Source/Torrid/AshFittings.inl) describe a trestle with red bindings, a turned scale with a graduated dial and a tile pier with a spout. Inside, sample jars surround the salt column, a pair of folded curtains frame the auction lot and one of the clocks at the repair bench has lost a hand. Each shop opens into the shared room system. These fittings are static. They do not support inventory transfers or purchases. The entire city has yet to receive this treatment.

[The civic placements](../Source/Torrid/AshCivic.inl) and [desert placement](../Source/Torrid/AshDry.inl) live in their streamed city blocks. The outdoor route and individual study jumps are opt-in. The twelve commissioned props use native static meshes and 2K base colour, normal and metallic–roughness maps. Hold the right mouse button on foot to inspect details. [Compare all twelve surfaces](SurfaceReview.html). The sculpted bell is fixed, the pitcher has an open underside hidden by its solid seat and the old machine still has no collision. The saltbush conversion removes 38 disconnected fragments. The provider's files are untouched. Revisit contact shadows, collision and distance meshes before general distribution.

The hands have a [4K colour and roughness atlas](../Art/FirstPerson/Finish/T_Palm_BR.png) and 2K pore detail. The shader uses bind-pose projection and the original skin weights. See the [formula](../Art/FirstPerson/Finish/Anatomy.json) and [Unreal material builder](../Tools/import_arms.py). Eleven of 56 planned clips are present. Final tendon and thumb deformation and full interaction contact remain open.

## Cost and source record

The new allocation was $50. The [first studies](../Art/Commissions/ShopRun.json), [field studies](../Art/Commissions/FieldRun.json) and [specimens and meshes](../Art/Commissions/SpecimenRun.json) contain the inputs by local reference, generation settings, price estimates and any reported usage. The manifests have no tokens or access URLs. The 20 image requests reported $1.607251827 in total. The 12 textured meshes were quoted at $0.38 each, or $4.56 together. Estimated total **$6.17**. This is an estimate against the project allocation, independent of any other account activity. The final account debit was not verified.

Four early specimen images added machinery to natural forms. S04b, S05b, S06b and A08b supplied the actual geometry references. A01 and A02 guided finish and pose review. A04 guided colour. A07 is an unused character study. No further runs are queued. The original [production register](ArtDirection.md) is the planning baseline. Its blank prices and planned states do not represent this session's billing.

## Verification

The [camera and route test](../Tools/test_ash_camera.py) sets up the pavement approach, uses player movement for the threshold, exercises the three doors and the nine levels, then returns to the street. It sends simulated number-key and Q events through the player controller, verifies the five readings in order, visits all three ground-floor counters and inspects all 11 hand poses. It sets up the interior and threshold checks separately. This does not verify continuous walking between distant regions, gamepad input or saving the trail. [Unreal log](../Saved/Logs/AshCamera.log).

The [film recorder](../Tools/ash_camera_film.py) renders 408 fixed-step 1280 × 720 frames in the editor. The camera is scripted with cuts and simulated seed and listen inputs. The [soundtrack](../Tools/ash_sound.py) is a separate mix of local recordings. This shows the rendered composition and does not measure real-time performance.

Rebuild the editor module and run the tests one at a time with the local imported materials, .study files and UE 5.9 in place.

```powershell
.\Tools\BuildWorkshop.ps1
python -B Tools/test_ash_camera.py --audio
python -B Tools/ash_camera_film.py
python -B Tools/ash_sound.py
python -B Tools/test_ash_guide.py
```

The two film commands overwrite the local movie and its stills. Retain approved copies before another capture. Ash Stairs uses a separate Windows Development package. Repeat its own release suite before redistribution. Profile the landmark meshes on target hardware before shipping.
