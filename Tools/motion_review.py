"""Measure the evaluated rig in travel space, with the same stride clock as Unreal."""
import numpy as np
from math import degrees
import bpy

def audit(scene,rig,frames,pace,cycles=1):
    bones=rig.pose.bones
    rows=[]
    mesh=bpy.data.objects.get('Sef_Boots') or next(o for o in scene.objects if o.type=='MESH' and o.find_armature()==rig)
    vertices=np.empty((len(mesh.data.vertices),3),'f')
    mesh.data.vertices.foreach_get('co',vertices.ravel())
    probes=[np.flatnonzero((vertices[:,0]*side>0)&(vertices[:,2]<6.)) for side in [-1,1]]
    for f in range(frames+1):
        scene.frame_set(1+f)
        obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        obj.data.vertices.foreach_get('co',vertices.ravel())
        row=[]
        for j,s in enumerate(('_L','_R')):
            hip,knee,ankle,wrist=(bones[k+s].head for k in ('thigh','shin','foot','hand'))
            flex=degrees((hip-knee).angle(knee-ankle))
            foot=vertices[probes[j]]
            row.append([((f*cycles/frames)+.5*j)%1,flex,wrist.y,ankle.y,ankle.z,foot[:,2].min(),
                        foot[:,1].mean()-pace*f*cycles/frames,foot[:,0].mean(),bones['head'].head.z,
                        foot[foot[:,1].argmin(),2],foot[foot[:,1].argmax(),2],vertices[:,2].min()])
        rows.append(row)
    a=np.array(rows)
    result=[]
    for j in (0,1):
        phase,knee,arm,y,z,floor,world,x,head,toe,heel,low=a[:,j,:].T
        mid=(phase>=.11)&(phase<=.35)
        contact=phase<=.60
        # Only compare adjacent points on the same plant.
        slip=np.hypot(np.diff(world),np.diff(x))[mid[:-1]&mid[1:]]
        result.append(dict(plant_drift_mm=round(float(slip.sum()*10/cycles),4),
            ground_error_mm=round(float(abs(floor[contact]).max()*10),4),
            knee_range_deg=[round(float(knee.min()),2),round(float(knee.max()),2)],
            knee_delta_deg=round(float(abs(np.diff(knee)).max()),2),
            wrist_ankle_correlation=round(float(np.corrcoef(arm[:-1],y[:-1])[0,1]),3),
            heel_lift_cm=round(float(heel[contact].max()),2),toe_lift_cm=round(float(toe[phase==0].max()),2),
            head_travel_cm=round(float(np.ptp(head)),2),floor_min_cm=round(float(low.min()),3)))
    return result,a

if __name__=='__main__':
    from pathlib import Path
    import json
    folder=Path(__file__).resolve().parents[1]/'Art/Motion/Editions/Gait'
    for code,item in json.loads((folder/'Takes.json').read_text()).items():
        if not item['stride_cm']:continue
        bpy.ops.wm.open_mainfile(filepath=str(folder/(item['actor']+'_Performance.blend')))
        rig=bpy.data.objects['Armature']
        rig.animation_data.action=bpy.data.actions['EX_'+code]
        metrics,samples=audit(bpy.context.scene,rig,item['frames'],item['stride_cm'],item.get('cycles',1))
        print(code,metrics)
        if 'gait' in item:assert metrics==item['gait'],code
