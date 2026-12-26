# six notices from the constables, portraits from the book's own paintings turned to one ink
from lib import *
A='/home/user/lorebook/book/PL/art/'
LG='league-gothic';OB='old-standard-tt-b';OI='old-standard-tt-i';OS='old-standard-tt';ZB='zilla-slab-b'
K='#17120f'
def ink(n,src,box,w,h,g=1.0): # crop box in fractions -> line-screen one ink png
    im=Image.open(A+src+'.jpg').convert('L');W0,H0=im.size;im=im.crop((int(box[0]*W0),int(box[1]*H0),int(box[2]*W0),int(box[3]*H0))).resize((w*4,h*4),3)
    a=np.asarray(im).astype(np.float32)/255;lo,hi=np.percentile(a,[4,97]);a=np.clip((a-lo)/(hi-lo+1e-3),0,1)**g
    Y,X=np.mgrid[0:h*4,0:w*4];t=(np.sin((X*.5+Y*.866)*2*np.pi/9.5)+1)/2
    m=np.clip((t*.92+.04-a)*4+.5,0,1);m=np.maximum(m,(a<.13)*1.)
    o=np.zeros((h*4,w*4,4),np.uint8);o[...,:3]=(23,18,15);o[...,3]=(m*255).astype(np.uint8);Image.fromarray(o,'RGBA').save(f'src/{n}.png')
def im(n,x,y,w,h): return f'<image href="{n}.png" x="{x}" y="{y}" width="{w}" height="{h}"/>'
def bill(n,W,H,bg,body): sheet(n,W,H,f'<svg width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="{bg}"/>{body}</svg>')
def fr(W,H,c=K,w=3): return f'<rect x="12" y="12" width="{W-24}" height="{H-24}" fill="none" stroke="{c}" stroke-width="{w}"/>'
ink('i1','p2_red_anselm',(.16,.38,.58,.70),300,305,.85);ink('i2','p7_slow_hearts',(.22,.12,.78,.62),250,300,.8);ink('i3','p7_homecomers',(.17,.31,.50,.78),170,300,.9)
ink('i4','p7_tide_hounds',(.18,.17,.62,.72),200,310,.75);ink('i5','p7_thumbs',(.05,.38,.85,.92),330,280,.8)
W,H=400,580
b=fr(W,H,w=5)+T(200,92,'WANTED',LG,92,K,'middle',6)+im('i1',50,112,300,305)+f'<rect x="50" y="112" width="300" height="305" fill="none" stroke="{K}" stroke-width="3"/>'
b+=T(200,462,'RED ANSELM',LG,48,K,'middle',3,w=290)+L(200,486,['for the theft of Orchard Street,','both sides, with its corners.'],OI,18,20,K,'middle')+T(200,543,'20 silver. Not payable in kerb.',OB,17,'#9c2a1d','middle')
bill('w1',W,H,'#dcc79a',b)
W,H=350,500
b=T(175,56,'HAVE YOU SEEN',ZB,24,K,'middle',1)+T(175,104,'THIS BREAD CROCK?',LG,45,K,'middle',1)+im('i2',50,120,250,300)
b+=L(175,440,['It walks slowly, up six flights,','with a grandmother holding it.','Take her pulse before you take her in.'],OI,16.5,18.5,K,'middle')
bill('w2',W,H,'#cfd3c4',b)
W,H=300,540
b=fr(W,H)+T(150,58,'WIDOWS!',LG,56,'#8c2a20','middle',3)+im('i3',65,74,170,300)+T(150,404,'THIS IS NOT HIM.',LG,38,K,'middle',1)+L(150,428,['He knows the name your husband','called you. He bought it.','Ask what you called him.'],OI,16.5,20,K,'middle')+T(150,510,'The Pension Office',OB,15,K,'middle')
bill('w3',W,H,'#e6dfcf',b)
W,H=300,470
b=T(150,66,'QUIET',LG,72,'#ece4cf','middle',8)+f'<rect x="50" y="80" width="200" height="290" fill="#ece4cf"/><svg x="50" y="80" width="200" height="290">'+im('i4',0,-10,200,310)+'</svg>'+L(150,396,['Any person heard calling out depths','on the towpath after dark is','to be listened to, then arrested.'],OI,16.5,20,'#ece4cf','middle')
bill('w4',W,H,'#1d3550',b)
W,H=390,430
b=fr(W,H,w=2)+T(195,60,'THIS IS NOT A FULL CUP',LG,42,K,'middle',1)+im('i5',30,74,330,270)+L(195,372,['Look for the thumb. A clean thumb','that is always wet is also evidence.'],OI,18,21,K,'middle')+T(195,414,'Pasted up by the Shuttle Row queue. Torn down daily.',OS,12.5,K,'middle')
bill('w5',W,H,'#dfb45a',b)
W,H=310,250
b=f'<circle cx="155" cy="92" r="52" fill="none" stroke="#2a5fa8" stroke-width="13" stroke-dasharray="70 3 120 2"/>'+L(155,176,['If you find this chalked on your door,','wash it off. Use anything but water.','People will ask where you got the water.'],OI,16,20,K,'middle')+T(155,236,'No name. No office.',OB,13.5,K,'middle')
bill('w6',W,H,'#efe9dc',b)
render()
o=lambda **k:dict(dict(ink=.05,gap=2.3),**k);f=('h',.5);v=('v',.5)
lay('wanted','tar2',[('w1',2.6,3.35,4.0,-1.6,o(fold=(f,v))),('w2',6.15,7.1,3.4,1.8,o(fold=(f,))),('w5',2.45,7.9,3.5,2.2,o(fold=(v,))),('w3',9.55,3.55,3.4,1.2,o(fold=(f,))),('w4',12.95,3.35,3.3,-2,o(fold=(f,))),('w6',11.5,8.25,3.75,-3,o())])
