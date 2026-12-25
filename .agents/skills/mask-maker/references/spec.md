# The blueprint file

One JSON file. Heights `t` and `y` run from 0 (top) to 1 (chin). `x`, `w`, `xo` are fractions of the full mask width W. Curve values are fractions of the height H. Names ending in `_mm` are millimetres. +X is the wearer's left; most things are mirrored for you.

## The formula

At height t the outer outline seen from above is

    |x / w(t)|^n + |(z - c(t)) / d(t)|^n = 1

`w(t)` is the half width. For a closed helmet c = (front + back) / 2 and d = (front - back) / 2. For an open mask c = back and d = front - back, so it is a half shape, widest at the rim. n = 2 is an ellipse, higher is boxier, lower more pointed. The typical miss against real masks is 1.5% of the height (median over 153).

## Shape

| Field | Meaning |
|---|---|
| `family` | FM, HM, GM, HC, HO, DH |
| `height_mm` | total height |
| `width` | `[[t, half width / H], ...]`, 6 to 13 points by hand; `trace.py` writes 25. The scripts smooth the curve |
| `front`, `back` | `[[t, z / H], ...]`, front positive |
| `section_n` | one number, or `[[t, n], ...]` |
| `section` | `half` (default when open behind) or `full` |
| `open_back` | default true for FM, HM, GM |
| `shell_mm`, `rim_mm` | wall thickness; how far forward the back edge is cut |
| `crown_round_mm` | rounding where the top closes |
| `closed_base` | `true` closes the bottom with a full wall. Default: open at t = 1 |
| `trim` | `[{"below": .8, "behind": .4, "slope": .2}]` cuts away the lower back, for a nape or cheek line |
| `padding_mm`, `symmetric` | wanted gap between face and wall (default 6); `false` skips the mirror check |
| `head_scale`, `head_eye_yc` | size of the head it is tried on (1 = average adult), and its eye height when the mask has no human eyes |

## Eyes

`"eyes": {"style": "pair", "yc": .46, "xo": .2, "w": .22, "h": .09, "tilt": 8, "round": .7, "socket_mm": 5, "socket_margin_mm": 8, "rim_mm": 2, "lens": true, "lens_depth_mm": 1.5}`

Styles: `pair`, `round`, `visor`, `slit`, `slits` (`count`, `gap`), `T` (`stem_w`, `stem_to`), `poly` (any shape: `"poly": [[x, y], ...]`, mirrored, so draw one side; a half shape may end on x = 0 and joins up; or draw it whole with `"mirror": false`; still give `yc` for the eye line), `none`. `w` and `h` are full sizes of one opening. Positive `tilt` lifts the outer corners. For a true circle use h = w x W / H. Set `"human": false` to skip the pupil check for a machine or creature.

## Surface

- `bumps`: soft volumes for brow, nose, cheek. `{"x": .2, "y": .34, "rx": .19, "ry": .03, "mm": 7, "tilt": -6}`; negative `mm` presses in.
- `plates`: panels with an edge. `{"poly": [[x, y], ...], "mm": 2, "edge_mm": 1.5, "map": "wrap", "color": [150, 112, 62], "mesh_mm": 5.5, "wire_mm": 1.5}`. Later plates lie on top. `mesh_mm` weaves the panel with that spacing.
- `grooves`: `{"pts": [[x, y], ...], "mm": 1.5, "width_mm": 2, "map": "front"}`. Points are joined by straight lines; `"smooth": true` runs a curve through them.
- `holes`: extra openings, same fields as `eyes`.
- `map`: `front` projects straight on and stretches at the sides; `wrap` measures x along the skin from the front midline, so it can reach past .5; `side` takes z from the centre. Use `wrap` for anything that goes round to the ears. With `side`, x is the distance forward (+) or back (-) of the middle, still divided by the full width W.
- The inside follows bumps and sockets but not plates and grooves. Keep `socket_mm` and groove depth sensible against `shell_mm`.

## Parts

Each has `x`, `y`, and is mirrored unless `"mirror": false`. It is placed on the skin, pointing outwards; `dir` overrides the direction. `"side": true` places it from the side at depth `z` (0 back, 1 front). `"map": "wrap"` works here too. `lift_mm` moves it out; rivets and boxes stand on top of a plate by themselves, a `can` or `ring` on a plate needs `lift_mm` set to the plate's `mm`. A round plate on the cheek turns oval with `map: front`: use `wrap`. The foot of a `can` or `ring` follows the curved skin and goes `sink_mm` (2.5) into it; `"seat": false` keeps it flat.

**On another part:** `"on": "canister"` puts the part on the free end of a part listed earlier, pointing the same way unless `dir` says otherwise. Good for bands, caps, and a hose that leaves a canister.

`can` (`r_mm`, `len_mm`, optional `steps`), `ring` (`r_mm`, `r_in_mm`, `len_mm`), `rivet` (`r_mm`), `box` (`size_mm`), `tube`, `strap`. A `can` or `ring` takes `"bolts": {"count": 8, "r_mm": 2.5, "at_mm": 26}` for bolt heads round its face.

- `tube`: `r_mm`, `ribs_mm` for a ribbed hose, and a path. `pts`: `[[x, y, lift mm], ...]` follows the skin from `x`, `y`. `path_mm`: `[[x, y, z], ...]` runs through free space in millimetres from the middle of the mask (+x wearer's left, +y up, +z front). A hose over the left shoulder: `{"type": "tube", "name": "hose", "on": "hose port", "mirror": false, "r_mm": 15, "ribs_mm": 7, "path_mm": [[125, -95, 20], [135, -120, -60], [130, -150, -150], [125, -230, -200]]}`. With `on`, every point in `path_mm` is used and the tube starts at the other part; without it the first point is the start. `python scripts/headfit.py spec.json` prints where the neck and shoulders are in these same millimetres; `check.py` says what still runs into them.
- `strap`: a flat band round the back of the head. `y` where it leaves the rim, `back_y` where it passes the back of the head, `width_mm`, `thick_mm`. `"over": true` runs it from the top edge over the crown to the strap listed before it.

`colors` sets `shell`, `lens`, or any part type or name as RGB 0 to 255. `notes` is a list of lines printed on the blueprint.

A full example is `assets/example/spec.json`.
