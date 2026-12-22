"""Run with Python, Pillow, pypdf, ReportLab and the Windows Georgia and Consolas fonts."""
import os
import sys
from pathlib import Path
from PIL import Image
from reportlab import rl_config
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from io import BytesIO
from reportlab.lib.utils import simpleSplit, ImageReader
from pypdf import PdfReader
os.chdir(Path(__file__).resolve().parent)
rl_config.useA85=0
for k,f in zip("RIBM",["georgia","georgiai","georgiab","consola"]):
    pm.registerFont(TTFont(k,"C:/Windows/Fonts/"+f+".ttf"))
def read(f):
    return [s.split("|") for s in Path(f+".txt").read_text(encoding="utf-8-sig").splitlines() if s.strip()]
v=read("witnesses")
def voice(n,ids):
    a,b,d=v[n-1]
    return a,ids,b,d
items=[voice(i+1,k) for i,k in enumerate(["12","n36","n37","n38","17 142 203","70 234 24","68 69 216 21","n30","n31","18 205","252","n33","n34","n35"])]
items+=read("atlas")
items+=[voice(i+15,k) for i,k in enumerate("14 9 11 8 13 0 10".split())]
for row in read("works"):
    items.append(voice(int(row[0][1:]),row[1]) if row[0].startswith("@") else row)
items+=[(a,"n"+str(i),b,d) for i,(a,h,b,d) in enumerate(read("proposals"))]
items+=[(a,"n"+str(i),b,d) for i,(a,h,b,d) in enumerate(read("neighbours"),50)]
assert len(items)==105
exec(Path("labels.py").read_text(encoding="utf-8-sig"))
pages={5:"The witnesses",19:"A walk through Vey",39:"Seven rulings",46:"The workshop",69:"The Ninth Tank",98:"The twelfth basin",110:"The city survey",116:"Finding your way"}
standalone="--sages" in sys.argv
file="Sages-of-the-Abyss.pdf" if standalone else "Torrid-The-Last-Storm.pdf"
c=Canvas(file,pagesize=(600,800),pageCompression=1,invariant=1)
c.setTitle("TORRID   /   "+("Sages of the Abyss" if standalone else "The Last Storm"))
c.setAuthor("Torrid   ·   World & design archive")
ink="#13292B";paper="#F5EFDF";gold="#E8BE79";rust="#92391D"
refs=dict(s.split("\t") for s in Path("plates.tsv").read_text(encoding="utf8").splitlines())
art={k:"plates/"+k+(".webp" if k.startswith("o") else ".jpg") for k in refs}
ratio={k:a/b for k,f in art.items() for a,b in [Image.open(f).size]}
# Keep the original game captures. Embed JPEGs for PDF readers without WebP support.
embedded=dict(art)
for key,path in art.items():
    # The independent chapter uses the full publication plates. In the collected
    # volume, size the reference sheets to the print area. Leave original files,
    # production stills, the opening book and the nine full-page tales untouched.
    if standalone: continue
    if key.startswith(('a','b')): limit,quality=1376,84
    elif key.startswith('o'): limit,quality=1190,86
    elif key.startswith('v') and not 48<=int(key[1:])<138: limit,quality=1190,81
    else: continue
    stream=BytesIO()
    with Image.open(path) as im:
        im.thumbnail((limit,limit),Image.Resampling.LANCZOS)
        im.convert("RGB").save(stream,'JPEG',quality=quality,optimize=True)
    if stream.tell()<Path(path).stat().st_size or path.endswith('.webp'):
        stream.seek(0)
        embedded[key]=ImageReader(stream)
used={}
# Retain paragraph boundaries for the optional reflowable edition. The PDF
# itself stores lines, which would split a sentence whenever the type wraps.
flow={}
headings={}
captions_by_page={}
def box(x,y,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,800-y-h,w,h,fill=1,stroke=0)
def say(x,y,s,f="R",size=14,color=None,align=0,lim=None):
    captions_by_page[pg].append((y,s))
    w=pm.stringWidth(s,f,size)
    if lim and w>lim:size*=lim/w;w=lim
    x-=align*w
    assert x>=-.01 and x+w<=600.01 and y<800,(pg,s,x,w)
    c.setFont(f,size);c.setFillColor(HexColor(color or fg));c.drawString(x,800-y,s)
def plate(k,x,y,w,h,fill=False):
    used.setdefault(pg,[]).append(k)
    a=ratio[k]
    ww=(max if fill else min)(w,a*h);hh=ww/a
    c.saveState()
    p=c.beginPath();p.rect(x,800-y-h,w,h);c.clipPath(p,stroke=0)
    c.drawImage(embedded[k],x+(w-ww)/2,800-y-(h+hh)/2,ww,hh)
    c.restoreState()
def start(n,title,dark=False):
    global pg,fg,ac,bg
    flow[n]=[]
    headings[n]=title
    captions_by_page[n]=[]
    pg=n;bg,fg,ac=(ink,paper,gold) if dark else (paper,ink,rust)
    box(0,0,600,800,bg)
    c.bookmarkPage(str(n))
    if n in pages:c.addOutlineEntry(pages[n],str(n),0,closed=True)
    if n<5 or n==500:c.addOutlineEntry(title,str(n),0)
    else:c.addOutlineEntry(title,str(n),1)
def link(n,x,y,w,h):
    c.linkRect("",str(n),(x,800-y-h,x+w,800-y),relative=0,thickness=0)
def foot(part):
    box(45,751,510,.65,ac)
    say(45,774,"T O R R I D     /     "+part.upper(),"M",10,ac,lim=345)
    say(505,774,"GUIDE   /   TERMS","M",10,ac,1)
    link(517,404,751,51,40);link(537,456,751,56,40)
    say(555,774,"%03d"%pg,"M",11,ac,1)
    link(116 if 118<=pg<310 else 117 if 310<=pg<=497 else 517 if pg>=517 else 501 if pg>501 else 3,40,750,360,42)
    link(3,515,751,45,40)
def lines(s,w,z,f="R"):
    return [simpleSplit(t,f,z,w) for t in s.split("\\n")]
def height(rows,z):
    return sum(map(len,rows))*z*1.36+(len(rows)-1)*7
def body(x,y,s,w,z=14,f="R",color=None):
    flow[pg].append(s)
    for row in lines(s,w,z,f):
        for ln in row:
            say(x,y+z,ln,f,z,color);y+=z*1.36
        y+=7
    return y-7
if standalone:
    c.addPageLabel(0,style='D',start=541)
    exec(Path("abyss.py").read_text(encoding="utf-8-sig"))
    c.save()
    assert len(PdfReader(file).pages)==60
    print(file,Path(file).stat().st_size)
    sys.exit(0)
start(1,"The Last Storm",True)
plate("n29",0,165,600,635,True)
box(0,0,600,165,ink)
say(300,31,"T H E   W O R L D   &   A R T   O F","M",12,gold,.5)
say(300,110,"T O R R I D","R",81,paper,.5)
say(300,146,"THE LAST STORM      /      VOLUME I","M",13,gold,.5)
box(0,164,600,2,gold)
c.showPage()
start(2,"Vey and the Last Rain")
plate("1",0,0,600,306,True)
say(48,365,"Vey and the Last Rain","R",37)
assert body(49,385,"In the port of Vey, the great clock caught the last storm in midair. It caught a ferry too, nine metres above the canal. You were six when you fell overboard. You’ve grown up. Your mother is still reaching over the rail for you.\\nSeventeen years later, the hospital and the growers have tied at the rain auction. By law the last person to touch the rain decides where it goes. That’s you. Release the rain before you fill the canal and forty-three people will fall onto dry stone.",501,15.6)<606
say(49,629,"517    /    A FIRST VISIT TO VEY IN EIGHT PAGES","M",14,ac)
link(517,40,606,520,40)
assert body(49,649,"Start anywhere. Pages 39–45 give seven possible endings. A page marked “Proposal” imagines a new story or design for Vey. Tap a page number for contents or GUIDE for the city’s story.",501,14)<742
foot("Reader’s guide");c.showPage()
start(3,"Contents",True)
say(46,85,"Contents","R",48)
for i,((n,title),sub) in enumerate(zip(pages.items(),["How a child who fell overboard grew up to decide a city’s fate","A buried orchard, a dry canal and a shelter under the tram line","What becomes of the passengers and the rain","Working robots, masks and a tram rescue suit","Where did six hundred cups of drinking water go?","How four neighbours fight an eviction over a water bill","Six routes through Vey inspired by real cities","City stories, inventions, diagrams and nine illustrated tales"])):
    y=133+i*66
    box(46,y-31,508,.6,gold);say(47,y,"%03d"%n,"M",15,gold)
    say(117,y,title,"R",24);say(117,y+24,sub,"I",13)
    link(n,40,y-30,520,65)
box(46,633,508,.6,gold)
say(46,656,"501  Government steam","M",13,gold)
say(258,656,"509  Eight historical machines","M",13,gold)
link(501,41,636,206,28)
link(509,248,636,303,28)
for x,target,t in [(46,517,"City guide"),(210,525,"Steam inventions"),(421,537,"Glossary")]:
    say(x,684,str(target)+"  "+t,"M",13,gold);link(target,x-2,665,163,26)
box(46,698,508,.6,gold)
say(46,731,"541","M",15,gold);say(117,731,"Sages of the Abyss","R",24)
link(541,40,705,518,41)
foot("Volume one");c.showPage()
start(4,"Hessa on the Suspended Ferry",True)
plate("4",0,0,600,502,True)
say(300,548,"THE NIGHT VEY’S CLOCK STOPPED THE RAIN","M",13,gold,.5)
say(300,604,"You fell from your mother’s ferry.","I",30,None,.5)
say(300,648,"Seventeen years later, her hand","I",30,None,.5)
say(300,692,"is still reaching over the rail.","I",30,None,.5)
link(5,0,502,600,298)
c.showPage()


def grid(keys,y,h):
    n=len(keys)
    def row(ks,x,y,w,h):
        a=sum(ratio[k] for k in ks)
        for k in ks:
            dx=(w-7*(len(ks)-1))*ratio[k]/a
            plate(k,x,y,dx,h);x+=dx+7
    if pg in (37,53,59):
        plate(keys[0],35,y,530,h*.61)
        row(keys[1:],35,y+.61*h+7,530,h*.39-7)
    elif pg==58:
        row(keys[:2],21,y,558,h*.54)
        plate(keys[2],30,y+h*.54+5,540,h*.46-5)
    elif n==1:
        plate(keys[0],0,y,600,h,keys[0].startswith("n") or pg in (5,39,40,41,42,43,44,45))
    elif n in (4,6):
        m=(n+1)//2
        row(keys[:m],37,y,526,h*.5-3)
        row(keys[m:],37,y+h*.5+3,526,h*.5-3)
    elif n==3 or (n==2 and ratio[keys[0]]<1):
        w=min(305,h*ratio[keys[0]])
        plate(keys[0],36,y,w,h)
        for i,k in enumerate(keys[1:]):
            hh=(h-7*(n-2))/(n-1)
            plate(k,44+w,y+i*(hh+7),520-w,hh)
    elif sum(ratio[k] for k in keys)>2.6:
        for i,k in enumerate(keys):plate(k,25,y+i*(h+6)/2,550,h/2-3)
    else:row(keys,35,y,530,h)
for n,(title,ids,s,note) in enumerate(items,5):
    part=pages[max(j for j in pages if j<=n)]
    future=n>=69
    cinema=39<=n<=45
    start(n,title,cinema or n in (5,12,19,29,38,46,52,58,65,67,69,77,81,85,91,97,98,102,106,109))
    ks=ids.split()
    z=16.5 if cinema else 14.5
    while height(lines(s,501,z),z)>225:z-=.2
    assert z>=13,(n,z)
    h=height(lines(s,501,z),z)
    cap=( "The twelfth basin   /   Proposed   /   "+read("neighbours")[n-98][1] if n>=98 else
         "The Ninth Tank   /   Proposed   /   "+read("proposals")[n-69][1] if future else
         "Possible future   /   %02d of 07"%(n-38) if cinema else
         "Design archive" if n>=46 else "Story   /   New painting" if ks[0].startswith("n") else "Story   /   Project archive")
    top=630-h-(22 if n in terms else 0)
    if cinema:top=min(top,425)
    high=not future and not cinema and n%3==0 or n in (73,76,80,84,88,90,94,96,99,101,103,105,107,109)
    if high:
        say(48,39,cap.upper(),"M",11,ac)
        say(46,86,title,"R",36,lim=506)
        technical(n,109)
        offset=22 if n in terms else 0
        grid(ks,109+offset,top-51)
    else:
        grid(ks,0 if len(ks)==1 else 24,top-(0 if len(ks)==1 else 24))
        say(48,top+28,cap.upper(),"M",11,ac)
        say(46,top+69,title,"R",36,lim=506)
        technical(n,top+93)
        if n in terms:top+=22
    end=body(48,top+83,s,501,z)
    assert end<715
    say(48,736,note,"I" if future else "M",12.5 if future else 10.5,ac,lim=505)
    foot(part)
    c.showPage()
from urban import urban
urban(c,start,foot,say,box,body,link)
exec(Path("collection500.py").read_text(encoding="utf-8-sig"))
start(498,"Subject index")
say(42,75,"Opening chapters   /   Index","R",31)
idx="""Alchemy 86
Apron, Salt 36
Ash Stairs 37
Audra Pike 77
Automata 46
Bellkeeper 67
Brassworks 24
Cicadas 53
Clerk 6
Crane crews 16
Crick 55
Dita 30
Dry Quay 28
Dyers’ Close 25
Kettle Mile 38
Free seat 17
Exchange 21
Fen 78
Gleaner 50
Hanging Court 81
Heron, rain 47
Heron, spoon 76
Hessa Reed 12
High Ward 26
Horse, brass 60
Iona 9
Iri Vale 15
Keeper 14
Listener 56
Low Gardens 27
Mara 11
Masks 58
Medic 8
Mercy, Little 20
Hotel mirror 92
Mole 48
Mutual Cup 93
Neve 25
Ninth Bell 18
Ninth Tank 69
Oakum 57
Odo Linn 13
Orren 80
Owl 51
Pilots’ Row 22
Rays 96
Rigger 7
Rulings 39
Dormitory theatre 31
Salt Court 23
Seed 61
Sef Linn 10
Signal pistol 70
Six Islands 29
Tram depot 32
Book of Losses 33
Vela 79
Warden, suit 67
Warden, winged 52
Widow lantern 95""".splitlines()
idx+=["Boughkin 100","Cairnhorns 101","City survey 110","Dog, Bell 103","Donkey, Bristle 102","Geese 104","Gillborn 98","Kilnfolk 99","Moth, wool 105","Revolver 107","Rifle 106","Shotgun 109","Signal gun 108","Twelfth basin 98"]
for i,t in enumerate(sorted(idx)):
    a,num=t.rsplit(" ",1);x=43+i//37*270;y=112+i%37*17
    say(x,y,a,"R",13.5);say(x+232,y,num,"M",13,ac,1);link(int(num),x,y-14,232,17)
foot("Index");c.showPage()
start(499,"Notes on the plates",True)
plate("5",0,0,600,278,True)
say(48,339,"Notes on the plates","R",35)
for y,label,txt in [
(382,"01    /    THE STORY","Vey, Greater Vey and Ash Stairs are the project’s accounts of the city. The seven endings show what can happen when you choose where the last rain falls. Only one happens in a single playthrough."),
(499,"02    /    PROPOSED DESIGNS","The Ninth Tank, the twelfth basin, the city plans, the inventions and the nine tales explore possible additions to Vey. The Net Wharf case in Sages of the Abyss is a proposed story set the day before the sale."),
(616,"03    /    THE ART","Game views, film stills and workshop designs sit alongside 275 illustrations made with fal and five objects modelled in Blender for Sages of the Abyss. The art register lists the pictures by page and file.")]:
    say(48,y,label,"M",11,gold);assert body(48,y+12,txt,493,14)<y+111
foot("Expanded illustrated edition");c.showPage()
start(500,"Homeward",True)
plate("2",0,0,600,505,True)
say(300,560,"When Vey’s canal ran dry, the ferrymen took jobs","R",18,paper,.5)
say(300,588,"running lifts. Step inside one on the way home","R",18,paper,.5)
say(300,616,"and you’ll hear the question they kept.","R",18,paper,.5)
say(300,678,"Which landing do you want?","I",29,gold,.5)
say(300,727,"T O R R I D     /     I","M",12,paper,.5);link(3,0,510,600,280)
c.showPage()
exec(Path("steam.py").read_text(encoding="utf-8-sig"))
exec(Path("guide.py").read_text(encoding="utf-8-sig"))
exec(Path("abyss.py").read_text(encoding="utf-8-sig"))
c.save()
out=PdfReader(file)
assert len(out.pages)==600
for i,p in enumerate(out.pages,1):
    text=p.extract_text()
    assert text.strip() and (i>=537 or 517<=i<=524 or i==3 or 110<=i<=117 or 490<=i<=498 or (214<=i<490 and i%2) or "/XObject" in p["/Resources"]),i
    if 5<=i<=109:assert items[i-5][0] in text,i
assert {f"n{i}" for i in range(62)}<=set(sum(used.values(),[]))
assert all(used[214+i*2]==["v%03d"%i] for i in range(138))
Path("register.tsv").write_text("Page\tPlate\tSource\n"+"".join(f"{p}\t{k}\t{refs[k]}\n" for p,ks in used.items() for k in ks),encoding="utf8")
print(len(out.pages),len(set(sum(used.values(),[]))),sum(len(p.extract_text().split()) for p in out.pages),Path(file).stat().st_size)
if '--epub' in sys.argv:
    from pocket import publish
    publish(sys.modules[__name__])
