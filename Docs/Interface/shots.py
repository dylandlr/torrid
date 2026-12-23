"""Create a portable, offline gallery of Torrid screen captures.

python Docs/Interface/shots.py <root>

Input: <root>/screens.json, an ordered list of objects with file, title, group,
and optional note. PNG files are in <root>/shots. Captures are opened read-only.
Output: <root>/index.html, thumbnails, and one or more overview sheets.
Dependencies at build time: Python 3.11+ and Pillow.
"""
from __future__ import annotations

import argparse
from base64 import b64encode
from functools import lru_cache
from html import escape
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont


def save(path: Path, data: bytes) -> None:
    """Keep the last successful file intact if disk space runs out."""
    if path.is_file() and path.read_bytes() == data:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(data)
        except OSError:
            tmp.close()
            name.unlink(missing_ok=True)
            raise
    try:
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


def jpg(path: Path, image: Image.Image, quality: int) -> None:
    out = BytesIO()
    image.save(out, format="JPEG", quality=quality, subsampling=0)
    save(path, out.getvalue())


def read_entries(root: Path) -> list[dict]:
    data = json.loads((root / "screens.json").read_text(encoding="utf-8-sig"))
    if not isinstance(data, list) or not data:
        raise ValueError("Expected a non-empty array of screen captures in screens.json")
    source = (root / "shots").resolve(strict=True)
    if source != root / "shots":
        raise ValueError("The shots directory must be inside the gallery.")
    seen = set()
    for i, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise ValueError(f"Expected an object at position {i}")
        for k in ("file", "title", "group"):
            if not isinstance(item.get(k), str) or not item[k].strip():
                raise ValueError(f"Missing {k} at position {i}")
            item[k] = item[k].strip()
        item["note"] = (item.get("note") or "").strip()
        name = item["file"]
        p = source / name
        if name != p.name or p.suffix.lower() != ".png" or p.resolve(strict=True) != p:
            raise ValueError(f"Expected a single local PNG filename, got {name}")
        if name.casefold() in seen:
            raise ValueError(f"Duplicate screenshot {name}")
        seen.add(name.casefold())
        with Image.open(p) as image:
            if image.format != "PNG":
                raise ValueError(f"Expected PNG data in {name}")
            item["w"], item["h"] = image.size
            image.verify()
        item["original"] = "shots/" + quote(name, safe="")
        item["thumb"] = "thumbs/" + quote(p.stem, safe="") + ".jpg"
        item["index"] = f"{i:02d}"
    return data


@lru_cache
def font(size: int, serif: bool = False):
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name in (windows / ("georgia.ttf" if serif else "bahnschrift.ttf"),
                 windows / ("times.ttf" if serif else "arial.ttf"),
                 "DejaVuSerif.ttf" if serif else "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(str(name), size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def create_images(root: Path, entries: list[dict], colors: dict) -> list[str]:
    """Scale each real capture without cropping. Keep peak memory to one sheet."""
    thumb = root / "thumbs"
    if thumb.resolve() != thumb:
        raise ValueError("Refusing a redirected thumbnail folder")
    thumb.mkdir(exist_ok=True)
    sheets = []
    per_sheet = 12
    pages = math.ceil(len(entries) / per_sheet)
    for page in range(pages):
        group = entries[page * per_sheet:(page + 1) * per_sheet]
        cols = min(3, len(group))
        rows = math.ceil(len(group) / cols)
        cell, h, gap, margin = 624, 351, 32, 44
        stride = h + 92
        width = margin * 2 + cols * cell + (cols - 1) * gap
        banner = 116
        height = banner + rows * stride + 4
        sheet = Image.new("RGB", (width, height), colors["deep"])
        draw = ImageDraw.Draw(sheet)
        for x in range(margin, width - margin + 1, 12):
            draw.line((x, 0, x, 13 if (x - margin) % 96 == 0 else 6), fill=colors["steel"])
        draw.text((margin, 46), "TORRID", font=font(36, True), fill=colors["bone"])
        draw.text((margin + 174, 56), "IN-GAME SCREENS", font=font(22), fill=colors["brass"])
        page_id = f"{page+1:02d}  /  {pages:02d}"
        draw.text((width - margin, 54), page_id, font=font(24), fill=colors["active"], anchor="rt")
        for j, row in enumerate(group):
            path = root / "shots" / row["file"]
            x = margin + j % cols * (cell + gap)
            y = banner + j // cols * stride
            with Image.open(path) as shot:
                shot.thumbnail((840, 536), Image.Resampling.LANCZOS)
                photo = shot.convert("RGB")
                jpg(thumb / (path.stem + ".jpg"), photo, 92)
                photo.thumbnail((cell, h), Image.Resampling.LANCZOS)
                sheet.paste(photo, (x + (cell - photo.width) // 2, y + (h - photo.height) // 2))
            draw.rectangle((x-1, y-1, x+cell, y+h), outline=colors["steel"])
            draw.line((x, y+h+1, x+34, y+h+1), fill=colors["brass"], width=2)
            draw.text((x, y+h+22), row["index"], font=font(20), fill=colors["active"])
            name = row["title"]
            size = 27
            while size > 16 and draw.textlength(name, font=font(size, True)) > cell - 52:
                size -= 1
            label = font(size, True)
            if draw.textlength(name, font=label) > cell - 52:
                words, lines = name.split(), [""]
                for word in words:
                    whole = (lines[-1] + " " + word).strip()
                    if draw.textlength(whole, font=label) > cell - 52:
                        lines.append(word)
                    else:
                        lines[-1] = whole
                name = "\n".join(lines[:2])
            draw.multiline_text((x+46, y+h+17), name, font=label, fill=colors["bone"], spacing=3)
        sheets.append(f"overview-{page+1:02d}.jpg" if page else "overview.jpg")
        jpg(root / sheets[-1], sheet, 94)
    return sheets


def glyph(name):
    return f'<svg class="vey-glyph" aria-hidden="true"><use href="#i-{name}"/></svg>'


def render(src: Path, entries: list[dict], sheets: list[str], css: str, comparison: bool = False) -> str:
    groups = list(dict.fromkeys(item["group"] for item in entries))
    filters = ['<button type="button" data-filter="0" aria-pressed="true">All screens</button>']
    filters.extend(f'<button type="button" data-filter="{i}" aria-pressed="false">{escape(name)}</button>'
                   for i, name in enumerate(groups, 1))
    cards = []
    for e in entries:
        n = e["index"]
        title, group, note = (escape(e[x]) for x in ("title", "group", "note"))
        description = f'<p>{note}</p>' if note else ""
        cards.append(f'''<article data-kind="{groups.index(e["group"])+1}">
<a class="capture" href="{e["original"]}" aria-label="Inspect {title}" aria-haspopup="dialog">
<img src="{e["thumb"]}" loading="lazy" decoding="async" alt="{title}" width="{e["w"]}" height="{e["h"]}">
</a>
<div class="label"><span class="vey-eyebrow"><b>{n}</b>{group}</span>
<a class="direct" href="{e["original"]}" aria-label="Open original PNG of {title}" title="Open original PNG" target="_blank" rel="noopener">PNG {glyph("open")}</a></div>
<h2>{title}</h2>{description}</article>''')
    links = "".join(f'<a href="{name}" target="_blank" rel="noopener">Sheet {i:02d} {glyph("open")}</a>'
                    for i, name in enumerate(sheets, 1))
    values = {
        "base": css, "filters": "".join(filters), "cards": "\n".join(cards), "sheets": links,
        "comparison": '<a class="compare" href="sky.html">Compare skies</a>' if comparison else "",
        "count": str(len(entries)), "mark": (src / "mark.svg").read_text(encoding="utf8"),
        "symbols": (src / "symbols.svg").read_text(encoding="utf8"),
        "case": "Swipes.png","swipe": "data:image/png;base64," + b64encode((src.parents[1] / "Content/Story/Ink/Swipes.png").read_bytes()).decode("ascii"),
    }
    return re.sub(r"@@(\w+)", lambda m: values.get(m[1], glyph(m[1])), TEMPLATE)


def gallery_brand(source: Path, root: Path) -> None:
    # Keep the review self-contained, even when it is opened from a ZIP.
    for filename in ("Logotype.png", "Swipes.png", "BarlowCondensed-SemiBold.ttf", "OFL.txt", "Soundings.png"):
        save(root / filename, (source / filename).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--assets", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    src = args.assets.resolve(strict=True)
    css = (src / "base.css").read_text(encoding="utf-8-sig")
    colors = dict(re.findall(r"--vey-([a-z]+)\s*:\s*(#[0-9a-fA-F]{6});", css))
    entries = read_entries(root)
    gallery_brand(src.parents[1] / "Content/Story/Ink",root)
    sheets = create_images(root, entries, colors)
    comparison = all((root / folder / f"{name}.png").is_file()
                     for name in ("Files", "Walk", "Iona") for folder in ("shots", "before"))
    if comparison:
        page = (src / "sky.template").read_text(encoding="utf-8-sig")
        page = page.replace("@@base", css).replace("@@mark", (src / "mark.svg").read_text(encoding="utf8"))
        save(root / "sky.html", page.encode("utf8"))
    save(root / "index.html", render(src, entries, sheets, css, comparison).encode("utf8"))
    print(f"{len(entries)} screens, {len(sheets)} contact sheets. Open {root / 'index.html'}")


TEMPLATE = r'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#101c26">
<title>Torrid · In-game screens</title>
<style>
@@base
*{box-sizing:border-box}
[hidden]{display:none!important}
html{scrollbar-gutter:stable}
body.vey-shell{margin:0;background:radial-gradient(ellipse at 18% -10%,var(--vey-steel),transparent 58%),linear-gradient(150deg,var(--vey-night),var(--vey-deep)) fixed;min-height:100dvh}
body:has(dialog[open]){overflow:hidden}
h1,h2,p{margin:0}
a{text-decoration:none;color:inherit}
a:hover{color:var(--vey-active)}
button,input{font:inherit;color:inherit}
button{background:none;padding:0;border:0;cursor:pointer;touch-action:manipulation}
button:hover{color:var(--vey-active)}
button:disabled{opacity:.4;cursor:default}
header,main,footer{margin:auto;width:min(92%,1840px)}
header,.head,.row,nav,.label,footer,.tools,.controls,.status,dialog .key{display:flex;align-items:center}
body:before,body:after,.rail{content:"";display:block;height:7px;background:repeating-linear-gradient(90deg,var(--vey-line) 0 1px,transparent 1px 10px)}
body:before,body:after{border-top:1px solid var(--vey-hair)}
header{padding:clamp(20px,3vw,52px) 0 22px;gap:28px}
.head{gap:18px}
.head>svg{width:clamp(58px,6vw,88px);height:auto;flex:none}
h1.vey-title{font-size:clamp(2.5rem,4vw,4.3rem);margin-top:5px}
h1 em{font-weight:normal;color:var(--vey-brass)}
.rail{flex:1}
.status{gap:14px;font:500 .84rem/1.3 var(--vey-label);color:var(--vey-mute)}
.status kbd{margin-right:2px;color:var(--vey-bone)}
.row{gap:18px;padding:12px 0 14px;border-top:1px solid var(--vey-line);border-bottom:1px solid var(--vey-line);justify-content:space-between;flex-wrap:wrap}
nav{gap:6px;flex-wrap:wrap;flex:1}
nav button,.direct,.controls button,.controls a,footer a{font:500 .78rem/1.35 var(--vey-label);letter-spacing:.095em;text-transform:uppercase}
nav button{min-height:44px;padding:8px 18px;border:1px solid var(--vey-line);color:var(--vey-bone);background:linear-gradient(160deg,#192f3b,#101d26)}
nav button:hover{border-color:var(--vey-active)}
nav button[aria-pressed=true]{position:relative;color:var(--vey-active);border-color:#79d9cf8a;background:linear-gradient(115deg,#285057,#163640);box-shadow:inset 0 -2px var(--vey-active)}
nav button[aria-pressed=true]:after{content:"";position:absolute;left:calc(50% - 4px);bottom:-5px;width:7px;height:7px;transform:rotate(45deg);background:var(--vey-active);border:1px solid var(--vey-night);box-shadow:0 0 0 1px var(--vey-brass)}
.search{display:flex;align-items:center;min-height:44px;background:#05131c91;border-bottom:1px solid var(--vey-hair);padding:0 12px;min-width:0;gap:10px}
.search svg{color:var(--vey-brass);width:21px}
.search input{background:none;border:none;width:clamp(150px,15vw,290px);min-width:0;padding:7px 0;font-size:1.07rem}
.search input::placeholder{color:var(--vey-mute)}
.search:focus-within{outline:2px solid var(--vey-active);outline-offset:3px}
.search input:focus-visible{outline:none;box-shadow:none}
.count .compare{font:500 .82rem/1.24 var(--vey-label);letter-spacing:.075em;text-transform:uppercase;color:var(--vey-brass);padding:10px 0;text-decoration:underline;text-underline-offset:5px}
.count{display:flex;align-items:center;flex-wrap:wrap;gap:4px 18px;margin:22px 0 18px}
.count:after{content:"";flex:auto;height:1px;background:linear-gradient(90deg,var(--vey-line),transparent 78%)}
.count b{font-variant-numeric:tabular-nums;color:var(--vey-active)}
.count button{min-height:44px;color:var(--vey-active)}
#grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(390px,100%),1fr));gap:32px clamp(22px,2vw,42px);margin-bottom:40px}
article{min-width:0;overflow-wrap:anywhere}
article:only-child{max-width:920px}
.capture{display:block;background:#07131d;position:relative;box-shadow:0 12px 24px #0004,0 0 0 1px var(--vey-hair);cursor:zoom-in}
.capture img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:contain}
.capture:before,.capture:after{content:"";position:absolute;pointer-events:none;width:22px;height:17px;border:2px solid var(--vey-brass)}
.capture:before{top:-3px;left:-3px;border-width:2px 0 0 2px}
.capture:after{bottom:-3px;right:-3px;border-width:0 2px 2px 0}
.capture:hover,.capture:focus-visible{box-shadow:0 0 0 2px var(--vey-active),0 4px 30px #23585eab}
.label{justify-content:space-between;gap:12px;margin-top:7px}
.vey-eyebrow b{font-weight:500;color:var(--vey-active);margin-right:10px;border-right:1px solid var(--vey-hair);padding-right:10px}
.direct,footer a,.controls a,.controls button{color:var(--vey-mute);display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:44px;min-width:44px}
a.direct{font-size:.68rem;letter-spacing:.15em}
.direct svg,footer svg,.controls svg{width:18px;height:18px}
h2{font:400 clamp(1.5rem,2.1vw,2.05rem)/1.14 var(--vey-heading);text-wrap:balance}
article p,#desc{margin-top:8px;max-width:70ch;color:#c4d2cf;font-size:1.07rem;line-height:1.43}
footer{gap:0 18px;padding:14px 0 20px;flex-wrap:wrap;border-top:1px solid var(--vey-line)}
footer .vey-eyebrow{margin-right:auto}
#empty{margin:8vh 0}
#empty p{margin:10px 0 20px}
dialog{inset:0;width:98vw;max-width:98vw;height:97dvh;max-height:97dvh;margin:auto;background:#08161f;color:var(--vey-bone);padding:7px;border:12px solid var(--vey-brass);border-image:url("@@case") 132 100 118 96 / 24px stretch;overflow:hidden}
dialog::backdrop{background:#03101bfd}
dialog[open]{display:grid;grid-template-rows:auto minmax(0,1fr) auto}
.tools{padding:4px 13px 12px;gap:18px;justify-content:space-between}
.tools h2{font-size:clamp(1.2rem,2.2vw,1.75rem);margin-top:2px;overflow-wrap:anywhere}
.tools>div:first-child{min-width:0}
.controls{gap:6px;flex-shrink:0}
.controls button,.controls a{color:var(--vey-bone);border:1px solid var(--vey-line);background:linear-gradient(165deg,#1e3744,#0e1c26);padding:0 11px}
.controls button:not(:disabled):hover,.controls a:hover{border-color:var(--vey-active);color:var(--vey-active)}
.controls a{color:var(--vey-brass)}
.controls #shrink,.controls #grow{padding:0}
.controls #close{margin-left:12px}
#fit{font-variant-numeric:tabular-nums;min-width:68px}
#canvas{display:flex;align-items:safe center;justify-content:safe center;min-width:0;min-height:0;background:#030c12;overflow:auto;scrollbar-color:#8d7a53 #091723;overscroll-behavior:contain}
#canvas:focus-visible{outline-offset:-2px}
#canvas img{display:block;max-width:none;max-height:none;flex:none;user-select:none;touch-action:pan-x pan-y;cursor:zoom-in}
#canvas.zoomed img{cursor:grab}
#canvas.pan img{cursor:grabbing}
#meta{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:10px 13px 3px}
#desc{margin:0;max-width:none;max-height:13vh;overflow:auto;overflow-wrap:anywhere}
#size{font:400 .8rem var(--vey-label);letter-spacing:.06em;color:var(--vey-mute);white-space:nowrap}
@media(min-width:1500px){#grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:1120px){.status{display:none}.row{display:grid;grid-template-columns:1fr}.search input{flex:1}.search{order:-1}}
@media(max-width:900px){.tools{align-items:start;flex-direction:column;gap:9px;padding:8px 9px}.controls{width:100%;gap:4px}.controls #close{margin-left:auto}.tools h2{max-height:12vh;overflow:auto}.tools .vey-eyebrow{font-size:.66rem}.controls #direct{font-size:.7rem}.row{gap:12px}.rail{display:none}}
@media(max-width:630px){header,main,footer{width:90%}.head{gap:11px}.head>svg{width:46px}.head .vey-eyebrow{font-size:.63rem}h1.vey-title{font-size:clamp(1.82rem,7.8vw,2.6rem)}nav button{font-size:.68rem;letter-spacing:.05em;padding:7px 12px}#grid{row-gap:26px}.count{margin:13px 0 18px}.count:after{display:none}.count button{margin-left:auto}.tools{padding:0 4px 6px}.controls{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:2px}.controls :is(button,a,#fit){min-width:0;padding:0;font-size:.69rem;letter-spacing:.02em}.controls #close{margin-left:0}.controls #direct span{display:none}#meta{display:block;padding:7px 4px 0}#desc{font-size:.98rem}dialog{border-width:6px;padding:7px;border-image-width:14px}footer .vey-eyebrow{width:100%}}
@media(max-height:480px){.tools{flex-direction:row;align-items:center;padding:0 4px 5px}.controls{display:flex;width:auto}.controls button,.controls a{font-size:.64rem;padding:0;min-width:36px;min-height:38px}.controls #close{margin-left:0}.tools .vey-eyebrow,#meta,.controls #direct span{display:none}.tools h2{font-size:1rem}.controls #fit{min-width:45px}dialog{padding:5px;border-width:5px;border-image-width:12px}.controls :is(button,a,#fit){min-width:34px}}

@font-face{font-family:Letter;src:url('BarlowCondensed-SemiBold.ttf') format('truetype')}
body.vey-shell{background:linear-gradient(180deg,#070c1066,#060d11ee 77vh),url('Soundings.png') center top / 100% auto fixed no-repeat,#0a1014}
body:before,body:after,.rail,.capture:after,.capture:before,nav button[aria-pressed=true]:after{display:none}
header{justify-content:space-between;padding:34px 0 25px}
.logo{width:clamp(114px,19vw,272px);height:auto;display:block}
h1.vey-title{font:400 clamp(1.4rem,2.15vw,2.65rem)/1.03 Letter,sans-serif;letter-spacing:.044em;text-transform:uppercase;color:var(--vey-bone);margin:0;border-left:2px solid #a7452f;padding:3px 0 3px 22px}
.head{gap:24px}
nav{gap:4px}
nav button,nav button[aria-pressed=true],nav button:hover{position:relative;isolation:isolate;color:#f6ecde;font:400 1.19rem/1.1 Letter,sans-serif;letter-spacing:.028em;border:0;box-shadow:none;background:none;padding:8px 16px}
nav button[aria-pressed=true]{color:#101516}
nav button[aria-pressed=true]:before{content:"";position:absolute;inset:3px -3px;z-index:-1;background:#f3e8d0;mask:url('@@swipe') center 52%/100% 385% no-repeat;transform:rotate(-1deg)}
nav button:hover:not([aria-pressed=true]){color:#f4b887}
.vey-eyebrow,.count .compare,.direct,footer a{font-family:Letter,sans-serif;font-weight:400;letter-spacing:.07em;font-size:1rem}
.count b,.vey-eyebrow b,a:hover,.count .compare,.direct{color:#e6b18c}
#grid{gap:34px clamp(19px,2vw,35px)}
.capture,.capture img{border:0;box-shadow:none}
.capture:hover,.capture:focus-visible{outline:2px solid var(--vey-brass);outline-offset:3px}
dialog{border:1px solid #81705a;border-image:none;background:#101519}
@media(max-width:660px){header{padding:23px 0 18px}.head{gap:14px}h1.vey-title{font-size:1.22rem;padding-left:14px}nav button,nav button:hover,nav button[aria-pressed=true]{font-size:1.04rem;padding:9px 12px}.vey-eyebrow,.count .compare,.direct{font-size:.86rem}.count{gap:4px 14px}.status{display:none}}

@media print{body.vey-shell{background:white;color:#12232c}header,main{width:100%}header{padding:0}.row,footer,dialog,.status,.direct,.count{display:none!important}#grid{grid-template-columns:1fr 1fr;gap:12mm 8mm}article{break-inside:avoid}.label{margin:6px 0}h2{font-size:15pt}article p,.vey-eyebrow,.vey-eyebrow b{color:#12232c;font-size:9pt}.capture{box-shadow:none}}
</style></head>
<body class="vey-shell">
@@symbols
<header>
<div class="head"><img class="logo" alt="Torrid" src="Logotype.png"><h1 class="vey-title">In-game screens</h1></div>
<div class="rail"></div>
<div class="status"><span><kbd class="vey-key">←</kbd> <kbd class="vey-key">→</kbd> Browse</span><span><kbd class="vey-key">+</kbd> <kbd class="vey-key">−</kbd> Zoom</span><span><kbd class="vey-key">Esc</kbd> Close</span></div>
</header>
<main>
<div class="row"><nav aria-label="Screen groups">@@filters</nav>
<label class="search">@@list<input type="search" aria-label="Find a screen" placeholder="Find a screen" id="query" autocomplete="off"></label></div>
<div class="count"><span class="vey-eyebrow" aria-live="polite"><b id="number">@@count</b> of @@count captures</span><button id="reset" hidden>Clear filters</button>@@comparison</div>
<div id="grid">@@cards</div>
<div id="empty" hidden><h2>No matching screens</h2><p>Choose a different group or try another search.</p><button class="vey-button" id="clear">Show all screens</button></div>
</main>
<footer><span class="vey-eyebrow">Contact sheets</span>@@sheets</footer>
<dialog id="viewer" aria-labelledby="title">
<div class="tools">
<div><div class="vey-eyebrow" id="section"></div><h2 id="title"></h2></div>
<div class="controls">
<button id="prev" aria-label="Previous screen" title="Previous screen (←)">@@back</button>
<button id="next" aria-label="Next screen" title="Next screen (→)">@@arrow</button>
<button id="shrink" aria-label="Zoom out" title="Zoom out (−)">@@minus</button>
<button id="fit" title="Switch between fit and actual size" aria-label="Switch between fit and actual size">Fit</button>
<button id="grow" aria-label="Zoom in" title="Zoom in (+)">@@plus</button>
<a id="direct" aria-label="Open original PNG" title="Open original PNG" target="_blank" rel="noopener"><span>PNG</span>@@open</a>
<button id="close" aria-label="Close" title="Close (Esc)" autofocus>@@close</button>
</div>
</div>
<div id="canvas" tabindex="0" role="region" aria-label="Screenshot. Drag to pan an enlarged view."><img id="image" alt="" draggable="false"></div>
<div id="meta"><p id="desc"></p><span id="size"></span></div>
</dialog>
<script>
'use strict';
const el=id=>document.getElementById(id);
const cards=[...document.querySelectorAll('#grid article')];
const groups=[...document.querySelectorAll('[data-filter]')];
const query=el('query'), dialog=el('viewer'), canvas=el('canvas'), image=el('image');
const names=cards.map(card=>card.textContent.toLowerCase().replace(/\s+/g,' '));
const key=card=>'#'+card.querySelector('.capture').getAttribute('href').slice(6);
let visible=cards.slice(),group='0',current=null,scale=1,fit=1,drag=null;
function filter(n){
 group=n;
 const terms=query.value.trim().toLowerCase().split(/\s+/);
 groups.forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.filter===group));
 visible=cards.filter((card,i)=>{
  card.hidden=(group!=='0'&&card.dataset.kind!==group)||!terms.every(term=>names[i].includes(term));
  return !card.hidden;
 });
 el('number').textContent=visible.length;
 el('empty').hidden=visible.length!==0;
 el('reset').hidden=group==='0'&&!query.value;
}
function clearFilters(){query.value='';filter('0');query.focus()}
query.oninput=()=>filter(group);
el('clear').onclick=el('reset').onclick=clearFilters;
groups.forEach(btn=>btn.onclick=()=>filter(btn.dataset.filter));
function zoom(next,centre){
 const w=Number(image.dataset.w),h=Number(image.dataset.h);
 const x=centre?.[0]??(canvas.scrollLeft+Math.min(canvas.clientWidth,image.width)/2)/image.width;
 const y=centre?.[1]??(canvas.scrollTop+Math.min(canvas.clientHeight,image.height)/2)/image.height;
 fit=Math.min(canvas.clientWidth/w,canvas.clientHeight/h,1);
 scale=Math.max(fit,Math.min(next||fit,4));
 image.width=Math.max(1,Math.floor(w*scale));image.height=Math.max(1,Math.floor(h*scale));
 canvas.scrollLeft=image.width*x-canvas.clientWidth/2;canvas.scrollTop=image.height*y-canvas.clientHeight/2;
 canvas.classList.toggle('zoomed',scale>fit);
 el('fit').textContent=scale===fit?'Fit':Math.round(scale*100)+'%';
 el('shrink').disabled=scale===fit;
 el('grow').disabled=scale>=4;
}
function setKey(hash){
 try{history.replaceState(null,'',location.href.split('#')[0]+hash)}catch{}
}
function inspect(card){
 current=card;
 const thumb=card.querySelector('img'), anchor=card.querySelector('.capture');
 const w=thumb.getAttribute('width'),h=thumb.getAttribute('height');
 el('section').textContent=card.querySelector('.vey-eyebrow').lastChild.textContent+'   /   '+(visible.indexOf(card)+1)+' of '+visible.length;
 el('title').textContent=thumb.alt;el('desc').textContent=card.querySelector('p')?.textContent||'';
 el('size').textContent=w+' × '+h;
 el('direct').href=anchor.href;
 el('prev').disabled=el('next').disabled=visible.length<2;
 image.dataset.w=w;image.dataset.h=h;
 image.alt=thumb.alt;image.src=anchor.href;
 if(!dialog.open)dialog.showModal();
 zoom(0,[.5,.5]);setKey(key(card));
}
function move(offset){
 if(visible.length>1)inspect(visible[(visible.indexOf(current)+visible.length+offset)%visible.length]);
}
cards.forEach(card=>card.querySelector('.capture').onclick=e=>{
 if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||!dialog.showModal)return;
 e.preventDefault();inspect(card);
});
el('prev').onclick=()=>move(-1);el('next').onclick=()=>move(1);
el('close').onclick=()=>dialog.close();
el('fit').onclick=()=>zoom(scale===fit?1:0);
el('grow').onclick=()=>zoom(scale*1.5);
el('shrink').onclick=()=>zoom(scale/1.5);
dialog.onclose=()=>{
 drag=null;canvas.classList.remove('pan');setKey('');
 current?.querySelector('.capture').focus();
 image.removeAttribute('src');
};
canvas.onpointerdown=e=>{
 if(e.pointerType!=='mouse'||e.button!==0||scale===fit)return;
 drag={x:e.clientX,y:e.clientY,a:canvas.scrollLeft,b:canvas.scrollTop};
 canvas.setPointerCapture(e.pointerId);canvas.classList.add('pan');
};
canvas.onpointermove=e=>{
 if(drag){canvas.scrollLeft=drag.a+drag.x-e.clientX;canvas.scrollTop=drag.b+drag.y-e.clientY}
};
canvas.onlostpointercapture=()=>{drag=null;canvas.classList.remove('pan')};
image.onclick=e=>{
 if(scale!==fit)return;
 const rect=image.getBoundingClientRect();
 zoom(fit===1?1.5:1,[(e.clientX-rect.x)/rect.width,(e.clientY-rect.y)/rect.height]);
};
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 if(!dialog.open){
  if(e.key==='/'&&e.target!==query){e.preventDefault();query.focus()}
  if(e.target===query&&e.key==='Enter'&&visible.length){e.preventDefault();inspect(visible[0])}
  return;
 }
 switch(e.key){
  case 'ArrowLeft':move(-1);break;
  case 'ArrowRight':move(1);break;
  case '+':case '=':zoom(scale*1.5);break;
  case '-':zoom(scale/1.5);break;
  case '0':zoom(0);break;
  case '1':zoom(1);break;
  case 'Home':inspect(visible[0]);break;
  case 'End':inspect(visible.at(-1));break;
  default:return;
 }
 e.preventDefault();
});
window.addEventListener('resize',()=>{if(dialog.open)zoom(scale===fit?0:scale)});
function followHash(){
 const match=cards.find(card=>key(card)===location.hash);
 if(match){if(match.hidden){query.value='';filter('0')}inspect(match)}
 else if(dialog.open)dialog.close();
}
window.addEventListener('hashchange',followHash);
filter('0');followHash();
</script>
</body></html>
'''

if __name__ == "__main__":
    main()
