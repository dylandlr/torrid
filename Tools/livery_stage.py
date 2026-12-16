"""Combine the live game layers, 60 Hz action and Fish take for editable Blender review."""
import bpy,sys,json,wave
from pathlib import Path
from mathutils import Vector
from math import exp
R=Path(__file__).resolve().parents[1]
def assemble(ed):
    folder=R/'Previews/Livery'/ed
    bpy.ops.wm.open_mainfile(filepath=str(folder/'Signal.blend'),load_ui=False)
    sc=bpy.context.scene
    rig=next(o for o in sc.objects if o.type=='ARMATURE' and 'pelvis' in o.data.bones)
    assert rig.animation_data.action.name.startswith('A_Rigger_Signal')
    visible={'SK_Rigger_'+x for x in ('Boot','Belt','Hide','Coat','Trim','Mantle','Sleeves','Gloves','Legs')}
    for ob in list(sc.objects):
        if ob.type=='MESH' and ob.name not in visible:bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.type=='MESH':
            ob.hide_set(False);ob.hide_viewport=ob.hide_render=False
    assert visible<=set(sc.objects.keys()),visible-set(sc.objects.keys())
    def attach(src,name):
        with bpy.data.libraries.load(str(src),link=False) as (_,dst):dst.objects=[name]
        obj=dst.objects[0]
        sc.collection.objects.link(obj)
        obj.parent=rig
        for m in obj.modifiers:
            if m.type=='ARMATURE':m.object=rig
        assert any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers)
        obj.hide_set(False);obj.hide_viewport=obj.hide_render=False
        return obj
    face=attach(folder/'Groom.blend','SK_Rigger_Groom')
    coat=attach(R/'Previews/Iris'/ed/'Livery.blend','SK_Rigger_Livery')
    rig.hide_set(True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    audio=R/'Content/AudioSource'/('VO_Signal_'+ed+'.wav')
    seq=sc.sequence_editor_create()
    seq.strips.new_sound('Fish Audio / '+ed,str(audio),channel=1,frame_start=1)
    sc.sync_mode='AUDIO_SYNC'
    sc.render.fps=60
    sc.render.fps_base=1
    sc.render.use_sequencer=False
    sc.frame_start=1;sc.frame_end=181
    keys=face.data.shape_keys.key_blocks
    data=(R/'Content/Models'/(ed+'Signal.vis')).read_bytes()
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    for i in range(181):
        t=i/60
        jaw,rounding,wide,press=[n/255 for n in data[4*i:4*i+4]] if i*4<len(data) else [0]*4
        peak=lambda c,w:exp(-((t-c)/w)**2)
        blink=peak(.49 if ed=='Brine' else 1.01,.061)+peak(2.78,.055)
        tension=.71*peak(.23 if ed=='Brine' else 1.6,.32)+.47*peak(1.19 if ed=='Brine' else .62,.36)
        weights=dict(Jaw=jaw,Round=rounding,Wide=wide,Press=press,ChinRaise=.33*press+.12*tension,
          LidL=.14+.86*blink,LidR=.16+.84*blink,KnitL=.87*tension,KnitR=.67*tension,CheekL=.39*tension,CheekR=.33*tension,
          FrownL=.42*tension,FrownR=.53*tension,BrowL=.1+.35*peak(1.94,.4),BrowR=.09+.16*peak(1.87,.38),
          LookNXL=.19,LookNXR=.36,LookDownL=.33*peak(1.15,.36),LookDownR=.33*peak(1.15,.36))
        for k,w in weights.items():
            keys[k].value=w;keys[k].keyframe_insert(data_path='value',frame=i+1)
    sc.world=bpy.data.worlds.new('Foundry')
    sc.world.color=(.056,.064,.069)
    for ob in list(sc.objects):
        if ob.type in ('LIGHT','CAMERA'):bpy.data.objects.remove(ob,do_unlink=True)
    target=Vector((0,-5,133))
    def aim(o,p):o.rotation_euler=(p-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(-65 if ed=='Brine' else 60,-268,153))
    cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=124;aim(cam,target)
    for pos,power,size,tint in [((-71,-90,218),190000,66,(1,.85,.73)),((40,-82,143),51000,53,(.65,.84,1)),((38,27,198),114000,36,(1,.76,.5))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        light=bpy.context.object;light.data.energy=power;light.data.size=size;light.data.color=tint;aim(light,target)
    sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True
    sc.render.resolution_x=960;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.frame_set(21 if ed=='Brine' else 42)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active;view.region_3d.view_perspective='CAMERA';view.overlay.show_overlays=False;view.shading.type='MATERIAL'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    sc.render.filepath=str(folder/'Act.png')
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Performance.blend'),compress=True)
    bpy.ops.render.render(write_still=True)
    print('STAGE_OK',ed,flush=True)
for ed in ('Brine','Marl'):assemble(ed)
