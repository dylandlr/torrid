"""Run the actual PlayerDrape solver in a numerical harness on published GLB clips.

Run python -B Tools/test_player_drape.py from the project root on the SDK host.
This checks the live solver against its leg proxies. It does not load Unreal,
inspect the rendered skin or substitute for packaged game captures.
"""
import pathlib, json, os, subprocess, hashlib, tempfile, struct
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1]
os.chdir(root)
src=root/'Tools/player_drape_fixture.cpp'
engine=root/'Source/Torrid/PlayerDrape.inl'
vs=root/'.deps/AutoSDK/HostWin64/Win64/VS2026/14.50.35717'
sdk=root/'.deps/sdk/c'
env=dict(os.environ)
env['INCLUDE']=f'{vs}/include;{sdk}/Include/10.0.26100.0/ucrt;{sdk}/Include/10.0.26100.0/shared;{sdk}/Include/10.0.26100.0/um'
env['LIB']=f'{vs}/lib/x64;{sdk}/Lib/10.0.26100.0/ucrt/x64;{sdk}/Lib/10.0.26100.0/um/x64'
def export(tmp):
    for ed in ('Marl','Brine'):
        s=pathlib.Path(f'Previews/{ed}/Unhood.glb').read_bytes(); l=struct.unpack_from('<I',s,12)[0]
        d=json.loads(s[20:20+l]);b=s[28+l:]
        names=['root','pelvis','spine','flap_L','flap_R','thigh_L','thigh_R','shin_L','shin_R']
        def data(i):
            a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
            return np.frombuffer(b[v.get('byteOffset',0):][:v['byteLength']],'<f').reshape(a['count'],-1)
        with open(tmp/f'{ed}Drape.txt','w') as out:
            nodes=[next(n for n in d['nodes'] if n['name']==k) for k in names]
            for n in nodes:print(*n.get('translation',[0]*3),*n.get('rotation',[0,0,0,1]),file=out)
            for key in ['Stand','Walk','Sprint']:
                a=next(k for k in d['animations'] if k['name']=='A_Rigger_'+key)
                samples={}
                for c in a['channels']:
                    n=d['nodes'][c['target']['node']]['name']
                    if n in names:samples[n,c['target']['path']]=data(a['samplers'][c['sampler']]['output'])
                count=max(map(len,samples.values()))-1
                print(count,file=out)
                for i in range(count):
                    for n in names:print(*(v for p in ['translation','rotation'] for v in samples[n,p][min(i,len(samples[n,p])-1)]),file=out)
    
with tempfile.TemporaryDirectory(dir=root/'Saved') as tmp:
    temp=pathlib.Path(tmp)
    export(temp)
    exe=temp/'Drape.exe'
    subprocess.run([str(vs/'bin/Hostx64/x64/cl.exe'),'/nologo','/std:c++20','/EHsc','/UTF-8','/O2',
                    '/Fo'+str(temp/'Drape.obj'),'/Fe'+str(exe),str(src)],env=env,check=True)
    result=subprocess.run([str(exe)],cwd=temp,text=True,capture_output=True,check=True)
    rows=result.stdout.strip().splitlines()
    assert len(rows)==12
    print(result.stdout,end='')
    out=root/'Saved/ClothQA'
    out.mkdir(exist_ok=True)
    (out/'LiveDrape.json').write_text(json.dumps(dict(
        solver_sha256=hashlib.sha256(engine.read_bytes()).hexdigest(),
        harness='Native solver with minimal transforms, published GLB clips, tapered proxies',
        samples=rows),indent=2))

