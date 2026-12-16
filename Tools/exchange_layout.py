"""Stage the selected structures in the development review map, independently of the story hub."""
from exchange_plan import *
rows=json.loads((ART/'Plans.json').read_text(encoding='utf-8-sig'))
validate(rows)
assets=json.loads((ART/'Meshes.json').read_text())['assets']
out=['Paving 0 0 0 0 0']
for b in rows['plots']:
    k=b['id']
    assert assets[k]['origin']==[b['x'],b['y'],0]
    out.append(' '.join(str(b[t]) for t in ('id','x','y','width','depth','levels')))
(ROOT/'Content/Models/Exchange.txt').write_text('\n'.join(out)+'\n',encoding='ascii')
