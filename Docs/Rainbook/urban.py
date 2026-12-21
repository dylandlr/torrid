"""Editable Vey atlas. Plan coordinates run east and south from the upper left.
One design unit = one PDF point. Diagrams are independent and have no fixed scale.
"""
from math import sin, cos, radians
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth

WARDS = [('High Ward','Low Gardens','Hospital Reach'),
         ('Brassworks','Dyers’ Close','Shuttle Row'),
         ('Pilots’ Row','Salt Court','Fare Street')]
PORT = [('Net Wharf','Saffron Market'),('City Hall','Aquarium'),('Velvet Quay','Freight Cut')]

def urban(c,start,foot,say,box,body,link):
    sea,grid,lot,wall,ink,white,gold,rust = ('#122B30','#28454A','#598783','#ACBDA6','#0F2327','#FAF1DA','#FFCC75','#91361F')
    def rect(x,y,w,h,t=lot):
        box(50+x,120+y,w,h,t)
    def path(points,t=wall,w=1,fill=None):
        p=c.beginPath()
        for i,(x,y) in enumerate(points):
            (p.lineTo if i else p.moveTo)(50+x,680-y)
        if fill:
            p.close()
            c.setFillColor(HexColor(fill))
        c.setLineWidth(w)
        c.setStrokeColor(HexColor(t))
        c.drawPath(p,fill=int(bool(fill)),stroke=1)
    def dot(x,y,r=4,t=gold):
        c.setFillColor(HexColor(t))
        c.circle(50+x,680-y,r,fill=1,stroke=0)
    def tag(x,y,s,t=white):
        w=stringWidth(s,'M',11)+12
        rect(x-w/2,y-9,w,17,ink)
        say(x+50,y+123,s,'M',11,t,.5)
    def route(*pts):
        path(pts,ink,6)
        path(pts,gold,2.3)
        for x,y in pts:
            dot(x,y,5,ink)
            dot(x,y,3)
    def block(x,y,w,h,n=4):
        rect(x,y,w,h,grid)
        for i in range(n):
            for k in range(2):
                a=x+i*w/n+1
                b=y+k*h/2+1
                rect(a,b,w/n-2,h/2-2,wall if (i+k)%3 else lot)
                rect(a+3,b+2,w/n-8,1,sea)
    def begin(i,title):
        start(i+109,title)
        say(45,42,'GREATER VEY    /    PLANNING STUDIES                     PROPOSAL   %02d'%i,'M',11,rust)
        say(44,86,title,'R',33)
        box(40,110,520,356,sea)
        c.saveState()
        c.setLineJoin(1)
        for i in range(0,501,20):
            path([(i,0),(i,336)],grid,.45)
        for i in range(0,337,20):
            path([(0,i),(500,i)],grid,.45)
    def end(key,story,credit,url):
        c.restoreState()
        say(45,489,key,'M',11,rust,lim=510)
        y=body(45,508,story,510,14)
        assert y<706,(y,credit)
        box(45,710,510,.55,rust)
        say(45,730,'OPEN SOURCE   /   '+credit,'M',10.5,rust,lim=510)
        c.linkURL(url,(45,59,555,89),relative=0,thickness=0)
        foot('The city survey   /   proposals')
        c.showPage()

    begin(1,'A porter’s map of Bell Street')
    for j,(left,right,street) in enumerate(WARDS):
        y=10+92*j
        for x,name in [(20,left),(276,right)]:
            block(x,y,204,66,8)
            tag(x+102,y+33,name)
            for i in range(2+(j==0)):
                a=x+12+i*77
                dot(a,y+55,6,ink)
                dot(a,y+55,4)
                if i==0 and (j,x)!=(2,276):
                    dot(a,y+55,2,ink)
        tag(130,y+79,street,gold)
    route((250,297),(250,273),(250,181),(250,89),(250,11))
    tag(309,273,'Bell Street',gold)
    tag(250,311,'THE EXCHANGE')
    tag(464,307,'N ^')
    end('NORTH UP   /   Gold dot   one upper room      Ring   two upper rooms',
        'The surveyor wanted house numbers. The porters wanted to know which doors took a bed. Here are the fourteen lift houses, with a second room marked in five. Try carrying broth north from the Exchange. Beyond Fare Street a porter can walk in a straight line all the way to Hospital Reach.\\nManhattan’s commissioners laid a repeating grid over very different ground. We borrow its regular crossings, then give each ward a different way upstairs. The house positions are a trial arrangement. Count nineteen rooms before moving a door.',
        'Library of Congress   /   Manhattan, Commissioners’ Plan of 1811','https://www.loc.gov/item/2005625335/')

    begin(2,'Where Neve stood')
    for x in (21,353):
        for y in (14,129,244):
            block(x,y,126,78,4)
    for y in (14,244):
        block(166,y,168,78,5)
    rect(166,111,168,114,lot)
    rect(174,119,152,98,grid)
    path([(174,168),(326,168)],wall,3)
    path([(250,119),(250,217)],wall,3)
    for x in (193,214,286,307):
        for y in (136,200):
            dot(x,y,9,lot)
            dot(x,y,5,wall)
    tag(250,53,'Roll School')
    tag(250,286,'Wash house')
    tag(84,168,'Cloth yard')
    tag(415,168,'Drying loft')
    route((221,77),(250,94),(279,77))
    rect(213,91,74,3,white)
    tag(337,102,'Window',gold)
    tag(250,167,'Launderers’ Court')
    tag(190,76,'Neve',gold)
    tag(313,76,'Slate',gold)
    tag(414,231,'Pip’s Passage')
    end('DYERS’ CLOSE   /   Gold   reflected sightline, shown in plan',
        'On washing day the women hang sheets across the court. From the south gate you would swear the school had gone. Walk round to the north side and climb the return of the school porch. A pane set flush with the door catches the slate behind you.\\nSavannah gives a ward a square and reserves prominent lots for public use. Give our school one such lot. Recess the porch into its footprint, with the window on the outer rail. Test the reflection at a child’s eye height. The first thing Neve should see is the last letter.',
        'National Park Service   /   Savannah ward plan, figure 2.2','https://parkplanning.nps.gov/showFile.cfm?projectID=79971&sfid=320941#page=10')

    begin(3,'Seven bridges at high water')
    for x in (114,386):
        for y in (81,200):
            rect(x-6,y,12,49,wall)
    for j,names in enumerate(PORT):
        y=14+119*j
        rect(193,y+28,114,14,wall)
        for x,name in zip((24,296),names):
            rect(x,y,180,70,lot)
            block(x+11,y+8,158,54,6)
            tag(x+90,y+35,name)
    for x in (14,486):
        path([(x,15),(x,321)],wall,2)
    for y in (49,168,287):
        tag(250,y-17,'D',white)
    for x in (114,386):
        for y in (108,227):
            tag(x+20,y,'S')
    route((198,29),(198,79),(114,79),(114,138),(198,138),(198,163),(302,163),(302,138),(386,138),(386,79))
    tag(233,15,'Ferry',gold)
    tag(250,72,'CLOSED',gold)
    end('NORTH UP   /   D   deep channel     S   shallows     Outer lines   cab roads',
        'The market porter can see her stall from the ferry. Today the north bridge is up for a tow. Her oranges must go south to City Hall, east to the Aquarium and north again. They arrive smelling faintly of fish.\\nVenice suggests how a trade can give an island its identity. Keep Vey’s own seven crossings and give each landing a different smell. At the market put the peel bins close to the steps. On a foggy morning a visitor coming off the shallow bridge will know where to turn.',
        'UNESCO World Heritage Centre   /   Venice and its Lagoon','https://whc.unesco.org/en/list/394/')

    begin(4,'The ferry walks home')
    def polar(r,a):
        return (250+r*sin(radians(a)),302-r*cos(radians(a)))
    def arc(r,a,b):
        return [polar(r,a+i*(b-a)/28) for i in range(29)]
    for r in (68,126,184,242):
        for a in range(-60,60,15):
            for b in (a+1,a+7.7):
                path(arc(r,b,b+6)+arc(r+36,b+6,b),sea,.8,wall if a%2 else lot)
    for r in (114,172,230):
        path(arc(r,-60,60),grid,11)
        path(arc(r,-60,60),lot,1)
    for a in (-45,-15,15,45):
        path([polar(55,a),polar(283,a)],white,2)
    path(arc(172,-45,15),gold,3)
    route(polar(278,-45),polar(172,-45))
    route(polar(172,15),polar(55,15),(250,285))
    path([(40,302),(460,302)],lot,13)
    rect(224,288,52,29,wall)
    tag(250,302,'Locks')
    tag(250,326,'TIDAL WATER')
    tag(250,69,'Outer cut')
    tag(250,150,'Ferry bed',gold)
    tag(88,87,'Stairs',gold)
    tag(315,250,'Ramp',gold)
    end('INLAND   /   Teal   dry cuts     Ivory   causeways     Gold   walking route',
        'At the locks a pilot’s daughter rents the bottom step. With a plank across her knees she can mend a shoe while the owner stands on the next tread up. Every pair comes in with the same fine dust in the welt.\\nTurn the arcs of Amsterdam’s canal district into the edges of an abandoned ferry bed. Leave the radial streets high on their causeways. A walker can take the stairs down, follow the middle curve under a road and climb the long ramp to the locks. Only the strip beyond the gates still takes the tide.',
        'UNESCO Urban Heritage Atlas   /   Amsterdam, canal district','https://whc.unesco.org/en/urban-heritage-atlas/amsterdam/')

    begin(5,'A corner at Kettle Mile')
    for i in range(5):
        for j in range(4):
            x,y=12+98*i,10+83*j
            if (i,j) in [(0,3),(1,2),(2,2),(2,1),(3,1),(4,0)]:
                continue
            path([(x+12,y),(x+72,y),(x+84,y+12),(x+84,y+52),(x+72,y+64),(x+12,y+64),(x,y+52),(x,y+12)],wall,1,lot)
            rect(x+16,y+13,52,38,grid)
            for a in range(4):
                rect(x+16+a*14,y+2,10,9,wall)
                rect(x+16+a*14,y+53,10,9,wall)
    for dy in (-6,6):
        path([(8,320+dy),(492,16+dy)],white,1.5)
    for i in range(38):
        x=14+i*12.7
        y=320-(x-8)*304/484
        path([(x-5,y-8),(x+5,y+8)],lot,1)
    route((201,83),(201,161),(299,161),(299,249),(399,249))
    tag(250,132,'Tram hall')
    tag(139,83,'Bread cart',gold)
    tag(390,266,'Drain',gold)
    tag(95,299,'Platform')
    end('STREET LEVEL   /   Twin rails   tram alignment     Gold   handcart crossing',
        'At the corner the baker tips the cart onto its back legs. The loaves slide neatly into the boy’s arms. He walks the last few yards to the drain with a sack over his shoulder, exactly as he did when the inspector was still buying his breakfast here.\\nCut the corners as in Barcelona’s Eixample. Where the tram runs diagonally, trade two half blocks for a public hall. From the bread cart the player should see both rails. Keep the cover of the drain out of sight until the turn beyond the hall.',
        'Ajuntament de Barcelona   /   L’Eixample, district and neighbourhoods','https://ajuntament.barcelona.cat/eixample/es/el-distrito-y-sus-barrios')

    begin(6,'The bell you can see')
    for i in range(7):
        for j in range(5):
            block(10+70*i,11+65*j,60,54,3)
    nodes=[(75,266),(285,71),(425,201)]
    path(nodes,sea,26)
    path(nodes,wall,12)
    for x,y in nodes:
        dot(x,y,32,sea)
        dot(x,y,24,lot)
        dot(x,y,13,grid)
    route((75,266),(285,71),(425,201))
    tag(93,303,'Tram stop')
    tag(285,34,'Bell frame',gold)
    tag(425,238,'Public cistern')
    tag(110,158,'West avenue')
    tag(404,98,'East avenue')
    end('THE RUSHES   /   Gold   open views     Circles   public ground',
        'A stranger getting off the tram asks how far it is to the cistern. A woman at the stop holds up two fingers. “That many bells.” He waits for the hour. She takes him by the sleeve and turns him until he sees the two bells hanging together in their frame.\\nWashington’s long diagonal avenues link public spaces across a grid. Fold one at the bell frame. The walker who reaches the first landmark should discover the second in the turn. Block the direct view from the tram with two storeys of housing.',
        'Library of Congress   /   Andrew Ellicott, plan of Washington, 1792','https://www.loc.gov/item/88694161/')
