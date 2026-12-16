"""Check Livery assets, local links and hashes of both existing and new recordings."""
from pathlib import Path
from PIL import Image
import re,json,hashlib,sys,subprocess
from movies import executable
import numpy as np
root=Path(__file__).resolve().parents[1]
review=root/'Previews/Livery'
def get(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
for ed in ('Brine','Marl'):
    folder=root/'Art/Player'/ed
    groom=get(folder/'Groom.json')
    assert groom['transferred_normals'] and groom['topology']['morphs']==38
    assert groom['hair']['unchanged_shapes']==39
    assert sum(groom['hair']['cards'].values())>100
    for scene,batch in [('Bell','Speech'),('Below','After'),('Signal','Signal')]:
        stem=scene+'_'+ed
        perf=get(folder/(scene+'Performance.json'))
        ledger=get(folder/(batch+'.ledger.json'))[stem]
        brief=get(folder/(batch+'.json'))
        assert perf['provider']=='Fish Audio' and perf['source_sha256']==ledger['sha256']==digest(folder/(stem+'.wav'))
        assert perf['voice']==brief['voice'] and perf['credits']==ledger['credits_charged']
        assert perf['waveform_sha256']==digest(root/'Content/AudioSource'/('VO_'+stem+'.wav'))
        assert perf['curves_sha256']==digest(root/'Content/Models'/(ed+scene+'.vis'))
    assert get(folder/'Livery.json')['bones']==64
    print('Rig and Fish takes verified',ed,'triangles',groom['triangles'],'cards',sum(groom['hair']['cards'].values()))
for name in ('Locks','Twill'):
    p=root/'Art/Player/Weave'/(name+'.png')
    with Image.open(p) as im:
        assert im.size==(2048,2048)
        im.verify()
if '--source' in sys.argv:sys.exit()
for url in re.findall(r'(?:src|href)="([^"]+)"',(review/'index.html').read_text(encoding='utf-8-sig')):
    assert (review/url).is_file() and (review/url).stat().st_size>0,url
for p,starts in [('Signal',[7,101,215,294,385,470]),('Comparison',[7,101]),('Brine/Livery',[7,127,256]),('Marl/Livery',[7,127,256])]:
    pcm=subprocess.check_output([str(executable()),'-v','error','-xerror','-i',str(review/(p+'.mp4')),'-vn','-ac','1','-ar','24000','-f','s16le','-'],creationflags=subprocess.CREATE_NO_WINDOW)
    a=np.frombuffer(pcm,dtype='<i2').astype('f')
    levels=[round(float(a[s*1000:(s+54)*1000].std())) for s in starts]
    assert min(levels)>500
    print(p,'decoded voice levels',levels)
print('LIVERY_QA_PASS')
