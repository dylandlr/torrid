# Hand R · Test the water

[Watch the gesture](HandR/Touch.mp4) · [Rig correspondence](HandR/Spring.json) · [Mesh checks](HandR/Motion.json) · [Original file hashes](../Art/References/HandR/Reference.json)

![Right hand reaching with the index finger](HandR/Touch.png)

The supplied hand is the visual reference. Its GLB carries a skinned mesh with 56,416 triangles and 21 joints. The albedo, normal and roughness maps are each 4096 × 4096. The GLB contains no animation tracks. The study adds a 2.4-second action in Blender, with a soft reach, a short hold and a release. The original meshes, maps and weights are unchanged. The four preview PNGs in the release omit Blender path metadata. Their decoded pixels match the supplied originals. The study has not replaced the playable first-person rig.

## Rebuild the animation

Run these commands from the root with Blender 5.3 on PATH. The GLB import uses the artist's mesh and joint hierarchy. The source Blender file stays closed.

```powershell
python -B Tools/restore_runtime.py --hand-only
blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/hand_gesture.py
blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/hand_motion.py
python -B Tools/hand_reel.py
```

Open `Art/HandStudy/Spring.blend` and play frames 1–145 at 60 fps. The optional [review ZIP](https://github.com/dylandlr/torrid/releases/download/mercer-1/Torrid-Mercer-Review.zip) also includes this scene. The film uses 58 samples at 24 fps. FFmpeg is required for the film.

## Review findings

The first moving study folded the thumb into the base of the index finger. Nine nonadjacent triangle pairs intersected at peak reach. The revised thumb uses less flexion and a small change in spread. A BVH check on all 145 keyed frames and 29 additional half frames found zero overlapping nonadjacent pairs after grouping UV seams by bind position. This checks the sampled motion only.

The correspondence table pairs the artist's Little joints with Torrid's pinky joints and the forearm with lowerarm.R. The two rigs use different local axes. Retarget the rotations relative to the rest pose before adding the cuff and testing contact with world objects. The current action has no physical water surface or prop.

