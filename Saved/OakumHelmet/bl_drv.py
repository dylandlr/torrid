import bpy,json,collections as C
col=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name][0]
ex=C.Counter();sample={}
for o in col.all_objects:
    if not o.animation_data:continue
    for d in o.animation_data.drivers:
        if d.data_path!='hide_render':continue
        dv=d.driver;key=(dv.type,dv.expression,tuple((v.name,v.targets[0].data_path) for v in dv.variables))
        ex[key]+=1;sample.setdefault(key,o.name)
print('DRV',json.dumps([[list(k[:2]),[list(x) for x in k[2]],n,sample[k]] for k,n in ex.items()]))
