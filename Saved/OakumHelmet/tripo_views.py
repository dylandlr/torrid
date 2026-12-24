"""Import a Tripo GLB alone, then either:
  look   <glb> <out>                 quick 4-view Workbench renders (az 0/90/180/270) to check orientation
  search <glb> <out> <yaw0>          fit each view's camera (azimuth, elevation) to the reference silhouette, save cams.json
  final  <glb> <out> <cams.json>     1024 px Eevee renders, transparent, from frozen cameras -> out/view_{0..3}.png
Azimuth: 0 = camera at the wearer's front (-Y after yaw0), 90 = at the wearer's LEFT (+X), 180 back, 270 right."""
import bpy,sys,math,json,os
import numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];mode,glb,out=a[0],a[1],a[2];os.makedirs(out,exist_ok=True)
H=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
ms=[o for o in s.objects if o.type=='MESH']
yaw0=float(a[3]) if mode=='search' else 0.
if mode=='final':cams=json.load(open(a[3]));yaw0=cams['yaw0']
root=bpy.data.objects.new('Root',None);s.collection.objects.link(root)
for o in s.objects:
    if o.parent is None and o is not root:o.parent=root
root.rotation_euler.z=math.radians(yaw0);bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(b) for o in ms for b in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);c=(lo+hi)/2;size=max(hi-lo)
cm=bpy.data.cameras.new('C');cm.type='ORTHO';cm.ortho_scale=size*1.25
cam=bpy.data.objects.new('C',cm);s.collection.objects.link(cam);s.camera=cam
s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
def aim(az,el):
    d=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),0))*math.cos(math.radians(el));d.z=math.sin(math.radians(el))
    cam.location=c+d*size*3;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
def wb(res):
    s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='FLAT';s.display.shading.color_type='SINGLE'
    s.display.shading.single_color=(1,1,1);s.render.resolution_x=s.render.resolution_y=res
def shot(path):
    s.render.filepath=path;bpy.ops.render.render(write_still=True)
N=160
def fit(m):
    ys,xs=np.where(m);m=m[ys.min():ys.max()+1,xs.min():xs.max()+1];h,w=m.shape;k=N/max(h,w)
    nh,nw=max(1,int(h*k)),max(1,int(w*k));yi=(np.arange(nh)/k).astype(int).clip(0,h-1);xi=(np.arange(nw)/k).astype(int).clip(0,w-1)
    r=m[yi][:,xi];o=np.zeros((N,N),bool);oy,ox=(N-nh)//2,(N-nw)//2;o[oy:oy+nh,ox:ox+nw]=r;return o
def alpha(path):
    im=bpy.data.images.load(path);w,h=im.size;px=np.array(im.pixels[:]).reshape(h,w,4)[::-1];bpy.data.images.remove(im);return px[...,3]>.1
if mode=='look':
    wb(512);s.display.shading.light='STUDIO'
    for i,az in enumerate((0,90,180,270)):aim(az,5);shot(f'{out}/look_{i}.png')
elif mode=='search':
    wb(256);refs=[fit(np.load(f'{H}/reference/mask_{i}.npy')) for i in range(4)]
    seeds={0:0,1:90,2:180,3:270};best={}
    only=[int(x) for x in a[4].split(':')] if len(a)>4 else None      # optional 'view:az_min:az_max'
    for i in range(4):
        if only and i!=only[0]:continue
        cand=[]
        for daz in (range(only[1]-seeds[i],only[2]-seeds[i]+1,8) if only else (range(-40,41,10) if i in (1,3) else range(-20,21,10))):
            for el in (-10,0,10,20):cand.append((seeds[i]+daz,el))
        sc=[]
        for az,el in cand:
            aim(az,el);p=f'{out}/_s.png';shot(p);m=fit(alpha(p));sc.append(((refs[i]&m).sum()/max(1,(refs[i]|m).sum()),az,el))
        _,az0,el0=max(sc)
        for daz in (-6,-3,0,3,6):                                                   # refine
            for de in (-4,0,4):
                az,el=az0+daz,el0+de;aim(az,el);shot(f'{out}/_s.png');m=fit(alpha(f'{out}/_s.png'))
                sc.append(((refs[i]&m).sum()/max(1,(refs[i]|m).sum()),az,el))
        iou,az,el=max(sc);best[i]=dict(az=az,el=el,iou=round(float(iou),4));print('VIEW',i,best[i],flush=True)
    json.dump(dict(yaw0=yaw0,views=best),open(f'{out}/cams{"_v"+a[4].replace(":","_") if only else ""}.json','w'),indent=1)
elif mode=='final':
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=32;s.view_settings.view_transform='Standard';s.render.resolution_x=s.render.resolution_y=1024
    w=bpy.data.worlds.new('W');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[1].default_value=1.0
    for e,r in (((50,0,30),3.),((-40,0,-120),1.5),((60,0,160),2.)):
        L=bpy.data.lights.new('L','SUN');L.energy=r;lo_=bpy.data.objects.new('L',L);s.collection.objects.link(lo_);lo_.rotation_euler=[math.radians(x) for x in e]
    for i in range(4):v=cams['views'][str(i)];aim(v['az'],v['el']);shot(f'{out}/view_{i}.png')
