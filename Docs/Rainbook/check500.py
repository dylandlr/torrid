"""Read the finished book as a PDF. Check the manuscript, links and artwork one page at a time."""
from collections import Counter, defaultdict
import os
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from pypdf import PdfReader
from motion import model

os.chdir(Path(__file__).resolve().parent)

def records(f):
    return [s.split('|') for s in Path(f+'.txt').read_text(encoding='utf-8-sig').splitlines() if s.strip()]

def clean(s):
    return ' '.join(s.replace('\\n',' ').split())

pdf=PdfReader('Torrid-The-Last-Storm.pdf')
assert len(pdf.pages)==600
ids={p.indirect_reference.idnum:i for i,p in enumerate(pdf.pages,1)}
links=set()
refs=[]
texts={}
assert __debug__, 'Run the checker without -O'
for i,p in enumerate(pdf.pages,1):
    texts[i]=clean(p.extract_text())
    assert texts[i] and not any(t in texts[i] for t in ('.md','.cpp','.inl','\ufffd')),i
    for a in p.get('/Annots',[]):
        d=a.get_object()
        x,y,x2,y2=map(float,d['/Rect'])
        assert 0<=x<x2<=600 and 0<=y<y2<=800,(i,d)
        if '/Dest' in d:
            links.add((i,ids[d['/Dest'][0].idnum]))
        elif 'Brass-and-Bone.pdf' in str(d.get('/A',{})):
            refs.append((i,int(d['/A']['/URI'].split('=')[-1])))

def jumps(page,*targets):
    for t in targets:
        assert (page,int(t)) in links,(page,t)

# Test each printed field against its own page, allowing only changes in line wrapping.
fields=defaultdict(list)
def contains(p,*parts):
    for field in parts:
        target=clean(field)
        assert target and target in texts[p],(p,target)
        fields[p].append(target)

exec(Path('labels.py').read_text(encoding='utf-8-sig').split('items=[')[0])
for i,t in names.items():
    p=i+1 if 310<=i<490 else i
    contains(p,t)
    if i in terms:contains(p,terms[i].upper() if 509<=i<=516 else terms[i])
assert all(i in terms for i in range(214,310,2))
jumps(2,517)
jumps(3,5,19,39,46,69,98,110,116,501,509,517,525,537,541)
jumps(116,117,*range(118,214,12),*range(214,310,16))
jumps(117,490,498,*range(310,490,20))
witness=records('witnesses')
for page,row in zip([*range(5,19),*range(39,46)],witness):contains(page,*row[1:])
for i,r in enumerate(records('atlas'),19):contains(i,*r[2:])
for i,r in enumerate(records('works'),46):
    if r[0].startswith('@'):contains(i,*witness[int(r[0][1:])-1][1:])
    else:contains(i,*r[2:])
for i,r in enumerate(records('proposals')+records('neighbours'),69):contains(i,*r[2:])
for i in range(110,116):
    contains(i,'PLAN SOURCE')
    assert any(a.get_object().get('/A',{}).get('/URI') for a in pdf.pages[i-1]['/Annots']),i

plates=defaultdict(list)
for line in Path('register.tsv').read_text(encoding='utf8').splitlines()[1:]:
    page,k,source=line.split('\t')
    plates[int(page)].append(k)
    if k.startswith('o'):
        assert Path(f'plates/{k}.webp').read_bytes()==(Path('../..')/source).read_bytes(),k
uses=Counter(k for ks in plates.values() for k in ks)
assert all(uses[f'v{i:03}']==(0 if i in (139,140,145) else 2 if i==158 else 1) for i in range(174))
assert sum(k.startswith('o') for k in uses)==16
assert plates[207]==['57','o207']
for i,r in enumerate(records('chronicle'),118):
    contains(i,r[3],'Art / '+r[5])
    assert r[2] in plates[i],(i,r[2],plates[i])
    jumps(i,517,537)

cabinet=records('cabinet')
assert refs==[(215+2*i,int(r[2])) for i,r in enumerate(cabinet)]
assert all(1<=j<=232 for i,j in refs)
for ix,(r,note) in enumerate(zip(cabinet,records('notes'))):
    i=214+2*ix
    contains(i,*r[7:])
    _,desc,_,_,_=model(ix,r[3],*map(float,r[4].split(',')))
    contains(i+1,names[i],terms[i],desc,*note)
    assert plates[i]==[f'v{ix:03}']
tales=[r for f in ('tales1','tales2','tales3') for r in records(f)]
assert [r[0] for r in records('scenes')]==[r[1] for r in tales]
assert len(tales)==len(records('captions'))==90
for ix,(r,caption) in enumerate(zip(tales,records('captions'))):
    i=310+2*ix
    contains(i,*caption)
    contains(i+1,*r[2:])
    jumps(i,117,i+1)
    jumps(i+1,[282,306,252,264,234,290,246,300,296][ix//10])
    assert plates[i]==[f'v{ix+48:03}']
for i,(title,dests,*paras) in enumerate(records('routes'),490):
    to=dests.split(',')
    assert len(to)==len(paras)==(9 if i==497 else 3)
    contains(i,title,*paras)
    jumps(i,*to)
for i,r in enumerate(records('vespers'),501):
    contains(i,r[1],r[2])
    jumps(i,*((502,509) if i==501 else (r[3],)))
for i,r in enumerate(records('engines'),509):
    contains(i,*r[2:5])
    assert any(a.get_object().get('/A',{}).get('/URI')==r[-1] for a in pdf.pages[i-1]['/Annots'])
for i,r in enumerate(records('reader'),517):
    contains(i,*r[:2])
    jumps(i,*r[2:])
for i,r in enumerate(records('inventions'),525):
    contains(i,*r[:3])
    jumps(i,r[-1])
for p in (535,536):
    contains(p,'Choir Shad Design Studies')
    jumps(p,502)
for ix,r in enumerate(records('glossary')):
    p=537+ix//7
    if ix%7:
        contains(p,r[0],r[2])
        jumps(p,r[1])
    else:
        contains(p,r[0])
        jumps(p,537,538,539,540)
from warrants import evidence_text
extra=records('abyss')
assert [int(r[0]) for r in extra]==list(range(541,601))
assert {int(r[0]) for r in extra if r[1]=='paper'}==set(evidence_text) and len(evidence_text)==9
assert {k for k in uses if k.startswith('a')}=={f'a{i:02}' for i in range(43) if i!=14}
assert {k for k in uses if k.startswith('b')}=={f'b{i:02}' for i in range(1,6)}
assert uses['a02']==2
assert sum(k.startswith(('n','v','a')) for k in uses)==275
jumps(541,542)
jumps(589,597)
jumps(597,589)
jumps(542,543,552,566,572,580,596)
for n,(_,key,layout,t,term,story,alt) in enumerate(extra,541):
    contains(n,t)
    if n!=541:
        jumps(n,541,542,3)
        contains(n,story)
    if term:contains(n,term)
    expected='a'+key if key.isdigit() else key.removeprefix('w')
    assert plates[n]==([] if expected=='paper' else [expected]),(n,plates[n],key)
    assert alt and len(alt)>26,n
    if expected!='paper':
        assert '/XObject' in pdf.pages[n-1]['/Resources'],n
assert set(fields)==set(range(5,116))|set(range(118,498))|set(range(501,601))
if '--sages' in sys.argv:
    sages=PdfReader('Sages-of-the-Abyss.pdf')
    assert len(sages.pages)==60 and sages.page_labels==[str(i) for i in range(541,601)]
    subids={p.indirect_reference.idnum:i for i,p in enumerate(sages.pages,541)}
    for n,p in enumerate(sages.pages,541):
        assert clean(p.extract_text())==texts[n],n
        dests={subids[a.get_object()['/Dest'][0].idnum] for a in p['/Annots']}
        assert dests=={target for i,target in links if i==n and target!=3},(n,dests)
    print('Chapter text, page labels and link destinations checked on 60 pages')
print(len(links),'internal link pairs,',len(refs),'handbook references,',len(uses),'distinct illustrations')
print(len(names),'public headings and',len(terms)+10,'technical names')
print(sum(map(len,fields.values())),'printed fields on',len(fields),'pages matched the source text')

def check_epub(first=1):
    """Compare the actual packaged book with the print edition and its manuscript."""
    matched=external=0
    path='Torrid-The-Last-Storm.epub' if first==1 else 'Sages-of-the-Abyss.epub'
    with ZipFile(path) as book:
        assert book.testzip() is None
        assert book.read('mimetype')==b'application/epub+zip'
        package=ET.fromstring(book.read('EPUB/book.opf'))
        contents=ET.fromstring(book.read('EPUB/nav.xhtml'))
        assert contents.find('.//{*}h1').text==package.find('.//{*}title').text
        entries=[int(a.get('href').split('#page')[1]) for a in contents.findall('.//{*}a') if '#page' in a.get('href')]
        assert entries==list(range(first,601))
        pages=[t.get('idref') for t in package.findall('.//{*}itemref')]
        assert pages==[f'ip{i:03}' for i in range(first,601)]
        for n in range(first,601):
            doc=ET.fromstring(book.read(f'EPUB/p{n:03}.xhtml'))
            visible=clean(' '.join(doc.find('.//{*}body').itertext())).casefold()
            assert doc.find(f'.//*[@id="page{n}"]') is not None
            if n>=541:
                img=doc.find('.//{*}img')
                assert extra[n-541][-1] in img.get('alt'),n
                if n in (589,597):
                    other=597 if n==589 else 589
                    assert f'p{other}.xhtml' in [a.get('href') for a in doc.findall('.//{*}a')],n
                if n==541 and first==541:
                    assert 'sages of the abyss' in img.get('alt').casefold()
                    visible+=' '+img.get('alt').casefold()
                for s in evidence_text.get(n,[]):
                    assert clean(s).casefold() in visible,(n,s)
            for part in fields.get(n,[]):
                assert part.casefold() in visible,(n,part)
                matched+=1
            for annotation in pdf.pages[n-1].get('/Annots',[]):
                uri=annotation.get_object().get('/A',{}).get('/URI')
                if uri:
                    assert any(a.get('href')==uri for a in doc.findall('.//{*}a')),(n,uri)
                    external+=1
            if n in range(215,310,2):
                rows=doc.findall('.//{*}tbody/{*}tr')
                cab=cabinet[(n-215)//2]
                _,_,get_x,get_y,_=model((n-215)//2,cab[3],*map(float,cab[4].split(',')))
                assert len(rows)==5
                for j,row in enumerate(rows):
                    assert [c.text for c in row]==[f'{j*25}%',f'{get_x(j/4):.4g}',f'{get_y(j/4):.4g}'],(n,j)
    print(path,matched,'fields,',external,'external references,',48 if first==1 else 0,'motion tables and nine document descriptions matched')

if '--epub' in sys.argv:
    check_epub()
    check_epub(541)
