"""Verify deployed mesh and texture data against source receipts and in-game texture residency."""
from pathlib import Path
from PIL import Image
import hashlib,json,sys,re
R=Path(__file__).resolve().parents[1]
A=R/'Art/Player/Loom'
ochre='--ochre' in sys.argv
sienna=ochre or '--sienna' in sys.argv
fabric=A.parent/'Patina'
edition='Ochre' if ochre else 'Sienna' if sienna else 'Patina' if '--patina' in sys.argv else 'Umber' if '--umber' in sys.argv or '--glaze' in sys.argv else 'Flax' if '--flax' in sys.argv else 'Silk' if '--silk' in sys.argv else 'Enamel' if '--enamel' in sys.argv else 'Sable'
K=R/'Art/Player'/edition
V=R/'Art/Player/Sable'
release='Glaze' if '--glaze' in sys.argv else edition
studio=R/'Previews'/edition
P=R/'Previews'/release
B=R/'Builds'/release/'Windows'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def checked_maps():
    records=read(A/'Textures.json')
    assert len(records)==15
    records.update(read(A.parent/'Kohl'/'Textures.json'))
    records.update(read(V/'Textures.json'))
    if edition in ('Patina','Sienna','Ochre'):
        records={k:v for k,v in records.items() if not any(t in k for t in ('/Skin','/Weft','/Grain'))}
        revised=read(K/'Textures.json')
        if sienna:del records['/Game/Workshop/Player/Loom/Shared/StromaBase']
        if ochre:
            records={k:v for k,v in records.items() if '/Fold' not in k}
            prior=read(A.parent/'Sienna'/'Textures.json')
            records.update({k:v for k,v in prior.items() if k.endswith('/StromaBase')})
        assert len(revised)==(9 if ochre else 7 if sienna else 6)
        records.update(revised)
        tailored=read(fabric/'Tailoring.json')
        assert len(tailored)==9
        records.update(tailored)
    assert len(records)==(22 if edition in ('Patina','Sienna','Ochre') else 19)
    for key,m in records.items():
        dest,name=key.split('/')[-2:]
        src=(A.parent/'Sienna' if '/Sienna/' in key else K if '/'+edition+'/' in key else fabric if '/Patina/' in key else V if name=='VeilBase' else A.parent/'Kohl' if name.startswith('Fold') else A)/('' if dest=='Shared' else dest)/(name+'.png')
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
        face=edition
        imports.update(read(K/ed/'Import.json'))
        if ochre:imports['SiennaCoat']=read(A.parent/'Sienna'/ed/'Import.json')['SiennaCoat']
        for key,f in [(face,'SK_Rigger_'+edition),('Fiber','SK_Fiber'),('LoomCoat','SK_Rigger_LoomCoat')]:
            assert sha((K/ed if key==face else art)/(f+'.fbx'))==imports[key]['sha256']
        if edition in ('Patina','Sienna','Ochre'):
            del imports['LoomCoat']
            tailoring=read(fabric/ed/'Tailoring.json')
            if sienna:
                del tailoring['PatinaCoat']
                tailoring['SiennaCoat']=imports['SiennaCoat']
            assert set(tailoring)=={'SiennaCoat' if sienna else 'PatinaCoat','PatinaThread'}
            assert set(read(K/ed/'Bind.json'))=={'SK_Rigger_'+t for t in (edition,*tailoring)}
            for item,receipt in tailoring.items():
                assert sha((fabric if item=='PatinaThread' else A.parent/'Sienna' if sienna else K)/ed/('SK_Rigger_'+item+'.fbx'))==receipt['sha256']
            imports.update(tailoring)
        head=read(K/ed/'Sculpt.json')
        if edition in ('Enamel','Silk','Flax','Umber','Patina','Sienna','Ochre'):assert 'Enamel' in head['slots'] and 'oral' in head
        if edition in ('Silk','Flax','Umber','Patina','Sienna','Ochre'):
            silk=head['silk']
            assert set(['Silk','Brow','Chased']).issubset(head['slots'])
            assert ('Faience' in head['slots'])==(ed=='Marl')
            assert silk['silk_repairs']['holes']==(22 if ed=='Brine' else 16)
            hair=silk['silk_hair']
            assert sum(hair[k] for k in ('fringe','forelock','temple','crown','back'))==(6491 if ed=='Brine' else 6539)
            assert silk['silk_brows']['fibres']==(1325 if ed=='Brine' else 2145)
            assert silk['projection']['ocular_vertices_fixed']>10000
            assert silk['ornaments']['triangles']>2000
            if edition in ('Flax','Umber','Patina','Sienna','Ochre'):
                fix=head['flax']
                assert fix['brows']['peak_after']<fix['brows']['peak_before']
                if ed=='Brine':
                    b=fix['beard']
                    assert b['secondary']==2160 and b['grey_width_mm'][1]<b['grey_width_mm'][0]
                else:
                    assert fix['pendant']['seated']>0 and fix['pendant']['triangles']>0
            for angle in ['AngleRest','AngleReply']:
                with Image.open(studio/ed/(angle+'.png')) as im:im.verify()
        assert set(head['slots'])==set(imports[face]['slots']) and set(head['shapes'])==set(imports[face]['shapes'])
        assert read(P.parent/'Kohl'/'Checks'/(edition+ed+'.json'))['sha256']==sha(K/ed/'Sculpt.blend')
        assert max(read(K/ed/'Bind.json').values())<.0005
        assert head['lash']['upper']+head['lash']['lower']==(381 if ed=='Brine' else 374)
        if ed=='Brine':
            b=head['beard']
            assert b['backing'] and sum(b[n] for n in ('chin','moustache','soul','sides'))==6403 and b['silver']==1018
        assert len(imports[face]['shapes'])==38
        report['characters'][ed]={'meshes':imports,'views':{}}
        if edition in ('Silk','Flax','Umber','Patina','Sienna','Ochre'):
            report['characters'][ed]['silk']=head['silk']
            if edition in ('Flax','Umber','Patina','Sienna','Ochre'):report['characters'][ed]['flax']=head['flax']
            if edition in ('Umber','Patina','Sienna','Ochre'):
                detail=head['umber']
                assert detail['lids']['lashes']==head['lash']['upper']+head['lash']['lower']
                assert detail['lids']['rings']==2 and detail['lips']['vertices']>100
                report['characters'][ed]['umber']=detail
            if edition in ('Patina','Sienna','Ochre'):
                assert imports[face]['materials']['Head']=='M_'+edition+'_Head'
                assert set(head['patina'])=={'hair','form','seal'}
                report['characters'][ed]['patina']=head['patina']
                thread=read(fabric/ed/'Thread.json')
                coat=read((A.parent/'Sienna' if sienna else K)/ed/'Coat.json')
                assert thread['coat_sha256']==coat['loom_sha256']==sha(art/'SK_Rigger_LoomCoat.fbx')
                assert thread['sha256']==imports['PatinaThread']['sha256']
                assert coat['sha256']==imports['SiennaCoat' if sienna else 'PatinaCoat']['sha256']
                assert thread['validated_uv_triangles']==thread['triangles']
                assert len(thread['max_root_distance_cm'])>=5 and max(thread['max_root_distance_cm'].values())<.035
                if sienna:
                    if ochre:
                        assert set(head['ochre'])=={'lids','hair','form'}
                        assert imports[face]['materials']['Fold']=='M_Ochre_Fold'
                        report['characters'][ed]['ochre']=head['ochre']
                    assert set(head['sienna'])=={'brow','groom','form'}
                    report['characters'][ed]['sienna']=head['sienna']
                    if ed=='Marl':assert coat['metal']['link_contact_check']=='clear'
                assert coat['metal']['triangles']==coat['triangles'] and coat['metal']['new_triangles']>0
                report['characters'][ed]['tailoring']={'coat':coat,'thread':thread}
                atlas=read(K/ed/'Skin.json')
                assert atlas['reference']==sha(A.parent/ed/'Head.png')
                assert all(sha(K/ed/name)==value for name,value in atlas['sha256'].items())
            report['characters'][ed]['triangle_count']=head['triangles']
        print(ed,'verified geometry, morphs and maps')
    if '--source' in sys.argv:return
    report['binary']=sha(B/'Torrid/Binaries/Win64/Torrid.exe')
    pins={'Ochre':'5f15d0ff58ca8f4566389d1ba2d8c27bf91becbebb3741e61b2ee673a9aa24d4',
          'Sienna':'1ebbe835c3cf634ea4343607ccb6bde6fd820e51c4e2e24d4f25e4859cf5f259',
          'Patina':'66c283537f980376d89a9b5257987b42f3fb4268867756622995cffd4354c53c',
          'Glaze':'8486f0c9d8d83b065038ec3d5d372d6a537821093435e2b2ca2f1bf7370e588c',
          'Flax':'4b17657ddfdd1d90e5f6c597b33d588d25a3e8fd98d329ebfec390ab81087ea8',
          'Umber':'5f8f985b24bfea721e3f55ddba91d85bcaffe12ee514307a160342ef61d1563f'}
    archived={'Silk':'49fc0ba6a867db4347e4ee5cd52a3ba5fc1b864a20412780e2106e0695a5da92',
              'Sable':'e351d5bda3c3e362fb65c8ed6d53418a912377ac8a7990a2e8421e5599b98ae3'}
    if '--archived' in sys.argv:pins.update(archived)
    expected=pins[release] if release in pins else sha(R/'Binaries/Win64/Torrid.exe')
    assert report['binary']==expected
    manifest=(B/'Manifest_UFSFiles_Win64.txt').read_text(encoding='utf-8-sig')
    if edition in ('Flax','Umber','Patina','Sienna','Ochre'):
        assert '/Brine/M_Flax_Whisker.uasset' in manifest
        assert report['characters']['Brine']['meshes'][edition]['materials']['Whisker']=='M_Flax_Whisker'
        assert 'Whisker' not in report['characters']['Marl']['meshes'][edition]['materials']
        report['package']={file.name:sha(file) for file in (B/'Torrid/Content/Paks').glob('Torrid-Windows.*')}
    for path in report['maps']:
        assert path.replace('/Game/','Content/')+'.uasset' in manifest,path
    for ed,actor in report['characters'].items():
        assert (B/('Play '+ed+'.cmd')).is_file()
        if sienna:
            for variant in ('',' 4K'):
                path='Play '+ed+variant+'.cmd'
                assert sha(B/path)==sha(R/'Tools'/('Play '+edition+' '+ed+variant+'.cmd'))
                args=(B/path).read_text(encoding='utf-8-sig')
                assert '-RiggerEdition='+ed in args and '-'+edition in args
                assert ('-ResX=3840 -ResY=2160' if variant else '-ResX=1920 -ResY=1080') in args
        if edition in ('Umber','Patina','Sienna','Ochre'):
            for piece in ('Iris','Cornea','Sclera'):
                slot=actor['meshes'][edition]['materials'][piece]
                assert slot==('M_Sienna_' if sienna and piece=='Iris' else 'M_Umber_')+piece and f'/Player/{ed}/{slot}.uasset' in manifest
        for key in actor['meshes']:
            assert '/Player/'+ed+'/SK_Rigger_'+key+'.uasset' in manifest
        for view in ['Portrait','Collar','Loupe','Film']+(['ControlPortrait'] if edition=='Enamel' else ['Port','Starboard'] if edition in ('Silk','Flax','Umber','Patina','Sienna','Ochre') else []):
            results=read(P/ed/(view+'.json'))
            if sienna:assert results['dimensions']==[3840,2160]
            assert results['frames']==558 and results['action_weight']>.99
            if edition=='Enamel':
                match='Portrait' if view=='ControlPortrait' else view
                for prior in ['Loom','Kohl','Sable']:
                    earlier=read(P.parent/prior/ed/(match+'.json'))
                    assert all(earlier['stills'][k]==results['stills'][k] for k in ['Quiet','Blink','Jaw','Signal'])
                if view=='ControlPortrait':
                    assert sha(P/ed/'ControlPortraitQuiet.png')!=sha(P/ed/'PortraitQuiet.png')
                assert 'SK_Rigger_Enamel' in (R/'Saved/Logs'/('Enamel'+ed+view+'.log')).read_text(errors='ignore')
            if edition in ('Silk','Flax','Umber','Patina','Sienna','Ochre'):
                sample='Portrait' if view in ['Port','Starboard'] else view
                old=read(P.parent/('Sienna' if ochre else 'Patina' if sienna else 'Glaze' if edition in ('Patina','Sienna','Ochre') else 'Flax' if edition in ('Umber','Patina','Sienna','Ochre') else 'Enamel')/ed/(sample+'.json'))
                assert all(old['stills'][k]==results['stills'][k] for k in ['Quiet','Blink','Jaw','Signal'])
                txt=(R/'Saved/Logs'/(release+ed+view+'.log')).read_text(errors='ignore')
                if sienna:
                    assert 'r.DynamicRes.OperationMode = "0"' in txt and 'r.ScreenPercentage = "100"' in txt
                    actor['screen_percentage']=100
                    actor['dynamic_resolution']=False
                    for part in ('SiennaCoat','PatinaThread'):
                        assert f'LOOM fitted 60 SK_Rigger_{part} 1' in txt and f'LOOM fitted 540 SK_Rigger_{part} 0' in txt
                if release in ('Glaze','Patina','Sienna','Ochre'):
                    assert 'GLAZE film ' in txt and '/Player/M_Glaze_Window.uasset' in manifest
                    assert 'WICK window 84.0' in txt
                    actor['cornea_override']='M_Glaze_Window'
                assert f'LOOM fitted 60 SK_Rigger_{edition} 1' in txt
                if view in ('Port','Starboard'):
                    import numpy as np
                    from PIL import ImageChops
                    with Image.open(P/ed/(view+'Quiet.png')) as a, Image.open(P/ed/'PortraitQuiet.png') as b:
                        distance=float(np.asarray(ImageChops.difference(a.convert('RGB'),b.convert('RGB')).crop((1370,610,2440,1560))).mean())
                        assert distance>12.,distance
                        actor[view+'_delta']=distance
            maps=read(P/ed/(view+'Textures.json'))
            for fr in (('1','60','265','540') if edition in ('Flax','Umber','Patina','Sienna','Ochre') else ('1','60','265')):
                if edition in ('Umber','Patina','Sienna','Ochre'):
                    if edition in ('Patina','Sienna','Ochre'):
                        for group,tag in [('Weft','Twill'),('Grain','Leather'),('Alloy','Brass')]:
                            assert all(maps[fr][group+k]['slot']=='M_Patina_'+tag for k in ('Base','Masks','Normal'))
                        assert all(maps[fr]['Skin'+t]['slot']=='M_'+edition+'_Head' for t in ('Base','Normal','Masks'))
                    if ochre:assert all(maps[fr]['Fold'+t]['slot']=='M_Ochre_Fold' for t in ('Base','Normal','Masks'))
                    assert maps[fr]['StromaBase']['slot']==('M_Sienna_Iris' if sienna else 'M_Umber_Iris')
                    assert maps[fr]['VeilBase']['slot']=='M_Umber_Sclera'
                assert len(maps[fr])==(19 if edition in ('Patina','Sienna','Ochre') else 16)
                assert set(maps[fr])=={k.split('/')[-1] for k in report['maps'] if '/Shared/' in k or '/'+ed+'/' in k}
                for name,m in maps[fr].items():
                    assert m['w']==m['h']==4096 and m['levels']==m['resident']==13
                    assert m['pixel_format']==(56 if name.endswith('Base') else 23 if name.endswith('Normal') else 5),(name,m)
                    assert m['srgb']==int(name.endswith('Base'))
            shot=P/ed/(view+'Quiet.png')
            with Image.open(shot) as im:assert im.size==((1920,1080) if view=='Film' and not sienna else (3840,2160))
            actor['views'][view]=dict(resident_at_frame_60=maps['60'],screenshot=sha(shot),performance=results)
            if edition in ('Flax','Umber','Patina','Sienna','Ochre'):assert shot.stat().st_mtime>(B/'Manifest_UFSFiles_Win64.txt').stat().st_mtime
            assert shot.stat().st_mtime>(B/'Torrid/Binaries/Win64/Torrid.exe').stat().st_mtime
            print(ed,view,'verified full mip chain, physical texture formats')
        import subprocess,numpy as np
        from movies import executable
        video=P/ed/(release+'.mp4')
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
        assert (studio/ed/'Studio.blend').stat().st_size>10**7
        print(ed,'Fish recordings checked',levels)
    (P/'Audit.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':check()
