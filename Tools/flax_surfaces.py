"""Inspect all normal texels and roughness channels in the source maps used by Flax."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
art=root/'Art/Player'
edition='Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina' if '--patina' in sys.argv else 'Glaze' if '--glaze' in sys.argv else 'Umber' if '--umber' in sys.argv else 'Flax'
dest=root/'Previews'/edition
def read(prefix,suffix):
    im=Image.open(art/(prefix+suffix+'.png'))
    assert im.size==(4096,4096) and im.mode=='RGB',(prefix,im.size,im.mode)
    return im
def analyze(prefix):
    running_max=0.
    with read(prefix,'Normal') as normal:
        for y in range(0,4096,128):
            xyz=np.asarray(normal.crop((0,y,4096,y+128)),dtype=np.float32)*(2./255)-1.
            assert xyz[:,:,2].min()>0,prefix
            err=np.abs(np.linalg.norm(xyz,axis=2)-1.).max()
            running_max=max(running_max,float(err))
    # 8-bit RGB rounds each normalized component to within 1/255.
    assert running_max<=np.sqrt(3)/255+1e-6,(prefix,running_max)
    with read(prefix,'Masks') as masks:
        g=masks.getchannel('G')
        hist=np.asarray(g.histogram())
        assert hist.sum()==4096**2
        q=np.searchsorted(np.cumsum(hist),hist.sum()*np.array([.01,.5,.99]))/255.
        assert q[0]<q[2] and 0<q[1]<1,(prefix,q)
        if prefix.endswith(('/Grain','/Weft')):
            assert masks.getchannel('B').getextrema()==(0,0)
    return dict(texels=4096**2,max_unit_length_error=round(running_max,7),roughness_p01_p50_p99=q.round(4).tolist())
def swatches():
    rows=[(skin+'/Weft','Broken twill',1970,1880),(skin+'/Grain','Worn leather',2200,1740),(('Ochre/Fold' if edition=='Ochre' else 'Kohl/Fold'),'Eyelid',2880,1776)]
    if edition in ('Patina','Sienna','Ochre'):
        rows.insert(2,('Patina/Alloy','Worked brass',1720,2240))
    board=Image.new('RGB',(1880,147+467*len(rows)),(18,18,17))
    draw=ImageDraw.Draw(board)
    def label(x,y,t,size=30):
        draw.text((x,y),t,font=ImageFont.truetype('georgia.ttf',size),fill=(231,218,199))
    label(24,15,edition+'    /    Surface study',42)
    for x,title in zip((24,488,952,1416),('Source color','Tangent normal','Roughness','Packed channels')):
        label(x,85,title)
    for i,(name,caption,cx,cy) in enumerate(rows):
        y=134+i*467
        label(24,y,caption,26)
        for col,s in enumerate(('Base','Normal','Masks','Masks')):
            with read(name,s) as f:
                a=f.crop((cx-220,cy-199,cx+220,cy+199))
                if col==2:a=a.getchannel('G').convert('RGB')
                board.paste(a,(24+col*464,y+45))
    board.save(dest/'Surfaces.png')
if __name__=='__main__':
    skin='Patina' if edition in ('Patina','Sienna','Ochre') else 'Loom'
    face=edition if edition in ('Sienna','Ochre') else skin
    samples={p:analyze(p) for p in (skin+'/Weft',skin+'/Grain',face+'/Brine/Skin',face+'/Marl/Skin',('Ochre/Fold' if edition=='Ochre' else 'Kohl/Fold'),'Loom/Strand')}
    if edition in ('Patina','Sienna','Ochre'):samples['Patina/Alloy']=analyze('Patina/Alloy')
    swatches()
    (dest/'Surfaces.json').write_text(json.dumps(samples,indent=2))
    print(len(samples),'normal and mask pairs passed',sum(t['texels'] for t in samples.values()))
