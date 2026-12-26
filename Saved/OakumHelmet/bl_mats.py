import bpy,json
s=bpy.context.scene
for k,v in (('Helmet',True),('Eye mask',False),('Lower piece',True),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update()
col=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name][0]
use={}
for o in col.all_objects:
    if o.type!='MESH':continue
    for sl in o.material_slots:
        m=sl.material
        if not m:continue
        e=use.setdefault(m.name,dict(objects=0,faces=0,nodes=[]))
        e['objects']+=1;e['faces']+=len(o.data.polygons)
        if not e['nodes'] and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED':
                    bc=n.inputs['Base Color'];e['nodes'].append(dict(base=list(bc.default_value)[:3] if not bc.is_linked else 'linked',metal=n.inputs['Metallic'].default_value if not n.inputs['Metallic'].is_linked else 'linked',rough=n.inputs['Roughness'].default_value if not n.inputs['Roughness'].is_linked else 'linked'))
                if n.type=='TEX_IMAGE' and n.image:e['nodes'].append(dict(img=n.image.name))
neck=[o.name for o in col.all_objects if o.type=='MESH' and not o.hide_render and any(w in o.name.lower() for w in ('neck','nape','guard','gorget','collar'))]
print('MATS',json.dumps(dict(sorted(use.items(),key=lambda kv:-kv[1]['faces'])),default=str)[:6000])
print('NECK',json.dumps(neck))
