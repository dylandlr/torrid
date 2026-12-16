from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import median_filter,laplace
from hashlib import sha256
import json
import re,sys
import studio
D=studio.S/'Opal'
records={}
def digest(p):
    with p.open('rb') as fp:
        import hashlib
        return hashlib.file_digest(fp,'sha256').hexdigest()
assert __debug__
k='7594cfc3dcd37bdcbe270c07d55da18877401e42'
def eyes(img):
    return [int((np.asarray(img.crop((x,870,x+213,992)).convert('RGB')).min(2)>190).sum()) for x in (1630,1950)]
bad=D/'Pearl/Matched/Marl/FirstCompilePortrait/Saved/Screenshots/Bell0001.png'
with Image.open(bad) as im:assert eyes(im)==[0,0]

for ed,f in [('Marl',35),('Brine',29)]:
 for mode in ('Pearl','Silicate','Porcelain','Clay','Quartz','Kiln','Flint'):
  d=D/mode/'Matched'/ed/'FitPortrait'
  if not (d/'Study.json').exists():
   if mode=='Clay' or (ed=='Brine' and mode in ('Silicate','Porcelain','Quartz')):continue
   if '--partial' in sys.argv:continue
   raise ValueError(d)
  md=json.loads((d/'Study.json').read_text())
  data=(d/'Run.log').read_text(encoding='utf8',errors='replace')
  assert 'LogExit: Exiting.' in data and 'BELL complete' in data and 'BELL shapes 38' in data
  assert not re.search('Fatal error|Ensure condition failed|: Error:',data)
  assert md['mesh']==digest(D/'Preview/Content/Workshop/Player'/ed/'SK_Rigger_Ochre.uasset')
  assert len(md['registered'])==4 and all(len(m)==19 for m in md['registered'].values())
  assert re.findall(r'BELL frame (\d+) view',data)==[str(i) for i in range(558)]
  assert len(md['images'])==14 and md['frames']==558
  for p in md['images'].values():
   assert digest(d/p['file'])==p['sha256']
   with Image.open(d/p['file']) as im: assert im.size==(3840,2160)
  if mode in ('Quartz','Kiln','Flint'):
   assert k in md['pixels']['misses'] and 'r.ShaderCompiler.JobCacheDDC:0' in data
   assert data.index('Missing cached shadermap for /Game/Workshop/Player/M_Glaze_Window')<data.index('Saved shaders for M_Glaze_Window')<data.index('BELL frame 0 view')
   for n in ('1','12','60','75'):
    with Image.open(d/md['images'][n]['file']) as im:
     scores=eyes(im)
     assert scores==md['pixels']['glint'+n] and all(2<=x<150 for x in scores)
  def get(frame):
   p=md['images'][str(frame)]
   path=d/p['file']
   assert sha256(path.read_bytes()).hexdigest()==p['sha256']
   return np.array(Image.open(path).convert('L')).astype(float)
  y=get(f)
  # High-frequency single-pixel excursions within both lash bands at closure.
  b=[(1759,934),(2088,937)] if ed=='Marl' else [(1711,937),(2038,937)]
  bands=np.stack([y[j-20:j+44,i-102:i+102] for i,j in b])
  res=np.abs(bands-median_filter(bands,size=(1,3,3)))
  face=get(1)
  brow=face[795:874,1610:1830]
  print(ed,mode, 'outliers',int((res>22).sum()),'p99',np.percentile(res,99),'brow gradient',round(np.mean(np.abs(np.diff(brow))),2),'glints',md['pixels']['glint1'])
  records.setdefault(ed,{})[mode]=dict(aa=md.get('aa',2),scale=md.get('scale',100),
   isolated=int((res>22).sum()),p99=float(np.percentile(res,99)),brow=float(np.mean(np.abs(np.diff(brow)))),
   first=md['pixels']['glint1'],forced_miss=md['pixels'].get('misses'),study=digest(d/'Study.json'))
if '--partial' not in sys.argv:
 for ed,rows in records.items():
  p=D/('Inspect '+ed+'.cmd')
  assert 'r.ShaderCompiler.JobCacheDDC=0' in p.read_text() and 'MissKeys' not in p.read_text()
  log=(D/('Inspect'+ed+'.log')).read_text(encoding='utf8',errors='replace')
  assert 'r.ShaderCompiler.JobCacheDDC:0' in log and 'GLAZE film 4' in log and 'RIGGER edition '+ed in log
  assert 'LogExit: Exiting.' in log and not re.search('Fatal error|Ensure condition failed|: Error:',log)
  rows['launcher']=dict(file=digest(p),log=digest(D/('Inspect'+ed+'.log')))
 studio.write(studio.D/'SamplingProof.json',json.dumps(dict(analysis='Closed lids. Luminance over 22 levels from a 3x3 median. This is a spatial proxy, not a motion score.',baseline=digest(bad),preset=records),indent=2))

