# Blender 5.3, run from repository root
import bpy as b, mathutils as mu, struct,sys
from math import *
from pathlib import Path
V=mu.Vector
D=Path('Docs/Brass/Bench').resolve()
tmp=Path('Saved/BenchUnity').resolve()
s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True
s.render.resolution_x=1000;s.render.resolution_y=620;s.render.resolution_percentage=180
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
s.world.use_nodes=True
s.world.node_tree.nodes.get("Background").inputs[0].default_value=(.11,.17,.23,1)
s.view_settings.look='AgX - Medium High Contrast'
mats=[]
for i,rgb in enumerate([(0.72,.36,.095),(.025,.16,.16),(.07,.09,.11),(.57,.6,.62),(.63,.095,.03),(.83,.68,.4),(.028,.045,.052)]):
 m=b.data.materials.new('Enamel'+str(i));m.use_nodes=True
 m.diffuse_color=(*rgb,1)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color
 p.inputs['Metallic'].default_value=.66 if i in (0,2,3) else .19
 if i!=6:
  nodes=m.node_tree.nodes;connect=m.node_tree.links.new
  noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=95
  noise.inputs['Detail'].default_value=3
  bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.012
  connect(noise.outputs['Fac'],bump.inputs['Height']);connect(bump.outputs['Normal'],p.inputs['Normal'])
  ramp=nodes.new('ShaderNodeValToRGB')
  for j,fac in enumerate([.41,1.12]):ramp.color_ramp.elements[j].color=(*(v*fac for v in rgb),1)
  connect(noise.outputs['Fac'],ramp.inputs[0]);connect(ramp.outputs[0],p.inputs['Base Color'])
 p.inputs['Roughness'].default_value=.32 if i!=6 else .77;mats.append(m)
def finish(i,bevel=.027):
 o=b.context.object;o.data.materials.append(mats[i])
 if bevel:
  mod=o.modifiers.new('Rolled edge','BEVEL');mod.width=bevel;mod.segments=3
 return o
def cube(p,d,i=1,a=0):
 b.ops.mesh.primitive_cube_add(size=1,location=p)
 o=b.context.object
 for v in o.data.vertices:v.co=V([x*y for x,y in zip(v.co,d)])
 o.rotation_euler.y=a
 return finish(i)
def orb(p,d,i):
 b.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=p)
 o=finish(i,0);o.scale=d
 for f in o.data.polygons:f.use_smooth=True
 return o
def rod(p,q,r,i=3,n=40):
 a=V(q)-V(p)
 b.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=a.length,location=(V(q)+V(p))/2)
 o=finish(i,min(r*.17,.025));o.rotation_euler=a.to_track_quat('Z','Y').to_euler()
 return o
def disc(x,y,z,r,l,i=0,n=48):return rod((x,y-l/2,z),(x,y+l/2,z),r,i,n)
def hoop(x,y,z,r,w,i=0):
 b.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=w,major_segments=64,minor_segments=10,location=(x,y,z),rotation=(pi/2,0,0));finish(i,0)
def hub(x,y,z,r):
 disc(x,y,z,r,.16,0);disc(x,y-.1,z,r*.62,.09,2,6);disc(x,y-.16,z,r*.31,.06,3)
 if r>=.19:
  for j in range(6):
   a=j*pi/3+pi/6;disc(x+.812*r*cos(a),y-.086,z+.812*r*sin(a),r*.075,.035,3,8)
def gear(x,y,z,N,phase=0,col=0):
 # 20 degree involute, module .13. Root fillets omitted.
 R=.065*N;B=R*cos(radians(20));ra=R+.13;rf=R-.1625
 def flank(r):
  a=acos(min(1,B/r));return pi/(2*N)+tan(radians(20))-radians(20)-tan(a)+a-.006
 pts=[]
 for j in range(N):
  a=phase+tau*j/N
  for sign in [-1,1]:
   rs=[rf]+[max(B,rf)+(ra-max(B,rf))*i/5 for i in range(6)]
   if sign>0:rs.reverse()
   for r in rs:
    u=a+sign*flank(r);pts.append((x+r*cos(u),z+r*sin(u)))
 n=len(pts);verts=[(a,Y,c) for Y in [y-.16,y+.16] for a,c in pts]
 faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(j,j+n,(j+1)%n+n,(j+1)%n) for j in range(n)]
 me=b.data.meshes.new('Involute');me.from_pydata(verts,[],faces);me.update()
 o=b.data.objects.new('Wheel',me);s.collection.objects.link(o);b.context.view_layer.objects.active=o;finish(col,.008)
 disc(x,y-.17,z,R*.77,.04,1);hoop(x,y-.2,z,R*.74,.029);hub(x,y-.23,z,.24)
 for j in range(6):
  a=phase+tau*j/6;cube((x+R*.46*cos(a),y-.21,z+R*.46*sin(a)),(R*.59,.08,.1),col,-a)
 for j in range(6):
  a=phase+tau*(j+.5)/6
  disc(x+R*.51*cos(a),y-.202,z+R*.51*sin(a),R*.124,.041,2)
  hoop(x+R*.51*cos(a),y-.225,z+R*.51*sin(a),R*.129,.013)
 disc(x+R*.61*cos(phase),y-.275,z+R*.61*sin(phase),.08,.055,4)
def ram(x,z,L=2,stub=True):
 rod((x,0,z),(x+L,0,z),.43,1)
 for u in [x,x+.18,x+L-.18,x+L]:
  rod((u-.055,0,z),(u+.055,0,z),.49,0)
 for h in [-.32,.32]:rod((x,-.36,z+h),(x+L,-.36,z+h),.042)
 if not stub:return
 rod((x+L,0,z),(x+L+1.34,0,z),.16)
 hub(x+L+1.34,-.07,z,.25)
def wheel(x,y,z,r):
 hoop(x,y,z,r,.105,2);hoop(x,y-.065,z,r-.08,.06)
 for j in range(5):
  a=tau*j/5;rod((x,y,z),(x+r*cos(a),y,z+r*sin(a)),.046,0)
 hub(x,y-.09,z,.19)
def model(k):
 if k in (0,1):
  a=k*pi/6;gear(-.78,0,0,24,a);gear(1.56,0,0,12,pi/12-2*a,3)
 if k==2:
  ram(-2.25,.48,2.55);ram(-1.82,-.68,1.45)
  for h in [.48,-.68]:
   rod((-2.48,0,h),(-1.8,0,h),.09,0)
  rod((-2.48,0,-.68),(-2.48,0,.48),.09,4)
 if k==3:
  for z in [-.56,.56]:rod((-2,0,z),(2,0,z),.085)
  for x in [-2,2]:cube((x,0,0),(.22,.72,1.6));hub(x,-.4,0,.24)
  rod((-2,0,0),(2,0,0),.12,2)
  curve=b.data.curves.new('Helix','CURVE');curve.dimensions='3D';curve.bevel_depth=.028;curve.bevel_resolution=2
  helix=curve.splines.new('POLY');helix.points.add(912)
  for j,p in enumerate(helix.points):p.co=(-1.9+j/240,.131*cos(tau*j/24),.131*sin(tau*j/24),1)
  o=b.data.objects.new("Thread",curve);s.collection.objects.link(o);curve.materials.append(mats[3])
  b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o;b.ops.object.convert(target='MESH')
  cube((.58,0,0),(.7,.65,1.47),0);hub(.58,-.36,0,.22)
  rod((-2.9,0,0),(-2.1,0,0),.52,4)
 if k in [4,5]:
  cube((0,0,-1.23),(5.55,1.15,.22),2)
  ram(-2.44,0,1.13,False)
  a=[.5,2.6][k-4];x=1.56+.63*cos(a);z=.63*sin(a)
  wheel(1.56,0,0,1.13)
  cube((1.56,.4,-.55),(.32,.27,1.25),1)
  disc(1.56,.31,0,.15,.57)
  cube((-.59,0,-.28),(1.46,.4,.13),2)
  u=x-sqrt(2.15**2-z*z)
  cube((u,0,0),(.28,.4,.43),0)
  rod((-1.35,0,0),(u,0,0),.095)
  disc(u,-.2,0,.145,.6);disc(x,-.2,z,.13,.6)
  rod((u,-.45,0),(x,-.45,z),.105,4)
  for X,Z in [(u,0),(x,z)]:hub(X,-.53,Z,.17)
  cube((-1.9,0,-.81),(.8,.55,.64));cube((-1.9,0,.6),(.88,.68,.25),4)
 if k==6:
  cube((0,0,-1.12),(4,1.1,.32));gear(-.79,0,-.1,12)
  disc(.86,0,-.22,.69,.38,4);hub(.86,-.24,-.1,.19)
  rod((.86,0,.5),(.86,0,1.36),.075);disc(.86,0,.58,.11,.25,2)
  cube((.86,.32,-.51),(.25,.19,1),2);disc(.86,.2,-.1,.13,.4)
  cube((.86,0,1.39),(1.05,.65,.11),0)
 if k==7:
  orb((0,0,0),(1.12,.61,.71),1);hoop(0,-.5,0,.48,.065);gear(0,-.62,0,10)
  for a in [-1,1]:
   for y in [-.35,.35]:
    p=(a*.77,y,0);q=(a*1.45,y,.44);r=(a*2,y,-.85)
    rod(p,q,.085,0);rod(q,r,.063);hub(q[0],y-.06,q[2],.16);orb(r,(.22,.17,.09),2)
   orb((a*.3,-.42,.59),(.18,.18,.18),4)
 if k==8:
  orb((-.34,0,-.14),(1,.48,.57),1)
  for x in [-.66,-.25]:
   rod((x,0,-1.18),(x,0,-.44),.055,0);cube((x,0,-1.2),(.48,.31,.08),2)
  rod((.32,0,.12),(.65,0,.93),.118,0);hub(.34,-.22,.14,.24)
  orb((.78,0,1),(.45,.33,.31),1);disc(.86,-.3,1.08,.095,.1,4)
  rod((1,0,1),(2,0,.88),.07,0)
  for j in range(7):disc(-1.15+j*.15,-.493,-.25+j*.085,.033,.032,0)
  for j in range(5):orb((-.91+j*.15,-.38,-.3+j*.09),(.81,.105,.108),0 if j%2 else 3)

 if k==9:
  for a in [pi,.7]:
   for j in range(4):
    p=lambda d:(d*cos(a),0,d*sin(a))
    rod(p(.34+j*.4),p(.75+j*.4),.52-j*.046,1)
    rod(p(.34+j*.4),p(.41+j*.4),.54-j*.046,0)
   rod(p(0),p(.6),.26,2)
  hub(0,-.35,0,.46)
 if k==10:
  orb((0,0,.48),(.89,.48,.79),1);hub(0,-.45,.55,.35)
  orb((0,0,1.43),(.48,.42,.51),0);orb((0,-.28,1.46),(.41,.24,.22),2)
  for j in range(5):disc((j-2)*.067,-.415,1.23,.025,.08,2)
  for j in range(3):cube((0,0,-.14-j*.18),(1.32-j*.1,.8,.16),0 if j==2 else 2)
  for a in [-1,1]:
   for z in [-1.82,-1.45,-.98,-.65]:
    x=(.45 if z<-1.3 else .38)*a
    rod((x,0,z),(x,0,z+.056),.377,0)
   for z in [-.55,-.29,.21,.49]:
    x=(1.28 if z<0 else 1.1)*a
    rod((x,0,z),(x,0,z+.054),.356,0)
   disc(.18*a,-.505,1.47,.085,.06,4)
   orb((.93*a,0,.85),(.49,.53,.44),0)
   for x,z,r in [(1.1,.35,.31),(1.28,-.36,.33),(.38,-.86,.33),(.45,-1.62,.34)]:
    rod(((x-.05)*a,0,z+.35),((x+.05)*a,0,z-.35),r,1)
    hub(x*a,-r,z-.28,.155)
   cube((.46*a,-.14,-2.04),(.73,1,.27),2);orb((1.33*a,0,-.9),(.29,.36,.32),2)
 if k==11:
  rod((-2.7,0,0),(-1.41,0,0),.14,2)
  for j in range(10):rod((-2.68+j*.118,0,0),(-2.65+j*.118,0,0),.15,0)
  orb((-2.78,0,0),(.22,.2,.2),0);hoop(-2,0,0,.65,.057)
  rod((-1.4,0,-.72),(-1.4,0,.72),.09,0)
  verts=[(x,y,z) for y in [-.073,.073] for x,z in [(-1.4,-.22),(1.96,-.14),(2.84,0),(1.96,.14),(-1.4,.22)]]
  me=b.data.meshes.new("Foil");me.from_pydata(verts,[],[tuple(range(5)),tuple(range(9,4,-1))]+[(j,j+5,(j+1)%5+5,(j+1)%5) for j in range(5)])
  o=b.data.objects.new("Foil",me);s.collection.objects.link(o);b.context.view_layer.objects.active=o;finish(3,.04)
  rod((-1.4,-.065,0),(2.25,-.065,0),.033,0)
  hub(-1.4,-.1,0,.21)
 if k==12:
  cube((-1.7,0,-.15),(1.8,.4,.49),1,-.24);cube((-2.58,0,-.37),(.14,.52,.71),0,-.24)
  cube((-.48,0,.11),(1.26,.59,.7),2);hub(-.43,-.35,.14,.36)
  cube((-.85,0,-.49),(.33,.4,.78),1,.36)
  for h in [.03,.4]:
   rod((0,0,h),(2.45,0,h),.165,3)
   for x in [.27,1.74,2.38]:rod((x,0,h),(x+.11,0,h),.2,0)
  cube((.93,0,-.17),(1.47,.52,.29),1);hub(.8,-.25,-.17,.13)
  rod((-.85,0,.65),(.69,0,.65),.125,0);orb((-.87,0,.65),(.1,.19,.19),4)
 if k==13:
  for a in [-1,1]:
   cube((0,.62*a,0),(4.86,.14,.17),1)
   disc(a*1.78,0,-.31,.095,2.54,3);hub(a*1.78,0,-.31,.29)
   for t in [-1,1]:
    wheel(a*1.78,t*1.12,-.31,.71)
    for j in range(3):cube((a*1.78,t*.68,-.16+j*.06),(1.6-j*.2,.16,.05),0)
  cube((1,0,.29),(.86,1.26,.77),4)
  rod((-1.78,0,-.31),(1,0,.05),.11,3)
  for j in range(6):cube((.68+.13*j,0,.72),(.068,1.06,.105),0)
 if k==14:
  orb((0,0,0),(2.51,.46,.48),1)
  for h in [-.23,1]:
   orb((.56,0,h),(.68,3.75,.101),5)
  for y in [-.67,.67]:rod((.56,0,0),(.56,y,1),.052,2)
  for y in [-3,-1,1,3]:
   for x in [.25,.85]:rod((x,y,-.23),(x,y,1),.039,0)
  for y in [-3,3]:
   for z in [-.23,1]:rod((.52,y,z),(.52,y/3,.77-z),.012,2)
  orb((-1.94,0,.32),(.49,.073,.62),4);orb((-1.98,0,.07),(.56,1.33,.068),5)
  rod((1.7,0,0),(2.51,0,0),.38,0);orb((2.56,0,0),(.085,.13,1.24),2)
  orb((2.66,0,0),(.18,.2,.2),4)
 if k==15:
  orb((0,0,.43),(2.95,1,1.06),5)
  for x in [-2,-1,0,1,2]:
   r=sqrt(1-(x/2.95)**2)
   rod((x-.044,0,.43),(x+.044,0,.43),1.075*r,0)
  for j in range(-3,4):
   x=j*.5;rod((x,-.23,.05),(x*.58,-.33,-.92),.018,2)
  for a in [-1,1]:
   rod((1.5*a,0,0),(.85*a,0,-1),.052,2)
  cube((0,0,-1.13),(2.28,.79,.56));orb((-2.48,0,.43),(.47,.12,1.02),4)
  for x in range(-3,4):disc(x*.28,-.449,-1.08,.074,.04,2)
  for x in range(-3,4):disc(x*.28,-.41,-1.08,.094,.07)
  rod((-1.54,0,-1.14),(-1,0,-1.14),.11);orb((-1.54,0,-1.14),(.07,.11,.63),0)
from array import array
D.mkdir(exist_ok=True)
for k in range(16):
 b.ops.object.select_all(action='SELECT');b.ops.object.delete()
 model(k);b.context.view_layer.update()
 v=V((7,-12,6) if k in [13,14] else (3,-13,4.5))
 rot=(-v).to_track_quat('-Z','Y')
 pts=[rot.inverted()@(o.matrix_world@p.co) for o in s.objects for p in o.data.vertices]
 lo,hi=[V([fn(p[i] for p in pts) for i in range(3)]) for fn in [min,max]]
 target=rot@((hi+lo)/2);width=max(hi.x-lo.x,(hi.y-lo.y)/.62)*1.14
 cube((0,0,min((rot@p).z for p in pts)-.16),(100,100,.2),6)
 b.ops.object.camera_add(location=target+v,rotation=rot.to_euler());cam=b.context.object;s.camera=cam
 cam.data.type='ORTHO';cam.data.ortho_scale=width
 for pos,power,size in [((-4,-5,6),730,4),((4,-3,2),220,3),((1,4,5),1100,3)]:
  b.ops.object.light_add(type='AREA',location=pos,rotation=(-V(pos)).to_track_quat('-Z','Y').to_euler())
  light=b.context.object.data;light.energy=power;light.shape='DISK';light.size=size
 dg=b.context.evaluated_depsgraph_get();objs=[o for o in s.objects if o.type=='MESH']
 with (tmp/f'{k:02}.bin').open('wb') as f:
  f.write(struct.pack('<7fi',*cam.location,*target,width,len(objs)))
  for o in objs:
   e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles()
   f.write(struct.pack('<3fi',*o.active_material.diffuse_color[:3],len(m.loop_triangles)))
   a=array('f');M=o.matrix_world;N=M.to_3x3().inverted().transposed()
   coords=[M@p.co for p in m.vertices];norms=[(N@n.vector).normalized() for n in m.corner_normals]
   for tri in m.loop_triangles:
    for l in tri.loops:a.extend(coords[m.loops[l].vertex_index]);a.extend(norms[l])
   a.tofile(f);e.to_mesh_clear()
 s.render.filepath=str(D/f'B{k:02}.jpg');b.ops.render.render(write_still=True)
