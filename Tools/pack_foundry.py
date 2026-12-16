"""Package a fully local review with original plates, rig files and the Windows recording."""
from pathlib import Path
import json,zipfile,hashlib,re
root=Path(__file__).resolve().parents[1]
A=root/'Art/Service'
F=root/'Previews/Foundry'
out=root/'Builds/Torrid-Foundry.zip'
roles=[
 ('Dew','Rain heron',20,20,'The roof collector lowers its beak when the pressure changes. The neck turns at three bearings and the two wing covers lift away from the tank.','The long beak and neck were posed from a front-facing casting.'),
 ('Sweep','Brass gleaner',27,18,'The visor tilts and the amber optics look down at the load as the scoop moves. A faster output shaft drives three cycles for every two turns at the input.','Reflected light in the amber glass changes with the view.'),
 ('Porter','Parcel owl',18,36,'A reduction gear slows the head to a single sweep. The two wicker panniers swing individually on their brackets.','The lenses are opal glass. The baskets, straps and hand plate follow the generated casting.'),
 ('Mole','Sluice mole',36,18,'The two red stopcocks turn about angled spindles. Green sights track the valve cycle at double the winding speed.','The casting places the nose and grille slightly differently from the illustration.')]
files=[F/'Foundry.mp4',F/'Collection.png']
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Municipal automata · Torrid</title>
<style>
*{box-sizing:border-box}html{background:#151719;color:#f2e9db;font:17px/1.55 system-ui;color-scheme:dark}
body{width:min(1450px,92vw);margin:auto;padding:32px 0 75px}
header,nav,aside,footer{display:flex;align-items:center;gap:12px 24px;flex-wrap:wrap;justify-content:space-between}
header,footer{border-block:1px solid #585855;padding:14px 0}
a{color:#efc491;text-underline-offset:5px;text-decoration-thickness:1px}a:hover{color:white}
h1,h2{font:normal clamp(45px,6.3vw,98px)/1 Georgia,serif;letter-spacing:-.042em;margin:27px 0 17px}
h2{font-size:clamp(32px,4vw,61px);margin:8px 0 19px}
p{max-width:71ch;color:#c7c7c0;margin:.6em 0 1.3em}
small,b,figcaption{color:#ddbc8b;font:600 12px/1.5 system-ui;letter-spacing:.13em;text-transform:uppercase}
article{border-top:1px solid #585855;padding:35px 0;margin-top:28px}
figure{min-width:0;margin:0}figcaption{padding:10px 0 15px}
img,video{display:block;width:100%;height:auto}
video{background:#0c0d0e}aside{font-size:15px;color:#d1cabc}
.grid,.pair,.intro{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.pair{grid-template-columns:1fr 1fr}.intro{grid-template-columns:1.65fr 1fr;gap:40px;align-items:center;margin-bottom:34px}
input{accent-color:#cf9755}button{background:none;color:#efc491;border:0;padding:5px 0;font:inherit;cursor:pointer}
button:hover{color:white}summary{cursor:pointer;margin:12px 0;color:#f2d4ab}
@media(max-width:820px){.grid,.intro,.pair{display:block}article{padding:20px 0}nav{gap:6px 16px}.intro{margin-bottom:18px}}
</style>
<header id="top"><b>Torrid &nbsp; / &nbsp; Water Office</b><nav>''' +
''.join(f'<a href="#{c}">{name}</a>' for c,name,*rest in roles)+'''</nav></header>
<h1>Municipal automata</h1>
<div class="intro"><div><video id="reel" controls playsinline preload="metadata" poster="../Previews/Foundry/SweepUE.png" src="../Previews/Foundry/Foundry.mp4"></video>
<nav>'''+''.join(f'<button onclick="let v=document.querySelector(\'#reel\');v.currentTime={i*6};v.play()">{i*6:02d}s &nbsp; {name}</button>' for i,(c,name,*rest) in enumerate(roles))+'''</nav></div>
<div><small>01 — 04 &nbsp; / &nbsp; Unreal Engine</small>
<p>Four working machines in the Windows build of Ash Stairs. The film switches between the casing and its running mechanism. The service sounds were mixed back into the capture.</p>
<p>Press <strong>K</strong> to choose a machine, then <strong>R</strong> to inspect it. Press <strong>R</strong> again to remove or replace the casing. Orbit with the arrows, hold right mouse for detail and leave with <strong>Esc</strong>. Find the mole below a street grate.</p>
<p>On a controller use D-pad down to select, D-pad right to inspect, the right stick to orbit, LT for detail and B to leave.</p></div></div>
<figure><a href="../Previews/Foundry/Collection.png"><img loading="lazy" alt="Studio lineup of the four GLBs and an exposed movement" src="../Previews/Foundry/Collection.png"></a><figcaption>Blender studio &nbsp; / &nbsp; Models enlarged individually for comparison</figcaption></figure>
<details open><summary>What the images show</summary>
<p>The left plate is the supplied fal artwork. The two square views beside it are Cycles renders of the actual rig. The wide views are Windows captures. Open any image to examine the surface.</p>
<p>One illustration gives no view behind the shell. The backs, joints, bearing clearances and gear assemblies are interpretations. The four housings retain the original 50,000 painted faces each. The 4K material maps combine recovered front detail with interpolated source textures, material masks and fine relief.</p></details>
<details><summary>Running the rigs</summary>
<p>Open a Blender 5.3 file and press Space. Frame 0 is the presentation pose. Hide the Casing collection in the Outliner to study the movement. Switch off its camera icon to exclude it from a render. The winding shaft drives the mechanism over 240 frames at 60 fps. The exported GLBs carry the same four-second movement as rigid node animation, with Casing and Clockwork branches.</p>
<p>A spring load and governor in Unreal set the rate of the winding shaft. The two toothed wheels, rocker, rod, crosshead and spring follow constrained motion. The outer joints use the same shaft angle. This is a kinematic simulation with speed and load changes. The game does not solve contact forces between individual teeth. The service chassis and work tools are separate game components.</p></details>''']
for i,(code,name,n,m,description,delta) in enumerate(roles):
    paths=[A/(code+'.png'),F/(code+'.png'),F/(code+'Drive.png'),F/(code+'UE.png'),F/(code+'DriveUE.png')]
    files.extend(paths)
    files.extend(A/'Rigged'/(code+ext) for ext in ('.glb','.blend','.json'))
    groups=json.loads((A/'Rigged'/(code+'.json')).read_text())['groups']
    tri=sum(x['triangles'] for x in groups)
    moving=sum(x['animated'] for x in groups)
    def fig(j):
        url='../'+paths[j].relative_to(root).as_posix()
        label=['Supplied reference','Blender · Casing','Blender · Gear train','Unreal · Casing','Unreal · Gear train'][j]
        return f'<figure><a href="{url}"><img loading="lazy" alt="{name}, {label}" src="{url}"></a><figcaption>{label}</figcaption></figure>'
    parts.append(f'''<article id="{code}"><small>0{i+1} &nbsp; / &nbsp; {n} to {m} teeth &nbsp; · &nbsp; {n/m:g}× output</small>
<h2>{name}</h2><p>{description} {delta}</p>
<div class="grid">{fig(0)}{fig(1)}{fig(2)}</div>
<div class="pair">{fig(3)}{fig(4)}</div>
<aside><span>{tri:,} triangles &nbsp; · &nbsp; {moving} moving groups &nbsp; · &nbsp; 3 × 4096² PBR</span>
<nav><a href="../Art/Service/Rigged/{code}.blend">Editable Blender rig</a><a href="../Art/Service/Rigged/{code}.glb">Animated GLB</a></nav></aside></article>''')
parts.append('<footer><b>Ash Stairs &nbsp; / &nbsp; Greater Vey</b><a href="#top">Back to the recording</a></footer></html>')
page=root/'Docs/Foundry.html'
body='\n'.join(parts)
page.write_text(body,encoding='utf-8')
files.append(page)
for url in re.findall(r'(?:href|src|poster)="([^"]*)"',body):
    if not url.startswith('#'):assert (page.parent/url).resolve() in files,url
assert all(p.is_file() and p.stat().st_size for p in files)
temp=out.with_suffix('.partial')
with zipfile.ZipFile(temp,'w') as z:
    for f in files:z.write(f,f.relative_to(root).as_posix())
    z.writestr('Start.txt','Extract the entire folder. Open Docs/Foundry.html in a browser. The Blender and animated GLB files under Art/Service/Rigged include their textures.\n')
with zipfile.ZipFile(temp) as z:assert not z.testzip()
temp.replace(out)
with out.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
out.with_suffix('.sha256').write_text(digest+'  '+out.name+'\n')
print('Verified',out,len(files)+1,'files',digest)
