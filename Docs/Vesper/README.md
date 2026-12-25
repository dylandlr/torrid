# Vesper

Status, 25 December 2026: a robot model from dyl (`Vesper-Gilded-Scar-HD-v4.glb`). Lighter versions and the import script are made. **Nothing has been imported or run in Unreal.**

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

The original has 1,782,458 triangles, 115 MB, 39 joints, a 2.8 s stalk on the spot that loops exactly. Too heavy for the game as it is.

| Version | Triangles | Use |
|---|---|---|
| LOD0 | 168,756 | close up |
| LOD1 | 56,754 | across a room |
| LOD2 | 18,156 | far |

LOD0 has a new normal map made from the original's surface. The old one dented the brass hoops once there were fewer triangles.

The repo is public, so the model, the light versions and the pictures are **not** in it. The packed files are in the project's files as `vesper/vesper_pack.zip`. Keep them zipped there: that folder adds data to loose PNGs, and the import then refuses them.

```
python3 Tools/vesper/build_vesper.py <original.glb> <out> 150000    # and 50000, 15000
python3 Tools/vesper/bake_normal.py <original.glb> <out>/Vesper_150k.glb <T_Vesper_N.png> 4096
python3 Tools/vesper/pack_vesper.py <out> <original.glb> <T_Vesper_N.png> <pack>
python3 Tools/vesper/check_pack.py <original.glb> <pack>
```

`check_pack.py` reads the FBX files back. On 25 December every joint was within 0.002 mm of the original through the whole stalk, and each version was within 0.7 mm of the original's size.

On DylPC, with dyl's yes, free disk space and the `unreal` claim: unpack `vesper_pack.zip` (70 MB) into `Saved\Vesper` and run `Tools\ImportVesper.ps1`. It writes only to `/Game/Workshop/Vesper`.
