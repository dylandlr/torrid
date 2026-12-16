"""Cut the canal crews' shoulder capes, fit over Mantle and Trim, export on the original bind."""
from pathlib import Path
from math import tau,pi,sin,cos,exp
import bpy,bmesh,json,sys
from mathutils import Vector as V
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from loom import limb,ease
SLOTS=('Twill','Leather','Brass','Thread')
HIDE=(.088,.033,.019)
DARK=(.035,.015,.011)
GOLD=(.64,.322,.096)
TIN=(.34,.157,.047)
BONE=(.62,.435,.222)
def mul(c,s):
    return tuple(x*s for x in c)

def material(name):
    m=bpy.data.materials.new(name)
    assert m.name==name
    m.use_nodes=True
    tree=m.node_tree
    shader=tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=(.68,.43,.32,.71)[SLOTS.index(name)]
    shader.inputs['Metallic'].default_value=.8 if name=='Brass' else 0
    color=tree.nodes.new('ShaderNodeVertexColor')
    color.layer_name='Base';color.location=(-500,260)
    source=color.outputs[0]
    if name=='Twill':
        tile=R/'Art/Player/Weave/Twill.png'
        if tile.exists():
            tex=tree.nodes.new('ShaderNodeTexImage')
            tex.image=bpy.data.images.load(str(tile));tex.image.pack()
            tex.location=(-550,60)
            tint=tree.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY'
            tint.location=(-210,250)
            tint.inputs[0].default_value=1.
            tree.links.new(tex.outputs[0],tint.inputs[1]);tree.links.new(source,tint.inputs[2])
            source=tint.outputs[0]
    tree.links.new(source,shader.inputs['Base Color'])
    return m

class Cut:
    def __init__(self):
        self.xyz=[];self.colors=[];self.faces=[];self.slots=[];self.uv=[]
        self.arm=None;self.arm_groups=[]

    def vert(self,p,c):
        self.arm_groups.append(self.arm)
        self.xyz.append(tuple(p));self.colors.append((*c,1))
        return len(self.xyz)-1

    def quad(self,q,slot,coords=None):
        self.faces.append(q);self.slots.append(slot)
        self.uv.extend(coords or [(0,0),(1,0),(1,1),(0,1)])

    def panel(self,fn,slot,c,n,m,scale=(1,1),thick=.22):
        # Each cut has a facing, shaded underside, and turned, leather-bound edges.
        grids=[]
        for inside in (0,1):
            grid=np.empty((n+1,m+1),int)
            for i in range(n+1):
                u=i/n
                for j in range(m+1):
                    v=j/m
                    p,N=fn(u,v)
                    shade=(.39 if inside else .84+.15*sin(pi*v)**.34)
                    grid[i,j]=self.vert(p-N*(inside*thick),mul(c,shade))
                    if i*j:
                        self.quad([grid[i-1,j-1],grid[i,j-1],grid[i,j],grid[i-1,j]],slot,
                            [(a*scale[0]/n,b*scale[1]/m) for a,b in [(i-1,j-1),(i,j-1),(i,j),(i-1,j)]])
            grids.append(grid)
        for a,b in (grids,[g.T for g in grids]):
            for end in (0,-1):
                for i in range(1,len(a)):
                    self.quad([a[i-1,end],a[i,end],b[i,end],b[i-1,end]],1)

    def cord(self,path,r,slot=3,c=BONE,n=6):
        last=None;prev=None
        for i,p in enumerate(path):
            tangent=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
            N=tangent.orthogonal().normalized() if last is None else (last-tangent*tangent.dot(last)).normalized()
            B=tangent.cross(N);last=N
            ring=[self.vert(p+(N*cos(j*tau/n)+B*sin(j*tau/n))*r,c) for j in range(n)]
            if prev:
                for j in range(n):
                    self.quad([prev[j-1],prev[j],ring[j],ring[j-1]],slot)
            prev=ring

    def seam(self,fn,r,slot,c,n,height=0,dash=False):
        def at(t):
            p,N=fn(t)
            return p+N*height
        if dash:
            for i in range(n):
                pts=[at((i+u)/n) for u in (.09,.25,.63,.79)]
                for j in (0,3):
                    pts[j]-=fn((i+.5)/n)[1]*r*1.35
                self.cord(pts,r,slot,c,4)
        else:self.cord([at(i/n) for i in range(n+1)],r,slot,c,n=8)

    def stud(self,fn,r):
        # Turned post with dark socket, rolled rim and a slotted brass cap.
        p,N=fn
        A=V((1,0,0));A=(A-N*N.dot(A)).normalized()
        B=N.cross(A)
        rings=[]
        for h,d,col in [(-.23,1.12,DARK),(.085,1.12,HIDE),(.095,.98,TIN),(.31,.92,GOLD),
                        (.38,.73,GOLD),(.31,.62,TIN),(.44,.53,GOLD),(.47,.045,GOLD)]:
            row=[self.vert(p+r*(N*h+(A*cos(j*pi/10)+B*sin(j*pi/10))*d),col) for j in range(20)]
            if rings:
                prev=rings[-1]
                for j in range(20):
                    self.quad([prev[j-1],prev[j],row[j],row[j-1]],1 if h<.09 else 2)
            rings.append(row)
        self.cord([p+r*(N*.466+(A*.88+B*.48)*i) for i in (-.39,.39)],r*.052,1,DARK)

    def make(self,rig):
        name='SK_Rigger_Livery'
        m=bpy.data.meshes.new(name)
        m.from_pydata(self.xyz,[],self.faces);m.update()
        for slot in SLOTS:m.materials.append(material(slot))
        m.polygons.foreach_set('material_index',np.array(self.slots,'i'))
        m.polygons.foreach_set('use_smooth',np.ones(len(self.faces),bool))
        m.uv_layers.new(name='Atlas').data.foreach_set('uv',np.array(self.uv,'f').ravel())
        m.color_attributes.new(name='Base',domain='POINT',type='FLOAT_COLOR').data.foreach_set('color',np.array(self.colors,'f').ravel())
        m.color_attributes.active_color=m.color_attributes['Base']
        bm=bmesh.new();bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bad=sum(f.calc_area()<.000001 for f in bm.faces)
        assert not bad,bad
        bm.to_mesh(m);bm.free();m.update()
        ob=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(ob)
        ob.parent=rig;ob.modifiers.new('Livery','ARMATURE').object=rig
        for k in ('chest','clavicle_L','upper_L','clavicle_R','upper_R'):
            ob.vertex_groups.new(name=k)
        for j,arm in enumerate(self.arm_groups):
            w=limb(arm,self.xyz[j][2],True) if arm else {'chest':1.}
            # Feather the yoke across the acromion to follow a reaching shoulder.
            x,y,z=self.xyz[j]
            if arm is None and abs(x)>12.85:
                f=.78*ease(abs(x),12.85,18.)*ease(z,153.,151.)
                w={'chest':1-f,'clavicle_L' if x<0 else 'clavicle_R':f}
            for k,v in w.items():
                if v>.000001:ob.vertex_groups[k].add([j],v,'REPLACE')
        return ob


def tailor(ed,rig):
    brine=ed=='Brine'
    e=Cut()
    cloth=(.91,.523,.217) if brine else (.109,.482,.653)
    lining=(.65,.308,.156) if brine else (.14,.33,.45)
    edge=(.185,.071,.034) if brine else (.046,.079,.091)
    # Split mantle, bias cut on each half. The long point clears the old pressure dial.
    for side in (-1,1):
        def cape(u,v):
            a=.012+(pi-.024)*u
            k=cos(a);b=sin(a)
            extent=.81-.34*b**4+.075*cos(6*a+.34*side)
            if not brine:extent-=.122*side*cos(a)+.13*exp(-((a-.63)/.33)**2)
            t=.196+(extent-.196)*v
            N=V((side*b*.68,-k,.45+.79*b*b)).normalized()
            pleat=(sin(26*a+2*v)*.123+.071*cos(42*a-4*v))*sin(v*pi)**.53
            z=151.8-(1 if brine else 1.11)*t**1.515*(10.7+7.6*k**4+1.34*sin(3*a)*side)
            z+=.96+.54*b*b+1.86*(b**4)*v
            p=V((side*b*(10.18+14.7*t),-.3-k*(10.77+5.9*t),z))
            # Ease the edge over the rounded sleeve cap through the reach arc.
            target=150.34-.032*(p.y-.78)**2-.043*(abs(p.x)-16.8)**2
            d=target-p.z
            p.z+=.5*(d+(d*d+.53)**.5)*ease(abs(p.x),10.3,14.6)
            return p+N*pleat,N
        e.panel(cape,0,cloth,90,19,(3.7,.85))
        e.seam(lambda u:cape(u,1),.21,1,edge,110)
        e.seam(lambda u:cape(u,.93),.074,3,BONE,110,.046)
        e.seam(lambda u:cape(u,.884),.052,3,BONE,112,.035,True)
        e.seam(lambda t:cape(0,t),.15,1,HIDE,28)
        for i in ([.159,.203,.44,.565,.822] if brine else [.24,.286,.501,.71,.76]):
            e.seam(lambda t:cape(i,t),.095,1,edge,23,.043)
            e.seam(lambda t:cape(i+.009,t),.049,3,BONE,16,.02,True)
        # Facing along the sternum, stitched through two layers.
        def placket(u,v):
            p,N=cape(u*.044,v)
            return p+N*(.19+.084*sin(pi*u)),N
        e.panel(placket,1,HIDE,6,22,thick=.18)
        e.seam(lambda t:placket(.86,t),.05,3,BONE,15,.023,True)
        for t in (.52,.74):e.stud(placket(.37,t),.364)
        # Shoulder board follows the sleeve cap, hinged to clavicle and upper arm.
        e.arm='_L' if side<0 else '_R'
        def board(u,v):
            d=2*u-1
            width=(3.02 if brine else 3.72)*(1-.37*abs(2*v-1)**5)
            x=14.65+12.8*v-.61*d*d
            y=.1+d*width
            z=151.02-1.36*v-4.4*v**3-.75*d*d
            N=V((side*(.14+.91*v**2),.33*d,1)).normalized()
            return V((side*x,y,z)),N
        e.panel(board,1,edge,16,32,thick=.47)
        for u in (.048,.952):
            e.seam(lambda v:board(u,v),.105,3,BONE,30,.036)
            e.seam(lambda v:board(u+(.055 if u<.5 else -.055),v),.056,3,BONE,18,.04,True)
        def loop(u,v):
            p,N=board(.07+u*.86,.12+.59*v)
            return p+N*(.22+.17*sin(pi*u)),N
        e.panel(loop,0,lining,9,15,(.37,.48),.22)
        e.stud(loop(.5,.19),.727)
        e.stud(board(.5,.85),.59)
        for j in range(2 if brine else 3):
            e.seam(lambda u:loop(.11+.78*u,.5+.132*j+.137*abs(2*u-1)),.115,2,GOLD,12,.067)
        e.arm=None

    # Water-cooled storm collar. Slanted crossover on Marl, side-buttoned stand on Brine.
    seam=.39 if brine else -.45
    def collar(u,v):
        a=seam+u*(tau+.13)+(.10 if brine else .64)*(v-.5)
        f=cos(a);b=sin(a)
        crest=155.52+(.67 if brine else 1.36)*b*b-.49*f+.3*sin(3*a+.23)
        base=149.6+.94*b*b+(.56 if brine else 1.04)*sin(a-.38)
        h=base+(crest-base)*v
        r=13.94-1.19*v+.26*cos(v*pi*2+.15*sin(7*a))
        r+=.47*u**8+.09*sin(21*a+4*v)+.066*cos(33*a-5*v)
        N=V((b,-f,.22)).normalized()
        return V((r*b,-.43-r*f,h)),N
    e.panel(collar,0,lining if brine else cloth,143,18,(4.75,.48),.48)
    for v in (0.,1.):
        e.seam(lambda u:collar(u,v),.224,1,edge,180,.06)
        e.seam(lambda u:collar(u,.092+.81*v),.057,3,BONE,166,.064,True)
    e.seam(lambda v:collar(1,v),.185,1,edge,14)
    if brine:
        # A leather throat latch with twin rivets, keeper, slotted plate and crimped edge.
        def latch(u,v):
            p,N=collar(.814+.18*u,.214+.52*v)
            return p+N*(.245+.058*sin(v*pi)),N
        e.panel(latch,1,HIDE,44,7,thick=.23)
        for v in (.135,.865):e.seam(lambda u:latch(u,v),.049,3,BONE,21,.039,True)
        for u in (.098,.74,.915):
            e.stud(latch(u,.5),.56 if u<.9 else .81)
        for u in (.345,.587):
            e.seam(lambda v:latch(u,v),.163,2,GOLD,10,.245)
        for v in (0.,1.):
            e.seam(lambda u:latch(.345+.242*u,v),.163,2,GOLD,8,.245)
        e.seam(lambda u:latch(.32+.21*u,.5),.124,2,TIN,8,.372)
    else:
        for j in range(2):
            def fold(u,v):
                p,N=collar(u,.105+.31*j+.394*v+.033*sin(4*tau*u))
                return p+N*(.39-.275*v+.114*sin(v*pi)),N
            e.panel(fold,0,lining if j==0 else cloth,127,5,(4.75,.21),.15)
            e.seam(lambda u:fold(u,0),.108,3,edge,168,.018)
        def tab(u,v):
            p,N=collar(.944+u*.053,.047+.91*v)
            return p+N*(.56+.087*sin(u*pi)),N
        e.panel(tab,1,edge,10,14,thick=.25)
        for u in (.095,.905):e.seam(lambda t:tab(u,t),.061,3,BONE,9,.034,True)
        for v in (.244,.75):e.stud(tab(.5,v),.773)
    return e.make(rig)


def produce(ed):
    assert ed in ('Brine','Marl')
    folder=R/'Art/Player'/ed
    out=R/'Previews/Iris'/ed
    bpy.ops.wm.open_mainfile(filepath=str(R/'Previews'/ed/'Tailor.blend'),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    rig=scene.objects['Armature']
    assert len(rig.data.bones)==64 and abs(scene.unit_settings.scale_length-.01)<1e-6
    rig.data.pose_position='REST'
    ob=tailor(ed,rig)
    for v in ob.data.vertices:
        assert 1<=len(v.groups)<=2 and abs(1-sum(g.weight for g in v.groups))<1e-5
    bpy.ops.object.select_all(action='DESELECT')
    for obj in (rig,ob):obj.hide_set(False);obj.select_set(True)
    bpy.context.view_layer.objects.active=rig
    fbx=folder/'SK_Rigger_Livery.fbx'
    bpy.ops.export_scene.fbx(filepath=str(fbx),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
        add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
    report=dict(slots=SLOTS,vertices=len(ob.data.vertices),triangles=len(ob.data.polygons),bones=len(rig.data.bones),movement={})
    # Keep lightweight fit references hidden from the export, adjustable in the scene.
    scene.objects['Tailor_'+ed].hide_set(True)
    scene.objects['Tailor_'+ed].hide_render=True
    with bpy.data.libraries.load(str(folder/'Rigger.blend'),link=False) as (src,target):
        target.objects=['SK_Rigger_'+piece for piece in ('Mantle','Trim','Coat','Face')]
    for ref in target.objects:
        scene.collection.objects.link(ref)
        ref.hide_render=False;ref.hide_set(False);ref.hide_viewport=False
        ref.parent=rig
        for mod in ref.modifiers:
            if mod.type=='ARMATURE':mod.object=rig
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    rig.data.pose_position='POSE'
    for action in bpy.data.actions:
        if not action.name.startswith('A_Rigger_') or '.' in action.name:continue
        rig.animation_data.action=action
        samples=[]
        for frame in np.linspace(*action.frame_range,5):
            scene.frame_set(round(frame))
            posed=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            xyz=np.empty((len(ob.data.vertices),3),'f')
            posed.data.vertices.foreach_get('co',xyz.ravel())
            assert np.isfinite(xyz).all()
            samples.append(xyz)
        report['movement'][action.name]=float(np.linalg.norm(np.array(samples)-samples[0],axis=2).max())
    assert len(report['movement'])>=5
    rig.animation_data.action=bpy.data.actions['A_Rigger_Stand'];scene.frame_set(1)
    rig.hide_set(True)
    camera=scene.camera
    camera.location=(38,-126,163)
    camera.rotation_euler=(V((0,0,152))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=72
    scene.render.resolution_x=1024;scene.render.resolution_y=768
    scene.cycles.samples=3
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_perspective='CAMERA'
            view.overlay.show_overlays=False
            view.shading.type='MATERIAL'
    bpy.context.view_layer.objects.active=ob
    scene.render.filepath=str(out/'Livery.png')
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Livery.blend'),compress=True)
    (folder/'Livery.json').write_text(json.dumps(report,indent=2))
    print('LIVERY PASS',ed,report,flush=True)
    if '--render' in sys.argv:bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    for ed in ('Brine','Marl'):produce(ed)

