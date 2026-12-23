"""Import the try 1 GLB once: yaw -90 (face to -Y), merge seam doubles (keeps UVs), centre, save work/t1_base.blend."""
import bpy,bmesh,sys,math,os
from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:];glb,out=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
o=[x for x in s.objects if x.type=='MESH'][0];o.name='Helmet_T1';o.data.name='Helmet_T1'
M=Matrix.Rotation(math.radians(-90),4,'Z')@o.matrix_world
o.parent=None;o.matrix_world=Matrix();o.data.transform(M)
for x in [x for x in s.objects if x is not o]:bpy.data.objects.remove(x)
bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-4);bm.to_mesh(o.data);bm.free()
for p in o.data.polygons:p.use_smooth=True
for im in bpy.data.images:im.pack()
os.makedirs(os.path.dirname(out),exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
print('SAVED',out,len(o.data.polygons))
