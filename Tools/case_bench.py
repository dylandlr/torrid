# Heights and radii of the lathe profiles. The last column is the material below each turn.
profiles={
'Flask':[(0,.72,0),(.04,.89,1),(.12,.96,0),(.53,.96,0),(.61,.91,0),(.69,.6,0),(.73,.35,0),(.84,.35,0),(.85,.44,1),(.91,.44,1),(.92,.31,1),(1,.30,2)],
'BellJar':[(0,.91,1),(.046,1,1),(.09,.93,1),(.69,.93,0),(.76,.82,0),(.78,.97,1),(.82,.97,1),(.94,.37,2),(.97,.27,1),(1,.22,1)],
'Cask':[(0,.83,1),(.071,.88,1),(.27,.97,0),(.329,.99,1),(.69,.99,0),(.749,.97,1),(.934,.88,0),(1,.84,1)],
'Pear':[(0,.39,0),(.12,.84,0),(.34,1,0),(.58,.79,0),(.81,.48,0),(.96,.32,0),(1,.16,0)],
'Loaf':[(0,.72,0),(.16,.93,2),(.4,1,0),(.75,.83,0),(.94,.45,2),(1,.23,0)],
'Taper':[(0,.83,1),(.046,1,1),(.095,.59,1),(.19,.51,1),(.23,.94,1),(.28,.94,1),(.298,.69,1),(.956,.69,0),(1,.5,0)],
'Roll':[(0,.91,0),(.048,1,0),(.91,1,0),(.986,.94,0),(1,.48,1),(1,.29,2)],
'Broad':[(0,.69,1),(.064,.78,1),(.21,.94,0),(.55,1,0),(.695,.918,0),(.783,.57,0),(.849,.47,0),(.914,.59,1),(.94,.4,1),(1,.4,2)]
}
import bpy,math,json
from math import pi,sin,cos
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
dst=R/'Art/Cases'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=12
sc.render.resolution_percentage=100;sc.render.resolution_x=1240;sc.render.resolution_y=690
sc.render.threads_mode='FIXED';sc.render.threads=4
sc.world=bpy.data.worlds.new('Noon outside');sc.world.color=(.26,.25,.24)
def look(o,at):o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(.84,-3.35,1.17))
sc.camera=bpy.context.object;sc.camera.data.lens=55;look(sc.camera,(0,0,.486))
for loc,power,scale,tint in [((-1,-1.9,2.12),105,1.45,(1,.87,.69)),((1.4,-.55,1.24),40,.64,(.71,.86,1))]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    l=bpy.context.object;l.data.energy=power;l.data.size=scale;l.data.color=tint;look(l,(0,0,.44))
controls=[]
def mat(name,tint,texture='Oxide',metal=.07):
    m=bpy.data.materials.new(name);m.use_nodes=True
    g=m.node_tree;bs=g.nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=.36 if texture=='Oxide' else .56
    def node(kind,x,y):
        n=g.nodes.new(kind);n.location=(x,y);return n
    tex=node('ShaderNodeTexImage',-850,240)
    tex.image=bpy.data.images.load(str(R/f'Art/Sirocco/T_Dust_{texture}_B.png'),check_existing=True)
    tex.image.pack();tex.projection='BOX';tex.projection_blend=.17
    coord=node('ShaderNodeTexCoord',-1110,240)
    g.links.new(coord.outputs['Generated'],tex.inputs[0])
    # Overlay just enough grain to preserve the guild dye and gilt.
    mix=node('ShaderNodeMixRGB',-370,260);mix.blend_type='OVERLAY'
    mix.inputs[1].default_value=(*tint,1)
    g.links.new(tex.outputs['Color'],mix.inputs[2])
    g.links.new(mix.outputs[0],bs.inputs['Base Color'])
    controls.append(mix.inputs[0])
    bump=node('ShaderNodeBump',-370,-45)
    bump.inputs['Strength'].default_value=.14;bump.inputs['Distance'].default_value=.004
    g.links.new(tex.outputs[0],bump.inputs['Height']);g.links.new(bump.outputs[0],bs.inputs['Normal'])
    return m
pat=mat('Verdigris',(.034,.21,.173));rus=mat('Oxblood',(.39,.057,.019))
blue=mat('Ink',(.037,.086,.157));gold=mat('Spun brass',(.746,.39,.093),'Oxide',.75)
wax=mat('Wax',(.88,.56,.29),'Sail');cherry=mat('Cedar',(.28,.094,.033),'Cedar')
peel=mat('Skin',(.38,.35,.045),'Lime');black=mat('Iron',(.044,.036,.027),'Oxide',.65)
cloth=mat('Cloth',(.13,.282,.254),'Damask')
def box(x,y,z,w,d,h,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=bpy.context.object
    for v in o.data.vertices:v.co=Vector((v.co.x*w,v.co.y*d,v.co.z*h))
    mod=o.modifiers.new('Rubbed edges','BEVEL');mod.width=.004;mod.segments=3
    o.data.materials.append(m)
box(0,.218,.45,3,.036,1.9,blue)
for z in [0,.491]:
    box(0,0,z,2.6,.42,.047,cherry);box(0,-.211,z,2.6,.013,.012,gold)
def turn(name,x,z,h,r,mats):
    shape=profiles[name]
    v=[];f=[];ids=[];N=24
    for i,(u,w,k) in enumerate(shape):
        for j in range(N):
            a=2*pi*j/N;v.append((r*w*cos(a),r*w*sin(a),h*u))
            if i:
                a=(i-1)*N+j;b=(i-1)*N+(j+1)%N
                f.append((a,b,b+N,a+N));ids.append(k)
    f.extend([tuple(reversed(range(N))),tuple(range(len(v)-N,len(v)))]);ids.extend([0,k])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update()
    ob=bpy.data.objects.new(name,mesh);sc.collection.objects.link(ob);ob.location=(x,0,z+.0235)
    for m in mats:mesh.materials.append(m)
    for p,k in zip(mesh.polygons,ids):
        p.material_index=k;p.use_smooth=len(p.vertices)==4
    mod=ob.modifiers.new('Rolled edge','BEVEL');mod.width=.0015;mod.segments=2
for i,(n,m,h,r) in enumerate([('Flask',rus,.38,.085),('Flask',pat,.31,.076),('Broad',blue,.325,.092),('BellJar',pat,.28,.111),('BellJar',rus,.346,.11),('Flask',blue,.39,.082),('Taper',wax,.38,.06),('Taper',wax,.31,.06),('Taper',wax,.266,.06)]):
    turn(n,(-.93+i*.24) if i<6 else .49+(i-6)*.159,.491,h,r,[m,gold,cherry])
for i in range(3):turn('Cask',-.805+.27*i,0,.35+.038*i,.126,[cherry,black,gold])
for i in range(3):turn('Roll',.03+.144*i,0,.322+.04*i,.063,[cloth if i%2==0 else rus,gold,black])
for i in range(3):turn('Pear' if i%2==0 else 'Loaf',.51+i*.156,0,.164 if i%2==0 else .115,.077,[peel if i%2==0 else cherry,gold,wax])
lines=['// Shop lathe stations exported by Tools/case_bench.py. Height, radius and finish.']
for name,shape in profiles.items():
    lines.append('static constexpr FTurn '+name+'[]={'+','.join('{%.5f,%.5f,%d}'%e for e in shape)+'};')
(dst/'ShopProfiles.inl').write_text('\n'.join(lines)+'\n')
for name,power in [('Heavy',.86),('Light',.29)]:
    for s in controls:s.default_value=power
    sc.render.filepath=str(R/f'Saved/Studio/frames/Blender/Mercer_{name}.png')
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dst/'Mercer.blend'),compress=True)
