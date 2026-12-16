"""Read evaluated matrices back out of the saved Blender scene, including the crank linkage."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
assert s.render.fps==24 and s.frame_start==1 and s.frame_end==72
samples=json.loads((root/'Art/Lathe/ValveMotion.json').read_text())
out=[]
for frame,level,a,b,throw in samples:
    s.frame_set(frame+1)
    graph=bpy.context.evaluated_depsgraph_get()
    def matrix(name):return bpy.data.objects[name].evaluated_get(graph).matrix_world
    def radial(name):return matrix(name).to_3x3() @ Vector((-1,0,0))
    shaft=radial('Spindle | 26 teeth');pin=radial('Pinion | 13 teeth')
    link=matrix('Connecting rod')
    tip=link @ Vector((0,0,-.17))
    shoe=matrix('Slide').translation
    crank=matrix('Pinion | 13 teeth') @ Vector((-.032,0,0))
    for p,q in [(tip,shoe),(crank,link.translation)]:
        assert math.hypot(p.x-q.x,p.z-q.z)<.000005,(frame,p,q)
    water=matrix('Glass columns')
    height=(water @ Vector((0,0,1.36))).z
    assert abs(height-matrix('Float carriage').translation.z)<.000005
    grip=matrix('Valve | spring return') @ Vector((-.138,0,0))
    on=[o for o in s.objects if 'lease' in o and not o.get('dim',False) and not o.evaluated_get(graph).hide_render]
    assert len(on)==round(level*9),(frame,len(on))
    out.append([frame,water.to_scale().z,-shaft.x,shaft.z,-pin.x,pin.z,shoe.z,len(on),(2.107+height)*100,100-grip.x*100,(2.107+grip.z)*100])
dest=root/'Art/Lathe/SluiceMatrices.json'
dest.write_text(json.dumps(out,indent=1))
print('Evaluated 72 frames from Blender. Test completed.')
