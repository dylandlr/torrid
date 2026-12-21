from kinematics import sketch
from math import pi,sin,cos,sqrt
chron=read('chronicle')
cab=read('cabinet')
notes=read('notes')
stories=sum([read('tales'+str(i)) for i in (1,2,3)],[])
assert len(chron)==96 and len(cab)==len(notes)==48 and len(stories)==90
families=['Pocket devices','Guns and their keepers','Working animals','A second skin','Engines in the street','Natural philosophy']
tale_names=['The Balcony Bridge Lease','Hospital Shade Rations','The Bathhouse Water Theft','Kiln Workers’ Masks','The Theatre Gold Theft','Airship Orchard Delivery','The Cicada Courier Trial','Mussel Dye and the Tile Workers','Messages Through the Aquarium Floor']
stories=[(tale_names[i//10],names[310+2*i],q,s) for i,(a,t,q,s) in enumerate(stories)]
cab=[(names[214+2*i],*r[1:]) for i,r in enumerate(cab)]
parts=[{118+i*12:chron[12*i][0] for i in range(8)},{214+i*16:t for i,t in enumerate(families)},{310+i*20:stories[10*i][0] for i in range(9)},{490:'Continuity & reading routes',498:'Opening chapters index',499:'Notes on the plates'}]
pages[117]='Nine tales'
for part in parts:pages.update(part)
for i,(title,intro) in enumerate([('A city in pieces','The archive reads between the lines of the project record. Its images are visual echoes. The cabinet proposes new objects, each paired with an ideal motion study and a link to a related study in Brass & Bone.'),('Nine tales','These stories imagine what might happen if a machine passed from the cabinet into a household. Choose a tale below. On the right of each spread, the small line above the folio takes you back to the object.')]):
    start(116+i,title,not i)
    say(43,81,title,'R',41)
    body(46,103,intro,505,14)
    y=215
    for j in [i*2,i*2+1]:
        say(46,y,['THE ARCHIVE    /    INTERPRETATIONS','THE CABINET    /    PROPOSALS','THE FICTIONS    /    PROPOSALS','END MATTER'][j],'M',12,ac)
        y+=28
        for p,t in parts[j].items():
            say(46,y,t,'R',17,lim=454);say(553,y,str(p),'M',14,ac,1);link(p,42,y-18,516,26);y+=30
        y+=29
    say(553,731,'116    /    ARCHIVE & CABINET' if i else '117    /    FICTIONS & INDEX    >','M',12,ac,1)
    link(116 if i else 117,300,701,259,46)
    foot('Contents');c.showPage()
def fit(s,y,bottom,w=506,z=16,x=47):
    while height(lines(s,w,z),z)>bottom-y:z-=.25
    assert z>=11,(pg,z)
    assert body(x,y,s,w,z)<=bottom+.01
for i,(chapter,title,k,s,source) in enumerate(chron):
    title=names[118+i]
    start(118+i,title,i%12 in (0,6,11))
    high=i%3==0
    h=319 if ratio[k]>1.45 else 350
    plate(k,0,113 if high else 0,600,h,k.startswith('n') or 1.3<ratio[k]<2)
    y=0 if high else h
    say(46,y+37,'ARCHIVE    /    INTERPRETATION     +     %02d . %02d'%(i//12+1,i%12+1),'M',11,ac)
    say(44,y+86,title,'R',34,lim=510)
    technical(pg,y+110)
    fit(s,h+136,706)
    say(47,732,source,'M',10.5,ac,lim=504)
    foot(chapter);c.showPage()

def plot(kind,a,b,src,dst):
    if kind in ('gear','drum'):
        unit='turns';fn=lambda x:x*a/b
        desc=('Tooth counts' if kind=='gear' else 'Belt radii in mm')+f'    {a:g} / {b:g}    ·    One input turn, magnitude only'
    elif kind=='lever':
        unit='mm';fn=lambda x:b*sin(pi*x/3)
        desc=f'Arms    {a:g} / {b:g} mm    ·    Rise from horizontal through 60 degrees'
    elif kind=='cam':
        unit='mm';fn=lambda x:a*(1-cos(pi*min(1,min(x,1-x)*360/b)))/2
        desc=f'Lift    {a:g} mm    ·    Cosine rise and return of {b:g} degrees each, one turn'
    elif kind=='arm':
        unit='mm';fn=lambda x:sqrt(a*a+b*b+2*a*b*cos(x*pi*5/6))
        desc=f'Links    {a:g} / {b:g} mm    ·    Reach as elbow folds from straight to 150 degrees'
    elif kind=='rack':
        unit='mm';fn=lambda x:pi*a*b*x
        desc=f'{a:g} teeth    ·    Module {b:g} mm    ·    Rack travel in one pinion turn'
    elif kind=='cross':
        unit='mm';fn=lambda x:sqrt(a*a-b*b*(1-x/2)**2)
        desc=f'Bar    {a:g} mm    ·    Span as guide separation falls from {b:g} to {b/2:g} mm'
    elif kind=='crank':
        unit='mm';fn=lambda x:a*cos(2*pi*x)+sqrt(b*b-a*a*sin(2*pi*x)**2)-b+a
        desc=f'Radius    {a:g} mm    ·    Rod {b:g} mm    ·    One turn, position from inner limit'
    elif kind=='fluid':
        unit='mm';fn=lambda x:12*x*a/b
        desc=f'Areas    {a:g} / {b:g} cm²    ·    Sealed fluid, 12 mm input stroke'
    else:
        assert kind=='screw'
        unit='mm';fn=lambda x:x*a*b
        desc=f'Lead    {a:g} mm per turn    ·    Slide travel over {b:g} turns'
    say(46,125,desc,'I',14,lim=507)
    box(46,154,508,247,'#0E2123')
    sketch(c,kind,a,b,fn,i)
    say(448,378,"START   /   25%","M",11,gold,.5)
    vals=[fn(j/200) for j in range(201)]
    peak=max(vals)
    say(72,173,"PEAK   %.3g %s"%(peak,unit),"M",10,gold)
    def pt(j):return (72+j*1.29,800-346+159*vals[j]/peak)
    for j in range(5):
        box(72+j*64.5,181,.5,166,'#4A5D54');box(72,187+j*39.75,258,.5,'#4A5D54')
        say(72+j*64.5,378,str(j*25)+'%','M',11,gold,.5)
    c.setStrokeColor(HexColor(gold));c.setLineWidth(2)
    c.lines([(*pt(j),*pt(j+1)) for j in range(200)])
    for j in range(5):
        c.circle(*pt(j*50),3.6,fill=1,stroke=0)
        x=47+102*j
        say(x,433,('%g'%(j*25))+'%','M',11,ac)
        say(x,458,'%.3g '%abs(vals[j*50])+unit,'M',13)
    say(46,498,src.upper()+'    /    '+dst.upper()+'     +     IDEAL MOTION','M',11,ac,lim=506)
for i,(title,prompt,ref,kind,ab,src,dst,story,tail) in enumerate(cab):
    n=214+i*2
    part=families[i//8]
    start(n,title)
    plate('v%03d'%i,0,0,600,450)
    say(46,486,'THE CABINET    /    PROPOSAL    %02d'%(i+1),'M',11,ac)
    say(44,528,title,'R',34,lim=507)
    technical(n,551)
    fit(story+'\\n'+tail,566,732,z=15)
    foot(part);c.showPage()
    start(n+1,title+' · motion',True)
    say(46,43,'MODEL    /    '+kind.upper()+'     +     INPUT PROGRESS (%)','M',11,ac)
    say(44,84,title,'R',30,lim=508)
    say(46,104,terms[n]+'   /   '+dst,'M',11,ac,lim=506)
    plot(kind,*map(float,ab.split(',')),src,dst)
    fit(notes[i][0],519,681,z=16)
    box(46,698,508,.5,gold)
    say(46,727,'Brass & Bone     /     Related study     ·     p. '+ref,'I',14,ac)
    c.linkURL('https://raw.githubusercontent.com/dylandlr/torrid/main/Docs/Brass/Brass-and-Bone.pdf#page='+ref,(43,60,547,100))
    foot(part);c.showPage()
for i,(part,title,quote,s) in enumerate(stories):
    n=310+2*i
    ref=[282,306,252,264,234,290,246,300,296][i//10]
    start(n,title+' · plate',True)
    plate('v%03d'%(48+i),0,0,600,800,True)
    box(0,746,85,32,ink);say(45,767,str(n),'M',12,gold,.5);link(117,0,746,85,32);c.showPage()
    start(n+1,title,i%10==9)
    say(48,57,'TALE %02d    /    %s    +    %02d'%(i//10+1,part.upper(),i%10+1),'M',11,ac,lim=500)
    box(48,77,504,.8,ac)
    say(45,145,title,'R',40,lim=505)
    technical(n,170)
    end=body(49,182,quote,461,17,'I',ac)
    box(49,end+27,45,2,ac)
    fit(s,end+57,675,w=489,z=17,x=49)
    say(48,724,'PROPOSAL    /    '+cab[(ref-214)//2][0].upper()+'    +    '+str(ref),'M',11,ac,lim=505)
    link(ref,44,700,504,40)
    foot(part);c.showPage()

for i,(title,jumps,*paras) in enumerate(read("routes")):
    start(490+i,title,i in (0,5,7))
    say(46,53,"READING ROOM     /     %02d    +    08"%(i+1),"M",12,ac)
    say(44,121,title,"R",38,lim=510)
    for j,(p,s) in enumerate(zip(jumps.split(","),paras)):
        y=166+189*j
        box(46,y,508,.65,ac)
        say(46,y+36,"%03d"%int(p),"M",17,ac)
        fit(s,y+19,y+173,422,15,130)
        link(int(p),43,y,515,177)
    foot("Select a passage to follow it");c.showPage()
