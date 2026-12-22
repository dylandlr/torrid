from kinematics import sketch
from motion import model
chron=read('chronicle')
cab=read('cabinet')
notes=read('notes')
stories=sum([read('tales'+str(i)) for i in (1,2,3)],[])
captions=[s for s, in read('captions')]
assert len(chron)==96 and len(cab)==len(notes)==48 and len(stories)==len(captions)==90
families=['Pocket devices','Guns and their keepers','Working animals','A second skin','Engines in the street','Natural philosophy']
tale_names=['The Balcony Bridge Lease','Hospital Shade Rations','The Bathhouse Water Theft','Kiln Workers’ Masks','The Theatre Gold Theft','Airship Orchard Delivery','The Cicada Courier Trial','Mussel Dye and the Tile Workers','Messages Through the Aquarium Floor']
stories=[(tale_names[i//10],names[310+2*i],q,s) for i,(a,t,q,s) in enumerate(stories)]
cab=[(names[214+2*i],*r[1:]) for i,r in enumerate(cab)]
parts=[{118+i*12:chron[12*i][0] for i in range(8)},{214+i*16:t for i,t in enumerate(families)},{310+i*20:stories[10*i][0] for i in range(9)},{490:'Continuity & reading routes',498:'Opening chapters index',499:'Notes on the plates'}]
pages[117]='Nine tales'
for part in parts:pages.update(part)
for i,(title,intro) in enumerate([('Stories and machines of Vey','The archive imagines daily life in Vey, the city with a storm trapped overhead. The pictures show related places and objects. The cabinet pairs each proposed invention with a diagram of one moving part. Brass & Bone is the companion guide to building machines in 3D.'),('Nine tales','Nine stories imagine what happens when the machines of Vey reach the people who live here. Choose a title to begin. Tap a picture caption for the scene, or the machine’s name below the story to see how it works.')]):
    start(116+i,title,not i)
    say(43,81,title,'R',41)
    body(46,103,intro,505,14)
    y=215
    for j in [i*2,i*2+1]:
        say(46,y,['THE ARCHIVE    /    INTERPRETATIONS','THE CABINET    /    PROPOSALS','ILLUSTRATED STORIES    /    PROPOSALS','END MATTER'][j],'M',12,ac)
        y+=28
        for p,t in parts[j].items():
            say(46,y,t,'R',17,lim=454);say(553,y,str(p),'M',14,ac,1);link(p,42,y-18,516,26);y+=30
        y+=29
    say(553,731,'116    /    ARCHIVE & CABINET' if i else '117    /    STORIES & INDEX    >','M',12,ac,1)
    link(116 if i else 117,300,701,259,46)
    foot('Contents');c.showPage()
def fit(s,y,bottom,w=506,z=16,x=47):
    while height(lines(s,w,z),z)>bottom-y:z-=.25
    assert z>=11,(pg,z)
    assert body(x,y,s,w,z)<=bottom+.01
# Select the relevant quarter of the underground survey for each scene.
views={169:(0,0),173:(0,1),175:(1,1)}
def archive_plate(k,y,h):
    if pg in views:
        assert k=='182'
        col,row=views[pg]
        c.saveState()
        clip=c.beginPath()
        clip.rect(0,800-y-h,600,h)
        c.clipPath(clip,stroke=0)
        plate(k,-600*col,y-h*row,1200,h*2,True)
        c.restoreState()
    elif pg==177:
        # The market and the beds it supplies, side by side.
        assert k=='182'
        for side,(col,row) in enumerate(((1,0),(0,1))):
            c.saveState()
            clip=c.beginPath()
            clip.rect(302*side,800-y-h,298,h)
            c.clipPath(clip,stroke=0)
            plate(k,302*side-151-600*col,y-h*row,1200,h*2,True)
            c.restoreState()
    elif pg==125:
        plate(k,0,y,600,h)
    elif pg==190:
        # Detail of the wheels and platform shared by the kettle machines.
        c.saveState()
        clip=c.beginPath()
        clip.rect(0,800-y-h,600,h)
        c.clipPath(clip,stroke=0)
        plate(k,-141,y+h-575,920,575)
        c.restoreState()
    elif pg==207:
        plate('57',0,y,245,h)
        plate(k,249,y,351,h,True)
    elif pg==203:
        plate(k,0,y,298,h)
        plate('o203b',302,y,298,h)
    elif pg in (162,187):
        for index,key in enumerate(('22','18') if pg==162 else ('o0','o7')):
            plate(key,302*index,y,298,h)
    else:
        plate(k,0,y,600,h,k.startswith('n') or 1.3<ratio[k]<2)
def source_name(text):
    for ext in ('.md','.cpp','.inl'):
        text=text.replace(ext,'')
    for old,new in (('GreaterVey','Greater Vey'),('ServiceRounds','Service rounds'),('AshStairs','Ash Stairs'),('BoroughBelow','Borough below'),('StormFlight','Storm flight'),('SpindleRun','Spindle')):
        text=text.replace(old,new)
    return text
for i,(chapter,title,k,s,source,subject) in enumerate(chron):
    title=names[118+i]
    start(118+i,title,i%12 in (0,6,11))
    high=i%3==0
    h=392 if pg==125 else 240 if pg==203 else 300 if pg==187 else 319 if ratio[k]>1.45 else 350
    archive_plate(k,124 if high else 0,h)
    y=0 if high else h
    say(46,y+35,'ARCHIVE    /    INTERPRETATION     +     %02d . %02d'%(i//12+1,i%12+1),'M',11,ac)
    say(44,y+80,title,'R',34,lim=510)
    technical(pg,y+104)
    fit(s,h+(142 if high else 124 if pg in terms else 100),704)
    say(47,732,'Art   /   '+subject,'I',12,ac,lim=203)
    say(553,732,source_name(source),'M',10.5,ac,1,lim=292)
    foot(chapter);c.showPage()

def plot(kind,a,b,src,dst,desc,input_value,fn,units):
    say(46,134,desc,'R',14,lim=508)
    box(46,154,508,247,'#0E2123')
    sketch(c,kind,a,b,fn,i)
    for x,t,col in [(367,'Start','#91BDB4'),(441,'At 25%',gold)]:
        box(x,373,18,2,col)
        say(x+23,378,t,'M',12,col)
    vals=[fn(j/200) for j in range(201)]
    peak=max(vals)
    say(72,176,dst.upper()+'   /   '+units[1].upper(),'M',11,gold,lim=261)
    def pt(j):return (80+j*1.245,800-346+150*vals[j]/peak)
    for j in range(5):
        box(80+j*62.25,196,.5,150,'#4A5D54')
        box(80,196+j*37.5,249,.5,'#4A5D54')
        say(80+j*62.25,366,str(j*25)+'%','M',11,gold,.5)
    say(205,389,src.upper()+'   /   % COMPLETE','M',10.5,paper,.5,lim=261)
    for frac in (0,.5,1):
        say(75,350-frac*150,f'{frac*peak:.3g}','M',10.5,paper,1,lim=29)
    c.setStrokeColor(HexColor(gold));c.setLineWidth(2)
    c.lines([(*pt(j),*pt(j+1)) for j in range(200)])
    c.setFillColor(HexColor(gold))
    for j in range(5):
        c.circle(*pt(j*50),3.6,fill=1,stroke=0)
    for n,(label,unit,value) in enumerate(zip((src,dst),units,(input_value,fn))):
        y=427+26*n
        col=ac if n else fg
        say(46,y,label+' ('+unit+')','R',14,col,lim=164)
        for j in range(5):
            v=value(j/4)
            say(246+71*j,y,f'{v:.4g}','M',14,col,.5)
    box(46,435,508,.45,'#527471')
    say(46,497,notes[i][1],'I',18,ac,lim=508)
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
    a,b=map(float,ab.split(','))
    mechanism,desc,input_value,fn,units=model(i,kind,a,b)
    say(46,38,'HOW IT MOVES    /    '+mechanism.upper()+'    +    IDEAL MOTION','M',11,ac)
    say(44,77,title,'R',30,lim=508)
    technical(n,102)
    plot(kind,a,b,src,dst,desc,input_value,fn,units)
    fit(notes[i][0],513,684,z=16)
    box(46,698,508,.5,gold)
    say(46,727,'Brass & Bone     /     Related study     ·     p. '+ref,'I',14,ac)
    c.linkURL('https://raw.githubusercontent.com/dylandlr/torrid/main/Docs/Brass/Brass-and-Bone.pdf#page='+ref,(43,60,547,100))
    foot(part);c.showPage()
for i,(part,title,quote,s) in enumerate(stories):
    n=310+2*i
    ref=[282,306,252,264,234,290,246,300,296][i//10]
    start(n,title+' · plate',True)
    plate('v%03d'%(48+i),0,0,600,717,True)
    box(0,717,600,1.2,gold)
    say(40,762,str(n),'M',14,gold)
    box(85,736,.65,43,gold)
    caption=captions[i]
    # Balance the two lines beneath a full-page painting.
    width=next((w for w in range(335,455,7) if len(simpleSplit(caption,"R",14,w))<=2),454)
    h=height(lines(caption,width,14),14)
    assert h<=39,(n,h,caption)
    body(104,758-h/2,caption,width,14)
    link(117,0,718,85,82)
    link(n+1,85,718,515,82)
    c.showPage()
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
        if i==7:
            y=145+66*j
            box(46,y,508,.6,ac)
            say(46,y+29,p,'M',16,ac)
            fit(s,y+10,y+61,431,15,123)
            link(int(p),43,y,515,65)
            continue
        y=166+189*j
        box(46,y,508,.65,ac)
        say(46,y+36,"%03d"%int(p),"M",17,ac)
        fit(s,y+19,y+173,422,15,130)
        link(int(p),43,y,515,177)
    foot("Select a passage to follow it");c.showPage()
