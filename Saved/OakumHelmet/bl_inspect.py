import bpy,json
s=bpy.context.scene
out=dict(scene_props={k:(s[k] if isinstance(s[k],(int,float,str)) else str(s[k])) for k in s.keys()},collections={})
for c in bpy.data.collections:
    obs=[o for o in c.objects]
    out['collections'][c.name]=dict(n=len(obs),hidden=c.hide_render,sample=[(o.name,o.type,len(o.data.polygons) if o.type=='MESH' else 0) for o in obs[:12]])
out['fps']=s.render.fps;out['frame']=[s.frame_start,s.frame_end];out['engine']=s.render.engine
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'];out['armatures']=[(a.name,len(a.data.bones)) for a in arm]
out['drivers_on_scene_props']=sum(1 for o in bpy.data.objects if o.animation_data and o.animation_data.drivers for d in o.animation_data.drivers)
print('INSPECT',json.dumps(out,default=str)[:9000])
