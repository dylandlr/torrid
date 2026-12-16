"""Fit Sienna's two lid margins, menisci and lash fans. Rest-space cm."""
from pathlib import Path
import bpy,sys,numpy as np
from math import pi,sin,cos
from mathutils import Vector as V
ROOT=Path(__file__).resolve().parents[1]
PREVIEW=ROOT/'Saved/Ochre/Lids'
sys.path.insert(0,str(ROOT/'Tools'))
from kohl_validate import read,components
from umber_lids import smooth

def pose(ed,lid=None,brow=.08,gaze=-.04,down=-.028):
    if lid is None:lid=.159 if ed=='Brine' else .181
    controls={}
    for side,s in zip('LR',(1,-1)):
        controls.update({'Lid'+side:lid,'Brow'+side:brow,
            'Cheek'+side:.22*lid,'LookX'+side:max(0.,gaze+.058*s),
            'LookNX'+side:max(0.,-gaze-.058*s),'LookUp'+side:max(0.,-down),
            'LookDown'+side:max(0.,down)})
    return controls

def topology(m):
    t=read(m.polygons,'vertices',3,'i')
    mat=read(m.polygons,'material_index',1,'i').ravel()
    def parts(slot):
        assert m.materials.find(slot)>=0
        return list(components(t[mat==m.materials.find(slot)]))
    return parts('Fold'),parts('Meniscus'),parts('Lash')

def fit(ed):
    # Twelve offsets sampled along the painted eyelid silhouette at rest.
    # Begin laterally, pass the upper margin then return along the tear film.
    brine=ed=='Brine'
    knots=np.array([-.185,-.143,-.049,.005,-.006,.002,.007,.013,.035,-.035,-.099,-.146]
                   if brine else
                   [-.218,-.198,-.097,-.042,-.009,.002,.022,.044,.080,-.042,-.138,-.198])
    # Periodic cardinal spline. Flat derivative at the two canthi prevents
    # the interpolation from pulling one return past its opposing edge.
    step=np.arange(96)/8
    j=step.astype('i');r=step-j
    tangent=.5*(np.roll(knots,-1)-np.roll(knots,1))
    tangent[::6]=0.
    rest=knots[j]*(1.-smooth(r))+knots[(j+1)%12]*smooth(r)
    rest+=r*(1-r)*((1-r)*tangent[j]-r*tangent[(j+1)%12])
    u=np.cos(np.pi*np.arange(96)/48.)
    # Closing draws both margins to the same corrected arc. This preserves
    # contact and keeps the temporal and nasal corners anchored in motion.
    closed=knots[0]*np.maximum(u,0)**1.86+knots[6]*np.maximum(-u,0)**2
    # Lock a few samples around the tightly rolled corners so their
    # thickness and handedness do not change as the aperture narrows.
    idx=np.arange(96)
    mix=smooth((abs(idx-48)-5.)/7.)
    outer=smooth((np.minimum(idx,96-idx)-2.)/7.)
    rest=knots[6]+mix*(rest-knots[6])
    rest=knots[0]+outer*(rest-knots[0])
    closed=knots[6]+mix*(closed-knots[6])
    closed=knots[0]+outer*(closed-knots[0])
    weight=pose(ed)['LidL']
    opened=closed+(rest-closed)/(1.-weight)
    return np.array([opened,closed])

def install(face,rig,ed):
    assert face.parent==rig and ed in ('Brine','Marl')
    m=face.data;ks=m.shape_keys.key_blocks
    assert len(ks)==39 and m.has_custom_normals
    p=read(ks[0].data,'co')
    folds,wet,lashes=topology(m)
    assert len(folds)==2 and len(wet)==4
    brine=ed=='Brine'
    d=np.zeros((2,len(p),3),'f')
    arc=fit(ed)
    # Each dark crescent at the corners comes from the gap between the
    # flat margin and the globe turning back towards the orbit.
    a=np.cos(np.pi*np.arange(96)/48.)
    curve=np.maximum(a,0.)**3.1*(.486 if brine else .519)+np.maximum(-a,0.)**3*.334
    # Only the inner bevel approaches the sclera at the far corners.
    # Keep this separate from the supported lash line to avoid flattening
    # the rounded upper and lower skin into the orbit.
    bevel=.127*np.maximum(a,0.)**6+.218*np.maximum(-a,0.)**6
    bands=[]
    # The first four rows carry the margin and the lash foot. Fade the fit
    # into the existing orbital fold. Leave the outer two skin rows fixed.
    taper=np.array([1.,1.,1.,1.,1.,.941,.823,.689,.527,.368,.226,.114,.037,0.,0.])
    for group in folds:
        assert len(group)==1440 and np.all(np.diff(group)==1)
        ring=group.reshape(15,96)
        assert p[ring[0,24],2]>p[ring[0,72],2]+.38
        assert abs(p[ring[0,0],0])>abs(p[ring[0,48],0])
        bands.append(ring[1:4])
        d[:,ring,1]=taper[None,:,None]*curve[None,None,:]
        d[0,ring[0],1]+=bevel
        d[:,ring,2]=taper[None,:,None]*arc[:,None,:]
    def edge(t):
        lo=t.astype('i')
        return arc[:,lo]+(t-lo)*(arc[:,(lo+1)%96]-arc[:,lo])
    def depth(t):
        j=t.astype('i')
        return curve[j]+(t-j)*(curve[(j+1)%96]-curve[j])
    for g in wet:
        if len(g)==522:
            # Reuse the exact parametric half-steps of the lower meniscus.
            tube=g.reshape(87,6)
            d[:,tube,1]=depth(np.linspace(51,94,87))[:,None]
            d[:,tube,2]=edge(np.linspace(51,94,87))[:,:,None]
            # Catch a narrow arc of sky on the raised film. Withdraw it on closure.
            span=np.sin(np.linspace(0,np.pi,87))[:,None]
            d[0,tube,2]+=.009*span
            stations=np.linspace(51,94,87)
            d[0,tube,1]+=np.interp(stations,np.arange(96),bevel)[:,None]-.006*span
        else:
            assert len(g)==210
            duct=g.reshape(21,10)
            u=np.linspace(0.,1.,21)
            w=.61+.13*u
            j=.3+8.8*u
            d[:,duct,1]=depth(48+j)[:,None]
            d[:,duct,2]=(w*edge(48+j)+(1.-w)*edge(48-j))[:,:,None]
            # Flatten the exposed duct into a shallow wedge. The hidden
            # end extends toward the sclera to soften the side-view notch.
            contact=np.sign(p[duct,0])
            center=p[duct,2].mean(1,keepdims=True)
            d[0,duct,2]-=.245*(p[duct,2]-center)+.013
            d[0,duct,0]+=contact*(.075*u[:,None]**1.45)
            d[0,duct,1]+=.04+.197*u[:,None]**3
    # Recover exact row and segment coordinates of each triangular shaft.
    guides=np.concatenate(bands)
    a=guides.ravel();b=np.roll(guides,-1,axis=1).ravel()
    vec=p[b]-p[a]
    inv=1./np.maximum((vec*vec).sum(1),1e-10)
    worst=0.
    for g in lashes:
        assert len(g)==15
        home=p[g[:3]].mean(0)-[0,.010,0]
        delta=home-p[a]
        f=np.clip((vec*delta).sum(1)*inv,0.,1.)
        dist=np.linalg.norm(delta-f[:,None]*vec,axis=1)
        i=dist.argmin();worst=max(worst,float(dist[i]))
        assert dist[i]<.00024,dist[i]
        off=d[:,a[i]]*(1.-f[i])+d[:,b[i]]*f[i]
        d[:,g]=off[:,None,:]
        # Shorten only the distal fan on Brine. Preserve the root to first
        # section, since that span seats the shaft through the lash line.
        if brine:
            shaft=g.reshape(5,3)
            c=p[shaft].mean(1)
            d[0,shaft]-=(c-c[0])[:,None,:]*np.array([0.,0.,.044,.104,.13])[:,None,None]
    ids=np.flatnonzero(np.any(d!=0.,axis=(0,2)))
    pos=p[ids,0]>0.
    for key in ks:
        q=read(key.data,'co')
        end=(pos if key.name=='LidR' else ~pos if key.name=='LidL' else np.zeros_like(pos))
        q[ids]+=d[end.astype('i'),ids]
        key.data.foreach_set('co',q.ravel())
    m.vertices.foreach_set('co',(p+d[0]).ravel());m.update()
    return dict(folds=len(folds),lashes=len(lashes),menisci=len(wet),vertices=int(len(ids)),
                peak_mm=round(10*float(abs(d).max()),4),lash_binding_error_mm=worst*10)
def setup(face,ed):
    scene=bpy.context.scene
    for ob in list(scene.objects):
        if ob.type=='MESH':ob.hide_render=ob!=face
        if ob.type=='LIGHT':ob.hide_render=True
    face.hide_render=False;face.parent.data.pose_position='REST'
    target=V((0,-9,165.53 if ed=='Brine' else 165.25))
    def aim(obj):obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=target+V((0,-55,0)))
    cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=11.4;aim(cam)
    for off,power,size in [((-25,-58,38),54000,36),((45,-40,15),23500,54)]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;aim(light)
    scene.world=bpy.data.worlds.new('Ochre');scene.world.color=(.165,.165,.165)
    scene.render.engine='CYCLES';scene.cycles.samples=3;scene.cycles.use_denoising=True
    scene.render.resolution_x=1024;scene.render.resolution_y=285;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    keys=face.data.shape_keys.key_blocks
    return scene,keys,cam,target

def render(context,ed,label,angle=0,values=None):
    sc,keys,cam,target=context
    cam.location=target+V((55*sin(angle*pi/180),-55*cos(angle*pi/180),0.))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    for k in keys:k.value=(values or {}).get(k.name,0.)
    sc.render.filepath=str(PREVIEW/(ed+label+'.png'))
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    PREVIEW.mkdir(parents=True,exist_ok=True)
    for ed in ('Marl','Brine'):
        if any(k in sys.argv for k in ('Brine','Marl')) and ed not in sys.argv:continue
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Sienna'/ed/'Sculpt.blend'),load_ui=False)
        face=bpy.data.objects['SK_Rigger_Sienna']
        ctx=setup(face,ed)
        print('Ochre',ed,install(face,face.parent,ed),flush=True)
        render(ctx,ed,'After',0,pose(ed))
        render(ctx,ed,'AfterSide',35,pose(ed))
        render(ctx,ed,'AfterBlink',0,pose(ed,1.))
        if 'full' in sys.argv:
            render(ctx,ed,'Half',0,pose(ed,.5))
            render(ctx,ed,'Reply',0,pose(ed,None,.72,.85,-.28))

