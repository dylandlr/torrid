"""Compare two registered 8-bit RGB renders through an explicit grayscale asset mask."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image

def measure(first,second,mask):
    if first.shape!=second.shape or mask.shape!=first.shape[:2] or not mask.any():
        raise ValueError('Require equal image sizes and a nonempty registered mask')
    a,b=first[mask].astype(float),second[mask].astype(float)
    diff=np.abs(a-b)
    return dict(pixels=len(a),mean_abs_rgb=float(diff.mean()),p95=float(np.percentile(diff,95)),
                peak=float(diff.max()),mean_rgb=[x.mean(0).tolist() for x in (a,b)])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('first',type=Path);p.add_argument('second',type=Path)
    p.add_argument('mask',type=Path)
    p.add_argument('--report',type=Path)
    args=p.parse_args()
    def image(path,mode):
        with Image.open(path) as im:return np.array(im.convert(mode))
    res=measure(image(args.first,'RGB'),image(args.second,'RGB'),image(args.mask,'L')>=128)
    s=json.dumps(res,indent=2)
    if args.report:args.report.write_text(s+'\n')
    print(s)
