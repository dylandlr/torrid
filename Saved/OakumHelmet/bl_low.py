import bpy,json
from mathutils import Vector
s=bpy.context.scene
for k,v in (('Helmet',True),('Eye mask',False),('Lower piece',True),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
col=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name][0];names={o.name for o in col.all_objects}
rows=[]
for inst in dg.object_instances:
    o=inst.object
    if o.type!='MESH' or o.name not in names:continue
    oo=bpy.data.objects.get(o.name)
    if not oo or oo.hide_render and not o.visible_get():pass
    m=inst.matrix_world;bb=[m@Vector(b) for b in o.bound_box]
    rows.append((round(min(p.z for p in bb),2),round(max(p.y for p in bb),2),o.name,[sl.material.name for sl in o.material_slots if sl.material][:2]))
rows.sort()
print('LOW',json.dumps(rows[:14]))
