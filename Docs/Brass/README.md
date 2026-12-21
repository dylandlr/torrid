# Brass & Bone

Open [the 200-page handbook](Brass-and-Bone.pdf). Start at page 165 for armor and page 197 for the [Blender study](Shoulder.blend). The contents entries link to chapters.

## Torrid armor review

Use [Stepan Drunks' shoulder reference](https://www.youtube.com/shorts/Lfj2xNw9pKQ) when a bearing crowds a moving body. Compare a compact sliding scissor against a fixed plate on the same animation. Retain the simplest arrangement that clears the complete dressed figure. Preserve separate clothing, rigid links, pins and moving seams.

1. On each equipped rig, trace the neck, jaw, strap gauge, pack, coat and arm through shrugs, overhead reaches, cross-body pulls, twists and return strokes. Include both sides and blended transitions.
2. Check the inside faces, fasteners and link sweep, including folded and extended positions. Separate intended contact from penetration. Check the spaces between moving links. Record the closest part pair, clip, time and measured gap. Sample more densely where the gap closes.
3. Compare fixed and revised silhouettes, coverage and contact from matching front, side, rear and first-person cameras. Repeat on the exported asset and in cooked Unreal with final materials and active LOD. An unresolved intersection stays open.

The study is an independent planar concept based on the creator's description and thumbnail. Scrub frames 1 through 121. The proxy check measures hardware against a bounding plane only. No production mesh, real garment, or Unreal animation has been validated by that check.

## Rebuild

Run `python book.py` with ReportLab and pypdf installed. Edit studies.txt and armor.txt for the lessons and book.py for the calculated plates, prompts and end matter. On Windows the layout uses Georgia and Consolas.

Run `blender --background --factory-startup --python-exit-code 1 --python shoulder.py` with Blender 5.3 to regenerate the example and check alignment and separation. Both commands replace their corresponding generated files here.
