"""Read back uncompressed character buffers, curve tracks and finger bindings."""
from pathlib import Path
import struct, json, wave, math, zlib
import numpy as np

root=Path(__file__).resolve().parents[1]/'Content'
def check():
    for name in ['Iona','Sef','Mara','Keeper']:
        path=root/'Models'/(name+'.tide')
        b=path.read_bytes()
        signature,n,size,h=struct.unpack_from('<4siif',b)
        assert signature==b'FIG1' and len(b)==16+32*n+size*4
        p=np.frombuffer(b,'<f4',offset=16,count=8*n).reshape(n,8)
        tri=np.frombuffer(b,'<i4',offset=16+32*n).reshape(-1,3)
        assert np.isfinite(p).all() and tri.min()>=0 and tri.max()<n
        fit=np.fromfile(path.with_suffix('.face'),'<f4').reshape(n,3)
        assert np.isfinite(fit).all()
        b=path.with_suffix('.rig').read_bytes()
        magic,m,first,k=struct.unpack_from('<4siii',b)
        assert (magic,m,k)==(b'RIG1',n,32) and 0<=first<n
        arr=np.frombuffer(b,'<f4',offset=16).reshape(-1,3)
        assert np.isfinite(arr).all() and len(arr)==k+n-first
        pivot=arr[:k].reshape(2,16,3)
        digit,arc,weight=arr[k:].T
        assert np.isin(digit,[-2,-1,0,1,2,3,4]).all()
        assert np.all((weight>=0)&(weight<=1))
        if name!='Keeper':
            assert first>0 and np.all(fit[first:,2]==0)
            assert np.all((tri<first).all(1)|(tri>=first).all(1))
            gt=tri[(tri>=first).all(1)]-first
            assert not np.ptp(digit[gt],axis=1).any()
            assert np.ptp(p[first:,6:8][gt],axis=1).max()<.007
        links=0
        for j,side in enumerate([-1,1]):
            for d in range(5):
                chain=pivot[j,1+3*d:4+3*d]
                assert (chain[:,1]*side>0).all()
                assert (np.linalg.norm(np.diff(chain,axis=0),axis=1)>.45).all()
                ix=(p[first:,1]*side>0)&(digit==d)&(weight>0)
                assert ix.any(),(name,side,d)
                for link in range(3):
                    active=ix&(arc>=link)&(arc<=link+1)
                    links+=int(active.any())
                    if name!='Keeper':assert active.sum()>=30
        assert links==30,name
        print('PASS',name,n,'vertices,',links,'of 30 joint intervals have directly assigned vertices')
    tracks=json.loads((root/'Story/articulation.json').read_text())
    assert (tracks['fps'],tracks['stride'])==(50,4)
    wavs={p.stem[3:]:p for p in (root/'AudioSource').glob('VO_*.wav')}
    voices=json.loads((root/'Story/neighbors.json').read_text(encoding='utf-8-sig'))['nodes']
    assert {k for k in wavs if k.startswith('neighbor')}==set(voices) and len(voices)==100
    assert set(wavs)==set(tracks['lines']) and len(wavs)==210
    samples=0
    for key,path in wavs.items():
        v=np.array(tracks['lines'][key]).reshape(-1,4)
        with wave.open(str(path)) as w:assert len(v)==math.ceil(50*w.getnframes()/w.getframerate())+1,key
        assert np.isfinite(v).all() and np.all(v>=[0,-1,0,0]) and np.all(v<=1)
        samples+=len(v)
    print('PASS',len(wavs),'spoken tracks,',samples,'50 Hz samples')
    with (root/'Models/Citizens.tide').open('rb') as f:
        sig,n=struct.unpack('<4si',f.read(8))
        assert sig==b'VEY1' and 0<n<=1200
        parts=set()
        sections=set()
        ids=range(22)
        controls=['T','H','E','M','Teeth','U','J','Job']
        controls+=[side+part for side in 'LR' for part in ('Toe','A','B','D','F','L','U','W')]
        for j in range(n):
            name,style,x,y,z,raw,packed=struct.unpack('<16si3fii',f.read(40))
            name=name.rstrip(b'\0').decode()
            assert np.isfinite([x,y,z]).all() and 0<=style<9 and raw>0 and raw%216==0
            assert (name,style) not in sections,(name,style)
            sections.add((name,style))
            parts.add(name)
            assert raw==len(zlib.decompress(f.read(packed)))
        assert not f.read(1) and len(parts)==len(ids)*len(controls)
        for i in ids:
            for part in controls:
                assert f'Pil{i}{part}' in parts,(i,part)
        print('PASS all 22 street residents with 24 controls each including heads, mouths, eyes, teeth, toes and work items')
if __name__=='__main__':check()
