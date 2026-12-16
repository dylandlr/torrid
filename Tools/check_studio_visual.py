"""Validate the exact two fitted heads, all six matched cameras and their launch checks."""
from pathlib import Path
import json,hashlib,re
from PIL import Image
import studio
R=studio.R
S=studio.S
D=S/'Final'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def run():
    if not __debug__:raise RuntimeError('Enable assertions')
    rec={}
    for ed,source in [('Marl',S/'Braid/copper.py'),('Brine',S/'Brine/study.py')]:
        prior=get(R/'Previews/Ochre/Fitting'/ed/'Sculpt.json')
        mesh=D/'Preview/Content/Workshop/Player'/ed/'SK_Rigger_Ochre.uasset'
        info=get(D/ed/'Sculpt.json');ue=get(D/ed/'PreviewImport.json')
        assert digest(source)==info['study']['study_sha256']
        assert info['study']['original_sha256']==prior['sha256']
        assert info['study']['morph_error_cm']<.00003
        assert info['sha256']==ue['sha256']==digest(D/ed/'SK_Rigger_Ochre.fbx')
        assert all(info[k]==prior[k] for k in ('shapes','triangles','vertices','slots'))
        assert len(ue['shapes'])==38 and sorted(ue['shapes'])==sorted(prior['shapes'])
        assert ue['materials']==get(R/'Previews/Ochre/Fitting'/ed/'PreviewImport.json')['materials']
        archive=R/'Art/Player/Studio'/ed
        packed=get(archive/'Archive.json')
        assert packed['blend']==digest(archive/'Sculpt.blend')==digest(D/ed/'Sculpt.blend')
        assert digest(archive/'SK_Rigger_Ochre.fbx')==ue['sha256']
        assert len(packed['texture_sha256'])==10 and all(digest(R/name)==value for name,value in packed['texture_sha256'].items())
        assert all(row[1] for row in get(D/ed/'Textures.json'))
        captured=digest(mesh)
        inspector=(D/('Inspect'+ed+'.log')).read_text(encoding='utf-8',errors='replace')
        assert all(flag in inspector for flag in ['RIGGER fitted Ochre 64','RIGGER edition '+ed,'LogExit: Exiting.'])
        assert not re.search('Fatal error|Ensure condition failed|: Error:',inspector)
        cameras={}
        for view in ('Portrait','Port','Starboard'):
            s=D/'Matched'/ed/('Fit'+view)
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
            cameras[view]=dict(stills=len(stats['images']),frames=stats['frames'],report=digest(s/'Study.json'))
        rec[ed]=dict(views=cameras,mesh=captured,blend=digest(D/ed/'Sculpt.blend'),fbx=ue['sha256'],points=info['vertices'],morphs=len(ue['shapes']),materials=ue['materials'],study=info['study'])
    proof=get(S/'Braid/copper-proof.json')
    assert proof['stats']['mode']=='14_Copper' and max(proof['posed_unmodified_errors_cm'])<.0001
    assert 'reversals 0 over 106 motions' in (S/'Brine/Complete.log').read_text()
    studio.write(studio.D/'VisualProof.json',json.dumps(rec,indent=2))
    print('Verified both launches, six cameras, 3348 frames, 84 original 4K captures, FBX and Unreal hashes.')
if __name__=='__main__':run()
