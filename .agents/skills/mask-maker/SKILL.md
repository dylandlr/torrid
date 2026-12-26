---
name: mask-maker
description: Design an original mask or helmet and turn it into a 3D model, from sketch to measured blueprint to mesh, using numbers measured on 492 game, film and historic masks. Use it whenever someone wants a mask, helmet, gas mask, respirator, visor, faceplate, goggles with a face piece, or a diving helmet designed, sketched, blueprinted, modelled, checked for fit, or compared with known designs, even if they only say "make a mask like Dishonored" or "turn this face-piece drawing into 3D". Covers the free local steps and the paid Meshy, fal and Tripo steps.
---

# Mask maker

Four stages, each with a file you can look at before you go on:

1. **Sketch** (`front` and `side` drawing) shows the idea.
2. **Blueprint** (`spec.json`, `blueprint.png`) fixes the proportions in numbers.
3. **Blockout** (`blockout.glb`) is a real watertight 3D mask built from those numbers, tried on an average head. Free, a minute or two a round.
4. **Finished model** is made by a paid image-to-3D service from four matching views of the blockout, then checked against the blueprint.

Why not go straight from a sketch to the service: from one picture it invents the sides and the back, fills in the inside, and drifts from the drawing. Four views taken from one 3D object cannot disagree with each other, and the blueprint gives you something to measure the result against. Mistakes in proportion also cost nothing to fix at stage 2 and real money at stage 4.

## Set up

Python 3.10 or newer: `pip install numpy scipy pillow trimesh embreex scikit-image fast-simplification networkx`. No graphics card needed. Run the scripts by path; they find their own reference files.

## Stage 1: sketch

Settle these with the person, or choose and say what you chose: who wears it and what for, the family (below), one idea that makes it recognisable from ten metres, the material, and any moving part.

| Family | Code | What it is |
|---|---|---|
| Face mask | FM | covers the face, open behind |
| Half mask | HM | covers only the upper or the lower face |
| Gas mask | GM | sealed face piece with filters or a muzzle |
| Closed helmet | HC | covers the whole head |
| Open helmet | HO | face or jaw left open |
| Diving helmet | DH | round shell with ports |

Get a front and a side drawing if there is one to get: the person's own, one you draw (plain lines on white with PIL or SVG is enough), or a generated picture if paid pictures were approved. For generated pictures ask for "orthographic front view, plain white background, no perspective, no head, no straps outside the outline".

If the person only gave words and wants a model, skip the drawing: copy a starting shape from `assets/start/` (`FM.json`, `GM.json`, `HC.json`: plain, already fitted to a head) to `spec.json` and design on top of it. The blockout pictures then do the job of the sketch.

Two questions decide the build and are easy to forget: **will a head go in** (a drawing of a closed helmet needs a neck opening, a hinge or a split; `"closed_base": true` keeps it shut as drawn), and **what holds it on** (straps, a hood, a neck ring).

Offer two or three clearly different ideas if the person is still open. To widen the search, `python scripts/suggest.py --kind open --n 8 --out ideas/` (or `--kind closed` for helmets) draws new shapes from a small trained model and saves each as a `spec.json` that already fits a head. They are bare shapes with plain eyes: pick one and design on top of it. `references/generator.md` says how good it is.

## Stage 2: blueprint

```
python scripts/trace.py --front front.png --side side.png --side-faces left --height-mm 246 --family FM --name "Sluice fan mask" --out spec.json
```

This reads the outline. `--inner` also lists the closed shapes drawn inside the front outline (a visor, a panel) as ready `poly` points, with a numbered picture. For open lines such as seams, read pixel positions off the picture and add `--pix front:512,300 side:220,310`: it prints them as spec coordinates. If the two drawings disagree (a visor that reaches further back in one of them), follow the front one, move the lines that were attached to that part with it, say so, and ask. Then edit `spec.json` by hand: eyes, brow and nose bumps, plates, grooves, canisters, hoses, rivets. `references/spec.md` lists every field with an example. `references/rules.md` has the measured rules; read it before choosing eye height, lens spacing, depth or relief. The short version:

- **Eye line** 0.47 of the height from the top on face masks, 0.45 on closed helmets, 0.39 on gas masks. Higher reads as alien or childlike, lower as heavy.
- **Lens centres** sit 0.21 of the mask width either side of the middle on face masks. On a mask 177 mm wide that is 74 mm apart, wide of a man's 64 mm pupils, so make the opening big enough that the pupil still falls inside it.
- **Face masks taper** (jaw 0.74 of the widest width, chin 0.42). **Helmets do not** (jaw 0.91).
- **Depth** is about 0.54 of the height for a face mask and 1.0 for a helmet. Gas masks push the muzzle out by a quarter of their height.
- **The top edge must come forward.** On a face or gas mask the rim runs over the forehead, not over the crown: keep `back` between -0.05 and -0.10 for t under 0.1. If it goes further back, the roof of the mask hits the skull and the whole mask hangs centimetres in front of the face.
- **Mirror symmetry** is close to complete on almost all of them. Break it on purpose, with one part, or not at all.

## Stage 3: blockout, views, check

```
python scripts/blockout.py spec.json blockout.glb --voxel 1.2 --faces 200000
python scripts/sheet.py spec.json blockout.glb views/
python scripts/check.py spec.json blockout.glb --front front.png --side side.png --side-faces left   # sketches if there are any
```

While you iterate use `--voxel 2` and `sheet.py --quick` (about 20 seconds each); make the last round at the settings above. The full steps take half a minute each on four free cores and over two minutes when other work is running, so run them as separate commands. If the edge of an opening looks jagged in the views, use `--voxel 0.9`: the paid service copies what it sees.

Open `views/blueprint.png` (four sides, top, two cuts with the head inside, the mask worn) and look at it. The cuts show what no outside view does: rings that float, parts that poke into the face, a mask that hangs off the nose. `check.py` prints `LOOK` where the average head would not fit or get in, the lens is too far from the eye, a part runs into the face or shoulders, a mesh has holes, or the shape is very near a known design; and `BELOW` or `ABOVE` where a proportion is outside what real masks do. Outside the range is fine when it is the idea. Fix it when it is an accident. Loop here until the picture and the numbers are right, because this is the free part. Two to four rounds is normal; stop when a round changes nothing you can see.

Show the person `views/blueprint.png` before stage 4.

## Stage 4: finished model (paid)

Read `references/services.md` for the choice of service, current prices and traps. There are two routes: texture the blockout itself, which keeps its exact shape, or have a new model made from the four views, which can add sculpted detail but may drift.

```
python scripts/generate.py blockout.glb mask.glb --service fal-paint --prompt "worn brass, black rubber"
python scripts/generate.py views/ mask.glb --service fal-tripo --texture detailed          # both print the price and send nothing
```

**Ask for a yes to a named amount before the first paid call**, and count retries in that amount. Spending is the person's decision and an earlier yes for something else does not carry over. Then add `--pay --max-usd <amount>`. The script writes down the job before it waits, so if it is interrupted run the same command again; it picks up the job and does not pay twice.

The plain views are flat colours, so a model made from them comes out plain, whatever texture setting you pay for. If a finished look is wanted, quote the painting step too. `guide.png` holds all four views on one sheet; painting that one sheet keeps them matching, painting four separate pictures does not:

```
python scripts/generate.py views/guide.png painted.png --service fal-views --prompt "worn brass, woven brass mesh, stitched black leather"
python scripts/generate.py painted.png paintedviews/ --split views/      # free; prints how well each outline was kept
python scripts/generate.py paintedviews/ mask.glb --service fal-tripo --texture detailed
```

The best result so far came this way (painted sheet, then Tripo): leather grain, stitches and a crisp weave, with the outline within 3% of the blueprint. The painted `front.png` is also the best guide for `fal-paint` (`--style paintedviews/front.png`); a text prompt alone turned brass plates into black rubber. If metal went missing on a `fal-paint` result, put it back for free from the blueprint's colours: `python scripts/metals.py blockout.glb painted.glb fixed.glb --all`.

Build the blockout for this step with `--voxel 0.8 --faces 300000`: weave and plate edges come out clean instead of ragged, and the services copy what they see.

Check the result against the blueprint, and look at it from all sides:

```
python scripts/check.py spec.json mask.glb --blockout blockout.glb
```

| Seen | Do |
|---|---|
| front overlap under 0.94 | views disagree or have perspective; make them again from the blockout |
| inside filled in ("back surface difference" high) | normal for these services. Keep the blockout's inside: cut the result at the rim and join it to the blockout's inner wall in Blender |
| soft mesh weave, melted rivets | model small repeated parts yourself and place them; services smear anything under about 2% of the height |
| brass came back as rubber or leather (`fal-paint`) | `metals.py --all`, free |
| turned by 90 degrees | `check.py` reports the turn; rotate it on import |

Moving parts: a service returns one fused lump. Build each moving piece as its own spec or cut it out in Blender, put the pivot on the hinge, and test the full travel for collisions.

## Hand over

Give the GLB, `views/blueprint.png`, `views/worn.png` and `spec.json`. Say in the answer: the size, how it fits (closest point, eye to lens), whether a head can get in, what you invented because the request left it open, and what the three closest known designs are. Colours of a shell with coloured plates are stored on the vertices: in Blender's solid view set Color to Attribute to see them. The model has no texture coordinates until stage 4 or a Blender unwrap.

## Originality and other people's work

The dataset holds masks that belong to other studios. Use its numbers to learn what proportions work, never its shapes, marks or pictures as input to a generator or as parts of a design. `check.py` names the closest known shapes: open the three links and compare by eye, because the number only sees proportions and misses most copies made by another artist. If a person asks for someone else's character for a public or sold work, say so and offer an original design with the same feeling: which rules carry the feeling (heavy brow, small eyes, long taper) is in `references/rules.md`.

## What the numbers are and are not

Ratios are measured from meshes. Eye positions were read by eye from gridded pictures, and 14 of them checked against real openings agreed within 1% of the height. Millimetres are design choices, tried on one average adult head, because downloaded models carry no true scale. Families with few masks (half, open, diving: 8 to 10 each) give rough ranges only. `references/dataset.md` has sources, counts and limits.

## Files

- `scripts/headfit.py` puts the average head in the mask (used by the others; run on a spec it prints where nose, neck and shoulders are, for routing hoses), `trace.py` sketch to spec, `blockout.py` spec to mesh, `sheet.py` views and blueprint, `check.py` checks, `generate.py` paid step, `metals.py` free repair of lost metal, `maskgeo.py` loading, drawing and measuring (used by the others; `maskgeo.measure` works on any mask you want to add), `suggest.py` trained suggestions
- `references/spec.md`, `rules.md`, `services.md`, `dataset.md`, `generator.md`; `ranges.json` and `fingerprints.json` are read by the scripts
- `assets/start/` plain fitted starting shapes, `assets/head.npz` the head (modelled from typical sizes, not a scan)
- `assets/example/` one worked example from sketch to blockout
