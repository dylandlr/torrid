"""Baked 60 Hz performance library. Local body axes are X across, -Y forward, Z up."""
import bpy,os,sys,json,hashlib,wave,math,re
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
import numpy as np
from math import sin,cos,pi,exp
R=Path(__file__).resolve().parents[1];D=R/'Art/Motion'
edition=os.environ.get('TORRID_TAKE','')
if edition:
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,35}',edition)
    D=D/'Editions'/edition
if (D/'Verified.json').exists() or (D/'Pending.json').exists():raise ValueError('Choose a new take edition for changes')
cfg=json.loads((D/'Choreography.json').read_text(encoding='utf-8-sig'))
report={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snd(code):
    with wave.open(str(D/(code+'.wav')),'rb') as f:
        assert f.getsampwidth()==2
        rate=f.getframerate();a=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,f.getnchannels()).mean(1)/32768.
    assert np.max(abs(a))<1 and np.std(a)>.005
    t=np.arange(len(a))/rate
    # Game reader accepts only a canonical 44-byte RIFF header, stereo at 44100 Hz.
    samples=np.interp(np.arange(math.floor(t[-1]*44100))/44100,t,a)
    samples*=min(.89/abs(samples).max(),.118/np.std(samples))
    output=R/'Content/AudioSource'/('VO_EX_'+(edition+'_' if edition else '')+code+'.wav')
    with wave.open(str(output),'wb') as f:
        f.setnchannels(2);f.setframerate(44100);f.setsampwidth(2)
        f.writeframes(np.repeat(np.round(samples*32767).astype('<i2'),2).tobytes())
    assert output.stat().st_size==44+len(samples)*4
    n=round(t[-1]*60)
    level=np.array([np.sqrt(np.mean(a[max(0,int((i/60-.024)*rate)):int((i/60+.033)*rate)]**2)) for i in range(n+1)])
    amp=np.convolve(np.clip((level-.016)/max(.03,np.percentile(level,91)),0,1),[.12,.23,.30,.23,.12],mode='same')
    amp[:2]=0;amp[-2:]=0
    return n,amp
def pulse(t,keys,sigma):
    return max([0]+[exp(-((t-k)/sigma)**2) for k in keys])
def gate(t,a,b):
    f=max(0,min(1,(t-a)/(b-a)))
    return f*f*(3-2*f)
def take(actor,kind,rule):
    code=rule.get('id',actor+'_'+kind)
    assert re.fullmatch('[A-Za-z0-9_]+',code) and code not in report
    cycles=rule.get('cycles',1);walk=kind in ('walk','hurry','survey');speak=kind=='say'
    if speak:frames,env=snd(code)
    elif walk:frames=rule['frames']*cycles
    elif kind=='idle':frames=360
    else:frames=180
    assert 30<=frames<3600
    s.frame_start=1;s.frame_end=1+frames
    act=bpy.data.actions.new('EX_'+code);act.use_fake_user=True;rig.animation_data.action=act
    for p in bones:p.matrix_basis=Matrix.Identity(4);p.rotation_mode='QUATERNION'
    # Explicit reference keys protect against stale limbs on sparse action changes.
    for p in bones:
        for channel in ('rotation_quaternion','location','scale'):
            p.keyframe_insert(data_path=channel,frame=1)
    prev={};targets=[];events=[];peak=0
    pace=rule.get('stride',0)*scale*cfg.get('strideFactor',{}).get(actor,1.)
    def rot(name,q):
        p=bones[name];quat=q.copy()
        if name in prev and quat.dot(prev[name])<0:quat.negate()
        prev[name]=quat.copy();p.rotation_quaternion=quat
        p.keyframe_insert(data_path='rotation_quaternion',frame=fr)
    def twist(name,axis,degrees):
        rot(name,Quaternion(rest[name].inverted()@Vector(axis),math.radians(degrees)))
    def move(name,v):
        p=bones[name];p.location=rest[name].inverted()@Vector(v)
        p.keyframe_insert(data_path='location',frame=fr)
    X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
    if walk:
        sys.path.insert(0,str(R/'Tools'))
        from motion_gait import Walk
        with np.load(R/'Art/Cast'/actor/'Fitted.npz') as data:
            gait=Walk(head,rest,scale,data['a'][:int(data['first']),:3],pace,kind)
    if layered:
        # Settle a damped chain for three pre-roll cycles before baking the final loop.
        bend=np.zeros((5,2));speed=bend.copy();trail=[]
        for i in range(-frames*3,frames+1):
            phi=2*pi*i*cycles/frames
            drive=np.array([-2.9-2.1*cos(2*phi),4.9*sin(phi-.7)]) if walk else np.array([-1.4-.6*sin(2*phi),1.1*sin(phi)])
            for j in range(5):
                target=drive if j==0 else bend[j-1]*.68
                speed[j]+=((target-bend[j])*(380-36*j)-speed[j]*23)/60
                bend[j]+=speed[j]/60
            if i>=0:trail.append(bend.copy())
    for idx in range(frames+1):
        fr=idx+1;t=idx/60;q=idx/frames;theta=2*pi*q
        # Explicit reset at either boundary of every one-shot.
        fade=gate(q,0,.065)*gate(q,1,.89)
        if walk:
            look=gate(q,.18,.32)*gate(q,.73,.51) if kind=='survey' else 0
            for j,(suf,target) in enumerate(gait.pose(q*cycles,rot,move,look)):
                phase=(q*cycles+j*.5)%1
                targets.append((fr,'foot'+suf,target,phase<=.6))
                if idx<frames and (idx%(frames//cycles))==j*frames//(2*cycles):events.append([idx,'plant'+suf])
            blink=pulse(q,[.207,.633],.015) if kind=='survey' else 0
        elif kind=='idle':
            # Listen to the regulator, take a breath and look back at the customer.
            glance=gate(q,.21,.32)*gate(q,.69,.59)
            lift=.5-.5*cos(2*theta)
            twist('spine',X,1.6*lift)
            twist('chest',Z,5*glance)
            twist('neck',X,9*glance)
            twist('head',Z,18*glance-2*sin(theta))
            twist('lower_R',X,-12-6*glance)
            twist('lower_L',X,-9-2*lift)
            blink=pulse(q,[.245,.62,.933],.013)
        else:
            # Alternating anticipation, reach, dwell and settle. Wrist and fingers trail the elbow.
            beats=rule.get('beats',[.96,1.92]);accent=pulse(t,beats,.24)*fade
            reach=gate(q,.16,.44)*gate(q,.84,.68);ease=gate(q,.23,.49)*gate(q,.90,.71)
            if speak:
                reach*=.63;ease*=.62
            nod=fade*(.53*sin(theta*2)+accent)
            twist('spine',X,4*reach-1.3*pulse(q,[.13],.04))
            twist('chest',Z,-6*reach+1.7*sin(theta));twist('neck',X,3.4*nod)
            twist('head',Z,fade*(4.8*sin(theta-.5)+3.1*accent))
            twist('head',X,2*reach-2.1*accent)
            twist('upper_R',X,-29*reach+3.3*nod);twist('lower_R',X,-49*ease-4*accent)
            twist('upper_R',Y,2*reach);twist('hand_R',Z,19*ease)
            twist('hand_R',X,7*ease+6*accent)
            twist('lower_L',X,-9*fade-6*accent);twist('upper_L',X,-4*nod)
            for dig in range(1,5):
                for k in range(3):twist('digit%d_%d_R'%(dig,k),Y,(2 if dig==1 else 15+dig)*ease)
            blink=pulse(t,rule.get('blinks',[.57,2.44]),.064)
            amp=float(env[idx]) if speak else 0
            cues=rule.get('cues',{})
            close=pulse(t,cues.get('close',[]),.050)
            bite=pulse(t,cues.get('bite',[]),.060)
            O=pulse(t,cues.get('round',[]),.10)
            jaw=amp*(1-close)*(.93-.47*bite)
            peak=max(peak,jaw)
            move('jaw',(.031*jaw,.12*jaw-.05*O,-.72*jaw))
            move('lip',(0,-.156*O-.088*bite,.13*jaw-.052*close))
            for sign,l in [(-1,'L'),(1,'R')]:
                move('brow_'+l,(0,-.026*accent,.142*nod+sign*.089*accent))
                move('smile_'+l,(sign*(.091*nod-.25*O),-.096*O,.091*accent-.17*jaw))
            move('breath',(0,-.033*sin(theta*2),.04*sin(theta*2)))
        if layered:
            for j,(rx,ry) in enumerate(trail[idx]):
                k='silk%d'%j
                rot(k,rest[k].inverted()@Quaternion(X,math.radians(rx))@Quaternion(Y,math.radians(ry))@rest[k])
        for side in ('L','R'):
            move('lidHigh_'+side,(0,-.103*blink,-.677*blink))
            move('lidLow_'+side,(0,-.053*blink,.511*blink))
    if speak:
        assert peak>.31
        events.extend([[round(k*60),tag] for tag,keys in rule['cues'].items() for k in keys])
    elif kind=='indicate':events.append([99,'indicate'])
    for frame,label in sorted(events):act.pose_markers.new(label).frame=frame+1
    err=0.;contact=0.
    for frame,bone,target,planted in targets:
        if frame!=s.frame_current or frame==1:s.frame_set(frame)
        gap=(bones[bone].head-target).length
        err=max(err,gap)
        if planted:contact=max(contact,gap)
    assert err<.035,(code,err)
    metrics=[]
    if walk:
        from motion_review import audit
        metrics,_=audit(s,rig,frames,pace,cycles)
        print('CHECK',code,metrics,flush=True)
        s.frame_set(frames+1)
        ends={p.name:p.matrix.copy() for p in bones}
        s.frame_set(1)
        assert max(np.max(abs(np.array(p.matrix)-np.array(ends[p.name]))) for p in bones)<.015
    s.frame_set(1)
    f=D/('A_EX_'+code+'.fbx')
    res=bpy.ops.export_scene.fbx(filepath=str(f),check_existing=False,use_selection=True,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',object_types={'ARMATURE'},
        primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    assert 'FINISHED' in res
    report[code]=dict(actor=actor,kind=kind,frames=frames,seconds=frames/60,markers=sorted(events),cycles=cycles,stride_cm=pace,cm_s=pace*cycles*60/frames,
        gait=metrics,contact_cm=contact,max_error_cm=err,hash=sha(f),audio=sha(D/(code+'.wav')) if speak else None)
    print('TAKE',code,frames,'frames',len(events),'events',round(err,6),'cm error',flush=True)
for actor in cfg['actors']:
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,39}',actor)
    bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Cast'/actor/(actor+'.blend')))
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene;s.render.fps=60
    rig=bpy.data.objects['Armature'];bones=rig.pose.bones
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
    layered=actor in cfg.get('layered',[])
    sys.path.insert(0,str(R/'Tools'))
    if layered:
        from loom import assemble
        boots=assemble(rig,actor,D,R/'Art/Cast'/actor/'Fitted.npz')
        bones=rig.pose.bones
    head={p.name:p.bone.head_local.copy() for p in bones}
    rest={p.name:p.bone.matrix_local.to_quaternion() for p in bones}
    scale=head['pelvis'].z/91.
    if not layered and actor in cfg.get('profiles',{}):
        sys.path.insert(0,str(R/'Tools'))
        from motion_tailor import coat
        coat(rig,actor,D,R/'Art/Cast'/actor/'Fitted.npz',cfg['profiles'][actor])
    for name in (('walk','hurry','indicate','idle','survey') if layered else ('walk','hurry','indicate')):take(actor,name,cfg.get(name,{}))
    for rule in cfg['performance']:
        if rule['speaker']==actor:take(actor,'say',rule)
    bpy.ops.wm.save_as_mainfile(filepath=str(D/(actor+'_Performance.blend')),compress=True)
(D/'Takes.json').write_text(json.dumps(report,indent=2))
if edition:
    (R/'Content/Models'/('Stride_'+edition+'.txt')).write_text(''.join(
        f"{k} {v['stride_cm']*v['cycles']:.8f} {v['frames']}\n" for k,v in report.items() if v['stride_cm']))
print('MOTION_OK',len(report))
