"""Build a single-file, offline art reader. Run after book.py --epub."""
from base64 import b64encode
from collections import Counter
from io import BytesIO
from json import dumps
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
from warrants import evidence_text, votes

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Sages-Visual-Archive.html"
REFERENCE = [
    (2, "1", "The city of Vey", "City • Film still", 552,
     "A stone clock tower, a brass wheel and oxidised copper domes rise above tiled roofs.",
     "See how the high wheel picks up the light before the street does. At the Weigh House the balance is the first thing you see above the stalls."),
    (43, "13", "The dry canal", "Watch • Film still", 543,
     "Empty bowls cover a dry channel between monumental stone buildings.",
     "Look along the length of the canal. At Ten Rings the same fall in water level becomes the height of a block of flats."),
    (53, "60", "Storm cicada", "Clockwork • Production design", 565,
     "Four pale, veined wings frame the exposed wheels of a red and gold mechanical cicada.",
     "A few moving parts tell you which way the wings open. At Net Wharf a second clockwork animal has to move something much thinner."),
    (62, "57", "Dew fountain", "Hydrostatic dew collector", 207,
     "A gauge sits between two curved pipes on a dark green enamel column. A tap and small basin face the street.",
     "The gauge is high enough to read standing up. The basin clears a shopper’s basket. See how much of the column survives in the square."),
    (207, "o207", "Old Chimes", "Dew fountain • In game", 578,
     "An enamel water column stands on the pavement between two benches in the morning sun.",
     "A green case, a round dial and a small brass fitting identify public equipment across the square. The flood alarm trades the dial for a bell."),
    (502, "v158", "Choir shad", "Earlier creature study", 566,
     "Pits follow the cheek of a silver fish with two hanging sacs. Pale grains float inside both organs.",
     "Check the two different pouch sizes and the uninterrupted line across the flank. The new painting keeps the face blind and brings a window into the larger pouch."),
    (510, "v147", "Boiler feed injector", "Giffard steam jet injector", 549,
     "A bronze injector and a cluster of curved feed pipes stand against the riveted side of a boiler.",
     "Trace the copper pipes to the boiler wall. A keeper working at the same height has to reach the tuning fork that interrupts the extra heat."),
]


def rows(name):
    return [row.split('|') for row in (ROOT/name).read_text(encoding='utf-8-sig').splitlines()]


def art(archive, code):
    data = archive.read(f'EPUB/art/{code}.jpg')
    with Image.open(BytesIO(data)) as source:
        assert source.format == 'JPEG' and max(source.size) >= 700, code
        source.verify()
    return 'data:image/jpeg;base64,' + b64encode(data).decode('ascii')


def create():
    studies = {int(n): (group, int(pair), note) for n, group, pair, note in rows('studies.txt')}
    assert len(studies) == 59
    cards = []
    with ZipFile(ROOT/'Torrid-The-Last-Storm.epub') as archive:
        for fields in rows('abyss.txt'):
            pn, key, layout, title, sub, story, alt = fields
            n = int(pn)
            if n == 600:
                ending = dict(n=n, title=title, story=story.split(r'\n'))
                continue
            group, pair, note = studies[n]
            code = 'a'+key if key.isdigit() else key.removeprefix('w')
            if code == 'paper':
                medium = 'Document'
                assert n in evidence_text
                code = f'print{n}'
            elif code.startswith('b'):
                medium = 'Blender'
            elif code.startswith('a'):
                medium = 'Painting'
            else:
                medium = 'Earlier art'
            cards.append(dict(n=n, key=code, group=group, medium=medium, pair=pair, title=title,
                              sub=sub, note=note, alt=alt, story=[] if n==541 else story.split(r'\n'),
                              transcript=evidence_text.get(n, []), src=art(archive,code)))
        for n, code, title, sub, pair, alt, note in REFERENCE:
            cards.append(dict(n=n, key=code, group='Origins', medium='Earlier art', pair=pair,
                              title=title, sub=sub, note=note, alt=alt, story=[], transcript=[],
                              src=art(archive,code)))
    pages = {c['n'] for c in cards}
    assert pages == set(range(541,600)) | {r[0] for r in REFERENCE}
    assert len(pages) == len(cards) == len(set(c['key'] for c in cards))
    assert all(c['pair'] in pages and c['pair'] != c['n'] for c in cards)
    assert all(c['title'] and c['note'] and c['alt'] for c in cards)
    assert Counter(c['medium'] for c in cards) == dict(Painting=42, Blender=5, Document=9, **{'Earlier art':10})
    assert [c['pair'] for c in cards if c['n'] in (589,597)] == [597,589]
    for card in cards:
        if card['medium'] != 'Document':
            ext = 'webp' if card['key'].startswith('o') else 'jpg'
            path = 'plates/'+card['key']+'.'+ext
            assert (ROOT/path).is_file(), path
            card['file'] = path
    return cards, ending


def workshop():
    # The web reader reuses full-resolution Cycles plates from the local study.
    images = {}
    for view in ('hero','keys','line','ready','yes','no','crank','copy'):
        jpg=(ROOT/'recorder'/(view+'.jpg')).read_bytes()
        with Image.open(BytesIO(jpg)) as im:
            assert im.format=='JPEG' and im.size[0]>=1800, view
            im.verify()
        images[view]='data:image/jpeg;base64,'+b64encode(jpg).decode('ascii')
    clips = {}
    for name in ('line','blank','crank'):
        video = (ROOT/'recorder'/(name+'.mp4')).read_bytes()
        assert video[4:8] == b'ftyp' and b'avc1' in video
        clips[name] = 'data:video/mp4;base64,'+b64encode(video).decode('ascii')
    return dict(votes=votes, plates=images, clips=clips)


def room():
    scenes={}
    for view in ('room','lives','pour','open','canary','sparrow'):
        jpg=(ROOT/'threads'/(view+'.jpg')).read_bytes()
        with Image.open(BytesIO(jpg)) as im:
            assert im.format=='JPEG' and im.size==(2160,1440),view
            im.verify()
        scenes[view]='data:image/jpeg;base64,'+b64encode(jpg).decode('ascii')
    return scenes


def build():
    cards, ending = create()
    template = (ROOT/'gallery.template.html').read_text(encoding='utf8')
    mark = '<!--ARTWORK-->'
    assert template.count(mark) == template.count('/*STYLES*/') == 1
    css = (ROOT/'gallery.css').read_text(encoding='utf8')
    assert '@media' in css and css.count('{') == css.count('}')
    template = template.replace('/*STYLES*/',css)
    template = template.replace('<!--PRESS-->',(ROOT/'workbench.html').read_text(encoding='utf-8-sig'))
    template = template.replace('/*PRESS*/',(ROOT/'workbench.js').read_text(encoding='utf-8-sig'))
    template = template.replace('<!--TRIAL-->',(ROOT/'trial.html').read_text(encoding='utf-8-sig'))
    template = template.replace('/*TRIAL*/',(ROOT/'trial.js').read_text(encoding='utf-8-sig'))
    data = dumps(dict(cards=cards, ending=ending, workshop=workshop(), threads=room()), ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
    contents = template.replace(mark,data)
    OUT.write_text(contents,encoding='utf8',newline='\n')
    print(OUT.name, OUT.stat().st_size, 'bytes', len(cards), 'works', len(cards)+1, 'reading positions')


if __name__ == '__main__':
    build()
