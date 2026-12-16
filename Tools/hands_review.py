"""Rig regression and optional 30 Hz review film. Run via Blender against Art/HandsRig.blend."""
from pathlib import Path
import json
import sys
import math
import bpy
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
s=bpy.context.scene
r=bpy.data.objects["SK_Vey_FP_PROXY"]
p=r.pose.bones
stats_path=ROOT/"Art"/"HandsRig.json"
stats=json.loads(stats_path.read_text(encoding="utf-8"))
def use(name):
    a=bpy.data.actions[name]
    r.animation_data.action=a
    r.animation_data.action_slot=a.slots[0]
    return int(a.frame_end)

def branches(label):
    # The 4 fingers must be distinct mesh branches one centimetre beyond the MCP row.
    m=bpy.data.objects["Skin_PROXY"+label].data
    pool={v.index for v in m.vertices if v.co.y>42.}
    graph={v:[] for v in pool}
    for e in m.edges:
        a,b=e.vertices
        if a in pool and b in pool:
            graph[a].append(b)
            graph[b].append(a)
    count=0
    while pool:
        q=[pool.pop()]
        count+=1
        for v in q:
            for x in graph[v]:
                if x in pool:
                    q.append(x)
                    pool.remove(x)
    return count

def validate():
    frames=0
    count=0
    gap=1.e6
    flex=0.
    runs={}
    for name in stats["actions"]:
        end=use(name)
        for k in range(1,end+1):
            s.frame_set(k)
            frames+=1
            for t in (".L",".R"):
                fore=p["lowerarm"+t]
                hand=p["hand"+t]
                flex=max(flex,math.degrees((hand.tail-hand.head).angle(fore.tail-fore.head)))
            if name=="seed":
                tree=bpy.context.evaluated_depsgraph_get()
                left,right,seed=[BVHTree.FromObject(bpy.data.objects[x],tree) for x in ("Skin_PROXY.L","Skin_PROXY.R","Prop_PROXY_seed")]
                count+=1
                test=left.overlap(right)
                if test:
                    runs[k]=len(test)
                if k==stats["actions"]["seed"]["accent_frame"]:
                    pip=bpy.data.objects["Prop_PROXY_seed"].evaluated_get(tree)
                    gap=min(right.find_nearest(v.co)[3] for v in pip.data.vertices)
                    if seed.overlap(right):
                        gap=0.
    stats["readback"]={"sampled_frames":frames,"wrist_max_degrees":round(flex,2),
                     "hand_pair_frames":count,"hand_pair_overlap_frames":len(runs),
                     "seed_index_nearest_cm":round(gap,5)}
    stats["readback"]["finger_branches"]=[branches(t) for t in (".L",".R")]
    assert stats["readback"]["finger_branches"]==[4,4]
    print("READBACK",stats["readback"],"contacts",runs)
    assert not runs and count==stats["actions"]["seed"]["frames"] and gap<=.05 and flex<60
    stats_path.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")

if "--validate" in sys.argv:
    validate()

def render_film():
    import subprocess
    from tempfile import TemporaryDirectory
    ffmpeg=next((ROOT/".deps"/"imageio_ffmpeg"/"binaries").glob("ffmpeg*.exe"))
    dest=ROOT/"Previews"/"HandsRig.mp4"
    s.render.resolution_x=1024
    s.render.resolution_y=576
    s.render.use_persistent_data=True
    s.cycles.samples=5
    s.render.image_settings.quality=96
    commands=[str(ffmpeg),"-loglevel","warning","-y","-f","image2pipe","-c:v","mjpeg",
              "-framerate","30","-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","16",
              "-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
    records=[]
    with TemporaryDirectory(prefix="HandsRig_",dir=ROOT/"Saved") as tmp:
        still=Path(tmp)/"Review.jpg"
        s.render.filepath=str(still)
        sink=subprocess.Popen(commands,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        count=0
        try:
            for name,take in (("listen_open",0),("listen_wait",0),("listen_release",0),
                              ("seed",0),("bell_rest",17),("still",0),("bell_rest",11),
                              ("toll",0),("bell_rest",11),("slip",0),("bell_rest",19)):
                end=use(name)
                frames=range(1,take or end,2)
                if name=="seed":
                    s.camera.data.angle=math.radians(65)
                    s.camera.rotation_euler=(math.radians(73),0,0)
                else:
                    s.camera.data.angle=math.radians(72)
                    s.camera.rotation_euler=(math.radians(70),0,0)
                print("RENDER",name,len(frames),flush=True)
                records.append((name,count,len(frames)))
                for j in frames:
                    s.frame_set(j)
                    bpy.ops.render.render(write_still=True)
                    sink.stdin.write(still.read_bytes())
                    count+=1
        finally:
            sink.stdin.close()
            code=sink.wait()
    assert not code and dest.is_file()
    print("MOTION",dest,count,records,flush=True)
if "--film" in sys.argv:
    render_film()

def validate_fbx_vectors():
    # Verify the actual bytes in the FBX, independently of the importer's normal generation.
    import numpy as np
    from io_scene_fbx import parse_fbx
    target=ROOT/"Art"/"FirstPerson"/"Hands.fbx"
    root,_=parse_fbx.parse(str(target))
    def children(node,key):
        return [x for x in node.elems if x.id==key.encode("ascii")]
    mesh=children(children(root,"Objects")[0],"Geometry")[0]
    expected=json.loads((target.parent/"Export.json").read_text(encoding="utf-8"))["surface"]["triangles"]*3
    vectors=[]
    for name in ("Normal","Tangent","Binormal"):
        layer=children(mesh,"LayerElement"+name)[0]
        values=np.asarray(children(layer,name+"s")[0].props[0]).reshape(-1,3)
        lengths=np.linalg.norm(values,axis=1)
        assert np.all(np.isfinite(values)) and np.max(np.abs(1.-lengths))<.00001
        idx=children(layer,name+"sIndex") or children(layer,name+"Index")
        if idx:
            values=values[np.asarray(idx[0].props[0])]
        assert len(values)==expected
        vectors.append(values)
    n,t,b=vectors
    error=max(float(np.abs((x*y).sum(axis=1)).max()) for x,y in ((n,t),(n,b),(b,t)))
    assert error<.00001
    print("PASS FBX vectors",expected,"corners, largest pairwise |dot|",error,flush=True)

if "--vectors" in sys.argv:
    validate_fbx_vectors()
