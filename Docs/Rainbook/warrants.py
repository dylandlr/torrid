"""Nine pieces of documentary evidence. Lettering stays searchable in print.
Use the same room list, vote and timetable for the large print transcriptions.
"""
import math, random
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont

for family,filename in [('Display','impact'),('Sans','framd'),('Mono','consolab'),('Hand','segoesc')]:
    pm.registerFont(TTFont(family,'C:/Windows/Fonts/'+filename+'.ttf'))

lodgers=[
    ('Mera Quill',),('Dora Finn',),('Olin May',),('Tel Chann',),
    ('Joss Bell',),('Nila Goss',),('Kit Barrow',),('Paz Venn',),
    ('Lu Harrow','Ada Harrow'),('Jan Yarrow','Sil Yarrow'),
    ('Iva Grey','Anh Lott'),('Con Lyle','Nessa Lyle')]
votes=[True,False,True,True,False,True,False,False,True,True,False,True]
assert sum(votes)==7 and votes[3] and sum(map(len,lodgers))==16
secretary="H. Dunne"
evidence_text={
    581:["Tern House, Net Wharf. Twelve rooms with beds for sixteen. The entrance at the foot of the drawing leads to the central passage. The only tap is on the landing at the head of the stair.",
         "Rooms 1 to 8 have one bed each. Rooms 9 to 12 have two beds each. Room 5 has a loose floorboard. The water office has listed one household."],
    585:["Office of the President of Vey. Rail order 41. Net Wharf. Free passage inland.",
         "1. One seat for each household on the water register. 2. Collect fare plates at the high platform. 3. Present the outward plate at the barrier.",
         "4. On entering the factory gate, your water ration transfers to the mill. You must be on the current payroll to draw it. This clause applies to rehearsals.",
         "Issued by "+secretary+", secretary to the president. Overprint reads IN FORCE."],
    586:["Tern House, night register. All sixteen present."]+
        [f"Room {i}. "+" and ".join(names)+("." if i!=5 else ". Loose board.") for i,names in enumerate(lodgers,1)],
    589:["Rail order 41. Route approved by seven votes to five. A V-shaped notch at the right edge.",
         "Votes by seat. "+", ".join(f"{i} "+("yes" if vote else "no") for i,vote in enumerate(votes,1))+".",
         "Guard’s duty book, same day. Bess Corren, seat 4. Infirmary from 6 in the morning until 8 that night. The vote was at noon."],
    591:["Net Wharf water main. One pulse from the first row of widow lanterns. The hospital and street both receive water.",
         "A second pulse from the reserve row closes the street valve. The protected hospital branch stays open. Each row can repeat one beat."],
    593:["Railway control diagram. Net Wharf to the inland junction. Wait on the harbour side for the ice train. Cross the supply track. Stop before the factory gate. Couple a coast engine to the rear as the inland engine comes off.",
         "The ice train clears the crossing at 11.10. The passenger train crosses back to the coast in six minutes, by 11.16. The water train arrives at 11.18. Two minutes to spare."],
    594:["Amendment to rail order 41, signed by President Avel Rinn. Add one carriage for Tern House. Admit all sixteen residents on the night register. Issue sixteen outward tickets and sixteen return tickets.",
         "All passengers retain their water rights at home. Overprinted in red, THIS TRAIN ONLY."],
    597:["Reverse of ballot 41. Seat 4, Bess Corren. A sick adviser may authorise the secretary to cast one vote.",
         "Secretary casting the vote, "+secretary+". Permission of the absent adviser, "+secretary+". The same signature appears in both spaces. After the page is turned, the notch is on the left. The seven holes now fall in positions 1, 3, 4, 7, 9, 10 and 12 from the left.",
         "Please read both names aloud. Then read the name at the top. Station clerk, Net Wharf."],
    598:["Heating pipes in the Railway Weigh House. The fitter removed a section of the pipe between the two dormitories. The second pipe runs to the lower landing, where it has long been cut off.",
         "At the bed, two taps for yes. After a pause, the four taps of the question, Is the line clear?"]
}

# All coordinates are in points, measured down from the top edge.
charcoal='#212C2B'
forest='#174B45'
oxblood='#9E321F'
red='#AD291E'
honey='#D49751'
dusk='#102F39'
vellum='#F3E4C4'
black='#242627'
pen='#294954'
faint='#BCA67A'

def draw_evidence(c,n):
    assert n in evidence_text
    c.saveState()
    c.translate(0,410)
    d=Desk(c,n)
    d.draw()
    c.restoreState()

class Desk:
    def __init__(self,canvas,page):
        self.c=canvas
        self.page=page
        self.rng=random.Random(170+page)
    def draw(self):
        {581:self.plan,585:self.notice,586:self.register,589:self.ballot,
         591:self.water,593:self.rail,594:self.amendment,597:self.proxy,598:self.pipes}[self.page]()
    def rect(self,x,y,w,h,fill=None,stroke=None,r=.6,curve=0):
        c=self.c
        if stroke:c.setStrokeColor(HexColor(stroke));c.setLineWidth(r)
        if fill:c.setFillColor(HexColor(fill))
        c.roundRect(x,390-y-h,w,h,curve,fill=int(bool(fill)),stroke=int(bool(stroke)))
    def dot(self,x,y,rad,col,edge=None,r=.7):
        c=self.c
        if col:c.setFillColor(HexColor(col))
        if edge:c.setStrokeColor(HexColor(edge));c.setLineWidth(r)
        c.circle(x,390-y,rad,fill=int(bool(col)),stroke=int(bool(edge)))
    def shape(self,pts,fill=None,edge=None,r=.75,closed=True):
        c=self.c
        if fill:c.setFillColor(HexColor(fill))
        if edge:c.setStrokeColor(HexColor(edge));c.setLineWidth(r)
        path=c.beginPath()
        path.moveTo(pts[0][0],390-pts[0][1])
        for x,y in pts[1:]:path.lineTo(x,390-y)
        if closed:path.close()
        c.drawPath(path,stroke=int(bool(edge)),fill=int(bool(fill)))
    def line(self,x,y,a,b,color=charcoal,r=.8):
        c=self.c
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(r)
        c.line(x,390-y,a,390-b)
    def text(self,x,y,t,z=12,font="R",color=charcoal,align=0,limit=None):
        w=pm.stringWidth(t,font,z)
        if limit and w>limit:z=z*limit/w;w=limit
        assert z>=8 and x-align*w>=0 and x+(1-align)*w<=600 and 0<=y<=390,(self.page,t,x,y,z,w)
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font,z)
        self.c.drawString(x-align*w,390-y,t)
    def tilt(self,x,y,a):
        self.c.saveState()
        self.c.translate(x,390-y)
        self.c.rotate(a)
        self.c.translate(-x,y-390)
    def flat(self):
        self.c.restoreState()
    def stamp(self,x,y,t,w,angle=8):
        self.tilt(x,y,angle)
        self.c.setFillAlpha(.85)
        self.c.setStrokeAlpha(.79)
        self.rect(x-w/2,y-18,w,36,None,red,2)
        self.rect(x-w/2+3,y-15,w-6,30,None,red,.75)
        self.text(x,y+7,t,21,"Display",red,.5,w-14)
        self.flat()
    def star(self,x,y,r,col):
        self.shape([(x+math.cos(j*math.pi/8)*r*m,y+math.sin(j*math.pi/8)*r*m) for j in range(16)
                    for m in ([1] if j%2==0 else [.46])],col)
    def sheet(self,x,y,w,h,stock,accent=forest,frame=True):
        self.rect(x+4,y+6,w,h,'#15282A')
        self.rect(x+2,y+3,w,h,'#614A32')
        self.rect(x,y,w,h,stock)
        rng=self.rng
        # Small flecks and fine ruling, with clear space around the lettering.
        self.c.saveState()
        self.c.setStrokeAlpha(.14)
        for j in range(320):
            px=x+rng.uniform(2,w-4)
            py=y+rng.uniform(2,h-3)
            self.line(px,py,px+rng.uniform(.1,1.9),py+rng.uniform(-.5,.5),oxblood,rng.uniform(.14,.9))
        self.flat()
        if frame:
            self.rect(x+8,y+8,w-16,h-16,None,accent,.6)
            self.rect(x+11,y+11,w-22,h-22,None,accent,1.35)
            for u in (x+10,x+w-10):
                for v in (y+10,y+h-10):
                    self.dot(u,v,6.3,stock,accent)
                    self.star(u,v,4.6,accent)
    def desk(self,color=charcoal):
        self.rect(0,0,600,390,color)
        for k in range(0,601,53):
            self.line(k,0,k,390,'#172C2C',.43)
            self.line(k+1,0,k+1,390,'#40514C',.32)
    def seal(self,x,y,r,col,bg):
        # The railway's wheel carries the original freight balance of Vey.
        for side in (-1,1):
            for i in range(4):
                start=r*.77
                stop=r*(2.6-.31*i)
                cy=y+r*(.25*i-.46)
                self.shape([(x+side*start,cy),(x+side*stop,cy-r*.39),
                            (x+side*(stop-.25*r),cy-r*.11),(x+side*start,cy+.2*r)],col)
        self.dot(x,y,r,bg,col,1.6)
        self.dot(x,y,r*.88,None,col,.6)
        for i in range(48):
            t=i*math.pi/24
            self.line(x+math.cos(t)*.87*r,y+math.sin(t)*.87*r,x+math.cos(t)*r,y+math.sin(t)*r,col,.6)
        self.line(x,y-.51*r,x,y+.45*r,col,1.5)
        self.dot(x,y-.55*r,1.7,col)
        self.line(x-r*.59,y-r*.32,x+r*.59,y-r*.32,col,1.4)
        self.shape([(x-r*.35,y+r*.57),(x,y+.28*r),(x+.35*r,y+.57*r)],col)
        for sign in (-1,1):
            u=x+sign*r*.46
            self.shape([(u-r*.21,y+r*.14),(u,y-.32*r),(u+r*.21,y+r*.14)],None,col,.7)
            self.shape([(u-r*.23,y+r*.13),(u,y+.33*r),(u+r*.23,y+.13*r)],col)
    def chart(self,name,code):
        self.rect(0,0,600,390,dusk)
        for i in range(0,601,12):self.line(i,0,i,390,'#22454C',.42)
        for i in range(0,391,12):self.line(0,i,600,i,'#22454C',.42)
        self.rect(17,16,566,358,None,'#A2B5A1',.83)
        self.rect(21,20,558,350,None,'#779086',.4)
        for u in (19,581):
            for v in (18,372):self.dot(u,v,3,dusk,vellum)
        self.text(38,47,"V E Y     /     "+code,10.6,"Mono",honey)
        self.text(37,83,name,29,"R",vellum)
        self.line(38,98,562,98,'#A2B5A1')
        self.seal(511,59,18,honey,dusk)

    def plan(self):
        self.chart("Tern House","F I R E   S U R V E Y     /     N E T   W H A R F")
        wall='#F4E6C7';wash='#2D5359';water='#79D6C9'
        self.rect(43,119,296,217,wash,wall,2)
        self.rect(163,119,56,217,dusk,wall)
        for i,names in enumerate(lodgers,1):
            right=(i%2==0)
            x=219 if right else 43
            y=119+(i-1)//2*36.16
            self.rect(x,y,120,36.16,None,wall,1.12)
            # Leave a visible break for the door into the passage.
            latch=x if right else x+120
            self.line(latch,y+10,latch,y+26,wash,3.4)
            self.line(latch,y+26,latch+(13 if right else -13),y+15,wall,1)
            self.text(x+(25 if right else 95),y+23,str(i).zfill(2),13,"Mono",wall,.5)
            for j in range(len(names)):
                u=x+(78-j*37 if right else 10+j*37)
                self.rect(u,y+9,32,17,wall,dusk,.55,2)
                self.rect(u+(22 if right else 3),y+11,7,13,dusk,None,0,1.5)
                self.line(u+(19 if right else 13),y+9,u+(19 if right else 13),y+26,wash)
            if i==5:self.star(x+110,y+26,4,honey)
        self.rect(170,326,42,13,dusk)
        for i in range(6):
            self.line(172,301+i*5,211,301+i*5,wall)
        self.text(191,354,"E N T R Y",10,"Mono",honey,.5)
        self.line(191,340,191,284,honey,1.45)
        self.shape([(186,288),(191,277),(196,288)],honey)
        self.dot(191,138,9,water)
        self.dot(191,138,4,dusk)
        self.shape([(191,138),(191,108),(362,108),(362,136),(378,136)],None,water,1.45,False)
        self.text(389,141,"Shared tap",16,"B",water)
        self.text(389,163,"On the landing",13,"R",wall)
        for i,(v,t) in enumerate([("12","rooms"),("16","beds"),("01","water account")]):
            y=196+i*47
            self.line(369,y-14,557,y-14,'#66868A',.6)
            self.text(372,y+17,v,25,"R",honey)
            self.text(426,y+14,t,14,"Sans",wall)
        self.star(373,344,5,honey)
        self.text(389,348,"Loose floorboard",12,"I",wall)

    def notice(self):
        self.desk('#354443')
        self.tilt(300,197,1)
        self.sheet(38,17,519,353,'#E9D7B2',charcoal)
        self.seal(298,55,22,charcoal,'#E9D7B2')
        self.text(74,60,"O F F I C E   O F   T H E",11,"Sans",charcoal)
        self.text(514,60,"P R E S I D E N T   O F   V E Y",11,"Sans",charcoal,1)
        self.text(298,117,"FREE PASSAGE",49,"Display",charcoal,.5)
        for x1,x2 in [(68,157),(437,527)]:
            self.line(x1,136,x2,136,charcoal,1.6)
            self.line(x1,139,x2,139,charcoal,.5)
        self.text(298,142,"NET WHARF    •    INLAND SERVICE",15,"B",forest,.5,268)
        self.rect(59,154,477,23,charcoal)
        self.text(298,170,"R A I L   O R D E R    4 1        /        C O N D I T I O N S",10,"Mono",vellum,.5)
        for j,t in enumerate(["One seat for each household on the water register.",
                              "Collect fare plates at the high platform.",
                              "Present the outward plate at the barrier."]):
            y=199+j*20
            self.text(76,y,"0"+str(j+1),12,"Mono",oxblood)
            self.text(107,y,t,13.2,"R")
        self.line(73,248,521,248,black,.55)
        self.text(76,265,"04",12,"Mono",oxblood)
        for j,t in enumerate(["On entering the factory gate, your water ration transfers to the mill.",
                              "You must be on the current payroll to draw it.",
                              "This clause applies to rehearsals."]):
            self.text(107,265+16*j,t,12.6,"R")
        self.stamp(440,322,"IN FORCE",123,9)
        self.text(77,333,secretary,20,"Hand",pen)
        self.text(202,333,"Secretary to the President",11.3,"I",forest)
        self.flat()

    def register(self):
        self.desk()
        self.tilt(300,198,-1.4)
        self.rect(22,23,556,344,'#112423',None,0,8)
        self.rect(19,16,556,344,'#532E20',honey,.7,8)
        for dx in (-1,1):
            x=299+dx*130
            for step in (7,4,2,0):
                self.rect(x-129,27+step,258,315,'#EDE2C3','#A89270',.65,4)
            self.text(x,65,"Tern House" if dx<0 else "Night register",22,"I",forest,.5)
            self.line(x-113,76,x+113,76,oxblood)
            self.line(x-113,78,x+113,78,oxblood,.48)
            for u,t in [(-98,"ROOM"),(-10,"RESIDENT"),(91,"IN")]:
                self.text(x+u,94,t,10.6,"Mono",forest,.5)
            self.line(x-75,80,x-75,313,'#B78869',.68)
            self.line(x+74,80,x+74,313,'#B78869',.68)
            page=[(room,person) for room,ns in enumerate(lodgers,1) for person in ns]
            for j,(number,resident) in enumerate(page[:8] if dx<0 else page[8:]):
                y=116+j*26
                self.line(x-113,y+4,x+113,y+4,'#90997E',.51)
                self.text(x-96,y,str(number).zfill(2),13.5,"Mono",charcoal,.5)
                self.tilt(x,y,self.rng.uniform(-1.8,1.8))
                self.text(x-64,y,resident,14.4,"Hand",pen,0,130)
                self.shape([(x+84,y-6),(x+89,y-1),(x+99,y-13)],None,pen,1.7,False)
                self.flat()
            if dx<0:
                self.text(x-103,331,"5  /  loose board",12,"Hand",oxblood)
            else:
                self.text(x+100,331,"16 present",15,"Hand",oxblood,1)
        for i in range(8):
            self.line(293,52+i*35,304,53+i*35,'#6A4739',1.8)
        self.flat()

    def ballot_paper(self,flip=False):
        board='#15302F'
        self.desk(board)
        self.tilt(300,113,1.4)
        col='#F2DBAE' if not flip else '#EBD9B4'
        pts=[(39,29),(561,29),(561,137),(546,148),(561,159),(561,207),(39,207)]
        if flip:pts=[(600-x,y) for x,y in pts]
        self.shape([(x+5,y+5) for x,y in pts],'#0B2021')
        self.shape(pts,col,faint)
        for x in (58,542):
            for y in range(41,207,19):
                if 130<y<165:continue
                self.dot(x,y,3.6,board,oxblood,.38)
        for x in (69,531):
            self.line(x,32,x,203,'#B19C7D',.65)
        for y in (66,68):
            self.line(78,y,522,y,charcoal,.58)
        self.text(79,57,"RAIL ORDER   /   41",13,"Mono",forest)
        self.text(520,57,"VOTE   /   NOON" if not flip else "AUTHORITY   /   REVERSE",13,"Mono",forest,1)
        return board
    def ballot(self):
        bg=self.ballot_paper()
        self.text(300,96,"Inland evacuation route",21,"B",charcoal,.5)
        for i,choice in enumerate(votes):
            x=101.5+36*i
            self.rect(x-18,107,36,56,None,"#906E52",.65)
            self.text(x,123,f"{i+1:02}",12,"Mono",charcoal,.5)
            self.line(x-17,129,x+17,129,'#907558',.45)
            if choice:
                self.dot(x,146,9,'#B79B6D')
                self.dot(x-.5,147,8.2,bg)
            else:self.dot(x,146,8.2,None,'#AD956F',.6)
        self.text(82,187,"PUNCHED   /   YES       BLANK   /   NO",11,"Mono",forest)
        self.text(519,187,"7   FOR      5   AGAINST",11,"Mono",charcoal,1)
        self.flat()
        self.tilt(300,290,-2.3)
        self.sheet(67,229,465,128,'#E9E6CB',charcoal,False)
        self.line(82,260,517,260,charcoal)
        self.text(83,252,"WEIGH HOUSE    /    GUARD’S DUTY BOOK",11.4,"Mono",charcoal)
        self.text(516,252,"SAME WATCH",10.5,"Mono",oxblood,1)
        for j,(x,t,v) in enumerate([(87,'SEAT','04'),(164,'NAME','Bess Corren'),(329,'POST','Infirmary')]):
            self.text(x,280,t,11,"Mono",forest)
            self.text(x,304,v,16,"Hand",pen)
        self.line(82,312,517,312,'#9A937F')
        self.text(87,336,"ADMITTED",10.9,"Mono",forest)
        self.text(157,337,"6 a.m.",15,"Hand",pen)
        self.text(328,336,"RELEASED",10.9,"Mono",forest)
        self.text(410,337,"8 p.m.",15,"Hand",pen)
        self.flat()

    def proxy(self):
        bg=self.ballot_paper(True)
        self.text(300,91,"Seat 04     /     Bess Corren",19,"B",charcoal,.5)
        self.text(300,109,"A sick adviser may authorise the secretary to cast one vote.",13.8,"I",charcoal,.5)
        # Hold the top edge fixed as the slip is turned over. Each punch
        # must lie on the same physical spot on both faces.
        for i,choice in enumerate(votes):
            if choice:
                x=600-(101.5+36*i)
                self.dot(x,146,9,'#B79B6D')
                self.dot(x+.5,147,8.2,bg)
        self.line(300,119,300,195,'#967B5B')
        for x,label in [(185,'SECRETARY CASTING VOTE'),(416,'ADVISER’S PERMISSION')]:
            self.text(x,128,label,11.6,"Mono",forest,.5)
            self.text(x,185,secretary,23,"Hand",pen,.5)
            self.line(x-89,188,x+89,188,pen)
        self.flat()
        self.tilt(308,293,-2)
        self.sheet(111,231,378,123,'#F0EBD7',forest,False)
        self.line(127,244,127,342,'#C47050',.7)
        for i in range(3):self.line(129,274+29*i,470,274+29*i,'#9BAFA3',.7)
        self.text(144,269,"Please read both names aloud.",17,"Hand",pen)
        self.text(144,298,"Then read the name at the top.",17,"Hand",pen)
        self.text(453,327,"Station clerk, Net Wharf",13.5,"I",oxblood,1)
        self.flat()

    def amendment(self):
        self.desk()
        self.tilt(300,195,-1.1)
        self.sheet(48,15,500,352,'#F1E6CB',forest)
        self.seal(298,56,22,forest,'#F1E6CB')
        self.text(85,58,"V E Y     R A I L W A Y",11,"Sans",forest)
        self.text(509,58,"N E T     W H A R F",11,"Sans",forest,1)
        self.text(298,111,"RETURN WARRANT",34,"Display",forest,.5)
        self.text(298,133,"A M E N D M E N T   T O   O R D E R   4 1",11.7,"Mono",oxblood,.5)
        self.line(78,147,518,147,forest)
        for j,(v,t) in enumerate([('01','CARRIAGE'),('16','OUTWARD'),('16','RETURN')]):
            x=147+j*151
            self.text(x,188,v,35,"R",forest,.5)
            self.text(x,207,t,12.5,"Mono",charcoal,.5)
            if j:self.line(x-74,155,x-74,214,forest,.75)
        self.line(78,221,518,221,forest)
        self.text(298,246,"Admit all sixteen residents on the Tern House night register.",14,"R",charcoal,.5)
        self.text(298,268,"All passengers retain their water rights at home.",14,"B",charcoal,.5)
        self.text(94,313,"Avel Rinn",29,"Hand",pen)
        self.line(86,320,255,320,pen,.6)
        self.text(91,336,"President of Vey",12,"I",pen)
        self.stamp(414,309,"THIS  TRAIN  ONLY",176,8)
        self.flat()

    def arrow(self,x,y,angle,col,r=7):
        a=math.radians(angle)
        self.shape([(x+dx*r*math.cos(a)-dy*r*math.sin(a),
                     y+dy*r*math.cos(a)+dx*r*math.sin(a))
                    for dx,dy in [(1,0),(-.62,.75),(-.36,0),(-.62,-.75)]],col)
    def water(self):
        self.chart("District water valves","W A T E R   O F F I C E     /     N E T   W H A R F")
        live='#86D7C8'
        shut='#FF916E'
        self.line(300,110,300,319,'#66868A')
        for j,x in enumerate([42,315]):
            self.text(x,129,["01    FIRST ROW","02    RESERVE ROW"][j],14,"Mono",honey)
            self.text(x,151,["Open both lines","Close the street"][j],16,"R",vellum)
            self.line(x+32,196,x+32,262,live,4)
            self.shape([(x,229),(x+9,229),(x+14,216),(x+20,240),(x+24,229),(x+33,229)],None,honey,2.6,False)
            self.dot(x+32,229,4.75,live)
            for i,y in enumerate([196,262]):
                col=shut if i and j else live
                self.line(x+31,y,x+89,y,live,4)
                if col==live:
                    self.line(x+90,y,x+144,y,live,4)
                    self.arrow(x+142,y,0,live,6.3)
                else:
                    for k in range(5):
                        self.line(x+104+9*k,y,x+108+9*k,y,'#B4897B',2)
                self.dot(x+84,y,15,dusk,col,1.7)
                if col==shut:self.line(x+84,y-11,x+84,y+11,col,3.8)
                else:self.line(x+72,y,x+96,y,col,3.8)
                self.text(x+155,y-3,["Hospital","Street"][i],14,"Sans",vellum)
                self.text(x+155,y+13,"OPEN" if col==live else "CLOSED",11,"Mono",col)
            self.text(x,306,["One pulse to every valve.","The hospital line is protected."][j],12.6,"I",vellum)
        self.line(38,324,562,324,'#A2B5A1',.55)
        self.text(300,348,"Each row of widow lanterns can repeat a single pulse.",14.5,"R",vellum,.5)

    def rail(self):
        self.desk()
        self.sheet(21,14,552,355,'#ECE1C4',charcoal)
        self.text(51,54,"VEY  RAILWAY     /     SIGNAL  OFFICE",12,"Mono",forest)
        self.text(547,54,"SHEET  4",12,"Mono",forest,1)
        self.text(49,89,"The inland junction",30,"R",charcoal)
        self.line(50,103,547,103,forest)
        self.line(50,106,547,106,forest,.5)
        ochre='#A36623'
        self.text(53,142,"Net Wharf",14.5,"B",charcoal)
        self.text(254,128,"Ice and water",12,"Sans",ochre,.5)
        self.text(414,142,"Stop",12.5,"B",oxblood,.5)
        self.text(534,142,"Mill",13.5,"B",charcoal,.5)
        # The two lines cross the freight road. The return points are before the gate.
        for x in [250,257]:self.line(x,136,x,261,ochre,1.8)
        for y in range(138,262,8):self.line(248,y,259,y,ochre,.91)
        self.arrow(253.5,202,90,ochre,8)
        self.line(81,164,535,164,charcoal,3.7)
        self.line(81,236,278,236,forest,5)
        self.line(80,164,410,164,oxblood,4.9)
        self.shape([(410,170),(375,170),(278,236),(216,236)],None,forest,5,False)
        for x in (150,330):self.arrow(x,164,0,oxblood,8)
        self.arrow(330,201,146,forest,8)
        self.arrow(152,236,180,forest,8)
        for x,y,col in [(81,164,oxblood),(81,236,forest),(375,167,forest),(410,167,oxblood),(535,164,charcoal)]:
            self.dot(x,y,6.5,vellum,col,2.4)
        self.line(458,130,458,222,charcoal,2.1)
        for y in range(136,220,9):self.line(458,y,464,y-5,charcoal,1)
        self.text(505,203,"Factory",12.6,"B",oxblood,.5)
        self.text(505,218,"gate",12.6,"B",oxblood,.5)
        self.text(51,257,"Coast track",13,"B",forest)
        self.text(388,247,"Change engines here",13,"I",forest,.5)
        self.line(49,271,548,271,forest)
        for i,(t,cap) in enumerate([("11.10","Ice train clear"),("11.16","Return line clear"),("11.18","Water train due")]):
            x=125+i*172
            self.text(x,308,t,27,"R",oxblood if i==1 else charcoal,.5)
            self.text(x,332,cap,13.5,"Sans",forest,.5)
            if i:self.line(x-86,280,x-86,342,'#A69476')
    def pipes(self):
        self.chart("Heating pipes","R A I L W A Y    W E I G H    H O U S E")
        self.text(48,130,"WOMEN’S FLOOR",12,"Mono",honey)
        self.text(48,218,"MEN’S FLOOR",12,"Mono",honey)
        self.text(48,289,"LOWER LANDING",12,"Mono",honey)
        for y in (151,239,304):
            self.line(43,y,276,y,'#8CA59B',1.25)
            for k in range(19):self.line(44+k*12,y+6,51+k*12,y,'#688484',.6)
        def section(x,y,y2,col):
            self.rect(x-4,y,8,y2-y,dusk,col,1.15)
            for v in (y,y2):self.rect(x-7,v-3,14,6,dusk,col,1.2)
        section(195,112,168,vellum)
        section(195,206,235,vellum)
        section(245,112,276,honey)
        for k in range(6):
            self.line(191,175+k*4,191,177+k*4,vellum,.6)
            self.line(199,175+k*4,199,177+k*4,vellum,.6)
        self.shape([(121,179),(157,179),(188,188)],None,vellum,.8,False)
        self.text(48,183,"Removed",13.5,"I",vellum)
        self.line(233,281,256,281,'#FD9276',2.9)
        self.text(271,286,"Cut off",13,"I",'#FD9276')
        self.line(315,111,315,261,'#688484')
        self.text(344,130,"At the bed",19,"R",vellum)
        self.text(344,153,"Just before midnight",13.5,"I",vellum)
        for j,(y,num,t) in enumerate([(188,2,"Yes."),(240,4,"Is the line clear?")]):
            for k in range(num):
                x=352+k*20
                self.dot(x,y-1,6,honey)
                self.line(x+3,y-3,x+3,y-16,honey,1.45)
            self.text(443,y+3,t,13.3,"R",vellum,0,118)
            if j==0:self.line(345,207,552,207,'#68918E',.7)
        self.line(38,319,562,319,'#A2B5A1')
        self.text(300,347,"The second pipe leads to the old speaking horn.",14.5,"R",vellum,.5)
