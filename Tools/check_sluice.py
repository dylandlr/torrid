"""Sluice build comparisons and the two-angle review film."""
import json,subprocess,sys
from studio_streets import R,D,digest
import studio
from movies import executable
from check_nine_wells import read,hall,jpg
from PIL import Image, ImageChops, ImageStat
import check_valve
def delta(x,y):
    with Image.open(x) as a,Image.open(y) as b:
        return round(sum(ImageStat.Stat(ImageChops.difference(a.convert('RGB'),b.convert('RGB'))).mean)/3,6)
def measure(label):
    a,b=label,'Live'+label
    for name in (a,b):
        loc='Lathe'+name
        meta=read(loc,'Proof')
        assert meta['module']==read('LatheSluice' if name==a else 'LatheLiveValve','Proof')['module']
        assert meta['poses']==read('LatheSluice','Proof')['poses']
        check_valve.check(name)
        settings=(D/loc/'Run.log').read_text(errors='replace')
        for flag in {'Steam':['Boost:2.5','FramesForFullUpdate:2'],'Porcelain':['FullyLoadUsedTextures:1'],'Quartz':['Boost:2.5','FramesForFullUpdate:1','MaxTempMemoryAllowed:192']}['Quartz' if label=='Chert' else label]:
            assert 'Set CVar [[r.Streaming.'+flag+']]' in settings,flag
    return [delta(jpg(a,i),jpg(b,i)) for i in range(72)]

def compare():
    assert __debug__
    exe=R/'Builds/Sluice/Windows/Torrid/Binaries/Win64/Torrid.exe'
    dll=R/'Binaries/Win64/UnrealEditor-Torrid.dll'
    modules=[digest(dll),digest(exe)]
    for name in ['Sluice','LiveValve','LiveWide']:
        data=read('Lathe'+name,'Proof')
        assert data['module']==modules[name!='Sluice']
    assert read('LatheLiveValve','Proof')['poses']==read('LatheSluice','Proof')['poses']
    diffs=[delta(jpg('Sluice',i),jpg('LiveValve',i)) for i in range(72)]
    print('Windows vs editor. Frame mean RGB, average and worst',sum(diffs)/72,max(diffs))
    prev,cur='LatheReadyRooms','LatheLiveValveRooms'
    a,b=read(prev,'Proof'),read(cur,'Proof')
    assert a['addresses']==b['addresses'] and a['geometry'][1:]==b['geometry'][1:]
    assert b['module']==modules[1] and b['run']==digest(D/cur/'Run.log')
    for i,h in enumerate(b['frames']):assert digest(hall(cur,i+16))==h
    rooms=[delta(hall(prev,i),hall(cur,i)) for i in range(16,24)]
    print('Windows vs Nine Wells. Halls',rooms)
    paths=read(cur,'Paths')
    assert paths['rooms']==read('TowerWells','Paths')['rooms']
    check=json.loads((studio.D/'SluiceAudio.json').read_text())
    assert check['pak']==digest(exe.parents[2]/'Content/Paks/Torrid-Windows.pak')
    assert check['effects']==106
    f=R/'Content/AudioSource/PortPiston.wav'
    assert check['files'][f.name]==digest(f)
    inputs=read('InputLive','Proof')
    assert inputs['log']==digest(D/'InputLive/Run.log')
    assert len(inputs['frames'])==5
    for i,h in inputs['frames'].items():assert h==digest(D/f'InputLive/Saved/Screenshots/Pressure{int(i):03}.png')
    result=dict(editor=modules[0],windows=modules[1],frame_mean_rgb_error=diffs,room_mean_rgb_change=rooms,
        geometry=b['geometry'],doors=paths['doors'],audio=check['pak'],inputs=inputs,bench=digest(R/'Art/Lathe/Sluice.blend'))
    attempts={'initial':diffs,**{label:measure(label) for label in ['Steam','Porcelain','Quartz','Chert']}}
    result['comparisons']={}
    for k,v in attempts.items():
        result['comparisons'][k]=dict(worst=max(v),mean=sum(v)/len(v),failing_frames=[i for i,d in enumerate(v) if d>=4],frames=v)
        print(k,'worst and average',max(v),sum(v)/len(v))
    studio.write(studio.D/'SluiceChecks.json',json.dumps(result,indent=2))
    assert max(attempts['Quartz']+attempts['Chert'])<4 and max(rooms[1:])<4
def film(fine=False):
    f=R/'Content/AudioSource/PortPiston.wav'
    out=studio.D/('SluiceFine.mp4' if fine else 'Sluice.mp4')
    wide,close=('LiveGlass','LiveQuartz') if fine else ('LiveWide','LiveValve')
    ff=str(executable())
    # Repeat the recorded cue on the two identical releases, at local frame 9.
    filt='[0:v][1:v]concat=n=2:v=1:a=0[v];[2:a]asplit=2[x][y];[x]adelay=375:all=1[a];[y]adelay=3375:all=1[b];[a][b]amix=inputs=2:normalize=0,apad=whole_dur=6[m]'
    subprocess.run([ff,'-nostdin','-n','-loglevel','error','-i',str(D/('Lathe'+wide)/'Approach.mp4'),'-i',str(D/('Lathe'+close)/'Approach.mp4'),
      '-i',str(f),'-filter_complex',filt,'-map','[v]','-map','[m]','-t','6','-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out)],check=True)
    test=subprocess.run([ff,'-xerror','-loglevel','error','-i',str(out),'-map','0:v:0','-map','0:a:0','-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
    assert 'frame=144\n' in test.stdout
    studio.event('Export','Dunborne / valve study','Six seconds from two Windows camera runs. The in-game piston cue is mixed at each release.',out,'Verified')
    print('Verified 144 frames and audio.',out)
if __name__=='__main__':
    if '--film' in sys.argv:film('--rapid' in sys.argv)
    else:compare()
