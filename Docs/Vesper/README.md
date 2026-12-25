# Vesper

Status, 25 December 2026: the model is dyl's (`Vesper-Gilded-Scar-HD-v4.glb`). Everything under "Proposal" is a proposal until dyl says yes.
Lighter versions and the import script are made. **Nothing has been imported or run in Unreal.**

Not the mask that Oakum wears, and not the steam hammer in the lore book. Both are also called Vesper, and *vespers* is the name of the steam.

## What the model shows

- Stooped, long-armed, 1.76 m high as it stalks and 1.90 m in its rest pose. Walnut limbs, brass joints, a cracked porcelain face that splits into two prongs below the mouth.
- A lidded copper pot in the open chest, with pipes. A small handwheel on each shoulder. Three brass hoops from the back to the crown.
- Seven hooked blades. The third finger of the left hand ends in a bare stump.
- One crack in the cheek is mended with gold. The eyes glow ice blue.

## Proposal: the pruner of the old orchard

Built long ago for the pear orchard under Vey, by whoever built the Keeper. They share the porcelain. The Keeper washed the fruit; Vesper cut the wood.

- **The blades are pruning hooks.** She was let out in the evening, after the pickers went up, which is where the name comes from. It is older than the steam.
- **The pot held bluestone wash,** the growers' cure for the grey bloom on the pears. It was never a boiler, because no steam may be used near bloom. The Dry Order's measure, one grain to the bucket, was copied from the mark inside her lid. Nobody told her what it was used for.
- **She is a winder.** The two wheels wind her, one for each arm, and like any winder she can only be wound by a living hand.
- **She stopped nineteen years ago,** when the orchard was drowned and there was nothing left to cut. She was left standing in the dry end of it.
- **Nine days before the sale the dead orchard came into leaf, and she began to work again.** Nobody has owned up to winding her.
- **What she hunts.** A pruner takes out water shoots, the straight growth that drinks and bears no fruit. She knows living wood by the bloom on it. The orchard is under brine, so the only bloom she can find now walks about and coughs.
- **The missing blade** is Tamsin Ruck's pruning knife. It has been handed down with the post of head pruner.
- **The gold** is a careful repair, and the Orchard Office never paid for gold. The Keeper has no entry for it, which is odd, because she enters everything.

### Leave open

Who wound her. Whether she knows the player. Who told the orchard to come into leaf, which the story bible says is never answered.

### Checked against the story bible

`SPINE.md` and the machines chapter, read 25 December 2026. She is not a jailer: the dock has no lock and no guard, and that must stay true. She never goes near the dock. New facts here that the lore book does not have yet: the shared maker, the mark in the lid, Ruck's knife. The lore book thread decides whether to take them.

## Proposal: where she stands

Room four under the Exchange, **"The forgotten pear cut"** (`Zone==4` in `Source/Torrid/BoroughBelow.inl`). It already has a pear stump five metres wide, salt reefs, teal and amber lamps, and a clue about children's heights scratched into a root. She fits: the passage beside the stump is 3.3 m wide and she needs 1.4 m.

1. You come in and she is standing by the stump, eyes out. She looks like a statue.
2. Go past her and the eyes light. She starts to stalk, at 0.36 m/s, which is the speed the feet were animated for. You can always walk away. She does not stop.
3. She keeps the stump between you and the far cage. You have to lead her round it.
4. If she reaches you she does one clean cut and takes something you carry that holds water. She does not kill.

Needed for this and not in the file: standing still, waking, turning, the cut, stopping. There is one clip now, the stalk.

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
