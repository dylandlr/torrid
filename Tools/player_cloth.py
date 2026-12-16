"""Bake fitted, collision-constrained oilskin apron panels on the player skeleton.

Run in Blender after the other body channels have been keyed. Units are cm.
The lattice moves in armature space. Its motion is reduced to the two existing
apron bones for FBX. The bake has no runtime dependency on Blender physics.
"""
import math
import numpy as np
import bpy
from mathutils import Matrix, Quaternion, Vector

FPS=60
SUBSTEPS=3
SOLVES=3
COLS=5
ROWS=4
H=1./(FPS*SUBSTEPS)
GRAVITY=Vector((0.,0.,-981.))
# Radius of a trousered thigh, including a few mm of ease, tapering towards the knee.
TOP=11.7
TAPER=2.8

def _patch(belt,side):
    """Read the actual cut, including its weighted hem, before welt/stud islands."""
    group=belt.vertex_groups['flap'+side].index
    verts=belt.data.vertices
    first=next(v.index for v in verts if any(g.group==group for g in v.groups))
    # loom.Pattern.panel section of player_body.patch, from hem to belt.
    rows=39
    cols=27
    section=[verts[first+i] for i in range(rows*cols)]
    if abs(section[-1].co.z-section[-cols].co.z)>.05 or section[-1].co.z-section[0].co.z<14:
        raise ValueError('Apron cut has changed, update simulation sampling')
    cloth=[verts[first+j*cols+i].co.copy() for j in (38,26,13,0) for i in (0,6,13,20,26)]
    # Denser set of skinned contact witnesses spanning both edges and the hem.
    pins=[]
    for j in range(0,rows,3):
        for i in (0,3,6,10,13,16,20,23,26):
            v=section[j*cols+i]
            w=next((g.weight for g in v.groups if g.group==group),0.)
            if w>=.62:pins.append((v.co.copy(),w))
    return cloth,pins

def _springs(rest):
    result=[]
    # Vertical and warp stretch constraints, diagonals for shear, longer spans for flex.
    for j in range(ROWS):
        for i in range(COLS):
            a=j*COLS+i
            for di,dj,k in ((0,1,.94),(1,0,.86),(-1,1,.48),(1,1,.48),(0,2,.18),(2,0,.28)):
                if not (0<=i+di<COLS and j+dj<ROWS) or j+dj==0:continue
                b=(j+dj)*COLS+i+di
                result.append((a,b,(rest[b]-rest[a]).length,k if a<COLS else .5*k))
    return result

def _contact(point,hip,axis,inv):
    t=min(1.,max(0.,(point-hip).dot(axis)*inv))
    n=point-(hip+t*axis)
    d=n.length
    radius=TOP-TAPER*t
    if d<radius:return n*(1./max(d,1.e-6)),radius-d
    return None

def _lattice(rest,motion,wind):
    links=_springs(rest)
    start=motion[0][0]
    p=[start@v for v in rest]
    old=[v.copy() for v in p]
    hits=0
    stretch=0.
    frames=[]
    count=len(motion)
    # Repeat an integral number of cycles before recording, including contacts.
    settle=max(1,math.ceil(110/count))
    for step in range(-settle*count,count):
        src,h0,k0=motion[(step-1)%count]
        dst,h1,k1=motion[step%count]
        for sub in range(1,SUBSTEPS+1):
            t=sub/SUBSTEPS
            pelvis=src.lerp(dst,t)
            hip=h0.lerp(h1,t)
            axis=k0.lerp(k1,t)-hip
            inv=1./axis.length_squared
            for i,v in enumerate(rest):
                x=pelvis@v
                if i<COLS:
                    p[i]=x
                    continue
                # Damped Verlet prediction, gravity and a soft seam restoring moment.
                v0=p[i]
                drag=(v0-old[i])*math.exp(-7.*H)
                spring=365. if i<2*COLS else 49.
                p[i]=v0+drag+(GRAVITY+wind+(x-v0)*spring)*(H*H)
                old[i]=v0
            for _ in range(SOLVES):
                for i,j,width,k in links:
                    v=p[j]-p[i]
                    correction=v*(k*(1.-width/max(v.length,.0001)))
                    p[j]-=correction
                    if i>=COLS:p[i]+=correction
                for i in range(COLS,COLS*ROWS):
                    contact=_contact(p[i],hip,axis,inv)
                    if contact:
                        n,depth=contact
                        p[i]+=n*depth
                        if step>=0:hits+=1
        if step>=0:
            for i,j,width,_ in links:
                if abs(j-i)==COLS:stretch=max(stretch,abs((p[i]-p[j]).length/width-1.))
            back=dst.inverted()
            frames.append([back@v for v in p[COLS:]])
    return frames,hits,stretch

def _rotation(rest,now,anchor):
    """Least-squares rigid fit about the sewn anchor. Disallow mirrored solutions."""
    source=np.array([tuple(p-anchor) for p in rest[COLS:]])
    target=np.array([tuple(p-anchor) for p in now])
    u,_,vt=np.linalg.svd(target.T@source)
    if np.linalg.det(u@vt)<0:u[:,-1]*=-1.
    q=Matrix(u@vt).to_quaternion()
    if q.w<0:q.negate()
    return q

def _limits(q):
    # Bound twisting about the seam so a fast knee lift cannot invert the panel.
    x,y,z=q.to_exponential_map()
    return Quaternion(Vector((max(-.95,min(.92,x)),max(-.50,min(.50,y)),max(-.27,min(.27,z)))))

def _fit(q,pins,anchor,pose):
    """Recheck on weighted skin samples after reducing the cloth to one bone."""
    mat,hip,knee=pose
    invmat=mat.inverted()
    hip,knee=invmat@hip,invmat@knee
    axis=knee-hip
    inv=1./axis.length_squared
    for it in range(10):
        error=0.
        for point,w in pins:
            arm=point-anchor
            swept=q@arm
            contact=_contact(point+(swept-arm)*w,hip,axis,inv)
            if not contact:continue
            n,depth=contact
            error=max(depth,error)
            if depth>.004:
                gradient=swept.cross(n)*w
                correction=gradient*(depth/(.25+gradient.length_squared))
                q=_limits(Quaternion(correction)@q)
        if error<.008:break
    worst=0.
    for point,w in pins:
        arm=point-anchor
        contact=_contact(point+(q@arm-arm)*w,hip,axis,inv)
        if contact:worst=max(worst,contact[1])
    return q,worst

def _solve(rest,pins,anchor,motion,wind):
    dynamic,hits,stretch=_lattice(rest,motion,wind)
    raw=[_rotation(rest,frame,anchor) for frame in dynamic]
    fitted=[_fit(_limits(q),pins,anchor,sample)[0] for q,sample in zip(raw,motion)]
    track=[]
    residual=0.
    for j,pose in enumerate(motion):
        nearby=fitted[j-1].slerp(fitted[(j+1)%len(fitted)],.5)
        q,err=_fit(fitted[j].slerp(nearby,.51),pins,anchor,pose)
        track.append(q)
        residual=max(residual,err)
    degrees=lambda a,b:math.degrees(a.rotation_difference(b).angle)
    step=max(degrees(q,track[i-1]) for i,q in enumerate(track))
    excursion=max(degrees(q,track[0]) for q in track)
    assert np.isfinite(np.array([tuple(q) for q in track])).all()
    stats=dict(particle_contact_projections=hits,peak_vertical_strain=round(stretch,5),
               maximum_proxy_overlap_cm=round(residual,5),excursion_deg=round(excursion,4),
               peak_step_deg=round(step,4),witness_count=len(pins))
    return track,stats

def simulate(rig,key,N,parts):
    """Bake frames 1 to N+1, including an exact duplicate of the loop start."""
    scene=bpy.context.scene
    assert scene.render.fps==FPS and N>1
    assert rig.data.pose_position=='POSE'
    belt=next(o for o in parts if o.name=='SK_Rigger_Belt')
    sides=('_L','_R')
    samples={s:[] for s in sides}
    pelvis=rig.pose.bones['pelvis']
    inverse=pelvis.bone.matrix_local.inverted()
    # Sample only upstream channels. Existing apron tracks are never fed into the solve.
    for f in range(1,N+1):
        scene.frame_set(f)
        p=pelvis.matrix@inverse
        for s in sides:
            thigh=rig.pose.bones['thigh'+s]
            samples[s].append((p,thigh.head.copy(),thigh.tail.copy()))
    # Relative air load in the in-place walk and sprint. +Y points behind this character.
    wind=Vector((0.,{'Walk':58.,'Sprint':174.}.get(key,0.),0.))
    report=dict(fps=FPS,substeps=SUBSTEPS,particles_per_panel=COLS*ROWS,solver='Verlet_PBD')
    for s in sides:
        flap=rig.pose.bones['flap'+s]
        bind=flap.bone.matrix_local.to_quaternion()
        rest,pins=_patch(belt,s)
        track,report[s]=_solve(rest,pins,flap.bone.head_local.copy(),samples[s],wind)
        flap.rotation_mode='QUATERNION'
        for f,q in enumerate(track+[track[0]],1):
            flap.rotation_quaternion=bind.inverted()@q@bind
            flap.keyframe_insert(data_path='rotation_quaternion',frame=f)
    scene.frame_set(1)
    print('PLAYER_CLOTH',key,report,flush=True)
    return report

