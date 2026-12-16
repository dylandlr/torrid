"""Validate matched Unreal camera passes. Copy native screenshots without editing them."""
import json,re,shutil,hashlib
from pathlib import Path
from PIL import Image,ImageStat,ImageChops
root=Path(__file__).resolve().parents[1]
directory=root/'Art/Commissions/Native'
photos=root/'Previews/Surfaces'
series={'Before':('SurfaceBefore','SurfaceBefore'),'After':('SurfaceAfter','SurfaceAfter'),'Windows':('AshStandaloneQA','AshPortable')}
def generate():
    guide=(root/'Docs/SurfaceReview.html').read_text(encoding='utf-8-sig')
    manifest=json.loads((directory/'Verified.json').read_text())
    rows=json.loads((directory/'Index.json').read_text())
    assert len(manifest)==len(rows)==12
    logs={}
    for name,(folder,log) in series.items():
        text=(root/'Saved/Logs'/(log+'.log')).read_text(errors='replace')
        assert 'TORRID STUDY PASS 11 camera poses' in text and 'TORRID ASH PASS five readings' in text
        logs[name]=re.findall(r'TORRID REVIEW (\w+) range ([0-9.]+) fov ([0-9.]+)',text)
        assert len(logs[name])==12 and logs[name]==logs['Before']
        assert 'TORRID NATIVE SM_Vey_Cicada 50000 triangles M_Vey_Cicada' in text
        for specimen in rows:
            assert ('TORRID NATIVE SM_Vey_'+specimen['code']+' ' in text)==(name!='Before')
        assert 'TORRID LENS 1' in text and 'TORRID LENS 0' in text
        (photos/name).mkdir(exist_ok=True,parents=True)
    for row in rows:
        code=row['code']
        assert code in manifest and row['source'] in guide
        assert manifest[code]['glb']==row['original']==hashlib.sha256((directory.parent/row['source']).read_bytes()).hexdigest()
        for f,h in manifest[code]['maps'].items():
            assert hashlib.sha256((directory/f).read_bytes()).hexdigest()==h
        with Image.open(photos/'Blender'/(code+'.png')) as source:
            assert source.size==(1600,900) and source.format=='PNG'
        captures=[]
        for name,(folder,log) in series.items():
            p=root/'Saved'/folder/'Proof'/(code+'.png')
            with Image.open(p) as img:
                assert img.size==(1600,900) and img.format=='PNG'
                captures.append(img.convert('RGB'))
        def delta(a,b):
            return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
        before=delta(captures[0],captures[1])
        packaged=delta(captures[1],captures[2])
        print(code,'mean absolute RGB difference, old to native %.3f, native to Windows %.3f'%(before,packaged))
        assert before>0.2 and packaged<8,(code,before,packaged)
    for row in rows:
        for name,(folder,log) in series.items():
            p=root/'Saved'/folder/'Proof'/(row['code']+'.png')
            shutil.copyfile(p,photos/name/p.name)
if __name__=='__main__':generate()
