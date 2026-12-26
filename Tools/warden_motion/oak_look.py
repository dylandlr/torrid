"""Fit the exact strand stream to the master or re-export for Cycles review."""
import argparse
import json
import math
import struct
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
import hashlib
import re

STORE = Path(__file__).resolve().parents[2] / 'Saved/WardenDetail'

def read(name):
    groups=[]
    with (STORE.parent/'Crest'/(name+'.wgr')).open('rb') as f:
        ident,pts,count=struct.unpack('<4sII',f.read(12))
        assert ident==b'WGR1'
        for _ in range(count):
            n,k=struct.unpack('<II',f.read(8))
            a=np.fromfile(f,dtype='<f',count=n*(k+1)*(3+pts*4)).reshape(n,k+1,-1)
            groups.append(a[:,1:].reshape(n*k,-1))
        assert not f.read()
    curves=np.vstack(groups)
    co=curves[:,3:].reshape(-1,4)
    xyz=co[:,[0,2,1]]*[1.,-1.,1.]+[0.,-9.5,164.3]
    return curves[:,:3],pts,xyz.astype('f'),co[:,3].copy()

def fit(scene,name):
    colors,pts,positions,radii=read(name)
    curves=bpy.data.hair_curves.new(name)
    curves.add_curves([pts]*len(colors))
    curves.attributes['position'].data.foreach_set('vector',positions.ravel())
    rad=curves.attributes.new('radius','FLOAT','POINT')
    rad.data.foreach_set('value',radii)
    col=curves.attributes.new('Tint','FLOAT_COLOR','CURVE')
    col.data.foreach_set('color',np.column_stack([colors,np.ones(len(colors))]).astype('f').ravel())
    obj=bpy.data.objects.new(name,curves)
    scene.collection.objects.link(obj)
    mat=bpy.data.materials.new('Warden chestnut')
    mat.use_nodes=True
    tree=mat.node_tree
    at=tree.nodes.new('ShaderNodeAttribute')
    at.attribute_name='Tint'
    bs=tree.nodes.new('ShaderNodeBsdfHairPrincipled')
    bs.parametrization='COLOR'
    bs.inputs['Roughness'].default_value=.48
    tree.links.new(at.outputs['Color'],bs.inputs['Color'])
    tree.links.new(bs.outputs[0],tree.nodes.get('Material Output').inputs[0])
    curves.materials.append(mat)
    curves.update_tag()
    print('GROOM',len(colors),pts,positions.min(0),positions.max(0))
    return obj


def portrait(sc, key, ang, mask, size, samples, name):
    sc['Helmet']=False
    sc['Lower piece']=True
    sc['Eye mask']=bool(mask)
    sc['Leather tension']=1.
    sc.update_tag()
    sc.frame_set(1)
    bpy.context.view_layer.update()
    cam=sc.camera
    for c in cam.constraints:
        c.mute=True
    cam.parent=None
    center=Vector((0.,-3.,164.3))
    ray=Vector((math.sin(math.radians(ang)),-math.cos(math.radians(ang)),.011)).normalized()
    cam.location=center+ray*176.
    cam.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    cam.data.type='PERSP'
    cam.data.clip_start=.1
    cam.data.clip_end=10000
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.sensor_width=36
    cam.data.lens=36.*176./28.2
    cam.data.dof.use_dof=False
    sc.render.resolution_x=sc.render.resolution_y=size
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    sc.render.use_border=False
    sc.render.filter_size=.87
    sc.cycles.samples=samples
    dest=STORE/'Oakum'/key/(name+'.png')
    dest.parent.mkdir(parents=True,exist_ok=True)
    sc.render.filepath=str(dest)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    dest.with_suffix('.json').write_text(json.dumps(dict(size=size,samples=samples,
        center=list(center),ray=list(ray),lens=cam.data.lens,mask=bool(mask),groom=key,
        output=hashlib.sha256(dest.read_bytes()).hexdigest()),indent=2))
    print('WARDEN REVIEW',dest,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('--size',type=int,default=896)
    parser.add_argument('--samples',type=int,default=9)
    parser.add_argument('--base',action='store_true')
    parser.add_argument('--angles',type=int,nargs='+',default=[0,-32])
    parser.add_argument('--both',action='store_true')
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert re.fullmatch(r'Oak[A-Za-z0-9]{1,21}',a.name)
    sc=bpy.context.scene
    ar=next(ob for ob in sc.objects if ob.type=='ARMATURE')
    ar.data.pose_position='REST'
    sc.render.engine='CYCLES'
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.get_devices()
    for device in pref.devices:
        device.use=device.type=='OPTIX'
    sc.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
    sc.cycles.seed=21
    sc.cycles.use_denoising=True
    print('WARDEN device',sc.cycles.device,flush=True)
    # Use the original lighting, head, face, outfit and fitted mask drivers.
    for key in (['OakOriginal'] if a.base else [])+[a.name]:
        if key!='OakOriginal':
            fit(sc,key)
        for angle in a.angles:
            for mask in ([False,True] if a.both else [angle!=0]):
                portrait(sc,key,angle,mask,a.size,a.samples,('Mask' if mask else 'Bare')+str(angle))
