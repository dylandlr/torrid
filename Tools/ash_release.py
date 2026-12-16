"""Make a separate Windows edition with a local player guide, verified against a clean extraction."""
import re,shutil,sys
from urllib.parse import unquote
import release

root=release.root
stage=root/'Builds/AshStairs/Windows'
archive=root/'Builds/Torrid-Ash-Stairs-Windows.zip'
proof=root/'Saved/AshStandaloneQA/Proof'

def prepare():
    assert (stage/'Torrid.exe').is_file()
    out=stage/'Gallery'
    out.mkdir(exist_ok=True)
    files={'Play Ash Stairs.cmd':root/'Tools/Play Ash Stairs.cmd',
           'Start.txt':root/'Docs/AshStart.txt',
           'Gallery/Palms.jpg':root/'Art/FirstPerson/Finish/Palms.jpg'}
    for f in ('AshWalk.mp4','AshMira.jpg','AshSalt.jpg','AshClay.jpg','AshWings.jpg'):
        files['Gallery/'+f]=root/'Previews'/f
    for name in ('Street','Pilot','Glass','Condenser','Orchard','Assay','Pear','Bell','View_seed','View_listen_wait'):
        f='Ash'+name+'.jpg'
        files['Gallery/'+f]=proof/f
    for name in ('Orr','Reeds','Exchange','Nib','Token','Workshop','Sedge','Sef','Phial'):
        files['Gallery/'+name+'-Reed.png']=root/'Previews/Reeds'/(name+'.png')
    files['Gallery/Keepers.mp4']=root/'Previews/Reeds/Keepers.mp4'
    from districts import build as district_guide
    district_guide()
    districts=(root/'Docs/Districts.html').read_text(encoding='utf-8')
    districts=re.sub(r'<a href="Reeds.html">.*?</footer>', '<a href="Five Readings.html">Field guide</a></footer>', districts)
    districts=districts.replace(",['Quest shops',28,38]","").replace("../Previews/","Gallery/")
    import json
    rows=json.loads(districts.split('const rows=',1)[1].split(',el=id',1)[0])
    districts=districts.replace(json.dumps(rows),json.dumps([[n,f,None,d] for n,f,old,d in rows[:28]]))
    (stage/'Districts.html').write_text(districts,encoding='utf-8')
    (out/'City').mkdir(exist_ok=True)
    flight=(root/'Docs/StormFlight.html').read_text(encoding='utf-8-sig')
    flight=flight.replace('../Art/Flight/Plate.png','Gallery/City/Plate.png').replace('../Previews/Flight/Dock.png','Gallery/City/Dock.png').replace('../Previews/City/','Gallery/City/')
    assert '../' not in flight
    (stage/'StormFlight.html').write_text(flight,encoding='utf-8')
    files['Gallery/City/Plate.png']=root/'Art/Flight/Plate.png'
    files['Gallery/City/Dock.png']=root/'Previews/Flight/Dock.png'
    for name in ('Clockwork.mp4','Service.mp4','Dew.png','Sweep.png','Porter.png','Mole.png'):
        files['Gallery/City/'+name]=root/'Previews/City'/name
    files['Gallery/City/Foundry.mp4']=root/'Previews/Foundry/Foundry.mp4'
    files['Gallery/City/Flight.mp4']=root/'Previews/City/Flight.mp4'
    files['Gallery/City/Walk.mp4']=root/'Previews/City/Walk.mp4'
    files['Gallery/City/Meetings.mp4']=root/'Previews/City/Meetings.mp4'
    for _,filename,_,_ in rows[:28]:
        files['Gallery/'+filename]=root/'Previews'/filename
    (out/'Copper').mkdir(exist_ok=True)
    for filename in ['Copper.mp4','Frontage.png','Font.png','Registry.png','Ornament.png','Shop.png','Coach.png']:
        files['Gallery/Copper/'+filename]=root/'Previews/Copper'/filename
    for name,src in files.items():
        shutil.copyfile(src,stage/name)
    # Only the current Windows captures ship. Keep the old materials and raw art in the studio.
    from surface_proof import generate
    generate()
    cards=[]
    for code,name in zip(('S03','S01','S02','S08','S09','S11','S04','S05','S06','A08','S10','S07'),
                         ('Mended pitcher','Winged basin','Salt fish','Ferry pilot','Cuttlefish','Condenser',
                          'Basalt','Saltbush','Orchard stump','Halite','Crystal pear','Workshop bell')):
        rel='Gallery/'+code+'.png'
        files[rel]=proof/(code+'.png')
        shutil.copyfile(files[rel],stage/rel)
        cards.append(f'<figure><a href="{rel}"><img style="width:100%" alt="{name}" src="{rel}"></a><figcaption>{name}</figcaption></figure>')
    src=(root/'Docs/AshStairs.html').read_text(encoding='utf-8-sig')
    page=src.split('<section id="cost">')[0]
    page=re.sub(r'<a href="#cost">.*?</nav>','</nav>',page)
    page=re.sub(r'<p>Open <a [^\n]*?Use the number keys outdoors', 
        '<p>In the extracted folder, double-click <b>Play Ash Stairs.cmd</b>. Use 1 through 5 outdoors',page)
    page=re.sub(r'<p class="fine">This visit keeps.*?</p>',
        '<p class="fine">Your readings last for this visit. Open <b>Torrid.exe</b> for the main story. <a href="Start.txt">All controls</a></p>',page)
    page=re.sub(r'<a class="link" href="../Art/Commissions/.*?</a>','',page)
    page=page.replace('In Unreal</a>','Inspect the seed</a><a class="link" href="Gallery/AshView_listen_wait.jpg">Listen</a>')
    page=page.replace('Scripted camera and separate mix','Earlier materials · Scripted camera and separate mix')
    page=page.replace('</nav>','<a href="#objects">Objects</a></nav>')
    page+='<section id="objects"><small>04 &nbsp; / &nbsp; Windows build</small><h2>At close range</h2><p>Hold the right mouse button while on foot to inspect the details. Select a picture to see its full size.</p><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px">'+''.join(cards)+'</div></section>'
    page=page.replace('</nav>','<a href="#claims">The claim</a></nav>')
    page+='<section id="claims"><small>05 &nbsp; / &nbsp; Kettle Mile</small><h2>One litre short</h2><p>Press 6 on the street to visit Orr &amp; Finch. Walk inside and take the claim at the scale. Nine Reeds is next door. Sef can tell you what the water office has been charging for.</p><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:14px">'
    for tag,label in [('Orr','Orr &amp; Finch'),('Reeds','Nine Reeds'),('Exchange','Weights and claims'),('Nib','Nib'),('Token','Claim token'),('Workshop','Pressure trials'),('Sedge','Sedge'),('Sef','Sef Linn'),('Phial','Pressure phial')]:
        rel='Gallery/'+tag+'-Reed.png'
        page+=f'<figure><a href="{rel}"><img loading="lazy" style="width:100%" alt="{label}" src="{rel}"></a><figcaption>{label}</figcaption></figure>'
    page+='</div><video controls preload="none" style="width:100%" poster="Gallery/Nib-Reed.png" src="Gallery/Keepers.mp4"></video></section>'
    page+='</main><footer><span>TORRID &nbsp; / &nbsp; The Last Rain</span><a href="Start.txt">Controls</a><a href="Districts.html">Districts</a><a href="GreaterVey.html">Regional atlas</a></footer><script>'
    page+=src.split('<script>')[1].split('const items=')[0]+'</script></body></html>'
    page=page.replace('../Previews/','Gallery/').replace('../Art/FirstPerson/Finish/','Gallery/')
    assert '../' not in page and 'const locations=' in page and 'stopAt(0)' in page
    guide='Five Readings.html'
    (stage/guide).write_text(page,encoding='utf-8')
    extras=[guide,'Districts.html','StormFlight.html',*files]
    public=list(release.files())
    public=[(p,n) for p,n in public if n!='Start.txt']
    for src,n in public:
        if not src.is_relative_to(stage):
            (stage/n).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(src,stage/n)
    for link in re.findall(r'(?:href|src|poster)="([^"]*)"',page.split('<script>')[0]):
        assert link.startswith('#') or (stage/unquote(link)).is_file(),link
    public.extend((stage/n,n) for n in extras)
    assert len(public)==len(set(n.casefold() for _,n in public))
    return public

if __name__=='__main__':
    release.stage=stage
    release.archive=archive
    if '--test-only' not in sys.argv:
        public=prepare()
        release.files=lambda:iter(public)
        release.build()
    if '--smoke' in sys.argv or '--test-only' in sys.argv:
        release.smoke(ash=True)
