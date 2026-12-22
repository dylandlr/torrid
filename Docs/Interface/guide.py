"""Build the portable Vey reference beside the shared interface assets.

    python -B Docs/Interface/guide.py                              Rebuild the page
    python -B Docs/Interface/guide.py --plates Previews/Interface  Take in new captures

The page carries its own reduced captures, paintings and typefaces, so it works
offline and in the exported kit. A normal build keeps the pictures already in
Interface guide.html. Use --plates after approving new captures. That step needs
Pillow, and fontTools with Brotli to refresh the typefaces.
"""
from pathlib import Path
from html import escape
import json
import re
import base64

ROOT = Path(__file__).resolve().parent


def asset(name):
    return (ROOT / name).read_text(encoding="utf-8-sig").strip()


def glyph(name):
    return f'<svg class="vey-glyph" aria-hidden="true"><use href="#i-{name}"/></svg>'


# What draws each screen. Function, source file, paintings in use.
DRAWN = {
    "title": ("DrawHUD", "TideHUD.cpp", "Descent Logotype Swipes"),
    "files": ("DrawHUD", "TideHUD.cpp", "Mercy Swipes"),
    "settings": ("DrawHUD", "TideHUD.cpp", "Soundings Keepsakes Swipes"),
    "panel": ("DrawHUD", "TideHUD.cpp", "Keepsakes Swipes"),
    "strokes": ("DrawHUD", "TideHUD.cpp", "Swipes"),
    "archive": ("DrawHUD", "TideHUD.cpp", "Soundings Keepsakes Swipes"),
    "origins": ("OriginCards", "Origins.cpp", "Keepsakes Swipes"),
    "summons": ("Dialogue", "TideHUD.cpp", "Soundings Keepsakes Swipes"),
    "dialogue": ("Dialogue", "TideHUD.cpp", "Swipes"),
    "compass": ("Compass", "TideHUD.cpp", "Keepsakes Swipes"),
    "journal": ("Notebook", "TideHUD.cpp", "Soundings Keepsakes Swipes"),
    "streets": ("StreetMap", "StreetMap.cpp", "Soundings Keepsakes Swipes"),
    "harbour": ("HarbourBook", "HarbourBook.cpp", "Soundings Keepsakes Swipes"),
    "wheel": ("WheelHUD", "HarbourBook.cpp", "Keepsakes Swipes"),
    "finder": ("Finder", "Plates.cpp", "Keepsakes Swipes"),
    "album": ("Album", "Plates.cpp", "Soundings Swipes"),
    "albumless": ("Album", "Plates.cpp", "Soundings Keepsakes Swipes"),
    "bell": ("BellHUD", "NinthBell.cpp", "Keepsakes Swipes"),
    "bellstop": ("BellHUD", "NinthBell.cpp", "Soundings Keepsakes Swipes"),
    "region": ("BoroughHUD", "BoroughVisit.inl", "Keepsakes Swipes"),
    "tram": ("BoroughHUD", "BoroughVisit.inl", "Soundings Keepsakes Swipes"),
    "lift": ("BoroughHUD", "BoroughVisit.inl", "Descent Swipes"),
    "loupe": ("BoroughHUD", "BoroughVisit.inl", "Swipes"),
}

# Keyboard and mouse, controller, action. These follow the live prompts in the source above.
KEYS = {
    "title": "Enter,A,Select;W / S,D-pad,Navigate",
    "files": "1 – 3,D-pad,Choose file;Enter,A,Select;Esc,B,Return",
    "settings": "W / S,D-pad up / down,Choose;A / D,D-pad left / right,Change;Esc,B,Return",
    "film": "Space,A,Skip",
    "origins": "1 – 3,D-pad,Choose;Enter,A,Begin;Esc,B,Return",
    "dialogue": "Enter,A,Confirm;Esc,B,Leave",
    "walk": "WASD,LS,Walk;Shift,RB,Run;E,A,Interact;Q,LB,Listen;J,Y,Journal;V,D-pad up,Ninth Bell;C,D-pad left,Six Wards;B,D-pad down,Port;M,RS + Y,Greater Vey",
    "listen": "J,Y,Journal;I,X,Inventory;P,RS,Camera;V,D-pad up,Ninth Bell;C,D-pad left,Six Wards;B,D-pad down,Port;M,RS + Y,Greater Vey",
    "pause": "Enter,A,Select;Esc,B,Resume",
    "archive": "W / S,D-pad,Browse;Enter,A,Select or replay film;Esc,B,Return",
    "journal": "A / D,D-pad up / down,Turn page;I,X,Inventory;J,Y,Close journal",
    "quests": "R,D-pad right,Change quest;A / D,D-pad up / down,Turn page;I,X,Inventory;J,Y,Close journal",
    "bag": "Enter,A,Inspect horse;I,X,Switch;Esc,B,Close",
    "bagspent": "I,X,Switch;Esc,B,Close",
    "finder": "E,A,Expose;J,Y,Album;P,B,Lower camera",
    "postcard": "E,A,Save postcard;P,B,Lower",
    "album": "A / D,D-pad,Turn page;Esc,B,Close",
    "deck": "Tab,View,Return to Vey;E,A,Interact",
    "district": "WASD,LS,Walk;Shift,RB,Run;E,A,Interact;Q,LB,Listen;J,Y,Journal",
    "stealth": "Ctrl,LS,Crouch;WASD,LS,Walk;E,A,Interact;Q,LB,Listen;J,Y,Journal",
    "wards": "E,A,Interact;J,Y,Map;L,D-pad up,House lift;R,D-pad right,Track next;C,D-pad left,Return;B,D-pad down,Port;M,RS + Y,Greater Vey",
    "records": "Tab,Y,Residents;R,D-pad right,Track next record;I,X,Inventory;J,B,Close",
    "residents": "W / S,D-pad up / down,Select;Enter,A,Track resident;Tab,Y,Records;R,D-pad right,Track record;I,X,Inventory;J,B,Close",
    "room": "Tab,Y,Residents;I,X,Inventory;J,B,Close",
    "trial": "V,View,Enter the trial;Tab,Y,Residents;I,X,Inventory;J,B,Close",
    "close": "J,B,Close",
    "port": "E,A,Interact;J,Y,Chart;F,D-pad up,Cab;H,View,Boat;R,,Track;B,D-pad down,Ferry",
    "chart": "A / D,D-pad left / right,Section;W / S,D-pad up / down,Browse;Enter,A,Track;J,B,Close",
    "drive": "W / S,LS,Throttle and reverse;A / D,LS,Steer;Space,RB,Brake;E,A,Arrive;P,RS,View;Q,LB,Horn;J,Y,Map",
    "bell": "LMB,RT,Attack;1 – 4,Y,Switch weapon;Space,A,Slip;F,X,Still;RMB,LT,Toll;H,D-pad down,Tonic;G,D-pad up,Dew;Esc,Menu,Pause",
    "bellpause": "Esc,Menu,Resume;V,View,Leave",
    "defeat": "Enter,A,Retry;V,View,Leave",
    "victory": "Enter,A,Return",
    "street": "E,A,Use the prompt;Q,LB,Listen;J,Y,Tram and streets;K,D-pad down,Locate automata;F,D-pad up,Steam cab;Shift,,Run;M,RS + Y,Return",
    "fixture": "G,X,Use the fixture;J,Y,Tram and streets;K,D-pad down,Locate automata;F,D-pad up,Steam cab;M,RS + Y,Return",
    "works": "R,D-pad right,Inspect works;K,D-pad down,Locate automata;J,Y,Tram and streets;F,D-pad up,Steam cab;M,RS + Y,Return",
    "inside": "E,A,Use the prompt;C,D-pad left,Street;M,RS + Y,Return",
    "sewer": "E,A,Use the prompt;K,D-pad down,Locate automata;C,D-pad left,Street;M,RS + Y,Return",
    "tram": "Up / Down,D-pad,Select;E,A,Travel;J,B,Close",
    "lift": "Up / Down,D-pad,Floor;PgUp / PgDn,,Ten floors;E,A,Ride;Esc,B,Cancel",
    "bench": "R,D-pad right,Casing;Arrows,RS,Orbit;Right mouse,LT,Detail;Esc,B,Return",
    "loupe": "Right mouse,LT,Magnify;T,RS,Leave loupe",
    "cab": "WASD,Left stick,Drive;Space,A,Brake;F,D-pad up,Park",
    "ledger": "1,A,Register the families;2,X,File a repair order",
    "none": "",
}

# Renderer and binding set for every capture.
SCREENS = """
title title: Title Continue SaveUnavailable
files files: EmptyFiles Files
settings settings: Settings Pad
panel none: Confirm
strokes film: Opening
strokes pause: Pause
strokes none: Lens End EndingView Letter
origins origins: OriginClerk OriginRigger OriginMedic
summons dialogue: Intro
dialogue dialogue: Iona
compass walk: Walk Saved SaveFailed Prompt
compass listen: Listen
compass deck: Deck
compass district: Vault Market
compass stealth: Crouch Threat Alarm
compass wards: Wards
compass port: Port
journal quests: Book BookLeaf
journal journal: DeckBook VaultBook MarketBook
journal bag: Inventory Seed
journal bagspent: Spent
finder finder: FinderNear Finder
finder postcard: Postcard
album album: Album
albumless album: AlbumUnfound
streets records: StreetMap
streets residents: Residents Follow
streets room: Loft LoftFound
streets trial: Workshop
streets close: Bridge Shop
harbour chart: Chart0 Chart1 Chart2 Chart3
wheel drive: Cab CabInside Boat BoatInside
bell bell: Bell Still
bellstop bellpause: BellPause
bellstop defeat: Defeat
bellstop victory: Victory
archive archive: ArchiveEmpty Archive
region street: Region-Ash Region-Listen Region-Address Region-Street Region-Grate
region fixture: Region-Hoopoe Region-Signal Region-Docket Region-Slip Region-Tap Region-Draw
region works: Region-Guide
region inside: Region-Orr Region-Receipt Region-Reeds Region-Phial Region-Lobby Region-Upper Region-Gauge Region-Valve
region sewer: Region-Sewer Region-Cache Region-Record Region-Order
region bench: Region-Bench Region-Movement
region cab: Region-Cab
tram tram: Region-Tram
tram ledger: Region-Decision
lift lift: Region-Lift
loupe loupe: Region-Loupe Region-Detail
"""

PAINTINGS = ("Descent", "Soundings", "Mercy", "Logotype", "Keepsakes", "Swipes")
FACES = {"exchange": "../ExchangeSans.ttf", "cinzel": "../cinzel.ttf",
         "crimson": "../crimsonpro.ttf", "barlow": "BarlowCondensed-SemiBold.ttf"}


def plan():
    found = {}
    for line in SCREENS.strip().splitlines():
        head, names = line.split(":")
        drawn, keys = head.split()
        for name in names.split():
            if name in found:
                raise ValueError(f"{name} is listed twice")
            found[name] = drawn, keys
    return found


def inline(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def kept():
    """Pictures and typefaces already carried by the published page."""
    page = ROOT / "Interface guide.html"
    text = page.read_text(encoding="utf-8") if page.is_file() else ""
    found = re.search(r'<script type="application/json" id="plates">(.*?)</script>', text, re.S)
    if not found:
        raise ValueError("Interface guide.html has no captures. Run guide.py --plates Previews/Interface")
    return json.loads(found[1])


def webp(image, size, quality):
    from io import BytesIO
    from PIL import Image

    image = image.convert("RGBA" if image.mode == "RGBA" else "RGB")
    if image.width > size[0] or image.height > size[1]:
        image.thumbnail(size, Image.Resampling.LANCZOS)
    out = BytesIO()
    image.save(out, "WEBP", quality=quality, method=6)
    return base64.b64encode(out.getvalue()).decode()


def plates(gallery):
    """Reduce the approved captures and runtime art without changing the originals."""
    from datetime import datetime, timezone
    from PIL import Image

    ink = ROOT.parents[1] / "Content" / "Story" / "Ink"
    listed = json.loads((ROOT / "screens.json").read_text(encoding="utf-8-sig"))
    known, names = plan(), [Path(row["file"]).stem for row in listed]
    if set(names) != set(known) or len(names) != len(known):
        raise ValueError(f"SCREENS and screens.json differ: {sorted(set(names) ^ set(known))}")
    shots, thumbs, newest = {}, {}, 0
    for name in names:
        path = gallery / "shots" / (name + ".png")
        newest = max(newest, path.stat().st_mtime)
        with Image.open(path) as image:
            shots[name] = webp(image, (1280, 720), 70)
            thumbs[name] = webp(image, (256, 144), 58)
    art = {}
    for name in PAINTINGS:
        with Image.open(ink / (name + ".png")) as image:
            art[name] = webp(image, (1536, 1536) if name == "Swipes" else (1152, 1152), 78)
    for name in ("Case", "Harbour"):
        with Image.open(ROOT / (name + ".png")) as image:
            art[name] = webp(image, (1600, 1600), 84)
    try:
        from fontTools import subset
        faces = {}
        for key, file in FACES.items():
            from io import BytesIO
            options = subset.Options(flavor="woff2", layout_features=["*"], name_IDs=["*"])
            font = subset.load_font(str((ink / file).resolve()), options)
            worker = subset.Subsetter(options)
            worker.populate(unicodes=[*range(32, 127), 0xB7, 0xE9, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D])
            worker.subset(font)
            out = BytesIO()
            subset.save_font(font, out, options)
            faces[key] = base64.b64encode(out.getvalue()).decode()
    except ImportError:
        faces = kept()["faces"]
    day = datetime.fromtimestamp(newest, timezone.utc)
    return dict(captured=f"{day.day} {day:%B %Y}", shots=shots, thumbs=thumbs, art=art, faces=faces)


def register():
    """Join the captions with the renderer and bindings that produce each screen."""
    known, rows = plan(), []
    for row in json.loads((ROOT / "screens.json").read_text(encoding="utf-8-sig")):
        name = Path(row["file"]).stem
        drawn, keys = known[name]
        function, source, art = DRAWN[drawn]
        rows.append(dict(id=name, title=row["title"], note=row["note"], group=row["group"],
                         fn=function, src=source, art=art.split(),
                         keys=[k.split(",") for k in KEYS[keys].split(";") if k]))
    return rows


def build(pictures=None):
    pictures = pictures or kept()
    css = asset("base.css")
    mark = asset("mark.svg")
    symbols = asset("symbols.svg")
    colors = re.findall(r'--vey-([a-z]+)\s*:\s*(#[0-9a-fA-F]+)\s*;', css)
    icons = re.findall(r'<symbol id="i-([\w-]+)"', symbols)
    tabs = [('map', 'Screens'), ('flag', 'Game kit'), ('compass', 'Web kit'), ('sun', 'Palette'), ('book', 'Type'),
            ('key', 'Symbols'), ('settings', 'Assembly')]
    nav = ''.join(f'<button role="tab" id="tab{i}" aria-controls="p{i}">{glyph(icon)}{name}</button>'
                  for i, (icon, name) in enumerate(tabs))
    swatches = ''.join(f'<button data-token="{name}" data-value="{value}" title="Copy {name}">'
                       f'<i style="background-color:var(--vey-{name})"></i>'
                       f'<span>{name.title()}</span><code>{value.upper()}</code></button>' for name, value in colors)
    stamps = ''.join(f'<button data-icon="{name}">{glyph(name)}{name}</button>' for name in icons)
    samples = "".join(f'<button data-copy="{escape(value)}">Copy {name}</button>'
                      for name, value in [('base.css', css), ('mark.svg', mark), ('symbols.svg', symbols)])
    values = dict(css=css, mark=mark, symbols=symbols, nav=nav, swatches=swatches,
                  stamps=stamps, samples=samples, count=str(len(icons)))
    for key in ("Case", "Harbour"):
        values[key] = "data:image/webp;base64," + pictures["art"][key]
    screens = register()
    groups = list(dict.fromkeys(row["group"] for row in screens))
    values["total"] = str(len(screens))
    values["captured"] = pictures["captured"]
    values["groups"] = '<option value="">All screens</option>' + ''.join(
        f'<option value="{escape(g)}">{escape(g)} ({sum(r["group"] == g for r in screens)})</option>' for g in groups)
    values["faces"] = ''.join(f'@font-face{{font-family:"Vey {key}";src:url(data:font/woff2;base64,{data}) format("woff2")}}'
                              for key, data in pictures["faces"].items())
    values["register"] = inline(screens)
    values["plates"] = inline(pictures)
    return re.sub(r'@@(\w+)', lambda m: values[m[1]] if m[1] in values else glyph(m[1]), TEMPLATE)


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vey · Torrid interface guide</title>
<style>
@@faces
@@css
*{box-sizing:border-box}
[hidden]{display:none!important}
body.vey-shell{margin:0;background:radial-gradient(ellipse at 25% 0,var(--vey-steel),var(--vey-night) 55%,var(--vey-deep)) fixed;min-height:100vh;border-top:1px solid var(--vey-hair)}
body:before,.ticks{display:block;content:"";height:6px;background:repeating-linear-gradient(90deg,var(--vey-hair) 0 1px,transparent 1px 9px)}
button,textarea{font:inherit;background:none;color:inherit;border:none;cursor:pointer}
button:hover{color:var(--vey-active)}
h1,h2,h3,p{margin:0;font-weight:400}
h1,h2,h3{font-family:var(--vey-heading);line-height:1.14}
h1{font-size:clamp(2rem,4vw,3.3rem);letter-spacing:-.04em}
h1 em,h2 em{color:var(--vey-brass)}
h2{font-size:clamp(1.75rem,3vw,2.55rem);letter-spacing:-.025em}
h3{font-size:1.55rem}
main{width:min(1140px,92%);margin:auto;padding:clamp(20px,4vh,48px) 0 20px}
header,.bar,nav,footer,.inline,.badge{display:flex;gap:16px;align-items:center}
header{margin-bottom:26px}
header svg{width:76px;height:76px}
header .vey-eyebrow{letter-spacing:.3em}
.line{flex:1;height:1px;background:var(--vey-hair);position:relative}
.line:after,.line:before{content:"";position:absolute;width:5px;height:5px;background:var(--vey-brass);transform:rotate(45deg);top:-2px}
.line:after{right:0}
nav{border-bottom:1px solid var(--vey-hair);gap:6px;align-items:end}
nav button,.choices button,#stamps button,.small,.files button{font:500 .78rem/1.35 var(--vey-label);letter-spacing:.115em;text-transform:uppercase}
nav button,.choices button,.files button,#stamps button{min-height:44px;border:1px solid var(--vey-line);background:linear-gradient(160deg,var(--vey-steel),var(--vey-night));position:relative}
nav button{padding:0 clamp(9px,1.75vw,28px);display:flex;justify-content:center;align-items:center;gap:10px;border-bottom:0}
nav button svg{color:var(--vey-brass)}
nav .ticks{flex:1;margin:0 0 4px 12px}
nav button[aria-selected=true],.choices button[aria-pressed=true],#stamps button[aria-pressed=true],.routes button[aria-pressed=true]{border-color:var(--vey-active);background:linear-gradient(155deg,#26545a,#17333d);color:var(--vey-active)}
nav button[aria-selected=true]{box-shadow:0 1px var(--vey-active)}
nav button[aria-selected=true] svg{color:inherit}
nav button[aria-selected=true]:after{content:"";width:8px;height:8px;position:absolute;bottom:-5px;left:calc(50% - 4px);background:currentColor;transform:rotate(45deg);box-shadow:0 0 10px currentColor}
.bar{justify-content:space-between;flex-wrap:wrap;gap:12px;margin:28px 0 18px}
.inline{gap:10px;flex-wrap:wrap}
.spread{display:grid;grid-template-columns:minmax(255px,32fr) minmax(0,68fr);padding:8px;gap:8px}
.station{padding:clamp(14px,2vw,32px);display:flex;flex-direction:column;gap:18px;justify-content:center}
.station h3{font-size:2rem;margin-top:6px}
.routes{display:grid;gap:5px}
.routes button{padding:10px 12px;display:flex;align-items:center;gap:12px;font-size:1.15rem;border:1px solid transparent;border-bottom-color:var(--vey-line);position:relative;text-align:left}
.routes button[aria-pressed=true]:before{content:"";width:7px;height:7px;position:absolute;transform:rotate(45deg);left:-5px;border:1px solid var(--vey-brass);background:var(--vey-panel)}
.routes button svg{color:var(--vey-brass)}
.routes button:after{content:"›";margin-left:auto;opacity:0}
.routes button[aria-pressed=true]:after{opacity:1}
.muted,.note p,footer{font:400 .97rem/1.5 var(--vey-label);color:var(--vey-mute)}
kbd{margin-right:4px}
article{clip-path:var(--vey-cut);background:var(--vey-night);display:flex;flex-direction:column}
.water{display:block;width:100%;height:clamp(120px,13vw,185px);background:var(--vey-steel)}
.letter{padding:22px clamp(20px,3vw,42px) 26px;flex:1}
.letter>.vey-eyebrow{display:flex;gap:18px;align-items:center;color:var(--vey-brass)}
.vey-paper .letter>.vey-eyebrow{color:var(--vey-red)}
.letter h2{font-size:2rem;margin:8px 0}
.letter p{font-size:1.12rem;max-width:56ch;min-height:3em;line-height:1.5}
.letter .inline{margin-top:16px}
.notes{display:grid;grid-template-columns:repeat(3,1fr);gap:3vw;margin:26px 0}
.note p{margin-top:6px}
.choices,.files{display:flex;flex-wrap:wrap}
.choices button,.files button{padding:8px 14px}
footer{border-top:1px solid var(--vey-line);justify-content:space-between;padding-top:14px;font-size:.85rem;margin-top:24px;flex-wrap:wrap}
footer .vey-glyph{color:var(--vey-brass);margin-right:8px}
code,pre{font: .89rem/1.5 Consolas,monospace;color:var(--vey-active);overflow-wrap:anywhere;white-space:pre-wrap}
.swatches{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}
.swatches button{display:grid;grid-template-columns:1fr auto;align-items:center;padding:0;text-align:left;gap:5px}
.swatches i{height:88px;grid-column:1/-1;border:1px solid var(--vey-line);box-shadow:inset 0 0 0 3px #0b1b2322;clip-path:var(--vey-notch)}
.swatches button:hover i{border-color:var(--vey-active)}
.swatches code{font-size:.82rem;color:var(--vey-mute)}
.swatches button:hover code{color:inherit}
.type{padding:30px 5%;clip-path:var(--vey-notch)}
.type>div{border-bottom:1px solid var(--vey-line);padding:16px 0;display:grid;grid-template-columns:29% minmax(0,1fr);align-items:center;gap:4%}
.type>div:last-child{border:none}
.type.vey-paper .vey-eyebrow,.type.vey-paper code{color:var(--vey-red)}
.type p{font-size:1.2rem;max-width:48ch}
.type small{display:block;font: .9rem/1.4 var(--vey-label)}
#stamps{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:5px}
#stamps button{display:grid;place-content:center;justify-items:center;text-transform:none;letter-spacing:.04em;gap:4px;padding:10px 0}
.iconspread{display:grid;grid-template-columns:3fr 2fr;gap:24px}
.specimen{text-align:center;padding:24px;min-width:0}
.specimen>svg{width:112px;height:112px;margin-bottom:14px;background:linear-gradient(var(--vey-line) 1px,transparent 1px),linear-gradient(90deg,var(--vey-line) 1px,transparent 1px);background-size:16px 16px;color:var(--vey-brass);outline:1px solid var(--vey-line)}
pre{padding:14px;text-align:left;background:var(--vey-deep);border-left:2px solid var(--vey-hair)}
.assembly{display:grid;grid-template-columns:35fr 65fr;gap:4%;align-items:center}
.assembly>div{min-width:0}
.badge{flex-direction:column;padding:28px}
.badge>svg{width:min(180px,100%);height:auto}
.badge .vey-rule{width:100%;color:var(--vey-active)}
.files{gap:8px;margin:16px 0}
.snackbar{position:fixed;bottom:22px;left:50%;transform:translateX(-50%);padding:12px 24px;background:var(--vey-active);color:var(--vey-night);font:1rem var(--vey-label);box-shadow:0 8px 30px var(--vey-shadow);pointer-events:none}
.snackbar:empty{display:none}
dialog{width:min(90%,540px);color:var(--vey-bone)}
textarea{cursor:text;background:var(--vey-deep);width:100%;height:8rem;padding:10px;margin:12px 0}
.finder{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.finder select,.finder input,.bench select{font:1rem var(--vey-label);min-height:44px;padding:0 12px;background:var(--vey-deep);color:var(--vey-bone);border:1px solid var(--vey-line);border-radius:0;max-width:100%}
.finder input{width:210px}
.viewer{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:8px;padding:8px}
.shot{position:relative;min-width:0}
.shot>button{display:block;width:100%;padding:0;cursor:zoom-in}
.shot img{display:block;width:100%;height:auto;aspect-ratio:16/9;background:var(--vey-deep)}
.pager{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 4px 2px}
.pager .vey-button{padding:.5em 1em}
.facts{padding:12px 16px;display:flex;flex-direction:column;gap:12px;min-width:0}
.facts h3{font-size:1.8rem;margin-top:4px;overflow-wrap:anywhere}
.facts p{font:1rem/1.5 var(--vey-label)}
.facts table,.bindings{border-collapse:collapse;width:100%;font:.88rem/1.35 var(--vey-label)}
.facts td,.facts th{text-align:left;font-weight:400;padding:5px 8px 5px 0;border-bottom:1px solid var(--vey-line);vertical-align:top}
.facts th{color:var(--vey-brass);font-size:.76rem;letter-spacing:.08em}
.facts td:last-child{color:var(--vey-mute)}
.source{margin-top:auto;font:.84rem/1.5 var(--vey-label);color:var(--vey-mute)}
.reel{display:grid;grid-template-columns:repeat(auto-fill,minmax(158px,1fr));gap:12px 8px;margin-top:18px}
.reel button{padding:0;text-align:left;border:1px solid var(--vey-line);background:var(--vey-deep);font:.86rem/1.3 var(--vey-label);position:relative}
.reel img{display:block;width:100%;aspect-ratio:16/9}
.reel span{display:block;padding:7px 9px}
.reel button[aria-pressed=true]{border-color:var(--vey-active);color:var(--vey-active);box-shadow:0 0 0 1px var(--vey-active)}
.reel button[aria-pressed=true]:after{content:"";position:absolute;width:9px;height:9px;transform:rotate(45deg);background:var(--vey-active);left:calc(50% - 5px);top:-5px}
dialog.full{width:100vw;height:100vh;max-width:none;max-height:none;padding:0;background:#050b10f5;border:0;overflow:auto}
dialog.full img{display:block;margin:auto;max-width:100%;max-height:100vh;min-height:0}
dialog.full.actual img{max-width:none;max-height:none}
dialog.full form{position:fixed;right:18px;top:14px;display:flex;gap:8px}
.stagewrap{position:relative;overflow:hidden;background:var(--vey-deep);border:1px solid var(--vey-line)}
.bench .stagewrap{align-self:start}
nav button{white-space:nowrap}
.stagewrap canvas{display:block;width:100%;height:auto}
.live button{position:absolute;padding:0;color:transparent;background:none}
.live button:hover{color:transparent}
.vey-shell .live button:focus-visible{outline-offset:-2px}
.bench{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:8px;padding:8px}
.bench .station{justify-content:flex-start}
.dial{display:grid;grid-template-columns:78px minmax(0,1fr) 66px;gap:10px;align-items:center;font:.92rem var(--vey-label)}
.dial input{width:100%;accent-color:var(--vey-active);min-height:32px}
.dial output{text-align:right;color:var(--vey-active)}
.dials{display:grid;gap:4px}
.plates{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.plates img{display:block;width:100%;height:170px;object-fit:cover;background:var(--vey-steel);border:1px solid var(--vey-line)}
.plates img.whole{object-fit:contain}
.plates code{display:block;margin:8px 0 2px}
@media(max-width:1100px){nav button{padding:0 9px;letter-spacing:.05em}}
@media(max-width:900px){
 nav button{flex:1;gap:6px;padding:0 6px;letter-spacing:.06em}
 nav .ticks{display:none}
 nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}
 .swatches{grid-template-columns:repeat(3,minmax(0,1fr))}
 #stamps{grid-template-columns:repeat(4,1fr)}
 .station{padding:12px}
}
@media(max-width:720px){
 header>.line,header>.small{display:none}
 header svg{width:52px;height:52px}
 nav{gap:2px}
 nav button{padding:7px 0;flex-direction:column;font-size:clamp(.6rem,2.2vw,.74rem);letter-spacing:0}
 .spread,.assembly,.notes,.iconspread,.type>div{grid-template-columns:minmax(0,1fr);gap:18px}
 .station{gap:12px}
 .routes{grid-template-columns:repeat(3,minmax(0,1fr))}
 .routes button{flex-direction:column;font-size:.98rem;gap:6px;padding:9px 0}
 .routes button:after,.station .muted{display:none}
 .station h3{font-size:1.4rem}
 .swatches{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
 .swatches button{grid-template-columns:1fr;gap:2px}
 .swatches i{height:56px}
 .specimen{grid-row:1}
 .specimen>svg{width:64px;height:64px}
 .assembly .badge>svg{width:96px}
 .bar{margin-top:24px}
 .bar .muted{font-size:.9rem}
 .type{padding:18px}
 .viewer,.bench{grid-template-columns:minmax(0,1fr)}
 .facts{padding:6px 8px 12px}
 .finder,.finder select,.finder input{width:100%}
 .reel{grid-template-columns:repeat(2,minmax(0,1fr))}
 .plates{grid-template-columns:minmax(0,1fr)}
}
</style></head>
<body class="vey-shell">@@symbols
<main>
<header>@@mark<div><div class="vey-eyebrow">Torrid &ensp; / &ensp; Vey</div>
<h1>Interface <em>guide</em></h1></div><span class="line"></span><span class="small">Design reference</span></header>
<nav role="tablist" aria-label="Interface guide">@@nav<div class="ticks"></div></nav>
<section id="p0" role="tabpanel" aria-labelledby="tab0">
<div class="bar"><h2>Every <em>screen</em></h2><div class="finder">
<input id="seek" type="search" placeholder="Find a screen" aria-label="Find a screen">
<select id="group" aria-label="Section of the game">@@groups</select></div></div>
<div class="viewer vey-panel">
<div class="shot"><button id="enlarge" aria-label="Enlarge this screen"><img id="frame" alt=""></button>
<div class="pager"><button class="vey-button" id="back">Previous</button><span class="vey-eyebrow" id="place" aria-live="polite"></span><button class="vey-button" id="forward">Next</button></div></div>
<div class="facts"><div><div class="vey-eyebrow" id="where"></div><h3 id="screen"></h3></div>
<p id="caption"></p><div id="bindings"></div><div class="source" id="source"></div></div></div>
<div class="reel" id="reel" role="group" aria-label="Choose a screen"></div>
<p class="muted" id="nothing" hidden>No screen matches. Clear the search or choose another section.</p>
<div class="notes">
<div class="note"><div class="vey-eyebrow">Captures</div><p>All @@total screens and states come from the running game at 1600 × 900, reduced here to 1280 × 720. Captured @@captured. Later code changes appear after the next capture run.</p></div>
<div class="note"><div class="vey-eyebrow">Controls</div><p>Each table lists the live prompts for that screen, on keyboard and mouse and on a controller. A dash means the game shows no controller prompt.</p></div>
<div class="note"><div class="vey-eyebrow">Links</div><p>The address changes with the screen, so you can bookmark or share one. Use ← and → with a thumbnail focused to step through.</p></div>
</div></section>
<section id="p1" role="tabpanel" aria-labelledby="tab1" hidden>
<div class="bar"><h2>Live <em>menu</em></h2><div class="inline">
<div class="choices" id="menustyle"><button>Title</button><button>Dialogue</button><button>Settings</button></div>
<div class="choices" id="device"><button>Keyboard</button><button>Controller</button></div></div></div>
<div class="stagewrap live" id="menu" role="group" aria-label="Painted menu"><canvas id="menucanvas" width="1600" height="900" aria-hidden="true"></canvas></div>
<p class="muted" id="menustate" style="margin-top:10px" aria-live="polite"></p>
<div class="bar"><h2>Fittings <em>bench</em></h2><span class="vey-eyebrow">Source / Torrid / VeyUI.h</span></div>
<div class="bench vey-panel">
<div class="stagewrap"><canvas id="bench" width="1200" height="760" role="img" aria-label="Preview of the selected fitting"></canvas></div>
<div class="station"><select id="fitting" aria-label="Fitting"></select>
<p class="muted" id="advice"></p><div class="dials" id="dials"></div>
<div class="choices" id="tint" aria-label="Colour"></div>
<pre id="call"></pre><button class="vey-button" id="copycall">Copy C++</button></div></div>
<div class="bar"><h2>Game <em>paintings</em></h2><span class="vey-eyebrow">Content / Story / Ink</span></div>
<div class="plates" id="paintings"></div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">Selection</div><p>Reverse the text against an ivory stroke and move the red marker with it. The change of shape carries the state without relying on colour.</p></div>
<div class="note"><div class="vey-eyebrow">Lettering</div><p>Lay a dark stroke under any label that crosses a painting. End a red stroke before the first letter.</p></div>
<div class="note"><div class="vey-eyebrow">Scale</div><p>Screens are laid out 900 units high. Unit is the smaller of width ÷ 1510 and height ÷ 900. These previews approximate the engine’s blending.</p></div>
</div></section>
<section id="p2" role="tabpanel" aria-labelledby="tab2" hidden>
<div class="bar"><h2>Field <em>journal</em></h2><div class="inline"><span class="vey-eyebrow">Demo page</span>
<div class="choices" data-target="#entry"><button aria-pressed="true">Paper</button><button aria-pressed="false">Night</button></div></div></div>
<div class="spread vey-panel">
<div class="station"><div><div class="vey-eyebrow">District &ensp; / &ensp; 03</div><h3>South bank</h3></div>
<div class="routes" role="group" aria-label="Choose a landmark">
<button>@@rail Viaduct</button><button>@@ship Docks</button><button>@@lamp Light</button>
</div>
<div class="muted"><kbd class="vey-key">↑</kbd><kbd class="vey-key">↓</kbd> Browse landmarks</div>
</div>
<article class="vey-paper" id="entry">
<svg class="water" viewBox="0 0 800 198" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
<defs>
 <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#294956"/><stop offset=".62" stop-color="#b4815c"/><stop offset=".76" stop-color="#dda963"/><stop offset="1" stop-color="#163448"/></linearGradient>
 <pattern id="rivets" width="13" height="12" patternUnits="userSpaceOnUse"><path d="M0 12L7 0l6 12" fill="none" stroke="var(--vey-night)" stroke-width="1.5"/></pattern>
 <pattern id="cars" width="56" height="16" patternUnits="userSpaceOnUse"><rect width="54" height="16" rx="2" fill="var(--vey-deep)"/><path d="M4 7h45" stroke="var(--vey-brass)" stroke-width="5" stroke-dasharray="4 4"/></pattern>
 <pattern id="arc" width="155" height="100" patternUnits="userSpaceOnUse"><path d="M0 0h155v100h-8C142 3 13 3 8 100H0Z" fill="var(--vey-night)"/><path d="M0 96C6 0 149 0 155 96M0 16H155" stroke="#4a6161" stroke-width="2" fill="none"/></pattern>
</defs>
<rect width="800" height="198" fill="url(#sky)"/>
<g fill="none" stroke="var(--vey-brass)" opacity=".7"><circle cx="522" cy="88" r="68" stroke-dasharray="1 5"/><circle cx="522" cy="88" r="62"/><path d="M522 0v182M400 88h270"/></g>
<circle cx="522" cy="88" r="52" fill="#ffd48c"/>
<path fill="#49565a" d="M0 140V88h100V73h31V53h22v40h60V77h30v56h54v-23h17V78h12v20h10v33h60v-14h105v-9h28v-7h45v22h18V89h14V59h8v46h48V67h18v36h80V76h40v85H0"/>
<path fill="#28414a" d="M0 150V86h44v-8h69v38h60V98h125v40h88V92h18v36h42v-9h50v18h62v-16h20V95h17v24h78V93h13V64h12v54h56V80h46v78H0"/>
<g transform="rotate(-4 400 95)">
<rect y="100" width="800" height="100" fill="url(#arc)"/><rect y="88" width="800" height="12" fill="url(#rivets)"/>
<path d="M0 86H800" stroke="var(--vey-night)" stroke-width="6"/>
<g transform="translate(204 68)"><rect width="208" height="16" fill="url(#cars)"/><path d="M201 16V1h7l18 7 4 8" fill="var(--vey-deep)"/></g>
<path d="M70 88V18m158 70V22m185 66V22m190 66V22m154 66V22M0 54Q38 52 70 27Q142 62 228 27Q308 62 413 27Q500 62 603 27Q677 62 757 27L800 43" stroke="var(--vey-night)" stroke-width="2" fill="none"/></g>
<path d="M0 154H800V198H0Z" fill="var(--vey-night)"/>
<path d="M0 156H800M0 169h99m-20 7h138m22-12h134m-93 20h87m160-14h119m-30-8h122m-32 26h94" stroke="var(--vey-steel)" stroke-width="3"/>
<path d="M468 155h101m-82 4h75m-94 4h68m-39 5h58m-52 7h32m-20 7h27m-36 5h16" stroke="var(--vey-brass)" stroke-width="1.5"/>
</svg>
<div class="letter"><div class="vey-eyebrow"><span id="folio"></span><span class="line"></span></div>
<div aria-live="polite"><h2 id="landmark"></h2><p id="prose"></p></div>
<div class="inline"><button class="vey-button primary" id="next">Next entry @@arrow</button>
<button class="vey-button" id="pin" aria-pressed="false">@@flag <span>Bookmark</span></button></div></div>
</article></div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">01 &ensp; Selection</div><p>Pair the turquoise fill with a brass diamond and a trailing arrow. Keep the keyboard outline visible as focus moves.</p></div>
<div class="note"><div class="vey-eyebrow">02 &ensp; Action</div><p>Give one forward action a brass face. Frame secondary actions in dark steel. Change the verb or label when a toggle takes effect.</p></div>
<div class="note"><div class="vey-eyebrow">03 &ensp; Reading</div><p>Keep the list in place as the reader turns the page. Carry the bookmark and page tone across entries for this session.</p></div>
</div>
</section>
<section id="p3" role="tabpanel" aria-labelledby="tab3" hidden>
<div class="bar"><h2>Colour <em>register</em></h2><div class="inline"><span class="vey-eyebrow">Click to copy</span>
<div class="choices" id="format"><button aria-pressed="true">Hex</button><button aria-pressed="false">CSS variable</button></div></div></div>
<div class="swatches">@@swatches</div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">Ground</div><p>Set the screen in Night, recessed fields in Deep and raised surfaces in Panel or Steel. Draw fine dividers with Line.</p></div>
<div class="note"><div class="vey-eyebrow">Signals</div><p>Use Brass for fixed labels and the main command. Reserve Active for feedback. Keep Rust for ornament and Red for seals on paper.</p></div>
<div class="note"><div class="vey-eyebrow">Text</div><p>Pair Bone and Mute with dark panels. Switch to Ink on Paper. The final three swatches include alpha and show the ground beneath.</p></div>
</div></section>
<section id="p4" role="tabpanel" aria-labelledby="tab4" hidden>
<div class="bar"><h2>Type <em>specimen</em></h2><div class="choices" data-target="#type"><button aria-pressed="true">Paper</button><button aria-pressed="false">Night</button></div></div>
<div class="type vey-panel vey-paper" id="type">
<div><span><code>.vey-title</code><small>Georgia · display</small></span><div class="vey-title">The Last Rain</div></div>
<div><span><code>--vey-heading</code><small>Georgia · chapter</small></span><h2>At the Ninth Bell</h2></div>
<div><span><code>--vey-body</code><small>Constantia · reading</small></span><p>We waited for the last carriage to clear the bridge. Then we unfolded the map on the wet boards and held down the corners with our boots.</p></div>
<div><span><code>.vey-eyebrow</code><small>Bahnschrift · label</small></span><span class="vey-eyebrow">South bank &ensp; / &ensp; 18.40</span></div>
<div><span><code>.vey-key</code><small>Bahnschrift · shortcut</small></span><span><kbd class="vey-key">Enter</kbd> Select &emsp;<kbd class="vey-key">Esc</kbd> Back</span></div>
</div>
<div class="bar"><h2>In the <em>game</em></h2><span class="vey-eyebrow">Face numbers in ATideHUD::Text</span></div>
<div class="type vey-panel">
<div><span><code>Face 0</code><small>Exchange Sans · labels and keys</small></span><p style="font-family:'Vey exchange'">J    Tram and streets        F    Steam cab</p></div>
<div><span><code>Face 1</code><small>Cinzel · compass letters, spare title</small></span><p style="font-family:'Vey cinzel';font-size:1.6rem">N &ensp; E &ensp; S &ensp; W</p></div>
<div><span><code>Face 2</code><small>Crimson Pro · names and story</small></span><p style="font-family:'Vey crimson';font-size:1.45rem">The summons is purple, the colour of an inquiry.</p></div>
<div><span><code>Face 3</code><small>Barlow Condensed · short actions</small></span><p style="font-family:'Vey barlow';font-size:1.7rem">CONTINUE &ensp; / &ensp; 24 COPPER</p></div>
</div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">Display</div><p>Use the largest serif once per view. Let the heading scale from 2.5 to 5 rem and allow room for two lines.</p></div>
<div class="note"><div class="vey-eyebrow">Reading</div><p>Allow 1.5 lines of leading and roughly 55–70 characters per line. Use the reader’s preferred text size.</p></div>
<div class="note"><div class="vey-eyebrow">Labels</div><p>Keep spaced capitals short. Use sentence case for instructions. The web kit uses installed fonts with serif and sans-serif fallbacks. The game ships its own four faces.</p></div>
</div></section>
<section id="p5" role="tabpanel" aria-labelledby="tab5" hidden>
<div class="bar"><h2>Symbol <em>index</em></h2><span class="vey-eyebrow">@@count glyphs &ensp; / &ensp; 28 × 28</span></div>
<div class="iconspread">
<div id="stamps">@@stamps</div>
<div class="specimen vey-panel">@@book<h3 id="iconname"></h3>
<pre id="snippet"></pre>
<div class="inline" style="justify-content:center"><button class="vey-button primary" id="copyuse">Copy HTML</button><button class="vey-button" id="copysvg">Copy SVG</button></div>
<p class="muted" style="margin-top:18px">HTML uses the shared symbols and base styles. SVG includes the complete drawing. Pair each glyph with a label or name its button for screen readers.</p>
</div></div></section>
<section id="p6" role="tabpanel" aria-labelledby="tab6" hidden>
<div class="bar"><h2>Building a <em>screen</em></h2><span class="vey-eyebrow">Shared assets</span></div>
<div class="assembly">
<div class="badge vey-panel" style="background:#0f1a21 url(@@Case) center/100% 100%">@@mark<div class="vey-word">Torrid</div><div class="vey-rule">◆</div><div class="vey-eyebrow">Vey</div></div>
<div><h3>Start with the shell</h3>
<p style="margin-top:10px">Load base.css, then insert the contents of symbols.svg once inside the body. Place mark.svg beside the title. Copy the shared files below or use the originals in Docs/Interface.</p>
<div class="files">@@samples</div>
<pre id="starter">&lt;body class="vey-shell"&gt;
  &lt;!-- Insert symbols.svg here --&gt;
  &lt;main class="vey-panel"&gt;
    &lt;h1 class="vey-title"&gt;Field journal&lt;/h1&gt;
    &lt;button class="vey-button primary"&gt;Continue&lt;/button&gt;
  &lt;/main&gt;
&lt;/body&gt;</pre>
<button class="vey-button" id="copystarter">Copy starter</button>
</div></div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">Signature</div><p>Keep the needle upright above the waves. Give the mark a clear field. Repeat the diamond on rules and active rows.</p></div>
<div class="note"><div class="vey-eyebrow">Edges</div><p>Use a one-pixel brass rule and a second inset line on dark panels. Cut opposite corners with <code>--vey-cut</code> or <code>--vey-notch</code>.</p></div>
<div class="note"><div class="vey-eyebrow">Native screens</div><p>Run <code>python Docs/Interface/build.py</code> from the game root after changing base.css. Use the generated VeyUI colours and the controls in VeyUI.h.</p></div>
</div>
<div class="bar" style="margin-top:28px"><h2>Vey <em>harbour</em></h2></div>
<p>Set live route markers on the landmarks. Draw labels separately so the chart can be inspected without them. The cabinet uses nine sections in Unreal to protect its engraved corners when the panel changes size.</p>
<img src="@@Harbour" loading="lazy" alt="Copperplate view of the harbour with the naval school, lift bridge and battery" style="margin-top:20px;display:block;width:100%;border:1px solid var(--vey-brass)">
</section>
<footer><span>@@book Torrid &ensp; / &ensp; Vey interface reference</span><span><kbd class="vey-key">←</kbd><kbd class="vey-key">→</kbd> Switch sections with a tab focused</span></footer>
</main>
<div role="status" class="snackbar"></div>
<dialog class="full" aria-label="Enlarged screen"><img alt=""><form method="dialog"><button type="button" class="vey-button" id="actual">Actual size</button><button class="vey-button">Close</button></form></dialog>
<dialog class="vey-panel" aria-label="Manual copy"><form method="dialog">Select and copy this text<textarea readonly aria-label="Text to copy"></textarea><button class="vey-button">Close</button></form></dialog>
<script type="application/json" id="register">@@register</script>
<script type="application/json" id="plates">@@plates</script>
<script>
const $=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s))
function setup(selector,attribute,change,arrows=[]){
 const buttons=all(selector)
 function activate(i){
  buttons.forEach((button,j)=>{
   button.setAttribute(attribute,i===j)
   if(attribute==='aria-selected')button.tabIndex=i===j?0:-1
  })
  change(i,buttons[i])
 }
 buttons.forEach((button,i)=>{
  button.onclick=()=>activate(i)
  if(arrows.length)button.onkeydown=e=>{
   const delta=arrows.indexOf(e.key)
   if(delta<0&&!['Home','End'].includes(e.key))return
   e.preventDefault()
   const j=delta<0?(e.key==='Home'?0:buttons.length-1):(i+buttons.length+delta*2-1)%buttons.length
   buttons[j].focus()
   activate(j)
  }
 })
 activate(0)
 return activate
}
const showTab=setup('nav button','aria-selected',i=>{all('[role=tabpanel]').forEach((p,j)=>p.hidden=j!==i);dispatchEvent(new Event('veytab'))},['ArrowLeft','ArrowRight'])
all('.choices[data-target]').forEach(el=>setup(el.dataset.target==='#type'?'#p4 .choices button':'#p2 .choices button','aria-pressed',i=>$(el.dataset.target).classList.toggle('vey-paper',i===0)))
const entries=[
 ['The last crossing','The evening train casts a row of lit windows on the water. Count them before the tide reaches the iron steps.'],
 ['The south landing','A bell rings twice from the ferry. The deckhand takes a coil of red rope down to the empty berth.'],
 ['The keeper’s lamp','From the bridge, the lamp looks steady. Stand beneath it and you can see the flame bending toward the door.']
]
const saved=new Set()
let current
function flag(){
 const marked=saved.has(current)
 $('#pin').setAttribute('aria-pressed',marked)
 $('#pin span').textContent=marked?'Bookmarked':'Bookmark'
}
const go=setup('.routes button','aria-pressed',i=>{
 current=i
 $('#folio').textContent='Entry 0'+(i+1)+'　/　03'
 $('#landmark').textContent=entries[i][0]
 $('#prose').textContent=entries[i][1]
 flag()
},['ArrowUp','ArrowDown'])
$('#next').onclick=()=>go((current+1)%entries.length)
$('#pin').onclick=()=>{if(saved.has(current))saved.delete(current);else saved.add(current);flag()}
let timer
async function copy(value,name){
 clearTimeout(timer)
 const status=$('.snackbar')
 status.textContent=''
 try{await navigator.clipboard.writeText(value)}
 catch{
  $('textarea').value=value
  $('dialog.vey-panel').showModal()
  $('textarea').select()
  return
 }
 status.textContent='Copied '+name
 timer=setTimeout(()=>status.textContent='',1800)
}
let variable
setup('#format button','aria-pressed',i=>variable=i===1)
all('[data-token]').forEach(b=>b.onclick=()=>{
 const text=variable?'var(--vey-'+b.dataset.token+')':b.dataset.value
 copy(text,text)
})
let standalone
setup('#stamps button','aria-pressed',(i,b)=>{
 const n=b.dataset.icon
 $('#iconname').textContent=n[0].toUpperCase()+n.slice(1)
 $('.specimen use').setAttribute('href','#i-'+n)
 $('#snippet').textContent=$('.specimen>svg').outerHTML
 standalone='<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'+$('#i-'+n).innerHTML+'</svg>'
})
$('#copyuse').onclick=()=>copy($('#snippet').textContent,'HTML')
$('#copysvg').onclick=()=>copy(standalone,'SVG')
$('#copystarter').onclick=()=>copy($('#starter').textContent,'starter')
all('[data-copy]').forEach(b=>b.onclick=()=>copy(b.dataset.copy,b.textContent.slice(5)))

// Screens
const film=JSON.parse($('#plates').textContent), screens=JSON.parse($('#register').textContent)
const picture=data=>'data:image/webp;base64,'+data
let shown=screens, at=screens[0]
const reel=$('#reel')
for(const s of screens){
 const b=document.createElement('button'), i=new Image(), t=document.createElement('span')
 i.loading='lazy';i.width=256;i.height=144;i.alt='';i.src=picture(film.thumbs[s.id])
 t.textContent=s.title
 b.append(i,t);b.dataset.id=s.id;s.button=b
 b.onclick=()=>open(s)
 b.onkeydown=e=>{
  const step={ArrowRight:1,ArrowLeft:-1}[e.key]
  if(!step)return
  e.preventDefault();turn(step);at.button.focus()
 }
 reel.append(b)
}
function open(s,write=true){
 at=s
 $('#frame').src=picture(film.shots[s.id])
 $('#frame').alt=s.title+'. '+s.note
 $('#where').textContent=s.group
 $('#screen').textContent=s.title
 $('#caption').textContent=s.note
 $('#place').textContent=(screens.indexOf(s)+1)+' / '+screens.length
 const box=$('#bindings');box.replaceChildren()
 if(s.keys.length){
  const table=document.createElement('table')
  const row=(cells,tag)=>{const r=table.insertRow();for(const c of cells){const d=document.createElement(tag);d.textContent=c||'–';r.append(d)}}
  row(['Keyboard','Controller','Action'],'th')
  s.keys.forEach(k=>row(k,'td'))
  box.append(table)
 }
 $('#source').textContent='ATideHUD::'+s.fn+' in '+s.src+'. Art: '+s.art.join(', ')+'.'
 for(const x of screens){const on=x===s;x.button.setAttribute('aria-pressed',on);x.button.tabIndex=on?0:-1}
 if(!shown.includes(s)&&shown.length)shown[0].button.tabIndex=0
 if(write)history.replaceState(null,'','#screen/'+s.id)
}
function turn(step){
 if(!shown.length)return
 const i=shown.indexOf(at)
 open(shown[i<0?0:(i+step+shown.length)%shown.length])
}
function sift(){
 const g=$('#group').value, q=$('#seek').value.trim().toLowerCase()
 shown=screens.filter(s=>(!g||s.group===g)&&(!q||[s.title,s.note,s.group,s.fn,s.id].join(' ').toLowerCase().includes(q)))
 screens.forEach(s=>s.button.hidden=!shown.includes(s))
 $('#nothing').hidden=shown.length>0
 $('#back').disabled=$('#forward').disabled=!shown.length
 if(shown.length&&!shown.includes(at))open(shown[0])
}
$('#group').onchange=sift
$('#seek').oninput=sift
$('#back').onclick=()=>turn(-1)
$('#forward').onclick=()=>turn(1)
const full=$('dialog.full')
$('#enlarge').onclick=()=>{full.classList.remove('actual');full.querySelector('img').src=$('#frame').src;full.querySelector('img').alt=$('#frame').alt;full.showModal()}
$('#actual').onclick=()=>full.classList.toggle('actual')
function route(){
 const m=decodeURIComponent(location.hash).match(/^#(?:screen\/(.+)|kit)$/)
 if(!m)return
 if(!m[1]){showTab(1);return}
 const s=screens.find(x=>x.id===m[1])
 if(!s)return
 showTab(0)
 if(!shown.includes(s)){$('#group').value='';$('#seek').value='';sift()}
 open(s,false)
}
addEventListener('hashchange',route)

// Painted controls, ported from VeyUI.h and ATideHUD::Choices
const token=Object.fromEntries(all('[data-token]').map(b=>[b.dataset.token,b.dataset.value]))
const art={}, ready=Promise.all([...['Descent','Soundings','Mercy','Logotype','Keepsakes','Swipes'].map(n=>{
 const i=art[n]=new Image();i.src=picture(film.art[n]);return i.decode()}),
 ...['exchange','crimson','barlow'].map(f=>document.fonts.load('20px "Vey '+f+'"'))])
const faces=['Vey exchange','Vey cinzel','Vey crimson','Vey barlow']
function kit(canvas,unit){
 const g=canvas.getContext('2d'), scratch=document.createElement('canvas'), s=scratch.getContext('2d')
 const k={g}
 k.line=(x,y,u,v,c,w=1)=>{g.strokeStyle=c;g.lineWidth=Math.max(1,w*unit);g.beginPath();g.moveTo(x*unit,y*unit);g.lineTo(u*unit,v*unit);g.stroke()}
 k.plate=(x,y,w,h,c,a=1)=>{g.globalAlpha=a;g.fillStyle=c;g.fillRect(x*unit,y*unit,w*unit,h*unit);g.globalAlpha=1}
 k.art=(n,x,y,w,h,a=1)=>{
  const i=art[n], iw=i.naturalWidth, ih=i.naturalHeight, f=Math.max(w/iw,h/ih), sw=w/f, sh=h/f
  g.globalAlpha=a;g.drawImage(i,(iw-sw)/2,(ih-sh)/2,sw,sh,x*unit,y*unit,w*unit,h*unit);g.globalAlpha=1}
 const turned=(x,y,w,h,deg,draw)=>{g.save();g.translate((x+w/2)*unit,(y+h/2)*unit);g.rotate(deg*Math.PI/180);draw(-w*unit/2,-h*unit/2,w*unit,h*unit);g.restore()}
 k.brush=(x,y,w,h,c,a=1,deg=0,row=0)=>{
  const i=art.Swipes, top=[42,396,745][row]/1024*i.naturalHeight, tall=([314,661,1002][row]-[42,396,745][row])/1024*i.naturalHeight
  scratch.width=Math.max(1,Math.ceil(w*unit));scratch.height=Math.max(1,Math.ceil(h*1.052*unit))
  s.drawImage(i,0,top,i.naturalWidth,tall,0,0,scratch.width,scratch.height)
  s.globalCompositeOperation='source-in';s.fillStyle=c;s.fillRect(0,0,scratch.width,scratch.height)
  g.globalAlpha=a;turned(x,y-h*.026,w,h*1.052,deg,(X,Y,W,H)=>g.drawImage(scratch,X,Y,W,H));g.globalAlpha=1}
 k.icon=(n,cx,cy,size,a=1,deg=0)=>{
  const b=[[25,12,486,493],[511,6,511,493],[1024,4,505,500],[12,504,498,487],[512,506,504,491],[1024,503,506,486],[15,993,497,535],[512,999,503,531],[1024,992,510,533]][n], q=art.Keepsakes.naturalWidth/1536
  g.globalAlpha=a;turned(cx-size/2,cy-size/2,size,size,deg,(X,Y,W,H)=>g.drawImage(art.Keepsakes,b[0]*q,b[1]*q,b[2]*q,b[3]*q,X,Y,W,H));g.globalAlpha=1}
 k.text=(t,x,y,size,c,face=0,align=0)=>{
  g.font=(face===3?'600 ':'')+size*unit+'px "'+faces[face]+'",Georgia,serif';g.textBaseline='top';g.textAlign=['left','center','right'][align*2]
  g.fillStyle=c;g.fillText(t,x*unit,(y+size*.12)*unit);return g.measureText(t).width/unit}
 k.jewel=(x,y,r,c,fill)=>{g.beginPath();g.moveTo(x*unit,(y-r)*unit);g.lineTo((x+r)*unit,y*unit);g.lineTo(x*unit,(y+r)*unit);g.lineTo((x-r)*unit,y*unit);g.closePath();g.strokeStyle=g.fillStyle=c;g.lineWidth=1.4*unit;if(fill)g.fill();g.stroke()}
 k.chart=(x,y,w,h)=>{
  k.brush(x-.12*w,y-14,1.24*w,h+31,token.deep,.77,-1);k.plate(x,y,w,h,token.steel,.28)
  for(let i=0;i<=20;i++){
   const t=i/20,l=i%5?3:10
   if(i%5===0||i%2===0){g.globalAlpha=i%5?.07:.16;k.line(x+w*t,y,x+w*t,y+h,token.bone);k.line(x,y+h*t,x+w,y+h*t,token.bone)}
   g.globalAlpha=.69
   for(const e of [0,1]){k.line(x+w*t,y+h*e,x+w*t,y+h*e+l*(1-2*e),token.brass);k.line(x+w*e,y+h*t,x+w*e+l*(1-2*e),y+h*t,token.brass)}
   g.globalAlpha=1
  }}
 k.selection=(x,y,w,h)=>{k.brush(x-42,y-1,w+80,h+1,token.paper,1,-.24,1);k.brush(x-14,y+2,16,h-3,'#c53b26',1,6)}
 k.seal=(x,y,size)=>{
  const z=size*.01, m=(a,b,c,d,col,w=1.65)=>k.line(x+z*a,y+z*b,x+z*c,y+z*d,col,z*w)
  const arc=(r,a,b,w)=>{g.strokeStyle=token.brass;g.lineWidth=z*w*unit;g.beginPath();g.arc(x*unit,y*unit,r*z*unit,a*Math.PI/180,b*Math.PI/180);g.stroke()}
  arc(40,-168,-102,1.6);arc(40,-78,-12,1.6);arc(40,6,84,1.6);arc(40,96,174,1.6);arc(34,-168,-114,2.8);arc(34,-66,-12,2.8)
  for(const i of [1,-1]){m(34*i,0,49*i,0,token.brass);m(23*i,-25,30*i,-32,token.brass);m(0,-47,13*i,0,token.brass,2);m(13*i,0,0,-10,token.brass,2)}
  m(0,-47,0,-10,token.brass,3);k.jewel(x,y,4*z,token.brass);m(0,32,0,49,token.brass)
  for(let n=0;n<3;n++){const half=32-6*n,wave=t=>6+n*9+3.5*Math.cos(t*Math.PI/half);for(let i=-half;i<half;i+=4)m(i,wave(i),i+4,wave(i+4),token.active,3)}}
 return k
}
const menus=[
 {art:'Descent',x:127,y:416,w:415,row:61,items:['Continue','New story','Story files','Settings','The Ninth Bell','Quit'],hint:['ENTER   SELECT          W / S   NAVIGATE','A   SELECT          D-PAD   NAVIGATE']},
 {art:'Soundings',x:713,y:560,w:640,row:66,items:['Try again.','Remember the two charts.','Leave the helm.'],hint:['ENTER    CONFIRM          ESC    LEAVE','A    CONFIRM          B    LEAVE']},
 {art:'Soundings',x:127,y:228,w:762,row:58,items:['Look sensitivity','Field of view','Vertical look','Head movement','Audio','Navigation','Cinematics','Restore defaults','Back'],values:['100%','82 degrees','Standard','Natural','On','Full','Play'],hint:['W / S   CHOOSE        A / D   CHANGE        ENTER   SELECT        ESC   RETURN','D-PAD UP / DOWN   CHOOSE        LEFT / RIGHT   CHANGE        B   RETURN']}
]
let style=0, pad=0, hot=0, painter
const seat=$('#menu')
function paintMenu(){
 if(!painter)return
 const m=menus[style], k=painter, g=k.g, W=1600, H=900, soot='#030506'
 g.clearRect(0,0,W,H);k.art(m.art,0,0,W,H)
 const wash=g.createLinearGradient(style===1?430:0,0,style===1?915:style?W:830,0)
 wash.addColorStop(0,style===1?'#03050600':'#030506d9');wash.addColorStop(1,style===1?'#030506f2':'#03050600')
 g.fillStyle=wash;g.fillRect(0,0,W,H)
 const low=g.createLinearGradient(0,772,0,H);low.addColorStop(0,'#03050600');low.addColorStop(1,'#030506dc');g.fillStyle=low;g.fillRect(0,772,W,128)
 if(style===0){k.brush(-146,94,928,135,soot,.54,-6);g.drawImage(art.Logotype,94,92,584,204);k.brush(147,319,118,5,'#c93a25',1,-1);k.brush(509,319,118,5,'#c93a25',1,-1);k.text('T H E   L A S T   R A I N',386,300,30,token.bone,3,.5)}
 if(style===1){k.icon(0,340,441,478,1,-9);k.text('The Way Home',713,250,73,token.bone,2);k.brush(696,338,288,12,'#cf4025',1,-2);['A little scrape of gravel under the keel. ‘If the pear tree waved to','your right hand on the way out, which hand do you wave back','with on the way home?’'].forEach((t,i)=>k.text(t,713,385+i*38,31,token.paper,2))}
 if(style===2){k.text('SETTINGS',127,79,61,token.bone,3);k.brush(87,153,197,16,'#ca3820',1,-1.4,2);const n=[3,6,3,3,7,2,6,5,0][hot];k.brush(990,550,451,41,'#ca3820',1,-11);k.icon(n,1217,432,366,1,-11)}
 m.items.forEach((label,i)=>{
  const v=m.y+i*m.row, mid=v+m.row/2, on=i===hot, primary=style===0, w=m.w, x=m.x
  if(on){
   const a=[-1.1,-.48,-.24][style], wide=primary?w+16:w+140, left=primary?x-33:x-66
   k.brush(left-3,v+6,wide+8,m.row-3,'#191c1e',.74,a,0);k.brush(left,v+1,wide,m.row-2,token.bone,1,a,1)
   if(!primary)k.plate(x+9,v+m.row*.13,w-17,m.row*.72,token.bone)
   k.brush(x-5,mid-m.row*.34,primary?39:14,m.row*.7,'#cd391f',1,-6,2)
   if(primary){k.line(x+8,mid-6,x+20,mid,token.bone,2);k.line(x+8,mid+6,x+20,mid,token.bone,2)}
  }else if(!primary){k.brush(x-38,v+3,w+80,m.row-5,'#191c1e',.52,-.3,i%3);g.globalAlpha=.14;k.line(x+16,v+m.row-.5,x+w-4,v+m.row-.5,token.paper);g.globalAlpha=1}
  const size=[36,28,25][style], face=[3,2,3][style], ink=on?'#191c1e':primary?token.bone:token.paper
  if(style===1)k.text(String(i+1),x+23,mid-14,22,on?'#cd391f':token.brass,3)
  if(m.values&&m.values[i])k.text(m.values[i],x+w-30,mid-15,24,on?'#191c1e':token.brass,0,1)
  k.text(style===1?label:label.toUpperCase(),x+(primary?(on?54:30):style===1?55:21),mid-size*(face===3?.62:.64),size,ink,face)
 })
 k.text(m.hint[pad],style===1?713:127,825,21,token.paper,3)
}
function choose(i,say=true){
 hot=i
 all('#menu button').forEach((b,j)=>{b.tabIndex=i===j?0:-1;b.setAttribute('aria-current',i===j)})
 if(say)$('#menustate').textContent='Selected: '+menus[style].items[i]+'. Point at a row, or focus the menu and use ↑ and ↓.'
 paintMenu()
}
function rows(){
 all('#menu button').forEach(b=>b.remove())
 const m=menus[style]
 m.items.forEach((label,i)=>{
  const b=document.createElement('button');b.textContent=label+(m.values&&m.values[i]?', '+m.values[i]:'')
  Object.assign(b.style,{left:m.x/16+'%',top:(m.y+i*m.row)/9+'%',width:m.w/16+'%',height:m.row/9+'%'})
  b.onpointerenter=()=>choose(i);b.onclick=()=>choose(i);b.onfocus=()=>{if(hot!==i)choose(i)}
  b.onkeydown=e=>{const d={ArrowDown:1,s:1,ArrowUp:-1,w:-1}[e.key];if(!d)return;e.preventDefault();const n=(i+d+m.items.length)%m.items.length;choose(n);all('#menu button')[n].focus()}
  seat.append(b)
 })
 choose(0)
}
setup('#menustyle button','aria-pressed',i=>{style=i;rows()})
setup('#device button','aria-pressed',i=>{pad=i;paintMenu()})

const icons=['Journal','Satchel','Map','Compass','Portrait','Key','Camera','Bell','Phial']
const hues=['Paper','Brass','Active','Deep','Red']
const num=v=>Number.isInteger(v)?String(v):v.toFixed(2).replace(/0+$/,'')+'f'
const fittings={
 Brush:{note:'A tinted stroke from Swipes.png. Use it as the ground for a label, or thin and red as an underline.',dials:{Width:[40,900,640],Height:[8,300,96],Angle:[-20,20,-1.4,.1],Shape:[0,2,1]},tint:true,draw:(k,d,c)=>{k.brush(600-d.Width/2,380-d.Height/2,d.Width,d.Height,token[c.toLowerCase()],1,d.Angle,d.Shape)},call:(d,c)=>`Trim.Brush(X,Y,${num(d.Width)},${num(d.Height)},VeyUI::${c},${num(d.Angle)},${num(d.Shape)});`},
 Selection:{note:'The ivory row and red marker used for an active item in a list.',dials:{Width:[160,860,560],Height:[34,110,64]},draw:(k,d)=>{const x=600-d.Width/2,y=380-d.Height/2;k.selection(x,y,d.Width,d.Height);k.text('Speak to Iona',x+28,y+d.Height/2-18,28,token.ink,2)},call:d=>`Trim.Selection(X,Y,${num(d.Width)},${num(d.Height)});`},
 Case:{note:'A dark ground for a short notice over the live scene.',dials:{Width:[120,860,392],Height:[36,200,58],Opacity:[.2,1,.94,.01]},draw:(k,d)=>{const x=600-d.Width/2,y=380-d.Height/2;k.brush(x-.09*d.Width,y-5,d.Width*1.18,d.Height+10,token.deep,d.Opacity,-.42,2);k.text('Story saved',600,380-12,20,token.active,0,.5)},call:d=>`Trim.Case(X,Y,${num(d.Width)},${num(d.Height)},${num(d.Opacity)});`},
 Chart:{note:'The gridded sheet behind plans and street maps. Draw places and the player over it.',dials:{Width:[200,820,520],Height:[200,600,480]},draw:(k,d)=>{const x=600-d.Width/2,y=380-d.Height/2;k.chart(x,y,d.Width,d.Height);k.jewel(600,380,9,token.active,true);k.jewel(x+d.Width*.7,y+d.Height*.3,9,token.brass,true)},call:d=>`Trim.Chart(X,Y,${num(d.Width)},${num(d.Height)});`},
 Icon:{note:'One of nine painted objects from Keepsakes.png. Keep a label beside it.',dials:{Object:[0,8,3],Size:[40,600,366],Opacity:[.2,1,1,.01],Angle:[-30,30,-9]},draw:(k,d)=>k.icon(d.Object,600,380,d.Size,d.Opacity,d.Angle),call:d=>`Trim.Icon(${num(d.Object)},X,Y,${num(d.Size)},${num(d.Opacity)},${num(d.Angle)});  // ${icons[d.Object]}`},
 Seal:{note:'The compass needle over three tide lines. Use it once on a screen.',dials:{Size:[60,560,320]},draw:(k,d)=>k.seal(600,380,d.Size),call:d=>`Trim.Seal(X,Y,${num(d.Size)});`}
}
let part='Brush', hue='Paper', bench, set={}
function paintBench(){
 const f=fittings[part]
 $('#call').textContent=f.call(set,hue)
 if(!bench)return
 bench.g.clearRect(0,0,1200,760);bench.art('Soundings',0,0,1200,760);f.draw(bench,set,hue)
}
function pickPart(){
 part=$('#fitting').value;const f=fittings[part], box=$('#dials')
 $('#advice').textContent=f.note;box.replaceChildren();set={}
 for(const [name,[lo,hi,start,step]] of Object.entries(f.dials)){
  set[name]=start
  const l=document.createElement('label'), r=document.createElement('input'), o=document.createElement('output')
  l.className='dial';r.type='range';r.min=lo;r.max=hi;r.step=step||1;r.value=start
  const say=()=>{o.textContent=name==='Object'?icons[set[name]]:set[name]};say()
  r.oninput=()=>{set[name]=+r.value;say();paintBench()}
  l.append(name,r,o);box.append(l)
 }
 $('#tint').hidden=!f.tint
 paintBench()
}
Object.keys(fittings).forEach(n=>$('#fitting').add(new Option(n)))
hues.forEach(n=>{const b=document.createElement('button');b.textContent=n;$('#tint').append(b)})
$('#fitting').onchange=pickPart
pickPart()
setup('#tint button','aria-pressed',i=>{hue=hues[i];paintBench()})
$('#copycall').onclick=()=>copy($('#call').textContent,'C++')
const uses={Descent:'Title screen and lift selector. Keep the menu against the dark left edge.',Soundings:'Journal, maps, settings, album and summons.',Mercy:'Story files. Names and save status come from the game.',Logotype:'Title only. Keep clear of the active menu.',Keepsakes:'Nine objects for sections and items.',Swipes:'Three brush shapes, tinted in code.'}
for(const [n,use] of Object.entries(uses)){
 const f=document.createElement('div'), c=document.createElement('code'), p=document.createElement('p'), i=art[n]
 i.alt=n+' painting';if(['Logotype','Keepsakes','Swipes'].includes(n))i.className='whole'
 c.textContent=n+'.png';p.className='muted';p.textContent=use;f.append(i,c,p);$('#paintings').append(f)
}
ready.then(()=>{painter=kit($('#menucanvas'),1);bench=kit($('#bench'),1);paintMenu();paintBench()}).catch(()=>$('#menustate').textContent='The painted preview could not load in this browser.')
open(screens[0],false)
route()
</script>
</body></html>
"""

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plates", type=Path, metavar="GALLERY", help="Folder with the approved captures in shots")
    chosen = parser.parse_args().plates
    page = build(plates(chosen.resolve()) if chosen else None)
    (ROOT / "Interface guide.html").write_bytes(page.encode("utf-8"))
