# game pictures already cleared by the owner's picture rounds, set as spreads: python3 game.py -> ../prints/a_*.png (4500x3000)
import subprocess,sys,os
from PIL import Image
P='/mnt/project-files/';V=P+'visual-updates/'
S={'e13':P+'oakum-helmet/Oakum_e13_in_game.jpg','hall':V+'2026-12-25-1640/Hall_Lane_streets_in_Unreal.jpg','twelve':V+'2026-12-26-0040/Twelve_blocks_new_houses_Unreal.jpg','cb':V+'2026-12-24-1640/3-cicada-bodies.jpg','ce':V+'2026-12-24-1640/4-cicada-eyes-and-wings.jpg','pa':V+'2026-12-26-0440/Power_armor_second_test_Unreal.jpg','w8':P+'power-armor/review/unreal5/Street3/stills/8_face_best_0700.png','w3':P+'power-armor/review/unreal5/Street3/stills/3_beside_0300.png','rev':V+'2026-12-26-0440/Starting_revolver_before_after_Blender.jpg','bl':V+'2026-12-24-1640/2-four-blades.jpg','me':V+'2026-12-24-0840/4-mended-blade-render.jpg','p58':P+'armoury/ingame21/trial21/stills/pistol_058.jpg','c385':P+'armoury/ingame21/trial21/stills/capstan_stride_385.jpg','key':P+'winders/unreal/dryhand_cut1_key.jpg','side':P+'winders/unreal/dryhand_cut2_side.jpg','walk':P+'winders/unreal/dryhand_cut0_walk.jpg','face':'raw/dh_7.jpg','down':'raw/dh_1.jpg','stand':'raw/ow_5.jpg'}
os.makedirs('src',exist_ok=True)
def cut(n,k,box): # box in fractions of the source sheet
    f=f'src/{n}.jpg'
    if not os.path.exists(f):
        m=Image.open(S[k]).convert('RGB');w,h=m.size;
        for kk,x0,y0,x1,y1,sx,sy in PATCH:
            if kk==k: # cover a sheet label (or the winding key the owner dropped) with ground from beside it
                a=m.crop((x0+sx,y0+sy,x1+sx,y1+sy));m.paste(a,(x0,y0))
        m=m.crop([round(box[0]*w),round(box[1]*h),round(box[2]*w),round(box[3]*h)])
        if k in('cb','ce'): # paper to white, so the drawing can lie on the board
            import numpy as np
            a=np.asarray(m).astype(float);p=np.percentile(a.reshape(-1,3)[::7],80,axis=0);m=Image.fromarray(np.clip(a/p*255*1.03,0,255).astype('uint8')).resize((m.width*2,m.height*2),3)
        m.save(f,quality=95)
    return '../game/'+f
F=(0,0,1,1)
PATCH=[('cb',586,421,619,445,0,-26),('bl',0,20,260,80,300,0),('bl',0,450,260,510,300,0),('bl',0,880,260,940,300,0),('rev',2130,1100,2480,1195,360,0)]
def hc(c,r): return ((.0125,.5075)[c]+.002,(.0675,.379,.6905)[r]+.002,(.0125,.5075)[c]+.4805-.002,(.0675,.379,.6905)[r]+.2745-.002)
# spread: rows of (name, source, box, width in, x focus, y focus); words
SP={
'a_dryhands':dict(b='tar1',rows=[(5.9,[('face','face',F,9.9,45,40),('key','key',F,0,45,50)]),(3.0,[('walk','walk',F,4.9,40,40),('down','down',F,4.9,50,45),('side','side',F,0,40,50)])],t='Dryhands on the Street',c='A full winding is good for 8,000 steps. The key sits in the middle of the back, where the arms can’t reach it.'),
'a_streets':dict(b='salt2',rows=[(5.9,[('h1','hall',hc(0,0),7.5,50,50),('h2','hall',hc(1,0),0,50,50)]),(3.0,[('h3','hall',hc(0,1),7.5,50,55),('h4','hall',hc(1,1),0,50,50)])],t='Hall Lane',c='The lane looking down to the playhouse, and back again from it. Below, the tea shop, and the turning by the red wall.'),
'a_streets2':dict(b='tar3',up=1,rows=[(4.4,[('t3','twelve',(.002,.355,.492,.645),7.5,50,50),('t4','twelve',(.508,.355,.998,.645),0,50,50)]),(4.5,[('t5','twelve',(.002,.679,.492,.971),7.5,50,50),('t6','twelve',(.508,.679,.998,.971),0,50,50)])],t='Twelve Blocks',c='One cab, a surgeon’s, the steam rooms on the corner, and a bay window that shows the same clock from both sides.'),
'a_cicada':dict(b='salt3',mul=1,rows=[(5.6,[('c1','cb',(.0145,.0905,.4915,.493),7.4,50,50),('c2','ce',(.0145,.071,.985,.712),0,50,50)]),(3.1,[('c3','ce',(.0145,.757,.327,.964),4.9,50,50),('c4','ce',(.345,.757,.654,.964),4.9,50,50),('c5','ce',(.673,.757,.984,.964),0,50,50)])],t='The Maker’s Drawings',c='The body as it was built, and the four eyes that were offered: honeycomb, shutter, tide and lantern lens. Below, three ways to drive the wings.'),
'a_warden':dict(b='tar2',rows=[(5.9,[('w8','w8',F,10.4,50,40),('w0','pa',(.02,.112,.488,.86),0,50,50)]),(3.0,[('w1','pa',(.508,.112,.976,.86),4.9,50,42),('w3','w3',F,5.33,50,50),('wg','w8',(.62,.28,.95,.72),0,40,50)])],t='Warden, Street Pattern',c='Built for guard duty on Kettle Mile. It has never been in the water, and the joints would not survive it.'),
'a_oakum':dict(b='tar1',up=1,rows=[(5.6,[('o3','e13',(.002,.504,.488,.998),9.9,38,50),('ow','stand',(.38,.04,.62,.99),0,50,20)]),(3.3,[('o2','e13',(.502,.002,.998,.496),5.6,50,60),('o1','e13',(.002,.002,.488,.496),0,42,42),('o4','e13',(.502,.504,.998,.998),3.8,22,50)])],t='Oakum, Worn',c='The helmet shut, the collar, the whole suit standing, and the cuff on the hand that does the climbing.'),
'a_guns':dict(b='tar3',rows=[(5.2,[('r1','rev',(.005,.0,.0,.0),0,50,50),('p','p58',(.38,.2,.93,.80),4.6,60,60)]),(3.7,[('b1','bl',(.0,.255,.67,.70),6.1,50,50),('m1','me',(.02,.27,.59,.60),4.3,60,50),('ca','c385',(.42,.22,.93,.83),0,70,50)])],t='Arms',c='The seven-shot steam revolver, the Black Lacquer, two of the long blades, one blade mended in gold, and the Capstan.'),
}
SP['a_guns']['rows'][0][1][0]=('r1','rev',(.505,.52,.995,.995),0,52,45)
CSS="""@font-face{font-family:g;src:url(../../book/fonts/goudy-bookletter-1911-latin-400-normal.woff2)}@font-face{font-family:i;src:url(../../book/fonts/eb-garamond-latin-400-italic.woff2)}
*{box-sizing:border-box;margin:0}body{width:1500px;height:1000px;position:relative;overflow:hidden}.bd{position:absolute;inset:0;width:1500px;height:1000px}.p{position:absolute;background-size:cover}h2{position:absolute;font:400 39px/1 g;letter-spacing:-.008em}p{position:absolute;font:19.5px/25px i}"""
def page(n,s):
    up=s.get('up');H=sum(r[0] for r in s['rows'])+.07*(len(s['rows'])-1);y=10-H if up else 0;h=''
    for rh,ps in s['rows']:
        fr=15-sum(p[3] for p in ps)-.07*(len(ps)-1)
        # a picture edge never falls beside the fold: 7.5 means exactly on it
        x=0
        for nm,k,b,w,fx,fy in ps:
            w=w or fr;h+=f'<div class="p" style="left:{x*100}px;top:{y*100}px;width:{w*100}px;height:{rh*100}px;background-image:url({cut(nm,k,b)});background-position:{fx}% {fy}%;{"mix-blend-mode:multiply;" if s.get("mul") else ""}{"background-size:contain;background-repeat:no-repeat;" if s.get("mul") else ""}"></div>';x+=w+.07
        y+=rh+.07
    ty=(.36 if up else H+.30);col='#ece7da' if s['b'][0]=='t' else '#16110c'
    h+=f'<h2 style="left:55px;top:{ty*100}px;color:{col}">{s["t"]}</h2><p style="left:810px;width:600px;top:{ty*100-6}px;color:{col}">{s["c"]}</p>'
    os.makedirs('html',exist_ok=True);open(f'html/{n}.html','w').write(f'<meta charset=utf8><style>{CSS}</style><img class=bd src="../../../book/PL/board/{s["b"]}.jpg">'.replace('../../book/fonts','../../../book/fonts')+h.replace('../game/','../'))
W=sys.argv[1:] or list(SP)
for n in W: page(n,SP[n])
pr=[subprocess.Popen(['node','../cut/shot.js',f'html/{n}.html',f'../prints/{n}.png','1500','1000','3'],env=dict(os.environ,NODE_PATH='/opt/node22/lib/node_modules')) for n in W]
[p.wait() for p in pr]
o=Image.new('RGB',(2000,(len(W)+1)//2*670))
for i,n in enumerate(W): o.paste(Image.open(f'../prints/{n}.png').convert('RGB').resize((990,660)),((i%2)*1000,(i//2)*670))
o.save('/tmp/ga.jpg',quality=88)
