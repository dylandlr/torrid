"""Blender centimetre-space binding for the Court cast. Original tailor patterns,
no remote dependencies. Coordinates used for the kinematics are Unreal XYZ.
The Keeper's filigree is one casting with the glass, so only the fingertips yield.
"""
from pathlib import Path
import math, struct
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
MODELS=ROOT/'Content/Models'
WRISTS={
    'Iona':[(-4.0,-25.5,83),(-4.,25.,83)],
    'Mara':[(-10.3,-24.1,86),(-6.1,26.7,86)],
    'Sef':[(-1.5,-30.2,93),(0.,29.35,93)],
    'Keeper':[(-31.,-14.8,171.),(-31.,14.8,171.)]}
NAMES=['Thumb','Index','Middle','Ring','Little']

def colour_bank(name,atlas=None):
    # Reuse measured material swatches from the same garment's packed atlas.
    # Minimise the colour error at three scales to suppress unrelated mip bleed.
    target={
        'Iona':[(45,30,29),(68,44,34),(103,74,43),(177,123,52),(122,26,25)],
        'Sef':[(45,35,32),(73,55,42),(135,88,66),(169,118,91),(122,98,74)],
        'Mara':[(49,29,19),(77,49,27),(124,81,39),(171,127,61),(121,56,21)]}[name]
    with Image.open(atlas or ROOT/f'Art/Figures/{name}Color.png') as img:
        pix=np.array(img.convert('RGB'),dtype='float32')
    h,w=pix.shape[:2]
    a=pix[12:-12:5,12:-12:5]
    box=[pix[12+i:h-12+i:5,12+j:w-12+j:5] for i,j in [(5,0),(-5,0),(0,5),(0,-5),(2,2),(-2,-2)]]
    result=[]
    for color in target:
        dist=np.sum((a-color)**2,axis=2)
        for b in box: dist+=.18*np.sum((b-color)**2,axis=2)
        y,x=np.unravel_index(np.argmin(dist),a.shape[:2])
        result.append([(12.5+5*x)/w,(12.5+5*y)/h])
    return np.array(result)

def bind_keeper(p):
    pivots=[]
    data=np.zeros_like(p)
    data[:,0]=-1
    for wrist in WRISTS['Keeper']:
        side=np.sign(wrist[1])
        pivots.append(wrist)
        dist=np.full(len(p),9.)
        # Five separate channels, each normal to a row of metal finger plates.
        for f in range(5):
            a=np.array([-36.5,side*(10+f*.48),183-2.06*f])
            tip=np.array([-41.9,side*(.64+f*.32),191.8-2.63*f])
            if f==0:
                a=np.array([-33.,side*12.,184.7])
                tip=np.array([-38.8,side*6.5,193.8])
            # Both outer plates end against the glass before the centreline.
            # Fit those chains to the exposed portion of their individual plates.
            if f==4:tip=a+.538*(tip-a)
            if f==0 and side<0:tip=a+.46*(tip-a)
            d=tip-a
            for t in [0,.46,.78]: pivots.append(a+t*d)
            t=np.clip(((p-a)*d).sum(1)/(d@d),0,1)
            r=np.linalg.norm(p-a-t[:,None]*d,axis=1)
            mask=(r<dist)&(r<2.7)&(t>0)&(p[:,1]*side>0)
            data[mask]=np.column_stack((np.full(mask.sum(),f),t[mask]*3,(1-r[mask]/2.7)**2))
            dist[mask]=r[mask]
    return data,pivots

def tailor(name,bl,smooth,uv,tri,custom=None):
    output,dest,wrists=custom if custom is not None else (name,MODELS,WRISTS[name])
    points=bl[:,[1,0,2]]*100
    if name=='Keeper':
        data,pivots=bind_keeper(points)
        first=0
    else:
        # Cut to the inside of the old cuff. Leave the hanging book, satchel
        # and hems outside the pattern. Mara's satchel arm sits behind its strap.
        x,y,z=points[tri].mean(axis=1).T
        discard=np.zeros(len(z),dtype=bool)
        for wx,wy,wz in wrists:
            region=(z<wz+.62)&(z>wz-21.5)
            if name=='Iona': region&=(abs(y-wy)<4.85)&(abs(x-wx)<6.7)
            if name=='Sef': region&=(abs(y-wy)<8.3)&(x>-9.7)&(x<6.)
            if name=='Mara':
                if wy>0: region&=(y>22.9)&(x>-12.5)&(x<-2.45)
                else: region&=(y<-19.15)&(x<-6.06)&(x>-15.12)&(z>71.5)
            discard|=region
        tri=tri[~discard]
        kept,index=np.unique(tri.ravel(),return_inverse=True)
        tri=index.reshape(-1,3).astype('<i4')
        bl,smooth,uv=bl[kept],smooth[kept],uv[kept]
        first=len(bl)
        V,N,Tex,F,R,P,colors=[],[],[],[],[],[],[]
        bank=colour_bank(name,dest/(output+'Color.png') if custom is not None else None)
        size={'Iona':.955,'Mara':.929,'Sef':1.062}[name]
        for wrist in wrists:
            side=np.sign(wrist[1])
            P.append(wrist)
            # Palm in u across the knuckles, v toward the back of the hand,
            # w from the radius to the fingertips.
            turn={'Iona':.21,'Mara':.29,'Sef':.49}[name]
            if name=='Mara' and side<0:turn=-.18
            c,s=math.cos(turn),math.sin(turn)
            basis=np.array([[c,side*s,0],[-s,side*c,0],[0,0,-1]])
            def point(q): return np.array(wrist)+size*np.array(q)@basis
            def loft(rows,f=-2,res=14):
                # Each elliptical section is orthogonal to the local centreline.
                start=len(V)
                path=np.array([r[:3] for r in rows])
                for i,row in enumerate(rows):
                    _,_,_,ru,rv,mat,chain=row
                    axis=path[min(i+1,len(path)-1)]-path[max(i-1,0)]
                    axis/=max(np.linalg.norm(axis),1.e-8)
                    cross=np.cross(axis,[1,0,0])
                    cross/=max(np.linalg.norm(cross),1.e-8)
                    right=np.cross(cross,axis)
                    for j in range(res):
                        angle=math.tau*j/res
                        ca,sa=math.cos(angle),math.sin(angle)
                        # Flatten the dorsal surface between the tendons.
                        offset=right*ca*ru+cross*sa*rv
                        V.append(point(path[i]+offset))
                        n=(right*ca*rv+cross*sa*ru)@basis
                        N.append(n/np.linalg.norm(n))
                        Tex.append(.0015*np.array([ca,sa]))
                        colors.append(mat)
                        R.append([f,chain,1])
                        if i:
                            a=start+(i-1)*res+j
                            b=start+(i-1)*res+(j+1)%res
                            F.extend([(a,b,b+res),(a,b+res,a+res)])
                for j in range(1,res-1):
                    end=start+(len(path)-1)*res
                    F.extend([(start,start+j+1,start+j),(end,end+j,end+j+1)])
            loft([(0,0,-2.1,3.25,2.53,0,0),(0,0,-.4,3.43,2.58,0,0),
                  (0,0,1.7,3.28,2.26,1,0),(-.18,-.1,3.9,3.96,2.14,0,0),
                  (-.15,-.18,6.2,4.22,1.99,0,0),(-.12,-.2,7.6,4.05,1.76,0,0),
                  (-.31,-.3,8.57,3.69,1.37,0,0),(-.48,-.4,9.13,2.62,.63,0,0)],res=24)
            # Folded cuff and two piping rows.
            for pos,thick,ru,rv,dye in [(-.18,2.03,4.24,3.23,1),(-.94,.31,4.31,3.33,4 if name=='Sef' else 3),(.69,.2,4.25,3.28,2)]:
                loft([(0,0,pos+t*thick,ru*r,rv*r,dye,0) for t,r in [(-.55,.93),(-.34,1.),(.34,1.),(.55,.93)]],res=24)
            # Hand-worked cuff studs and a double row of offset tack stitches.
            for i in range(16):
                th=math.tau*i/16
                u,v=4.14*math.cos(th),3.16*math.sin(th)
                loft([(u,v,t-.11,r,r,3 if name!='Sef' else 2,0)
                      for t,r in [(-.218,.098),(-.106,.199),(.106,.199),(.218,.098)]],res=9)
            for k in (-1,1):
                for j in range(7):
                    p=2.3+.64*j
                    u=k*(.66+.057*p)
                    v=2.23-.08*p
                    loft([(u,v,p,.043,.064,2,0),(u+.093*k,v-.026,p+.31,.04,.056,2,0)],res=6)
            for f in range(5):
                thumb=f==0
                radius=[1.13,1.,1.04,.96,.83][f]
                base=np.array([-3.,-.6,3.4]) if thumb else np.array([(-2.94,-.91,1.08,2.87)[f-1],-.16,[8.03,8.3,7.98,7.22][f-1]])
                joints=[base]
                paths=([3.11,2.44,2.38] if thumb else np.array([3.62,2.44,1.95])*[0,.965,1.044,.986,.81][f])
                for k,length in enumerate(paths):
                    a=np.deg2rad(([28,29,40] if thumb else [6+f*2,15+f*4,21+f*6])[k])
                    fan=([-35,-21,-1][k] if thumb else [-5.,-1.6,1.9,5.4][f-1])
                    direction=np.array([math.sin(math.radians(fan)),-math.sin(a),math.cos(a)])
                    joints.append(joints[-1]+length*direction/np.linalg.norm(direction))
                P.extend(point(pt) for pt in joints[:-1])
                shape=[(-.38,.41),(-.16,.92),(0.,1.07),(.18,1.01),(.64,.91),(.86,.94),(.98,1.),(1.08,.98),(1.18,.89),(1.69,.81),(1.91,.86),(2.,.88),(2.1,.83),(2.29,.8),(2.68,.75),(2.86,.6),(2.96,.39),(3.,.081)]
                rows=[]
                for u,r in shape:
                    k=max(0,min(int(u),2))
                    p=joints[k]+(u-k)*(joints[k+1]-joints[k])
                    mat=1 if u in [.98,2.] else 0
                    if name=='Sef' and u>=1.18:
                        mat=2 if u<2.68 else 3
                        r*=.91
                    rows.append((*p,r*radius,r*radius*1.035,mat,u))
                loft(rows,f)
                # Graded glove stitching over the extensor tendons.
                if not thumb:
                    line=[]
                    for t,dep in [(.0,1.96),(.28,1.94),(.61,1.84),(.84,1.62),(1.,1.26)]:
                        line.append((base[0]*(.57+.43*t),dep-.59*(abs(base[0])/3)**2,2.4+5.*t,.102,.116,1,0))
                    loft(line,res=7)
                if (name=='Iona' and f==3) or (name=='Sef' and f>0):
                    rows=[]
                    t0=.44 if name=='Iona' else 1.06
                    for off,r in [(-.073,.96),(-.055,1.07),(.055,1.07),(.073,.96)]:
                        t=t0+off
                        k=int(t)
                        p=joints[k]+(t-k)*(joints[k+1]-joints[k])
                        rows.append((*p,r*radius,r*radius,3 if name=='Iona' else 4,t))
                    loft(rows,f)
        # Split UV islands where leather meets a stud or exposed skin.
        # Interpolating across unrelated atlas swatches makes stripes.
        idx={}
        for j,face in enumerate(F):
            dye=colors[max(face)]
            row=[]
            for k in face:
                if colors[k]!=dye:
                    if (k,dye) not in idx:
                        idx[k,dye]=len(V)
                        V.append(V[k]);N.append(N[k]);Tex.append(Tex[k]);R.append(R[k]);colors.append(dye)
                    k=idx[k,dye]
                row.append(k)
            F[j]=row
        Tex=np.asarray(Tex)+bank[colors]
        # Local outward normals determine winding before the handedness change.
        extra=np.asarray(V)[:,[1,0,2]]*.01
        norm=np.asarray(N)[:,[1,0,2]]
        faces=np.asarray(F,dtype='<i4')
        a,b,c=extra[faces].transpose(1,0,2)
        flip=(np.cross(b-a,c-a)*norm[faces].mean(axis=1)).sum(1)<0
        faces[flip]=faces[flip,::-1]
        bl=np.vstack([bl,extra]).astype('<f4')
        smooth=np.vstack([smooth,norm])
        uv=np.vstack([uv,Tex]).astype('<f4')
        tri=np.vstack([tri,faces+first]).astype('<i4')
        data,pivots=R,P
    with (dest/(output+'.rig')).open('wb') as fp:
        fp.write(struct.pack('<4siii',b'RIG1',len(bl),first,len(pivots)))
        fp.write(np.asarray(pivots,dtype='<f4').tobytes())
        fp.write(np.asarray(data,dtype='<f4').tobytes())
    return bl,smooth,uv,tri,(first,np.asarray(data),np.array(pivots))

def groups(obj,binding):
    start,data,pivots=binding
    for side,suffix in [(-1,'L'),(1,'R')]:
        sign=np.array([v.co.x*side>0 for v in obj.data.vertices[start:]])
        for f,label in enumerate(NAMES):
            for k in range(3):
                ids=np.where((data[:,0]==f)&sign&(np.clip(data[:,1].astype(int),0,2)==k))[0]
                if len(ids):
                    group=obj.vertex_groups.new(name=f'{label}.{k+1:02d}.{suffix}')
                    group.add((ids+start).tolist(),1,'REPLACE')
    obj['Joint centres (cm, XYZ Unreal)']=pivots.flatten().tolist()
