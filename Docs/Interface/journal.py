"""Build the offline Torrid journal from the single campaign manuscript and in-project art."""
import re,html,base64,json,argparse
from pathlib import Path
D=Path(__file__).resolve().parent
GAME=D.parents[1]
campaign=D.parent/'Campaign'
ART=D.parent/'Rainbook/plates'
data={
 'journal':[
 ["n12","rail","Harbour wall","First light","You and Sef Linn have been planning his father’s escape since you were children. You’ve got the tram running late, a boat under the bridge and your mother waiting at home with a clean shirt."],
 ["n43","gate","Naval school","Morning","Hessa has kept your little brass horse. Odo filed a leg off the return fares so a passenger could find the right one in the dark."],
 ["a12","clock","Tender berth","17.40","Lio has the key to the children’s quarters. You have twelve minutes to bring them off the tender before the officers return."],
 ["v068","key","Municipal baths","19.00","The municipal baths have been closed to the public since the roof went. Iona still swims a mile every evening."],
 ["n37","bridge","Freight bridge","22.00","The far half of the bridge starts to lift with a hundred people on it. The workers have refused the order. Their arms keep turning."],
 ["a10","ship","Old dry dock","Midnight","You can see every cobble under a strip of black water. The hulk on the other side is where the navy has brought the pilots."],
 ["v168","lamp","Harbour battery","04.30","Your mother is in range of the battery. Three ships are coming in on the flood. Decide where you need to be, and who you trust to do the rest."],
 ["9","mail","Pilots’ Row","After the crossing","The doors open at the tribunal. Odo wants his name cleared, and Sef is waiting to hear what you will say about your mother."]],
 'people':[
 ["70","Sef Linn","Canal rigger",0,"He was ten when the Watch took his father. You grew up one flight below him. He moved the overhead lamps himself so the two of you could stand on the tram roof."],
 ["22","Hessa Reed","Ferry pilot",1,"Your mother runs the Little Mercy. She can put a boat through a gap with inches to spare. When you came home with Odo, she was waiting with a shirt she’d made seventeen years ago."],
 ["68","Dr. Mara","Ward physician",1,"Mara can treat the burns left by a faulty iron fitting. She also knows why a child might need to sew a second pocket into a school coat."],
 ["a00","Bess Corren","Upholsterer · Sage",0,"Bess can follow a living pulse through a wall. The government saw what she could do when she found survivors under a station roof."],
 ["17","Iona","Auctioneer",3,"She pulled you out of the canal at six. Before she sold grain on behalf of the government, Iona was a patrol inspector."],
 ["a19","Ruth Kitt","Harbour rescue",4,"A diver who blacks out can be walked home by an officer on shore. Ruth’s iron arm was made in the yard that fitted the diving suits."],
 ["a04","Idris Shaw","Railway switchman · Sage",5,"At a junction Idris knows which way a train can still turn. At the prison dock he has figured out exactly how the navy built its restraints."],
 ["a03","Avel Rinn","President of Vey",5,"She has eleven days of grain left in the port districts. The next round trip takes fourteen. She has broken a pilots’ strike before."]],
 'gear':[
 ["a21","Spring gun","Line thrower",0,"A folding hook and a free-running reel. It can catch a brake lever, pull a door off its hinges or drag a Warden from his post.","Left in the bridge gears, it stays there."],
 ["16","Brass horse","Ferry fare",1,"Odo Linn filed a leg off every return fare. Even in a dark coat pocket a passenger could tell whether they had a way home.","Kept by Hessa after the crossing."],
 ["a20","Iron arm","Salvage fitting",4,"The prison workshops and salvage crews share a rescue signal. The Warden’s transmitter can turn every wrist at once.","Pull the pin inside the elbow to disconnect it."],
 ["v047","Dock keys","Harbour Watch",5,"The guard carries the keys on his belt. You can take them on the prison tram if you leave the brake to Sef.","A second set hangs in the watch room."]]}
def slug(s):
 return re.sub('[^a-z0-9]+','-',s.lower().replace('’','')).strip('-')
def inline(s):
 return re.sub(r'\*([^*]+?)\*',r'<i>\1</i>',re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',html.escape(s,quote=False)))
def load_plates(old):
 if not ART.is_dir():
  t=old.read_text(encoding='utf8');return json.loads(t.split('<script type="application/json" id="plates">')[1].split('</script>')[0])
 return {f:'data:image/jpeg;base64,'+base64.b64encode((ART/(f+'.jpg')).read_bytes()).decode() for f in sorted({row[0] for key in ["journal","gear","people"] for row in data[key]})}
def build(md,path):
 data['sections']=[]
 sections=[]
 for i,c in enumerate(md.strip().split('\n## ')[1:]):
  title,body=c.split('\n',1); page=slug(title)
  heads=[];blocks=[]
  for para in body.strip().split('\n\n'):
   if para.startswith('### '):
    name=para[4:];anchor=slug(name);heads.append([anchor,name])
    blocks.append(f'<h3 id="{anchor}"><a href="#{anchor}">{inline(name)}</a></h3>')
   else:blocks.append('<p>'+inline(para)+'</p>')
  data['sections'].append([page,title,heads])
  first='<div class="standfirst">'+''.join('<p>'+inline(s)+'</p>' for s in md.split('\n## ')[0].strip().split('\n\n')[1:])+'</div>' if i==0 else ''
  sections.append(f'<section id="{page}" class="chapter"><div class="chapter-id">TORRID &nbsp; / &nbsp; {i+1:02}</div><h2 id="heading-{i+1}" tabindex="-1">{title}</h2>{first}'+''.join(blocks)+'</section>')
 assert len(sections)==len(data['journal'])
 text=(D/'journal.template').read_text(encoding='utf8')
 read=lambda f:(D/f).read_text(encoding='utf8')
 sub={'__style__':read('base.css')+read('journal.css'),'__symbols__':read('symbols.svg'),'__brand__':read('mark.svg').replace('<svg ','<svg class="vey-mark" '),'__manuscript__':''.join(sections),'__script__':read('journal.js'),'__data__':json.dumps(data,ensure_ascii=False),'__plates__':json.dumps(load_plates(path))}
 for key in ('Harbour','Case'):
  url='data:image/png;base64,'+base64.b64encode((D/(key+'.png')).read_bytes()).decode()
  if key=='Case':
   sub['__style__']=sub['__style__'].replace('url("Case.png")','url("'+url+'")')
  else:
   art=json.loads(sub['__plates__'])
   art[key]=url
   sub['__plates__']=json.dumps(art)
 for k,v in sub.items():
  assert k in text
  text=text.replace(k,v)
 path.write_text(text,encoding='utf8')
 print(path,len(text))
if __name__=='__main__':
 cli=argparse.ArgumentParser()
 cli.add_argument('--book',type=Path,default=campaign)
 args=cli.parse_args()
 build((args.book/'Torrid.md').read_text(encoding='utf-8-sig'),args.book/'Read Torrid.html')
