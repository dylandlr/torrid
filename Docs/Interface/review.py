"""Check the two local UI comparison pages and portable gallery. Pass --apply to refresh."""
import argparse
import csv
import html
from html import escape as esc
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

from shots import read_entries, save

KIT = Path(__file__).resolve().parent
GALLERY = KIT.parents[1] / "Previews" / "Interface"
BUNDLE = GALLERY.parent / "Torrid UI screenshots.zip"


def comparison(views):
    prev='../../Previews/Interface/previous/'
    now='../../Previews/Interface/shots/'
    items = []
    for n, r in enumerate(views, 1):
        name = r['file']
        for folder in (prev, now):
            image = KIT / folder / name
            if not image.is_file():
                raise FileNotFoundError(image)
        items.append('<option value="%s">%02d · %s / %s</option>'%(html.escape(name[:-4]),n,html.escape(r['group']),html.escape(r['title'])))
    out='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Torrid • Before and after</title>
<style>
@font-face{font-family:Barlow;src:url("../../Content/Story/Ink/BarlowCondensed-SemiBold.ttf")}
*{box-sizing:border-box}body{margin:0;color:#f6eed7;background:#0a1218 url("../../Content/Story/Ink/Soundings.png") center top/cover fixed;font:18px Georgia,serif;min-height:100vh}
body:before{content:"";position:fixed;inset:0;background:#07121cc4;z-index:-1}
main{padding:clamp(15px,3.2vw,76px);max-width:3350px;margin:auto}
a{color:inherit;text-underline-offset:4px}a:hover,button:hover{color:#93e3d6}
header,nav,figcaption,footer{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
header,figcaption,footer{justify-content:space-between}
header,button,select,figcaption,footer{font:clamp(17px,1.4vw,26px) Barlow,Arial,sans-serif;letter-spacing:.04em;text-transform:uppercase}
header img{display:block;width:clamp(140px,16vw,320px)}
nav{gap:6px;max-width:100%}button,select{background:#0c171df0;border:1px solid #d1b07777;padding:9px;color:inherit;cursor:pointer;min-height:46px}
button{min-width:46px}select{max-width:100%;text-transform:none}
:focus-visible{outline:3px solid #95e4d4;outline-offset:2px}
section{display:grid;grid-template-columns:1fr 1fr;gap:1.8vw;margin:2vw auto}
figure{margin:0;min-width:0}figure img{display:block;width:100%;height:auto;aspect-ratio:16/9;box-shadow:0 12px 24px #0007;cursor:zoom-in}
figcaption{margin-bottom:12px;color:#dabc86}figure+figure figcaption{color:#8fdbcd}small{color:#c8cdc2;font-size:80%}
footer{border-top:1px solid #d1b07766;padding:20px 0;color:#dabc86}
h1{font:normal clamp(25px,3vw,50px) Georgia,serif;margin:1.6vw 0 0}
@media(max-width:890px){section{grid-template-columns:1fr;gap:24px;margin:20px 0}nav{display:grid;grid-template-columns:46px minmax(0,1fr) 46px;width:100%}h1{margin-top:24px}footer{font-size:16px}}
</style>
<main><header><img alt="Torrid" src="../../Content/Story/Ink/Logotype.png"><nav><button aria-label="Previous screen" id="prev">←</button>
<select id="pick" aria-label="Screen">'''    +'\n'.join(items)+'''</select><button id="next" aria-label="Next screen">→</button></nav></header>
<h1 aria-live="polite"></h1>
<section><figure><figcaption>Previous design <small>1600 × 900</small></figcaption><a><img alt="Previous design"></a></figure>
<figure><figcaption>Current design <small>1600 × 900</small></figcaption><a><img alt="Current design"></a></figure></section>
<footer><a href="Screen%20studies.html">Visual guide studies</a><small>Use ← and → to browse or open either image at full size</small><a href="../../Previews/Interface/index.html">All screens</a></footer></main>
<script>
const pick=document.querySelector('#pick'),files=[...pick.options].map(opt=>opt.value);
function show(){
 const i=Math.max(0,files.indexOf(location.hash.slice(1)));pick.selectedIndex=i;
 const title=pick.options[i].text.split(' / ').slice(1).join(' / ');
 document.querySelector('h1').textContent=title;
 document.querySelectorAll('figure a').forEach((a,n)=>{
   a.href=['''    +json.dumps(prev)+','+json.dumps(now)+'''][n]+files[i]+'.png';
   const img=a.querySelector('img');img.alt=title+(n?' • Current':' • Previous');img.src=a.href;
 });
}
function step(diff){location.hash=files[(pick.selectedIndex+diff+files.length)%files.length]}
pick.onchange=()=>location.hash=pick.value;
document.querySelector('#prev').onclick=()=>step(-1);
document.querySelector('#next').onclick=()=>step(1);
window.onkeydown=e=>{if(e.altKey||e.metaKey||e.ctrlKey||e.target===pick)return;if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();step(e.key==='ArrowLeft'?-1:1)}};
window.onhashchange=show;show();
</script></html>'''

    return out.encode("utf-8")


def reference_studies(original):
    with (original / "Catalog.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = {row["local"]: row for row in csv.DictReader(source)}
    keys = [
        ('Title', 'Media/Interface-art/dishonored-2-main-menu.jpg', 'Title screen','One figure against the scale of the city. The brass orrery and the red sash draw the eye to the right. The menu occupies the unlit left edge of the painting.'),
        ('Files', 'Media/Interface-captures/save-game.webp', 'Story files','The menu sits in the shadow below the ferry. Each save gets one line. A broad sweep of ivory follows the active file.'),
        ('Settings', 'Media/Interface-captures/options.webp', 'Settings','Condensed capitals shorten the distance between the setting and its value. The object at the right changes with the selected setting.'),
        ('Pause', 'Media/Interface-captures/pause-menu.webp', 'Intermission','A dark swath leaves the paused scene visible at the edge. Only the current action takes a full stroke of pale paint.'),
        ('OriginClerk', 'Media/Interface-captures/new-game.webp', 'Choosing a trade','The painted still life changes with the highlighted trade. Its tools give each choice a recognizable silhouette.'),
        ('Iona', 'Media/Interface-art/dishonored-2-dialogue.jpg', 'Conversation','The actor keeps the foreground. The dark edge carries the speaker and replies, and the same pale selection marks the response you will give.'),
        ('Book', 'Media/Interface-art/dishonored-2-lore-and-maps.jpg', 'Field journal','Illustrated tabs lead to the two pages you can open. The page beneath separates what happened from where you can act next.'),
        ('Seed', 'Media/Interface-captures/inventory.webp', 'Personal effects','Look first at the shape of an object and then its name. The text explains what you can still do with it.'),
        ('Residents', 'Media/BioShock-2/Interface/workshop-map.png', 'Residents','A short list beside the street plan connects a name to a place. A different marker distinguishes the person you follow from your own position.'),
        ('Walk', 'Media/Interface-captures/new-objective.webp', 'Exploration','The current objective occupies a single corner. Compass bearings and the local target leave the horizon clear.'),
        ('Bell', 'Media/BioShock-2/Interface/delta-hud.png', 'The Ninth Bell','The two gauges take different colors and share a mechanical surround. The center stays open for the moths.'),
        ('Boat', 'Media/BioShock-2/Interface/machine-hacking.png', 'At the helm','The speedometer borrows the immediately readable sweep of a needle. The dial responds to the launch as it gains speed.'),
        ('Region-Tram', 'Media/Interface-art/dishonored-2-lore-and-maps.jpg', 'Regional tram','The inked route and stop list occupy one side. A street grid on the other side follows the player.'),
        ('Region-Decision', 'Media/Interface-captures/confirmation.webp', 'A decision underground','The record pauses play and puts the choice and its cost in the same view.')]

    def url(i):
        image = (original / i).resolve(strict=True)
        if not image.is_relative_to(original):
            raise ValueError(i)
        return image.as_uri()

    def capture(k):
        return '../../Previews/Interface/shots/' + k + '.png'

    cards = []
    for n, (k, i, t, d) in enumerate(keys, 1):
        a = rows[i]
        ref = esc(a['game']+' · '+a['title'])
        cards.append(f'''<article id="{k}">
 <div class="intro"><span>{n:02}</span><h2>{esc(t)}</h2></div>
 <div class="plates">
 <a href="{capture(k)}"><small>TORRID &ensp; / &ensp; IN GAME</small><img loading="lazy" alt="{esc(t)}" src="{capture(k)}" width="1600" height="900"></a>
 <section><a href="{url(i)}"><small>VISUAL ARCHIVE</small><img loading="lazy" alt="{ref}" src="{url(i)}"></a>
 <a class="source" href="{esc(a['url'])}">{ref} ↗</a>
 <p>{esc(d)}</p></section></div></article>'''    )
    page='''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Torrid · Interface studies</title>
<style>
@font-face{font-family:Label;src:url('../../Content/Story/Ink/BarlowCondensed-SemiBold.ttf')}
@font-face{font-family:Book;src:url('../../Content/Story/crimsonpro.ttf')}
*{box-sizing:border-box}
html{background:#0d171c;color:#ede8d7}
body{margin:0 auto;font:22px/1.3 Book,Georgia,serif}
main,nav,header>div{width:min(92%,1720px);margin:auto}
header{background:linear-gradient(90deg,#0b1315 0%,transparent 62%),linear-gradient(0deg,#0d171c,transparent 45%),url('../../Content/Story/Ink/Descent.png') center 51%/cover;padding:clamp(72px,10vw,150px) 0 8vh}
header img{display:block;width:min(50%,335px)}
nav{display:flex;flex-wrap:wrap;gap:26px;padding:21px 0;border-bottom:1px solid #caccab40}
nav,span,small,.source{font:clamp(17px,1.38vw,24px)/1.2 Label,Arial,sans-serif;letter-spacing:.07em;color:#deb986;text-transform:uppercase}
h1,h2,p{margin:0;font-weight:400}
h1{font-size:clamp(43px,6vw,108px);line-height:.95;margin:21px 0}
h2{font-size:clamp(32px,3.7vw,72px)}
header p{max-width:min(540px,71%);text-shadow:#000 1px 1px 5px}
p{font-size:clamp(19px,1.55vw,29px);margin-top:.55em;color:#d0d6d1}
article{padding:56px 0 74px;border-bottom:1px solid #ffffff40}
.intro,.plates{display:flex;align-items:baseline;gap:19px}
.plates{display:grid;grid-template-columns:minmax(0,2.05fr) minmax(0,1fr);gap:3vw;align-items:start}
.plates img{width:100%;height:auto;display:block;margin:9px 0 14px}
section img{max-height:33vh;object-fit:contain;object-position:left}
.source{font-size:18px;letter-spacing:.035em}
span{color:#151a19;background:#eadeba;display:inline-flex;transform:rotate(-5deg);padding:4px 11px}
a{color:inherit;text-decoration:none}a:hover,a:focus{color:#fff;text-decoration:underline}
a:hover img{outline:1px solid #dfbd89}
small{display:inline-block;margin-top:15px;color:#a2b4b8;font-size:17px}
@media(max-width:750px){.plates{display:block}header p{max-width:100%}header{background-position:60% 50%}section img{max-width:77%}article{padding:38px 0}nav{gap:12px}}
</style></head><body><header><div><img alt="Torrid" src="../../Content/Story/Ink/Logotype.png"><h1>Interface studies</h1><p>Fourteen scenes from Vey alongside the archive images that informed their layout, lettering and controls.</p></div></header><nav><a href="../../Previews/Interface/index.html">All screens</a><a href="Before%20and%20after.html">Before and after</a><a href="#Book">Journal</a><a href="#Iona">Dialogue</a><a href="#Walk">Exploration</a><a href="#Bell">Combat</a><a href="#Region-Tram">Greater Vey</a></nav><main>'''    +'\n'.join(cards)+'</main></body></html>'

    return page.encode("utf-8")


def check_archive(files):
    with ZipFile(BUNDLE) as archive:
        if sorted(archive.namelist()) != sorted(files):
            raise ValueError("Different screenshot archive members")
        for name, path in files.items():
            if archive.read(name) != path.read_bytes():
                raise ValueError(f"Stale screenshot archive member {name}")


def gallery_bundle(entries, apply):
    # Do not include the private visual library, older builds or test profiles.
    names = ["index.html", "sky.html", "screens.json", "Exchange-test.png",
             "BarlowCondensed-SemiBold.ttf", "OFL.txt", "Logotype.png", "Soundings.png", "Swipes.png"]
    names += ["before/" + name for name in ("Files.png", "Iona.png", "Walk.png")]
    names += [p.name for p in sorted(GALLERY.glob("overview*.jpg"))]
    for row in entries:
        names += ["shots/" + row["file"], "thumbs/" + Path(row["file"]).stem + ".jpg"]
    files = {name: GALLERY / name for name in names}
    for path in files.values():
        if not path.is_file() or path.resolve() != path:
            raise ValueError(path)
    if apply:
        try:
            check_archive(files)
            return
        except (FileNotFoundError, ValueError):
            pass
        with NamedTemporaryFile(dir=BUNDLE.parent, suffix=".zip", delete=False) as temp:
            tmp = Path(temp.name)
        with ZipFile(tmp, "w") as archive:
            for name, path in files.items():
                archive.write(path, name)
        with ZipFile(tmp) as archive:
            if archive.testzip() is not None:
                raise ValueError("Screenshot ZIP failed verification")
        tmp.replace(BUNDLE)
    check_archive(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Private outputs folder containing Catalog.csv")
    parser.add_argument("--apply", action="store_true", help="Refresh the pages and the local gallery ZIP")
    args = parser.parse_args()
    views = json.loads((KIT / "screens.json").read_bytes())
    entries = read_entries(GALLERY)
    if sorted(r["file"] for r in views) != sorted(r["file"] for r in entries):
        raise ValueError("Gallery and screen manifest do not match")
    pages = {KIT / "Before and after.html": comparison(views)}
    if args.archive:
        pages[KIT / "Screen studies.html"] = reference_studies(args.archive.resolve(strict=True))
    for path, data in pages.items():
        if args.apply:
            save(path, data)
        if path.read_bytes().replace(b"\r\n", b"\n") != data.replace(b"\r\n", b"\n"):
            raise ValueError(f"Out of date {path}")
    gallery_bundle(entries, args.apply)
    print(f"Verified {len(views)} pairs, {len(pages)} comparison pages and the portable gallery ZIP")


if __name__ == "__main__":
    main()
