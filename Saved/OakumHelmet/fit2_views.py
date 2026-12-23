"""Round 2 fit stills: blender -b work/Helmet_fit2.blend -P fit2_views.py -- <out_dir> work/face.json
Every still is named for what it shows. Eevee; the scene's own studio lights; cm units."""
import bpy,sys,math,os,json
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];out=a[0];F=json.load(open(a[1]));os.makedirs(out,exist_ok=True)
s=bpy.context.scene
def props(**kw):
    for k,v in kw.items():
        if k in s.keys():s[k]=v
props(Helmet=True,**{'Lower piece':True,'Eye mask':False,'Long coat':False})
s.frame_set(s.frame_start)
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=16;s.render.film_transparent=False
s.render.resolution_x=s.render.resolution_y=768;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
def lc_find(lc,name):
    if lc.collection.name==name:return lc
    for c in lc.children:
        r=lc_find(c,name)
        if r:return r
VL=bpy.context.view_layer.layer_collection
def excl(part,flag):
    for c in bpy.data.collections:
        if part in c.name:
            l=lc_find(VL,c.name)
            if l:l.exclude=flag
ours=[o for o in bpy.data.collections['Helmet T1'].all_objects if o.type=='MESH']
cam_d=bpy.data.cameras.new('R2');cam_d.clip_start=1.;cam_d.clip_end=100000.;cam=bpy.data.objects.new('R2',cam_d);s.collection.objects.link(cam);s.camera=cam
eye=Vector(((F['eye_L'][0]+F['eye_R'][0])/2,(F['eye_L'][1]+F['eye_R'][1])/2,(F['eye_L'][2]+F['eye_R'][2])/2))
headc=Vector((eye.x,-1.5,163.));mouth=Vector((eye.x,-11.,156.5))
def shot(name,target,az,el,scale=None,lens=None,dist=None,clip=None):
    d=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),0))*math.cos(math.radians(el));d.z=math.sin(math.radians(el))
    if lens:cam_d.type='PERSP';cam_d.lens=lens;D=dist
    else:cam_d.type='ORTHO';cam_d.ortho_scale=scale;D=300.
    cam.location=target+d*D;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam_d.clip_start=clip if clip else 1.
    s.render.filepath=os.path.join(out,name+'.png');bpy.ops.render.render(write_still=True)
ghost=bpy.data.materials.new('Ghost 30');ghost.use_nodes=True;b=ghost.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=(.55,.75,1.,1);b.inputs['Alpha'].default_value=.28
try:ghost.surface_render_method='BLENDED'
except Exception:ghost.blend_method='BLEND'
def ghosted(objs,on):
    for o in objs:
        for sl in o.material_slots:
            sl.link='OBJECT' if on else 'DATA'
            if on:sl.material=ghost
codex=[o for c in bpy.data.collections if 'Clockwork helmet' in c.name for o in c.all_objects if o and o.type=='MESH']
# worn: front, side, three-quarter, back three-quarter; head and shoulders
for nm,az,el in (('01_worn_front',0,3),('02_worn_side_right',270,2),('03_worn_three_quarter_left',40,5),('04_worn_back_three_quarter',145,8)):
    shot(nm,headc+Vector((0,0,-6)),az,el,scale=62.)
# close-ups
shot('05_eyeline_closeup',eye,0,0,scale=15.)
shot('06_mouth_closeup',mouth,0,-4,scale=13.)
shot('07_eyeline_side',eye+Vector((0,-2,0)),270,0,scale=18.)
# ghosted head through the shell, then Codex's helmet from the same cameras
ghosted(ours,True)
shot('08_ghost_front',headc,0,2,scale=34.);shot('09_ghost_side',headc,270,1,scale=34.)
shot('10_ghost_eyeline',eye,0,0,scale=15.);shot('11_ghost_mouth',mouth,0,-4,scale=13.)
ghosted(ours,False)
excl('Helmet T1',True);excl('Clockwork helmet',False);bpy.context.view_layer.update()
shot('12_codex_front',headc,0,2,scale=34.);shot('13_codex_side',headc,270,1,scale=34.)
ghosted(codex,True);shot('14_codex_ghost_front',headc,0,2,scale=34.);shot('15_codex_ghost_side',headc,270,1,scale=34.);ghosted(codex,False)
excl('Clockwork helmet',True);excl('Helmet T1',False);bpy.context.view_layer.update()
# cushions and neck support: below/behind with the head ghosted, section cut, inside view, with/without the brace
head=[o for o in bpy.data.objects if 'Seed3D' in o.name]
ghosted(head,True);shot('16_below_behind_head_ghosted',headc,155,-35,scale=36.);ghosted(head,False)
shot('17_section_cut_mid',headc,270,0,scale=34.,clip=300.)              # camera 300 cm out on -X: clips at the mid plane
body=[o for o in bpy.data.objects if o.type=='MESH' and o not in ours and not any(k in o.name for k in ('Padded','Fitted','Skived','Welt','Quilt','Crown','Nape'))]
hid=[(o,o.hide_render) for o in body];[setattr(o,'hide_render',True) for o in body]
shot('18_inside_looking_up',headc+Vector((0,0,4)),0,-89,scale=30.)
for o,h in hid:o.hide_render=h
shot('19_back_three_quarter_with_neck_support',headc,150,10,scale=36.)
excl('Neck support',True);shot('20_back_three_quarter_without_neck_support',headc,150,10,scale=36.);excl('Neck support',False)
# long coat on and game-camera distance
props(**{'Long coat':True});s.frame_set(s.frame_start)
shot('21_coat_front',headc+Vector((0,0,-8)),0,3,scale=70.);shot('22_coat_side',headc+Vector((0,0,-8)),270,2,scale=70.)
shot('23_game_cam_front_three_quarter',headc+Vector((0,0,-25)),30,8,lens=50.,dist=260.)
shot('24_game_cam_back_three_quarter',headc+Vector((0,0,-25)),160,10,lens=50.,dist=260.)
print('VIEWS done')
