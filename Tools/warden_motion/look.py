"""Fit the exact strand stream to the master or re-export for Cycles review."""
import argparse
import json
import math
import struct
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix

STORE = Path(__file__).resolve().parents[2] / 'Saved/WardenDetail'

def read(name):
    cache=np.load(STORE/'Linen13/Scalp.npz')
    groups=[]
    with (STORE/(name+'.wgr')).open('rb') as f:
        ident,pts,count=struct.unpack('<4sII',f.read(12))
        assert ident==b'WGR1'
        for _ in range(count):
            n,k=struct.unpack('<II',f.read(8))
            a=np.fromfile(f,dtype='<f',count=n*(k+1)*(3+pts*4)).reshape(n,k+1,-1)
            groups.append(a[:,1:].reshape(n*k,-1))
        assert not f.read()
    curves=np.vstack(groups)
    co=curves[:,3:].reshape(-1,4)
    xyz=co[:,:3]@cache['axes']+cache['origin']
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

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('workshop',type=Path)
    parser.add_argument('name')
    parser.add_argument('--origin',default='Blend',choices=['Blend','Registered','FBX'])
    parser.add_argument('--size',type=int,default=1120)
    parser.add_argument('--samples',type=int,default=10)
    parser.add_argument('--turn',type=float,default=0)
    parser.add_argument('--master',action='store_true')
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    root=a.workshop.resolve()
    sys.path.insert(0,str(root/'Tools/crest'))
    import look
    assembly=look.read(root/'Art/Crest/Linen13/Warden/Exchange/Assembly.json')
    sha=look.digest(root/'Art/Crest/Source/WardenUnmasked.glb')
    assert sha=='55fd02386aa8353cdc808f2c63a75dfa8d704632d911db520b6d12ba76a58156'
    left,right=[Vector(assembly['joints']['eye_'+k]['point']) for k in 'lr']
    center=(left+right)/2-Vector((0,0,2.61))
    ray=(left-right).cross(Vector((0,0,1))).normalized()
    ray=Matrix.Rotation(math.radians(a.turn),3,'Z')@ray
    scene,_,rig=look.base('Linen13','Warden',a.origin)
    cam=look.studio_light(scene,'Warden')
    look.choose(scene,True,[],False,['Visor'],rig)
    if a.name!='Bare' and a.origin!='Registered':
        groom=fit(scene,a.name)
    cam.location=center+ray*235
    cam.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    cam.data.type='PERSP'
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.sensor_width=36
    cam.data.lens=36*(235-1.27)/26.8
    cam.data.dof.use_dof=False
    scene.cycles.samples=a.samples
    scene.render.resolution_x=scene.render.resolution_y=a.size
    scene.render.resolution_percentage=100
    scene.render.use_border=False
    dest=STORE/a.name/(a.origin+str(int(a.turn))+'.png')
    dest.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(dest)
    if a.master:
        # Keep the root rigid while the game solver owns the dynamic pose.
        if a.origin!='Blend' or a.name=='Bare': raise ValueError('Use the fitted edition')
        target=STORE/a.name/(a.name+'.blend')
        assert not target.exists()
        transform=groom.matrix_world.copy()
        groom.parent=rig
        groom.parent_type='BONE'
        groom.parent_bone='head'
        bpy.context.view_layer.update()
        groom.matrix_world=transform
        bpy.context.view_layer.update()
        bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,copy=True)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    dest.with_suffix('.json').write_text(json.dumps(dict(identity=sha,origin=a.origin,
        size=a.size,samples=a.samples,center=list(center),look=list(ray),lens=cam.data.lens,
        groom=a.name,output=look.digest(dest)),indent=2))
    print('WARDEN REVIEW',dest)
