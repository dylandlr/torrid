# Brass & Bone

Open [the 232-page handbook](Brass-and-Bone.pdf). Start at page 165 for armor and page 197 for the [Blender study](Shoulder.blend). The contents entries link to chapters.

## Torrid armor review

Use [Stepan Drunks' shoulder reference](https://www.youtube.com/shorts/Lfj2xNw9pKQ) when a bearing crowds a moving body. Compare a compact sliding scissor against a fixed plate on the same animation. Retain the simplest arrangement that clears the complete dressed figure. Preserve separate clothing, rigid links, pins and moving seams.

1. On each equipped rig, trace the neck, jaw, strap gauge, pack, coat and arm through shrugs, overhead reaches, cross-body pulls, twists and return strokes. Include both sides and blended transitions.
2. Check the inside faces, fasteners and link sweep, including folded and extended positions. Separate intended contact from penetration. Check the spaces between moving links. Record the closest part pair, clip, time and measured gap. Sample more densely where the gap closes.
3. Compare fixed and revised silhouettes, coverage and contact from matching front, side, rear and first-person cameras. Repeat on the exported asset and in cooked Unreal with final materials and active LOD. An unresolved intersection stays open.

The study is an independent planar concept based on the creator's description and thumbnail. Scrub frames 1 through 121. The proxy check measures hardware against a bounding plane only. No production mesh, real garment, or Unreal animation has been validated by that check.

## Rebuild

Run `python book.py` with Pillow, ReportLab and pypdf installed. Edit studies.txt and armor.txt for the lessons and book.py for the calculated plates, prompts and end matter. On Windows the layout uses Georgia and Consolas.

Run `blender --background --factory-startup --python-exit-code 1 --python shoulder.py` with Blender 5.3 to regenerate the example and check alignment and separation. Both commands replace their corresponding generated files here.

## The working collection

The directory on page 201 links to fourteen exercises. Pages 230 and 231 show a second gear position and a second crank position. Read the method on page 232. The original calculation sheets retain their own dimensions. The atlas uses independent examples.

Bench contains fourteen fal concept illustrations (H, Google Nano Banana 3), sixteen Blender Cycles renders (B) and sixteen Unity Standard renders (U). Each H image is an interpretation. Pair B and U by matching number. Edit the text in bench.txt and the page design in atlas.py.

To rebuild the rendered views, use a disposable built-in pipeline Unity 6 project under Saved/BenchUnity. From the repository root run `blender --background --factory-startup --python-exit-code 1 --python Docs/Brass/forge.py` in Blender 5.3. It writes the B images and local binary meshes. Copy Bench.cs to Saved/BenchUnity/Assets/Editor, close the project and launch Unity 6000.6 in batch mode with that project path, graphics enabled, and `-executeMethod Bench.Render -quit`. The Unity script replaces its active scene for every view. Keep this separate from any working scene. The script writes the U images. Rebuild the PDF last.
