"""Illustrated workshop supplement, called by book.py."""
from pathlib import Path
from PIL import Image

def atlas(c,start,end,t,para,box,line,ink,sea,paper,gold,red):
    rows=[r.split('|') for r in Path("bench.txt").read_text(encoding="utf-8-sig").splitlines() if r.strip()]
    ids=[0,2,3,4,6,7,8,9,10,11,12,13,14,15]
    assert len(rows)==len(ids)
    def jump(p,x,y,w,h):
        c.linkRect('',str(p),(x,y,x+w,y+h),relative=0,thickness=0)
    def pic(code,x,top,w):
        f="Bench/"+code+".jpg"
        a,b=Image.open(f).size
        if not code.startswith('H'):assert (a,b)==(1800,1116),code
        h=w*b/a
        c.drawImage(f,x,top-h,w,h)
        return top-h
    start("The working collection","Illustrated directory    /    Select a study",True)
    y=para(574,"Begin with a finished design, then turn the page to strip it back to its moving parts. Each pair of renders shares a mesh and camera. Select the footer to come back here.",12.5,17)
    for i,(title,cat,*_) in enumerate(rows):
        y=499-i*27
        line(46,y+17,458,y+17,sea,.4)
        t(46,y,"%03d"%(202+2*i),11,"M",red)
        t(85,y,title,13,"R",ink,195);t(288,y,cat.upper(),10,"M",sea,169)
        jump(202+i*2,44,y-6,416,25)
    for j,(name,num) in enumerate([("Gear phase",230),("Crank travel",231),("Method",232)]):
        x=46+146*j;t(x,86,str(num)+" / "+name,11,"M",red,135);jump(num,x,77,135,26)
    end()
    def back():
        jump(201,38,10,430,41);end()
    def renders(k,title,test,label):
        start(title,label,True)
        for top,engine,code in [(599,'BLENDER   /   CYCLES','B'),(376,'UNITY   /   STANDARD','U')]:
            box(46,top-211,412,211,ink)
            pic(code+'%02d'%k,82,top,340)
            c.saveState();c.translate(69,top-193);c.rotate(90);t(0,0,engine,10,'M',gold);c.restoreState()
            c.saveState();c.translate(441,top-18);c.rotate(-90);t(0,0,'STUDY %02d    /    ORTHOGRAPHIC'%k,9,'M',paper);c.restoreState()
        assert para(141,test,11.5,15)>49,(title,test)
        back()
    for i,(title,cat,body,build,test) in enumerate(rows):
        start(title,"Design   /   %02d   /   "%(i+1)+cat,True)
        y=pic("H%02d"%i,0,591,504)
        t(46,y-19,"CONCEPT ART    /    FAL                                 VEY COLLECTION",10,'M',red)
        y=para(y-49,body,13,17.8)
        y-=12;t(46,y,'IN BLENDER',10.5,'M',sea)
        assert para(y-22,build,12.3,16.7)>48,title
        back()
        renders(ids[i],cat,test,"Matched views    /    %02d    /    "%(i+1)+title)
    renders(1,"Two teeth along","Compare page 203. The brass wheel advances 30 degrees counterclockwise in the XZ view. Each tooth spans 15 degrees. The pinion retreats 60 degrees, also two teeth. Look for the red dots. The six identical spokes on the pinion alone would hide a whole sixth of a turn.","Second position    /    The counting wheels")
    renders(5,"The returning crosshead","Compare page 209. Measured from the shaft, the slider coordinate is r cos A minus the square root of (L squared minus r squared times sin squared A). At 0.5 and 2.6 radians, r = 0.63 and L = 2.15 give approximately -1.58 and -2.67. The rod has moved about 1.09 units left.","Second position    /    A tide mill in miniature")
    start("Inside the studio","Render notes    /    Further reading",True)
    y=para(569,"The wide paintings explore finishes, proportions and fittings. They were generated with fal, using Google Nano Banana 3. A painted wheel can carry a different tooth count. Use the dimensioned exercises for motion.",13,18)
    y=para(y-14,"The paired views come from separate renderers. Blender 5.3 builds each assembly in forge.py. Cycles lights the bevels with three area lights. Bench.cs reads the evaluated triangles, corner normals, colors and camera into Unity 6. It swaps the up axis and reverses winding, then shades the mesh with Standard and two directional lights.",13,18)
    y=para(y-14,"Each view is 1800 by 1116 pixels. Compare the outline first, then look at the highlights on the sleeves. Unity uses plain material colors. The fine surface variation in Cycles stays in Blender. These are static mechanical studies. No running physics or production character was used.",13,18)
    for name,url in [
        ("OpenStax   /   Pascal’s principle and hydraulics","https://openstax.org/books/university-physics-volume-1/pages/14-3-pascals-principle-and-hydraulics"),
        ("NASA Glenn   /   Aircraft rotations","https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/aircraft-rotations/")]:
        y-=34;t(46,y,name,13,"B",sea);c.linkURL(url,(46,y-6,457,y+17),relative=0,thickness=0)
    assert y>60
    back()
