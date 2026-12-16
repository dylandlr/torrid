# Sef Linn at the Salt Exchange

[Compare Windows walks](../Previews/Gait/Sef.mp4) · [See the layers](../Previews/Gait/Fitting.jpg) · [Watch the street scene](../Previews/Gait/Exchange.mp4)

## Review in Unreal

Run **Builds/Gait/Windows/Explore Exchange.cmd**. The camera follows Sef outside Fenn’s. Press **T** for 32% speed and **J** to remove the scarf, then the belt, then the jacket. Press again to restore the whole outfit. **F** releases or resumes tracking. **Home** goes to the wide view. Use the mouse, WASD, Q and E to fly, Shift to move faster and Escape to exit.

This street is a development showcase. For the playable quest, run **Builds/Gait/Windows/Visit Ash Stairs.cmd**. Outside, press **6** for Orr & Finch and use **E** at the door and the counter. Leave via the exit, press **Y** for Nine Reeds, and present the claim at the test bench. Take the sample back to Nib. The quest state lasts for this visit.

## Open the character

[Blender fitting scene](../Previews/Gait/Sef_Fitting.blend) · [Animated GLB](../Previews/Gait/Sef.glb) · [Body and garment manifest](../Art/Motion/Editions/Gait/Sef_Outfit.json)

The fitting file opens on EX_Sef_survey at 60 fps. Play frames 1–256. Use the Outliner eye icons to inspect Sef_Silk, Sef_Belt, Sef_Jacket, Sef_Breeches and Sef_Boots. The covered foundation includes Sef’s head, hand geometry and shirt. Reveal Armature in the Outliner to see the bones. The portable GLB has six skinned mesh nodes, one 66-joint skeleton and eight actions. It includes a short walk, hurry, four-stride survey, listening idle, indication and three replies. The GLB uses metres and the Unreal FBXs use centimetres.

## Author a revision

1. Use a fresh directory under Art/Motion/Editions and copy Choreography.json and Sef0.wav through Sef2.wav from Gait. Keep the original and its verification receipt together.
2. Edit Tools/loom.py for the garment cut, ease, joint weights and trim. The pattern dimensions and face cut are specific to Sef. Draft new measurements and cut lines before adding a different body. The scarf source and generation receipt are in Art/Motion/CicadaSilk.png and .json. Tools/loom_maps.py builds the normal and packed material channels plus twill swatches locally.
3. Run the commands below from the project root in PowerShell with Python, Pillow, NumPy, Blender 5.3 and UE 5.9 installed. Substitute the new directory name. Build runs the material, geometry, 60 Hz animation, integrity and pose review stages. Inspect the individual poses before Import. Import includes a separate editor process that reloads the saved skeleton, material bindings and animation packages. A Pending or Verified receipt prevents an accidental rebake.
4. In Tools/motion_gait.py change the foot roll, swing timing and upper-body curves together. Tools/motion_build.py exports travel distance and duration to Content/Models/Stride_<edition>.txt. ExchangeRun.inl derives translation speed from this distance and the imported clip duration. A four-stride survey travels 512 cm over 256 frames. The runtime keeps the animation in place and drives the route separately.
5. Select the reviewed edition in ExchangeRun.inl and ReedRun.inl, including the stride filename and voice prefix, before compiling a new game. Use an isolated stage directory for a new package. The existing Gait build, test cameras and comparison paths are pinned to this edition.

```powershell
.\Tools\BuildPerformance.ps1 -Edition MyRevision -Stage Build
.\Tools\BuildPerformance.ps1 -Edition MyRevision -Stage Import
$env:TORRID_TAKE='MyRevision'
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/publish_fitting.py
```

## Repeat the checks

```powershell
.\Tools\BuildPerformance.ps1 -Edition Gait -Stage Check
python -B Tools/test_gait.py --publish
python -B Tools/test_gait.py --editor
python -B Tools/test_gait_shop.py --standalone Builds/Gait/Windows
python -B Tools/test_gait.py --film --publish
python -B Tools/test_stride_flow.py
python -B Tools/compare_stride.py
```

The comparison uses the archived ExchangeFilm and new GaitFilm tracking shots starting at frame 132. It plays the same 84 frames per build once at 24 fps and once at half speed by repeating each frame. The street film mixes existing footfalls on the plant markers and reuses Sef’s spoken track. Its audio is mixed after capture.

- [Rig measurements](../Art/Motion/Editions/Gait/Takes.json) cover the evaluated boot mesh in travel space, knee range, largest change between samples, hand and ankle opposition and loop closure. Both Sef and Mara use the new locomotion solver.
- [Motion in the Windows tracking shot](../Previews/Gait/Footfall.json) uses optical flow across 18 frame pairs in the flat portion of stance before the legs overlap. Perspective and surface height affect the difference. This cannot establish contact on slopes or turns.
- [Editor and packaged crops](../Previews/Gait/Parity.json) give the mean absolute 8-bit channel difference for seven matching views. The walk was identical in this run. The shop test exercised two doors, eight floors, three workers, two items and the completed claim.
- [The fitting sheet](../Previews/Gait/Fitting.jpg) is a Blender render. The walk comparison, [shop](../Previews/Gait/Shop/Workshop.png) and [street](../Previews/Gait/Walk.png) come from Windows.

## Limits

The five wearables are independent skeletal meshes following a common pose through Unreal’s leader pose component. The silk tail has five extra controls driven by a damped chain baked in Blender. That motion repeats with the clip. The jacket and trousers use painted or procedural joint weights. There is no live wind, collision response, cloth self-contact or terrain foot placement. The turnaround follows a curved route and can slide at the edges. The covered foundation is intended for this outfit. Check cuff, neck and belt clearance on new poses. Mara retains her earlier single outfit mesh. Other city residents still require individual fitting.
