# pictures for this section, cut and scaled into board/
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
A='../art/c3_'
for n in ('pip','tull','berrin','sef','pension'):
    Image.open(A+n+'.jpg').convert('RGB').resize((1599,2000),3).save(f'board/{n}.jpg',quality=90)
Image.open(A+'gloves.jpg').convert('RGB').resize((2400,1600),3).save('board/gloves.jpg',quality=90)
Image.open(A+'egg.jpg').convert('RGB').save('board/egg.jpg',quality=90)
# the front glove out of the drawer
c=Image.open(A+'gloves.jpg').convert('RGB').crop((900,1220,1650,1500))
P=[(102,368),(130,337),(183,309),(212,272),(300,226),(365,196),(422,170),(520,152),(600,149),(690,139),(760,157),(830,180),(900,190),(975,216),(1026,243),(1100,224),(1180,207),(1233,196),(1259,237),(1267,292),(1306,332),(1330,382),(1333,440),(1318,460),(1180,461),(560,461),(490,444),(458,427),(470,412),(440,416),(390,434),(335,453),(187,459),(182,432),(204,408),(150,410),(112,392)]
m=Image.new('L',(3000,1120),0);ImageDraw.Draw(m).polygon([(x*2,y*2) for x,y in P],fill=255)
m=m.filter(ImageFilter.GaussianBlur(5)).point(lambda v:max(0,min(255,(v-128)*4+128))).resize((750,280),3)
c.putalpha(m);c.crop((45,60,675,238)).resize((1260,356),3).save('board/glove.png')
# brass moth
a=Image.open('../art/c5_mothplate.jpg').convert('RGB').resize((1438,1798),3).crop((30,300,1410,1460))
v=np.asarray(a,float)
d=a.convert('L').filter(ImageFilter.GaussianBlur(1.2)).point(lambda q:255 if q<138 else 0)
d=d.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(13))
d=ImageDraw.Draw(d) and d;e=Image.new('L',(d.width+20,d.height+20),0);e.paste(d,(10,10));ImageDraw.floodfill(e,(0,0),90)
e=e.point(lambda q:0 if q==90 else 255);ImageDraw.floodfill(e,(e.width//2,e.height//2),130)
d=e.point(lambda q:255 if q==130 else 0).crop((10,10,10+a.width,10+a.height)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1))
al=np.asarray(d,float)/255
o=np.dstack([v,al*255]).clip(0,255).astype(np.uint8);im=Image.fromarray(o);im=im.crop(im.getbbox());im.resize((560,560*im.height//im.width),3).save('board/moth.png')
# mint, laid on its side, faded to plaster (white prints nothing)
b=Image.open(A+'bunch.jpg').convert('RGB').transpose(Image.ROTATE_90);v=np.asarray(b,float)
v=np.clip((v-20)*1.0/(206-20),0,1)*255
H,W=v.shape[:2];r=lambda n,a,b,c,e:np.interp(np.arange(n),[a,b,c,e],[0,1,1,0])
mk=np.minimum(r(W,60,190,W-330,W-200)[None,:],r(H,250,400,H-330,H-200)[:,None])[...,None]
Image.fromarray((255-mk*(255-v)).astype(np.uint8)).save('board/bunch.jpg',quality=92)
m=np.asarray(Image.open('board/moth.png')).copy();g=m[:150,205:365];l=g[...,:3].mean(2);g[...,3]=np.where(l>135,0,g[...,3]);Image.fromarray(m).save('board/moth.png')
# the glove turned palm up: flipped, its cut edge rounded, and relit from the top left
from PIL import ImageChops
im=Image.open(A+'gloves.jpg').convert('RGB')          # 2496 wide
K=im.width/2400                                        # points below were read on crop 900,1130 at 2x
P=[(104,548),(128,520),(180,490),(200,462),(262,428),(340,400),(380,374),(450,346),(540,331),(600,329),(690,319),(760,335),(830,362),(900,370),(970,394),(1028,428),(1100,406),(1180,388),(1226,374),(1250,412),(1260,470),(1300,512),(1328,556),(1336,596),(1330,622),(1300,634),(1250,630),(1150,620),(1040,622),(960,634),(880,640),(780,641),(640,641),(540,636),(486,622),(462,602),(470,590),(430,596),(390,612),(330,630),(250,639),(210,636),(184,620),(186,600),(214,584),(150,590),(116,574)]
def cat(P,n=8):
    o=[];m=len(P)
    for i in range(m):
        a,b,c,d=[np.array(P[(i+k)%m],float) for k in (-1,0,1,2)]
        for t in np.arange(n)/n: o.append(tuple(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)))
    return o
U=2;c=im.crop((900,1130,1700,1500)).resize((1600*U,740*U),3)
m=Image.new('L',c.size,0);ImageDraw.Draw(m).polygon([(x*U,y*U) for x,y in cat(P)],fill=255)
bx=(80*U,300*U,1360*U,660*U);c=c.crop(bx).transpose(Image.FLIP_TOP_BOTTOM);m=m.crop(bx).transpose(Image.FLIP_TOP_BOTTOM)
v=np.asarray(c,float);a=np.asarray(m,float)/255
def bl(x,r):
    n=int(r*3);k=np.exp(-.5*(np.arange(-n,n+1)/r)**2);k/=k.sum()
    for _ in (0,1): x=np.apply_along_axis(lambda q:np.convolve(np.pad(q,n,mode='edge'),k,'valid'),1,x).T
    return x
L=v@[.3,.59,.11]
low=bl(L*a,70)/np.maximum(bl(a,70),.05)
low=.65*low+.35*200        # old light, taken out
body=bl(np.pad(a*255,200),60)[200:-200,200:-200]/255;gy,gx=np.gradient(body);lit=np.clip((gy*.86+gx*.5)*150,-1,1)
new=203+26*lit-52*np.clip(-lit,0,1)
dt=v*(new/np.maximum(low,60))[...,None]
t=np.asarray(Image.open('board/salt1.jpg').convert('L').resize((c.width,int(c.width*1.4)),3).crop((0,0)+c.size),float)
dt+=((t-bl(t,9))*.55)[...,None]                        # the board's own impasto, so the paint keeps its tooth at this size
rim=np.clip((bl(a*255,5)/255-.5)*2,0,1)                # a thin dark brush line round it, as the painter outlines things
dt=dt*(.42+.58*rim**.8)[...,None]
cool=np.clip(-lit,0,1)[...,None];dt=dt*(1-cool*np.array([.16,.1,.02]))
al=np.asarray(m.filter(ImageFilter.GaussianBlur(1.6)),float)
g=Image.fromarray(np.dstack([dt,al]).clip(0,255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(2,60,2))
g.crop(g.getbbox()).save('board/glove.png')
