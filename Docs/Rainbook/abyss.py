"""The last sixty pages. Loaded by book.py so page links, fonts, artwork and
paragraphs stay identical in the chapter and the collected edition.
"""
from warrants import draw_evidence, evidence_text
from reportlab.lib.utils import simpleSplit

a_parts={543:"The sea at street level",552:"The president’s advisers",566:"Animals of the deep",
         572:"Harbour rescue",580:"The train at Net Wharf",596:"The speaking pipe"}
abyss={}
for i,row in enumerate(read("abyss"),541):
    pn,key,kind,title,sub,story,alt=row
    assert int(pn)==i
    k="a"+key if key.isdigit() else key.removeprefix('w')
    assert k in refs or k=='paper' and i in evidence_text,(pn,k)
    abyss[i]=(k,kind,title,sub,story,alt)
assert list(abyss)==list(range(541,601))
pages.update({541:"Sages of the Abyss",**a_parts})
a_volume="Sages of the Abyss"
a_ballot={589:(597,"Turn the ballot over"),597:(589,"See the vote and the duty book")}
a_related={543:545,554:555,556:557,558:559,564:565,567:568,572:573,576:577,579:578}

def a_division(n):
    return max((p for p in a_parts if n>=p),default=541)

def a_footer():
    box(44,753,512,.7,ac)
    say(44,776,"TORRID    /    SAGES OF THE ABYSS","M",10,ac)
    link(541,37,754,223,40)
    say(461,776,"IN THIS CHAPTER","M",10,ac,1)
    link(542,359,754,114,40)
    say(556,776,str(pg),"M",11,ac,1)
    link(542 if standalone else 3,505,754,60,40)

def a_text(x,y,story,w,bottom,z=15.4,small=13.3):
    while height(lines(story,w,z),z)>bottom-y:z=round(z-.1,2)
    assert z>=small,(pg,z,bottom-y)
    end=body(x,y,story,w,z)
    assert end<=bottom+.1,(pg,end)
    return end

def a_kicker(x,y,w=510):
    first=a_division(pg)
    tag="0"+str(list(a_parts).index(first)+1)+"    /    "+a_parts[first].upper()
    say(x,y,tag,"M",11,ac,lim=w)
    link(first,x-3,y-15,w+6,19)

def a_title():
    start(541,a_volume,True)
    plate("a02",0,0,600,800,True)
    say(445,57,"T  O  R  R  I  D","M",13,gold,.5)
    say(445,124,"Sages","R",66,paper,.5)
    say(445,173,"of the Abyss","I",41,paper,.5)
    box(401,197,88,1,gold)
    say(445,753,"T H E   W O R L D   O F   T O R R I D","M",10,gold,.5)
    link(542,0,0,600,800)
    flow[541].append(abyss[541][4])

def a_contents(k,title,story):
    start(542,title)
    plate(k,0,0,600,307,True)
    say(44,338,"SAGES OF THE ABYSS    /    A STORY AT NET WHARF","M",11,ac)
    say(43,385,title,"R",35,lim=515)
    a_text(45,405,story,508,578,15.55)
    for j,(p,t) in enumerate(a_parts.items()):
        x=45+262*(j%2)
        y=597+46*(j//2)
        box(x,y,245,.7,ac)
        say(x,y+27,str(p),"M",13,ac)
        say(x+37,y+27,t,"R",16,lim=208)
        link(p,x-4,y,252,44)
    a_footer()

def a_portrait(k,title,sub,story):
    start(n,title,True)
    # Hold the whole figure in frame, especially the Warden's shoulder and Ruth's hook.
    w=344
    h=min(470,w/ratio[k])
    plate(k,0,0,w,h)
    box(w,0,.9,h,ac)
    x=w+23
    a_kicker(x,42,211)
    rows=simpleSplit(title,"R",31,206)
    y=82
    for t in rows:
        say(x,y+23,t,"R",31,lim=205)
        y+=34
    y+=10
    for t in simpleSplit(sub,"I",15,198):
        say(x,y+11,t,"I",15,ac)
        y+=19
    y+=15
    box(x,y,48,.8,ac)
    first,rest=story.split("\\n",1)
    a_text(x,y+15,first,199,h-13,15,13)
    a_text(45,h+32,rest,510,687,16.6)
    dest=a_related[n]
    say(45,724,str(dest)+"   /   "+abyss[dest][2].upper(),"M",12,ac,lim=508)
    link(dest,41,696,516,47)
    a_footer()

def a_vision(k,title,story):
    start(546,title,True)
    # Use the top of the plate to keep the fish directly above the court.
    used[546]=[k]
    c.saveState()
    path=c.beginPath()
    path.rect(0,800-585,600,585)
    c.clipPath(path,stroke=0)
    h=600/ratio[k]
    c.drawImage(embedded[k],0,800-h,600,h)
    c.restoreState()
    box(0,585,600,.9,gold)
    say(44,635,title,"R",37)
    a_text(45,650,story,512,736,16.8)
    a_footer()

def a_wide(k,title,sub,story):
    start(n,title,n in (544,547,550,553,560,566,571,578,580,588,591,595,596,599))
    if k=="paper":
        draw_evidence(c,n)
        h=390
    else:
        h=400
        plate(k,0,0,600,h,True)
    a_kicker(45,h+32)
    say(43,h+76,title,"R",34,lim=514)
    if sub:
        say(45,h+103,sub,"I",16,ac,lim=513)
    y=h+(120 if sub else 94)
    a_text(45,y,story,510,687 if n in a_ballot else 738,15.15)
    if n in a_ballot:
        dest,action=a_ballot[n]
        say(45,725,str(dest)+"   /   "+action.upper(),"M",12,ac)
        link(dest,41,696,516,47)
        link(dest,32,22,536,190)
    a_footer()

def a_final(k,title,story):
    start(600,title,True)
    # Return to the bottom of the cover, close enough to read the light in the door.
    used[600]=[k]
    c.saveState()
    path=c.beginPath()
    path.rect(0,401,600,399)
    c.clipPath(path,stroke=0)
    w=834
    c.drawImage(embedded[k],600-w,800-572,w,w/ratio[k])
    c.restoreState()
    a_kicker(45,436)
    say(44,483,title,"R",35)
    a_text(45,505,story,507,738,15.3)
    a_footer()

for n,(k,layout,title,sub,story,alt) in abyss.items():
    if layout=="cover":a_title()
    elif layout=="contents":a_contents(k,title,story)
    elif layout=="portrait":a_portrait(k,title,sub,story)
    elif layout=="vision":a_vision(k,title,story)
    elif layout=="final":a_final(k,title,story)
    else:
        assert layout in ("document","wide")
        a_wide(k,title,sub,story)
    assert " ".join(flow[n])==story.replace("\\n"," ") or "\\n".join(flow[n])==story,n
    flow[n]=[story]
    c.showPage()
