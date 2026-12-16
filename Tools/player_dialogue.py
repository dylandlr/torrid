"""Bake the reviewed Fish speech shapes into a separate editable Blender take."""
from pathlib import Path
import bpy,json,math,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
def arc(x,w):return math.exp(-(x/w)**2)
def smooth(a,b,t):
    x=min(1,max(0,(t-a)/(b-a)))
    return x*x*(3-2*x)
def perform(ed):
    d=R/'Previews'/ed
    bpy.ops.wm.open_mainfile(filepath=str(d/'Expression.blend'),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene;s.render.fps=60;s.render.fps_base=1
    actor=s.objects['SK_Rigger_Performance']
    rig=s.objects['Armature'];rig.data.pose_position='REST';rig.hide_set(True)
    actor.hide_set(False);actor.hide_viewport=False;actor.hide_render=False
    bpy.context.view_layer.objects.active=actor;actor.select_set(True)
    keys=actor.data.shape_keys.key_blocks
    assert len(keys)==14
    vis=np.fromfile(R/'Content/Models'/(ed+'Bell.vis'),dtype='u1').reshape(-1,4)/255.
    pcm=R/'Content/AudioSource'/('VO_Bell_'+ed+'.wav')
    seq=s.sequence_editor_create()
    audio=seq.strips.new_sound('Fish Audio - '+ed,str(pcm),channel=1,frame_start=1)
    s.sync_mode='AUDIO_SYNC';s.frame_start=1;s.frame_end=len(vis)
    man=ed=='Brine';beat=.92 if man else 1.17
    glance=0.
    for frame,(jaw,rounded,wide,press) in enumerate(vis):
        t=frame/60
        def close(x):return max(smooth(-.082,-.017,x-k)*(1-smooth(.024,.128,x-k)) for k in (beat,3.015))
        left=close(t);right=close(t-.009)
        base=.13 if man else .17
        g=(.44*math.tanh(5*math.sin(t*2.07+.35))+.14*math.sin(t*5.1))*(1-.79*smooth(beat,beat+.17,t))
        glance+=(g-glance)*(1-math.exp(-29/60))
        thought=.52*arc(t-.49,.32)+.39*arc(t-(2.48 if man else 2.76),.39)
        poses=dict(Jaw=jaw,Round=rounded,Wide=wide,Press=press,LidL=base+(1-base)*left,LidR=base+(1-base)*right,
            LookX=max(0,glance)*(1-left),LookNX=max(0,-glance)*(1-left),LookDown=(.08+.43*arc(t-beat,.22))*(1-left),
            BrowL=.08+thought+.03*math.sin(t*3),BrowR=.09+.61*thought+.025*math.cos(t*3),
            Smile=.17*arc(t-1.2,.6),Breath=.4+.3*math.sin(t*1.74))
        for k,w in poses.items():
            keys[k].value=float(w)
            keys[k].keyframe_insert(data_path='value',frame=frame+1,group='Performance')
    for i,key in enumerate(['Open','Round','Spread','Close']):s.timeline_markers.new(key,frame=1+int(np.argmax(vis[:,i])))
    s.timeline_markers.new('Blink',frame=1+round(beat*60))
    def aim(obj):obj.rotation_euler=(Vector((0,-1,163))-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(15,-90,164))
    s.camera=bpy.context.object;s.camera.data.lens=74;aim(s.camera)
    for pos,power,size in [((-49,-63,205),92000,60),((52,-53,177),48000,80),((7,31,202),125000,48)]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        o=bpy.context.object;o.data.energy=power;o.data.size=size;aim(o)
    s.render.resolution_x=900;s.render.resolution_y=900
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_perspective='CAMERA'
            a.spaces.active.overlay.show_overlays=False
            a.spaces.active.shading.color_type='TEXTURE'
    bpy.ops.object.select_all(action='DESELECT');actor.select_set(True)
    bpy.context.view_layer.objects.active=actor;s.frame_set(1)
    bpy.ops.file.pack_all()
    path=R/'Previews/Bell'/ed/'Dialogue.blend'
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    s=bpy.context.scene
    assert s.sequence_editor.strips[0].sound.packed_file
    keys=s.objects['SK_Rigger_Performance'].data.shape_keys.key_blocks
    for i in range(len(vis)):
        s.frame_set(i+1)
        assert max(abs(keys[k].value-vis[i,j]) for j,k in enumerate(['Jaw','Round','Wide','Press']))<.0001
    print('DIALOGUE PASS',ed,len(vis),path.stat().st_size,flush=True)
for ed in ('Brine','Marl'):perform(ed)

