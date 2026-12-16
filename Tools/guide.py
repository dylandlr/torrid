"""Publish the spoiler-aware, self-contained player manual. Run from project root."""
import mistune, re, base64, subprocess
from bs4 import BeautifulSoup
from movies import ROOT, executable

docs=ROOT/'Docs'
md=(docs/'FieldGuide.md').read_text(encoding='utf-8-sig')
render=mistune.create_markdown(escape=False,plugins=['table'])
def inline(src,mime):
    return f'data:{mime};base64,'+base64.b64encode(src.read_bytes()).decode('ascii')

def image(path,width):
    jpg=subprocess.check_output([str(executable()),'-loglevel','error','-i',str(ROOT/path),'-frames:v','1',
        '-vf',f'scale={width}:-2:flags=lanczos','-q:v','2','-f','mjpeg','-'])
    return 'data:image/jpeg;base64,'+base64.b64encode(jpg).decode('ascii')

heads=re.split(r'^## (.+)$',md,flags=re.M)
def slug(name):return name.lower().replace(' ','-')
nav=''.join(f'<a href="#{slug(n)}">{n}</a>' for n in heads[1::2])
style="""
*{box-sizing:border-box}
html{background:#0b1719;color:#f3e9ce;scroll-padding-top:86px}
body{margin:0;font:21px/1.52 Reader,Georgia,serif}
a{color:inherit;text-decoration:none}
header,footer,nav,.mark,th,summary,b,.eyebrow{font:600 15px/1.4 Index,Arial,sans-serif}
header,footer{padding:20px 6%;display:flex;justify-content:space-between;color:#eabd7c;letter-spacing:.17em;text-transform:uppercase}
.cover{display:block;width:100%;max-width:1380px;margin:auto;max-height:66vh;object-fit:contain}
nav{padding:0 10px;background:#102326fa;border-block:1px solid #695034;display:flex;gap:0 24px;justify-content:center;flex-wrap:wrap;position:sticky;top:0;z-index:1}
nav a{padding:17px 0;color:#f2c68b;letter-spacing:.04em}
a:hover,a:focus,summary:hover,summary:focus{color:#6fe0ce}
a:focus-visible,summary:focus-visible{outline:2px solid #f2c68b;outline-offset:3px}
code{font:90% Consolas,monospace;overflow-wrap:anywhere}
.intro{font:28px/1.4 Reader,Georgia,serif;text-align:center;max-width:780px;margin:64px auto 56px;padding-inline:25px}
.intro em{display:block;color:#eaba76;font-size:20px;margin-top:18px}
article{max-width:980px;padding:0 34px;margin:auto}
section{border-top:1px solid #745b3b;margin-top:55px;padding-top:32px}
.eyebrow{color:#d7a864;letter-spacing:.18em;font-size:14px}
h2,h3{font:500 clamp(32px,5vw,54px)/1.2 Display,Georgia,serif;margin:12px 0 22px}
h3{font-size:26px;margin-top:38px;color:#f1c88d}
strong{color:#95dfce;font-weight:normal}
table{border-collapse:collapse;width:100%;font:18px/1.42 Index,sans-serif}
tr:nth-child(even){background:#102527}
td,th{padding:11px 16px;border-bottom:1px solid #304343;text-align:left}
th{color:#ebbd79;background:#193234;text-transform:uppercase;letter-spacing:.1em}
li{margin-block:11px;padding-left:8px}li::marker{color:#efbb76}
details{border:1px solid #425252;background:#112324;margin-bottom:10px;padding:0 23px}
details[open]{border-color:#a27e4f}
details[open] summary{color:#f4cb8e;border-bottom:1px solid #4d4637}
summary{cursor:pointer;padding:18px 0;font-size:19px}
details p{margin:16px 0 24px}
figure{margin:38px auto 20px}
figure img{width:100%;display:block;border:1px solid #785e3d}
figcaption{font:16px Index,sans-serif;color:#c5b693;margin-top:10px}
footer{margin-top:65px;border-top:1px solid #695034}
hr{display:none}
@media(max-width:1150px){nav{position:relative;gap:0 18px;padding:9px}nav a{padding:7px 0}}
@media(max-width:755px){header,footer{font-size:11px}article{padding:0 16px}td,th{padding:8px 6px;font-size:15px}body{font-size:19px}summary{font-size:18px}.intro{font-size:23px;margin:35px auto}}
@media print{body,html{color:#222;background:white}nav,.cover{display:none}details:not([open]){display:none}table,tr{break-inside:avoid}}
"""
for name,font in [('Reader','crimsonpro'),('Display','cinzel'),('Index','ExchangeSans')]:
    data=inline(ROOT/f'Content/Story/{font}.ttf','font/ttf')
    style+=f"@font-face{{font-family:{name};src:url({data}) format('truetype')}}"
doc=f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TORRID · A field guide to Vey</title><style>{style}</style>
<header id="top"><span>TORRID</span><span>Field guide &nbsp; / &nbsp; Vey</span></header>
<img class="cover" src="{image('Art/Torrid.png',1584)}" alt="Torrid · The Last Rain. Iona watches an eclipse over Vey.">
<nav aria-label="Field guide contents">{nav}</nav><article>
<div class="intro">{heads[0].splitlines()[4]}<em>{heads[0].splitlines()[6]}</em></div>"""
plates={
'The Six Wards':('Wards','Bell Street. The city lift brings you to the south end of the street. The clock monument stands to the north.'),
'The Ninth Bell':('Bell','The Exchange during the trial. Red bars warn of a dive.'),
'First steps':('Walk','The Exchange. Start at the auction horn to the left of the orrery.'),
'Four views of Vey':('Album','The first glass plate, taken from the entrance to the Exchange.'),
'Discovery tips':('Market','The Dry Quay. The two ramps lead to the upper bridge.'),
'Optional hints':('Vault','The Undercroft. Open a question below to reveal its answer.')}
for i,(name,body) in enumerate(zip(heads[1::2],heads[2::2]),1):
    doc+=f'<section id="{slug(name)}"><div class="eyebrow">VEY &nbsp; / &nbsp; {i:02d}</div><h2>{name}</h2>'
    if name in plates:
        file,caption=plates[name]
        doc+=f'<figure><img loading="lazy" src="{image("Previews/"+file+".png",1232)}" alt="{caption}"><figcaption>{caption}</figcaption></figure>'
    if name=='Endings':doc+='<p>Ending titles follow. Open a title only when you want the route and outcome.</p>'
    content=render(body.strip())
    if name=='The Six Islands':
        for title,test,shot,caption in (
            ('Follow the evening watch','CityTour','Chart2','The People page shows where each resident is working. Select a name to follow them.'),
            ('Drive a cab or pilot a launch','DriverTour','Launch','Approaching City Hall. The white arrow marks your launch. Gold destinations still pay a fare.'),
            ('Spend a fare','CityTour','Counter06','Tea & Dumplings in Saffron Market. Walk up to the lit counter to read the night rota.')):
            heading='<h3>'+title+'</h3>'
            assert heading in content
            picture=image('Saved/TorridQA-'+test+'/Saved/Screenshots/'+shot+'.png',1300)
            content=content.replace(heading,heading+f'<figure><img loading="lazy" src="{picture}" alt="{caption}"><figcaption>{caption}</figcaption></figure>')
    if name=='The Six Wards':
        heading='<h3>Talk to a neighbour</h3>'
        assert heading in content
        example='<figure><img loading="lazy" src="'+image('Previews/WardPeople.png',1300)+'" alt="Della and her current position on the residents map."><figcaption>Della is on her way to Charity Hospital. The gold route starts at the lift.</figcaption></figure>'
        content=content.replace(heading,heading+example)
    doc+=content+'</section>'
doc+='</article><footer><span>The Last Rain</span><a href="#top">Return to the cover ↑</a></footer></html>'
doc=re.sub(r'<h3>(.*?)</h3>',lambda m:'<h3 id="'+slug(m.group(1))+'">'+m.group(1)+'</h3>',doc)
soup=BeautifulSoup(doc,'html.parser')
assert len(soup.select('details > summary'))==md.count('<summary>')
assert len(soup.select('figure img'))==len(plates)+4 and soup.select_one('#the-six-wards figure')
assert len(soup.select('table'))>=3 and not soup.select('details[open]')
assert not any('**' in p.get_text() for p in soup.select('p'))
assert all(soup.find(id=a['href'][1:]) for a in soup.select('a'))
assert all(d.find('p') or d.find('ol') for d in soup.select('details'))
print('Guide checked',len(soup.select('details')),'folded questions',len(soup.select('table')),'tables')
(docs/'FieldGuide.html').write_text(doc,encoding='utf8')
