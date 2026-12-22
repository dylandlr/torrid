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
        say(45,730,'PLAN SOURCE   /   '+credit,'M',10.5,rust,lim=510)
        c.linkURL(url,(45,59,555,89),relative=0,thickness=0)
        foot('The city survey   /   proposals')
        c.showPage()

    begin(1,'Bell Street and the hospital lifts')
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
    end('North is up. A solid dot marks one upper room. A ring marks two.',
        'Porters in Vey need to know which doors take a bed upstairs. Start at the Exchange, the city’s auction hall. Follow the gold line north to Hospital Reach. There’s a lift behind each of the fourteen marked doors along the way. Five serve two rooms apiece. Count the rings twice and you’ll find nineteen rooms.\\nThe crossings borrow their regular spacing from Manhattan’s street grid. The lift positions are a proposal. A porter should be able to carry soup all the way to the hospital without turning off Bell Street.',
        'Library of Congress   /   Manhattan, Commissioners’ Plan of 1811','https://www.loc.gov/item/2005625335/')

    begin(2,'The school window in Dyers’ Close')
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
    end('Seen from above, the gold line shows the path of the reflected light.',
        'Neve can’t get the signatures she needs to attend school in Vey. She waits in the porch above the laundry yard. A pane on its outer rail reflects the blackboard behind her. The gold line traces the light from the slate to the glass and back to her eyes. That’s why she can write her name backwards.\\nThe school faces a square like those in Savannah. A child at street level sees only drying sheets. From the porch, Neve should be able to follow a whole lesson.',
        'National Park Service   /   Savannah ward plan, figure 2.2','https://parkplanning.nps.gov/showFile.cfm?projectID=79971&sfid=320941#page=10')

    begin(3,'Seven bridges in Vey’s harbour')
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
    end('North is up. D marks deep water, S the shallows. Cabs use the outer roads.',
        'A porter can see her stall in Saffron Market from the ferry at Net Wharf. Today the bridge between them is raised to let a tug through. Follow her oranges along the gold line, south to City Hall, east to the Aquarium and north again. They arrive smelling faintly of fish.\\nVenice inspired the six islands, each with its own trade. Three bridges cross the deep channel and four span the shallows. The bins of orange peel belong beside the market steps. In a fog the porter can smell her way home.',
        'UNESCO World Heritage Centre   /   Venice and its Lagoon','https://whc.unesco.org/en/list/394/')

    begin(4,'A walk along the dry canal')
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
    end('Teal marks dry canals, ivory the roads above them. Walk the gold line.',
        'The gates at the bottom of the map keep salt tides out of Vey’s old ferry canal. Inland, the water has dried up. Take the stairs at the left, follow the curve of the empty canal under the road and climb the ramp towards the gates.\\nThe plan borrows Amsterdam’s curved canals and the roads that run across them. At the last step a pilot’s daughter mends shoes on a plank across her knees. She knows who took the shortcut. Every stitch around the soles is white with salt.',
        'UNESCO Urban Heritage Atlas   /   Amsterdam, canal district','https://whc.unesco.org/en/urban-heritage-atlas/amsterdam/')

    begin(5,'The Kettle Mile tram crossing')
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
    end('The paired lines are tram rails. The boy with the bread follows the gold line.',
        'The baker tips the cart back and the loaves slide into a boy’s arms. Follow the gold route beside the tram hall. Past the last corner the boy slips the bread through a drain cover. Children live in a shelter under this street. They have good reason to keep their address a secret.\\nThe clipped corners come from Barcelona’s Eixample district. They let the baker see both rails before he pushes a loaded cart across. The far wall of the hall hides the drain from anyone waiting on the platform.',
        'Ajuntament de Barcelona   /   L’Eixample, district and neighbourhoods','https://ajuntament.barcelona.cat/eixample/es/el-distrito-y-sus-barrios')

    begin(6,'Two bells on the way to water')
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
    end('Circles mark public squares. Gold shows how far a person can see.',
        'A stranger gets off the tram in a Vey district called the Rushes. How far to the public water tank? A woman holds up two fingers. “That many bells.” He waits for the hour. She turns him until he sees two bells hanging together in a frame.\\nLong diagonal streets connect public squares in Washington. Here the route bends at the bells. Two floors of housing hide the tank from the tram stop. Reach the bells and turn right. At the end of the second avenue you can see the tank, marked “Public cistern” on the plan.',
        'Library of Congress   /   Andrew Ellicott, plan of Washington, 1792','https://www.loc.gov/item/88694161/')
