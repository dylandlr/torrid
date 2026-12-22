# Council vote recorder

**Hand-cranked ballot punch with hydraulic selectors** · Railway Weigh House, Vey · [Page 563 of The Last Storm](Torrid-The-Last-Storm.pdf#page=563)

![The vote recorder on the clerk’s desk, showing the twelve brass voting keys between the two sets of clerk’s keys](recorder/hero.jpg)

[Download the interactive collection](https://raw.githubusercontent.com/dylandlr/torrid/main/Docs/Rainbook/Sages-Visual-Archive.html) and open the saved file. Choose **Try the recorder**. The keys are set for the evacuation of Net Wharf. Turn the handle, count the holes, then turn the paper over. The machine can count a vote. It has no way to tell whose finger was on the key.

## A test for the clerk

Set a fresh slip. Leave the red key alone and change only seat four. The count drops from seven in favour and five against to six apiece. Now reload order 41. Turn off just the red key. Seven holes, as before. This is the only control that can mark the edge of the slip. The blank signature spaces on the reverse are for the secretary and the absent adviser. **Check the paper records** opens the ballot from the story. Turn it over to see the signatures.

The painting on [page 563](plates/a37.jpg) shows the machine closed. This model opens the lid and separates its parts. The twelve numbered keys belong to the captive advisers. The clerk has the two outer keys at each end. Only the red key on the far right works a cutter.

## Trace the movement

| [Below the bar](recorder/keys.jpg) | [Fourth key, oil line and punch](recorder/line.jpg) |
| --- | --- |
| ![Gold blocks above steel punches and copper springs](recorder/keys.jpg) | ![A copper pipe leads from the key to a green cylinder, a rod and a gold block](recorder/line.jpg) |

Press a key 16 mm down in its 18 mm bore. The same volume of oil moves through a pipe to a smaller cylinder. Its 12 mm bore has four ninths the area, so the piston travels 16 × (18 ÷ 12)² = 36 mm. This assumes a sealed line full of oil. The longer stroke costs force. The oil has only to slide the block into place. The clerk supplies the force to cut the paper.

The [fork on the rod](recorder/ready.jpg) can move the brass block sideways while a vertical pin lets it travel down with the press bar. The [crank](recorder/crank.jpg) turns a pin 10.5 mm off the centre of the shaft. The pin slides across a slot. The frame carrying that slot can move only up and down. This is a Scotch yoke. Half a turn lowers the bar 21 mm. The second half lifts it back up.

| [Seat 04 · Yes](recorder/yes.jpg) | [Seat 05 · No](recorder/no.jpg) |
| --- | --- |
| ![The block fills the gap and the punch passes through the slip](recorder/yes.jpg) | ![With the block to the left, the bar misses the head of the punch](recorder/no.jpg) |
| A 26 mm block fills the space above the steel head. The spring compresses. | With the block out of line, the full 21 mm stroke still leaves a 5 mm gap. |

## Watch the same turn from three angles

[Seat four](recorder/line.mp4) · [Seat five](recorder/blank.mp4) · [The handle](recorder/crank.mp4)

In the offline archive, choose **Watch the press**. Pause on **Lowest point**, then switch angles. The three views stay on the same frame. Use the left and right arrows to move one frame at a time. These films show the recorded vote on order 41. Experiments with the keys make a fresh paper slip in the separate voting panel.

| Frame | Action |
| --- | --- |
| 01 | The paper is intact. The handle is at the top. |
| 24 | Seven brass blocks are in position. The clerk has set the proxy key. |
| 32 | The small blade cuts a V into the edge of the slip. |
| 39 | The seven steel tips reach the paper. |
| 54 | The yoke is at the bottom. Compare the springs. |
| 84 | The crank has completed a turn. |
| 97 | The clerk has released the keys. The paper is ready to take away. |

![Rail order 41. Columns one, three, four, six, nine, ten and twelve are punched. A triangular notch is missing at the right.](recorder/copy.jpg)

The holes match [page 589](Torrid-The-Last-Storm.pdf#page=589). The notch is on the left on the [reverse](Torrid-The-Last-Storm.pdf#page=597). Follow the two signatures.

## Rebuild the study

The public source includes the model generator, all eight Cycles stills and the three silent films. The book and the interactive collection can be rebuilt directly from those files. To change the mechanism, start at the repository root with Blender 5.3, the [book fonts](README.md), Python and FFmpeg with libx264. The following PowerShell commands build a fresh local scene, render the stills, verify the saved scene, render the films and rebuild the viewer.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender --background --factory-startup --threads 4 --python-exit-code 1 --python Docs/Rainbook/recorder.py -- model,hero,keys,crank,line,ready,yes,no,copy 2160 36 publish
& $blender --factory-startup --background Saved/Rainproof/abyss/Council-Vote-Recorder.blend --threads 4 --python-exit-code 1 --python Docs/Rainbook/pressfilm.py -- line,blank,crank 1440 32 optix
python Docs/Rainbook/cutmotion.py
python Docs/Rainbook/gallery.py
```

Omit `optix` to render on the CPU. Use `model` on its own in place of the list of stills to generate just the Blender file. It opens with the keys set. The numbered collections separate the frame, each station, the lights and the two cut faces. The scene runs at 24 frames per second. The archive plays those frames at 12 for inspection.

The renderer resumes complete JPEGs in `Saved/Rainproof/abyss/motion/1440x32`. Move the old proof directory aside before trying a changed scene at the same resolution and sample count. For a quick check, add `proof` to the second Blender command. It renders frames 24 and 54 only.

[pressfilm.py](pressfilm.py) checks the saved scene over all 97 frames. It measures the shaft angle, pin height, bar travel, key and piston travel, punch position, spring compression, cuts and minimum gap at a blank seat. [cutmotion.py](cutmotion.py) decodes the resulting films to check the frame count. The blank section reuses identical bar heights on the return stroke. Its key, paper and punch never move.

This is an editorial model. The springs and piston movements are keyed. The study assumes ideal fluid displacement and leaves out the detents, paper feed, the internal works of three auxiliary keys and the behaviour of the material being cut. It does not simulate pressure, wear or cutting force. The model, reader and book share the recorded votes in [warrants.py](warrants.py).

[View the mechanism in the art book](Net-Wharf.pdf#page=18) · [Back to the art notes](Aether.md) · [Read the chapter](Sages-of-the-Abyss.pdf)
