"""Author two 60 Hz performances in body space. Lengths in centimetres."""
from pathlib import Path
import sys,bpy,json,hashlib
from math import sin,cos,pi,sqrt,exp
from mathutils import Vector as V, Quaternion as Q, Matrix
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from player_motion import _curve,_aim,_digits,_wrist_goal,_ease
from motion_gait import turn,X,Y,Z
# Hand goals during the pause, the two knocks and the recognition.
hold=[(0,29,-5,91,-88,-85,3,.32,.2,.46),
(11,31,-30,122,-22,-102,6,.15,.36,.34),
(20,23,-39,147,48,-160,4,.04,.63,.16),
(31,21,-39,147,43,-157,1,.08,.5,.21),
(48,17,-34,136,14,-136,-7,.32,.25,.33),
(66,16,-35,136,8,-134,-9,.45,.2,.5),
(78,15,-32,132,2,-122,-8,.50,.14,.56),
(94,16,-28,129,8,-101,-14,.44,.18,.52),
(117,9,-24,137,15,-87,-18,.29,.3,.5),
(139,11,-23,135,5,-89,-14,.42,.18,.46),
(161,28,-13,102,-62,-90,3,.43,.14,.47),
(180,29,-5,91,-88,-85,3,.32,.2,.46)]
# Palm up to receive the lamp, then gather and commit to carrying it.
give=[(0,-29,-5,91,-88,85,-3,.32,.2,.46),
(14,-30,-25,112,-27,47,-10,.38,.24,.31),
(32,-21,-47,122,3,12,-7,.15,.45,.24),
(44,-18,-50,125,9,6,-4,.08,.36,.25),
(65,-17,-46,123,6,14,-9,.19,.28,.32),
(82,-14,-40,122,19,39,-11,.52,.2,.55),
(98,-11,-29,131,26,63,-15,.61,.15,.68),
(129,-12,-26,134,24,77,-21,.53,.21,.61),
(150,-20,-29,118,-21,79,-17,.5,.18,.6),
(173,-29,-6,92,-85,85,-3,.34,.2,.46),
(180,-29,-5,91,-88,85,-3,.32,.2,.46)]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export(k,obj=None):
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    if obj:obj.select_set(True)
    p=D/(k+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(p),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'} if obj else {'ARMATURE'},primary_bone_axis='Y',
        secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=not obj,
        bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    return digest(p)

for ed in ('Brine','Marl'):
    D=R/'Art/Player'/ed
    bpy.ops.wm.open_mainfile(filepath=str(D/'Rigger.blend'),load_ui=False)
    sc=bpy.context.scene
    rig=next(o for o in sc.objects if o.type=='ARMATURE' and 'pelvis' in o.data.bones)
    rig.hide_set(False)
    rig.data.pose_position='POSE'
    bones=rig.pose.bones
    rest={b.name:b.matrix_local.to_quaternion() for b in rig.data.bones}
    assert len(bones)==64
    rig.animation_data_clear()
    rig.animation_data_create().action=bpy.data.actions.new('A_Rigger_Signal')
    action=rig.animation_data.action
    sc.frame_start=1;sc.frame_end=181;sc.render.fps=60
    prev={};man=ed=='Brine'
    samples=[];slip=[]
    for b in bones:
        b.rotation_mode='QUATERNION'
        b.matrix_basis=Matrix.Identity(4)
        for k in ('location','scale','rotation_quaternion'):b.keyframe_insert(data_path=k,frame=1)
    for f in range(181):
        def ori(k,q):
            r=rest[k].inverted()@q@rest[k]
            if k in prev and r.dot(prev[k])<0:r.negate()
            prev[k]=r.copy()
            b=bones[k];b.rotation_quaternion=r
            b.keyframe_insert(data_path='rotation_quaternion',frame=f+1)
        def beat(at,width):return exp(-((f-at)/width)**2)
        env=_ease(f,0,18)*_ease(f,180,145)
        first=beat(24 if man else 39,21)
        second=beat(113,29)
        pause=beat(64,23)
        direction=1 if man else -1
        hips=V((direction*(2.8*first-1.6*second),-1.48*first+.72*second,-.48*env-1.9*first-.88*second))
        hipQ=turn(Z,direction*(2.2*first-1.4*second))@turn(Y,1.16*direction*(first-second))
        ori('pelvis',hipQ)
        bones['pelvis'].location=rest['pelvis'].inverted()@hips
        bones['pelvis'].keyframe_insert(data_path='location',frame=f+1)
        for s,side in ((-1,'_L'),(1,'_R')):
            # Two-link solution from the translated hip to a planted ankle.
            u=V((s,-2,-42));v=V((0,2,-39))
            aim=V((11*s,0,-81))-hips-hipQ@V((10*s,0,0))
            d=min(aim.length,u.length+v.length-.01)
            pole=V((.24*s,-1,0));axis=aim.normalized()
            pole=(pole-axis*pole.dot(axis)).normalized()
            dist=(d*d+u.length_squared-v.length_squared)/(2*d)
            thigh=dist*axis+pole*sqrt(max(0.,u.length_squared-dist*dist))
            a=u.rotation_difference(thigh)
            b=v.rotation_difference(aim-thigh)
            ori('thigh'+side,hipQ.inverted()@a);ori('shin'+side,a.inverted()@b)
            ori('foot'+side,b.inverted());ori('patella'+side,Q().slerp(a.inverted()@b,.48))
        lean=1.4+5.7*first+(3.2 if man else 1.5)*pause+2.2*second
        yaw=direction*(-10.8*first+6.4*second+(6.2 if man else -2.)*pause)
        spine=turn(X,lean*.51)@turn(Z,yaw*.34)
        chest=turn(Z,yaw)@turn(X,lean)@turn(Y,-direction*(2.1*first-1.2*second))
        look=direction*(3.2*first+(15. if man else 4.)*pause-4.6*second)
        tilt=(7.*pause-2.*second) if man else 6.*first-3.*second
        neck=turn(Z,look*.56)@turn(X,.61*tilt)
        head=turn(Z,look)@turn(X,tilt+2.7*beat(115,8))@turn(Y,direction*4.1*pause)
        ori('spine',hipQ.inverted()@spine);ori('chest',spine.inverted()@chest)
        ori('neck',chest.inverted()@neck);ori('head',neck.inverted()@head)
        for s,side in ((-1,'_L'),(1,'_R')):
            active=s==direction
            mix=env if active else 0.
            collar=turn(Z,-s*(5.6*mix+.8*pause))@turn(Y,-s*(4.3*mix+1.3*first))
            upper=turn(X,5.7+4.7*first)@turn(Y,-s*(1.6+3.*pause))
            lower=turn(X,-13.7-9*second-5*first)
            hand=turn(Y,s*2.5)@turn(Z,-s*5.2)
            curl=.34+.18*first-.1*second;spread=.18;thumb=.49+.21*curl
            if active:
                x,y,z,pitch,roll,rotation,c,fan,opposition=_curve(f,hold if man else give)
                pivot=hips+V((0,0,91))+hipQ@V((0,0,12))+spine@V((0,-1,19))+chest@V((6*s,1,21))
                shoulder=pivot+(chest@collar)@V((s*13,1,-2))
                a,b,h=_aim(s,shoulder,V((x,y,z)),_wrist_goal(s,pitch,roll,rotation))
                upper=upper.slerp((chest@collar).inverted()@a,mix)
                lower=lower.slerp(a.inverted()@b,mix)
                hand=hand.slerp(b.inverted()@h,mix)
                curl+=(c-curl)*mix;spread+=(fan-spread)*mix;thumb+=(opposition-thumb)*mix
            ori('clavicle'+side,collar);ori('upper'+side,upper);ori('lower'+side,lower);ori('hand'+side,hand)
            _digits(ori,side,s,curl,spread,thumb)
    for frame in range(181):
        sc.frame_set(frame+1)
        for side in ('_R','_L'):
            name='foot'+side
            slip.append((bones[name].head-rig.data.bones[name].head_local).length)
        samples.append(list(bones['hand_R' if man else 'hand_L'].head))
    print('SIGNAL PLANT',ed,max(slip),'wrist',max(v[2] for v in samples),flush=True)
    assert max(slip)<.15 and max(v[2] for v in samples)>125
    for label,fr in ([('Wait',20),('Knocks',66),('Recognition',117)] if man else [('Offer',42),('Catch',82),('Resolve',129)]):
        action.pose_markers.new(label).frame=fr+1
    sha=export('A_Rigger_Signal')
    (D/'SignalMotion.json').write_text(json.dumps(dict(keys=181,rate=60,max_ankle_drift_cm=max(slip),sha256=sha,wrist=samples),indent=2))
    out=R/'Previews/Livery'/ed
    out.mkdir(exist_ok=True,parents=True)
    sc.frame_set(21 if man else 43)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Signal.blend'),compress=True)
    print('SIGNAL_OK',ed,sha,flush=True)
