import bpy,json,collections as C
s=bpy.context.scene
for k,v in (('Helmet',True),('Eye mask',False),('Lower piece',True),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update()
col=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name][0]
cnt=C.Counter((o.type,o.hide_render,o.visible_get()) for o in col.all_objects)
print('DBG types',json.dumps({str(k):v for k,v in cnt.items()}))
print('DBG children',[c.name for c in col.children_recursive][:10],'col hide_render',col.hide_render)
dr=[(o.name,[d.data_path for d in o.animation_data.drivers][:3]) for o in col.all_objects if o.animation_data and o.animation_data.drivers][:5]
print('DBG drivers',json.dumps(dr))
mods=C.Counter(m.type for o in col.all_objects for m in getattr(o,'modifiers',[]));print('DBG modifiers',dict(mods))
vis=[o.name for o in col.all_objects if o.visible_get()][:8];print('DBG visible',vis)
print('DBG mesh sample',[(o.name,o.hide_render,o.hide_get(),o.visible_get()) for o in col.all_objects if o.type=='MESH'][:6])
