# Torrid  /  Residents of Vey

[Open the portrait comparison](Cast.html) · [Watch the Windows performance study](../Previews/Cast/Cast.mp4) · [Fit a new face](FitCast.html)

The Windows visit starts with the existing city and puts the new Sef Linn behind the test bench. From **Builds/Cast/Windows**, run **Play Cast.cmd**. Press **Y** outdoors, approach Nine Reeds and press **E** at the door. Walk to the bench and press **E** to ask Sef for a test. To play the claim quest, start at **6** instead. Take the claim at Orr & Finch, leave with **C**, visit Sef, then bring the phial back to Nib. The claim lasts for this visit. Mara appears at the bench only during camera tests. The original story and crowd meshes are unchanged.

The asset ZIP includes the art, performance study, local tools and integration excerpts. Extract its folders together. Open Docs/Cast.html to review the work without an engine. The complete UE project and Windows game live separately in the Torrid workspace. The .blend masters have packed textures. The .glb files carry both skeletal takes and the materials in metres.

## The two reference performances

| Asset | Sef Linn | Mara |
| --- | --- | --- |
| Portable mesh | 236,217 triangles | 239,561 triangles |
| Skeletal hierarchy | 61 bones | 61 bones |
| Work cycle | 8.00 s | 8.00 s |
| Reply take in Unreal | 8.617 s | 7.217 s |
| Groom | Loose dark curls | Salt and pepper curls, wire frames |
| [Game view](Cast.html) | [Sef](../Previews/Cast/SefGame.png) | [Mara](../Previews/Cast/MaraGame.png) |
| Full length | [Sef](../Previews/Cast/SefBody.png) | [Mara](../Previews/Cast/MaraBody.png) |

Each character has a 50-bone body including 30 finger segments and 11 facial controls. The facial controls move the jaw, upper lip, lip corners, upper and lower lids, brows and nose. Each material set has separate base colour, tangent-space normal and packed roughness/metallic maps. The coat atlas is 4096², skin is 2048² and hair and fittings use 1024². The 4K bake reprojects and refines existing surfaces. Output dimensions alone cannot recover missing source detail.

The packaged performance study contains 381 rendered frames at 24 fps. The two existing voice recordings were mixed back onto their fixed-step takes. Jaw displacement follows smoothed short-window RMS energy. The written shop replies trigger a speaking gesture with no new audio. Individual words in the quest do not have matching spoken recordings. Eyes are painted on fitted surfaces with lid deformation. Mouth opening stretches a textured seam. Independent eyeballs, a mouth interior, phoneme poses, strand dynamics, walking cycles and crowd LODs remain production work.

Mara's first FBX import includes two coincident triangles inherited from the source. The editable and portable copies omit them. The original FBX is preserved to match the verified Unreal package. The current generator removes duplicates before the bind. The difference is recorded in Art/Cast/Mara/Bind.json.

## Make a resident

Run commands from the project root with PowerShell 7. Local requirements include Python with NumPy, Pillow, numba, SciPy and OpenCV, Blender 5.3 and for the game stages Unreal Engine 5.9 with its Python editor plugin. The project can load its existing Saved/WorksBakePkgs dependencies. Set UE_ROOT if the installation is elsewhere. Pass -Blender with an alternate executable path if necessary. Keep assertions enabled. Builds make no paid calls.

### 1 · Choose an identity and body

Keep a named identity reference with the resident's role, age, complexion, persistent marks, hair, silhouette and clothing. Sef's teal work scarf and scarred cheeks distinguish him from Mara's ochre wrap, high ivory collar and fitted wire frames. Use [the reference records](../Art/Cast/Receipts.json) to reproduce the art direction. For a new fal plate, edit an approved original character image with google/nano-banana-3/edit. Keep the person in the reference, front-facing, square, centered at eye height, neutral mouth, open eyes, diffuse even light, painterly detail on the cheeks, dry sun exposure and natural asymmetry. Retain the hairline, face proportions, brows and scars. Ask for a separate bare face when fitting physical eyewear. Use a 2K portrait, check both sides and reject a changed identity before rigging. Store the approved square PNG as Art/Cast/Id.png. The script can also use an artist-painted plate.

Use a unique ID such as Rill01. Supply these files under Art/Cast/Inputs/Rill01.

* Body.glb contains one upright unrigged triangular mesh with transforms applied, an indexed primitive, normals, UV0 in the unit square and embedded base colour and metallic-roughness textures of at least 1024². The figure faces +Z with Y up. Use a neutral pose, arms separated from the torso, hands hanging at the cuffs, feet close to hip width. Reject fused props or fingers crossing the coat. Use a separate modelling pass for other poses.
* Reply.wav is 16-bit PCM speech. Leave a quiet lead and tail, avoid music and check the pacing by ear.
* Body.json gives height in cm and both wrist centres relative to the body bounding box, with the floor as zero height. Coordinates are negative toward the front, signed sideways, then elevation. Measure the wrists on the actual body. Choose a close cuff pattern. Sef has wide hanging gloves, Iona has narrow cuffs, Mara has an asymmetric satchel-side fit. Here is the tested Sef input.

```json
{"heightCm":182,"hands":"Sef","wrists":[[-1.5,-30.2,93],[0,29.35,93]]}
```

The alternative source is a matched set of Torrid FIG1, face registration, RIG1 hand data and figure maps, as used by Sef and Mara. A raw GLB starts with its original garment atlas. Optional Garment.face and Id.png in its input folder can add a registered garment projection. Garment.face must have one little-endian float32 (u,v,weight) triple per post-tailoring vertex.

### 2 · Register and build

```powershell
.\Tools\BuildCast.ps1 -Stage Prepare -Role Rill01
```

Open [Face registration](FitCast.html) locally. Load Art/Cast/Rill01Fit.png and the square portrait. Both views use the same seven landmarks. Copy the resulting property into [Roles.json](../Art/Cast/Roles.json). All mesh landmarks are measured on the right 600 × 600 pane, 20 pixels per centimetre. Portrait coordinates are normalized to a 520 × 520 grid. Pitch is half the eye separation. The local depth image Rill01Depth.npy stores the frontmost surface in centimetres, increasing toward the viewer. Choose a cutoff behind both eyes and ahead of the ears. Inspect the edge of FaceCheck.png once built.

Tune armSplit for the inside edge of the arm at reference height 182 cm. Reach is an additive forearm angle in degrees. Turn sets the dominant direction to 1 or -1. Blinks are seconds within the eight-second cycle. Tint adjusts warm skin transitions in RGB units. Check the short curl placement and the physical glasses in profile. Change cast_groom.py for other haircuts or frame shapes. Avoid using the short curl pattern on hats or exposed scalp.

```powershell
.\Tools\BuildCast.ps1 -Stage Build -Role Rill01
.\Tools\BuildCast.ps1 -Stage Check -Role Rill01
```

The build measures the source, checks the landmarks, bakes the three material sets, subdivides the facial surface locally, fits the expression weights, adds geometry and exports both actions. It opens the GLB again in Blender and evaluates a pose change. Inspect Previews/Cast/Rill01Portrait.png, Side, Blink and Body before importing. A bad fit needs corrected input or modelling. Judge eyelid closure, ear and jaw colour, attachment clearance, seams, wrists and floor contact.

### 3 · Import and audition

```powershell
.\Tools\BuildCast.ps1 -Stage Import -Role Rill01
.\Tools\Build.ps1 Torrid
.\Tools\BuildWorkshop.ps1
.\Tools\PackageCast.ps1 -SkipBuild
.\Tools\BuildCast.ps1 -Stage Audition -Role Rill01
```

Import uses the project's existing editor binaries and follows with a fresh editor verification. Rebuild the editor first if its binaries are missing. The UE library is /Game/Workshop/Cast. Keep the skeleton, SK_Id, A_Id, A_Reply_Id, three materials and nine maps together. Shader connections, skeletal usage, size, sRGB, compression, normal green flip, slots, bone names, height and take lengths are checked. A pending or verified import locks its ID against rebaking. Use a fresh ID for revisions. For an interrupted import, rerun Import against the identical source. SHA-256 receipts pair the FBX and map sources with the import.

Packaging targets Builds/Cast/Windows, independent of the Ash Stairs archive. Audition temporarily fits one imported resident into the working shop, using measured eye height and first blink time. The four paired views land in Previews/Cast/Auditions/Rill01. Check the visible result before assigning a job. Story placement is an explicit game design decision. Use Source/Torrid/ReedRun.inl as the binding example for this development visit.

### 4 · Repeat the original checks

```powershell
.\Tools\BuildCast.ps1 -Stage Check
.\Tools\BuildCast.ps1 -Stage Verify -Role Sef,Mara
.\Tools\BuildCast.ps1 -Stage Proof
python -B Tools/cast_bundle.py
```

Proof uses the existing Windows stage and editor. It checks both portraits, profiles, blinks and counter views, captures the two takes, decodes the reel with audio, and exercises the two-shop quest. [Parity.json](../Previews/Cast/Parity.json) records mean absolute RGB error over each central 1200 × 720 region on a 0–255 scale. The test fails at 8. This compares two Unreal runtimes under the same lights. The fal plates and Blender renders serve as separate visual references. High-density meshes are for named, nearby characters. Profile the GPU, memory, skinning cost and several simultaneous residents before increasing density.

