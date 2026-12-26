import bpy,json
s=bpy.context.scene
for k,v in (('Helmet',True),('Eye mask',False),('Lower piece',True),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start)
col=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name][0]
low=[]
for o in col.all_objects:
    if o.type!='MESH':continue
    z=min((o.matrix_world@__import__('mathutils').Vector(b)).z for b in o.bound_box)
    low.append((round(z,2),o.name,o.hide_render,o.hide_viewport))
low.sort();print('LOWEST',json.dumps(low[:12]))
print('WORLD',s.world.name if s.world else None,'film_transparent',s.render.film_transparent)
