"""Bake editable facial shapes into a separate head using the original head UVs and bind skeleton."""
import sys,bpy,bmesh,json,re
import numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def ease(a):a=np.clip(a,0,1);return a*a*(3-2*a)
def create(ed):
 d=R/'Art/Player'/ed
 bpy.ops.wm.open_mainfile(filepath=str(d/'Rigger.blend'),load_ui=False)
 bpy.context.preferences.filepaths.save_version=0
 rig=bpy.data.objects['Armature'];rig.data.pose_position='REST'
 face=bpy.data.objects['SK_Rigger_Face']
 man=ed=='Brine'
 # Each edition can supply its own rest-space landmarks, in centimetres.
 defaults=[2.74,165.53,1.04,.435,158.56,2.22] if man else [3.03,165.25,1.47,.50,158.29,2.30]
 cfg=json.loads((d/'Cut.json').read_text(encoding='utf-8-sig'))
 ex,ez,ew,eh,mz,mw=cfg.get('landmarks',defaults)
 def seam(x):return mz-(.23 if man else .33)*(x/mw)**2+.046*np.sin(abs(x)*3.2)
 b=bmesh.new();b.from_mesh(face.data)
 # Densify only the mobile tissue, interpolating the texture seams and weights.
 edges=[e for e in b.edges if any(v.co.y<-3 and (abs(v.co.z-ez)<1.22 and abs(abs(v.co.x)-ex)<ew+1 or abs(v.co.z-mz)<1.1 and abs(v.co.x)<mw+.5) for v in e.verts)]
 bmesh.ops.subdivide_edges(b,edges=edges,cuts=2,use_grid_fill=True)
 bmesh.ops.triangulate(b,faces=list(b.faces))
 for v in b.verts:v.co.z-=float(seam(v.co.x))
 geom=[f for f in b.faces if any(abs(v.co.x)<mw+.32 and abs(v.co.z)<.42 and v.co.y<-3 for v in f.verts)]
 elements=set(geom)
 for f in geom:elements.update(f.edges);elements.update(f.verts)
 cut=bmesh.ops.bisect_plane(b,geom=list(elements),dist=.00005,plane_co=(0,0,0),plane_no=(0,0,1))['geom_cut']
 joins=[e for e in cut if isinstance(e,bmesh.types.BMEdge) and e.is_valid and len(e.link_faces)==2]
 assert len(joins)>10,len(joins)
 bmesh.ops.split_edges(b,edges=joins)
 lower=b.verts.layers.float.new('LowerLip')
 for v in b.verts:
    x,y,z=v.co
    v[lower]=float(z<-.0001 or (abs(z)<=.0001 and sum(f.calc_center_median().z for f in v.link_faces)<0))
    v.co.z+=float(seam(x))
 bmesh.ops.triangulate(b,faces=list(b.faces))
 # Fit inset oral geometry directly behind the two cut edges. The profile follows the rounded muzzle.
 lip=np.array([v.co[:] for v in b.verts if abs(v.co.z-seam(v.co.x))<.09 and abs(v.co.x)<mw+.4 and v.co.y<-3])
 fit=np.polyfit(lip[:,0],lip[:,1],4)
 colors=b.verts.layers.float_color.get('Base') or b.verts.layers.float_color.new('Base')
 uv=b.loops.layers.uv.active
 for v in b.verts:v[colors]=(1,1,1,1)
 def strip(x1,x2,z1,z2,depth,col,steps):
    prev=None
    for x in np.linspace(x1,x2,steps+1):
        y=np.polyval(fit,x)+depth
        top=b.verts.new((x,y,seam(x)+z1))
        low=b.verts.new((x,y,seam(x)+z2))
        for v in (top,low):
            v[colors]=(*col,1)
            v[b.verts.layers.deform.active][face.vertex_groups['head'].index]=1
            v[lower]=0
        if prev:
            poly=b.faces.new((prev[1],low,top,prev[0]));poly.material_index=1
            for l,coord in zip(poly.loops,[(0,0),(1,0),(1,1),(0,1)]):l[uv].uv=coord
        prev=top,low
 strip(-mw-.18,mw+.18,.46,-1.55,.37,(.024,.003,.005),32)
 for i in range(-4,4):
    x=i*.415
    strip(x+.013,x+.403,.24,-.16+.07*(abs(i+.5)/4)**2,.291,(.33,.25,.173),4)
 bmesh.ops.triangulate(b,faces=list(b.faces))
 b.verts.index_update();b.verts.ensure_lookup_table()
 lo=np.array([v[lower] for v in b.verts])
 inner=np.array([v[colors][0]<.95 for v in b.verts])
 face.data.materials.append(bpy.data.materials.get('VeyFace') or bpy.data.materials.new('VeyFace'))
 b.to_mesh(face.data);b.free()
 mesh=face.data;mesh.update()
 mesh.color_attributes.active_color=mesh.color_attributes['Base']
 xyz=np.array([v.co[:] for v in mesh.vertices])
 x,y,z=xyz.T;h=z-seam(x);front=ease((-y-2.)/3.)*(~inner)
 face.shape_key_add(name='Basis')
 shapes={}
 def shape(name,dx=0.,dy=0.,dz=0.):
    delta=np.stack(np.broadcast_arrays(dx,dy,dz,x)[:3],axis=1)
    assert np.isfinite(delta).all()
    key=face.shape_key_add(name=name,from_mix=False)
    key.data.foreach_set('co',(xyz+delta).astype('f').ravel())
    shapes[name]=int((np.linalg.norm(delta,axis=1)>.01).sum())
    assert shapes[name]>15,(name,shapes)
 for s,side in [(-1,'L'),(1,'R')]:
    u=(x-s*ex)/ew;v=(z-ez)/eh
    lid=ease((1.52-abs(u))/.59)*ease((3.25-abs(v))/2.1)*front
    blink=-(v+.41)*eh*.989*lid
    shape('Lid'+side,dy=-.075*lid,dz=blink)
    brow=front*np.exp(-((u*.82)**2+((z-ez-1.25)/.76)**2))
    shape('Brow'+side,dx=s*.055*brow,dz=.53*brow)
 mask=ease((1.98-abs((abs(x)-ex)/ew))/.96)*ease((2.95-abs((z-ez)/eh))/1.95)*front
 shape('LookX',dx=.22*mask)
 shape('LookNX',dx=-.22*mask)
 shape('LookDown',dz=-.146*mask)
 chin=front*ease((5.65-abs(x))/3.3)*ease((z-151)/4.)
 mouth=ease((mw-abs(x))/(mw*.6))
 jaw=lo*chin*((.84*mouth+.16)*np.exp(-((h/2.1)**2))+.55*ease(-h/2.38))
 jaw*=np.where(abs(h)<.24,mouth**.12,1.)
 # Relax displacement continuously at the two commissures.
 jaw*=1.-(1.-mouth)*ease((.9-abs(h))/.75)
 shape('Jaw',dy=.24*jaw,dz=-.96*jaw+.084*(1-lo)*front*mouth*np.exp(-h*h))
 lips=np.exp(-((h/.98)**2+(x/2.31)**4))*front
 shape('Round',dx=-.235*x*lips,dy=-.45*lips,dz=.096*np.sign(h)*lips)
 shape('Wide',dx=.135*x*lips,dz=.135*lips*abs(x)/mw)
 shape('Press',dz=-.29*lips*h)
 shape('Smile',dx=.155*x*lips,dz=.42*lips*(x/mw)**2)
 shape('Breath',dx=x*.063*front*np.exp(-((z-mz-2.5)/.59)**2-(x/1.79)**2))
 bpy.ops.object.select_all(action='DESELECT')
 for o in [rig,face]:o.hide_set(False);o.hide_render=False;o.select_set(True)
 bpy.context.view_layer.objects.active=rig
 face.name=mesh.name='SK_Rigger_Performance'
 for o in list(bpy.context.scene.objects):
    if o not in [rig,face]:bpy.data.objects.remove(o,do_unlink=True)
 bpy.ops.outliner.orphans_purge(do_recursive=True)
 path=R/'Previews'/ed/'Expression.blend'
 bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
 bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Performance.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
 report=dict(shapes=shapes,cut_edges=len(joins),landmarks=[ex,ez,ew,eh,mz,mw],vertices=len(mesh.vertices))
 (d/'Expression.json').write_text(json.dumps(report,indent=2));print('PASS',ed,report,flush=True)
for ed in sys.argv[sys.argv.index('--')+1:]:
 assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',ed)
 create(ed)

