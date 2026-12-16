"""Publish the offline Vey companion. Read-only inputs apart from Docs/Vey.html."""
from pathlib import Path
import base64
from html import escape
import json
import re
import struct
import subprocess

from bs4 import BeautifulSoup
import mistune

from movies import ROOT, executable, frame_count

DATA = ROOT/'Content'
BOOK = ROOT/'Docs'/'Vey.md'
FF = str(executable())
render = mistune.create_markdown(escape=True, plugins=['table'])
text = BOOK.read_text(encoding='utf-8-sig')
sections = re.split(r'^## (.+)$', text, flags=re.M)
assert len(sections) == 23
heads = sections[1::2]
city = json.loads((DATA/'Models/Streets.json').read_text(encoding='utf-8-sig'))
houses = json.loads((DATA/'Story/wards.json').read_text(encoding='utf8'))['nodes']
residents = json.loads((DATA/'Models/Rounds.json').read_text(encoding='utf-8-sig'))['rounds']
discoveries = json.loads((DATA/'Story/upstairs.json').read_text(encoding='utf-8-sig'))['nodes']
assert len(residents)==22 and len(city['upper'])==19
assert all(room['name'] in text for room in city['upper'])
lines = {}
for story in ('story','undercroft','neighbors'):
    lines.update(json.loads((DATA/'Story'/f'{story}.json').read_text(encoding='utf-8-sig'))['nodes'])


def inline(data, mime):
    return f'data:{mime};base64,'+base64.b64encode(data).decode('ascii')


lanes={
    'High Ward':(1,'Splint Lane, looking under the attendants’ gallery.'),
    'Low Gardens':(2,'Pollen Cut, with the lamp trellis above the paving.'),
    'Brassworks':(3,'Pin Alley, with the wheel that kept time for the apprentices.'),
    'Dyers’ Close':(4,'Pip’s Passage, below the school’s drying rails.'),
    'Pilots’ Row':(5,'Linn Lane, with the ribs of Change Here overhead.'),
    'Salt Court':(6,'Notary’s Cut, where a single fare still tips the scales.')
}

def lane_view(name):
    i,caption=lanes[name]
    jpeg=subprocess.check_output([FF,'-loglevel','error','-i',str(ROOT/f'Previews/Lane{i}.png'),
                                  '-frames:v','1','-q:v','2','-f','mjpeg','-'])
    view=inline(jpeg,'image/jpeg')
    return f'<figure><img loading="lazy" width="900" height="704" src="{view}" alt="{escape(caption)}"><figcaption class="caption">{escape(caption)} &nbsp; · &nbsp; Blender study</figcaption></figure>'

def illustration(name, number=72):
    # Embed the same individual JPEG frames that play in the game.
    with (DATA/'Film'/(name+'.reel')).open('rb') as f:
        count = frame_count(f)
        assert 0 <= number < count
        f.seek(-(count+1-number)*4, 2)
        first,last = struct.unpack('<II', f.read(8))
        f.seek(first)
        pic = f.read(last-first)
        assert pic.startswith(b'\xff\xd8') and pic.endswith(b'\xff\xd9')
        return inline(pic, 'image/jpeg')


def number(id):
    return f'{int(id[-2:])+1:02d}'


def slug(title):
    return re.sub('[^a-z0-9]+','-',title.lower()).strip('-')


def street_map():
    """Use the exported house centres and district names so the map tracks the level."""
    assert len(city['homes']) == len(houses) == 18
    svg = ['<svg class="plan" viewBox="0 0 740 974" aria-labelledby="plan-title" role="group">',
           '<title id="plan-title">Six wards of Vey. Choose any of eighteen houses to read the record inside.</title>',
           '<g text-anchor="middle">',
           '<path d="M370 48V927 M18 193H722 M18 481H722 M18 769H722" stroke="#745d3f" stroke-width="1"/>',
           '<text x="370" y="29" class="district">Clock monument</text>',
           '<text x="370" y="958" class="district">Exchange landing</text>']
    for j, street in enumerate(['Hospital Reach','Shuttle Row','Fare Street']):
        y = 193+j*288
        svg.append(f'<rect x="275" y="{y-14}" width="190" height="28" fill="#111718"/>')
        svg.append(f'<text x="370" y="{y+6}" class="street">{street}</text>')
    for y in (337,625):
        svg.append(f'<text class="street" transform="translate(376 {y}) rotate(-90)">Bell Street</text>')
    for i, district in enumerate(city['districts']):
        x = 182 if i%2 == 0 else 558
        y = 66+(i//2)*288
        svg.append(f'<text x="{x}" y="{y}" class="district">{escape(district)}</text>')
    for house in city['homes']:
        id, name = house['id'], house['name']
        assert name == houses[id]['speaker']
        x,y = house['center']
        x,y = 370+9*x,481-9*y
        title = escape(name)
        words = name.split(' ')
        svg.append(f'<a href="#{id}" aria-label="{title}"><title>{title}</title><g transform="translate({x:g} {y:g})">')
        svg.append('<rect x="-65" y="-40" width="130" height="85" fill="transparent"/>')
        svg.append('<circle r="12" cy="-23" fill="none" stroke="#83bbce"/>')
        svg.append(f'<text y="-18" class="address">{number(id)}</text>')
        rows = [' '.join(words[:-1]), words[-1]]
        if len(words) > 2:
            rows = [words[0], ' '.join(words[1:])]
        for j,row in enumerate(rows):
            svg.append(f'<text y="{11+20*j}">{escape(row)}</text>')
        svg.append('</g></a>')
    return ''.join(svg)+'''</g></svg><p class="caption">North is at the top. Select a house for its street record and the objects found upstairs. The positions follow the streets in the game.</p>'''


def records(name):
    if name not in city['districts']:
        return ''
    start = city['districts'].index(name)*3
    out = ['<div class="records">']
    for j in range(start,start+3):
        id = f'ward{j:02d}'
        entry = houses[id]
        assert entry['choices'][0]['set'] == [f'read{j:02d}']
        out.append(f'<details id="{id}"><summary><span>{number(id)}</span> {escape(entry["speaker"])}</summary>')
        out.append(f'<blockquote>{escape(entry["text"])}</blockquote>')
        for room in sorted((r for r in city['upper'] if r['home']==j), key=lambda r:r['level']):
            item = discoveries[room['id']]
            out.append(f'<div class="folio">Floor {room["level"]} · {escape(room["name"])}</div>')
            out.append(f'<blockquote><strong>{escape(item["speaker"])}</strong><br>{escape(item["text"])}</blockquote>')
        out.append('</details>')
    return ''.join(out)+'</div>'


voices = {'Iona, auctioneer':'bite', 'Sef Linn, canal rigger':'gardens',
          'Dr. Mara, fever ward':'beds', 'The Keeper':'cis_hands'}


def with_neighbours(copy):
    # The printed directory remains readable without audio. Each row offers
    # the first line a visitor hears when approaching this resident.
    table=BeautifulSoup(render(copy),'html.parser')
    entries=table.select('tbody tr')
    assert len(entries)==len(residents)
    names={}
    for i,person in enumerate(residents):
        key=f'neighbor{i:02}'
        assert lines[key]['speaker'].split('/')[0].strip()==person['name'], key
        names[person['name']]=key
    for row in entries:
        cells=row.select('td')
        person=cells[1].get_text().split(',')[0].strip()
        voices[person]=names.pop(person)
        clip=BeautifulSoup(sample(person),'html.parser')
        toggle=table.new_tag('details',attrs={'class':'listen'})
        title=table.new_tag('summary')
        title.string='Hear '+person
        toggle.append(title)
        toggle.append(clip.audio)
        toggle.append(clip.blockquote)
        cells[-1].append(toggle)
    assert not names
    return str(table)


def sample(name):
    if name not in voices:
        return ''
    node = voices[name]
    clip = DATA/'AudioSource'/f'VO_{node}.wav'
    mp3 = subprocess.check_output([FF,'-loglevel','error','-i',str(clip),'-ac','1',
                                   '-b:a','96k','-map_metadata','-1','-f','mp3','-'])
    assert len(mp3) > 12000
    return f'''<div class="voice"><div class="caption">Voice of {escape(lines[node]['speaker'])}</div>
    <audio preload="none" controls aria-label="{escape(name)}" src="{inline(mp3,'audio/mpeg')}"></audio>
    <details><summary>Transcript</summary><blockquote>{escape(lines[node]['text'])}</blockquote></details></div>'''


style = '''
:root{color-scheme:dark;--ink:#eee5d6;--muted:#bcb5a7;--gold:#dfb477;--blue:#95c8dc;
--paper:#101415;--line:#3b4141;scroll-padding-top:5rem}
*{box-sizing:border-box}
body{background:var(--paper);color:var(--ink);font:23px/1.52 Reader,Georgia,serif;margin:0}
::selection{color:#fff;background:#325a6a}
a{color:inherit;text-decoration:none}
a:hover,summary:hover,a:focus-visible,summary:focus-visible{color:var(--blue)}
a:focus-visible,summary:focus-visible{outline:1px solid var(--blue);outline-offset:4px}
header,.caption,summary,nav,.num,footer,th,.folio{font:500 15px/1.45 Index,system-ui,sans-serif}
header,footer{display:flex;justify-content:space-between;padding:1.1rem 5vw;gap:2rem;align-items:center}
header{position:sticky;top:0;z-index:3;background:var(--paper);border-bottom:1px solid var(--line)}
header a:first-child,footer a{color:var(--gold);letter-spacing:.14em}
header a:last-child{color:var(--muted)}
.cover{display:grid;align-items:end;position:relative;min-height:clamp(450px,56vh,740px);background:black;isolation:isolate}
.cover img{position:absolute;inset:0;z-index:-2;height:100%;width:100%;object-fit:cover;object-position:50% 47%}
.cover:before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(to top,#090c0ed9,transparent 75%),linear-gradient(90deg,#050a0b8f,transparent 67%)}
.cover div{padding:5vw 9vw}
.cover h1{margin:0;font:500 clamp(110px,14vw,210px)/1 Display,Georgia,serif;letter-spacing:-.04em}
.cover p{font:400 clamp(25px,3.2vw,48px)/1.1 Reader,Georgia,serif;margin:.65rem 0 0}
main{display:grid;grid-template-columns:minmax(215px,280px) minmax(0,790px);gap:6vw;max-width:1340px;padding:0 5vw 5rem;margin:auto}
nav{align-self:start;position:sticky;top:5rem;max-height:calc(100vh - 6rem);overflow:auto;padding:.75rem .45rem 1.5rem 0}
nav p,.num,.folio{color:var(--gold);text-transform:uppercase;font-size:13px;letter-spacing:.17em}
nav ol{margin:1.6rem 0;padding:0;list-style:none}
nav a{display:grid;grid-template-columns:1.8rem auto;gap:.25rem;padding:.55rem .16rem;border-top:1px solid var(--line);color:var(--muted)}
nav span{font-size:13px;font-variant-numeric:tabular-nums;color:var(--gold)}
nav [aria-current]{color:var(--ink);border-top-color:var(--gold)}
.intro{margin:2.1rem 0 4rem;color:var(--muted);font-size:20px}
section{margin-bottom:5rem}
h2{font:500 clamp(38px,5vw,70px)/1.02 Reader,Georgia,serif;letter-spacing:-.033em;margin:.55em 0 1.45rem;text-wrap:balance}
h3{font:500 34px/1.12 Reader,Georgia,serif;margin:2.1rem 0 1.1rem;color:#efca96;text-wrap:balance}
section p{margin:0 0 1.04em}
article{min-width:0}
strong{font-weight:570}
strong,summary{color:#f6d39f}
li{margin-bottom:.7rem}nav li{margin:0}
figure{margin:1.7rem 0 2.5rem}
figure img{width:100%;height:auto;display:block}
.caption{color:var(--muted);margin:.65rem 0}
.num{border-top:1px solid var(--line);padding-top:1.2rem}
table{width:100%;border-collapse:collapse;margin:1.75rem 0 2.25rem;font:18px/1.47 Index,system-ui,sans-serif}
th{color:var(--gold)}
th,td{padding:.75rem .8rem .75rem 0;text-align:left;border-bottom:1px solid var(--line);vertical-align:top;hyphens:auto}
td:first-child{color:#efca96;min-width:18%}
summary{font-size:18px;padding:.72rem .32rem;cursor:pointer}
summary span{color:var(--blue);font-variant-numeric:tabular-nums;margin:0 .6rem}
.records{margin:1rem 0 3rem}
details{border-top:1px solid var(--line)}
details:target{border-color:var(--blue)}
blockquote{color:#ddd5c5;margin:.45rem 0 1.5rem 1.35rem;line-height:1.44}
.voice{margin:1.4rem 0 3rem}
.listen{margin:.6rem 0 0;border:none}
.listen summary{padding:0;font-family:Index,sans-serif;font-size:15px;color:var(--blue)}
.listen audio{width:min(18rem,100%);height:34px}
.listen blockquote{margin:0 0 1rem;padding:.2rem 0 0 .75rem;line-height:1.35;font-size:19px}
.voice .caption{text-transform:uppercase;letter-spacing:.15em;color:var(--blue)}
audio{display:block;max-width:100%;width:27rem;margin:.6rem 0 .95rem}
.voice details{border-top:none}
.voice summary{padding:0;font-size:15px;color:var(--muted)}
.plan{display:block;width:100%;background:#111718;fill:var(--ink);font:18px Reader,Georgia,serif}
.plan .district{font-size:23px;fill:var(--gold)}
.plan .street,.plan .address{font:16px Index,system-ui,sans-serif;fill:var(--muted)}
.plan .address{font-size:13px;fill:var(--blue)}
.plan a:hover,.plan a:focus{fill:var(--blue)}
.plan a:hover circle,.plan a:focus circle{stroke-width:3}
footer{border-top:1px solid var(--line);color:var(--muted)}
@media(max-width:900px){
body{font-size:21px}main{display:block;padding:0 5vw 3rem}
nav{position:static;max-height:none;overflow:visible}nav ol{columns:2;column-gap:1.25rem;margin-bottom:0}
nav li{break-inside:avoid}nav a{grid-template-columns:1.45rem auto;font-size:14px}
nav .caption{display:none}.intro{margin:1rem 0 3rem}
header,footer{font-size:12px;gap:.6rem}h3{font-size:29px}
table{font-size:15px}td,th{padding:.6rem .4rem .6rem 0}
.cover{min-height:360px}.cover div{padding-bottom:2rem}.cover h1{font-size:100px}
.plan{width:110%;margin-left:-5%}.plan text{font-size:19px}}
@media print{
:root{color-scheme:light;--ink:#181818;--paper:white;--muted:#464646;--gold:#754c25;--blue:#195557;--line:#bcbcbc}
header,footer,nav,audio{display:none}body{font-size:13pt}main{display:block;padding:0}
.cover{min-height:200pt;color:white;print-color-adjust:exact}
.cover h1{font-size:76pt}.cover p{font-size:25pt}
h2{font-size:35pt}h3{font-size:20pt}h2,h3{break-after:avoid}
h3,strong,summary,td:first-child,blockquote{color:#36291a}
figure,table,tr,details,.plan{break-inside:avoid}
table{font-size:10pt}section{break-before:page;margin:0}
.plan{max-height:79vh;background:white;fill:#141414}
.plan rect:not([fill="transparent"]){fill:white}}
'''
for style_name,font in [('Reader','crimsonpro'),('Display','cinzel'),('Index','ExchangeSans')]:
    uri = inline((DATA/'Story'/f'{font}.ttf').read_bytes(),'font/ttf')
    style += f"@font-face{{font-family:{style_name};src:url('{uri}') format('truetype');font-display:swap}}"

plates = {
    1:('Horse',72,'A return fare on its chain. The missing leg marks the way home.'),
    2:('Ferry',93,'The Little Mercy, nine metres above the bed of the canal.'),
    3:('Storm',54,'The orrery at the Exchange. A brass spindle directs the charge.'),
    5:('Herald',80,'The clockwork heron over the Dry Quay.'),
    6:('Heart',100,'The iris above the Keeper’s crossing.'),
    9:('Childhood',88,'A turning tide. The crossing remembered from the other bank.'),
    10:('Watch',72,'The Long Watch. A cup for every resident until the next eclipse.'),
    11:('Roots',136,'The old cistern, nine winters after the lower sluice opened.'),
}
nav = ''.join(f'<li><a href="#{slug(t)}"><span>{i:02d}</span>{escape(t)}</a></li>'
              for i,t in enumerate(heads,1))
intro = render(sections[0].strip().split('\n\n',2)[2])
doc = [f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vey · The city that sold the rain</title><style>{style}</style></head>
<body id="top"><header><a href="#top">TORRID &nbsp; / &nbsp; THE LAST RAIN</a><a href="#contents">Contents ↑</a></header>
<div class="cover"><img src="{illustration('City',123)}" alt="The clock over the rooftops of Vey, at the beginning of the eclipse.">
<div><h1>Vey</h1><p>The city that sold the rain</p></div></div>
<main><nav id="contents" aria-label="Contents"><p>City archive &nbsp; / &nbsp; Vey</p><ol>{nav}</ol>
<div class="caption">Includes all seven endings</div></nav>
<article><div class="intro">{intro}</div>''']
for number_,(head,body) in enumerate(zip(heads,sections[2::2]),1):
    doc.append(f'<section id="{slug(head)}"><div class="num">Chapter &nbsp; {number_:02d} &nbsp; / &nbsp; 11</div><h2>{escape(head)}</h2>')
    if number_ in plates:
        movie,frame,caption = plates[number_]
        doc.append(f'<figure><img loading="lazy" width="1920" height="1080" alt="{escape(caption)}" src="{illustration(movie,frame)}"><figcaption class="caption">{escape(caption)}</figcaption></figure>')
    subsections = re.split(r'^### (.+)$',body,flags=re.M)
    doc.append(render(subsections[0]))
    if number_ == 4:
        doc.append(street_map())
    for name,copy in zip(subsections[1::2],subsections[2::2]):
        doc.append(f'<h3 id="{slug(name)}">{escape(name)}</h3>')
        if number_ == 4 and name in lanes:
            start,copy=copy.strip().split('\n\n',1)
            doc.extend([render(start),lane_view(name)])
        doc.extend([with_neighbours(copy) if name.startswith('Appendix') else render(copy),records(name),sample(name)])
    doc.append('</section>')
doc.append('''</article></main><footer><span>Vey &nbsp; / &nbsp; The city that sold the rain</span>
<a href="#top">Return to cover ↑</a></footer>
<script>
const current = () => {
  const place = document.getElementById(location.hash.slice(1));
  if (place && place.matches('details')) {
    place.open = true;
    place.scrollIntoView({block:'center'});
  }
};
window.addEventListener('hashchange',current);
current();
document.addEventListener('play', event => {
  for(const player of document.querySelectorAll('audio'))
    if(player !== event.target) player.pause();
},true);
const parts = Array.from(document.querySelectorAll('article section'));
const links = Array.from(document.querySelectorAll('nav a'));
function position(){
  let at = 0;
  parts.forEach((p,i) => { if(p.getBoundingClientRect().top < 185) at = i; });
  links.forEach((a,i) => {
    if(at===i) a.setAttribute('aria-current','location');
    else a.removeAttribute('aria-current');
  });
}
window.addEventListener('scroll',position,{passive:true});
position();
</script></body></html>''')
html = ''.join(doc)
tree = BeautifulSoup(html,'html.parser')
ids = [n['id'] for n in tree.find_all(id=True)]
assert len(set(ids)) == len(ids)
assert all(a['href'][1:] in ids for a in tree.select('a[href]'))
assert len(tree.select('section')) == len(heads)
assert len(tree.select('.records details')) == 18
assert len(tree.select('.records .folio')) == len(city['upper'])
assert len(tree.select('svg a')) == 18
assert len(tree.select('audio')) == len(voices) and len(tree.select('.listen blockquote'))==len(residents)
assert all(t['src'].startswith('data:') for t in tree.select('[src]'))
assert len(tree.select('img')) == 1+len(plates)+len(lanes)
BOOK.with_suffix('.html').write_text(html,encoding='utf8')
print('PASS',len(heads),'chapters, 18 linked records,',len(city['upper']),'upper rooms,',len(voices),'character samples with transcripts,',len(plates)+1+len(lanes),'plates.',len(html),'characters')
