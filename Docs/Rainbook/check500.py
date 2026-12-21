"""Check the navigation, art assignments and manuscript order after a build."""
from pypdf import PdfReader
from pathlib import Path
from collections import Counter
import os
os.chdir(Path(__file__).resolve().parent)
pdf=PdfReader('Torrid-The-Last-Storm.pdf')
assert len(pdf.pages)==540
ids={p.indirect_reference.idnum:i for i,p in enumerate(pdf.pages,1)}
links=set()
refs=[]
for i,p in enumerate(pdf.pages,1):
    for a in p.get('/Annots',[]):
        d=a.get_object()
        if '/Dest' in d:
            links.add((i,ids[d['/Dest'][0].idnum]))
        elif 'Brass-and-Bone.pdf' in str(d.get('/A',{})):
            refs.append((i,int(d['/A']['/URI'].split('=')[-1])))
def records(f):
    return [s.split('|') for s in Path(f+'.txt').read_text(encoding='utf-8-sig').splitlines() if s]
assert refs==[(215+2*i,int(r[2])) for i,r in enumerate(records('cabinet'))]
assert all(1<=j<=232 for i,j in refs)
assert {(3,116),(116,117),(117,490),(117,498)}<=links
assert all((117,i) in links for i in range(310,490,20))
assert all((116,i) in links for i in [*range(118,214,12),*range(214,310,16)])
assert [r[0] for r in records('scenes')]==[r[1] for f in ('tales1','tales2','tales3') for r in records(f)]
uses=Counter(s.split('\t')[1] for s in Path('register.tsv').read_text(encoding='utf8').splitlines()[1:])
assert all(uses[f'v{i:03}']==(0 if i in (139,140,145) else 2 if i==158 else 1) for i in range(174))
assert {(3,501),(501,502),(501,509),(508,516)}<=links
for i,r in enumerate(records('engines')):
    assert any(a.get_object().get('/A',{}).get('/URI')==r[-1] for a in pdf.pages[508+i]['/Annots'])
print(len(links),'internal link pairs,',len(refs),'handbook references, 171 unique v-series plates')

assert {(2,517),(3,525),(3,537),(207,537),(537,540),(540,207)}<=links
for i,r in enumerate(records('reader')):
    for t in r[2:]:assert (517+i,int(t.split(',')[0])) in links
for i,r in enumerate(records('inventions')):
    assert (525+i,int(r[-1])) in links
exec(Path('labels.py').read_text().split('items=[')[0])
for i,t in names.items():
    p=pdf.pages[i if 310<=i<490 else i-1].extract_text()
    assert t in p,(i,t)
    if i in terms:assert terms[i] in p or terms[i].upper() in p,i
assert all(i in terms for i in range(214,310,2))
print(len(names),'headings and',len(terms)+10,'technical captions')
