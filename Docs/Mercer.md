# Mercer

[Shop windows](../Previews/Studio/Mercer.html) · [Production room](../Previews/Studio/index.html) · [Film](../Previews/Studio/Mercer.mp4) · [Play from the Green Market](../Builds/Mercer/Windows/Walk%20the%20Shops.cmd)

## What to check

Walk past the Green Market and look along the counter. The pears sit in three wooden trays. A narrow leaf projects above the fruit. The remaining angular edge is most apparent in the yellow row. At Tide Almanacs look down at the page blocks. At the Medical College compare the shoulder of a flask against the window. The same ceramic profile still appears at more than one merchant. The flames are solid, static shapes. All display goods in this study are scenery.

The film contains eight two-second camera passes from the Windows game at a fixed 24 fps. It has a separate mix of StreetSong and existing ElevenLabs cues. The comparison page uses the actual captured JPEG files. Drag the divider, use the film strip to scrub, or switch to the Blender view. The moving camera is scripted and the captures do not measure gameplay frame rate.

## Production notes

- [Blender scene](../Art/Cases/Mercer.blend) and [bench](../Tools/case_bench.py) share eight profiles with [the engine](../Source/Torrid/ShopProfiles.inl). The two Blender renders test light and heavy grain. In Unreal the lathe uses the game's existing regional materials and cylindrical UV coordinates. Blender lights, materials and camera settings remain separate.
- [The display geometry](../Source/Torrid/BoroughCaseStock.inl) is generated in metres using the storefront's origin and axes. The first test placed detailed meshes across entire blocks. Peak district triangle count grew by 21.81%, above the 10% limit. It also exposed repetitive labels and book heights.
- The second pass uses a 28 m entry radius and a 36 m exit radius, evaluated at street streaming updates. A block refreshes its merchandise sections when a shelf changes state. The architecture, doorway collision and lamps stay in place. Distant displays use strips along the source profiles. The peak increase on the same route fell to 2.79%. This is a geometry check. Timing and visible transitions on a long drive still need review.
- Use [the verification script](../Tools/check_mercer.py) with the retained source and capture sets. It checks 384 matched poses per take, hashes the images and compares 24 front and side views across the preview, main editor and Windows runs. It also checks 28 city views, 36 interior doors, the Windows binary and the prior readback of the unchanged audio archive.
- [Stage information](../Saved/Studio/Pavement/Cases/Stage.json) lists the shared files. The Mercer game executable and game saves are separate. Five cooked archives are NTFS hard links to Canopy. Do not patch their contents in place. Stage future content changes into fresh files. Copy the Windows folder when moving this build to another drive.

## Files to keep

The comparison page reads images under `Saved/Studio/Pavement/Cases` and `Saved/Studio/frames/Blender`. The self-contained film can be played separately. The initial and rejected versions are retained under Control and Turned. Seal is the selected preview. Main is the production editor run and Live is the Windows run. [Checks](../Previews/Studio/MercerProof.json) · [Cue sheet](../Saved/Studio/Pavement/Cases/CueSheet.json).

