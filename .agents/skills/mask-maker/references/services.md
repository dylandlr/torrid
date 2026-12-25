# Paid services

Prices read on 25 December 2026. Open the model page again before spending. Never spend without a yes to a named amount.

| Service | Price per model | Good for | Notes |
|---|---|---|---|
| fal `tripo3d/h3.5/multiview-to-3d` | $0.30 no texture, $0.40 / $0.50 / $0.60 for 2K / 4K / 8K texture; detailed geometry +$0.15 | default. Worked for hard-surface armour parts in this project | 2 to 4 views, order front, left, back, right. Triangles only. 1,000 to 5 million faces |
| fal `fal-ai/meshy/v7.1/multi-image-to-3d` | $0.80 no texture, $1.20 textured | when you need quads or forced mirror symmetry | up to 300,000 polygons, 1 to 4 pictures |
| fal `meshy/v6-lite/retexture` (`--service fal-paint`) | $0.30, metal and roughness maps included, 2K | **textures your own blockout and keeps its shape**, wall thickness and inside | needs a text prompt or one picture of the wanted look. It lays out new texture coordinates. Shape came back exact, 2 of 2. With a painted picture as style the parts got the right materials; with text only 4% of the brass area came back as metal, see `metals.py`. The leather stays smooth, and all parts share one material |
| Meshy directly | 20 credits mesh, 30 with texture, 35 with 8K; ultra geometry +5 | people with a Meshy plan; also remesh (5) and retexture (10) | use the Meshy skill and its command line tool. Pass pictures front, side, back |
| Tripo Studio connector | credits of the person's Tripo plan | people with that plan and no fal key | `tripo_multiview_to_model`. It takes named views, so left and right cannot be swapped by accident |

Painting `guide.png` first (`--service fal-views`, `google/nano-banana-3/edit`, 4K) is billed by tokens: $0.14 in our run, `generate.py` counts it as $0.25.

Allow for one repeat: budget twice the price of one model.

## What our first paid run showed (25 December 2026, $1.35 at list prices)

| Way | Cost | Outline kept, front / side | Look |
|---|---|---|---|
| painted sheet, then Tripo H3.5, 4K texture, 300,000 faces | $0.75 | 0.99 / 0.97 | best: leather grain, stitching, aged brass, real weave. Inside stayed open, wall kept. One fused piece |
| painted front as style, `fal-paint` on the blockout | $0.30 plus the painting | 1.00 / 1.00 | right materials, smooth plastic-like leather, brass a bit pale |
| text prompt, `fal-paint` on the blockout | $0.30 | 1.00 / 1.00 | brass plates, rings and canister mostly painted as black rubber; repaired with `metals.py` |

`assets/example/finished.jpg` shows all three. The Tripo model still clears the average head's face; its straps press in by up to 5 mm, and it has a small scar inside the nose that nobody sees when worn. One run each, so read it as a hint. The picture model added stitches along a brass keel that nobody asked for: look at the sheet before paying for the model.

## Which one

- The blockout already has the right shape and only lacks materials: `fal-paint`. It is the cheapest, and nothing can drift from the blueprint.
- It should look finished up close, or needs detail that the blueprint can't hold (leather grain, folds, engraving): paint the views, then `fal-tripo`.
- Four matching sides or a forced mirror matter most: `fal-meshy`.

## Traps

- **Left means the wearer's left.** In `left.png` the nose points to the left edge of the picture. Swapped sides give a mask with two half noses.
- Keep the four views orthographic, same scale, plain white. No shadow on the ground.
- Send views without glossy highlights; they get baked into the texture as white patches.
- Small brass parts are often marked as leather or cloth in the metal map. Set the materials again from `colors` in the spec.
- The result has no true size. Scale it so its height equals `height_mm`.
- Tripo's own GLB files can use mesh compression that Unreal 5.9 refuses. Ask for FBX or decode with `npx gltf-transform`.
- Do not repeat a submit after a time-out. The first one is probably running and will be charged. `generate.py` handles this.
- Keys: `FAL_KEY` in the environment, never in a file you commit, never printed.
