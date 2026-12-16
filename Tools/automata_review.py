"""Build an offline art review from native captures, receipt hashes and the measured rig budget."""
from pathlib import Path
import html, json, re
root=Path(__file__).resolve().parents[1]
base=root/'Art/Service'
models=json.loads((base/'Native/Index.json').read_text())
metrics=(root/'Previews/City/Production.md').read_text()
head="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Working automata · Torrid</title>
<style>
*{box-sizing:border-box}html{color-scheme:dark;background:#151813;color:#efe8d9;font:17px/1.55 system-ui,sans-serif}
body{margin:0 auto;width:min(1280px,92vw);padding:20px 0 60px}header,footer,nav,aside{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px 25px}
header,footer{padding:13px 0;border-block:1px solid #575a50;font-size:15px}
a{color:#edc789;text-decoration-thickness:1px;text-underline-offset:4px}a:hover{color:white}
h1,h2{font:normal clamp(46px,7vw,96px)/1 Georgia,serif;letter-spacing:-.04em;margin:30px 0 16px}
h2{font-size:clamp(31px,4vw,52px);margin:8px 0}p{max-width:65ch;color:#c9c6ba}
small,figcaption,b{font:600 12px/1.6 system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#d9b776}
figure{margin:0;min-width:0}img,video{display:block;width:100%;height:auto}figcaption{margin:9px 0}
article{border-top:1px solid #575a50;padding:32px 0;scroll-margin-top:8px}main{margin:35px 0}
.compare{display:grid;gap:24px;grid-template-columns:9fr 16fr;align-items:start;margin:24px 0 10px}
.chapters{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin:29px 0}video{aspect-ratio:16/9;background:#0d0e0b}
aside{font-size:14px;color:#ccc7b8}strong{font-weight:500;color:white}
@media(max-width:700px){.compare,.chapters{display:block}img[width="2048"]{width:min(100%,350px)}figure{margin:12px 0 24px}h1{font-size:50px}}
</style>
<header><b>Torrid &nbsp; / &nbsp; Art review</b><nav><a href="Foundry.html">Inspect the rigs</a><a href="StormFlight.html">Field guide</a><a href="Districts.html">City</a><a href="SurfaceReview.html">Materials</a></nav></header>
<h1>Working automata</h1>
<p>Four trades in a city that measures water by the cup. Compare each original fal concept with the same design in a Windows gameplay capture. Open either image at full size.</p>
<nav><a href="#Cicada">Storm cicada</a><a href="#Dew">Rain heron</a><a href="#Sweep">Brass gleaner</a><a href="#Porter">Parcel owl</a><a href="#Mole">Sluice mole</a></nav>
<main><video preload="metadata" controls playsinline src="../Previews/City/Service.mp4" poster="../Previews/City/Mole.png"></video>
<p>Press <strong>K</strong> to locate a machine, then <strong>G</strong> nearby to request priority. The film shows the four service exchanges with their mechanical cues mixed back in.</p></main>
<article id="Cicada"><small>00 &nbsp; / &nbsp; Kettle Mile</small><h2>Storm cicada</h2>
<p>The warden measures 80 mm from wingtip to wingtip. A crank draws the slider through two millimetres of travel. At a roost press <strong>T</strong> and hold the right mouse button for the gear train.</p>
<div class="chapters"><figure><video controls playsinline preload="none" poster="../Art/Service/ClockworkDrive.png" src="../Previews/City/Clockwork.mp4"></video><figcaption>Blender &nbsp; / &nbsp; Slow motion</figcaption></figure>
<figure><video controls playsinline preload="none" poster="../Previews/Flight/Drive.png" src="../Previews/City/Flight.mp4"></video><figcaption>Unreal &nbsp; / &nbsp; In flight</figcaption></figure></div>
<aside><span>24 and 16 teeth &nbsp; · &nbsp; 4 mm rod &nbsp; · &nbsp; 2,236 drive triangles</span><a href="../Art/Service/Clockwork.blend">Editable Blender study</a></aside></article>"""
notes={
    'Dew':('Rain heron','Kettle Mile','Osric checks the water gauge beneath the condenser. Its wind rotor sits behind the long enamel neck to leave room for the beak.','14'),
    'Sweep':('Brass gleaner','The Rushes','Corin needs pump teeth before the smelters take the scrap. Two brushes turn against one another and drop to the paving at the end of the run.','17'),
    'Porter':('Parcel owl','Cold Foundry','Ludo checks a parcel of ice bound for the clinic. Watch the rails under the box slide forward and the carrier tilt as it presents the load.','19'),
    'Mole':('Sluice mole','The nameless market','Bero checks the bypass in the narrow aisle behind the scales. A jointed light scans the fittings. The other three levels run without an attendant.','21')}
stops=json.loads((root/'Previews/City/City.json').read_text())['names']
log=(root/'Saved/Logs/ServiceFilm.log').read_text(errors='replace')
locations={int(k):int(i) for k,i in re.findall(r'VEY service film (\d+) stop=(-?\d+)',log)}
assert len(locations)==4
parts=[head]
for i,code in enumerate(notes):
    row=next(r for r in models if r['code']==code)
    name,place,description,seconds=notes[code]
    if locations[i]>=0: place=html.escape(stops[locations[i]])
    tris=next(line for line in metrics.splitlines() if line.startswith('| '+code+' |')).split('|')[6].strip()
    dimensions=' × '.join(str(round(n,1)) for n in row['cm'])
    parts.append(f"""<article id="{code}"><small>0{i+1} &nbsp; / &nbsp; {place} &nbsp; · &nbsp; {seconds} s round</small>
<h2>{name}</h2><p>{description}</p>
<div class="compare"><figure><a href="../Art/Service/{code}.png"><img width="2048" height="2048" loading="lazy" alt="{name} concept" src="../Art/Service/{code}.png"></a><figcaption>Original concept</figcaption></figure>
<figure><a href="../Previews/City/{code}.png"><img loading="lazy" width="1600" height="900" alt="{name} in {place}" src="../Previews/City/{code}.png"></a><figcaption>Unreal &nbsp; / &nbsp; Windows gameplay</figcaption></figure></div>
<aside><span>Body &nbsp; {dimensions} cm &nbsp; · &nbsp; {row['triangles']:,} triangles + {tris} for fittings &nbsp; · &nbsp; 3 maps at 4096²</span>
<a href="Foundry.html#{code}">Casing and clockwork</a><a href="../Art/Service/Rigged/{code}.glb">Animated GLB</a></aside></article>""")
parts.append('<footer><span>Greater Vey &nbsp; / &nbsp; Water Office</span><a href="../Previews/City/Service.mp4">Open the recording</a></footer></html>')
page='\n'.join(parts)
for file in re.findall(r'(?:poster|href|src)="([^"]+)"',page):
    if file.startswith('#'):assert 'id="'+file[1:]+'"' in page
    else:
        url,_,anchor=file.partition('#')
        target=root/'Docs'/url
        assert target.is_file(),file
        if anchor:assert f'id="{anchor}"' in target.read_text(encoding='utf-8-sig'),file
(root/'Docs/Automata.html').write_text(page,encoding='utf-8')
print('PASS four model comparisons, clockwork and flight, local links')
