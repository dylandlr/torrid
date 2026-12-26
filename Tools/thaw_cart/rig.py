"""The cart on its bones: one skinned mesh and one armature, and the pose for any state of Source/Torrid/ThawCart.h."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
import looks, model

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
LAY, ARBOR = 12 / 26, 12 / 26 * 14 / 30                          # turns for one turn of the crank
PROPS = math.radians(35)


def build():
    parts = model.build()
    for o in parts:
        looks.grain(o)
    keys = [o for o in parts if o.data.shape_keys]
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in parts:                                               # apply the modifiers, then give every point to its bone
        if o not in keys:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); o.modifiers.clear(); o.data = me
        o.vertex_groups.new(name=o['bone']).add(range(len(o.data.vertices)), 1, 'REPLACE'); out.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in out:
        o.select_set(True)
    bpy.context.view_layer.objects.active = keys[0]; bpy.ops.object.join(); mesh = bpy.context.object; mesh.name = 'ThawCart'
    A = bpy.data.objects.new('ThawCartRig', bpy.data.armatures.new('ThawCartRig')); bpy.context.collection.objects.link(A); bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT')
    for n, (p, h, t) in model.BONES.items():
        b = A.data.edit_bones.new(n); b.head = h; b.tail = t; b.parent = A.data.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT'); m = mesh.modifiers.new('rig', 'ARMATURE'); m.object = A; mesh.parent = A
    for i in range(4):                                            # the ice can be lifted out: its size says whether it is there
        A.pose.bones['ice_%d' % i].bone.inherit_scale = 'FULL'
    return mesh, A


def turn(b, axis, a, shift=(0, 0, 0)):
    h = Vector(model.BONES[b][1]); return Matrix.Translation(Vector(shift) + h) @ Matrix.Rotation(a, 4, axis) @ Matrix.Translation(-h)


def deltas(s):
    """Each bone's move from rest in the cart's frame. s: a row of the state (state.cpp) as a dict"""
    f = s['engine']; R, L = model.CRANK_R, model.ROD; D = {}
    yd, zd = R * math.sin(f), -R * math.cos(f); yp, zp = R * math.cos(f), R * math.sin(f)
    D['root'] = Matrix(); w = -s['wheel']                          # rolling towards -Y turns the wheel's top towards -Y
    body = Matrix.Translation((0, 0, s['heave'])) @ Matrix.Translation(model.AXLE) @ Matrix.Rotation(s['pitch'], 4, 'X') @ Matrix.Rotation(s['lean'], 4, 'Y') @ Matrix.Translation(-model.AXLE)
    loc = dict(body=body, axle=turn('axle', 'X', -w), wheel_r=turn('wheel_r', 'X', -w), wheel_l=turn('wheel_l', 'X', -w), drum=turn('drum', 'X', s.get('drum', -w)), arbor=turn('arbor', 'X', f * ARBOR), crank=turn('crank', 'X', f), lay=turn('lay', 'X', f * LAY),
               displacer=Matrix.Translation((0, 0, zd + R + L - math.sqrt(L * L - yd * yd))), piston=Matrix.Translation((0, 0, zp + math.sqrt(L * L - R * R) - math.sqrt(L * L - yp * yp))),
               rod_d=turn('rod_d', 'X', -math.asin(yd / L)), rod_p=turn('rod_p', 'X', -math.asin(yp / L) + math.asin(R / L)),
               needle=turn('needle', 'Y', (s['wound'] - .5) * math.radians(270)), legs=turn('legs', 'X', PROPS * s['up']), brake=turn('brake', 'X', .22 * s.get('brake', 0)))
    for i, n in enumerate(('lantern', 'tongs', 'flask')):
        loc[n] = turn(n, 'X', s['a%d' % i]) @ turn(n, 'Y', s['b%d' % i])
    for i in range(4):
        loc['ice_%d' % i] = Matrix.Translation((0, s['y%d' % i] - model.ICE[i][1], 0)) @ (Matrix() if s['h%d' % i] else turn('ice_%d' % i, 'X', 0) @ Matrix.Translation(Vector(model.ICE[i])) @ Matrix.Scale(1e-3, 4) @ Matrix.Translation(-Vector(model.ICE[i])))
    for n, (p, _, _) in model.BONES.items():
        if p:
            D[n] = D[p] @ (loc[n])
    return D


def pose(mesh, A, s):
    D = deltas(s); rest = {b.name: b.matrix_local for b in A.data.bones}
    for n, (p, _, _) in model.BONES.items():
        G = D[n] @ rest[n]; A.pose.bones[n].matrix_basis = rest[n].inverted() @ G if not p else (rest[p].inverted() @ rest[n]).inverted() @ (D[p] @ rest[p]).inverted() @ G
    k = mesh.data.shape_keys.key_blocks; two = 2 * .0118
    k['run_a'].value = (s['engine'] * .0205 / two) % 1; k['run_b'].value = (s['engine'] * LAY * .0245 / (2 * .0125)) % 1
