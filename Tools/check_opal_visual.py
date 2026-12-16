"""Validate the exact two fitted heads, all six matched cameras and their launch checks."""
import json,hashlib,re,sys
from PIL import Image
import studio
R=studio.R
S=studio.S
D=S/'Opal'
A=R/'Art/Player/Opal'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def run():
    if not __debug__:raise RuntimeError('Enable assertions')
    rec={}
    events=studio.snapshot()['events']
    mat=get(A/'PearlReceipt.json')
    assert mat['parameters']==get(A/'PearlInputs.json')==get(D/'PearlInputs.json')
    mats=D/'Preview/Content/Workshop/Player'
    assert mat['materials']['window']==digest(mats/'M_Glaze_Window.uasset')
    for ed in ('Marl','Brine'):
        source=A/'study.py'
        prior=get(S/'Final'/ed/'Sculpt.json')
        mesh=mats/ed/'SK_Rigger_Ochre.uasset'
        info=get(A/ed/'Sculpt.json');ue=get(A/ed/'PreviewImport.json')
        for name,v in mat['materials'][ed].items():
            assert digest(mats/ed/(name+'.uasset'))==v['after']
        assert digest(source)==info['study']['study_sha256']
        assert info['study']['original_sha256']==prior['sha256']
        assert info['study']['morph_error_cm']<.00003
        assert info['sha256']==ue['sha256']==digest(D/'Seal'/ed/'SK_Rigger_Ochre.fbx')
        assert all(info[k]==prior[k] for k in ('shapes','triangles','vertices','slots'))
        assert len(ue['shapes'])==38 and sorted(ue['shapes'])==sorted(prior['shapes'])
        assert ue['materials']==get(S/'Final'/ed/'PreviewImport.json')['materials']
        archive=A/ed
        packed=get(A/'Archive.json')[ed]
        assert packed['blend']==digest(archive/'Sculpt.blend')==digest(D/'Seal'/ed/'Sculpt.blend')
        assert digest(archive/'SK_Rigger_Ochre.fbx')==packed['fbx']==ue['sha256']
        assert packed['changed']==['LidL','LidR'] and packed['geometry']['packed']==10
        for k in packed['changed']:
            assert .37<info['study']['fit'][k]['center_overlap_mm']<.40
        if '--captures-only' not in sys.argv:
            inspector=(D/('Inspect'+ed+'.log')).read_text(encoding='utf-8',errors='replace')
            assert all(flag in inspector for flag in ['RIGGER fitted Ochre 64','RIGGER edition '+ed,'LogExit: Exiting.'])
            assert not re.search('Fatal error|Ensure condition failed|: Error:',inspector)
            assert 'GLAZE film 4' in inspector
        captured=digest(mesh)
        cameras={}
        for view in ('Portrait','Port','Starboard'):
            s=D/'Pearl/Matched'/ed/('Fit'+view)
            stats=get(s/'Study.json')
            assert stats['mesh']==captured and stats['frames']==558 and len(stats['images'])==14
            assert len(stats['registered'])==4
            assert all(len(maps)==19 for maps in stats['registered'].values())
            for frame,v in stats['images'].items():
                art=s/v['file']
                assert art.resolve().is_relative_to(s)
                assert digest(art)==v['sha256']
                with Image.open(art) as image:
                    assert image.size==(3840,2160);image.verify()
            data=(s/'Run.log').read_text(encoding='utf-8',errors='replace')
            assert not re.search('Fatal error|Ensure condition failed|: Error:',data)
            assert re.findall(r'BELL frame (\d+) view',data)==[str(i) for i in range(558)]
            assert 'BELL complete' in data and 'BELL shapes 38' in data
            if view=='Portrait':
                for f in ('1','12','60','75'):
                    with Image.open(s/stats['images'][f]['file']) as im:
                        counts=[sum(min(rgb)>190 for rgb in im.crop((x,870,x+213,992)).convert('RGB').get_flattened_data()) for x in (1630,1950)]
                    assert counts==stats['pixels']['glint'+f] and all(2<=q<150 for q in counts)
            for tag in ('Quiet','Blink','Jaw','Round','Signal'):
                title=f'{ed} / {view} / Pearl / {tag}'
                matches=[e for e in events if e['kind']=='Unreal' and e['title']==title]
                assert len(matches)==1,title
                e=matches[0]
                frame=(studio.D/e['file']).resolve()
                ref=(studio.D/e['before']).resolve()
                assert frame.parent==s/'Saved/Screenshots' and frame.stat().st_size==e['bytes']
                assert ref==S/'Final/Matched'/ed/('Fit'+view)/'Saved/Screenshots'/frame.name
                assert ref.is_file()
            cameras[view]=dict(stills=len(stats['images']),frames=stats['frames'],report=digest(s/'Study.json'))
        rec[ed]=dict(views=cameras,mesh=captured,blend=digest(A/ed/'Sculpt.blend'),fbx=ue['sha256'],points=info['vertices'],morphs=len(ue['shapes']),materials=ue['materials'],study=info['study'])
    print('PASS six cameras, 3348 frames, 84 4K images, 30 matched comparisons and both packed archives')
    if '--captures-only' in sys.argv:return
    rec['limitations']=['Missing eye reflections in the first Marl capture after import. Verified the repeat capture.','Visible lash grain during closure.']
    rec['rejected_first_launch']=digest(D/'Pearl/Matched/Marl/FirstCompilePortrait/Saved/Screenshots/Bell0001.png')
    studio.write(studio.D/'OpalVisualProof.json',json.dumps(rec,indent=2))
    print('Both launch checks passed.')
if __name__=='__main__':run()
