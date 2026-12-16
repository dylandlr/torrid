"""Verify deployed mesh and texture data against source receipts and in-game texture residency."""
from pathlib import Path
from PIL import Image
import hashlib,json,sys,re
R=Path(__file__).resolve().parents[1]
A=R/'Art/Player/Loom'
K=R/'Art/Player/Kohl'
P=R/'Previews/Kohl'
B=R/'Builds/Kohl/Windows'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def checked_maps():
    records=read(A/'Textures.json')
    assert len(records)==15
    records.update(read(K/'Textures.json'))
    assert len(records)==18
    for key,m in records.items():
        dest,name=key.split('/')[-2:]
        src=(K if name.startswith('Fold') else A)/('' if dest=='Shared' else dest)/(name+'.png')
        assert m['sha256']==sha(src)
        with Image.open(src) as im:
            assert im.size==(4096,4096)
            im.verify()
        assert m['srgb']==name.endswith('Base')
        assert ('TC_BC7' if m['srgb'] else 'TC_NORMALMAP' if name.endswith('Normal') else 'TC_MASKS') in m['mode']
    return records
def check():
    report={'maps':checked_maps(),'characters':{}}
    for ed in ('Brine','Marl'):
        art=A/ed
        imports={key:v for key,v in read(art/'Import.json').items() if key in ('Fiber','LoomCoat')}
        face='Kohl'
        imports.update(read(K/ed/'Import.json'))
        for key,f in [(face,'SK_Rigger_Kohl'),('Fiber','SK_Fiber'),('LoomCoat','SK_Rigger_LoomCoat')]:
            assert sha((K/ed if key==face else art)/(f+'.fbx'))==imports[key]['sha256']
        head=read(K/ed/'Sculpt.json')
        assert set(head['slots'])==set(imports[face]['slots']) and set(head['shapes'])==set(imports[face]['shapes'])
        assert read(P/'Checks'/('Kohl'+ed+'.json'))['sha256']==sha(K/ed/'Sculpt.blend')
        assert max(read(K/ed/'Bind.json').values())<.0005
        assert head['lash']['upper']+head['lash']['lower']==(381 if ed=='Brine' else 374)
        assert len(imports[face]['shapes'])==38
        report['characters'][ed]={'meshes':imports,'views':{}}
        print(ed,'verified geometry, morphs and maps')
    if '--source' in sys.argv:return
    report['binary']=sha(B/'Torrid/Binaries/Win64/Torrid.exe')
    if '--archived' in sys.argv:
        report['archived']=True
        binary=B/'Torrid/Binaries/Win64/Torrid.exe'
        assert binary.stat().st_size>1000000
        assert binary.stat().st_mtime<(P/'Brine'/'PortraitQuiet.png').stat().st_mtime
    else:assert report['binary']==sha(R/'Binaries/Win64/Torrid.exe')
    manifest=(B/'Manifest_UFSFiles_Win64.txt').read_text(encoding='utf-8-sig')
    for path in report['maps']:
        assert path.replace('/Game/','Content/')+'.uasset' in manifest,path
    for ed,actor in report['characters'].items():
        assert (B/('Play '+ed+'.cmd')).is_file()
        for key in actor['meshes']:
            assert '/Player/'+ed+'/SK_Rigger_'+key+'.uasset' in manifest
        for view in ['Portrait','Collar','Loupe','Film']:
            results=read(P/ed/(view+'.json'))
            assert results['frames']==558 and results['action_weight']>.99
            maps=read(P/ed/(view+'Textures.json'))
            for fr in ('1','60','265'):
                assert len(maps[fr])==15
                assert set(maps[fr])=={k.split('/')[-1] for k in report['maps'] if '/Shared/' in k or '/'+ed+'/' in k}
                for name,m in maps[fr].items():
                    assert m['w']==m['h']==4096 and m['levels']==m['resident']==13
                    assert m['pixel_format']==(56 if name.endswith('Base') else 23 if name.endswith('Normal') else 5),(name,m)
                    assert m['srgb']==int(name.endswith('Base'))
            shot=P/ed/(view+'Quiet.png')
            with Image.open(shot) as im:assert im.size==((1920,1080) if view=='Film' else (3840,2160))
            actor['views'][view]=dict(resident_at_frame_60=maps['60'],screenshot=sha(shot),performance=results)
            assert shot.stat().st_mtime>(B/'Torrid/Binaries/Win64/Torrid.exe').stat().st_mtime
            print(ed,view,'verified full mip chain, physical texture formats')
        import subprocess,numpy as np
        from movies import executable
        video=P/ed/'Kohl.mp4'
        actor['film_sha256']=sha(video)
        audio=subprocess.check_output([str(executable()),'-v','error','-xerror','-i',str(video),'-vn','-ac','1','-ar','24000','-f','s16le','-'],creationflags=subprocess.CREATE_NO_WINDOW)
        wave=np.frombuffer(audio,dtype='<i2').astype('f')
        levels=[]
        for num,label in zip([7,127,256],['Bell','Below','Signal']):
            perf=read(A.parent/ed/(label+'Performance.json'))
            assert perf['provider']=='Fish Audio'
            assert perf['waveform_sha256']==sha(R/'Content/AudioSource'/('VO_'+label+'_'+ed+'.wav'))
            levels.append(round(float(wave[num*1000:(num+48)*1000].std())))
        assert min(levels)>500
        actor['film_voice_rms']=levels
        assert max(read(A/ed/'Bind.json').values())<.0005
        assert (P/ed/'Studio.blend').stat().st_size>10**7
        print(ed,'Fish recordings checked',levels)
    (P/'Audit.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':check()
