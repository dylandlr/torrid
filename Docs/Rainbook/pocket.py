"""Reflowable companion to the 600-page print book. Run book.py --epub.

Use the same prose and headings as the print edition. Only the maps, graphs,
cover and detail views need rasterization. Poppler supplies pdftoppm.
"""
from html import escape as esc
from io import BytesIO
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo
from PIL import Image
from motion import model

CSS = """
body {overflow-wrap:break-word; margin:0 auto; padding:0 4% 1.6em; max-width:37em; font-family:Georgia,serif; line-height:1.48; color:#163033; background:#faf5e9; text-align:left}
.cover {padding:0; margin:0 auto}
h1,h2 {line-height:1.15; font-weight:normal; margin:.35em 0 .45em; break-after:avoid; text-align:left; hyphens:none}
h1 {font-size:1.85em}
h2 {font-size:1.35em}
p {margin:.65em 0; padding:0; text-indent:0}
blockquote {margin:.7em 0 1.2em; padding-left:1em; border-left:2px solid #ae824f; font-style:italic; font-size:1.05em}
figure {padding:0; margin:1em auto}
img {display:block; margin:0 auto; width:100%; height:auto}
.portrait {width:79%; max-width:26em}
a {color:#83351d; text-decoration:underline; overflow-wrap:break-word}
header,footer,.label,.source,figcaption,th,td,.navpage {font-family:sans-serif; text-align:left}
header {margin:.9em 0; padding:0 0 .6em; border-bottom:1px solid #b69268; font-size:.85em}
.headerno {font-weight:bold; margin-right:.8em}
.label,figcaption,.source {font-size:.87em; line-height:1.4}
.label {letter-spacing:.045em; text-transform:uppercase; margin:1.05em 0 .3em}
.label,.lead,.caption,figcaption {color:#883e22}
.lead {font-style:italic; margin:.2em 0 1em}
.source,figcaption {margin-top:.75em}
.caption {font-size:1.1em}
.scene {display:block; text-decoration:none}
.scene .read {display:block; font-family:sans-serif; text-decoration:underline; padding:.6em 0}
footer {border-top:1px solid #b69268; margin-top:1.6em; padding:.7em 0 0; font-size:.87em}
footer a {display:inline-block; padding:.4em .9em .4em 0}
section,.item {margin:1.1em 0; break-inside:avoid}
.item a {display:block; padding:.45em 0}
table {color:inherit; border-collapse:collapse; margin:.85em 0; width:100%; font-size:.87em; table-layout:fixed}
th,td {border-bottom:1px solid #b69268; padding:.4em .2em; text-align:right; overflow-wrap:break-word}
td:first-child,th:first-child {text-align:left; width:21%}
ol {padding-left:1.15em}
li {margin:.55em 0}
@media (prefers-color-scheme:dark) {
  body {color:#f8efdb; background:#102729}
  a,.label,.lead,.caption,figcaption {color:#f2c688}
}
"""

def name(n):
    return f'p{n:03}.xhtml'

def doc(title,body,style=''):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><title>{esc(title)}</title><link rel="stylesheet" type="text/css" href="book.css"/></head>
<body{style}>{body}</body></html>'''

def para(text,style=''):
    attr=f' class="{style}"' if style else ''
    return ''.join(f'<p{attr}>{esc(p)}</p>' for p in text.split('\\n'))

def jump(n,text):
    return f'<a href="{name(int(n))}">{esc(text)}</a>'

def row(n,text,detail=''):
    return '<div class="item">'+jump(n,f'{int(n):03}  {text}')+(para(detail) if detail else '')+'</div>'

def source(url,text):
    return f'<p class="source"><a href="{esc(url)}">{esc(text)}</a></p>'

def reference(page):
    return next(a.get_object()['/A']['/URI'] for a in page['/Annots'] if '/URI' in a.get_object().get('/A',{}))

def render(b,folder):
    # Two pixels per print point. Retain legible axis labels at full zoom.
    def region(first,last,x,y,w,h,odd=False):
        args=['pdftoppm','-png','-r','144','-f',str(first),'-l',str(last)]
        if odd:args.append('-o')
        for flag,v in zip(('-x','-y','-W','-H'),(x,y,w,h)):
            args.extend([flag,str(2*v)])
        run([*args,b.file,str(folder/'print')],check=True)
    region(1,1,0,0,600,800)
    region(541,541,0,0,600,800)
    for n in b.evidence_text:region(n,n,0,0,600,390)
    region(110,115,40,110,520,356)
    region(215,309,46,154,508,247,True)
    for i in [169,173,175,177,190]:
        h=319 if b.ratio[b.chron[i-118][2]]>1.45 else 350
        region(i,i,0,124 if (i-118)%3==0 else 0,600,h)

def chart(b,n):
    i=(n-215)//2
    _,_,ref,kind,ab,src,dst,_,_=b.cab[i]
    how,desc,inp,out,units=model(i,kind,*map(float,ab.split(',')))
    header=(f'<tr><th scope="col">Step</th><th scope="col">{esc(src)} ({units[0]})</th>'
            f'<th scope="col">{esc(dst)} ({units[1]})</th></tr>')
    data=''.join(f'<tr><th scope="row">{j*25}%</th><td>{inp(j/4):.4g}</td><td>{out(j/4):.4g}</td></tr>' for j in range(5))
    return ('<h2>'+esc(b.notes[i][1])+'</h2>'+para(b.notes[i][0])
            +para(how+'  /  Ideal motion','label')+para(desc)
            +figure(f'print{n}',f'{dst} as the movement progresses. Measurements follow in the table.',
                    'Blue-green shows the start. Gold shows the position a quarter of the way through.')
            +f'<table><thead>{header}</thead><tbody>{data}</tbody></table>'
            +row(n-1,'View the invention')+source(reference(b.out.pages[n-1]),'Brass & Bone  /  Related study, p. '+ref))

def figure(code,alt,caption='',portrait=False):
    style=' class="portrait"' if portrait else ''
    label=f'<figcaption>{esc(caption)}</figcaption>' if caption else ''
    return f'<figure{style}><img src="art/{code}.jpg" alt="{esc(alt)}"/>{label}</figure>'

def art_block(b,n):
    title=b.headings[n]
    if n in (169,173,175,177,190):
        return figure(f'print{n}',b.chron[n-118][5])
    if n==207:
        return figure('57','The green pillar with a dial, tap and brass bowl.','The fountain',True)+figure('o207','The market bench at Old Chimes.','The tap in the street')
    if n==203:
        return figure('o203','The mechanism at rest.','At rest')+figure('o203b','The mechanism as it strikes.','At impact')
    if 310<=n<490 and n%2==0:
        return figure(b.used[n][0],b.names[n])
    result=''
    for j,k in enumerate(b.used.get(n,[])):
        alt=b.chron[n-118][5] if 118<=n<=213 else title
        if len(b.used[n])>1:alt+=f' · View {j+1}'
        result+=figure(k,alt,'',b.ratio[k]<.82 and not 310<=n<=489)
    return result

def section_list(parts):
    return ''.join(row(n,t) for part in parts for n,t in part.items())

def page(b,n):
    title=b.headings[n]
    flow=b.flow[n]
    runs=b.captions_by_page[n]
    def line(y):
        return next(s for y0,s in runs if abs(y-y0)<.01)
    def label(t):
        return para(' '.join(t.split()),'label')
    def body():
        return ''.join(map(para,flow))
    def head(text=title,technical=None):
        term=technical if technical is not None else b.terms.get(n)
        return f'<h1>{esc(text)}</h1>'+(para(term,'lead') if term else '')
    def art():
        return art_block(b,n)
    if n==1:
        return f'<a href="{name(2)}"><img src="art/print1.jpg" alt="Torrid · The Last Storm · Volume I"/></a>'
    if n==2:
        return (head()+art()+para(flow[0])+row(517,'A first visit to Vey in eight pages')
                +para('Start anywhere. Pages 39–45 give seven possible endings. “Proposal” marks a possible addition to Vey. The numbers in this edition match the illustrated book. Use Contents to choose a chapter.'))
    if n==3:
        opening=''.join(row(p,b.pages[p],line(157+i*66)) for i,p in enumerate([5,19,39,46,69,98,110,116]))
        return head()+opening+row(117,'Nine illustrated stories')+row(501,'Government steam')+row(509,'Eight historical machines')+row(517,'City guide')+row(525,'Steam inventions')+row(537,'Glossary')+row(541,'Sages of the Abyss')
    if n in (4,500):
        a,z=(604,692) if n==4 else (560,616)
        text=' '.join(t for y,t in runs if a<=y<=z)
        after='' if n==4 else para(line(678),'lead')
        return art()+label('The night Vey’s clock stopped the rain' if n==4 else title)+para(text,'caption')+after
    if 5<=n<=109:
        return label(runs[0][1])+head()+art()+body()+para(b.items[n-5][3],'lead' if n>=69 else 'source')
    if 110<=n<=115:
        tags=', '.join(t for y,t in runs if 110<=y<466)
        return (label('Proposed city plan')+head()+figure('print'+str(n),tags,line(489))+body()
                +source(reference(b.out.pages[n-1]),line(730)))
    if n==116:
        return (head()+body()+'<h2>The archive</h2>'+section_list(b.parts[:1])+'<h2>The cabinet</h2>'
                +section_list(b.parts[1:2])+row(117,'Nine illustrated stories and index'))
    if n==117:
        return head()+body()+section_list(b.parts[2:])+row(116,'The archive and cabinet')
    if 118<=n<=213:
        _,_,_,_,ref,subject=b.chron[n-118]
        return (label('Archive  /  Interpretation')+head()+art()+body()
                +para('Art  /  '+subject,'source')+para(b.source_name(ref),'source'))
    if 214<=n<=309:
        if n%2:
            return label('How it moves')+head(b.names[n-1],b.terms[n-1])+chart(b,n)
        return label('The cabinet  /  Proposal')+head()+art()+body()+row(n+1,b.notes[(n-214)//2][1])
    if 310<=n<=489:
        i=(n-310)//2
        part,scene,quote,story=b.stories[i]
        intro=label(f'Proposed tale {i//10+1}  /  {part}  ·  {i%10+1} of 10')
        if not n%2:
            return (intro+art()+f'<a class="scene" href="{name(n+1)}">'+para(flow[0],'caption')
                    +f'<span class="read">{n+1}  {esc(scene)}</span></a>')
        target=int(line(724).split()[-1])
        return (intro+head(scene,b.terms.get(n-1,''))+'<blockquote>'+para(quote)+'</blockquote>'+para(story)
                +label('The machine in this story')+row(target,b.names[target])+row(n-1,'View the illustration'))
    if 490<=n<=497:
        _,targets,*p=b.read('routes')[n-490]
        return head()+''.join(row(t,s) for t,s in zip(targets.split(','),p))
    if n==498:
        entries=[r.rsplit(' ',1) for r in sorted(b.idx)]
        return head()+''.join(row(p,t) for t,p in entries)
    if n==499:
        return head()+art()+''.join(label(line(382+i*117))+para(t) for i,t in enumerate(flow))
    if 501<=n<=508:
        _,_,memo,dest=b.read('vespers')[n-501]
        if n==501:
            onward=''.join('<div class="item">'+jump(p,caption.capitalize())+'</div>'
                           for p,caption in [(502,memo),(509,dest)])
        else:
            category,caption=memo.split('/')
            onward=row(dest,category.strip().capitalize()+' / '+caption.strip())
        return label('Vespers  /  '+('The night shift  /  Proposal' if n==508 else 'Government steam'))+head()+art()+body()+onward
    if 509<=n<=516:
        _,_,history,story,museum,url=b.read('engines')[n-509]
        return (label('History')+head()+art()+para(history)+label('In Vey  /  Fiction')
                +para(story)+source(url,museum))
    if 517<=n<=524:
        links=b.read('reader')[n-517][2:]
        return label(f'Vey  /  Reader’s guide  ·  {n-516} of 8')+head()+body()+''.join(row(p,b.names[int(p)]) for p in links)
    if 525<=n<=534:
        _,term,_,dest=b.read('inventions')[n-525]
        return label('Proposed invention')+head(title,term)+art()+body()+row(dest,b.names[int(dest)])
    if n in (535,536):
        html=label(f'One species  /  Eight designs  ·  {n-534} of 2')+head('Choir Shad Design Studies')+para(flow[0])
        for k in range((n-535)*4,(n-534)*4):
            t,s=b.studies[k]
            html+=f'<section><h2>{esc(t)}</h2>'+figure('v'+str(154+k),t)+para(s)+'</section>'
        return html+row(502,b.names[502])
    if n>=541:
        k,kind,title,term,story,alt=b.abyss[n]
        if n==541:
            return label(story)+head()+figure(k,alt)+row(542,b.headings[542])
        artkey=f'print{n}' if k=='paper' else k
        result=label(b.a_parts.get(b.a_division(n),'A story at Net Wharf'))+head(title,term)
        result+=figure(artkey,alt,'',kind=='portrait')+body()
        if n==542:
            result+=''.join(row(p,t) for p,t in b.a_parts.items())
        if n in b.a_related:
            dest=b.a_related[n]
            result+=row(dest,b.headings[dest])
        if n in b.a_ballot:
            result+=row(*b.a_ballot[n])
        if n in b.evidence_text:
            result+='<aside><h2>On the drawing</h2>' if n in (581,591,593,598) else '<aside><h2>On the document</h2>'
            result+=''.join(map(para,b.evidence_text[n]))+'</aside>'
        return result
    assert 537<=n<=540
    return head()+''.join(row(t,word,s) for word,t,s in b.read('glossary')[(n-537)*7+1:(n-536)*7])

def wrap(b,n,chapter=False):
    title=b.headings[n]
    marker=f'<span epub:type="pagebreak" role="doc-pagebreak" id="page{n}" title="{n}" aria-label="{n}"></span>'
    if n==1:return doc(title,marker+page(b,1),' class="cover"')
    if n==541 and chapter:
        cover=f'<a href="{name(542)}"><img src="art/print541.jpg" alt="Torrid · Sages of the Abyss. {esc(b.abyss[n][4])}. {esc(b.abyss[n][-1])}"/></a>'
        return doc(title,marker+cover,' class="cover"')
    home=542 if n>=541 else 116 if 118<=n<310 else 117 if 310<=n<=497 else 517 if n>=517 else 501 if n>501 else 3
    home_text={542:'Sages of the Abyss',3:'Contents',116:'Archive and cabinet',117:'Nine tales',517:'City guide',501:'Government steam'}
    back=jump(home,home_text[home]) if home!=n else jump(3,'Contents') if n!=3 else jump(2,'Introduction')
    if n==542:back=jump(541,b.a_volume) if chapter else jump(3,'Contents')
    top=f'<header><span class="headerno">{n:03}</span>{back}</header>'
    nav=[(3,'Contents'),(517,'Guide'),(537,'Terms')]
    if n<600:nav.append((n+1,'Next'))
    if 537<=n<=540:nav=[(3,'Contents'),(517,'Guide'),(537,'Auction'),(538,'City life'),(539,'Steam'),(540,'Machines'),(541,'Sages of the Abyss')]
    if n>=541:
        nav=[] if chapter else [(3,'Contents')]
        if n>541:nav.append((n-1,'Previous'))
        nav.append((542,'In this chapter'))
        if n<600 and n!=541:nav.append((n+1,'Next'))
    bottom='<footer>'+''.join(jump(i,t) for i,t in nav if i!=n)+'</footer>'
    return doc(title,marker+top+'<main>'+page(b,n)+'</main>'+bottom)

def navigation(b,chapter=False):
    sections={1:'Torrid · The Last Storm',**b.pages,500:'Homeward'}
    sections.update({3:'Contents',4:'The night Vey’s clock stopped the rain'})
    if chapter:sections={p:t for p,t in sections.items() if p>=541}
    title='Torrid · '+(b.a_volume if chapter else 'The Last Storm')
    starts=sorted(sections)
    toc=''
    for a,z in zip(starts,starts[1:]+[601]):
        sub=''
        if a>=5 and z-a>1:
            for n in range(a,z):
                if 214<=n<490 and n%2:continue
                entry=b.names.get(n,b.headings[n])
                sub+='<li>'+jump(n,f'{n:03}  {entry}')+'</li>'
        toc+='<li>'+jump(a,f'{a:03}  {sections[a]}')+('<ol>'+sub+'</ol>' if sub else '')+'</li>'
    plist=''.join(f'<li><a href="{name(n)}#page{n}">{n}</a></li>' for n in range(starts[0],601))
    return doc('Contents','<nav epub:type="toc" id="toc"><h1>'+esc(title)+'</h1><ol>'+toc
               +'</ol></nav><nav epub:type="page-list" hidden="hidden"><h2>Print pages</h2><ol>'+plist+'</ol></nav>')

def package(files):
    first=1 if name(1) in files else 541
    if first==1:
        uuid='8f7f7625-c318-4d98-8e06-337b06763f2b'
        volume='The Last Storm'
        description='An illustrated guide to Vey, its last rain and the people who need it. Reflowable edition keyed to the 600 print pages.'
    else:
        uuid='0269fe32-be72-416f-82e4-6f3457fa7041'
        volume='Sages of the Abyss'
        description='The railway gives a house of sixteen people one seat. A blind upholsterer forced to advise the president of Vey makes sure the president sits in it. An illustrated story from The Last Storm, pages 541–600.'
    items=[]
    for path in files:
        media={'css':'text/css','xhtml':'application/xhtml+xml','jpg':'image/jpeg'}[path.split('.')[-1]]
        code=Path(path).stem
        props={'nav.xhtml':' properties="nav"',f'art/print{first}.jpg':' properties="cover-image"'}.get(path,'')
        items.append(f'<item id="i{code}" href="{path}" media-type="{media}"{props}/>')
    spine=''.join(f'<itemref idref="ip{i:03}"/>' for i in range(first,601))
    return f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:identifier id="bookid">urn:uuid:{uuid}</dc:identifier>
  <dc:language>en</dc:language>
  <dc:title>Torrid · {volume}</dc:title>
  <dc:creator>Torrid World and Design Archive</dc:creator>
  <dc:description>{description}</dc:description>
  <meta property="dcterms:modified">2026-12-22T00:01:00Z</meta>
</metadata>
<manifest>{''.join(items)}</manifest>
<spine>{spine}</spine>
</package>'''

CONTAINER='''<?xml version="1.0" encoding="utf-8"?>
<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
<rootfiles><rootfile full-path="EPUB/book.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>'''

def check(files,b):
    referenced=set()
    links=0
    for path,content in files.items():
        if not path.endswith('.xhtml'):continue
        xml=ET.fromstring(content)
        if path!='nav.xhtml':
            n=int(path[1:4])
            visible=' '.join(' '.join(xml.itertext()).split())
            if n==541:visible+=' '+xml.find('.//{*}img').get('alt')
            assert xml.find(f'.//*[@id="page{n}"]') is not None
            for ix,p in enumerate(b.flow[n]):
                if n==2 and ix==1:continue   # instructions are specific to each format
                assert ' '.join(p.replace('\\n',' ').split()) in visible,(n,p)
        for a in xml.iter():
            if 'src' in a.attrib:
                assert a.get('src') in files,(path,a.get('src'))
                referenced.add(a.get('src'))
            if 'href' in a.attrib:
                target,_,frag=a.get('href').partition('#')
                if target.startswith(('https://','http://')):continue
                assert target in files,(path,target)
                if frag:assert f'id="{frag}"' in files[target],(path,target,frag)
                links+=target.endswith('.xhtml')
    assert referenced=={k for k in files if k.endswith('.jpg')}
    manifest=ET.fromstring(package(files))
    assert len({el.get('id') for el in manifest.findall('.//{*}item')})==len(files)
    print('EPUB',len(referenced),'art and diagram files,',links,'internal links,',sum(path.startswith('p') and path.endswith('.xhtml') for path in files),'print pages')

def write_book(path,files):
    with ZipFile(path,'w') as book:
        def add(fn,data,mode=ZIP_DEFLATED):
            info=ZipInfo(fn,(2026,12,22,0,1,0))
            book.writestr(info,data,compress_type=mode)
        add('mimetype','application/epub+zip',ZIP_STORED)
        add('META-INF/container.xml',CONTAINER)
        add('EPUB/book.opf',package(files))
        for key,data in files.items():
            add('EPUB/'+key,data,ZIP_STORED if key.endswith('.jpg') else ZIP_DEFLATED)
    with ZipFile(path) as archive:
        assert archive.testzip() is None
    print(path,path.stat().st_size)

def compose(b,chapter=False):
    files={'nav.xhtml':navigation(b,chapter),'book.css':CSS}
    ids=set()
    for n in range(541 if chapter else 1,601):
        html=wrap(b,n,chapter)
        files[name(n)]=html
        for img in ET.fromstring(html).findall('.//{*}img'):
            ids.add(Path(img.get('src')).stem)
    return files,ids

def publish(b):
    files,ids=compose(b)
    chapter,part=compose(b,True)
    with TemporaryDirectory() as temp:
        root=Path(temp)
        render(b,root)
        rasters={f'print{int(p.stem.split("-")[1])}':p for p in root.glob('print-*.png')}
        for key in sorted(ids|part):
            printed=key.startswith('print')
            path=rasters[key] if printed else b.art[key]
            buf=BytesIO()
            with Image.open(path) as src:
                im=src.convert('RGB')
                if not printed:im.thumbnail((1000,1240),Image.Resampling.LANCZOS)
                im.save(buf,'JPEG',quality=91 if printed else 81,subsampling=0 if printed else 2,optimize=True)
            if key in ids:files[f'art/{key}.jpg']=buf.getvalue()
            if key in part:chapter[f'art/{key}.jpg']=buf.getvalue()
    check(chapter,b)
    write_book(Path('Sages-of-the-Abyss.epub'),chapter)
    check(files,b)
    write_book(Path(b.file).with_suffix('.epub'),files)
