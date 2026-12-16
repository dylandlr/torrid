"""Vey first-person skin finish. Deterministic, original surface art, no service calls.
Use Blender against Art/HandsRig.blend with -- --measure, then run this file with
CPython to bake the atlas. Blender -- --preview draws a contact study in memory.
All outputs are in Art/FirstPerson/Finish. Neither source asset is saved or modified.
"""
from pathlib import Path
import sys
import json
import hashlib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "Art"
OUT = ART / "FirstPerson" / "Finish"
OUT.mkdir(parents=True,exist_ok=True)
MAP = OUT / "T_Palm_BR.png"
BIND = OUT / "Anatomy.json"
N = 2048
KEYS = ("index", "middle", "ring", "pinky", "thumb")


def coords(p):
    """Blender rest XYZ to UE pre-skinned local X, -Y, Z. Returns top-down UV."""
    x,y,z = np.moveaxis(p,-1,0)
    return np.stack((.5+x/36.-.25*np.sign(x), np.clip((50.5-y)/48.,.006,.492)),axis=-1)


def measure():
    import bpy
    bones = bpy.data.objects["SK_Vey_FP_PROXY"].data.bones
    source = ART / "FirstPerson" / "Hands.fbx"
    rec = {"rig": "HandsRig.blend", "fbx_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
           "units": "cm", "projection": "UE local pre-skinned X,Y,Z = artist X,-Y,Z",
           "sample": "U=0.5+P.x/36-0.25*sign(P.x); V=clamp((P.y+50.5)/48,.006,.492)",
           "mix": "lerp(sample(U,V+.5),sample(U,V),saturate(.5+1.12*N.z))",
           "atlas": "RGB = sRGB base, A = linear roughness", "hands": {}}
    for s,t in ((-1,"L"),(1,"R")):
        skin = bpy.data.objects["Skin_PROXY."+t].data
        nails = bpy.data.objects["Nails_PROXY."+t].data
        def values(mesh,attr):
            v=np.empty(len(mesh.vertices)*3,dtype=np.float32)
            mesh.vertices.foreach_get(attr,v)
            return v.reshape((-1,3))
        positions=values(skin,"co")
        nail_v=values(nails,"co")
        axis=values(skin,"normal")
        wrist=np.array(bones["hand."+t].head_local)
        uv=coords(positions)
        assert np.all((uv[:,0]>.006)&(uv[:,0]<.994))
        assert np.all(((uv[:,0]-.5)*s)>.006)
        visible=(positions[:,1]-wrist[1])>-3.55
        assert np.all((uv[visible,1]>.006)&(uv[visible,1]<.492))
        rel=lambda points: (np.asarray(points)-wrist)*np.array([s,1.,1.])
        # Top and bottom share UV0 in the shipped box projection. Count common samples.
        def buckets(k):
            p=np.rint(positions[axis[:,2]*k>.72,:2]*8).astype(int)
            return {tuple(x) for x in p}
        overlap=len(buckets(1)&buckets(-1))
        assert overlap>100
        row=rec["hands"][t]={"side":s, "wrist":wrist.tolist(),
            "shared_xy_buckets_at_1_25mm":overlap, "skin_verts":len(positions),
            "digits":{}}
        for name in KEYS:
            chain=[bones[f"{name}_0{k}.{t}"] for k in (1,2,3)]
            points=rel([bone.head_local for bone in chain]+[chain[-1].tail_local])
            proximal=(points[1]-points[0])[:2]
            proximal/=np.linalg.norm(proximal)
            def local(points,origin,direction):
                d=points[:,:2]-origin[:2]
                return d@direction,d@np.array([direction[1],-direction[0]])
            axial,cross=local(rel(positions),points[0],proximal)
            probe=(np.abs(axial-1.94)<.16)&(np.abs(cross)<1.07)
            radius=np.percentile(np.abs(cross[probe]),97)
            # Choose the actual nail's 200 vertices by proximity to its end phalanx.
            root,tip=points[-2:,:2]
            nail_axis=tip-root
            nail_length=np.linalg.norm(nail_axis)
            nail_axis/=nail_length
            along,side=local(rel(nail_v),root,nail_axis)
            along/=nail_length
            chosen=(np.abs(along-.53)<.43)&(np.abs(side)<.76)
            assert chosen.sum()==200, (name,chosen.sum())
            rim=[]
            slices=np.argsort(along[chosen]).reshape((10,-1))
            for indices in slices:
                axes=along[chosen][indices]
                widths=side[chosen][indices]
                rim.append([float(axes.mean()),float(abs(widths).max())])
            row["digits"][name]={"joints":points.round(6).tolist(),
                "proximal_radius":round(float(radius),5),"nail_profile":np.round(rim,6).tolist()}
        print(t,overlap,"shared regions", {name:d["proximal_radius"] for name,d in row["digits"].items()})
    BIND.write_text(json.dumps(rec,indent=2)+"\n",encoding="utf-8")

def clip(v):
    return np.clip(v,0.,1.)

def fade(a,b,v):
    t=clip((v-a)/(b-a))
    return t*t*(3.-2.*t)

def bell(d,width):
    return np.exp(-np.square(d/width))

def patch(x,y,cx,cy,rx,ry,tilt=0.):
    return np.exp(-np.square((x-cx-(y-cy)*tilt)/rx)-np.square((y-cy)/ry))

def add(tile,mask,change):
    for plane,offset in enumerate(change):
        if offset:
            tile[plane]+=mask*offset

def colour(tile,mask,target):
    for plane,tone in enumerate(target):
        tile[plane]+=mask*(tone-tile[plane])

def line(target,d,opacity,width,wear):
    # One dry, broken stroke bordered by a slender hint of rubbed, lighter skin.
    stain=opacity*(.93+.2*wear)
    core=stain*(.69*bell(d,width)+.31*bell(d,width*2.9))
    add(target,core,(-61,-56,-44,.064))
    add(target,stain*bell(d-width*1.8,width*.72),(12,11,8,-.014))


def section(x,y,points):
    left,right=np.min(points[:,0])-1.5,np.max(points[:,0])+1.5
    bottom,top=np.min(points[:,1])-1.5,np.max(points[:,1])+1.5
    i=np.flatnonzero((x[0]>=left)&(x[0]<=right))
    j=np.flatnonzero((y[:,0]>=bottom)&(y[:,0]<=top))
    return np.s_[j.min():j.max()+1,i.min():i.max()+1]


def digit(target,x,y,mark,name,k,palm,layer,streak,salt,side):
    pts=np.array(mark["joints"],dtype=np.float32)[:,:2]
    radius=mark["proximal_radius"]
    bounds=section(x,y,pts)
    x,y=x[bounds],y[bounds]
    tile=target[(slice(None),*bounds)]
    m=layer[bounds]
    dry=streak[bounds]
    chalk=salt[bounds]
    def frame(j):
        a,b=pts[j],pts[j+1]
        v=b-a
        length=np.linalg.norm(v)
        t=v/length
        dx,dy=x-a[0],y-a[1]
        return dx*t[0]+dy*t[1],dx*t[1]-dy*t[0],length
    for j in range(3):
        along,cross,L=frame(j)
        w=radius*(1.-.074*j)
        ext=fade(-.25,.14,along)*fade(L+.13,L-.12,along)
        lateral=fade(1.3,.64,np.abs(cross/w))
        edge=ext*lateral
        # A thin cool shadow between the digits. Warm exposed joint caps.
        if j==0 and k!=4:
            add(tile,bell(along+.12,.54)*bell((abs(cross)/w)-.89,.25),(-24,-22,-18,.033))
        pad=bell(along-.48*L,L*.37)*bell(cross,w*.76)
        add(tile,pad,(13,9,2,-.035) if palm else (7,6,4,.006))
        add(tile,edge*(.5+.19*dry+.16*m), (3,5,3,.016))
        tip=bell(along-(.75 if j==2 else .46)*L,L*.51)*bell(cross,w*.86)
        if j==2:
            add(tile,tip,(18,-10,-7,-.036) if palm else (12,-9,-5,-.023))
        # Palmar folds are bent and interrupted. Dorsal articulations fan into shorter wrinkles.
        angle=.068*np.sin(1.9*k+2.16*j+.16*side)
        fold=along+.104*cross*cross+angle*cross + .013*m+.007*dry
        strength=(.8 if palm else .58)*fade(1.3,.47,abs(cross/w))
        if j==0 and k==4:
            strength*=.12
        joint=bell(fold,.37+.085*(j==0))*lateral
        add(tile,joint,(1,-15,-11,.026) if palm else (11,-9,-4,.014))
        if palm:
            line(tile,fold,strength,.040+.005*(j==0),dry)
            line(tile,fold+.154-.07*cross*cross,.47*strength,.028,dry)
            if j==1:
                line(tile,fold-.11+.112*cross,.38*strength,.022,dry)
        else:
            for h in (-2,-1,0,1,2):
                layerline=fold+.108*h+.095*np.sin(1.4*h+k*.59)*cross**2
                line(tile,layerline,strength*(.78-.185*abs(h)),.028-.004*abs(h),dry)
            worn=bell(fold+.11,.23)*bell(cross,w*.61)*fade(-.4,1.4,chalk+m*.38)
            add(tile,worn,(19,16,12,.092))
        if j!=2:
            continue
        fraction=along/L
        if palm:
            # A soft whorl broken by the raised pad. The grain is illustrative and invented.
            a=(cross/w)+.09*np.sin(3*fraction)
            b=(fraction-.56)*2.7
            r=np.sqrt(a*a+b*b+.013)
            edge=fade(1.08,.44,r)
            pulp=np.cos(2*np.pi*(r*w/.057+.032*dry+.11*m))
            add(tile,pulp*edge,(3.,3.3,3.7,.028))
            add(tile,tip*(.34+.28*dry+.25*chalk),(16,12,9,.049))
        else:
            # The nail geometry's ten actual cross sections define the bed and pale free edge.
            profile=np.array(mark["nail_profile"],dtype=np.float32)
            width=np.interp(fraction,profile[:,0],profile[:,1]).astype(np.float32)
            shape=np.maximum(abs(cross)-width,np.maximum(.235-fraction,fraction-.86)*L)
            membrane=bell(shape-.014,.065)
            add(tile,membrane,(-36,-32,-27,.045))
            shell=fade(.019,-.023,shape)
            edge=fade(.741,.82,fraction+.052*(cross/w)**2)
            base=fade(.40,.346,fraction+.18*(cross/w)**2)
            shine=bell(cross+.08,.27)+dry*.05
            streaks=np.sin(37*cross+.14*m)+.55*np.sin(78*cross+.38*dry)
            colour(tile,shell,(182.+13*shine+36*edge+14*base+2.*streaks,
                               111.+16*shine+52*edge+28*base+2.*streaks,
                               91.+12*shine+41*edge+26*base+1.7*streaks,
                               .31+edge*.086+base*.040+.009*streaks))
            rim=bell(fraction-.282+.037*(cross/w)**2,.035)*shell
            add(tile,rim,(-24,-17,-15,.076))


def quadrant(mark,palm):
    from scipy.ndimage import map_coordinates
    s=mark["side"]
    rng=np.random.default_rng(7312+s*73+int(palm))
    u=(np.arange(N,dtype=np.float32)+.5)/N
    x,y=np.meshgrid((u-.5)*18.*s,18.5-24.*u)
    # Dabs follow the axis of the tendons. Alternate broad scumbles and broken short strokes.
    def cloud(fx,fy,slant=0.,warp=None):
        dx=x+y*slant
        if warp is not None:
            dx+=warp
        a=rng.standard_normal((fy,fx),dtype=np.float32)
        r=map_coordinates(a,(y*(fy/24.),dx*(fx/18.)),order=1,mode="grid-wrap")
        return r/max(r.std(),.001)
    variation=cloud(9,11)
    mid=cloud(33,41,.26)
    grain=cloud(113,137,-.39)
    streak=cloud(304,70,-.38,.017*grain+.054*mid)
    dry=cloud(550,211,.32,.029*mid)
    fine=rng.standard_normal((N,N),dtype=np.float32)
    # Values are painted in sRGB byte scale. Roughness stays linear.
    tile=np.empty((4,N,N),dtype=np.float32)
    tile[:]=np.array((169.,101.,73.,.516) if palm else (149.,82.,56.,.518),dtype=np.float32)[:,None,None]
    add(tile,variation,(3.9,4.6,4.9,.01))
    add(tile,mid,(4.2,3.9,3.1,.011))
    add(tile,grain,(2.2,1.6,1.4,.009))
    add(tile,streak,(2.9,2.4,1.8,.015))
    add(tile,dry,(1.85,1.98,1.52,.007))
    add(tile,fine,(1.38,1.15,.87,.003))
    # Wrist, palm and dorsal marks stay registered across both career and movement.
    zone=np.s_[:, :]
    ids=np.flatnonzero(y[:,0]<10.8)
    zone=np.s_[ids[0]:,:]
    field=tile[:,ids[0]:,:]
    a,b,m,r,g=x[zone],y[zone],mid[zone],streak[zone],grain[zone]
    fine_warp=.019*m+.009*g+.005*r
    region=fade(4.36,2.87,abs(a))
    add(field,fade(1.15,-2.23,b),(-13,-9,-7,.018))
    add(field,patch(a,b,-1,-.2,1.04,3.7,.14),(-7,-3,1,.013))
    if palm:
        # Pear-coloured pressure points and a cooler hollow flanked by flushed thenar pads.
        add(field,patch(a,b,1.79,3.21,1.59,2.58,.28),(17,7,6,-.032))
        add(field,patch(a,b,-2.12,3.1,1.05,2.83,-.24),(14,3,4,-.021))
        add(field,patch(a,b,-.6,4.4,1.66,2.4,.11),(-9,2,4,.025))
        add(field,patch(a,b,.32,6.7,3.84,1.25,-.1),(18,14,11,-.018))
        add(field,patch(a,b,.39,1.03,2.12,.62),(-12,-8,-4,.017))
        # The three major creases follow the sculpt in hands_surface.py.
        for d,width,opacity in (
          (b+.13+.038*a*a,.047,region*.69),
          (b+.57+.026*a*a,.031,region*.47),
          (a+.09-.194*(b-2.07)**2,.054,.93*fade(1.14,2.14,b)*fade(6.56,5.8,b)),
          (b-5.47+.167*a-.05*a*a,.046,.94*fade(2.25,1.25,a)*fade(-3.93,-2.76,a)),
          (b-6.42-.19*a+.011*a*a,.039,.82*fade(-1.,-.18,a)*fade(3.65,2.57,a))):
            line(field,d+fine_warp,opacity,width,r)
        for j in range(17):
            # Smaller offset cuts terminate in the palm. A different rhythm for each hand.
            x0,y0=rng.uniform([-2.69,1.4],[2.91,6.8])
            yaw=rng.uniform(-1.6,1.55)
            span=rng.uniform(.42,1.38)
            dist=(a-x0)*np.cos(yaw)+(b-y0)*np.sin(yaw)
            away=(b-y0)*np.cos(yaw)-(a-x0)*np.sin(yaw)
            line(field,dist+.14*away*away+fine_warp,.36*bell(away,span),.026,r)
        for digit_data in mark["digits"].values():
            jx,jy=digit_data["joints"][0][:2]
            pad=patch(a,b,jx,jy-.93,.69,.70)
            add(field,pad,(14,10,1,.03))
            add(field,pad*fade(-.4,1.21,.38*m+.38*g+.51*r),(17,23,20,.071))
    else:
        # Muted veins with graduated edges are broken up where the hand narrows.
        add(field,patch(a,b,.23,4.42,2.41,3.37,-.21),(3,8,11,.003))
        for j in range(4):
            end=mark["digits"][KEYS[j]]["joints"][0]
            d=a-.58*end[0]-end[0]*b*.050+.12*np.sin(b*.8+j)+fine_warp
            stretch=bell(b-4,4.97)
            add(field,bell(d,.26)*stretch,(8.1,7.5,6.4,-.032))
            add(field,bell(d-.45-.19*np.sin(b*1.64+j),.15)*stretch,(-10,-4,-.8,.024))
        if s<0:
            # Thin, old pale mark at the heel of one hand.
            add(field,bell(b-2.35-.69*a+.06*a*a+.012*g,.045)*bell(a+1.21,.85),(33,26,18,.029))
        else:
            add(field,bell(a-1.71-.36*b+fine_warp,.055)*bell(b-1.56,.42),(23,19,16,.038))
    for j,name in enumerate(KEYS):
        digit(tile,x,y,mark["digits"][name],name,j,palm,mid,streak,grain,s)
    # Shallow scattered pigment flecks. No directional light or specular highlight baked in.
    count=54 if palm else 180
    for a,b in rng.uniform((-3.57,-3.37),(3.64,9.34),(count,2)):
        i=round((a*s/18+.5)*N)
        j=round((18.5-b)/24*N)
        patchbox=np.s_[j-19:j+20,i-19:i+20]
        size=rng.uniform(.023,.078)
        speck=patch(x[patchbox],y[patchbox],a,b,size,size*.86,.17)
        add(tile[:,j-19:j+20,i-19:i+20],speck*rng.uniform(.39,.97),(-31,-25,-18,.025))
    tile[3]=np.clip(tile[3],.21,.72)*255.
    return np.clip(np.rint(np.moveaxis(tile,0,2)),0,255).astype(np.uint8)


def make():
    from PIL import Image
    data=json.loads(BIND.read_text(encoding="utf-8"))
    assert data["fbx_sha256"]==hashlib.sha256((ART/"FirstPerson"/"Hands.fbx").read_bytes()).hexdigest()
    canvas=np.empty((2*N,2*N,4),dtype=np.uint8)
    for j in range(2):
        for i,side in enumerate(("L","R")):
            print("Painting",side,("palm","back")[j],flush=True)
            canvas[j*N:(j+1)*N,i*N:(i+1)*N]=quadrant(data["hands"][side],j==0)
    Image.fromarray(canvas).save(MAP,compress_level=4)
    print("Baked",MAP,MAP.stat().st_size,flush=True)

def validate():
    from PIL import Image
    data=json.loads(BIND.read_text(encoding="utf-8"))
    with Image.open(MAP) as tex:
        assert tex.mode=="RGBA" and tex.size==(N*2,N*2)
        image=np.asarray(tex)
    def texel(t,side,xy,dorsal):
        p=side*np.array([xy[0],0.,0.])+np.array(t["wrist"])+np.array([0.,xy[1],0.])
        uv=coords(p)
        return image[round((uv[1]+dorsal*.5)*2*N),round(uv[0]*2*N)]
    tests=0
    for h in data["hands"].values():
        k=h["side"]
        for name,d in h["digits"].items():
            q=np.array(d["joints"])
            plate=q[2]+(q[3]-q[2])*.55
            nail=texel(h,k,plate,True)
            pad=texel(h,k,plate,False)
            assert 60<nail[3]<100 and int(pad[3])-int(nail[3])>=12,(name,nail,pad)
            assert np.any(nail!=pad)
            tests+=1
        assert texel(h,k,[1.87,3.14],False)[0]>texel(h,k,[1.87,3.14],True)[0]
    print("PASS",tests,"pads and nail beds, 4K RGBA",flush=True)

def preview():
    import bpy
    image=bpy.data.images.load(str(MAP))
    image.alpha_mode="CHANNEL_PACKED"
    image.colorspace_settings.name="sRGB"
    for o in bpy.data.objects:
        if not (o.name.startswith("Skin_PROXY") or o.name.startswith("Nails_PROXY")):
            continue
        mesh=o.data
        def values(collection,field,width=3,kind=np.float32):
            tmp=np.empty(len(collection)*width,dtype=kind)
            collection.foreach_get(field,tmp)
            return tmp.reshape((-1,width))
        raw=coords(values(mesh.vertices,"co"))
        loops=values(mesh.loops,"vertex_index",1,np.int32).ravel()
        wet=clip(.5+1.12*values(mesh.vertices,"normal")[:,2])
        if o.name.startswith("Nails_PROXY"):
            wet[:]=0
        blend=mesh.attributes.new("Palmar",type="FLOAT",domain="POINT")
        blend.data.foreach_set("value",wet.astype(np.float32))
        mat=bpy.data.materials.new("Finish_"+o.name)
        mat.use_nodes=True
        nodes=mat.node_tree.nodes
        wire=mat.node_tree.links.new
        tex=[]
        for j,key in enumerate(("Dorsal","Palmar")):
            uv=mesh.uv_layers.new(name=key+"UV")
            uvdata=raw[loops].copy()
            uvdata[:,1]=1.-uvdata[:,1]-(1-j)*.5
            uv.data.foreach_set("uv",uvdata.astype(np.float32).ravel())
            src=nodes.new("ShaderNodeUVMap")
            src.uv_map=uv.name
            rgb=nodes.new("ShaderNodeTexImage")
            rgb.image=image
            wire(src.outputs[0],rgb.inputs["Vector"])
            tex.append(rgb)
        attr=nodes.new("ShaderNodeAttribute")
        attr.attribute_name="Palmar"
        bs=nodes.get("Principled BSDF")
        for idx,slot in ((0,"Base Color"),(1,"Roughness")):
            mix=nodes.new("ShaderNodeMixRGB")
            wire(attr.outputs["Fac"],mix.inputs[0])
            wire(tex[0].outputs[idx],mix.inputs[1])
            wire(tex[1].outputs[idx],mix.inputs[2])
            wire(mix.outputs[0],bs.inputs[slot])
        if o.name.startswith("Skin_PROXY"):
            bs.inputs["Subsurface Weight"].default_value=.094
            bs.inputs["Subsurface Scale"].default_value=.21
            noise=nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value=197.
            noise.inputs["Detail"].default_value=3.
            bump=nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value=.195
            bump.inputs["Distance"].default_value=.021
            wire(noise.outputs["Fac"],bump.inputs["Height"])
            wire(bump.outputs["Normal"],bs.inputs["Normal"])
        for i in range(len(mesh.materials)):
            mesh.materials[i]=mat
    scene=bpy.context.scene
    rig=bpy.data.objects["SK_Vey_FP_PROXY"]
    scene.render.resolution_x=1600
    scene.render.resolution_y=900
    scene.cycles.samples=20
    if "--sheet" in sys.argv:
        # Inspect nail beds and palm registration in a neutral frontal view.
        from mathutils import Matrix
        import math
        members=[o for o in bpy.data.objects if o.name.startswith(("Nails_PROXY","Skin_PROXY","Cuff_PROXY"))]
        for obj in list(bpy.data.objects):
            if obj.type in ("MESH","LIGHT"):
                obj.hide_render=True
        for obj in members:
            s=-1 if obj.name.endswith(".L") else 1
            for side in (0,1):
                twin=obj.copy()
                twin.modifiers.clear()
                twin.parent=None
                twin.hide_render=False
                scene.collection.objects.link(twin)
                cx=(-16.+8.*s) if not side else (16.-8.*s)
                twin.matrix_world=(Matrix.Translation((cx,0.,0.)) @ Matrix.Rotation(side*math.pi,4,'Y') @
                                   Matrix.Translation((-18.*s,-38.,40.)))
        for position,tint,energy,diameter in [((-18,-3,47),(1.,.77,.65),31000,42),
                                               ((21,7,51),(.72,.86,1.),46000,50)]:
            lum=bpy.data.lights.new("Daylight","AREA")
            lum.energy=energy
            lum.color=tint
            lum.shape="DISK"
            lum.size=diameter
            light=bpy.data.objects.new("Skylight",lum)
            scene.collection.objects.link(light)
            light.location=position
        scene.camera.data.type="ORTHO"
        scene.camera.data.ortho_scale=65.
        scene.camera.rotation_euler=(0.,0.,0.)
        scene.camera.location=(0.,0.,66.)
        scene.render.resolution_x=2240
        scene.render.resolution_y=960
        scene.render.filepath=str(OUT/"Palms.jpg")
        bpy.ops.render.render(write_still=True)
        return
    for name,k,path in (("seed",51,"Seed"),("listen_wait",82,"Listen")):
        act=bpy.data.actions[name]
        rig.animation_data.action=act
        rig.animation_data.action_slot=act.slots[0]
        scene.frame_set(k)
        scene.render.filepath=str(OUT/(path+".jpg"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    if "--measure" in sys.argv:
        measure()
    elif "--preview" in sys.argv:
        preview()
    else:
        if "--check" not in sys.argv:
            make()
        validate()
