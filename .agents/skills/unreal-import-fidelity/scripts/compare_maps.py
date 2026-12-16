"""Compare decoded 8-bit PNGs with editor source exports, without resizing or color transforms."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image,ImageChops

def inspect(path):
    with path.open('rb') as f:
        header=f.read(26)
    if header[:8]!=b'\x89PNG\r\n\x1a\n' or header[24]!=8:
        raise ValueError('Expected an 8-bit PNG for '+path.name)
    with Image.open(path) as im:
        if im.mode not in ('L','LA','RGB','RGBA'):
            raise ValueError('Unsupported channels in '+path.name)
        return im.convert('RGBA')

def compare_map(source,exported):
    a,b=inspect(source),inspect(exported)
    info=dict(source=source.name,returned=exported.name,sizes=[a.size,b.size],match=False)
    if a.size!=b.size:return info
    limits=ImageChops.difference(a,b).getextrema()
    info['peak_rgba']=[hi for lo,hi in limits]
    info['match']=not any(info['peak_rgba'])
    info['source_rgba_sha256']=hashlib.sha256(a.tobytes()).hexdigest()
    return info

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pair',action='append',type=Path,nargs=2,required=True,metavar=('ORIGINAL','EXPORTED'))
    p.add_argument('--report',type=Path)
    args=p.parse_args()
    records=[compare_map(*pair) for pair in args.pair]
    s=json.dumps(records,indent=2)
    if args.report:args.report.write_text(s+'\n')
    print(s)
    if not all(x['match'] for x in records):raise SystemExit(2)
