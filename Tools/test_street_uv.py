"""Read-only audit. Run before city.py with --before, then again with --after.

The first mode applies the exporter in memory to a previous Streets.tide.
The second checks the actual regenerated mesh independently of Blender.
"""
from pathlib import Path
import argparse
import struct
import sys
import zlib

CONTENT=Path(__file__).resolve().parents[1]/'Content'
# Before mode imports the Blender exporter. Use its pinned NumPy ABI.
sys.path.insert(0,str(CONTENT.parent/'.deps'))
import numpy as np


def collapsed(uv):
    # Emulate UE's half-precision static mesh vertex buffer, then interpolate
    # its quantized coordinates in float32 on the GPU.
    q=uv.astype('<f2').astype('<f4')
    a,b=(q[:,i]-q[:,0] for i in (1,2))
    return int(np.count_nonzero(a[:,0]*b[:,1]==a[:,1]*b[:,0]))


def simulate(src,group,style):
    from court import _street_finish
    dst=src.copy()
    _street_finish(dst,group,style)
    # Position, normals, tangents, metal, emission and alpha must be exact.
    for cols in (slice(0,9),slice(12,14),slice(17,18)):
        assert np.array_equal(src[:,:,cols],dst[:,:,cols]),group
    delta=src[:,:,9:11]-dst[:,:,9:11]
    assert np.max(np.abs(delta-np.rint(delta[:,:1])))<.00005,group
    delta=src[:,:,11]-dst[:,:,11]
    assert delta.min()>=0 and delta.max()<=.08001,group
    base=src[:,:,14:17]
    rgb=dst[:,:,14:17]
    assert (rgb<=base).all() and (rgb>=.82999*base).all(),group
    changed=(delta!=0)|(base!=rgb).any(axis=2)
    if changed.any():
        assert group.startswith(('WdsPaving','WdsKerbs','WdsIsle','WdsCanals')) and style in (0,6,7)
        assert (np.abs(src[:,:,2][changed])<=43).all() and (src[:,:,13][changed]==0).all()
    return dst


def check(before):
    if before:
        # The common diagonal of a split paving slab crosses several tiles.
        # Both copies must sample the same UVs and dampness at either end.
        slab=np.zeros((4,18),'<f4')
        slab[:,:2]=[(0,0),(0,221),(168,221),(168,0)]
        slab[:,9:11]=slab[:,:2]*.01+[180.7,-95.1]
        slab[:,11]=.6
        slab[:,14:]=.5
        pair=simulate(slab[[[0,1,2],[0,2,3]]],'WdsPaving',7)
        assert np.array_equal(pair[0,[0,2]],pair[1,[0,1]])
    maps=list((CONTENT/'Court').glob('*_2k.uasset'))
    assert len(maps)>=24
    for path in maps:
        data=path.read_bytes()
        assert b'TA_Wrap' in data and b'TA_Clamp' not in data and b'TA_Mirror' not in data,path

    triangles=old=bad=wet=rooms=0
    with (CONTENT/'Models'/'Streets.tide').open('rb') as f:
        magic,count=struct.unpack('<4si',f.read(8))
        assert magic==b'VEY1' and 0<count<=1200
        for _ in range(count):
            tag,style,x,y,z,size,packed=struct.unpack('<16si3fii',f.read(40))
            group=tag.rstrip(b'\0').decode('ascii')
            src=np.frombuffer(zlib.decompress(f.read(packed)),'<f4').reshape(-1,3,18)
            assert src.nbytes==size and 0<=style<=8
            if before:
                old+=collapsed(src[:,:,9:11])
                mesh=simulate(src,group,style)
            else:
                mesh=src
            assert np.isfinite(mesh).all()
            uv=mesh[:,:,9:11]
            assert np.max(np.abs(uv.min(1)+uv.max(1)))<=1.0001,group
            n=collapsed(uv)
            bad+=n
            triangles+=len(mesh)
            if group.startswith('WdsParlour'):
                rooms+=n
            # Authored paints have a single roughness per face. A smooth
            # dampness field introduces a bounded gradient on paving only.
            if group.startswith(('WdsPaving','WdsKerbs','WdsIsle','WdsCanals')) and style in (0,6,7):
                spread=np.ptp(mesh[:,:,11],axis=1)
                assert spread.max()<=.08001
                wet+=np.count_nonzero(spread>.0001)
        assert not f.read(1)
    assert wet>1000 and bad<triangles*.0001,(wet,bad,triangles)
    if before:
        assert old>bad*100
        print(f'Half UV collapses before {old:,}, simulated after {bad:,}.')
    print(f'PASS {triangles:,} faces, {bad:,} half UV collapses ({rooms:,} indoors on islands), '
          f'{wet:,} damp gradients, {len(maps)} wrap maps.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    mode=cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--before',action='store_true')
    mode.add_argument('--after',action='store_true')
    check(cli.parse_args().before)
