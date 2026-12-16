"""Print the offline ferry chart from the game survey, dialogue and captured views."""
from pathlib import Path
import json,subprocess,base64
from html import escape
root=Path(__file__).resolve().parents[1]
photos=root/'Saved/TorridQA-Waterfront/Saved/Screenshots'
ffmpeg=next((root/'.deps/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
def media(src,sound=False,small=False):
    width=576 if small else 1152
    options=['-ac','1','-ar','24000','-c:a','libmp3lame','-b:a','64k','-f','mp3'] if sound else [
        '-vf',f'scale={width}:-2:flags=lanczos','-frames:v','1','-q:v','5' if small else '3','-c:v','mjpeg','-f','image2pipe']
    data=subprocess.check_output([str(ffmpeg),'-loglevel','error','-i',str(src),*options,'-'])
    assert len(data)>(3000 if small else 18000),src
    return 'data:'+('audio/mpeg' if sound else 'image/jpeg')+';base64,'+base64.b64encode(data).decode()
def read(name):return json.loads((root/'Content'/name).read_text(encoding='utf-8-sig'))
streets=read('Models/Streets.json')
pier=streets['passages'][-1]
crew=read('Story/waterfront.json')
nodes=crew['nodes']
counters=read('Story/shops.json')['nodes']
interiors=root/'Saved/TorridQA-CityTour/Saved/Screenshots'
assert pier['id']=='loft99_1' and len(pier['walls'])==360
# Draw collision boxes after the twelve water barriers, in north-up chart coordinates.
footprints=[]
for l,b,r,t in pier['walls'][12:]:
    footprints.append(f'<rect x="{(l-190)*10:.1f}" y="{(50-t)*10:.1f}" width="{(r-l)*10:.1f}" height="{(t-b)*10:.1f}"/>')
banks=[];labels=[];info=[]
for i,(name,trade,description,first,second) in enumerate([
('Net Wharf','Fish auction','Look for the fish hanging in the rafters. Each flag on the quay gives a crew its place in the unloading line. Iven has his nets back, but the boat he slept on went down in the flood.','Canal01','Island00'),
('Saffron Market','Glass arcade','The porters bring in pears before sunrise. By the time the tea cart opens, the smell of coffee has reached the fish sheds. Ask Dita why a locked door at six in the morning could ruin a night worker’s day.','Canal02','Island01'),
('City Hall','Petitions court','The brass wings of the rain memorial face the council arcade. The tram depot survived the flood. Its next use depends on what the people who work the harbour tell the clerk.','Canal03','Island02'),
('The Aquarium','Marine sciences','Follow the light from the tank to the induction stand and the long telescope. Sol thinks the same pumps that keep the shoal warm could heat the old depot.','Island03','Canal04'),
('Velvet Quay','Cabaret & cinema','The Ruby Wake has a piano on stage. At the Black Iris, the pianist can even change the ending of a film. When the last singer leaves at four, there are still three hours until the first tram.','Island04','Canal06'),
('Freight Cut','Freight & repair','Two crews share a gantry. The Gilt Crows claim the crane and the Tide Hounds claim the air above it. Look for their painted signs on the union hall and the night workshop.','Island05','Canal05')]):
    key='dockhand%02d'%i
    actor,job=map(str.strip,nodes[key]['speaker'].split('/'))
    info.append(dict(name=name,trade=trade,about=description,actor=actor,job=job,quote=nodes[key]['text'],
        audio=media(root/'Content/AudioSource'/('VO_'+key+'.wav'),True),
        images=[media(photos/(shot+'.png')) for shot in (first,second)]))
    x,y=240+520*(i%2),160+340*(i//2)
    banks.append(f'<g transform="translate({x},{y})"><rect x="-210" y="-140" width="420" height="280" class="bank"/><path d="M-207,0H207 M0,-140V140" class="lanes"/></g>')
    labels.append(f'''<g class="place" role="button" aria-pressed="false" tabindex="0" transform="translate({x},{y})" aria-label="{escape(name)}">
<rect x="-210" y="-140" width="420" height="280" class="hit"/>
<text y="-50">{escape(name)}</text><circle r="12"/><text class="worker" y="75">{escape(actor)}</text></g>''')
# The printed numbers are one-based. Use the original shop id to look up
# records, shots and reputation rewards even when a district is reordered.
rooms=[]
for n,row in enumerate(sorted(streets['harbour'],key=lambda r:r['shop'])):
    assert n==row['shop'] and row['other']==n//4
    shop=counters[row['id']]
    assert shop['speaker']==row['title'] and shop['text']==row['desc']
    assert any('proof'+str(n) in c.get('set',[]) and not c.get('need') for c in shop['choices'])
    offer=None
    for c in shop['choices']:
        if c['to'].endswith(('gift','paid')):
            assert offer is None
            gift=c['to'].endswith('gift')
            reward=counters[c['to']]
            price='Crew benefit' if gift else c['label'].rsplit('/',1)[1].strip()
            offer=dict(label=reward['speaker'],effect=reward['text'],price=price,gift=gift)
    x,y=row['door'][:2]
    dx,dy=x-(214 if n//4%2==0 else 266),y-(34-34*(n//8))
    # Local metres inside the room, with the entrance at the bottom of the plan.
    a,b,u,v=row['bounds']
    def point(p):return [round(p[0]-a,3),round(v-p[1],3)]
    plan=dict(size=point([u,b]),start=point(row['spawn']),desk=point(row['focus']),
              walls=[point([l,t])+[round(r-l,3),round(t-b,3)] for l,b,r,t in row['walls']])
    pic=interiors/f'Counter{n:02}.png'
    rooms.append(dict(number=f'{n+1:02}',zone=n//4,name=row['name'],title=row['title'],
        note=shop['text'],offer=offer,plan=plan,x=dx,y=round(dy,2),
        image=media(pic,small=True) if pic.exists() else ''))
assert len(rooms)==24 and sum(bool(r['offer']) for r in rooms)==14
for i,place in enumerate(info):
    job=crew['ties'][i]
    assert job['contact']==i
    place['favour']=dict(name=job['name'],witness=info[job['witness']]['actor'],room=job['room'])
    place['rooms']=rooms[4*i:4*i+4]
info[5]['crew']=[]
for i in (6,7):
    key=f'dockhand{i:02}'
    name,side=map(str.strip,nodes[key]['speaker'].split('/'))
    info[5]['crew'].append(dict(name=name,side=side,quote=nodes[key]['text'],
        audio=media(root/'Content/AudioSource'/('VO_'+key+'.wav'),True)))
template=Path(__file__).with_name('islands_template.html').read_text(encoding='utf8')
board=template.replace('BANKS_HERE',''.join(banks)).replace('WALLS_HERE',''.join(footprints)).replace('LABELS_HERE',''.join(labels))
board=board.replace('DATA_HERE',json.dumps(info,ensure_ascii=False).replace('</','<\\/'))
(root/'Docs/Islands.html').write_text(board,encoding='utf-8')
print('Ferry chart',len(board),'characters,',len(footprints),'footprints,',len(info)+2,'recordings,',len(rooms),'plans,',sum(bool(r['image']) for r in rooms),'interiors')
