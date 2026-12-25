# the inside of the cupboard door, 7.7 x 10.2 in at 240 to the inch: the painter's own board and plaster, recoloured.  python3 door.py -> board/deal.jpg
import sys;sys.argv=['x']
src=open('mktex.py').read();exec(src[:src.index("if __name__=='__main__'")])
P=240;W_,H_=int(7.7*P),int(10.2*P);y,x=np.mgrid[0:H_,0:W_].astype(np.float32)/P
n=lambda sy,sx,s:noi(H_,W_,sy,sx,s)
def gb(a,s):
    if s<20: return blur(np.asarray(a,float),s).astype(np.float32)
    f=8;t=np.asarray(Image.fromarray(np.asarray(a,np.float32),'F').resize((W_//f,H_//f),Image.BOX),float)
    return np.asarray(Image.fromarray(blur(np.pad(t,40,mode='reflect'),s/f)[40:-40,40:-40].astype(np.float32),'F').resize((W_,H_),Image.BICUBIC))
def grey(f,box,flip=False):   # a piece of real painted board turned upright, flattened: only its brushwork is kept
    im=Image.open(f'board/{f}.jpg').convert('L').crop(box).rotate(90,expand=True).resize((W_,H_),Image.LANCZOS)
    a=np.asarray(im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im,np.float32);a=a-gb(a,60);return a/a.std()
B=[grey('tar1',(100,60,2300,1500)),grey('tar2',(100,80,2300,1540),True),grey('tar3',(60,100,2340,1500))]
J=[2.52,5.18];wob=[.010*n(120,90,9+i) for i in range(2)]
dj=np.min([np.abs(x-j-w) for j,w in zip(J,wob)],0);bi=(x>J[0]+wob[0]).astype(int)+(x>J[1]+wob[1])
tx_=np.choose(bi,B)
# leaf green, brushed up and down the boards: the colour of the door on the other page
br=.55*n(420,4,1)+.45*n(900,14,2);low=n(300,120,3)
v=np.clip(.50+.10*np.tanh(tx_*.7)+.035*br+.05*low+np.choose(bi,[.02,-.03,.0]),.1,1)
ramp=lambda v,S_:np.stack([np.interp(v,[s[0] for s in S_],[s[1][k] for s in S_]) for k in range(3)],-1)
o=ramp(v,[(.1,(8,20,10)),(.32,(18,58,28)),(.5,(33,92,42)),(.66,(56,124,58)),(.85,(112,166,96)),(1,(170,200,140))])
# deal showing where hands, knees and the frame have rubbed: along the joints and at the two edges only
wd=np.array([128,88,52.])*(1+.16*n(700,3,5)+.10*n(260,2,6)+.05*n(1,1,7))[...,None]
rub=1.7*np.exp(-(dj/.045)**2)+1.5*np.exp(-(x/.13)**2)+1.6*np.exp(-((7.7-x)/.12)**2)-2.25+.55*n(70,7,21)+.5*n(16,5,22)+.22*tx_
w=sig(rub/.13);edge_=np.exp(-((rub)/.20)**2)*(1-w)
o=o*(1-w[...,None])+wd*w[...,None];o*=1-.35*edge_[...,None]
hl=np.roll(w,-2,0);o*=(1+.35*np.clip(w-hl,-1,1))[...,None]
gv=sig((.014-dj)/.004);o=o*(1-.94*gv[...,None])+np.array([10,12,8.])*.94*gv[...,None]
o*=(1-.28*np.exp(-(np.clip(dj-.012,0,9)/.03)**2)*(1-gv))[...,None]
# cream distemper: plaster from the light boards. whole at the foot; above it the green has been got back, clean at the top, cloudier lower down
sl=np.asarray(Image.open('board/salt3.jpg').convert('RGB').crop((200,40,1390,1590)).resize((W_,H_),Image.LANCZOS),np.float32)
sg=sl.mean(2);sg=sg-gb(sg,40);sg/=sg.std();cream=np.array([226,215,186.])*(1+.035*np.clip(sg,-3,3)+.012*n(5,160,30))[...,None]
line=8.92+.16*np.sin(x*.9+.7)-.10*np.sin(x*2.3+1)+.10*n(120,260,33)+.05*n(6,90,31)
lay=sig((y-line+.028*sg+.012*tx_)/.022)
# the rag: seven or eight pulls, each a wide flat arc; streaks are noise drawn out along the pull, not lines
smear=np.zeros((H_,W_),np.float32)
def pull(cx,cy,r0,wd_,a0,a1,amt,seed):
    r=np.hypot(x-cx,y-cy);t=np.degrees(np.arctan2(y-cy,x-cx));R_=int(wd_*2.6*P);L_=1400
    f=.60*noi(R_,L_,3.0,260,seed)+.55*noi(R_,L_,11,420,seed+1)+.30*noi(R_,L_,1.2,60,seed+2)
    ri=((r-r0+wd_*1.3)*P).astype(int);ti=((t-a0)/(a1-a0)*(L_-1)).astype(int);ok=(ri>=0)&(ri<R_)&(ti>=0)&(ti<L_)
    s_=np.zeros_like(smear);s_[ok]=f[ri[ok],ti[ok]];e=np.exp(-((r-r0)/wd_)**4);q=(t-a0)/(a1-a0);ends=np.clip(q*5,0,1)*np.clip((1-q)*3.2,0,1)
    return np.where(ok,amt*e*ends*np.clip(.42+.42*s_+.10*sg,0,1),0)
for p in [(2.4,2.2,5.6,.62,35,125,.62,101),(5.6,1.8,6.1,.60,50,140,.60,111),(1.2,4.4,3.9,.50,20,110,.62,121),(6.4,3.6,4.3,.55,60,165,.66,131),(3.9,-1.2,8.2,.55,58,118,.42,141),(3.4,5.4,3.05,.42,20,150,.75,151),(4.6,-3.0,8.6,.5,66,112,.26,161)]:
    smear=1-(1-smear)*(1-pull(*p))
smear*=.74*np.clip((y-3.2)/5.4,0,1)**.8
film=np.clip(.03+.030*np.clip(y-1.2,0,9)+.03*n(200,320,41),0,.30)*(.8+.2*np.tanh(sg))
cor=sig((1.9*np.exp(-(dj/.032)**2)+1.7*np.exp(-(x/.10)**2)+.8*n(60,9,51)+.4*sg-1.75)/.16)*np.clip((y-1.5)/6,.05,1)*.85     # what stays in the grooves
spk=sig((.8*sg+.5*n(7,16,61)-2.0)/.14)*np.clip((y-3)/5,0,1)*.8
al=np.clip(np.maximum.reduce([lay*.985,1-(1-film)*(1-.82*smear),cor,spk]),0,.985)
o=o*(1-al[...,None])+cream*al[...,None]
gy,gx=np.gradient(gb(lay,1.8));o*=(1+np.clip((gx+gy)*2.2,-.3,.3))[...,None]
# keyhole, worn round, with the day in it
kx,ky=6.70,5.22;m=Image.new('L',(W_*2,H_*2),0);d=ImageDraw.Draw(m);X,Y,q_=kx*P*2,ky*P*2,P/200
d.ellipse([X-34*q_,Y-34*q_,X+34*q_,Y+34*q_],fill=255);d.polygon([(X-15*q_,Y+14*q_),(X+15*q_,Y+14*q_),(X+30*q_,Y+110*q_),(X-30*q_,Y+110*q_)],fill=255)
k=gb(np.asarray(m.resize((W_,H_),3),np.float32)/255,.8);nk=gb(k,8);rk=nk*3.4+.22*n(5,5,71)*np.clip(nk*12,0,1)-.55;rim=sig(rk/.12)*(1-k)
o=o*(1-rim[...,None])+wd*.62*rim[...,None];sd=np.roll(np.roll(k,7,0),6,1);o=o*(1-k[...,None])+(np.array([250,249,242.])*(.45+.55*sd)[...,None])*k[...,None]
# bluestone thumbs: where she held the edge. no two pressed alike
TH=[(7.20,.72,-18,1.0,.95,'full'),(7.12,1.62,-34,.94,.80,'side'),(7.26,2.36,-8,1.05,.62,'dry'),(7.10,3.42,-26,.98,1.0,'full'),(7.24,3.78,-40,.92,.55,'dry'),(7.16,4.62,-12,1.02,.90,'slip'),(7.25,6.18,-30,.96,.85,'full'),(7.08,6.92,-20,1.04,.58,'dry'),(7.22,7.50,-5,.95,.95,'side'),(7.14,8.44,-28,1.0,.72,'slip')]
for i,(cx,cy,a,sc,pr,kind) in enumerate(TH):
    s0=(slice(int((cy-.6)*P),int((cy+.6)*P)),slice(int((cx-.45)*P),W_));xx,yy=x[s0]-cx,y[s0]-cy;h_,w_=xx.shape;a=math.radians(a)
    u=(xx*math.cos(a)+yy*math.sin(a))/sc;v_=(-xx*math.sin(a)+yy*math.cos(a))/sc;N1,N2,N3=noi(h_,w_,20,20,200+i),noi(h_,w_,4,4,220+i),noi(h_,w_,46,46,240+i)
    if kind=='slip': v_=np.where(v_>0,v_*.62,v_)
    if kind=='side': u=u+.055
    e=np.hypot(u/.158,(v_+.01)/(.235 if kind!='side' else .20))+.050*N1+.030*N2;out=1-e
    if kind=='side': out=np.minimum(out,(.10-u)/.15)
    # a loop: ridges run round a core a little below the middle, then open out to one side
    uu=u+.010*N1;vv=v_-.03;arch=np.where(vv<0,np.hypot(uu,vv*.86),np.abs(uu-.35*vv*np.sign(.5+i%2-.5 or 1))*.92+.10*vv);rid=.5+.5*np.sin(2*np.pi*arch/.0195)
    full=sig(out/.035);wet=np.clip(pr+.16*N3,0,1.1)
    ink=full*np.clip(.12+.55*np.clip(wet-.6,0,1)+(.9-.4*np.clip(wet-.6,0,1))*sig((rid-(.60-.30*wet))/.10),0,1)
    ink*=sig((.55*sg[s0]+.55*N2+.9+1.5*wet-(1.4 if kind=='dry' else .5))/.28)
    ink*=np.clip(.72+.35*np.exp(-((out-.10)/.10)**2)+.10*N3,.25,1)              # a wetter rim
    if kind=='slip': ink*=np.where(v_>.04,np.clip(1.05-2.6*(v_-.04)+.35*noi(h_,w_,90,3,260+i),0,1),1)
    ink=np.clip(ink*.96,0,.96);c_=np.array([26,92,208.])*(1-.10*N3+.05*tx_[s0])[...,None]
    o[s0]=o[s0]*(1-ink[...,None])+c_*ink[...,None]
# light from the top left; the frame's shadow down the far side
o*=(1.05-.022*(x/7.7+y/10.2)*2)[...,None]*(1+.014*n(1,1,99))[...,None]
Image.fromarray(np.clip(o,0,255).astype(np.uint8)).save('board/deal.jpg',quality=92)
