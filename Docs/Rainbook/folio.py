"""Net Wharf. A horizontal art folio and optional private reference sheets.
See the Rainbook README. All print positions here are measured from the top.
"""
from pathlib import Path
import csv
import argparse
from functools import lru_cache
from io import BytesIO

from PIL import Image
from reportlab import rl_config
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from warrants import Desk

rl_config.useA85 = 0
for name, file in [('R','georgia'),('I','georgiai'),('B','georgiab')]:
    pm.registerFont(TTFont(name, f'C:/Windows/Fonts/{file}.ttf'))

HOME = Path(__file__).resolve().parent
LOCAL = HOME.parents[1]/'Saved'/'Rainproof'/'abyss'
W,H = 1080,720
PAPER,INK,RED,GOLD,STEEL,PALE='#F5EEDC','#142726','#AA4028','#F2B678','#394E4A','#D5D0BD'
LINEN='#E7DCC3'
BLACK='#0B1B1D'
c=None
folio=0
page_log=[]
placed=[]
palette=None
studies=None

def init(file, title):
    global c,folio
    folio=0
    page_log.clear()
    placed.clear()
    c=Canvas(str(file),pagesize=(W,H),pageCompression=1,invariant=True)
    c.setTitle(title)
    c.setAuthor('Torrid')

def colour(x):
    return HexColor(x)

def rect(x,y,w,h,col):
    c.setFillColor(colour(col))
    c.rect(x,H-y-h,w,h,stroke=0,fill=1)

def rule(x,y,ex,ey,col=None,t=.65):
    c.setStrokeColor(colour(col or palette[2]))
    c.setLineWidth(t)
    c.line(x,H-y,ex,H-ey)

def marker(x,y,fill=None,size=4):
    c.setFillColor(colour(fill or palette[2]))
    c.circle(x,H-y,size,stroke=0,fill=1)

def t(s,x,y,fs=16,font='R',col=None,align=0,width=None,tracking=0):
    if not s:return
    w=pm.stringWidth(s,font,fs)+tracking*(len(s)-1)
    if width and w>width+.1:raise ValueError((folio,round(w,1),width,s))
    x-=w*align
    assert x>=-1 and x+w<=W+1 and y<H, (folio,x,y,w,s)
    p=c.beginText(x,H-y)
    p.setFont(font,fs)
    p.setFillColor(colour(col or palette[0]))
    p.setCharSpace(tracking)
    p.textOut(s)
    p.setCharSpace(0)
    c.drawText(p)

def body(s,x,y,w,fs=19.5,ld=None,col=None,font='R',limit=668):
    ld=ld or fs*1.38
    for para in s.split('\n'):
        row=''
        for word in para.split():
            test=(row+' '+word).strip()
            if pm.stringWidth(test,font,fs)>w and row:
                t(row,x,y,fs,font,col,width=w)
                y+=ld
                row=word
            else:row=test
        t(row,x,y,fs,font,col,width=w)
        y+=ld*1.5
    last=y-ld*1.5
    if last>limit+.5: raise ValueError((folio,round(last),limit,s[:55]))
    return last

def tag(s,x,y,col=None,align=0,fs=14,width=None,tracking=.7):
    t(s.upper(),x,y,fs,'Mono',col or palette[2],align,width,tracking)

def title(s,x,y,fs=48,w=950,col=None):
    for line in s.split('\n'):
        t(line,x,y,fs,'R',col,width=w)
        y+=fs*1.08

def link(dest,x,y,w,h):
    c.linkRect('',f's{dest}',(x,H-y-h,x+w,H-y),relative=0,thickness=0)

def sym(x,y,r,col=None,bg=None):
    d=Desk(c,585)
    c.saveState()
    c.translate(0,H-390)
    d.seal(x,y,r,col or palette[2],bg or palette[3])
    c.restoreState()

def page(name,section='',numbers='',dark=False,style='std',private=False):
    global folio,palette
    if folio:c.showPage()
    folio+=1
    page_log.append(name)
    c.bookmarkPage(f's{folio}')
    c.addOutlineEntry(f'{folio:02}    {name}',f's{folio}',level=0,closed=False)
    bg=(INK if dark is True else dark) if dark else PAPER
    palette=(PAPER,PALE,GOLD,bg) if dark else (INK,STEEL,RED,bg)
    rect(0,0,W,H,bg)
    if style=='std':
        tag('Torrid     /     Net Wharf',40,36,fs=14,tracking=1.4)
        tag(section,540,36,palette[1],.5,13.6,400)
        tag('Studio copy' if private else ('Book    '+numbers if numbers else 'Design studies'),1040,36,align=1,fs=13.8,width=295)
        rule(40,52,1040,52,t=.85)
        footer(private)

def footer(private=False):
    rule(40,676,1040,676,palette[2],.7)
    tag('Private reference    /    Dishonored Visual Archive' if private else 'Contents    /    02',40,703,palette[1],fs=12.8,tracking=1)
    if not private and folio!=2:link(2,35,681,205,32)
    if not private:
        sym(540,698,10)
    tag(f'{folio:02}     /     '+ ('08' if private else '24'),1040,703,align=1,fs=13.5)
    if folio<(8 if private else 24):link(folio+1,921,681,128,32)

@lru_cache(maxsize=None)
def artfile(key):
    if key.startswith('%'):
        return studies[key[1:]][0]
    if key.startswith('#'):return HOME/'recorder'/(key[1:]+'.jpg')
    return HOME/'plates'/(key+('.webp' if key.startswith('o') else '.jpg'))

@lru_cache(maxsize=None)
def data(key):
    path=artfile(key)
    with Image.open(path) as im:
        w,h=im.size
        if im.format=='JPEG' and im.mode=='RGB':return str(path),w,h
        fp=BytesIO()
        im.convert('RGB').save(fp,'JPEG',quality=95,optimize=True)
        fp.seek(0)
        return ImageReader(fp),w,h

def pic(key,x,y,w,h,mode='fill',fx=.5,fy=.5,zoom=1):
    key=str(key)
    img,iw,ih=data(key)
    if studies is None:assert not key.startswith('%')
    k=(max if mode=='fill' else min)(w/iw,h/ih)*zoom
    u,v=x+(w-iw*k)*fx,y+(h-ih*k)*fy
    c.saveState()
    p=c.beginPath()
    p.rect(x,H-y-h,w,h)
    c.clipPath(p,stroke=0)
    c.drawImage(img,u,H-v-ih*k,iw*k,ih*k)
    c.restoreState()
    placed.append((folio,key,round(iw*k),round(ih*k)))

def record(n,x,y,w,top=0,height=390):
    scale=w/600
    c.saveState()
    p=c.beginPath()
    p.rect(x,H-y-height*scale,w,height*scale)
    c.clipPath(p,stroke=0)
    c.translate(x,H-y-(390-top)*scale)
    c.scale(scale,scale)
    Desk(c,n).draw()
    c.restoreState()

def small(s,x,y,width,col=None):
    t(s,x,y,15.4,'Sans',col or palette[1],width=width)

def detail(n,desc,x,y,w,fs=18,limit=664):
    tag(n,x,y,width=w)
    return body(desc,x,y+29,w,fs,limit=limit)

def fullside(name,key,running,nums,heading,caption,pair,cap2,dark=False,side=500):
    page(name,running,nums,dark,style='side')
    pic(key,0,0,side,H)
    x=side+40
    w=1040-x
    tag(running,x,41,width=w-135)
    tag(nums,1040,41,align=1,fs=13)
    rule(x,57,1040,57)
    title(heading,x,114,44,w)
    bottom=body(caption,x,156,w,18.4,limit=264)
    y=max(269,bottom+23)
    pic(pair,x,y,w,584-y)
    body(cap2,x,610,w,16.3,22,palette[1],'Sans',659)
    rule(x,676,1040,676)
    tag('Contents    /    02',x,703,palette[1],fs=12.6)
    link(2,x-3,680,180,33)
    tag(f'{folio:02}     /     24',1040,703,align=1,fs=13.2)
    link(folio+1,920,680,125,33)

def finish(total,out):
    assert len(page_log)==total
    assert total==8 or not any(key.startswith('%') for _,key,_,_ in placed)
    c.showPage()
    c.save()
    print(out.name,len(page_log),'pages,',out.stat().st_size,'bytes.')
    assert out.stat().st_size < 100*1024**2

def book():
    out=HOME/'Net-Wharf.pdf'
    init(out,'Net Wharf • The Art of Sages of the Abyss')
    page('Net Wharf',dark=BLACK,style='cover')
    pic('a00',454,0,626,720,fy=.48)
    rule(438,0,438,720,'#925534',.8)
    tag('T  O  R  R  I  D',46,66,fs=17,tracking=2.2)
    sym(103,171,22)
    title('Net\nWharf',42,319,112,393)
    rule(48,493,389,493)
    t('The art of',48,546,28,'I',PALE)
    t('Sages of the Abyss',48,587,34,'R',width=370)
    tag('Vey      /      Design studies',48,670,fs=13.2,width=382)
    link(2,0,0,W,H)

    page('Contents','The Last Storm','541 – 600')
    title('Sixteen travellers. One seat.',40,121,51)
    body('Vey’s railway counts households by the tap. At Tern House, sixteen people draw water from one pipe. Bess Corren, a blind upholsterer, used to cover railway seats. Today she needs the president to sit in one.',42,165,970,21,29,limit=238)
    anchors=[('a01','The harbour',3,5),('a24','Aether sight',6,6),('a03','The council',7,9),
             ('a19','Harbour rescue',10,11),('a13','Deep water',12,14),('b03','The petition',15,17),
             ('#hero','The vote recorder',18,21),('b05','The reply',22,24)]
    for i,(im,n,a,b) in enumerate(anchors):
        assert b==(anchors[i+1][2]-1 if i+1<len(anchors) else 24)
        x=40+253*(i%4)
        y=259+198*(i//4)
        pic(im,x,y,241,131,fy=.07 if im=='a19' else (.16 if im=='a03' else .5))
        t(n,x,y+159,18.2,'R',width=183)
        tag(f'{a:02}',x+239,y+158,align=1)
        link(a,x,y,241,180)
    small('Select a study above. Book numbers refer to The Last Storm. Pages 16–22 reveal how the passengers make their case.',40,650,990)

    fullside('Ten Rings','a01','Ten Rings   /   Shoreline','543 – 545','The old waterline',
        'Five floors of flats fit between the tide and the iron rings that once held ships. The baker ties an awning to one. Without a word on the wall, a visitor can tell how far the sea has fallen.',
        'a10','On the salt flats two orange coats set the scale. The cold trench at their feet belongs to a layer of ocean once four kilometres down.',side=528)

    page('Railway Weigh House','Vey   /   City plan','02, 43, 552')
    pic('a12',40,75,648,432)
    pic(1,704,75,336,210)
    pic(13,704,297,336,210)
    tag('Above the market     /     The freight balance',40,539)
    body('The scales once set the price of freight. They still move whenever a train goes by. People downstairs count the dips to learn how much grain is leaving the city.',40,577,632,20.5,28.5)
    tag('Vey    /    Production stills',704,539,width=334)
    body('Keep the stone walls and the long sightline down the canal. Lift the railway high enough to leave space for stalls.',704,573,334,17.4,23.5)

    page('The Aether','The Aether   /   Environment','541, 546, 600',dark=BLACK)
    pic('a34',40,76,337,574,fx=.58)
    pic('a02',703,76,337,574,fx=.63)
    tag('Two staircases',540,124,align=.5)
    title('The Aether',412,212,44,260)
    body('As the ocean dried, patches of the deepest water rose into the city. Where they touch Vey, another world presses close.',412,259,255,18,25,limit=422)
    rule(412,445,666,445)
    body('Look up the left stair. A shoal crosses the roof. On the right, a light burns under water. Someone has put the washing out.',412,482,255,18,25,limit=641)

    page('Aether sight','Aether sight   /   Three threads','547 – 550',dark=True)
    pic('a24',40,74,610,399)
    title('Bess at the door',40,531,43,592)
    body('Some people with little or no sight can learn to see into the Aether. Bess Corren spent two years learning to follow a single thread. It runs through a keyhole. She still needs her cane to find the step.',40,572,586,19.6,27)
    for i,(im,label,caption) in enumerate([
        ('a08','Life','The beat quickens with the fish. The hand has a slower pulse.'),
        ('a28','Magic','Wool stops the note. The strand goes slack and the extra heat stops.'),
        ('a09','Fate','A switchman has two routes until the first wheels cross the points.')]):
        y=74+197*i
        pic(im,674,y,172,178,fx=[.48,.59,.42][i])
        tag(label,865,y+22)
        body(caption,865,y+53,172,17.3,22,limit=y+177)

    fullside('The Sages’ uniform','a04','The Sages   /   Uniform','553 – 556','The white cape',
        'Vey enslaves thousands of blind and partially sighted people as Sages of the Abyss. A guard can spot that triangle of wool across a crowd. Idris Shaw still rolls up his sleeves like a railwayman.',
        'a25','Bess shortened the collar so she could turn her head to listen. Her folding cane goes into a pocket she sewed on the inside.',side=524)

    fullside('President Avel Rinn','a03','Government   /   Portrait','558 – 559','Avel Rinn',
        'Follow the president’s gold sash down to her hand. The weight was a tool of her father’s trade. He taught her to catch a dishonest tally. Now she decides whose tally the government will count.',
        'a27','At her father’s scale Rinn could weigh the ice lost to a delay. As president she built a second track for the hospital. She still knows what a delay costs.',dark=True,side=543)

    page('The council chamber','The Railway Weigh House   /   Interiors','553, 560 – 561')
    title('Who gets to ask the question?',40,117,45)
    pic('a05',40,147,580,385)
    pic('a29',638,147,402,187,fy=.52)
    pic('a36',638,345,402,187,fy=.55)
    detail('At the table','Twelve Sages advise the president. In the first view, the brass balance hangs above them like a second audience. A freight map separates the people who ask from those who answer.',40,562,556,17.3,663)
    detail('In the doorway','A step back brings a guard into view. Stand with the families below and the strongest lines belong to the bars.',638,562,401,17.3,663)

    page('Ruth Kitt and the Warden','Harbour rescue    /    Armour','572 – 574, 579')
    pic('a19',40,74,350,436)
    pic('a18',406,74,634,260,fy=.45)
    pic('a20',406,347,333,221)
    pic(32,752,347,288,221,'fit')
    tag('Ruth Kitt    /    Harbour crew',40,538)
    body('Ruth listens for voices beneath a floor. Each sunshade stops short of her ear. On a low deck she wears the short peak.',40,573,343,17.2,23)
    small('Retracting heel step',406,591,332)
    small('Warden    /    Bellkeeper No. 06',764,591,277)
    body('Check the knee rod against the calf as the step folds. Test the suit at a crouch, with both palms flat and the chin tucked in.',406,625,623,17.2,23)

    fullside('Walking crane','a22','Harbour rescue    /    Lift','576 – 577','Walking crane',
        'A sliver of deep water could buckle a diving suit. The crane walks the dry edge, plants both feet and uses a steam winch to put a cage against an upstairs window.',
        'a42','A passenger once had to wait six hours for his wheelchair. His drawing for a front panel that folds down into a ramp came with an invoice for the wait.',side=542)

    page('Choir shad','Government steam    /    Creature design','502, 566',dark=BLACK)
    pic('a13',40,75,673,450)
    pic('v158',727,75,313,208)
    pic('a13',727,297,313,228,fx=.261,fy=.795,zoom=2.65)
    tag('Choir shad    /    The living specimen',40,557)
    body('No eyes. When a boot hits the floor, the pits in the fish’s cheek pucker together. In the small pouch, grains move with the water pressure. The larger one keeps time with a buried tide.',40,596,651,18,25)
    tag('First design    /    Detail',727,557,width=311)
    body('The earlier shad gave us the two sacs. Look in the larger one now. Sometimes a window appears.',727,592,304,17.3,22.5)

    fullside('Vespers steam','a40','Steam works    /    Scale','567 – 568','One fish, one boiler',
        'The tank light is the smallest thing in the works. A living shad keeps the boiler in tune with a finite bed of hot, enchanted brine. The engine does a thousand times as much work per pound of coal. Every stroke cools the bed.',
        'a41','The insulated wagon carries the fish in water, with ice packed around the tank. Keep the hatch low enough for a keeper to reach it from the platform.',dark=BLACK,side=513)

    page('Animals of the harbour','Deep water    /    Field studies','569 – 571',dark=True)
    title('Three ways to cross a wall',40,116,46)
    for i,(im,label,desc,fx) in enumerate([
        ('a15','Parasol crab','Two rear legs hold a roof over the young. Between cold pools the family stops in the shadow of every post.',.52),
        ('a16','Stair eel','Pink cups fasten under the jaw. The baker knows when to take the bread upstairs by the height of the last marks.',.25),
        ('a17','Paired bell rays','One knocks against the stone. The other answers. A diver can test for water inside a wall by listening to the pair.',.5)]):
        x=40+i*338
        pic(im,x,150,324,300,fx=fx)
        tag(f'0{i+1}     /     '+label,x,488,width=322)
        body(desc,x,530,314,18.4,25.5)

    page('Railway tickets','The petition    /    Fares','583 – 584')
    title('Which ticket brings you home?',40,117,44)
    pic('a07',40,153,494,330)
    pic('b02',546,153,494,330)
    detail('Brass fare plates    /    Concept','One arrow stands proud of the metal. The other sinks into it. In a dark queue a passenger can find the way home with a thumb.',40,517,480,18.4)
    detail('The return case    /    Blender','The railway calls this journey a rehearsal. The empty recess gives the game away. Only the inland ticket has been issued.',546,517,483,18.4)

    page('The petition cord','The petition    /    Proof of residence','587 – 590',dark=BLACK)
    pic('a31',40,74,628,418)
    pic('b03',683,74,357,238)
    pic('a33',683,326,357,166,fy=.54)
    title('Five minutes to tie sixteen knots',40,552,39,630)
    body('One scrap from every passenger. Four groups of four. Bess leaves one end of the cord loose in the split seam, just long enough to catch the president’s ring.',40,593,618,18.8,25.6)
    tag('The red carriage seat',683,541)
    body('Carry the same red from the empty seat to Bess’s workbench. The viewer knows where to look when Rinn sits.',683,579,351,17.6,23.5)

    page('Dew fountain and air bell','Public equipment    /    Vey','207, 578')
    title('Old Chimes Dew Fountain',40,111,35.5,503)
    title('Net Wharf Air Bell',558,111,35.5,483)
    tag('Hydrostatic dew collector',40,144,width=486)
    tag('Pneumatic flood alarm with a latched flag',558,144,width=481)
    pic(57,40,168,208,314,fx=.498)
    pic('o207',256,168,275,314,fx=.494)
    pic('b01',558,168,482,314)
    detail('The street    /    Old Chimes','A roof catches dew and fills a tank above the tap. As the tank empties the pressure falls. Put the tap low enough for a seated passenger to reach it. Put the dial high enough for the last person in the queue to see it.',40,517,488,18.2)
    detail('The station    /    Blender','At the bottom of the stair a flood traps air in a pipe. Upstairs the pressure trips a bell. Give the alarm the same green enamel and the same brass. Now lift a red flag above the case and leave it up for the next train.',558,517,480,18.2)

    page('Council vote recorder','The recorder    /    Design','563',dark=BLACK)
    title('Council vote recorder',40,119,49)
    tag('Hand-cranked ballot punch with hydraulic selectors',1040,116,align=1,fs=13.7,width=491)
    pic('a37',40,159,493,331,'fit')
    pic('#hero',547,159,493,331,'fit')
    detail('01    /    Closed case','The clerk feeds a roll of paper through the back. Twelve Sages vote on the keys in the middle. The two keys at either end belong to the clerk.',40,528,480,18.4)
    detail('02    /    Under the cover','With the roll removed, follow each copper line to its punch. In the model we painted the far right key red. It cuts a V in the paper when someone votes for an absent Sage.',547,528,483,18.4)

    page('Oil line and crank','The recorder    /    Motion','563',dark=BLACK)
    title('One key and half a turn',40,115,46)
    pic('#line',40,142,590,397)
    pic('#crank',644,142,396,264)
    tag('02    /    Crank and slotted yoke',645,442,width=390)
    body('The pale handle turns a pin set 10.5 mm off centre. The pin slides across a slot. Its frame can only move up and down. Half a turn lowers the bar 21 mm. The next half raises it.',645,477,388,18.4,25.4)
    tag('01    /    Hydraulic selector',40,571)
    body('Press the key 16 mm. Oil in an 18 mm bore pushes a piston in a 12 mm bore through 36 mm. That slides the brass block over the punch. The clerk’s arm supplies the force for the cut.',40,603,586,17.6,23.5)
    rule(645,611,1039,611)
    t('16 × (18 ÷ 12)²  =  36 mm',645,650,26,'R',GOLD,width=394)

    page('Two punches','The recorder    /    Lowest point','563, 589',dark=True)
    title('Did she press the key?',40,115,46)
    pic('#yes',40,147,495,330)
    pic('#no',545,147,495,330)
    detail('Seat 04    /    Yes','The bar catches the 26 mm block above the punch. Look at the spring wound tight round the steel rod. The tip has cut a hole in the slip. This is Bess Corren’s seat.',40,517,483,18.6)
    detail('Seat 05    /    No','The block stays to the left. At the bottom of the stroke the bar still clears the punch by 5 mm. The spring hangs open. The paper below it stays whole.',545,517,481,18.6)

    page('Both sides of the ballot','The recorder    /    Rail order 41','589, 597')
    title('Who voted for Bess?',40,119,47)
    tag('Front',40,163)
    tag('Reverse',546,163)
    record(589,40,182,494)
    record(597,546,182,494)
    detail('Read the fourth column','Seven votes to send the evacuation train inland. Five against. The duty book places the fourth voter in the infirmary that day. Feel the nick in the right edge.',40,541,483,18)
    detail('Read both names','The notch is now on the left. A secretary can vote for a sick adviser with her permission. The secretary has signed in both places.',546,541,483,18)

    page('Tapping spoon','Pipe signalling spoon with spring hammer','557, 596 – 599',dark=BLACK)
    pic('a26',40,76,581,388)
    pic('b04',637,76,403,272)
    pic('b05',637,357,403,296)
    title('The tapping spoon',40,521,45,571)
    body('Four pins on Idris’s wheel lift and drop a tiny hammer. Four blows on the pipe ask if the line is clear. Two knocks from the room above mean yes. After the guard takes his spoon away, two knocks come up a pipe that leads down to the sea.',40,561,571,18.8,25.4)

    page('Drawing from Dishonored','Credits    /    Reference and production')
    title('Drawing from Dishonored',40,116,46)
    body('The principal visual reference for Net Wharf was the creator’s Dishonored Visual Archive. Look for these works in its catalogue. Every illustration here comes from Torrid’s development.',40,158,975,19.2,26)
    rule(40,217,1040,217)
    tag('The figure and the room',40,252)
    body('Cédric Peyravernay’s Vera Moray and the Affix of Her Skin helped shape the angles of Bess’s face. In Sergey Kolesov’s The Regent and His Bodyguard a dark figure follows close behind the light on a face. Stand in the doorway of Vey’s council room and see who is watching Bess.',40,287,474,17.7,24.3,limit=425)
    tag('The second city',40,462)
    body('A small light gives Piotr Jabłoński’s Impression of the Void III its scale. In Vey a lamp and a line of washing give the second city a household. A lit window turns up again inside the fish.',40,497,472,17.7,24.3)
    tag('The machine',550,252)
    body('Study the hinges in Arkane Studios’ timepiece and crossbow designs. Follow the copper across a joint in Adrien Thierry’s Clockwork Mansion fittings. His Karnaca cash register suggested the slope of the vote recorder.',550,287,487,17.7,24.3,limit=425)
    tag('Torrid    /    Production',550,462)
    body('New concept images were generated with Google Nano Banana 3 via fal. The Warden, fountain and early shad are earlier project work. The prop studies and vote recorder were modelled and rendered in Blender. The mechanism illustrates ideal motion. It has yet to be built.',550,497,487,17.7,24.3)

    page('The other staircase',dark=BLACK,style='end')
    pic('a02',0,0,593,720,fy=.37)
    tag('The other staircase',636,63,width=400)
    rule(636,83,1038,83)
    body('A brass handle rose through the water into Bess’s hand. A thread of fate forked at her fingers.',636,165,384,23,34,limit=300)
    body('“Bess? I’ve kept your place.”',636,329,389,24,34,GOLD,'I')
    body('It was her old foreman. She’d been to his funeral last spring.',636,400,387,22.5,32)
    body('Bess felt in her pocket for her thimble.',636,522,385,22.5,32)
    t('“How much are you paying?”',636,626,25,'I',GOLD,width=400)
    rule(636,676,1039,676)
    tag('Contents    /    02',636,703,PALE,fs=12.8)
    link(2,630,680,180,33)
    tag('24     /     24',1040,703,align=1,fs=13.2)
    finish(24,out)


def compare(archive):
    """Read selected local works only. Nothing here is copied into the print edition."""
    global studies
    archive=archive.resolve()
    studies={}
    with (archive/'Catalog.csv').open(encoding='utf-8-sig',newline='') as csvfile:
        for r in csv.DictReader(csvfile):
            if r['type']!='Image' or r['collection']!='Dishonored':
                continue
            path=(archive/r['local']).resolve()
            if path.is_relative_to(archive) and path.is_file():
                studies[r['title']]=(path,r['creator'])
    LOCAL.mkdir(parents=True,exist_ok=True)
    out=LOCAL/'Net-Wharf-Reference-Study.pdf'
    init(out,'Net Wharf • Eight studies from the Dishonored Visual Archive • Private')
    def start(n,subject,dark=BLACK):
        page(n,subject,dark=dark,private=True)
    def ref(name,x,y,w,h):
        if name not in studies:raise FileNotFoundError(f'Missing local study — {name}')
        pic('%'+name,x,y,w,h,'fit')
    def label(s,x,y,w):
        t(s,x,y,14.7,'Sans',palette[1],width=w)
    def note(s,x,y,w,fs=18,ld=24):
        body(s,x,y,w,fs,ld,limit=657)

    start('The lit room','Scale    /    Two oceans')
    ref('Impression of the Void III',40,79,618,329)
    pic('a02',681,79,359,481)
    label('Piotr Jabłoński   /   Impression of the Void III   /   Death of the Outsider',40,438,618)
    title('The size of a room',40,507,42,618)
    note('Cover the lamp at the lower edge of the slab. How big is the stone now? On the wharf the light has a kitchen behind it. A reader can measure the height of the black water in floors, then wonder who is at home.',40,553,605,18.7,25)
    tag('Torrid    /    Pages 541 and 600',681,594,width=358)
    note('Follow the washing line to the door. Keep the lit patch smaller than the cape.',681,624,359,16,21)

    start('A seamstress at work','Portrait    /    Working hands',dark=False)
    ref('Vera Moray and the Affix of Her Skin',40,79,234,325)
    ref('Dead Eels gang member',285,79,235,325)
    pic('a00',545,79,258,325)
    pic('a25',817,79,223,325,fx=.22)
    label('Vera Moray and the Affix of Her Skin   /   Dead Eels gang member',40,432,480)
    label('Bess Corren   /   White cape, seen from the street',545,432,494)
    tag('Cédric Peyravernay    /    Arkane Studios',40,493,width=480,fs=13.6)
    tag('Torrid    /    Pages 554 and 555',545,493)
    note('Look from Vera’s white collar to the triangle made by her wrists. In the gang member’s three views, the hair, long jaw and buckle survive changes of scale. Which part of each figure could you recognise in shadow?',40,535,467,17.9)
    note('Turn the triangle into the cape of a captive adviser. Bess cut hers down at the neck. At arm’s length let her hands tell us what she does. Draw the line between them so fine that the reader has to move closer.',545,535,481,17.9)

    start('At the council door','Government    /    Point of view')
    ref('The Regent and his bodyguard',40,77,346,207)
    ref('Regent war room',40,296,346,207)
    pic('a29',404,77,636,426)
    label('Sergey Kolesov  /  The Regent and his bodyguard',40,531,345)
    label('Arkane Studios  /  Regent war room',40,553,345)
    tag('Torrid    /    Page 560',405,533)
    note('Where is the guard?',40,611,346,28,32)
    note('First put a dark helmet against a strip of light. Then let the tabletop lead straight to the people with power. Here the guard fills a third of the doorway. His keys are close enough to hear before Bess asks the president a question.',405,567,624,17.5,23.6)

    start('A working street','Public works    /    Human scale',dark=False)
    ref('Karnaca windmill · street installation',40,76,264,463)
    pic('a22',320,76,346,463)
    pic('a42',684,76,356,234)
    pic('a12',684,325,356,214)
    label('Adrien Thierry  /  Karnaca windmill · street installation',40,568,462)
    label('Torrid  /  Walking crane, rescue basket and Railway Weigh House',547,568,491)
    note('Below the windmill are two views of a little landing. They tell us who services the tower. Place the yellow basket at the height of a window and the operator on the dry side of the street. With the gate down the landing has to be wide enough for a wheelchair.',40,605,998,17.6,23)

    start('Clearance for the hand','Equipment    /    Changing shape')
    ref('Timepiece design studies',40,78,458,242)
    ref('Emily’s crossbow · concept',40,332,458,236)
    pic('a20',513,78,527,242,'fit')
    pic('a21',513,332,527,236,'fit')
    label('Arkane Studios  /  Timepiece design studies, Emily’s crossbow',40,595,460)
    label('Torrid  /  Folding heel step and rescue line pistol  /  Pages 574 and 575',513,595,526)
    note('Trace the pivot across all three studies. Now look for the same clear grip in each silhouette below.',40,628,454,16.5,21)
    note('Follow the knee rod down to the red tread. On the line thrower, leave a hand’s width between the spinning reel and the grip.',513,628,523,16.5,21)

    start('Service fittings','Workshop    /    Pipes and access')
    ref('Clockwork Mansion · service fittings',40,77,479,273)
    ref('Clockwork Mansion · copper lines',40,362,209,300)
    pic('#keys',535,77,505,273)
    pic('#line',681,401,359,239)
    label('Clockwork Mansion · service fittings',266,386,395)
    label('Clockwork Mansion · copper lines',266,406,395)
    tag('Adrien Thierry    /    Arkane Studios',266,444,fs=13.5,width=395)
    note('The elbow turns. The wall plate stays flat. The figure beside a long run of copper sets its diameter. In the vote recorder give each branch a metal collar, enough exposed pipe to follow the bend and a place to get a spanner in.',266,482,390,17.2,23.3)
    label('Torrid   /   Vote recorder, bank of punches and one oil line',535,379,505)
    tag('Seat 04    /    Page 563',681,661,fs=12.4)

    start('The slope of the keys','Workshop    /    Form and function',dark=False)
    ref('Karnaca cash register',40,81,536,239)
    pic('a37',597,81,443,295,'fit')
    pic('#hero',40,334,499,331,'fit')
    label('Adrien Thierry   /   Karnaca cash register',556,405,484)
    label('Torrid   /   Vote recorder, painted study and Blender model',556,428,484)
    title('A familiar machine',556,492,39,484)
    note('Keep the slope and the weight of a shop till. Take the price display away. For the council, give every key a separate line to the paper. Place the handle on the clerk’s side. A voter can choose a key but must wait for the clerk to make the choice permanent.',556,532,469,17.7,23.4)

    start('Read the fourth clause','Official notices    /    Reading distance')
    ref('City of Karnaca — Food Ticket Program',40,79,227,325)
    ref('Karnaca Bloodfly Control Edict',280,79,227,325)
    record(585,525,74,340)
    record(594,694,304,346)
    label('City of Karnaca — Food Ticket Program',40,433,460)
    label('Karnaca Bloodfly Control Edict',40,453,460)
    tag('Arkane Studios    /    Dishonored 2',40,492,width=459)
    note('A passer-by sees the red verdict before the black clauses. Both orders share a city name and a shape. The centre changes with the subject. An insect can be read from across a room.',40,535,452,17.8,24)
    tag('Vey    /    Pages 585 and 594',525,563)
    note('Read the stamps from here. Then move close enough to find out what a free ticket costs in water. The exemption in the second order lasts for a single train.',525,596,512,17,22.5)
    assert len({key for _,key,_,_ in placed if key.startswith('%')})==13
    finish(8,out)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--references',type=Path,metavar='ARCHIVE',
                        help='Build the private study only, using the local directory containing Catalog.csv')
    options=parser.parse_args()
    if options.references:
        compare(options.references)
    else:
        book()
