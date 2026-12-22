# Steam film captures (PR 7)

Before-and-after captures of the VEY steam effect on the four service stops. The source files are in `Saved\Physics` (not tracked); these copies are smaller re-encodes.

| File | What it is | Source |
| --- | --- | --- |
| `Steam_before.mp4` | Service film before the steam rework, taken at **455b108** | `Steam_455b108.mp4` |
| `Steam_after.mp4` | Service film after round 3, taken at **8818f93** | `Steam_8818f93.mp4` |
| `Compare.jpg` | Three-way compare sheet: 455b108, 3c3a6c2 and 8818f93 side by side | `sheet3_compare.png` |
| `Dew.jpg` | Dew stop, frame 80 (8818f93) | `Steam3_Dew.png` |
| `Sweep.jpg` | Sweep stop, frame 200 (8818f93) | `Steam3_Sweep.png` |
| `Porter.jpg` | Porter stop, frame 340 (8818f93) | `Steam3_Porter.png` |
| `Mole.jpg` | Mole stop, frame 470 (8818f93) | `Steam3_Mole.png` |
| `DewClose.jpg` | Dew close crops at frames 72, 86, 95 and 105 (8818f93) | `sheet3_Dew_close.png` |

Films: 1280 wide, H.264 CRF 28, yuv420p, faststart, no audio. The source films are 30 fps at 1600x900. Stills: JPEG quality 88; the four stop stills are scaled to 1600 wide.

## How the films were taken

Each film is 480 frames from `UnrealEditor -game` with the editor build of the named commit (log line "VEY service pass 4"):

```
Torrid.uproject -game -AshStairs -WideCity -ServiceFilm -usefixedtimestep -fps=30
  -NoSteam -NoScreenMessages -RenderOffscreen -windowed -ResX=1600 -ResY=900 -ForceRes
  -unattended -NoSplash -NoP4 -NoLiveCoding -NoSound -DisablePlugins=ModelContextProtocol
  -UserDir=<scratch dir> -Abslog=<log>
```

The timestep is fixed, so the frame numbers match across all three rounds.

## Verdict by round

1. **455b108**: the steam was flat white discs. It fired at all four stops but was mostly faint, and where it did show it read as soft discs, not vapour.
2. **3c3a6c2**: lit puffs with noise. The disc rims and glow are gone. The puffs are grey in shade and broken up, and they read as vapour at **Sweep, Porter and Mole**. Dew was still too faint to see in the full frame.
3. **8818f93**: the Dew vents moved onto the plinth. Dew is better but **still faint**: thin wisps at deck level drift to screen right within a few frames, and there is no plume from the front slot or the shoulder. Sweep, Porter and Mole hold.

Open item: the Dew plume.
