# Chapter 11: From capture to game

**The pipeline.** Capture → joint angles → the character's own bones → contact solve → loop → engine.

- **Carry over angles, not positions.** Then rebuild the feet, because other bones give other foot positions.
- **Compare at equal effort.** Divide lengths by leg length and speed by √(g·leg), or a tall body looks odd to the measure
  for being tall.
- **Low harmonics carry a walk's outline, not its life.** Nine sine waves draw a stride closely enough for the eye and for
  a distance score. Critics still caught walks rebuilt that way: how the small quick parts of all joints belong together is
  what goes missing. Use the waves to *change* a captured stride, not to replace it (ours).
- **Averages shrink.** People peak at slightly different moments, so the mean curve is too flat. Give the size back.
- **Changing clips.** *Inertialization* cuts at once to the new clip and lets the old difference fade, instead of
  blending two clips; it was made for Gears of War 4 [22]. Change clips when the same foot is in the same phase.
- **Motion matching** searches many captures for the frame that best fits the pose and the path ahead [23]. It needs a lot of data. Clips with matched phases are enough for a few speeds.
- **Stride warping** in Unreal stretches a stride to the real speed [24]. A help for small gaps, not a second gait.

**Licences.** CMU's database may be used in a product that is sold, but not resold as data. 100STYLE is CC BY. LAFAN1 and
Bandai Namco's sets bar commercial use, and SFU's and AMASS do too: measure with them at most, never ship.

## Sources for this chapter

22. Bollo, "Inertialization", GDC. https://www.gdcvault.com/play/1025331/Inertialization-High-Performance-Animation-Transitions
23. Ubisoft La Forge, "Introducing Learned Motion Matching", 2020. https://www.ubisoft.com/en-us/studio/laforge/news/6xXL85Q3bF2vEj76xmnmIu/introducing-learned-motion-matching
24. Epic Games, "Pose Warping in Unreal Engine". https://dev.epicgames.com/documentation/en-us/unreal-engine/pose-warping-in-unreal-engine
