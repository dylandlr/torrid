"""Measure RGB fidelity in fixed hand regions relative to the validated editor capture."""
import studio
from pathlib import Path as P
from PIL import Image,ImageChops,ImageStat
import json
root=studio.S/'Rill'
def diff(a,b,i,r):
 def load(name):
  with Image.open(root/name/'Saved/Screenshots'/f'Rigger{i:04d}.png') as im:return im.convert('RGB').crop(r)
 err=ImageChops.difference(load(a),load(b))
 return round(sum(ImageStat.Stat(err).mean)/3,4)
regions={96:(425,306,674,581),109:(411,300,681,574),126:(366,337,675,553),170:(428,318,994,617),210:(334,406,925,714),464:(700,375,1025,640)}

def main():
    assert __debug__
    metrics={n:{i:diff('Ember',n,i,crop) for i,crop in regions.items()} for n in ('Control',*(['Portable'] if (root/'Portable/Result.json').exists() else []),'Windows')}
    print(metrics,flush=True)
    for i in regions:
        assert metrics['Windows'][i]<1 and ('Portable' not in metrics or metrics['Portable'][i]<1)
        assert metrics['Control'][i]>metrics['Windows'][i]
    docs=studio.R/'Docs/HandR/Rill'
    proof=json.loads((docs/'Proof.json').read_text())
    proof['mean_absolute_RGB_error_0_to_255']=dict(reference='Ember',regions_xyxy=regions,measurements=metrics)
    base=json.loads((root/'MarlControl/Result.json').read_text())
    new=json.loads((root/'Marl/Result.json').read_text())
    assert base['module']==new['module']==proof['runs']['Windows']['module']
    assert not base['models'] and new['models']==proof['runs']['Windows']['models']
    assert all(base[k]==new[k] for k in ('mask','samples','poses'))
    assert len(new['frames'])==len(base['frames'])==480
    for name,item in [('MarlControl',base),('Marl',new)]:
        proof['runs'][name]=dict(module=item['module'],frames=len(item['frames']),models=item['models'],log=item['log'])
    studio.write(docs/'Proof.json',json.dumps(proof,indent=2)+'\n')
    studio.job('Review','Rill / Windows','Brine and Marl passed. Verified 6 matched editor and game views.','done',6,6)
    studio.event('Review','Rill / packaged hand','Both editions passed the route. Compare the cooked game with the editor.',root/'Windows/Saved/Screenshots/Rigger0170.png','Keep',root/'Ember/Saved/Screenshots/Rigger0170.png')
if __name__=='__main__':main()
