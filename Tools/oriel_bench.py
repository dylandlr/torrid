"""Eight miniature rooms and an independent layer of pleated drapes and working lamps.
Run in Blender with ORIEL_PROOF=1 for a quick study. Final plates are 1024px each.
"""
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector
import bpy,os,random
R=Path(__file__).resolve().parents[1]
A=R/'Art/Oriel'
D=R/'Saved/Studio/frames/Blender'
proof='ORIEL_PROOF' in os.environ
for p in [A,D]:p.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=3 if proof else 7
s.cycles.max_bounces=3
s.cycles.use_denoising=True
s.render.resolution_percentage=100
s.render.resolution_x=s.render.resolution_y=420 if proof else 1024
s.world=bpy.data.worlds.new('Overcast alley')
s.world.color=(.16,.19,.22)
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.use_file_extension=True
def obj(data,xyz,aim=None):
    ob=bpy.data.objects.new(data.name,data)
    group.objects.link(ob);ob.location=xyz
    if aim:ob.rotation_euler=(Vector(aim)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    return ob
group=s.collection
s.camera=obj(bpy.data.cameras.new('Front elevation'),(0,-7,1.5),(0,0,1.5))
s.camera.data.type='ORTHO';s.camera.data.ortho_scale=3
def surface(name,h,rough=.48,metal=0,light=0,grain=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    rgb=tuple((v/255)**2.2 for v in bytes.fromhex(h))+(1.,)
    m.diffuse_color=rgb
    g=m.node_tree;b=g.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=rgb
    b.inputs['Metallic'].default_value=metal
    b.inputs['Roughness'].default_value=rough
    if light:
        b.inputs['Emission Color'].default_value=rgb
        b.inputs['Emission Strength'].default_value=light
    if grain:
        t=g.nodes.new('ShaderNodeTexNoise');t.location=(-770,210);t.inputs['Scale'].default_value=grain
        blend=g.nodes.new('ShaderNodeMixRGB');blend.location=(-490,210)
        blend.inputs[1].default_value=tuple(x*.44 for x in rgb)
        blend.inputs[2].default_value=rgb
        g.links.new(t.outputs['Fac'],blend.inputs[0]);g.links.new(blend.outputs[0],b.inputs['Base Color'])
        bump=g.nodes.new('ShaderNodeBump');bump.location=(-420,-170)
        bump.inputs['Distance'].default_value=.007
        g.links.new(t.outputs['Fac'],bump.inputs['Height']);g.links.new(bump.outputs[0],b.inputs['Normal'])
    return m
oak=surface('Smoked oak','603826',grain=16)
iron=surface('Black iron','282732',.32,.61)
bronze=surface('Spun brass','de9344',.31,.78,0,9)
lamp=surface('Honey opal','ffcf89',.3,.12,5)
milk=surface('Milk porcelain','ebd396',.31,.04)
ink=surface('Peacock enamel','16736d',.23,.28)
red=surface('Oxide','ad3a24',.45,.12)
pine=surface('Faded sage','527066')
wall=[surface('Lime '+h,h,grain=28) for h in ['af633c','516d63','395766','b29361','599480','9c4d35','bf8344','4f5561']]
velvet=[surface('Fold '+h,h,.66,0,0,50) for h in ['c46936','6b2837','578d83','e7c18e','236f6b','a2232c','db923d','2d464b']]
def mesh(name,vs,fs,m,xyz=(0,0,0),bev=0):
    data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.materials.append(m)
    ob=obj(data,xyz)
    if bev:
        b=ob.modifiers.new('Rolled edge','BEVEL');b.width=bev;b.segments=2
    return ob
def box(x,y,z,w,d,h,m,r=.009):
    return mesh(m.name,[(u*w*.5,v*d*.5,t*h*.5) for t in (-1,1) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]],
        [(3,2,1,0),(4,5,6,7),*[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]],m,(x,y,z),r)
def turn(x,y,z,profile,m,vertical=True):
    n=40;vs=[];fs=[]
    for h,r in profile:
        for j in range(n):
            u=2*pi*j/n
            vs.append((cos(u)*r,sin(u)*r,h) if vertical else (cos(u)*r,-h,sin(u)*r))
    for k in range(len(profile)-1):
        for j in range(n):
            a=k*n+j;b=k*n+(j+1)%n
            fs.append((a,b,b+n,a+n))
    fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
    return mesh(m.name,vs,fs,m,(x,y,z))
def disc(x,y,z,r,m):
    return turn(x,y,z,[(0,r*.97),(.008,r),(.023,r),(.032,r*.97)],m,False)
def books(x,y,z,w):
    a=0
    while a<w-.105:
        h=rng.uniform(.19,.4);d=rng.uniform(.043,.104)
        box(a+x,y,z+h/2,d-.006,.13,h,rng.choice([red,ink,oak,milk,iron,pine]))
        for t in [.047,h-.055]:box(a+x,y-.067,z+t,d-.012,.007,.009,bronze,.001)
        a+=d
def amphora(x,y,z,r,m):
    turn(x,y,z,[(h*r,w*r) for h,w in [(0,.68),(.12,.74),(.35,.7),(1,1),(1.44,.89),(1.7,.45),(2,.39),(2.06,.54),(2.14,.54)]],m)
    for h,w in [(1,1.02),(1.25,.965)]:turn(x,y,z,[(r*h,r*w),(r*(h+.066),r*w)],bronze)
def dial(x,y,z,r):
    for k,(rad,m) in enumerate([(1.12,iron),(1.065,bronze),(1,milk),(.89,ink),(.81,oak)]):disc(x,y-.034*k,z,r*rad,m)
    for k in range(24):
        u=k*pi/12
        bar=box(x+.91*r*sin(u),y-.15,z+.91*r*cos(u),.018,.016,r*(.16 if k%3==0 else .088),iron,.002)
        bar.rotation_euler.y=u
    for j in range(12):
        u=j*pi/6
        disc(x+.714*r*sin(u),y-.169,z+.714*r*cos(u),.032*r,milk)
    for u,scale in [(1.15+k*.76,.56),(-.47-k*1.41,.8)]:
        t=scale*r*.44
        bar=box(x+t*sin(u),y-.188,z+t*cos(u),.029,.022,t*2.5,milk,.004)
        bar.rotation_euler.y=u
    disc(x,y-.214,z,r*.12,bronze)
def curtain(side,w,k):
    # Gathered velvet. Each fold contracts at the brass tie and flares at the hem.
    for trim in range(3):
        vs=[];fs=[];nx=60
        for j in range(41):
            t=j/40;z=t*3.18-.09
            reach=w*(.53+abs(t-.39)**.86*1.25)
            for i in range(nx+1):
                u=i/nx if trim==0 else (.84 if trim==1 else .95)+.023*i/nx
                a=9*pi*u+t*.36
                x=side*(1.63-reach*u-.013*cos(a))
                y=-.26+.079*sin(a)+.018*sin(2*a)-trim*.006
                vs.append((x,y,z))
                if i and j:
                    n=len(vs)-1
                    fs.append((n-nx-2,n-nx-1,n,n-1))
        ob=mesh('Gilt piping' if trim else 'Tied velvet',vs,fs,bronze if trim else velvet[k])
        for poly in ob.data.polygons:poly.use_smooth=True
    box(side*(1.59-w*.27),-.367,1.16,w*.59,.04,.066,bronze)
def shade(x,z,k):
    box(x,-.17,(z+3.24)*.5,.016,.017,3.24-z,iron)
    turn(x,-.17,z,[(.05,.167),(.08,.178),(.17,.137),(.25,.052),(.35,.052)],bronze)
    turn(x,-.17,z,[(-.21,.031),(-.17,.108),(-.04,.147),(.07,.155)],lamp)
    for a,r in [(-.224,.046),(-.049,.15),(.06,.177),(.24,.08)]:
        turn(x,-.17,z,[(a,r),(a+.022,r)],iron)
    for i in [-1,0,1]:box(x+.10*i,-.31,z-.055,.012,.015,.226,bronze)
titles=['Device','Books','Mains','Registry','Dispensary','Boxes','Pitchers','Suites']
def light(x,y,z,power,rgb,size):
    ob=obj(bpy.data.lights.new('Reflected window','AREA'),(x,y,z),(0,1.2,1.34))
    ob.data.energy=power;ob.data.color=rgb;ob.data.shape='DISK';ob.data.size=size
def render(name):
    s.render.filepath=str(D/('Oriel_'+('Proof_' if proof else '')+name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('ORIEL',name,flush=True)
def layer(title):
    g=bpy.data.collections.new(title);s.collection.children.link(g)
    return g
for k,title in enumerate(titles):
    rng=random.Random(921+k)
    group=back=layer(title)
    box(0,1.39,1.5,3.2,.16,3.24,wall[k])
    for i in [-1,1]:
        x=i*(1.25-.09*(k%3))
        box(x,1.14,1.5,.18,.42,3.21,oak)
        for h in [.43,.52,2.38,2.43,2.91]:box(x,1.11,h,.26,.49,.052,bronze)
    for z in [.16,.24,2.69,2.83]:
        box(0,1.19,z,3.12,.26,.072,oak)
        box(0,1.048,z+.026,3.12,.023,.021,bronze)
    for i in range(-6,7):
        box(i*.22,1.185,.408,.212,.12,.718,oak)
    box(0,1.064,.774,3.08,.27,.065,bronze)
    if k in [0,7]:
        dial(.23 if not k else -.33,1.21,1.807,.66 if not k else .487)
        for j in [-1,0,1]:
            x=(-.889 if not k else .778)+.108*j
            box(x,1.16,1.76,.017,.034,1.73,bronze)
            disc(x,1.10,1.11+j*.165,.088,milk)
        books(-.61,.82,.79,1.)
    if k in [1,3,4,6]:
        for row in range(4):
            z=.786+row*.455
            box(0,1.052,z,2.65,.31,.053,oak)
            box(0,.884,z,2.65,.026,.013,bronze)
            if k==1 or (k==3 and row==0):
                books(-1.08,.995,z+.027,2.26)
            elif k==3:
                for j in range(-3,4):
                    x=.319*j
                    box(x,1.079,z+.216,.304,.18,.361,ink if j%2 else oak)
                    box(x,.958,z+.245,.135,.052,.064,bronze)
                    box(x,.923,z+.245,.111,.025,.043,milk)
                    disc(x,.936,z+.147,.022,iron)
            else:
                for j in range(-3,4):
                    if (j*3+row+k)%6:
                        r=rng.uniform(.071,.137) if k==4 else rng.uniform(.116,.155)
                        amphora(j*.31,1.01,z+.03,r,rng.choice([ink,red,milk,bronze,pine]))
    if k==2:
        for j in range(7):
            x=(j-3)*.334
            turn(x,1.04,0,[(.21,.099),(2.81,.099)],bronze if j%2 else ink)
            for h in [1.78+j*.091,1.27-j*.05]:
                turn(x,1.04,h,[(0,.125),(.068,.125)],iron)
        dial(.14,.81,1.57,.53)
    if k==5:
        for j in range(-3,4):
            x=j*.33
            turn(x,1.115,.71,[(0,.122),(2,.122)],bronze)
            for i in range(4):
                box(x,.978,1.1+i*.067,.056,.036,.041,iron)
        for j in [-1,1]:
            disc(.52*j,.91,1.83,.462,red);disc(.52*j,.86,1.83,.357,oak)
            disc(.52*j,.815,1.83,.241,bronze)
    group=front=layer(title+' / silk and lamp')
    for side in [-1,1]:
        if k==2 or k==3 and side>0 or k==6 and side<0:continue
        curtain(side,(.58+.108*((k+side)%4)) if k!=5 else 1.18,k)
    if k in (1,2,6):
        for i in range([4,4,7,0,0,0,3,0][k]):box(0,-.43,2.987-i*.079,3.1,.044,.058,oak)
    x=[-.48,.51,-.598,.32,-.26,0,.45,.598][k]
    z=2.16-.14*(k%4)
    if k==2:
        box(.9,-.116,1.5,.072,.117,3.1,iron)
        for h in [1.4,1.62,1.84,2.06,2.28,2.50]:box(.9,-.123,h,.131,.16,.032,bronze)
    elif k==5:
        for j in range(-4,5):
            disc(.174*j,-.30,2.18+j*j*.025,.044,lamp)
    elif k==7:
        for j in [-1,1]:shade(.63*j,2.13+.16*j,k)
    else:shade(x,z,k)
    if k in [1,3,6]:
        box(0,-.085,.242,3.16,.21,.076,oak)
        books(-.92,-.126,.281,.76)
        amphora(.49,-.127,.28,.191,ink)
    group=lights=layer(title+' / lamplight')
    light(x,-.72,z,137,(1,.57,.24),.51)
    light(-1.5,-1.67,2.8,51,(.48,.72,1),2.)
    light(.32,.27,.55,39,(1,.34,.11),.82)
    if not proof:
        if k in [0,2,5,7]:render('Study_'+title)
        front.hide_render=True;render('Back_'+str(k));front.hide_render=False
        back.hide_render=True;render('Veil_'+str(k));back.hide_render=False
    else:render(title)
    for g in [front,back,lights]:g.hide_render=True;g.hide_viewport=True
for g in [front,back,lights]:g.hide_render=False;g.hide_viewport=False
if not proof:
    s.render.filepath='//Study/'
    bpy.ops.wm.save_as_mainfile(filepath=str(A/'The Lamplit Row.blend'),compress=True)
