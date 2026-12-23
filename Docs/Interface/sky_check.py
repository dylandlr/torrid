"""Flag the UE sky coverage warning in native 1600 x 900 captures.

The positive control contains only the luminance samples of the original
Files capture at pixels [620:1146,9:39]. The actual capture files are read
without modifications. This is a targeted diagnostic, not a generic detector
for black skies or other rendering problems.
"""
from pathlib import Path
from argparse import ArgumentParser
import numpy as np
from PIL import Image

def score(frame):
    # UE prints the same block every 512 x 256 pixels before temporal upscaling.
    # The original viewport was at 83.33%. Also check full pixel resolution.
    match = partial = 0.
    for scale, dx, dy in [(1., 613,307), (1/1.1976,512,256)]:
        h, w = np.rint(np.array(sample.shape)*scale).astype(int)
        ref=sample[np.rint(np.arange(h)/scale).astype(int)[:,None],np.rint(np.arange(w)/scale).astype(int)]
        # Clamp local x gradients to limit influence from other high-contrast HUD features.
        reference=np.clip(np.diff(ref.astype('f'),axis=1),-14,14)
        norm=np.sqrt(np.sum(reference*reference))
        for n in range(3):
            for m in range(3):
                x0=round(7*scale)+n*dx
                y0=round(9*scale)+m*dy
                area=frame[y0-3:y0+h+3,x0-3:x0+w+3]
                if area.shape!=(h+6,w+6):continue
                grad=np.clip(np.diff(area.astype('f'),axis=1),-14,14)
                regions=np.lib.stride_tricks.sliding_window_view(grad,reference.shape)
                cross=np.einsum("ijkl,kl->ij",regions,reference)
                denom=np.sqrt(np.einsum("ijkl,ijkl->ij",regions,regions))
                corr=cross/(np.maximum(denom,1)*norm)
                match=max(match,float(np.max(corr)))
                # A failed base-pass on a foreground mesh may expose only a few letters.
                # Scan overlapping subwindows as well as entire strings.
                if np.max(corr)>.055:
                    for left in range(0,reference.shape[1]-78,36):
                        sig=reference[:,left:left+82]
                        tiles=regions[:,:,:,left:left+82]
                        dot=np.einsum("ijkl,kl->ij",tiles,sig)
                        length=np.sqrt(np.einsum("ijkl,ijkl->ij",tiles,tiles))
                        corr=dot/(np.maximum(length,1)*max(np.linalg.norm(sig),1))
                        partial=max(partial,float(np.max(corr)))
    return match,partial

sample=np.load(Path(__file__).with_name("sky_warning.npz"))["sample"]
if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path,nargs='+',help='Capture folders or individual full-size PNG files.')
    args=parser.parse_args()
    files=[]
    for p in args.path:
        if not p.exists():parser.error(f'{p} not found')
        files.extend(sorted(p.glob('*.png')) if p.is_dir() else [p])
    if not files:parser.error('No PNG screenshots found')
    flagged=[]
    wrong_size=[]
    for f in files:
        with Image.open(f) as img:
            if img.size!=(1600,900):
                print(f'{f.name} unsupported size {img.size}')
                wrong_size.append(f.name)
                continue
            match,partial=score(np.asarray(img.convert("L")))
        bad=match>.14 or partial>.25
        if bad:flagged.append(f.name)
        print(f'{"WARNING" if bad else "clean":7s} {match:.3f} {partial:.3f}  {f.name}',flush=True)
    print(f'{len(files)-len(wrong_size)} checked, {len(flagged)} sky alerts, {len(wrong_size)} untested')
    raise SystemExit(1 if flagged else 2 if wrong_size else 0)
