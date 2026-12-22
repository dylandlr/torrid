"""Build with Python, reportlab and pypdf. Windows Georgia and Consolas optional."""
from pathlib import Path
from math import *
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from pypdf import PdfReader
import os
os.chdir(Path(__file__).parent)
for face,file,fallback in [('B','georgiab','Times-Bold'),('R','georgia','Times-Roman'),('M','consola','Courier')]:
    path=Path('C:/Windows/Fonts/'+file+'.ttf')
    if path.exists():fm.registerFont(TTFont(face,str(path)))
    else:fm.registerFont(fm.Font(face,fallback,'WinAnsiEncoding'))
ink='#162E31'; red='#963E22'; gold='#EDB765'; paper='#FCF6E7'; sea='#196662'; pale='#E7E8D9'
out='Brass-and-Bone.pdf'
c=Canvas(out,pagesize=(504,720),invariant=1)
c.setTitle('Brass & Bone | A Torrid workshop book')
c.setAuthor('Torrid workshop')
def box(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,y,w,h,stroke=0,fill=1)
def line(x,y,u,v,col=ink,w=1):
    c.setLineWidth(w);c.setStrokeColor(HexColor(col));c.line(x,y,u,v)
def ring(x,y,r,col=ink,w=1,fill=None):
    c.setStrokeColor(HexColor(col));c.setLineWidth(w)
    if fill:c.setFillColor(HexColor(fill))
    c.circle(x,y,r,stroke=1,fill=int(bool(fill)))
def t(x,y,s,size=11,f='R',col=ink,width=412):
    while fm.stringWidth(s,f,size)>width:size-=.25
    assert size>=7,(s,size)
    c.setFont(f,size);c.setFillColor(HexColor(col));c.drawString(x,y,s)
def para(y,s,size=13,leading=19,x=46,width=412,col=ink):
    for row in simpleSplit(s,'R',size,width):
        t(x,y,row,size,'R',col,width);y-=leading
    return y
def start(name,part,mark=False):
    n=c.getPageNumber()
    if mark:
        c.bookmarkPage(str(n));c.addOutlineEntry(name,str(n))
    box(0,0,504,720,paper);box(0 if n%2==0 else 495,594,9,80,red)
    t(46,675,part.upper(),10,'M',red);line(46,661,458,661,sea)
    t(46,615,name,28,'B')
    line(46,48,458,48,sea);t(46,29,'TORRID    /    BRASS & BONE                              VEY     %03d'%n,10,'M')
    if 5<=n<=196 and (n-5)%8==0:
        target=202 if n<69 else 208 if n<101 else 210 if n<133 else 212 if n<165 else 216
        t(247,29,"VIEWS  >  %03d"%target,10,"M",red)
        c.linkRect('',str(target),(234,14,340,48),relative=0,thickness=0)
def end():c.showPage()
def essay(title,part,body,make,test,mark=False):
    start(title,part,mark)
    y=para(566,body,15,21)
    y-=17;t(46,y,'AT THE BENCH',11,'M',red)
    y=para(y-27,make,13.5,19)
    assert y>188,(title,y)
    n=c.getPageNumber()
    if 5<=n<=196 and (n-5)%8==0 and y>=307:
        k=[11,12,10,15,0,1,3,0,4,5,2,4,6,7,8,6,7,8,3,13,10,9,10,9][(n-5)//8]
        dest=[203,230,205,207,209,231,211,213,215,217,219,221,223,225,227,229][k]
        h=min(124,y-204);w=h/.62
        for x,code,label in [(46,"B","BLENDER"),(257,"U","UNITY")]:
            box(x,190,201,h,ink)
            c.drawImage("Bench/%s%02d.jpg"%(code,k),x+(201-w)/2,190,w,h)
            box(x,190,88,14,ink);t(x+5,194,label+"  >  "+str(dest),8,"M",gold)
            c.linkRect('',str(dest),(x,190,x+201,190+h),relative=0,thickness=0)
    box(40,69,424,111,pale);box(40,69,4,111,sea)
    t(56,157,'INSPECTION',10,'M',sea)
    assert para(134,test,12,16,56,387)>59,title
    end()
def wheel(x,y,r,z,phase=0,col=sea):
    ring(x,y,r,col,1)
    for j in range(z):
        a=tau*j/z+phase
        line(x+.91*r*cos(a),y+.91*r*sin(a),x+1.06*r*cos(a),y+1.06*r*sin(a),col,2.6*r/z)
    ring(x,y,r*.72,col,2);ring(x,y,r*.16,col,2)
    for j in range(6):
        a=tau*j/6+phase;line(x+.16*r*cos(a),y+.16*r*sin(a),x+.72*r*cos(a),y+.72*r*sin(a),col,r*.065)
box(0,0,504,720,ink)
c.drawImage('Bench/H03.jpg',0,129,504,284)
line(0,413,504,413,gold,1)
line(0,129,504,129,gold,1)
t(41,101,'ILLUSTRATED EDITION    /    THE TIDE MILL    /    CONCEPT ART',10,'M',gold)
t(40,662,'TORRID      /      THE LAST RAIN                         VOL. 01',11,'M',gold)
t(37,574,'Brass & Bone',64,'B',paper,435)
t(41,523,'Steampunk design for moving bodies',22,'R',paper,430)
t(42,491,'A Blender and Unity workshop in Vey',16,'R',gold)
t(41,58,'GEARS    STEAM    AUTOMATA    ROBOTICS    ARMOR',13,'M',paper)
end()
chap=[]
for row in Path('studies.txt').read_text(encoding='utf-8-sig').splitlines():
    if row.startswith('#'):
        title,obj,*nums=row[1:].split('|');chap.append((title,obj,list(map(float,nums)),[]))
    elif row.strip():chap[-1][-1].append(row.split('|'))
assert len(chap)==20 and all(len(q[3])==4 for q in chap)
families=['Industrial ornament','Gears and transmission','Steam and water','Mechanical memory','Robotics','Articulated armor']
armor=['Shoulder','Elbow and wrist','Torso and leg','Motion review']
start('Contents','Workshop directory',True)
for i,title in enumerate([q[0] for q in chap]+armor):
    y=581-17*i-19*(i//4)
    if i%4==0:t(46,y,families[i//4].upper(),10,'M',red)
    t(63,y-16,title,11);t(425,y-16,'%03d'%(5+8*i),11,'M',sea)
    c.linkRect('',str(5+8*i),(46,y-20,458,y-4),relative=0,thickness=0)
t(46,66,'197   SHOULDER     199   SOURCES     201   RENDER ATLAS  >',11,'M',red)
c.linkRect('', '201',(266,53,460,83),relative=0,thickness=0);end()
essay('The arm under the brass','Foreword','A mechanic reaches overhead to release a lift. Her shoulder rises, the coat bunches, and the beautiful brass rim we spent all morning engraving passes through her ear. Start again at the ear. How much space does it need? Which piece of the invention can give way? The answer might become the most recognizable part of the costume.','Work through one object at a time. The first four pages of each machine study develop the design. The next four are drawing boards with dimensions, samples and experiments. Jump to page 165 for the armor workshop, page 197 for a moving shoulder or page 201 for the Blender and Unity atlas.','Read every machine as a digital study. The sketches omit real loads, guarding, tolerances and pressure equipment requirements. They are unsuitable for hardware construction.',True)
essay('Set up the bench','Drawing conventions','Use millimeters for the drawings, seconds for time and degrees for the tables unless labeled otherwise. Trigonometric functions in scripts take radians. Small mechanical details are easier to inspect in a separate file. A model can look right at a hundred times its intended size until it meets a character.','In a metric scene with one Blender unit per meter, type 100 mm in a dimension field. Apply object scale before setting bevel widths. Name a fixed frame, moving parts and guide geometry separately. Use local Z for planar hinges. Keep a calibration cube through one trial export.','Confirm the cube measures 10 cm in Unreal. For a project file with different units, derive the conversion from the cube before transferring any offsets. Figures are schematics. Tables use rounded values.')
def tab(headers,rows):
    box(46,343,412,23,ink)
    for i,row in enumerate([headers]+rows):
        if i and i%2:box(46,343-21*i,412,21,pale)
        for j,v in enumerate(row):
            s=str(v) if isinstance(v,str) else ('%.3f'%v).rstrip('0').rstrip('.')
            t(53+j*412/len(row),351-21*i,s,10,'M',paper if i==0 else ink,412/len(row)-11)
def plot(xs,ys,k):
    lo=min(ys);d=max(ys)-lo or 1
    pts=[(79+340*(x-xs[0])/(xs[-1]-xs[0]),420+102*(y-lo)/d) for x,y in zip(xs,ys)]
    for a,b in zip(pts,pts[1:]):line(*a,*b,sea,2)
    ring(*pts[k],4,red,1,red)
    for j in [0,len(xs)-1]:t(pts[j][0]-8,402,'%g'%xs[j],9,'M')
    t(49,520,'%.1f'%max(ys),8,'M');t(49,419,'%.1f'%lo,8,'M')
def joint(x,y):ring(x,y,4,ink,1,paper)
def lab(g,k,p,name):
    a,b,d,e=p
    if g==0:
        w,h,r,m=p
        if k==0:
            label='Front elevation / width vs opening';head=['Border','Clear width','Clear height','Open area %']
            rows=[[q,w-2*q,h-2*q,100*(w-2*q)*(h-2*q)/(w*h)] for q in [m*.5,m,m*1.5,m*2]]
            note='Inset all four sides of a rectangular detail blank. The opening loses twice the border in each direction. Multiply its clear spans and divide by the original area to estimate how much contrast the inner field can carry.'
        elif k==1:
            label='Fastener strip / equal centers';head=['Count','First X','Spacing','Last X']
            rows=[[q,m,(w-2*m)/(q-1),w-m] for q in [3,4,5,6]]
            note='Keep both end marks fixed. Divide the distance between them by one fewer than the head count. Use Constant Offset with Relative Offset disabled. Changing the head diameter should leave the hole centers alone.'
        elif k==2:
            label='Edge sample / quarter round';head=['Segments','Radius','Step deg','Sag mm']
            rows=[[q,r,90/q,r*(1-cos(pi/(4*q)))] for q in [1,2,4,8]]
            note='The sag is the maximum gap between a circular edge and one flat chord. Multiply radius by one minus the cosine of half a segment angle. Smooth normals help the highlight but leave the outer contour polygonal.'
        else:
            label='Screen test / pixels across width';head=['Range m','Blank px','Radius px','Border px']
            rows=[[q,960*w/(1000*q),960*r/(1000*q),960*m/(1000*q)] for q in [.5,1,2,4]]
            note='Use a 1920 pixel wide camera with a 90 degree horizontal field. A centered front facing detail projects to 960 times its width divided by distance in matching units. Oblique faces and occlusion can reduce coverage.'
        for i,row in enumerate(rows):
            x=53+102*i;s=92/w
            if k==2:
                for j in range(int(row[0])):
                    u,v=[pi*l/(2*row[0]) for l in (j,j+1)]
                    line(x+10+70*cos(u),438+70*sin(u),x+10+70*cos(v),438+70*sin(v),sea,2)
            else:
                if k==3:s*=.5/row[0]
                box(x,465,w*s,h*s,sea)
                z=(row[0] if k==0 else m)*s
                box(x+z,465+z,w*s-2*z,h*s-2*z,paper)
                if k==1:
                    for j in range(row[0]):ring(x+z+j*row[2]*s,465+h*s/2,3,red,1,red)
            t(x,414,'ROW 0'+str(i+1),9,'M',red)
        sub=f'{w:g} x {h:g} mm blank   /   radius {r:g}   /   border {m:g}'
    elif g==1:
        sub=f'{a:g} driving {b:g} teeth   /   module {d:g} mm   /   input {e:g} rpm'
        label=['Mesh / reference geometry','Indexing / paired turns','Speed / ideal torque','Profile / involute samples'][k]
        if k==0:
            head=['Circle','Driver dia','Driven dia','Sum radii']
            rows=[[n,x,y,(x+y)/2] for n,x,y in [('Base',a*d*cos(radians(20)),b*d*cos(radians(20))),('Pitch',a*d,b*d),('Tip',(a+2)*d,(b+2)*d),('Root',(a-2.5)*d,(b-2.5)*d)]]
            note='Use the pitch row for shaft spacing. Diameter equals module times teeth. These illustrative unshifted 20 degree full depth gears add one module radially and deduct 1.25 at the root. Check that the tip circles overlap.'
        if k==1:
            head=['Pitches','Input deg','Output deg','Arc mm']
            rows=[[n,360*n/a,-360*n/b,n*pi*d] for n in [1,2,5,a]]
            note='Index the blank by whole teeth. Equal arc length passes through the pitch point on each side. These are changes from the assembled position. Start one tooth opposite a gap before adding the angle changes.'
        if k==2:
            head=['In rpm','Out rpm','In N m','Out N m*']
            rows=[[e*q,-e*q*a/b,q,q*b/a] for q in [.25,.5,1,2]]
            note='Each trial independently sets input speed and torque. Starred values are ideal output torque magnitudes. Compare torque times angular speed in magnitude on both shafts. Losses reduce real output power.'
        if k==3:
            head=['t radians','X mm','Y mm','Radius']
            base=a*d/2*cos(pi/9)
            rows=[[u,base*(cos(u)+u*sin(u)),base*(sin(u)-u*cos(u)),base*hypot(1,u)] for u in [0,tan(pi/9)/2,tan(pi/9),sqrt((((a+2)*d/2)/base)**2-1)]]
            note='Plot the raw driver flank before rotation into the tooth sector. Row three is on the pitch circle and row four is on the tip. Subdivide the parameter interval for a smoother flank. The construction starts at the base.'
        if k==3:
            q=rows[-1][0];plot([q*i/80 for i in range(81)],[base*hypot(1,q*i/80) for i in range(81)],49)
            label+='   (t vs radius)'
        else:
            r=62*a/b
            for i in range(2):
                x=65+r+i*208;u=[0,pi/a,pi/3][k]*i
                wheel(x,473,r,int(a),u,red);wheel(x+r+62,473,62,int(b),pi/b-u*a/b)
                for X,R,U in [(x,r,u),(x+r+62,62,pi-u*a/b)]:
                    line(X,473,X+R*cos(U),473+R*sin(U),ink,2)
    elif g==2:
        sub=f'Crank {a:g}   /   rod {b:g}   /   bore {d:g} mm   /   {e:g} rpm'
        label=['Slider / mm from shaft','Obliquity / rod degrees above slider axis','Head end / swept liters from outer limit','Timing / slider velocity in mm per second'][k]
        def state(deg):
            u=radians(deg);z=sqrt(b*b-(a*sin(u))**2);x=a*cos(u)+z
            return [x,degrees(asin(a*sin(u)/b)),(a+b-x)*pi*d*d/4e6,(-a*sin(u)-a*a*sin(u)*cos(u)/z)*tau*e/60][k]
        head=['Crank deg','Seconds','Value','Mirror 360-a']
        rows=[[u,u/(6*e),state(u),state(360-u)] for u in [0,45,90,180]]
        note=['Add the crank projection r cos(a) to the horizontal leg of the rod triangle, sqrt(L squared minus (r sin a) squared). Set the slider origin at this X coordinate. The quarter turn falls short of the midpoint L.',
        'Viewed from slider toward pin, positive angles here point above the line back to the shaft. Take asin of pin height divided by rod length. A rod aimed from pin to slider along local X uses the negative of this tilt.',
        'Multiply inward travel by circular bore area. Divide cubic millimeters by one million for liters. This is the changing part of the space on the outer side. Clearance volume and any rod displacement are excluded.',
        'Differentiate slider position by angle in radians and multiply by 2 pi times rpm divided by 60. Check the sign against the X motion. The fastest travel does not generally occur exactly a quarter turn from the end.'][k]
        plot(list(range(361)),[state(i) for i in range(361)],45*(k+1))
    elif g==3:
        sub=f'Base {a:g} mm   /   lift {b:g} mm   /   rise {d:g} deg   /   high dwell {e:g} deg'
        ret=360-d-e-30
        def lift(u):
            if u<d:return b*(1-cos(pi*u/d))/2
            if u<d+e:return b
            if u<330:return b*(1+cos(pi*(u-d-e)/ret))/2
            return 0
        label=['Rise / displacement in mm','Dwell / seconds at four speeds','Return / radius in mm','Blank / rotating frame coordinates'][k]
        if k in (0,2):
            head=['Angle deg','Lift mm','Radius mm','Travel %']
            rows=[[u,lift(u),a+lift(u),100*lift(u)/b] for u in ([0,d/3,d/2,d] if k==0 else [d+e,d+e+ret/3,d+e+ret/2,330])]
            note=['Use half a cosine wave. For fraction f through rise, lift is half the full travel times (1 - cos(pi f)). The endpoint speed is zero. Acceleration changes abruptly where the rise meets a hold.','Reserve the final 30 degrees for low dwell. Divide angle since high dwell by the remaining return arc. Use half travel times (1 + cos(pi f)). Compare the steepness of the two ramps at the same shaft speed.'][k//2]
        if k==1:
            head=['RPM','Rise s','High s','Return s']
            rows=[[q,d/(6*q),e/(6*q),ret/(6*q)] for q in [10,30,60,120]]
            note='One revolution takes 60 divided by rpm seconds. Multiply by the fraction of a turn for each event. Add the unlisted low dwell of 30 degrees to recover the whole period. Select a speed that leaves time for the dependent action.'
        if k<3:plot(list(range(361)),[lift(i)+(a if k==2 else 0) for i in range(361)],int([d/2,d+e/2,330-ret/2][k]))
        else:
            head=['Angle deg','Radius','Local X','Local Y']
            def xy(u):return [(a+lift(u))*cos(radians(u)),-(a+lift(u))*sin(radians(u))]
            rows=[[q,a+lift(q),*xy(q)] for q in [0,90,180,270]]
            note='Sample the profile clockwise for a counterclockwise shaft and a guide on positive X. Multiply radius by cosine and negative sine of the shaft angle. The inner reference circle marks the minimum radius.'
            s=68/(a+b);ring(252,470,a*s,red)
            for i in range(360):
                x,y=xy(i);u,v=xy(i+1);line(252+x*s,470+y*s,252+u*s,470+v*s,sea,2)
            joint(252,470)
    else:
        sub=f'Links {a:g} and {b:g} mm   /   start angles {d:g} and {e:g} degrees'
        label=['Pose / shoulder sweep','Fold / elbow sweep','Tool / fixed world heading','Reach / approach to extension'][k]
        head=['Base deg','Elbow deg','Tip X','Tip Y','Wrist deg' if k==2 else 'Reach']
        rows=[];s=66/(a+b)
        for j in range(4):
            u=d+[15*j,0,10*j,0][k];v=[e,e-25*j,e-15*j,60/2**j][k]
            x=a*cos(radians(u));y=a*sin(radians(u));X=x+b*cos(radians(u+v));Y=y+b*sin(radians(u+v))
            rows.append([u,v,X,Y,-u-v if k==2 else hypot(X,Y)])
            cx=73+98*j;cy=471
            line(cx,cy,cx+x*s,cy+y*s,sea,4);line(cx+x*s,cy+y*s,cx+X*s,cy+Y*s,red,4)
            if k==2:line(cx+X*s,cy+Y*s,cx+X*s+15,cy+Y*s,ink,3)
            joint(cx,cy);joint(cx+x*s,cy+y*s);joint(cx+X*s,cy+Y*s)
            t(cx-15,399,'0'+str(j+1),9,'M')
        note=['Hold elbow angle fixed. Tip X equals A cos(u) + B cos(u+v). Use sine for Y. Rotating the entire shape changes both coordinates while preserving distance from its base. Verify this in the last column.',
        'Lock the base and reduce the elbow by 25 degrees per trial. Draw a circle of radius B about the elbow through the four tips. Distances from the base change while distances from the elbow remain constant.',
        'The wrist column gives local compensation for zero world heading. If the tool has length, add that length to tip X for its working point. The table ends at the wrist pivot.',
        'Halve elbow angle at each step and compare the gain in reach with the previous step. The last few degrees buy very little distance. Try tracing the same points from the other elbow branch.'][k]
    t(46,578,sub,10,'M',red);t(46,552,label,11,'B',sea);tab(head,rows)
    return para(232,note,12,16)
questions="""Fit a tin 72 mm high through each opening. Which borders leave room above its rim?|Lay out the removable strip. Which pattern keeps a head off the centerline of the spout?|Choose the cheapest quarter round with less than 0.2 mm sag for a close view of the lip.|Find the last distance where a scratch one quarter of the border width covers two pixels.
Reserve 24 mm of clear height for a dial legend. Which trim can frame it?|Leave the center of a clasp free for its spindle. Mark the nearest screw on each side.|Compare four and eight segments on a polished hood under a moving rectangular light.|At two meters estimate the width of a 1 mm needle. Try doubling the paint stripe.
Preserve a 120 mm ventilation slot through a shutter panel. Draw the largest viable border.|Center a handle between the middle pair of a six head strip. How much room remains?|Compare the folded silhouette against a one millimeter chord error limit.|At four meters decide whether a two millimeter chip needs its own silhouette.
Test a 40 mm light slit in the cage band. Mark where the thickest trim blocks the beam.|Place the seam of the lamp band between two heads. Recalculate spacing for a closed loop.|Find the first sampled arc with sag below a tenth of a millimeter for the lamp rim.|Estimate the projected width of a rib half as wide as the border from across a four meter lane.
Place the dial spindle on the right. How much room remains outside the tip in a 140 mm wide centered case?|Turn the input through five teeth. Mark the pointer on a paper scale before playing the rig.|At nominal speed time the pointer through a 90 degree sector and compare to a stopwatch.|Reflect the last two samples into the opposing flank after correcting pitch thickness. Check the tip gap.
Add two 6 mm walls outside the tip circles. Sketch the smallest rectangular outline around both wheels and walls.|Mark a chalk line on the driven drum. Count the input turns to bring it back to twelve o'clock.|Use a 50 mm drum radius. Divide ideal output torque by radius in meters for a tangential force illustration.|Model two driver tips from the table. Zoom in to check the transition below the base against a filleted root.
Stack a second pinion at the output center. Compare its radius with the free area inside the first wheel.|Advance the first wheel one tooth per tick. Count ticks until the first output makes one turn.|Carry the nominal output through the remaining three reductions on page 53. Verify turns per hour.|Check the small driver under magnification. Compare the first sample radius to the root radius on page 57.
Draw the rack tangent at the pitch radius. How far above the tooth tips should its back plate sit to leave a solid spine?|Transfer the arc column to linear gate marks. Distinguish input revolutions from output revolutions.|Convert the output at full nominal input to rack millimeters per second using its pitch circumference.|Compare the curved pinion to a straight rack flank. Identify the pitch point on both.
Block the pump shoe at the 45 degree sample. Compare the discrepancy from a simple cosine using the same crank.|Cut a viewing slot around the tilted rod. Repeat the check on the lower return path.|Use the largest volume as ideal single acting delivery per turn. Estimate liters per minute before leakage.|Place a splash cue at maximum inward speed. Compare the graph peak magnitude to the quarter turn sample.
Find the slider target at one third inward stroke. Locate that X on the falling side of the graph for cutoff.|Draw the crosshead in both mirrored poses. Which rail takes the side force for the same axial push?|Convert the end volume to cubic meters. Use the rectangular pressure example on page 80 to estimate work.|Compare a valve event keyed by elapsed time to one triggered at half stroke. Measure the frame offset.
Move the rod guide 5 mm toward the crank. Check if the nearest slider position still clears its end.|Compare this pump angle to the larger mill engine on page 82. Which ratio controls the difference?|Estimate how many ideal full discharges would fill the extra six liters on page 88.|Convert peak speed to millimeters per frame at 24 fps. Set spacing on the sight glass guide.
Choose flywheel spokes that leave a view of the crosshead at the far reversal.|At maximum tilt draw a parallel line one rod radius away and check the nearest spoke plane.|Compare the swept volume to the mill engine. Separate the effect of bore squared from stroke.|At the nominal shaft rate place two reversal markers on a 24 fps timeline. Check the interval by graph.
At half rise test a 2 mm nib clearance requirement assuming direct transfer.|Select a shaft speed leaving at least 0.4 seconds high for carriage return.|Compare the return arc to the rise arc. Which interval gives the artist more room for follow through?|Place paper marks at the four samples. Trace the pen lift with the guide held fixed to the right.
Scale heel travel by three for a preliminary head path. Which pose needs a full angular solve?|Pick the fastest listed speed that leaves 0.12 seconds high for the release catch.|Mark the instant a free hammer would separate from a rapidly falling shoe in your chosen animation.|Put a clearance circle around the largest sample radius and compare it with the true maximum over the rise.
Scale the lift drawing by ten for inspection. Keep the input on the actual wing rig in original units.|Treat these as slow bench speeds. Count preview frames of dwell at 30 fps for the quickest row.|Test the asymmetric return on the second wing. Offset pitch without losing bilateral sweep timing.|Check the shell against the maximum radius including angles between the four points.
At what fraction of the rise can a 9 mm thick tongue clear an opening needing 9 mm displacement?|Identify every listed speed that permits the quarter second crossing from page 127.|Mark a trapped token at half return. Show where a release interlock would stop the feed.|Rotate the blank by 90 degrees. Which local sample now lies against the positive X guide?
Sketch a counter edge through the last tip. Check which earlier elbows would reach across it.|Try to place the box at a radius of 410 mm. Find the nearest listed pose and refine its fold.|Use a 45 mm long jaw. Mark its centerline end in each row and compare the clearance to the shelf.|Reserve the final 10 mm of reach as a design margin. Which rows fall inside that outer band?
Place a vertical wall at X = 630 mm. Check whether the probe crosses it during this sweep.|Find where the changing elbow brings the tip closest to a ceiling 100 mm above the base.|Rotate the desired probe heading up by 20 degrees. Recalculate the wrist column.|Compare the last two rows against a 5 mm measurement error. Is that uncertainty significant here?
Set a temporary floor through the first toe point. Mark all samples that would penetrate it.|Pick two poses for a swing test. Measure how much the hip must rise to clear a roof ridge.|Put a toe 60 mm forward of the pivot. Plot the underside with the foot held horizontal.|Locate a stance length that avoids the last two extension trials and allows room for a thicker sole.
Draw a 25 mm clamp around each tip. Check the inner edge against the stand column.|Choose the row closest to a 150 mm fitting radius. Calculate the remaining radial error.|Attach a bracket extending 22 mm along world X. Transfer the new plate center to a tracing.|Compare the last step to a half millimeter placement error. Mark the reachable boundary on the bench.""".splitlines()
for i,(title,obj,p,pages) in enumerate(chap):
    g=i//4
    part=f'{i+1:02d}    /    {families[g]}    /    {title}'
    for j,(h,b,m,q) in enumerate(pages):
        essay(h,part,b,m,q,j==0)
    for k,q in enumerate(questions[i].split('|')):
        start(obj+'   /   '+str(k+1),part)
        y=lab(g,k,p,obj)
        assert y>=124,(i,k,y)
        t(46,118,'DRAWING PROBLEM',10,'M',red)
        assert para(96,q,11.5,15)>45,(i,k)
        end()
assert c.getPageNumber()==165
for i,row in enumerate([s for s in Path('armor.txt').read_text(encoding='utf-8-sig').splitlines() if s.strip()]):
    h,b,m,q=row.split('|')
    essay(h,f'{21+i//8}    /    Articulated armor    /    '+armor[i//8],b,m,q,i%8==0)
assert c.getPageNumber()==197
start('A shoulder that makes room','Field study    /    Scissor linkage',True)
para(571,'Stepan Drunks describes replacing one bulky shoulder bearing axis with a scissor linkage. Borrow the question from that design. Can the plate move away from the sleeve just when the deltoid needs the room? Here is a simplified planar experiment with different geometry.',13,18)
for i,w in enumerate([30,53,76]):
    h=sqrt(90**2-w*w)
    x=77+135*i
    box(x-19,320,5,139,sea)
    box(x+w*1.25+8,326,6,128,ink)
    for j in [-1,1]:
        line(x,390+j*h*.625,x+w*1.25,390-j*h*.625,red if j==1 else sea,6)
        joint(x,390+j*h*.625);joint(x+w*1.25,390-j*h*.625)
    joint(x+w*.625,390)
    t(x-14,298,'W %d   H %.1f'%(w,h),10,'M')
y=para(258,'Open Shoulder.blend and scrub frames 1, 31 and 61. Two rigid 90 mm links cross in different depth planes. The end pins slide on vertical guides. For horizontal span W, the pin spacing H is the square root of (90 squared minus W squared). The moving plate travels 46 mm while the guides remain parallel.',13,18)
para(y-12,'The four second cycle returns to its start on frame 121. Play 1 through 120 for a seamless loop. This sketch leaves the actuator, guide slots and mountings to the designer. It supplies translation. The rest of the shoulder still needs its own rotation.',12,17);end()
essay('What cleared the shoulder?','Field study    /    Acceptance test','In the example a sphere of radius 80 mm ends at X = 80. The closest hardware reaches X = 89. The 9 mm difference is a conservative separation along X at the 121 sampled frames. It says nothing about the fit of an actual coat or the space between moving parts.','On Brine and Marl, include the shoulder strap gauge where equipped. Compare a fixed plate with a moving one through a high reach, cross chest pull and descent. Check links against the neck, sleeve, pack, chest and one another. Probe between frames around the smallest gap.','Reject a fix that merely moves clipping to the return stroke. Keep matching views of the fitted rig, round trip and cooked Unreal action. Log the smallest gap with clip, time, pair and units.')
def sources(title,items):
    start(title,'Reading room    /    Click a heading to open the source',True)
    y=563
    for name,url,copy in items:
        t(46,y,name,14,'B',sea)
        c.linkURL(url,(46,y-6,458,y+16),relative=0)
        y=para(y-24,copy,12,17)-10
        t(46,y,url if len(url)<100 else 'www.spiraxsarco.com   /   Learn about steam   /   Steam engineering principles',9,'M',red)
        y-=44
    assert y>12,y
    end()
sources('Objects and influences',[
('Stepan Drunks  /  Why our exoskeleton shoulder looks so weird','https://www.youtube.com/shorts/Lfj2xNw9pKQ','The creator credits a collaboration with TylerCsatari. The description and thumbnail inform the clearance concept on page 197. The motion, dimensions and rig in this book are independent proposals.'),
('The Franklin Institute  /  Maillardet\'s Automaton','https://fi.edu/en/science-and-education/collection/maillardets-automaton','Study how a repertoire of drawings and writing changes the way we read a mechanical figure. Compare the stored instructions with the pen lift exercise on pages 101 to 108.'),
('Science Museum Group  /  Horizontal steam engine','https://collection.sciencemuseumgroup.org.uk/objects/co8538223/horizontal-steam-engine','Identify the slide valve, eccentric and flywheel in a catalogued engine. Compare with the simplified engine on pages 69 to 84. The drawings use their own study dimensions.'),
('Torrid  /  Project workshop','https://github.com/dylandlr/torrid','Read Tools/player_body.py for wearable context and Tools/tessera_fit.py for a fitted cuff and gauge. The workshop designs are proposals for Vey. The book does not certify an in-game import.')])
sources('Engineering references',[
('Zhang, Finger and Behrens  /  Gears','https://www.cs.cmu.edu/~rapidproto/mechanisms/chpt7.html','Use the sections on pitch, conjugate action and gear trains alongside pages 37 to 68. The plate icons indicate indexing only. Generate the actual tooth flanks from the curve construction.'),
('Zhang, Finger and Behrens  /  Cams','https://www.cs.cmu.edu/~rapidproto/mechanisms/chpt6.html','Compare motion events, follower types and inverse construction with pages 101 to 132. For cam plots the horizontal axis is shaft angle in degrees. Dwell charts plot lift in millimeters.'),
('Lynch and Park  /  Modern Robotics, singularities','https://modernrobotics.northwestern.edu/nu-gm-book-resource/5-3-singularities/','Read the planar examples alongside pages 133 to 164. The arm tables give kinematic positions only. Compliance, joint limits and closed loop dynamics require separate models.'),
('Spirax Sarco  /  Steam consumption of pipes and air heaters','https://www.spiraxsarco.com/Learn-about-steam/Steam-Engineering-Principles-and-Heat-Transfer/Steam-Consumption-of-Pipes-and-Air-Heaters','Compare startup heating with steady heat loss on pages 85 to 88. Engine plots use crank degrees horizontally. Steam values are rounded examples for visualization.')])
from atlas import atlas
atlas(c,start,end,t,para,box,line,ink,sea,paper,gold,red)
c.save()
pdf=PdfReader(out)
texts=[page.extract_text() for page in pdf.pages]
assert len(texts)==len(set(texts))==232
assert all('%03d'%n in text for n,text in enumerate(texts,1) if n>1)
print(len(texts),'pages',sum(len(x.split()) for x in texts),'words including tables and running heads')
