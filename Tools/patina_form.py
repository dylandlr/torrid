"""Patina character form fitting. Run in Blender with -- --angles for pose comparisons."""
from pathlib import Path
import bpy, numpy as np, math,sys
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
def meshdata(face):
    m=face.data
    keys=m.shape_keys.key_blocks
    p=np.empty((len(m.vertices),3),'f')
    keys[0].data.foreach_get('co',p.ravel())
    tri=np.empty((len(m.polygons),3),'i')
    m.loops.foreach_get('vertex_index',tri.ravel())
    mat=np.empty(len(tri),'i')
    m.polygons.foreach_get('material_index',mat)
    members={s.name:np.unique(tri[mat==i]) for i,s in enumerate(m.materials)}
    return p,tri,members

def protect_slivers(mesh,p,tri,delta):
    """Project thin triangles back onto the positive side of their bind normals."""
    heads=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',heads)
    region=tri[(heads==mesh.materials.find('Head'))&np.any(np.any(delta!=0,axis=1)[tri],axis=1)]
    keys=mesh.shape_keys.key_blocks
    poses=[]
    for name in ('Basis','Jaw','ChinRaise','Round','CornerL','CornerR'):
        q=np.empty_like(p)
        keys[name].data.foreach_get('co',q.ravel())
        a,b,c=q[region.T]
        n=np.cross(b-a,c-a)
        A=np.linalg.norm(n,axis=1)
        unit=n/np.maximum(A,1.e-10)[:,None]
        poses.append((q,A,unit))
    free=np.any(delta!=0,axis=1)
    for _ in range(16):
        changed=False
        for q,A,unit in poses:
            a,b,c=(q+delta)[region.T]
            err=.28*A-(np.cross(b-a,c-a)*unit).sum(axis=1)
            bad=(err>1.e-6)&(A>1.e-8)
            if not bad.any():
                continue
            changed=True
            sub=region[bad]
            g=np.cross(np.stack(((b-c)[bad],(c-a)[bad],(a-b)[bad]),axis=1),unit[bad,None,:])
            g*=free[sub,None]
            step=(err[bad]/np.maximum(1.e-9,(g*g).sum(axis=(1,2))))[:,None,None]
            np.add.at(delta,sub,step*g*.72)
        if not changed:
            break

def install(face,rig,ed):
    """Correct the painted silhouette with shared rest-space translations, in cm."""
    if ed not in ('Brine','Marl'):
        raise ValueError(ed)
    brine=ed=='Brine'
    mesh=face.data
    p,tri,ids=meshdata(face)
    x,y,z=p.T
    a=np.abs(x)
    def gate(v,lo,hi):
        t=np.clip((v-lo)/(hi-lo),0,1)
        return t*t*(3-2*t)
    def bell(v,c,w):
        return np.exp(-((v-c)/w)**2)
    def plane(cx,cz,w,h):
        return bell(a,cx,w)*bell(z,cz,h)

    # Preserve the speech aperture and both orbital rims. The beard shares
    # the chin/jaw field, including the underlying VeyFace cheek patches.
    side=gate(a,2.72,4.32)
    below=gate(z,156.98,155.60)
    front=gate(-y,1.15,4.6)
    mask=front*gate(z,164.01,163.12)*gate(z,153.48,155.18)*(
        1-(1-side)*(1-below)*gate(z,161.3,160.12))
    # Brine's underlying scan has long narrow strips beneath the beard.
    # Restrict his jaw adjustment to the posterior angle to preserve those
    # triangles during jaw opening and leave the central whisker roots still.
    if brine:
        mask*=1-(1-gate(z,158.36,159.85))*gate(-y,3.4,5.48)
    shelf=plane(4.56,162.54,1.62,1.13)
    hollow=plane(4.82,160.55,1.52,1.12)
    jaw=plane(4.43,156.92,1.98,1.61)
    chin=plane(1.9,155.26,1.84,1.39)
    # Brine has a long hollow below the zygoma. Marl has a squarer
    # mandibular angle and a shallow, broad transition into the chin.
    dx=mask*((-.135 if brine else -.093)*plane(6.6,162.1,1.01,2.11)
             -(.153 if brine else .114)*hollow+(.124 if brine else .242)*jaw
             +(.093 if brine else .178)*chin)
    dy=mask*(-(.217 if brine else .145)*shelf+(.183 if brine else .114)*hollow
             -(.094 if brine else .168)*jaw-.078*chin)
    dz=mask*(.045*shelf-(.077 if brine else .176)*jaw-.061*chin)

    # Rotate the visual break between alar wing and tip downward on Marl.
    # Keep the columella clear of the upper lip and leave the bridge intact.
    nose=gate(-y,8.91,10.05)*gate(z,160.15,161.19)*gate(z,164.25,163.26)*gate(a,2.36,1.75)
    wing=plane(1.28,161.61,.59,.87)
    tip=plane(0,161.62,1.02,1.03)
    dx+=nose*((.046 if brine else -.045)*wing-.039*x*x*tip)
    dy+=nose*(.069*wing-(.107 if brine else .189)*tip)
    dz-=nose*((.058 if brine else .302)*tip+(.045 if brine else .195)*wing)

    # Tuck the helix inward on Brine. Lower both lobes with their fittings.
    # Match the rigid translation of all rings and suspended enamel at roots.
    ear=gate(a,5.98,6.92)*gate(y,-3.87,-1.86)*gate(y,2.95,1.56)*gate(z,168.78,166.15)*gate(z,157.62,159.67)
    shift=np.array([-.181,-.145,-.316] if brine else [-.034,-.075,-.266],'f')
    dx+=ear*(shift[0]-(.155 if brine else 0.)*gate(z,161.1,165.6))
    dy+=ear*shift[1]
    dz+=ear*shift[2]*(1. if brine else gate(z,166.14,162.78))
    delta=np.column_stack((np.sign(x)*gate(a,0.,1.24)*dx,dy,dz)).astype('f')
    for slot in ('Chased','Faience'):
        if slot in ids:
            delta[ids[slot]]=shift
    locked=np.concatenate([ids[n] for n in ('Brow','Fold','Iris','Cornea','Sclera','Meniscus','Lash','Enamel')])
    delta[locked]=0.
    if brine:
        protect_slivers(mesh,p,tri,delta)
    oral=(a<=2.72)&(z>=156.98)&(z<=160.12)&(y<-6.)
    assert np.all(delta[oral]==0)
    maximum=np.linalg.norm(delta,axis=1).max()
    assert 0.<maximum<.57
    keys=mesh.shape_keys.key_blocks
    q=np.empty_like(p)
    for key in keys:
        key.data.foreach_get('co',q.ravel())
        key.data.foreach_set('co',(q+delta).ravel())
    mesh.vertices.foreach_set('co',(p+delta).ravel())
    mesh.update()
    return dict(max_shift_cm=float(maximum),locked_eye_brow_teeth=len(locked),
                fixed_mouth=int(oral.sum()),keys=len(keys),hardware_cm=shift.tolist())

def validate(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Umber'/ed/'Sculpt.blend'),load_ui=False)
    face=bpy.data.objects['SK_Rigger_Umber']
    rig=face.parent
    p,tri,ids=meshdata(face)
    keys=face.data.shape_keys.key_blocks
    def sample(k):
        q=np.empty_like(p)
        k.data.foreach_get('co',q.ravel())
        return q
    original=[sample(k) for k in keys]
    stats=install(face,rig,ed)
    offset=sample(keys[0])-p
    drift=max(float(np.max(abs(sample(k)-q-offset))) for k,q in zip(keys,original))
    assert drift<2.e-5
    affected=np.any(np.any(offset!=0,axis=1)[tri],axis=1)
    moved=tri[affected]
    def normals(q):
        a,b,c=q[moved.T]
        return np.cross(b-a,c-a)
    flips={}
    for k,q in zip(keys,original):
        n=normals(q)
        n2=normals(sample(k))
        adverse=np.sum(n2*n,axis=1)<0
        if adverse.any():
            flips[k.name]=(int(adverse.sum()),float(np.linalg.norm(n[adverse],axis=1).max()))
    print(ed,stats,'morph drift cm',drift,'flips',flips,flush=True)

def compare(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Previews/Umber'/ed/'Studio.blend'),load_ui=False)
    scene=bpy.context.scene
    face=scene.objects['SK_Rigger_Umber']
    rig=face.parent
    rig.data.pose_position='REST'
    keys=face.data.shape_keys
    keys.animation_data_clear()
    scene.cycles.samples=3
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.render.resolution_x=464
    scene.render.resolution_y=464
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    cam=scene.camera
    cam.parent=None
    cam.constraints.clear()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=21.5
    dest=ROOT/'Saved/Patina/Form'
    dest.mkdir(parents=True,exist_ok=True)
    for phase in ('Prior','Form'):
        if phase=='Form':
            install(face,rig,ed)
        for angle in (0,36):
            for key in keys.key_blocks:
                key.value=0.
            if angle:
                for name,value in [('Jaw',.62),('Wide',.20),('CheekL',.23),('TongueTip',.27)]:
                    keys.key_blocks[name].value=value
            for s in 'LR':
                keys.key_blocks['Lid'+s].value=.135
            at=Vector((0,-3,162.5))
            rad=math.radians(angle)
            cam.location=at+Vector((94*math.sin(rad),-94*math.cos(rad),2))
            cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            scene.render.filepath=str(dest/f'{ed}{phase}{angle}.png')
            bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for edition in ('Brine','Marl'):
        validate(edition)
    if '--angles' in sys.argv:
        for edition in ('Brine','Marl'):
            compare(edition)

