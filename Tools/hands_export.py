"""Export the Blender study without controls, reference props, lighting or cameras.
Run Blender in background against Art/HandsRig.blend. Never save this staging scene.
"""
import bpy
import json
import math
import sys
import numpy as np
from pathlib import Path
from mathutils import Vector as V

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"Art"/"FirstPerson"
OUT.mkdir(exist_ok=True)
CLIPS=OUT/"Clips"
CLIPS.mkdir(exist_ok=True)
S=bpy.context.scene
rig=bpy.data.objects["SK_Vey_FP_PROXY"]
rig.name="Armature"
assert S.unit_settings.scale_length < .01001 and abs(S.unit_settings.scale_length-.01)<1.e-6
assert S.render.fps==60
for n in ("vis_seed","vis_bead"):
    rig.data.bones[n].use_deform=False
rig.data.bones["root"].use_deform=True
slot_ids={0:"Skin",2:"Nail",3:"Selvedge",4:"Leather",5:"Brass",6:"Piping",7:"Scion",8:"Kiln",11:"Cuticle",12:"Edge"}
meshes=[o for o in rig.children if o.type=="MESH" and not o.name.startswith("Prop")]
assert len(meshes)==6

def tighten(o):
    if not o.name.startswith(("Nails","Cuff")):
        return
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(o.data)
    # Convert very small terminal polygons to single weighted poles. A fan of
    # hairline triangles on each rivet gives unstable tangents in the engine.
    tiny=[]
    for face in bm.faces:
        if len(face.verts)<=8:
            continue
        mid=face.calc_center_median()
        if max((v.co-mid).length for v in face.verts)<.12:
            tiny.append((list(face.verts),mid))
    for vs,mid in tiny:
        bmesh.ops.pointmerge(bm,verts=vs,merge_co=mid)
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    for iteration in range(3):
        small=[face for face in bm.faces if face.calc_area()<.00016]
        if not small:
            break
        selected=[]
        taken=set()
        for face in sorted(small,key=lambda x:x.calc_area()):
            edge=min(face.edges,key=lambda e:e.calc_length())
            if not any(v in taken for v in edge.verts):
                selected.append(edge)
                taken.update(edge.verts)
        bmesh.ops.collapse(bm,edges=selected,uvs=False)
        bmesh.ops.triangulate(bm,faces=bm.faces[:])
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()

def fix_caps(mesh):
    # Preserve cylindrical cloth charts and the top of each ornament. Project
    # flat endcaps and side triangles into a stable local plane where needed.
    uv=mesh.uv_layers[0].data
    for p in mesh.polygons:
        a,b,c=[uv[i].uv.copy() for i in p.loop_indices]
        if abs((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x))>2.e-7:
            continue
        n=max(range(3),key=lambda j:abs(p.normal[j]))
        for j in p.loop_indices:
            v=mesh.vertices[mesh.loops[j].vertex_index].co
            uv[j].uv=(.5+v[(n+1)%3]/20.,.5+v[(n+2)%3]/20.)

def prep_uv(obj):
    mesh=obj.data
    if len(mesh.uv_layers):
        assert obj.name.startswith("Cuff")
        mesh.uv_layers[0].name="UVMap"
        fix_caps(mesh)
    else:
        # Tiling coordinates for a temporary detail layer. A hero unwrap replaces these.
        dst=mesh.uv_layers.new(name="UVMap")
        verts=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get("co",verts)
        pos=verts.reshape((-1,3))
        corner=np.empty(len(mesh.loops),dtype=np.int32)
        mesh.loops.foreach_get("vertex_index",corner)
        n=np.empty(len(mesh.polygons)*3,dtype=np.float32)
        mesh.polygons.foreach_get("normal",n)
        count=np.empty(len(mesh.polygons),dtype=np.int32)
        mesh.polygons.foreach_get("loop_total",count)
        axis=np.repeat(np.argmax(np.abs(n.reshape((-1,3))),axis=1),count)
        co=np.stack((pos[corner,(axis+1)%3],pos[corner,(axis+2)%3]),axis=1)
        uv=(co*.018+.8).astype(np.float32)
        dst.data.foreach_set("uv",uv.ravel())
    # A project material can use this as its fallback vertex colour in a single pass.
    palette=np.array([mat.diffuse_color[:3] for mat in mesh.materials],dtype=np.float32)
    old=mesh.color_attributes.get("Fold")
    if old is not None:
        rgba=np.empty(len(mesh.vertices)*4,dtype=np.float32)
        old.data.foreach_get("color",rgba)
        col=rgba.reshape((-1,4))
        col[:,:3]*=palette[0]
        mesh.color_attributes.remove(old)
    else:
        col=np.ones((len(mesh.vertices),4),dtype=np.float32)
        uv=mesh.uv_layers[0].data
        for poly in mesh.polygons:
            for j in poly.loop_indices:
                i=mesh.loops[j].vertex_index
                col[i,:3]=palette[poly.material_index]
    attr=mesh.color_attributes.new(name="Base",domain="POINT",type="FLOAT_COLOR")
    attr.data.foreach_set("color",col.ravel())
    mesh.color_attributes.active_color=attr
    mesh.update()

for o in meshes:
    tighten(o)
    prep_uv(o)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active=next(o for o in meshes if o.name=="Skin_PROXY.L")
bpy.ops.object.join()
skin=bpy.context.view_layer.objects.active
skin.name=skin.data.name="Hands"
assert skin.parent==rig and len(skin.data.uv_layers)==1 and len(skin.data.color_attributes)==1
assert all(0<len(v.groups)<=4 for v in skin.data.vertices)
assert set(poly.material_index for poly in skin.data.polygons)==set(slot_ids)
for i,n in slot_ids.items():
    old=skin.data.materials[i]
    mat=bpy.data.materials.new("M_FP_"+n)
    mat.diffuse_color=old.diffuse_color
    skin.data.materials[i]=mat
bpy.ops.object.material_slot_remove_unused()
slots=[m.name for m in skin.data.materials]
assert len(slots)==10
print("SLOTS",slots,flush=True)
print("GEOMETRY",len(skin.data.vertices),"vertices",len(skin.data.polygons),"polygons",flush=True)
bpy.ops.object.select_all(action="DESELECT")
skin.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
markers=["root","lowerarm.L","hand.L","index_03.L","lowerarm.R","hand.R","index_03.R"]
def points(r):
    return {n:list(r.matrix_world@r.pose.bones[n].head) for n in markers}

def bake(name,path,geo):
    a=bpy.data.actions[name]
    rig.animation_data.action=a
    rig.animation_data.action_slot=a.slots[0]
    S.frame_start=1
    S.frame_end=int(a.frame_end)
    S.frame_set(1)
    skin.select_set(geo)
    bpy.context.view_layer.update()
    kinds={"ARMATURE","MESH"} if geo else {"ARMATURE"}
    out=bpy.ops.export_scene.fbx(filepath=str(path),check_existing=False,use_selection=True,
          global_scale=1.,apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
          axis_forward="Y",axis_up="Z",object_types=kinds,
          primary_bone_axis="Y",secondary_bone_axis="X",add_leaf_bones=False,
          use_armature_deform_only=True,armature_nodetype="NULL",
          use_mesh_modifiers=False,mesh_smooth_type="FACE",use_triangles=True,
          prioritize_active_color=True,use_tspace=True,colors_type="SRGB",use_custom_props=False,
          embed_textures=False,path_mode="STRIP",bake_anim=True,bake_anim_use_all_bones=True,
          bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
          bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    assert out=={"FINISHED"} and path.stat().st_size>10000
    print("EXPORTED",path.name,path.stat().st_size,flush=True)

sample=(1,24,51,84,97)
a=bpy.data.actions["seed"]
rig.animation_data.action=a
rig.animation_data.action_slot=a.slots[0]
before={}
for k in sample:
    S.frame_set(k)
    before[k]=points(rig)
actions=json.loads((ROOT/"Art"/"HandsRig.json").read_text(encoding="utf-8"))["actions"]
bake("seed",OUT/"Hands.fbx",True)
payload=(OUT/"Hands.fbx").read_bytes()
for token in (b"LayerElementTangent",b"LayerElementBinormal",b"LayerElementNormal"):
    print("FBX DATA",token,payload.count(token),flush=True)
    assert token in payload
del payload
if "--mesh-only" not in sys.argv:
    for n in actions:
        bake(n,CLIPS/(n+".fbx"),False)
size=sum(p.stat().st_size for p in OUT.rglob("*.fbx"))
print("FBX BYTES",size,flush=True)
assert size<58*1024*1024
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.unit_settings.system="METRIC"
S.unit_settings.scale_length=.01
S.render.fps=60
S.render.fps_base=1.
def read(path):
    op=bpy.ops.import_scene.fbx(filepath=str(path),global_scale=1.,use_image_search=False,use_anim=True,anim_offset=0.)
    assert op=={"FINISHED"}
    rigs=[o for o in S.objects if o.type=="ARMATURE"]
    meshes=[o for o in S.objects if o.type=="MESH"]
    print("REIMPORT",path.name,[o.name for o in S.objects],flush=True)
    assert len(rigs)==1
    return rigs[0],meshes

def tangent_quality(obj):
    mesh=obj.data
    corners=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get("vertex_index",corners)
    coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get("co",coords)
    points=coords.reshape((-1,3))[corners.reshape((-1,3))]
    area=np.linalg.norm(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]),axis=1)*.5
    tex=np.empty(len(mesh.loops)*2,dtype=np.float32)
    mesh.uv_layers[0].data.foreach_get("uv",tex)
    tex=tex.reshape((-1,3,2))
    dx,dy=tex[:,1]-tex[:,0],tex[:,2]-tex[:,0]
    uvarea=np.abs(dx[:,0]*dy[:,1]-dx[:,1]*dy[:,0])*.5
    normals=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get("normal",normals)
    nmin=np.linalg.norm(normals.reshape((-1,3)),axis=1).min()
    result={"triangles":len(area),"min_area_cm2":float(area.min()),"min_uv_area":float(uvarea.min()),"min_normal_length":float(nmin)}
    mesh.calc_tangents(uvmap=mesh.uv_layers[0].name)
    vectors=np.empty(len(mesh.loops)*3,dtype=np.float32)
    mesh.loops.foreach_get("tangent",vectors)
    tangent=vectors.reshape((-1,3)).copy()
    mesh.loops.foreach_get("normal",vectors)
    dot=np.abs(np.sum(vectors.reshape((-1,3))*tangent,axis=1))
    result["min_tangent_length"]=float(np.linalg.norm(tangent,axis=1).min())
    result["max_normal_tangent_dot"]=float(dot.max())
    print("TANGENT QUALITY",result,flush=True)
    assert result["min_tangent_length"]>.999 and result["max_normal_tangent_dot"]<.005
    assert area.min()>.00005 and uvarea.min()>1.e-9 and nmin>.999
    return result

r,geo=read(OUT/"Hands.fbx")
assert len(geo)==1 and len(S.objects)==2
print("RIG",r.name,len(r.data.bones),r.matrix_world,"ACTION",r.animation_data.action.frame_range[:],flush=True)
print("GEOMETRY",len(geo[0].data.vertices),len(geo[0].data.uv_layers),len(geo[0].data.color_attributes),flush=True)
print("RIG NAMES",[b.name for b in r.data.bones],flush=True)
mins=[]
for k in sample:
    S.frame_set(k)
    got=points(r)
    error=max((V(before[k][n])-V(got[n])).length for n in markers)
    mins.append(error)
    print("ROUNDTRIP",k,"max cm",error,"left wrist",before[k]["hand.L"],got["hand.L"],flush=True)
scale=abs((r.matrix_world@r.data.bones["hand.L"].head_local-r.matrix_world@r.data.bones["lowerarm.L"].head_local).length)
print("SCALE_CM",scale,flush=True)
assert abs(scale-27)<.01 and max(mins)<.05
assert len(r.data.bones)==51
assert len(geo[0].data.uv_layers)==1 and len(geo[0].data.color_attributes)==1
assert [m.name for m in geo[0].data.materials]==slots
assert int(r.animation_data.action.frame_range[1])==97
expected={b.name for b in r.data.bones}
orientation={n:list(r.matrix_world@r.data.bones[n].head_local) for n in markers}
details={"surface":tangent_quality(geo[0]),"seed_frames":97,"fps":60,"skinned_meshes":1,"slots":slots,"geometry_vertices":len(geo[0].data.vertices),
         "bones":len(expected),"forearm_cm":round(scale,4),"fbx_bytes":size,
         "seed_max_roundtrip_cm":round(max(mins),6),"sampled_frames":list(sample),
         "source_rest_cm":orientation,"basis":"artist +Y forward +X right +Z up","clips":{}}
for n in actions:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S=bpy.context.scene
    S.unit_settings.system="METRIC";S.unit_settings.scale_length=.01
    S.render.fps=60
    r,geo=read(CLIPS/(n+".fbx"))
    assert not geo and len(S.objects)==1 and {b.name for b in r.data.bones}==expected
    end=r.animation_data.action.frame_range[1]
    print("CLIP FRAMES",n,end)
    assert abs(end-actions[n]["frames"])<.01
    details["clips"][n]=round(end)
(OUT/"Export.json").write_text(json.dumps(details,indent=2)+"\n",encoding="utf-8")
print("PASS FBX",details["bones"],"bones",len(actions),"clips",flush=True)
