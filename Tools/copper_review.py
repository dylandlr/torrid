"""Check the four city castings against Unreal receipts, Blender exports and live stations."""
from pathlib import Path
import hashlib, json, re, struct, sys, zipfile
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'Art/Copper'
B=A/'Native'
P=ROOT/'Previews/Copper'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check_castings():
    verified=json.loads((B/'Verified.json').read_text())
    items=json.loads((B/'Index.json').read_text())
    assert len(verified)==len(items)==4
    for row in items:
        name=row['code']
        assert verified[name]['glb']==row['original']==digest(A/(name+'.glb'))
        assert len(row['probes'])==80
        assert digest(B/f'SM_Cu_{name}.fbx')==row['files'][f'SM_Cu_{name}.fbx']
        b=(A/'Studio'/(name+'.glb')).read_bytes()
        n=struct.unpack_from('<I',b,12)[0]
        gl=json.loads(b[20:20+n])
        assert len(gl['images'])==3
        primitive=gl['meshes'][0]['primitives'][0]
        assert 'TANGENT' in primitive['attributes'] and 'TEXCOORD_0' in primitive['attributes']
        # Studio retains every triangle, FBX discards three degenerate faces on the spout.
        assert gl['accessors'][primitive['indices']]['count']==3*row['input']
        assert row['input']-row['triangles']==(3 if name=='Font' else 0)
        mat=gl['materials'][0]
        for prop,suffix in [('normalTexture','Normal'),('baseColorTexture','Base'),('metallicRoughnessTexture','MR')]:
            link=(mat if prop=='normalTexture' else mat['pbrMetallicRoughness'])[prop]['index']
            img=gl['images'][gl['textures'][link]['source']]
            key=f'T_Cu_{name}_{suffix}.png'
            v=gl['bufferViews'][img['bufferView']]
            off=28+n+v['byteOffset']
            assert b[off:off+v['byteLength']]==(B/key).read_bytes()
            assert digest(B/key)==verified[name]['maps'][key]==row['files'][key]
            with Image.open(B/key) as image:assert image.size==(4096,4096)
        print(name,row['triangles'],'triangles, 80 probes, three matching 4K maps')
    return items
def live():
    text=(ROOT/'Saved/Logs/HallGame.log').read_text(errors='replace')
    parts=re.split(r'VEY HALL \d+ .*?triangles=\d+',text)
    assert len(parts)==17
    counts=[]
    for i,part in enumerate(parts[:16]):
        f=part.count('VEY Copper mounted Font ')
        g=part.count('VEY Copper mounted Ornament ')
        counts.append([i,f,g])
    print('Mounted pairs per landing',counts)
    assert all(f==g==int(i<15) for i,f,g in counts[1:]),counts
    assert counts[0][1]==counts[0][2]>=1
    assert 'VEY Copper mounted Registry' in text
    assert 'VEY Copper passed 6 views' in (ROOT/'Saved/Logs/CopperReview.log').read_text(errors='replace')
    for label in ['Font','Registry']:
        assert 'VEY Copper access '+label in (ROOT/'Saved/Logs/CopperReview.log').read_text(errors='replace')
    coach=(ROOT/'Saved/Logs/CoachCheck.log').read_text(errors='replace')
    assert 'VEY coach pass 177 poses' in coach
    assert max(int(a)+int(b) for a,b in re.findall(r'VEY coach built model=\d+ frame=(\d+) cabin=(\d+)',coach))<=85000
    print('All 15 urban stops, clear salt shelf, shop counters, coach')
def deliver(rows):
    files=[ROOT/'Docs/Copper.html',ROOT/'Docs/Copper.md',P/'Copper.mp4',P/'Frontage.png',P/'Shop.png']
    for row in rows:
        code=row['code']
        files.extend([A/(code+'.png'),P/(code+'.png')])
        files.extend(A/'Studio'/(code+'.'+ext) for ext in ['png','glb','blend'])
    dest=ROOT/'Builds/Torrid-Copper.zip'
    with zipfile.ZipFile(dest,'w') as z:
        for src in files:
            key=src.relative_to(ROOT).as_posix()
            if src.name=='Copper.html':
                html=src.read_text(encoding='utf-8-sig')
                html=html.replace('href="GreaterVey.html"','href="Copper.html"').replace('href="AshStairs.html"','href="Copper.md"')
                html=html.replace('<a href="Automata.html">Automata</a>','<a href="../Previews/Copper/Shop.png">Counter</a><a href="../Previews/Copper/Frontage.png">Street</a>')
                z.writestr(key,html)
            else:z.write(src,key)
    with zipfile.ZipFile(dest) as z:assert z.testzip() is None
    dest.with_suffix('.sha256').write_text(digest(dest)+'  '+dest.name+'\n')
    print('Verified studio archive',dest)
if __name__=='__main__':
    rows=check_castings()
    if '--assets' not in sys.argv:live()
    if '--pack' in sys.argv:deliver(rows)
