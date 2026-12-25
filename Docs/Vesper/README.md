# Vesper

Status, 25 December 2026: a robot model from dyl, in an HD and a light version. Both were imported into Unreal and filmed twice in Greater Vey on 25 December, in the `torrid-thirdperson` checkout on DylPC only. **The game itself never places Vesper yet.**

Not the mask that Oakum wears, and not the steam hammer in the lore book. Both are also called Vesper, and *vespers* is the name of the steam.

## What the model shows

- Stooped, long-armed, 1.76 m high as it stalks and 1.90 m in its rest pose. Walnut limbs, brass joints, a cracked porcelain face that splits into two prongs below the mouth.
- A lidded copper pot in the open chest, with pipes. A small handwheel on each shoulder. Three brass hoops from the back to the crown.
- Seven hooked blades. The third finger of the left hand ends in a bare stump.
- One crack in the cheek is mended with gold. The eyes glow ice blue.

## What it is in Vey

dyl, 25 December 2026: "vesper will just be the name for a robot model right now--lore still needs to be developed but likely the machines were used for a variety of utility."

So Vesper is a model of machine, not one character, and there can be many. Its work, maker, history and place in the city are open. Don't write any of them as fact, here or in the lore book.

## What the file can't do yet

There is one clip, the stalk, made for 0.36 m/s. Standing, turning, stopping and any kind of work still need animating.

## The files

dyl, 25 December 2026, chose the two to use. Both come from dyl's Meshy project folder, `Moonclaw`.

| dyl's file | In Unreal | Triangles | Pictures | Use |
|---|---|---|---|---|
| `Vesper-Gilded-Scar-HD-v4.glb` | `SK_Vesper` | 1,782,458 | 4096 | the main Vesper |
| `Vesper-Gilded-Scar-Gameplay-v5.glb` | `SK_VesperGameplay` | 74,038 | 2048 | when a lot is happening on screen |

- The HD file goes in with every triangle and is drawn by Nanite. Nanite doesn't support morph targets, and Vesper has none.
- Both have the same 39 joints and the same 2.8 s stalk, so they share one skeleton and one clip, and any new clip works on both.
- v5 draws the claws' five metals with one small picture instead of five materials: four materials instead of eight.
- Nothing chooses between them yet. That belongs to whatever places Vesper.

The repo is public, so the models and the pictures are **not** in it. The packed files are in the project's files as `vesper/vesper_pack_v4_v5.zip`. Keep them zipped there: that folder adds data to loose PNGs, and the import then refuses them.

```
python3 Tools/vesper/pack_vesper.py <HD-v4.glb> <Gameplay-v5.glb> <pack>
python3 Tools/vesper/check_pack.py <HD-v4.glb> <Gameplay-v5.glb> <pack>
```

Before packing, both files get their chin put right. In dyl's files the lower mask is tied up to a third to the spine and an eighth to the neck, so the stoop drags it sideways: up to 63 mm, in every frame of the stalk. `straighten_chin.py` ties it to the head alone and changes nothing but those weights. The prongs were also shorter and blunter than in dyl's pictures: `sharpen_chin.py` takes them from 7.1 to 9.5 cm below the lip and gives them points. Afterwards the lower mask stays within 0.1 mm of the head through the whole stalk, in both files. dyl's own files are left as they are.

```
python3 Tools/vesper/straighten_chin.py <HD-v4.glb> <HD-straight.glb>            # the same for v5
python3 Tools/vesper/sharpen_chin.py <HD-straight.glb> <HD-straight.glb> <HD-chin.glb>
python3 Tools/vesper/sharpen_chin.py <HD-straight.glb> <v5-straight.glb> <v5-chin.glb>
```

`import_vesper.py` replaces a model that was imported from another file, on the same skeleton. Both corrected models went in that way on 25 December with no errors, and the chin is straight in the film from the street.

`check_pack.py` reads the FBX files back. On 25 December both kept every triangle, and every joint was within 0.001 mm of dyl's files through the whole stalk.

On DylPC, with dyl's yes, free disk space and the `unreal` claim: unpack `vesper_pack_v4_v5.zip` into `Saved\Vesper` and run `Tools\ImportVesper.ps1`. It writes only to `/Game/Workshop/Vesper`.

To see both in the city after the import and a build, run the game with `-AshStairs -WideCity -VesperFilm -usefixedtimestep -fps=96`. It films three cuts of the HD model and one of up to six light ones, 384 pictures in `Saved\Screenshots` (`Vesper0000.jpg` on, a fraction of the 1.4 GB that PNG takes), and logs `VEY VESPER PASS`. It is left out of shipping builds, and the game itself never places Vesper. It built with no errors and passed on 25 December.

The clip needs the skeleton's root scale of 100: it came in with 1, and Vesper played 1.5 cm tall. `import_vesper.py` now corrects that and checks the height. That correction ran over an existing import, not from a clean one.

## How it should look

dyl's own pictures are the target: warm red-brown walnut, clearly copper pot, bright steel rods, cream porcelain, and eyes that stay blue. In Blender use the `Khronos PBR Neutral` view and light that surrounds the model, because most of it is metal and only shows what it reflects. The first renders used a contrasty AgX view, which turned the walnut nearly black and the eyes white.

In Greater Vey the street light alone left the walnut almost black. Its picture is stored at 3% brightness, about a third of real walnut. The picture stays as dyl made it: the material lifts only the wood (parameter `Wood`, default `WOOD` in `import_vesper.py`), and leaves metal, porcelain and bone alone. The film now adds no light of its own; `-VesperFill=5` brings the first film's lamp back for comparing. `-VesperLook` takes a picture of eight strengths in every cut, to choose `WOOD` by.

The first film's jagged edges were not in the model. They ran along the houses too, because each picture was a step four times larger than one in play. With `-fps=96` the film takes every fourth step. The claws are fine, very smooth metal, so their materials now turn a little rougher where they bend inside one pixel.

**Run in Unreal on 25 December.** `WOOD` is 4.2 red, 3.8 green, 5 blue, chosen from `-VesperLook` and two test films. The lit shoulder reads about (93, 63, 49) in street light, where strength 1 gave (66, 52, 40). A blue of 7.5 came nearer to the picture we aimed for, (98, 72, 67), but it turned the carving pinkish grey and the shadows mauve. Above 5 the carved lines go tan and milky. The face and the bone plate measured the same at every strength.

The finer steps leave fewer teeth on the edges, and the claws no longer break into specks, but neither is gone: thin edges just uncovered by the walk still show steps. Without the lamp the copper pot looks more like brass.
