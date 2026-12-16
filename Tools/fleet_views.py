"""Publish the city views from local Unreal tour screenshots."""
from pathlib import Path
import subprocess, shutil

root=Path(__file__).resolve().parents[1]
ffmpeg=next((root/'.deps/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
version=(root/'Content/Models/Streets.tide').stat().st_mtime

def frame(tour,name):
    path=root/f'Saved/TorridQA-{tour}/Saved/Screenshots/{name}.png'
    if path.stat().st_mtime < version:
        raise ValueError(f'Run {tour} before publishing {name}')
    return path.relative_to(root).as_posix()

def sheet(tour,names,rows,filename,w=816):
    files=[frame(tour,i) for i in names]
    assert len(files)%rows==0
    layout=f'scale={w}:-2:flags=lanczos,tile={len(files)//rows}x{rows}:padding=4:color=0x101015'
    subprocess.run([str(ffmpeg),'-loglevel','error','-f','image2pipe','-c:v','png','-i','concat:'+'|'.join(files),
                    '-vf',layout,'-frames:v','1','-q:v','2','-y',str(root/f'Previews/{filename}.jpg')],cwd=root,check=True)
    print(filename,len(files),'views')

if __name__=='__main__':
    sheet('DriverTour',['Cab','Launch','Bonnet','Bow'],2,'AtTheWheel')
    sheet('DriverTour',['Cab','Launch'],1,'Wheelhouse',912)
    sheet('CityTour',['Counter%02d'%j for j in (0,6,9,14,17,23)],3,'InsideVey')
    sheet('CityTour',['Chart1','Chart2','Chart3'],3,'Watch',1116)
    sheet('Waterfront',['Canal01','Canal02','Canal03','Island03','Island04','Island05'],3,'TheSixIslands')
    for prefix,out in (('IslandCast','HarbourFaces'),('Bridge','UpperBridges')):
        sheet('Waterfront',[prefix+'%02d'%i for i in range(6)],3,out)
    shutil.copyfile(root/frame('Waterfront','IslandChart'),root/'Previews/IslandChart.png')
