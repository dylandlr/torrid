"""Bake and compose the golden heron's 4K surface set from its own packed atlas.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/heron_maps.py   (stage 1, bake)
python -B Tools/heron_maps.py                                                                        (stage 2, compose)

Stage 1 (Cycles): ambient occlusion and surface cavity (pointiness) baked from SK_Heron into
Art/Heron/Bake_AO.png and Bake_Cavity.png, plus a slot id map (Bake_Slot.png) and a part-seed map.
Stage 2 (numpy): T_Heron_Base / T_Heron_Normal (DirectX) / T_Heron_MR (AO, roughness, metallic):
chased gold with engraved scrollwork relief on the plates, dark iron frames and gears, verdigris
collecting in occluded feather recesses and plate seams, sapphire glass with a lit core.
Everything is procedural from this file and the bake; no projection from the fal shell, whose
form the rebuild does not share. Heron.json gains the map hashes.
"""
from pathlib import Path
import json,hashlib,sys
import numpy as np
try:
    import bpy
except ImportError:
    bpy=None
R=Path(__file__).resolve().parents[1];OUT=R/'Art/Heron'
N=4096
if bpy is not None:
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'Heron.blend'),load_ui=False)
    S=bpy.context.scene;obj=bpy.data.objects['SK_Heron'];rig=bpy.data.objects['Armature']
    rig.data.pose_position='REST';bpy.context.view_layer.update()
    S.render.engine='CYCLES';S.cycles.samples=24;S.cycles.use_denoising=False
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        if any(d.use for d in prefs.devices):S.cycles.device='GPU'
    except Exception:pass
    S.cycles.bake_type='AO';S.render.bake.margin=8;S.render.bake.use_clear=True
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    def target(name):
        img=bpy.data.images.new(name,N,N,float_buffer=False);img.colorspace_settings.name='Non-Color'
        for m in obj.data.materials:
            node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=img;node.name='Bake';m.node_tree.nodes.active=node
        return img
    def save(img,name):
        img.filepath_raw=str(OUT/(name+'.png'));img.file_format='PNG';img.save()
    def drop():
        for m in obj.data.materials:
            node=m.node_tree.nodes.get('Bake')
            if node:m.node_tree.nodes.remove(node)
    # Stage 1a: AO
    img=target('AO');bpy.ops.object.bake(type='AO');save(img,'Bake_AO');drop()
    # Stage 1b: cavity through an emission of geometry pointiness, and slot id through material colour.
    S.cycles.bake_type='EMIT'
    stash=[]
    for k,m in enumerate(obj.data.materials):
        tree=m.node_tree;out=tree.nodes.get('Material Output')
        stash.append((m,out.inputs[0].links[0].from_socket if out.inputs[0].links else None))
        geo=tree.nodes.new('ShaderNodeNewGeometry');emit=tree.nodes.new('ShaderNodeEmission');emit.name='CavityEmit'
        tree.links.new(geo.outputs['Pointiness'],emit.inputs['Color']);tree.links.new(emit.outputs[0],out.inputs[0])
    img=target('Cavity');bpy.ops.object.bake(type='EMIT');save(img,'Bake_Cavity');drop()
    for k,(m,_) in enumerate(stash):
        tree=m.node_tree;emit=tree.nodes.get('CavityEmit');rgb=tree.nodes.new('ShaderNodeRGB')
        rgb.outputs[0].default_value=((k+1)/8.,(k+1)/8.,(k+1)/8.,1.);tree.links.new(rgb.outputs[0],emit.inputs['Color'])
    img=target('Slot');bpy.ops.object.bake(type='EMIT');save(img,'Bake_Slot');drop()
    for m,src in stash:
        tree=m.node_tree;out=tree.nodes.get('Material Output')
        if src is not None:tree.links.new(src,out.inputs[0])
    print('HERON_BAKE_OK',flush=True)

    raise SystemExit(0)
# Stage 2: compose
from PIL import Image
from scipy.ndimage import gaussian_filter as blur,distance_transform_edt
def load(name):return np.asarray(Image.open(OUT/(name+'.png')).convert('L'),'f')/255.
ao=load('Bake_AO');cav=load('Bake_Cavity');slot_raw=load('Bake_Slot')
covered=slot_raw>.04
slot=np.clip(np.round(slot_raw*8)-1,0,4).astype('i')  # 0 Gold 1 Iron 2 Verdigris 3 Sapphire 4 Glow
# Fill the empty atlas with the nearest island so compression and mips stay clean.
idx=distance_transform_edt(~covered,return_distances=False,return_indices=True)
def fill(a):return a[tuple(idx)]
ao,cav,slot=fill(ao),fill(cav),fill(slot)
rng=np.random.default_rng(17413)
def noise(cells):
    v=rng.standard_normal((cells,cells),dtype='f')
    return np.asarray(Image.fromarray(v).resize((N,N),Image.Resampling.BICUBIC))
yy,xx=np.mgrid[0:N,0:N]/N
# Chased scrollwork: two families of interleaved sinusoidal grooves warped by low noise.
warp=.03*noise(24)+.012*noise(96)
scroll=np.sin(2*np.pi*(xx*46+warp))*np.sin(2*np.pi*(yy*31+warp*.7+.22*np.sin(2*np.pi*xx*9)))
engrave=np.clip(1-np.abs(scroll)*6,0,1)          # thin grooves where the product crosses zero
engrave=blur(engrave,.9)
hammer=blur(noise(512),1.2)*.5
wear=np.clip(.5+.5*noise(48),0,1)
recess=np.clip((cav*2-1)*-1,0,1)                   # concave where pointiness is below mid grey
dark=np.clip(1-ao,0,1)
base=np.zeros((N,N,3),'f');rough=np.zeros((N,N),'f');metal=np.zeros((N,N),'f');height=np.zeros((N,N),'f')
gold=np.array([.80,.56,.20]);goldlight=np.array([.93,.74,.36]);iron=np.array([.10,.09,.085])
verd=np.array([.30,.50,.40]);verddark=np.array([.16,.33,.30]);sapph=np.array([.05,.12,.52]);glow=np.array([.3,.6,1.])
# Verdigris grows in recesses and shadowed hollows, strongest on the copper plates.
vmask=np.clip(.55*dark**1.6+.6*recess**2+.08*noise(160),0,1)
for k in range(5):
    m=slot==k
    if k==0:
        col=gold*(1-.18*engrave[...,None])*(1+.12*hammer[...,None])*(.92+.16*wear[...,None])
        col=col*(1-vmask[...,None]*.85)+verd*vmask[...,None]*.85
        base[m]=col[m];rough[m]=(.26+.22*engrave+.08*hammer+.5*vmask)[m];metal[m]=(1-vmask*.9)[m]
        height[m]=(-.6*engrave+.18*hammer)[m]
    elif k==1:
        col=iron*(1+.25*hammer[...,None])*(.9+.2*wear[...,None])
        base[m]=col[m];rough[m]=(.46+.18*hammer+.1*dark)[m];metal[m]=.92;height[m]=(.25*hammer)[m]
    elif k==2:
        vm=np.clip(vmask*1.4+.35,0,1)
        col=goldlight*(1-vm[...,None])+(verddark*(1-wear[...,None])+verd*wear[...,None])*vm[...,None]
        base[m]=col[m];rough[m]=(.4+.4*vm)[m];metal[m]=(1-vm*.95)[m];height[m]=(-.3*engrave+.3*hammer-.4*vm)[m]
    elif k==3:
        base[m]=sapph[None]*(.8+.4*(1-dark[m,None]));rough[m]=.05;metal[m]=0.;height[m]=0.
    else:
        base[m]=glow[None];rough[m]=.3;metal[m]=0.;height[m]=0.
# Tangent relief (DirectX): engraving grooves and hammer marks, shallow in metal.
h=blur(height,1.)
dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5*N*.0022
dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5*N*.0022
nrm=np.stack([-dx,dy,np.ones_like(dx)],2);nrm/=np.linalg.norm(nrm,axis=2,keepdims=True)
def u8(a):return np.clip(a*255+.5,0,255).astype('u1')
srgb=np.where(base<=.0031308,base*12.92,1.055*np.power(np.clip(base,0,1),1/2.4)-.055)
Image.fromarray(u8(srgb)).save(OUT/'T_Heron_Base.png',optimize=True)
Image.fromarray(u8(nrm*.5+.5)).save(OUT/'T_Heron_Normal.png',optimize=True)
Image.fromarray(u8(np.stack([np.clip(ao*.6+.4,0,1),np.clip(rough,.03,1),np.clip(metal,0,1)],2))).save(OUT/'T_Heron_MR.png',optimize=True)
man=json.loads((OUT/'Heron.json').read_text())
man['maps']={k:dict(size=N,sha256=hashlib.sha256((OUT/k).read_bytes()).hexdigest()) for k in ('T_Heron_Base.png','T_Heron_Normal.png','T_Heron_MR.png')}
man['maps']['method']='Cycles AO + pointiness bake on the rebuilt atlas; procedural chasing, verdigris and hammering; DirectX normal'
man['maps']['verdigris_coverage']=round(float((vmask>.5).mean()),4)
(OUT/'Heron.json').write_text(json.dumps(man,indent=2))
print('HERON_MAPS_OK',N,man['maps']['verdigris_coverage'],flush=True)
