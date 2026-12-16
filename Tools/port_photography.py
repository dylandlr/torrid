"""Capture the waterfront in the editor using a disposable local texture cache."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,os,shutil,time,sys
root=Path(__file__).resolve().parents[1]
engine=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
exe=engine/'Engine/Binaries/Win64/UnrealEditor.exe'
log=root/'Saved/Logs/PortPhotography.log'
def publish_views():
    ffmpeg=next((root/'.deps/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
    def sheet(folder,names,rows,filename):
        images='concat:'+'|'.join((folder/(x+'.png')).relative_to(root).as_posix() for x in names)
        subprocess.run([str(ffmpeg),'-loglevel','error','-f','image2pipe','-c:v','png','-i',images,
          '-vf',f'scale=800:-2:flags=lanczos,tile=2x{rows}:padding=4:color=0x101015',
          '-frames:v','1','-q:v','2','-y',str(root/'Previews'/filename)],cwd=root,check=True)
    sheet(root/'Saved/Screenshots',['Port00','Port03','Port05','Port06'],2,'CanalTraffic.jpg')
    sheet(root/'Saved/TorridQA-Waterfront/Saved/Screenshots',
          ['Canal01','Canal02','Canal03','Island03','Island04','Island05'],3,'TheSixIslands.jpg')

if __name__=='__main__':
    if sys.argv[1:]==['--sheets-only']:
        publish_views()
        sys.exit(0)
    if shutil.disk_usage(root).free < 650*1024**2:
        sys.exit('Allow more space for the temporary texture cache.')
    with TemporaryDirectory(prefix='PortPhotography-',dir=root/'Saved') as cache:
        start=time.time()
        args=[str(exe),str(root/'Torrid.uproject'),'-game','-TideTest=PortCameras',
              '-windowed','-ResX=1600','-ResY=900','-ForceRes','-RenderOffscreen',
              '-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoScreenMessages','-NoSteam',
              '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)',
              '-LocalDataCachePath='+cache,'-Abslog='+str(log)]
        try:
            subprocess.run(args,cwd=root,check=True,timeout=360,creationflags=subprocess.CREATE_NO_WINDOW)
        finally:
            # The child cache server releases this file just after the editor exits.
            for _ in range(120):
                if not (Path(cache)/'Zen/.lock').exists():break
                time.sleep(.5)
        report=log.read_text(errors='replace')
        assert 'TORRID PORT LENS 7' in report and 'TORRID READY 435' in report
        assert not any(s in report for s in ['Fatal error','Ensure condition failed','LogTexture: Error:','Insufficient Storage','Failed to create graph'])
        for i in range(7):
            path=root/'Saved/Screenshots'/('Port%02d.png'%i)
            assert path.stat().st_mtime>=start and path.stat().st_size>100000
        print('PASS seven traffic and island views from the current editor module.')
    publish_views()
