# Oakum helmet: rebuild from the reference

dyl's verdict on round 1 (tuning Codex's helmet): far from the reference. So we stop tuning that mesh and make a new one from the reference.
Method chosen by dyl (card, 2026-12-23 00:02Z): **fal Tripo 3.5 multiview, at most $4 list and at most 4 tries**. After generation I retopologise the result, fit it to Oakum's head, and rebuild the metals and moving parts in Blender.
Timing: nothing runs (fal, Blender, Pillow) until the coordinator relays that Old Chimes' benches are done (about 01:30Z).
All work here is on copies. Codex's `Oakum Leather.blend` stays untouched. `OakumLeather_src.blend` is my copy of it.

## (a) Inputs: four views

dyl uploaded four separate 1024×1024 views (00:03Z). They replace my earlier cut of the sheet (`multiview/`, kept only as a record).
I checked each by SHA-256 against the coordinator's list, then copied it to `reference/`:

| fal slot | file | SHA-256 (first 12) | what it shows |
|---|---|---|---|
| 1 front | `reference/0_front.jpeg` | fb8ee8bfc960 | face on; eyes visible behind the lenses |
| 2 left | `reference/1_left.jpeg` | c3b5d4810f7d | wearer's LEFT side, face to image-left, slightly from the rear |
| 3 back | `reference/2_back.jpeg` | 33be0d5a6dc4 | open dark cavity under a round pierced medallion |
| 4 right | `reference/3_right.jpeg` | 62f6a8d9501f | wearer's RIGHT side, face to image-right, slightly from the rear |

fal's API page for `tripo3d/h3.5/multiview-to-3d` gives the order as [front, left, back, right], 2 to 4 images, with front required. It doesn't say which "left" it means. A camera at the object's own left sees the face pointing to image-left, which is `1_left`. So the files go in exactly as uploaded, 0→3. If try 1 comes back with the sides swapped (the spoked wheel on the wearer's left), try 2 swaps slots 2 and 4. That is the only fix for that.
The sides are rear three-quarter views, not 90° profiles. The docs give no angle guidance, so try 1 sends them as they are.
**Never mirror one side to make the other.** They differ on purpose:
- Wearer's left: a layered round hub, a long pipe over the crown, a temple gauge and a strap.
- Wearer's right: a spoked wheel hub, a round gauge at the temple and dense gear clusters.

## Runner and ledger

- `fal_helmet.py` is the PowerArmor `fal_run.py` pattern with tighter limits:
  - It writes the ledger row (`fal/ledger.json`) before sending, and never resends a job id.
  - It refuses to send once spending would pass **$4.00**, or once **4** tries are logged.
  - It sends the key only to `queue.fal.run` and never prints it.
- `jobs/try1.json` costs $0.65 list:
  - Detailed geometry, +$0.15, for the gear and rim relief.
  - Detailed texture, $0.50, used only as a colour guide.
  - face_limit 500k, seed 7031.
- Prices are from fal's page, read 2026-12-23:
  - Texture: none $0.30, standard $0.40, detailed $0.50, extreme $0.60.
  - Detailed geometry adds $0.15.
- 4 tries at most cost $2.60. Even with extreme texture, 4 × $0.75 = $3.00, under the cap.
- After each try I report the spend.

Run order once cleared: `python -I fal_helmet.py quote jobs/tryN.json`, then `run`, then `total`.

## (b) Fit pipeline: from the Tripo GLB to a game part

1. **Import and clean** (Blender 5.3 headless, below-normal priority), in a new file `Helmet_rebuild.blend`, with `OakumLeather_src.blend`'s Oakum appended for fitting:
   - Delete loose islands under 0.5% of the surface area.
   - Merge by distance (0.1 mm).
   - Recalculate normals.
   - Check the shell is closed around the head opening and the eye openings. The eye openings and the back cavity must stay **open**.
2. **Scale and place on Oakum's head.**
   - Align the helmet's inner cavity to Oakum's head: the same bounding-box centre and height as the `Head Mount` object in the source file.
   - The brow line sits on the forehead at eye height. The lenses sit centred on Oakum's eyes, with 6 to 10 mm clearance.
   - Scale uniformly only. Adjust until no head vertex passes through the inner shell (raycast check, worst case ≤ 0 mm).
3. **Retopologise or decimate to budget.**

   | LOD | triangles | method |
   |---|---|---|
   | LOD0 | ≤ 40,000 | voxel remesh at 1.5 mm, then QuadriFlow or Decimate to target; the rebuilt parts below are added on top within the budget |
   | LOD1 | ≤ 15,000 | Decimate (collapse) from LOD0; gears become normal-map relief |
   | LOD2 | ≤ 5,000 | Decimate from LOD1; pipes and gears baked into the normal map |

   - Bake normals and AO from the Tripo high mesh onto LOD0 (2048² for the shell).
   - The Tripo texture is only a colour reference. The metals are rebuilt as materials.
4. **Rebuild the parts generation turns into lumps**, as separate objects:
   - **Mouthpiece**: bright pierced brass in high relief, with a centre speaker and a side gear on each side.
   - **Pipes**: thick copper tubes with collars. Curve plus bevel, converted to mesh.
   - **Gears**: real toothed gears, each its own object with its own pivot so it can turn: 24T and 16T, plus the spoked wheel on the right hub.
   - **Lenses**: dark glass, not see-through to the face. The eyes are not in the mesh or the texture.
   - **Back medallion**: pierced, over the cavity, with the strap band running to both side hubs.

   I'll reuse Codex's helmet materials by name: `Antique bronze • main plate`, `Pale brass • burnished edge`, `Fire copper • tubing`, `Blackened brass • shadow` and `Instrument glass • polished`. The leather is near-black pebbled grain, with no blue-teal sheen.
5. **Bind to the head bone.**
   - Parent every helmet object to the armature's head bone (bone parent, not skinning), keeping its transform.
   - Gears get a small spin driver as an option, off by default.
6. **Hood and collar.**
   - The helmet sits inside the hood opening. The hood's front edge must not cut through the helmet's side hubs; check the helmet's front and its 3/4 views with the hood on.
   - The collar must clear the chin by at least 5 mm at a 30° head turn.
7. **Switching keeps Codex's drivers.**
   - Every helmet object is shown by the scene property `Helmet` (driver var `hat`).
   - Body pieces it covers keep `not hat`, on the existing 162 objects.
   - The lower-face set keeps `not (hat and jaw)`, with `jaw = ["Lower piece"]`, on the existing 23 objects.
   - New helmet objects get `hide_render`/`hide_viewport` drivers `not hat`. The mouthpiece group adds `jaw`.
   - Vesper's helmet stays a separate variant. Nothing here changes it.
8. **Export** an FBX per LOD to `Saved/OakumHelmet/export/`. Unreal import comes later, under the `unreal` lock.

## (c) Pass test

All renders use the matched helmet-only setup (ortho, transparent background, the same framing as the reference). The cameras for the four views are fitted **once**, on the try 1 mesh, by searching azimuth and elevation to maximise IoU. From then on they are frozen, so later rounds can't game them.

Scores, each reported separately:
1. **Silhouette IoU ≥ 0.90 in every view** (front, left, back, right).
2. **Brass coverage %**: an HSV mask (hue 25–50°, saturation > 0.35, value > 0.35) inside the silhouette. It must be within ±5 points of the reference in each view.
3. **Feature checks, pass or fail**, listed from biggest gap first:
   1. Silhouette: one long slope to a narrow chin, no neck flap breaking the outline.
   2. Back: an open dark cavity with a rim (and the pierced medallion).
   3. Gears: dense, overlapping raised brass clusters over the crown and sides.
   4. Side hubs: the layered hub (left) and the spoked wheel (right), with pipes running into each. Not mirrored.
   5. Pipes: thick copper tubes with collars, not thin wires.
   6. Brow and eyes: heavy angled, riveted brow plates over deep dark lenses that are not see-through, with both lens rings matched.
   7. Mouthpiece: bright pierced brass with side valves and a centre speaker, in high relief.
   8. Leather: pebbled grain, near black, no blue sheen.
4. **Eye check**: one sheet per round, reference row on top and render row below, four views. Copies go to `Previews/Oakum/Helmet/`.

Passing means 1 and 2 hold in all four views and all 8 features pass. A further fal try is spent only when the eye check shows a miss that generation can fix (silhouette, cavity or hub layout). Misses in the parts from (b)4 get fixed in Blender at no cost.

## (d) Fallback: hand rebuild

If the tries run out, or the cap is reached, without a usable base:
1. Block out the shell in Blender, with the four reference views as camera background images on the frozen cameras. Model the silhouette from front and side first (the slope to the chin).
2. Boolean-cut the back cavity, then add the rim and the medallion.
3. Bring in the parts from (b)4. They are the same either way.
4. Scatter gears by raycasting onto the crown shell; `render_rounds.py`'s `scatter_gears` is already written.
5. Run the same pass test, (c).

This costs nothing on fal, only Blender time.

## Results so far (2026-12-23)

**fal try 1** (`jobs/try1.json`, $0.65 list; the ledger stands at 1 try, $0.65 of $4):
- Tripo returned a closed solid: 495,824 triangles, 4096² colour, normal and ORM maps, face along +X (yaw −90 applied).
- Camera fit, frozen in `round_t1/cams_frozen.json`: front az −4°, left az 116° (search limited to 95–160°, because the free search picked the front three-quarter, which has the same outline), back 183°, right 233°.
- Raw silhouette IoU: front 0.950, left 0.947, back 0.976, right 0.950.

**Blender fixes** (`fix_t1.py` turns `work/t1_base.blend` into `work/t1_fix.blend`), for the coordinator's five faults:
1. Jaw cutaway and temple slits: a radial filler panel (`t1_radial.py` maps the gaps). It fills gaps with |az| ≤ 128° and el ≥ −62°, except the eyes. It is thickened by 10 mm and tucked 3 mm under the shell.
2. Right hub: the melted wheel is flattened into a seat. A new spoked wheel (24 teeth, 6 spokes, 0.17 of helmet height) is its own part, pivoting on local Z.
3. Back cavity: 95,827 inward faces are smoothed and given the near-black rough 'Recess' material.
4. Eyes: opaque dark glass recessed 10 mm, with pale-brass rims. The left and right fits are averaged and mirrored, so both match.
5. Leather and brass: the Tripo material is split by its own metal channel. Leather is darker, desaturated, roughness ≥ 0.74 and has weaker grain; brass is warmer and brighter.
Also, the mouthpiece is a separate object.

Pass 4 scores (`round_t1fix4/score.json`, `features.json`):
- Silhouette IoU: front 0.954, left 0.941, back 0.977, right 0.955. All pass.
- Brass coverage, render vs reference: front 7.9 vs 20.0, left 10.2 vs 13.4, back 8.9 vs 13.0, right 6.0 vs 12.8. Only left and back are within ±5 points.
- Features: 6 of 8 pass. Fails: 5 (pipes are thin bronze, not thick copper with collars) and 7 (the mouthpiece is not yet rebuilt bright and high).

**Fit on Oakum** (`fit_oakum.py` turns a copy of Codex's file into `work/Helmet_fit.blend`; Codex's helmet and inner cushions are hidden in the copy only):
- The scale and offset search clears 98% of head points by ≥ 0.44 cm (median 4.4 cm). 32 of 10,034 samples are up to 0.35 cm outside, at the neck edge.
- Scale is 1.55× the size of Codex's helmet, offset 3 cm down. Bone-parented to `head`, with drivers `not hat` and `not (hat and jaw)` for the mouthpiece.
- LODs: LOD0 39,411, LOD1 14,810, LOD2 5,918 triangles. LOD2 is 918 over its 5k budget, because the mouthpiece and filler floors don't decimate further. FBX files are in `export/`.
- Open: the helmet reads oversized (about 41 cm tall), because the tapered chin forces a large uniform scale. Next is a non-uniform scale or a cavity deform. The long-coat collar is not checked yet.

## Round 2 order (coordinator, 2026-12-23 01:46–01:53Z; dyl: "needs to be properly sized and fit to the face of our main character or warden here")
1. **Face fit on the OakumLeather (Warden) head**, each target shown by a still:
   - About Codex's helmet size (no bobblehead).
   - Lens centres on the eye centres ±3 mm; the lens depth clears the eyelids and brows.
   - The mouthpiece speaker centred on the mouth, clearing the lips and chin.
   - Inner shell 0.8–1.5 cm off the skin. No skin, ear, hood or hair (OakComb, -WardenSimLocks) through it; penetration check on the head plus hair cards or groom proxy.
   - Jaw and neck edge clear the collar and the long coat collar at neutral, at head turn ±60° and at nod ±30°.
   - Sheet: reference row, then worn front, side and 3/4, plus close-ups at the eye line and the mouth.
2. **Outer shell closed** behind the jaw (the round 1 panel filled only the silhouette, under a notch). Test: true 90° profiles with backface culling, plus a boundary-edge and hole count on the outer shell.
3. **Surface**: start again from try 1's own colour, metal and normal maps. Change only leather roughness and the metal mask; re-bake onto the LODs with a correct cage. Compare front-on with raw try 1 per area.
4. **Right wheel**: a ship's wheel (spokes with pegs past the rim), not a toothed gear.
5. Thick copper pipes with collars (separate curves); bright pierced brass mouthpiece in high relief; LOD2 ≤ 5k.
   - Also: the nose bridge sits over the nose, with the pupils level at the lens centres. The chin sits just inside the shell's chin, clear of the chest and collar, with some neck visible from the front and side. Head plus helmet read right against the shoulders.
   - Also deliver front and side views with the head ghosted through the shell (wireframe or 30% alpha), next to Codex's helmet from the same camera. If the face fit moves away from the reference's proportions, show that difference side by side and say what changed. The Warden and the OakumLeather Oakum are one character.
   - dyl: "make sure the cushions and the neck support are added in too."
     - **Cushions**: reuse Codex's inner cushions (collection 08, hidden in the round 1 copy). Refit them between the new shell and the head, in the 0.8–1.5 cm gap, at the crown, temples, cheeks and back. They touch or nearly touch the head, so the shell visibly rests on them. Dark padded or quilted leather.
     - **Neck support**: in the reference back view, the vertical panel or ridge at the bottom of the cavity (smoothed away in round 1). Rebuild it as a separate padded brace or strap from the lower back rim under the medallion, curving under the occiput onto the back of the neck. It must clear the collar at turn ±60° and nod ±30°. Codex's neck support (collection 09) is the starting point. Say what the shape is based on.
     - Show both from below and behind with the head ghosted, plus a section cut.
     - Keep the open dark back readable. The brace sits low and recessed inside the cavity, and no protruding flap comes back. The cushions fill the 1.0–1.5 cm gap, so the helmet looks worn, not floating. Add an inside view (looking up into the shell) and a back 3/4 view. If the brace hides the open back, render with and without it side by side for dyl to choose.

## Round 2 status (02:50Z, paused for Old Chimes round 14 until "Unreal free")
Done:
- Face landmarks on the OakumLeather head (`face_probe.py`, `work/face.json`): eyes L (3.20, −9.43, 164.33), R (−3.40, −9.34, 164.34); nose tip z 161.0; mouth z 156.5; menton about 152.5; head top 177.0; back y 10.03.
- `fix_t1.py` round 2: try 1's own colour, metal and normal maps, with only the leather roughness changed (≥ 0.66 where Tripo's metal channel < 0.45). The right wheel is a ship's wheel: 8 spokes past the rim to turned pegs, a rim ring and a hub, no teeth.
- `fit2_oakum.py` pass 1 (on the old round 1 surface): scale 30 / 32 / 30 (Codex's ref 28.3 / 30 / 26.9).
  - Lens centre vs eye: L (+2.2, +2.2) mm, R (−2.8, +1.2) mm. The lenses sit 2.7 cm in front of the lash line.
  - Lens openings 4.3 × 3.4 cm (85 % of try 1).
  - Speaker vs mouth: (+1.2, −2.2) mm; 3.6 cm in front of the lips.
  - Skin clearance median 1.36 cm, p5 0.31 cm.
  - Size 20.8 × 26.1 × 29.5 cm, 9–12 % over Codex's. The chin sat 3.6 cm under the menton.
Next, when free:
1. Rerun the fit (pass 2 is already coded): jaw 20 % shorter below the mouth line (a change from the reference's long chin, to be shown side by side); a centre-ray penetration test, so eye and neck openings no longer count as hits; lashes no longer used as obstacles; push-only final passes so the cushions sit inside the shell; LOD2 budgets cut.
2. `fit2_views.py` (24 stills) and `collar_check.py` (neutral, turn ±60°, nod ±30°, long coat on).
3. Outer-shell closure:
   - Build the patch at the interpolated OUTER radius, not tucked under. Overlap ring: 3 cells, at +1.5 mm over the shell edge, so it covers the notch rim.
   - UVs: map the patch's (az, el) onto the largest pure-leather square in try 1's colour map, so the patch shows try 1's own pebbled leather at the same texel density.
   - Test: true 90° profiles with backface culling on every material; and a radial-map gap count in the jaw region (|az| 70–128°, el ≥ −62°), which must be 0.
4. Pipes: trace the routes on a high-pass radial relief image (ridges that are metal-masked, long and thin). Rebuild them as curve tubes, radius 0.45–0.5 cm, copper (0.72, 0.36, 0.20), roughness 0.3, with collars (r × 1.35, 1.2 cm long) at the ends and every ~6 cm. They will be separate objects.
5. Mouthpiece: per-vertex colour from try 1's texture. Bright filigree becomes polished brass (0.86, 0.64, 0.30, roughness 0.22) displaced 3 mm outward along the normal; dark texels stay near-black holes.
6. Re-bake: Cycles normal bake, high to LOD0 (cage extrusion 0.5 cm, max ray 1 cm, 2048²). LOD1 and LOD2 reuse it (same UVs).
7. The PR 23 still issues (Saved/AAA/Queue.md) after the helmet, in the next unreal slot.

## Next Blender window: method 3 (coordinator, 03:40Z; replaces the earlier next-window plan)
Rule: try 1's OUTER surface never moves except by one uniform scale and placement. Clearance, ear room and every push-out come from the INNER surface. Keep `work/Helmet_fit2.blend` and `work/Helmet_fit2_23cm.blend` for comparison.

**Scale, and the conflict it raises (computed 03:41Z from `work/face.json`):**
- Eye spacing is 6.60 cm; try 1's lens spacing is 0.3226 units. Sizing by lens spacing gives 20.5 cm/unit, which makes the helmet 13.7 × 16.2 × 20.1 cm on a head that is 18.7 cm wide across the ears. That cannot be worn.
- So rule 3 applies: use the smallest uniform scale `s_min` that clears the head with the inner carve (shell ≥ 0.4 cm everywhere, ear recesses inside the side hubs).
- Lower bound from width alone: 29.1 cm/unit. That puts the lens centres 9.4 cm apart, 1.4 cm outboard of each eye. The lens openings are then 4.8 × 3.4 cm (half-width 2.4), so each eye still sits inside its lens, in the inner half.
- The window finds the true `s_min` by containment search. Placement: centre x on the eye mid-point; lens line z on the eye line; y so the speaker sits over the mouth and the lenses clear the lids by ≥ 1 cm. Report the lens-to-eye offsets in mm, the speaker offset and how far the chin hangs below his menton.
- No 20 % chin shortening, and no face, lens or mouth warps.

**Inner carve** (`fit3_oakum.py`):
1. Tag the inner faces (the inward-facing set, as for 'Recess').
2. For each inner vertex: take the nearest head, hair or cushion distance along its inward normal. Where it is under target, move it outward toward the outer surface. Targets: 1.0–1.5 cm over the cranium and sides, 0.6 cm in the ear zone. The vertex never comes within 0.4 cm of the outer surface along the same normal; record a thickness raycast per vertex.
3. Ear zone: carve recesses inside both side hubs (left layered hub; right ship's wheel seat), where the hub thickness adds room.
4. If any head point still can't clear with a 0.4 cm wall, raise `s` in steps of 0.5 and redo. The first passing `s` is `s_min`.
5. The 4 skin points and 62 brace points are handled by this same inner carve, with 0 left through the shell as the pass mark.

**Jaw patch**: closes the outer shell behind the jaw following try 1's own outer curvature, with no flare. Use the radial interpolation of the OUTER radius only, with no extra outward offset (it matches the rim surface ±1 mm). UVs come from try 1's leather area.
- `shell_test.py`: true 90° profiles with backface culling; the radial gap count in the jaw region must be 0; a boundary-edge count. Not reported closed unless it passes.

**Lenses and rims**:
- Smoky, semi-transparent dark glass: transmission 0.6, tint (0.05, 0.05, 0.06), roughness 0.05, so the eyes are faintly visible.
- Rims: the reference's thick riveted rings, set in the sockets. Built as a ring tube at try 1's socket edge, 0.5 cm tube, with 12 rivet heads, on try 1's own lens positions (no moves).

**Front-outline overlay**: added to the pass test. The reference front silhouette is overlaid on ours at the same scale, with widths measured at the brow, ear, mouth and jaw lines, then the ratio (ours / ref) at each.

**Renders**: worn views at 1024 px or more each (front, side, 3/4, back 3/4), with the eye-line and mouth close-ups. Chin sheet: reference profiles beside ours at uniform scale.

Then, unchanged:
- Lower pads refitted inside the new inner surface.
- Fixed cameras: hide 'Sweep' for the back and below views; inside view with only the helmet, cushions and brace visible; section with clip_start at x = 0.
- Thick copper pipes as separate curve tubes, and the bright pierced mouthpiece (brass, raised 3 mm).
- LOD2 ≤ 5,000: merge the wheel parts before decimating.
- Nod up 30° ≥ 0.5 cm: carve the back rim's INNER edge, or lift its inner lip; the outer surface stays.
Run inside the window with the deadline kill: fit3 → shell test → views → collar check → Pillow sheets.

**One allowed local exception (coordinator, 03:42Z): the eye regions.**
- After `s_min` is placed, each eye group moves inward as one rigid group by about 1.4 cm (the exact amount is the lens-to-eye x offset): socket, lens, rim and brow plate.
  - The weight is 1 inside the group's radius (the lens half-width × 1.3) and falls smoothly to 0 at 4.5 cm beyond it, so the nose bridge and cheeks blend.
  - Only the x and z components move; there is no scaling.
  - It applies to the outer and inner surfaces alike, so the wall thickness holds.
- Outline guard: the front-silhouette widths at the brow, ear, mouth and jaw lines must change by < 3 mm between A and B. Measured on the overlay; if any line exceeds 3 mm, shrink the falloff radius and redo.
- Mouthpiece: no move if the scale and placement already centre the speaker over the mouth (|Δx| and |Δz| ≤ 3 mm). Otherwise shift it the same local, rigid way and report the shift in mm.
- Deliver A (pure uniform scale, lenses off-centre) and B (eye regions shifted) side by side: front, 3/4 and the eye-line close-up, with the eyes visible through the smoky lenses in both. Add the outline overlay with the four widths for A, B and the reference.

**dyl, pinned on the flared lower-left jaw of the worn front view (03:45Z relay):** "the issue here is likely that some parts of the mask need to be spread along the jaw and neck. there is also a clear issue with the eyes."
- **Lower section, no flare, no squash**: at uniform scale, try 1's lower shell stays as it is, with no warp. A new lower extension continues it down along the jaw and onto the neck, the way the reference's long jaw slope reaches toward the neck.
  - The extension is a lofted leather band from the shell's lower rim loop.
  - Each rim vertex follows try 1's own surface tangent down (the slope continues, no flare), then bends to hug the neck at 0.8–1.0 cm off the skin. It ends 2–3 cm above the shirt collar.
  - The band's sides and back meet the neck support (Codex's nape brace), welded at the brace's top edge, so the jaw, neck and nape read as one piece.
- **Spread the lower parts**: separate try 1's metal clusters below the mouth line (connected components of faces with metal channel > 0.45: jaw pipes with collars, the side gears beside the mouthpiece, lower straps and rivets).
  - Each cluster gets a rigid move: it slides along the jaw line and down the side of the neck onto the extension surface, to where the reference shows them running (traced on the reference left and right views), oriented to the local normal.
  - The order along the jaw is kept, spacing about 3–4 cm. They don't bunch at the chin.
- **Inner carve, jaw and neck**: ≥ 0.5 cm in every collar pose (neutral, turn ±60°, nod ±30°), measured on the extension too.
- **Eyes**: dyl confirms they're clearly wrong. Fix: the socket, rim and lens rebuild (smoky lens, thick riveted rim in the socket) plus the one eye-region shift.
- **Next sheet order**: the pinned view first (worn front), as before (Helmet_fit2) and after (method 3, A and B). Then the rest.
- **Next sheet, close-ups (03:45Z)**: eyes and jaw line at ≥ 1024 px each, both front and side, each beside the matching crop of the reference.
  - Crops come from `reference/0_front.jpeg` and the side views, aligned by the lens centres and the chin point.
  - On the jaw close-ups, overlay each jaw pipe, gear and plate onto the reference: our cluster outlines in colour over the reference crop, at 50 % opacity.
  - Confirm with a check list: each part follows the jaw to the chin and back to the neck support, marked per part, with any part that's off called out.

## Redraw checks (if dyl picks option 1)
(a) In each edited front view, lens-centre spacing ÷ shell width without pipes ≈ 0.33 (try 1 is 0.48). The side and back views must agree with it: the same shell proportions and the same lens depth.
(b) Smaller lenses as well as closer ones, leaving room for a nose bridge of about 2 cm or more between the rims.
(c) Soft lighting in the stills, not hard white square reflections: a large soft-box or HDRI, so the smoky glass and the eyes show.
(d) The next sheet includes the cushions and the neck support worn: front, side and back.
Nothing is spent until dyl answers the card.

## dyl, 04:13Z (pinned on the A side view, cheek and behind the jaw): "we can make the mask fit alot closer to the head no?"
Answer: yes, by a per-axis fit (dyl's ask outranks the uniform-only rule, which was the coordinator's):
- sx, sy, sz each set to the smallest value that clears his head with the inner carve, with the target outer gap 1–1.5 cm. Expected about 21 × 25 × 29 cm.
- No local bends of the details.
- The inner surface goes to 0.8–1.2 cm off the skin, with ear recesses, resting on the cushions.
- His eyes stay inside the lenses; the lens openings shrink slightly rather than repeating B's bridge tear.
- Sheet: the per-axis fit beside the reference and beside A, plus the cushions and neck support worn front, side and back, under soft lighting.
Runs in the next Blender window; no fal spend.

## dyl 04:21Z: cutaway, thinning and goggles
- Cutaway done on A (`cutaway.py`, sheet `Previews/Oakum/Helmet/Helmet_cutaway_thickness.jpg`).
  - The wall is mostly 0.5–0.85 cm (median by zone 0.53–0.85; up to 3 cm under gears and plates).
  - The gap to skin is the bulk: median 2.2 (brow) to 5.9 (back), up to 7.5 cm.
  - So thinning the material from the inside widens the gap; it can't bring the helmet closer.
- Plan "liner" (keeps the outside): thicken the inside toward the head.
  - Each inner-surface vertex moves inward (toward the skin) until it is 1.0–1.2 cm off the skin; a minimum of 0.8 cm over the brow, ears and lens sockets.
  - It is displaced along the head-radial direction, with the displacement field smoothed (6 neighbour passes).
  - It never crosses the outer surface. Wall thickness is reported after.
  - The liner material is dark padded leather: Codex's cushion material, with a quilted normal at 0.4 strength.
  - Ear recesses: hold a 1.5 cm gap over the ears.
  - Sheet: the same cutaway, re-rendered, beside A.
- Goggles:
  - Smoky glass at roughness 0.25, coat off, alpha 0.5, so the eyes show.
  - Studio area lights ×3 size, for soft reflections.
  - Rims: try 1's own socket rings retained; the riveted rim seated flush, 1 mm proud of the socket.
