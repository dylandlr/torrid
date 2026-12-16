"""Export a native-size comparison directly from the two aligned Unreal captures."""
from pathlib import Path
import subprocess, json, os
from movies import executable
import studio
from studio_streets import D,digest

def render():
    ff=str(executable())
    target=studio.D/'NineWells.mp4'
    assert not target.exists()
    inputs=[]
    source=[]
    for tag in ['Original','Windows']:
        folder=D/('Lathe'+tag)
        data=json.loads((folder/'Proof.json').read_text())
        source.append(data)
        assert len(data['poses'])==72 and data['poses']==source[0]['poses']
        for i,h in enumerate(data['frames']):
            assert digest(folder/f'Saved/Lathe/Approach{i:03}.jpg')==h
        inputs+=['-framerate','24','-i',str(folder/'Saved/Lathe/Approach%03d.jpg')]
    font=(Path(os.environ['WINDIR'])/'Fonts/segoeui.ttf')
    def label(txt):
        return "drawtext=fontfile='segoeui.ttf':text='"+txt+"':x=38:y=36:fontsize=22:fontcolor=0xffefd7:box=1:boxborderw=13:boxcolor=0x101719@0.85"
    graph=';'.join([
        '[0:v]format=yuv444p,split=2[old][left]',
        '[1:v]format=yuv444p,split=2[new][right]',
        '[old]'+label('DUNBORNE     /     Original')+'[a]',
        '[new]'+label('DUNBORNE     /     Nine Wells')+'[b]',
        "[left][right]blend=all_expr='if(lt(X,W*(.76-.52*T/3)),A,B)',"+label('Original    /    Nine Wells')+'[c]',
        '[a][c][b]concat=n=3:v=1:a=0,format=yuv420p[out]'])
    subprocess.run([ff,'-hide_banner','-loglevel','error',*inputs,'-filter_complex',graph,'-map','[out]','-threads','4','-c:v','libx264','-preset','medium','-crf','15','-movflags','+faststart',str(target)],cwd=font.parent,check=True)
    p=subprocess.run([ff,'-loglevel','error','-xerror','-i',str(target),'-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
    assert 'frame=216\n' in p.stdout
    studio.event('Export','Dunborne / Nine Wells','Original, moving divider and standalone game, with the same 72 poses.',target,'Verified')
    studio.publish()
    print('216 frames decoded',target.stat().st_size)
if __name__=='__main__':render()
