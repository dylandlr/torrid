"""Build a portable archive exclusively from staged runtime files and public documentation."""
from pathlib import Path
import hashlib, zipfile, argparse
from tempfile import TemporaryDirectory
import subprocess

root=Path(__file__).resolve().parents[1]
stage=root/'Builds/Windows'
archive=root/'Builds/Torrid-Windows.zip'

def files():
    for name in ('Torrid.exe','NOTICES.txt'):
        yield stage/name,name
    for folder in ('Engine','Torrid/Content','Torrid/Binaries','Torrid/Plugins'):
        for src in sorted((stage/folder).rglob('*')):
            if not src.is_file(): continue
            rel=src.relative_to(stage)
            assert src.resolve().is_relative_to(stage.resolve())
            if 'Saved' in rel.parts: continue
            assert not any(p.startswith('.') for p in rel.parts)
            assert src.suffix.lower() not in ('.sav','.log','.pdb','.py')
            yield src,rel.as_posix()
    for name in ('FieldGuide.md','FieldGuide.html','Credits.md','Start.txt','Vey.md','Vey.html','Atlas.html','Islands.html','GreaterVey.html'):
        yield root/'Docs'/name,name
    for file in sorted((root/'Content/Story').glob('*.txt')):
        yield file,'Fonts/'+file.name

def build(compact=False):
    import io
    temp=io.BytesIO() if compact else archive.with_suffix('.partial')
    with zipfile.ZipFile(temp,'w',allowZip64=True) as z:
        for src,name in files():
            z.write(src,'Torrid/'+name,compress_type=zipfile.ZIP_DEFLATED if src.suffix.lower() in ('.exe','.dll','.html') else zipfile.ZIP_STORED,compresslevel=2 if src.suffix.lower() in ('.exe','.dll','.html') else None)
    with zipfile.ZipFile(temp) as z:
        assert 'Torrid/Torrid.exe' in z.namelist()
        assert 'Torrid/Torrid/Content/Paks/Torrid-Windows.pak' in z.namelist()
        assert z.testzip() is None
        print('CRC pass',len(z.namelist()),'files')
    digest=hashlib.sha256()
    from contextlib import nullcontext
    if compact:temp.seek(0)
    with (nullcontext(temp) if compact else temp.open('rb')) as stream:
        tail=b''
        while block:=stream.read(4*1024*1024):
            digest.update(block)
            buf=tail+block
            for token in ['fal_sk_', '.env.local','FAL_KEY=']:
                if any(token.encode(fmt) in buf for fmt in ['ascii','utf-16le']):
                    raise ValueError('Unexpected credential marker')
            tail=block[-128:]
    if compact:
        # Keep the verified previous archive available in memory until the
        # rewritten file has been flushed and read back from disk.
        import shutil,os
        length=temp.tell()
        if shutil.disk_usage(archive.parent).free < max(0,length-archive.stat().st_size)+260*1024**2:
            raise OSError('Leave space for normal operation')
        previous=archive.read_bytes()
        if hashlib.sha256(previous).hexdigest()!=archive.with_suffix('.sha256').read_text().split()[0]:
            raise ValueError('Previous archive changed. Use normal export.')
        with archive.open('rb') as old:
            if hashlib.sha256(previous).hexdigest()!=hashlib.file_digest(old,'sha256').hexdigest():
                raise ValueError('Archive changed during export')
        with archive.open('r+b') as target:
            try:
                temp.seek(0)
                shutil.copyfileobj(temp,target,4*1024**2)
                target.truncate()
                target.flush()
                os.fsync(target.fileno())
                target.seek(0)
                if hashlib.file_digest(target,'sha256').hexdigest()!=digest.hexdigest():
                    raise OSError('Portable verification failed')
            except BaseException:
                target.seek(0)
                target.write(previous)
                target.truncate()
                target.flush()
                os.fsync(target.fileno())
                raise
        del previous
        temp.close()
    else:
        temp.replace(archive)
    archive.with_suffix('.sha256').write_text(f'{digest.hexdigest()}  {archive.name}\n')
    print(archive,archive.stat().st_size,digest.hexdigest(),flush=True)

def smoke(compact=False,ash=False,resume_camera=False):
    """Always extract anew. Resume an unchanged archive at the camera suite after the district tests."""
    with TemporaryDirectory(dir=root/'Saved',prefix='ReleaseCheck-') as d:
        with zipfile.ZipFile(archive) as z:
            if not compact:z.extractall(d)
            else:
                # Verify each compressed member independently. Link only
                # immutable runtime files identical to their staged originals.
                import os
                for path,relative in files():
                    name='Torrid/'+relative
                    dest=Path(d)/name
                    with z.open(name) as a, path.open('rb') as b:
                        assert hashlib.file_digest(a,'sha256').digest()==hashlib.file_digest(b,'sha256').digest(),name
                    if path.is_relative_to(stage) and path.stat().st_size>2_000_000:
                        dest.parent.mkdir(exist_ok=True,parents=True)
                        os.link(path,dest)
                    else:z.extract(name,d)
                print('Verified each archived file. Temporary installation shares large matching runtime files with the stage.',flush=True)
        base=Path(d)/'Torrid'
        if ash:
            import sys
            if not resume_camera:
                for study in ('test_coach.py','test_copper.py'):
                    subprocess.run([sys.executable,'-B',str(root/'Tools'/study),'--standalone',str(base)],check=True,timeout=560)
                subprocess.run([sys.executable,'-B',str(root/'Tools/test_works.py'),'--standalone',str(base)],check=True,timeout=500)
                subprocess.run([sys.executable,'-B',str(root/'Tools/test_service.py'),'--strict','--standalone',str(base)],check=True,timeout=500)
                subprocess.run([sys.executable,'-B',str(root/'Tools/test_storm.py'),'--standalone',str(base)],check=True,timeout=350)
                subprocess.run([sys.executable,'-B',str(root/'Tools/test_halls.py'),'--standalone',str(base)],check=True,timeout=450)
                subprocess.run([sys.executable,'-B',str(root/'Tools/test_reeds.py'),'--standalone',str(base)],check=True,timeout=450)
            subprocess.run([sys.executable,'-B',str(root/'Tools/test_ash_camera.py'),
                '--standalone',str(base),'--audio','--details'],check=True,timeout=600)
        for test,file,tags in [
                ('BoroughTour','PortableRegion.log',['TORRID REGION PASS','TORRID REGION four caches','TORRID REGION 24 cooked material maps']),
                ('DriverTour','PortableDriverTour.log',['TORRID DRIVER PASS 6 cars 3 boats']),
                ('CityTour','PortableCityTour.log',['TORRID COUNTERS PASS 24 returns 6 cases']),
                ('WaterTour','PortableWater.log',['TORRID WATER PASS 6 bridges 6 islands 6 speakers 5 signatures 2 rulings']),
                ('UpperTour','PortableUpstairs.log',['TORRID UPPER PASS 19 rooms 14 lifts 12 verdicts 3 trials']),
                ('Copper','Portable.log',['TORRID COPPER PASS']),
                ('StreetMap','PortableWards.log',['TORRID PATHS PASS 361 pairs','TORRID WARDS PASS houses=18','Streets.tide 2718267','Citizens.tide 931520','TORRID ROUNDS loaded 22 residents']),
                ('WardPeople','PortablePeople.log',['TORRID DUTIES PASS','TORRID SCHEDULE 95 stops 18 interiors'])]:
            log=root/'Saved/Logs'/(('AshStory' if ash else '')+file)
            args=[str(base/'Torrid.exe'),f'-TideTest={test}','-RenderOffscreen','-Unattended','-NoSplash','-NoSteam','-windowed','-ResX=1280','-ResY=720','-ForceRes','-AudioMixer','-AudioMixerPlatform=AudioMixerNull',f'-Abslog={log}']
            subprocess.run(args,cwd=base,check=True,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
            data=log.read_text(errors='replace')
            assert all(t in data for t in ['TORRID READY 435']+tags)
            assert (base/'Torrid/Saved/Screenshots'/('SaltApron.png' if test=='BoroughTour' else 'Cab.png' if test=='DriverTour' else 'Counter23.png' if test=='CityTour' else 'IslandChart.png' if test=='WaterTour' else 'Loft18.png' if test=='UpperTour' else test+'.png')).is_file()
            assert not any(x in data for x in ['TORRID FIGURE missing','Torrid audio could not load','Fatal error','Ensure condition failed',': Error:'])
            print('Portable installation passed',test,file,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--smoke',action='store_true')
    cli.add_argument('--compact',action='store_true',help='Build in memory and share verified large runtime files in the temporary test folder')
    args=cli.parse_args()
    build(args.compact)
    if args.smoke: smoke(args.compact)
