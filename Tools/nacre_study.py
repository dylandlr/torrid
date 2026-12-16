"""Compare the submitted Blender hand and the fitted fingers in a nail-relative frame."""
import bpy,numpy as np,math,sys,os,json
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[1]
D=R/'Saved/Studio/Nacre';D.mkdir(parents=True,exist_ok=True)
out=R/'Saved/Studio/frames/Blender'
out.mkdir(parents=True,exist_ok=True)
for style in os.getenv("NACRE_STUDIES","Source Ember").split():
    returned=style=='Returned'
    model='Nacre' if returned else style
    native=style=='Source'
    src=R/'Art'/('References/HandR/Hand-R.blend' if native else f'Rill/{model}/Hands.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    S=bpy.context.scene
    obj=bpy.data.objects['Hand.R' if native else 'SK_'+model]
    for ob in S.objects:
        ob.hide_render=ob!=obj and ob.type!='ARMATURE'
        if ob.type=='ARMATURE':ob.data.pose_position='REST'
    bpy.context.view_layer.update()
    mesh=obj.data
    uv=np.array([p.uv[:] for p in mesh.uv_layers[0].data])*[4096,-4096]+[0,4096]
    ids=np.array([l.vertex_index for l in mesh.loops])
    xyz=np.array([v.co[:] for v in mesh.vertices])
    rot=np.array(obj.matrix_world.to_3x3())
    xyz=xyz@rot.T+np.array(obj.matrix_world.translation)
    norms=np.array([v.normal[:] for v in mesh.vertices])@rot.T
    def idx(x,y,r):
        return np.unique(ids[(np.linalg.norm(uv-[x,y],axis=1)<r)&(ids<28210)])
    beds=[(831,2525),(924,3296),(1451,3941),(2368,3902),(2961,3053)]
    report=[]
    for x,y in beds:
        j=idx(x,y,42)
        bed=xyz[j]
        _,singular,vec=np.linalg.svd(bed-bed.mean(0),full_matrices=False)
        report.append(dict(samples=len(j),normal_spread=float(singular[2]/singular[0]),tilt=norms[j].mean(0).tolist()))
    print('FINGER',style,[(b['samples'],round(b['normal_spread'],4)) for b in report],flush=True)
    if not returned:(D/(style+'.json')).write_text(json.dumps(report,indent=2))
    def ctr(x,y):return Vector(xyz[idx(x,y,36)].mean(0))
    ring,mid,index=[ctr(x,y) for x,y in beds[1:4]]
    up=(mid-ctr(1498,3760)).normalized()
    normal=Vector(norms[idx(*beds[2],40)].mean(0)).normalized()
    right=up.cross(normal).normalized()
    up=normal.cross(right)
    extent=(ring-index).length*1.87
    pt=(mid+index+ring)/3-up*extent*.17
    view=os.getenv('NACRE_VIEW','')
    if view in ('Palm','Back'):
        extent*=1.68
        pt=mid-up*extent*.298
        normal=(normal+right*.32).normalized()
        if view=='Palm':normal=-normal
        right=up.cross(normal).normalized()
        up=normal.cross(right)
    def attach(data):
        a=bpy.data.objects.new(data.name,data);S.collection.objects.link(a);return a
    cam=attach(bpy.data.cameras.new('Lens'));S.camera=cam
    cam.data.type='ORTHO';cam.data.ortho_scale=extent
    cam.data.clip_start=extent*.01;cam.data.clip_end=extent*10
    cam.location=pt+normal*extent*1.5
    cam.rotation_euler=Matrix((right,up,normal)).transposed().to_euler()
    for i,(u,v,h,w,color) in enumerate([(-.9,.7,1.,16,(1,.87,.75)),(.7,-.45,.58,6,(.72,.86,1)),(.7,.45,.24,6,(1,.89,.76))]):
        key=attach(bpy.data.lights.new(str(i),'AREA'));key.data.energy=w*extent**2;key.data.size=.95*extent;key.data.color=color
        key.location=pt+extent*(right*u+up*v+normal*h)
        key.rotation_euler=(pt-key.location).to_track_quat('-Z','Y').to_euler()
    S.world=bpy.data.worlds.new('Neutral');S.world.color=(.04,.056,.079)
    S.render.engine='CYCLES';S.cycles.samples=9;S.cycles.use_denoising=True
    S.render.resolution_x=1000;S.render.resolution_y=730;S.render.resolution_percentage=100
    S.render.film_transparent=False;S.render.use_sequencer=False;S.render.use_compositing=False
    S.view_settings.view_transform='AgX';S.view_settings.look='None';S.view_settings.exposure=0
    S.render.image_settings.file_format='PNG'
    if returned:
        # Reuse the fitted camera and Blender shader to isolate geometry, normals and tint.
        fbx=R/'Saved/ImportReview/Workshop__Rill__Nacre__SK_Nacre.fbx'
        bpy.ops.import_scene.fbx(filepath=str(fbx),use_anim=False,use_image_search=False)
        copy,=[o for o in bpy.context.selected_objects if o.type=='MESH']
        for o in bpy.context.selected_objects:
            if o.type=='ARMATURE':o.data.pose_position='REST'
        bpy.context.view_layer.update()
        xyz2=np.array([(copy.matrix_world@v.co)[:] for v in copy.data.vertices])
        print('RETURN',xyz.min(0),xyz2.min(0),xyz.max(0),xyz2.max(0),flush=True)
        assert np.allclose(xyz.min(0),xyz2.min(0),atol=.001) and np.allclose(xyz.max(0),xyz2.max(0),atol=.001)
        obj.hide_render=True
        copy.data.color_attributes[0].name='Dust'
        copy.data.materials.clear()
        copy.data.materials.append(obj.data.materials[0])
    S.render.filepath=str(out/('Nacre'+style+view+'.png'))
    bpy.ops.render.render(write_still=True)
