# two faces put right by hand: Harold's eyes shut, and Mr. Cobb himself in the basin.  python3 retouch.py  -> board/nightcar.jpg, board/giving.jpg
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
A='../art/c4_';rs=np.random.default_rng(5)
def smooth(P,n=10):
    o=[]
    for i in range(len(P)-1):
        a,b,c,d=[np.array(P[min(max(i+j,0),len(P)-1)],float) for j in(-1,0,1,2)]
        for t in np.linspace(0,1,n,endpoint=False): o.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)))
    return o+[tuple(P[-1])]
def lay(im,b,shapes,soft=.55,s=8):   # shapes in picture pixels, painted wet over the crop b, with the weave of the canvas left in
    c=im.crop(b);w,h=c.size;a=np.asarray(c,float);g=np.asarray(c.convert('L'),float);tex=g-np.asarray(c.convert('L').filter(ImageFilter.GaussianBlur(2)),float)
    for kind,pts,col,al,wd in shapes:
        m=Image.new('L',(w*s,h*s),0);d=ImageDraw.Draw(m);P=[((x-b[0])*s,(y-b[1])*s) for x,y in pts]
        if kind=='f': d.polygon(P,fill=255)
        else:
            q=len(P)
            for i in range(q-1):
                t=i/(q-1);r=wd*s*(.35+.65*np.sin(np.pi*min(1,t*1.15+.05)))/2+.6;x,y=P[i];x2,y2=P[i+1]
                for k in range(8): X=x+(x2-x)*k/8;Y=y+(y2-y)*k/8;d.ellipse([X-r,Y-r,X+r,Y+r],fill=255)
        m=np.asarray(m.resize((w,h),3).filter(ImageFilter.GaussianBlur(soft)),float)[...,None]/255*al
        n=rs.standard_normal((h,w,1))*4+tex[...,None]*.35
        a=a*(1-m)+(np.array(col,float)+n)*m
    im.paste(Image.fromarray(np.clip(a,0,255).astype(np.uint8)),b[:2])
def lid(top,bot,mid,lit,dark,w=2.2):   # upper edge, lower edge (lash line): one flat of skin, a lighter plane, the shut line
    t,l=smooth(top),smooth(bot);inner=[(a[0]*.45+b[0]*.55,a[1]*.45+b[1]*.55) for a,b in zip(t,smooth(bot) if len(bot)==len(top) else l)]
    n=len(t);return [('f',t+l[::-1],mid,.95,0),('f',t[n//5:n*4//5]+inner[n//5:n*4//5][::-1],lit,.75,0),('l',t,dark,.7,w*.55),('l',l,dark,1,w)]
def harold():
    im=Image.open(A+'nightcar.jpg').convert('RGB');b=(1420,480,1610,560)
    lay(im,b,lid([(1533,514),(1546,509),(1562,510),(1579,516),(1590,521)],[(1531,517),(1545,522),(1562,525),(1579,525),(1592,520)],(96,58,40),(134,86,60),(24,15,12),3.6)
      +lid([(1450,518),(1456,513),(1464,511),(1471,513),(1477,518)],[(1449,521),(1456,526),(1464,528),(1471,527),(1479,521)],(104,66,48),(146,98,74),(24,15,12),3.4))
    im.save('board/nightcar.jpg',quality=92)
def cobb():
    c=Image.open(A+'cleanman.jpg').convert('RGB')
    lay(c,(420,960,680,1060),lid([(538,1001),(550,993),(566,991),(582,994),(594,999)],[(537,1003),(551,1007),(567,1008),(582,1005),(595,998)],(98,66,48),(146,108,86),(24,15,12),5.5)
      +lid([(446,1012),(454,1007),(464,1007),(474,1011),(484,1018)],[(446,1015),(456,1021),(466,1024),(476,1025),(486,1022)],(84,56,42),(118,84,66),(24,15,12),5.5))
    k=1/1.1117;P=[(74,262),(56,236),(44,222),(68,186),(70,150),(110,100),(150,76),(205,54),(262,72),(300,84),(338,126),(364,168),(362,222),(380,240),(377,292),(360,336),(343,346),(343,372),(330,420),(318,470),(296,520),(262,560),(225,560),(212,512),(192,500),(165,472),(140,424),(108,362),(84,312)]
    P=[(360+x*k,720+y*k) for x,y in P];s=.555;w0,h0=c.size
    m=Image.new('L',c.size,0);ImageDraw.Draw(m).polygon(P,fill=255);m=m.filter(ImageFilter.GaussianBlur(2.2))
    box=(380,740,730,1260);hd=c.crop(box);mk=m.crop(box);sz=(round(hd.width*s),round(hd.height*s))
    a=np.asarray(hd,float)
    lum=a.mean(2,keepdims=True)/255;a=a*np.array([1.0,.955,.89])*(.93+.05*lum)   # the warm light of the chapel
    hd=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).resize(sz,Image.LANCZOS).rotate(-5,Image.BICUBIC,expand=False);mk=mk.resize(sz,Image.LANCZOS).rotate(-5,Image.BICUBIC,expand=False)
    g=Image.open(A+'giving.jpg').convert('RGB')
    # take the old head off: gold above the shoulders, the dark of the hood below
    def patch(dst,src,soft):
        x0=min(p[0] for p in dst);y0=min(p[1] for p in dst);x1=max(p[0] for p in dst);y1=max(p[1] for p in dst);q=Image.new('L',(x1-x0+30,y1-y0+30),0)
        ImageDraw.Draw(q).polygon([(x-x0+15,y-y0+15) for x,y in dst],fill=255);q=q.filter(ImageFilter.GaussianBlur(soft));t=g.crop((src[0]-15,src[1]-15,src[0]-15+q.width,src[1]-15+q.height));g.paste(t,(x0-15,y0-15),q)
    patch([(818,1288),(905,1288),(905,1402),(842,1412),(822,1405)],(988,1288),4)                      # left of the head, from the right
    patch([(905,1286),(990,1286),(990,1400),(975,1410),(905,1400)],(975,1296),5)
    d=g.load();hole=[(846,1418),(970,1418),(966,1470),(952,1510),(938,1545),(880,1545),(866,1505),(846,1440)]
    q=Image.new('L',g.size,0);ImageDraw.Draw(q).polygon(hole,fill=255);q=q.filter(ImageFilter.GaussianBlur(3));n=rs.standard_normal((g.height,g.width,1))*4+np.array([26,18,13.]);g.paste(Image.fromarray(np.clip(n,0,255).astype(np.uint8)),(0,0),q)
    # chin of the old one was at 1500; the new chin lands there
    ox,oy=912-round((225*k-20)*s),1296-round((55*k-20)*s)
    g.paste(hd,(ox,oy),mk)
    g.save('board/giving.jpg',quality=92)
if __name__=="__main__": harold();cobb()
def grease():   # butter soaked in from a crumb or two: the paper goes darker, warmer and a little clear, with a soft uneven shore
    exec(open('mktex.py').read().split("if __name__=='__main__'")[0],globals())
    H,W=720,940;y,x=np.mgrid[0:H,0:W].astype(float);a=noi(H,W,60,60,3);b=noi(H,W,16,16,4);c=noi(H,W,3,3,5);d=np.full((H,W),9.)
    for cx,cy,rx,ry in((800,640,250,150),(620,650,120,60),(880,500,110,120),(470,560,30,22),(700,440,16,12)):
        d=np.minimum(d,(np.hypot((x-cx)/rx,(y-cy)/ry)-1)*min(rx,ry)/60+(.16*a+.07*b)*min(1,rx/90))
    k=sig(-d/.045)*(.80+.10*a+.05*b+.03*c)+.16*np.exp(-(d/.05)**2);o=np.zeros((H,W,4),np.uint8);o[...,:3]=(96,80,44);o[...,3]=np.clip(k*.27*255,0,120)
    Image.fromarray(o).save('board/grease.png')
if __name__=='__main__': grease()
