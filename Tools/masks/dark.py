"""the look of dyl's picture: dark room, one big soft key from the front right.  python dark.py K prefix frame,az,el,size ..."""
from view import *
def dark(s,K,H,k=1.):
    for o in [o for o in bpy.data.objects if o.type=='LIGHT']: bpy.data.objects.remove(o)
    w=s.world; w.use_nodes=True; b=w.node_tree.nodes['Background'].inputs; b[0].default_value=(.030,.033,.040,1); b[1].default_value=1
    for az,el,d,size,e,c in((35,38,95,55,1.0,(1,.93,.85)),(-75,20,95,60,.40,(.80,.90,1)),(-20,5,110,30,.10,(1,.95,.9)),(150,35,100,45,.55,(.85,.93,1))):
        l=bpy.data.lights.new('l','AREA'); l.size=size; l.energy=e*k*260000; l.color=c; o=bpy.data.objects.new('l',l); bpy.context.collection.objects.link(o); a,e_=math.radians(az),math.radians(el); v=M.Vector((math.sin(a)*math.cos(e_),-math.cos(a)*math.cos(e_),math.sin(e_))); o.location=H+v*d; o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
if __name__=='__main__':
    K,pre=sys.argv[1:3]; s,P,parts,O=build(K,False); setup(s,K,int(os.environ.get('SMP',24))); L=len(P['frames']['Retract'])-1; H=M.Vector((0,-3,P['hinge']['L']['hz']-2)); dark(s,K,H); R=int(os.environ.get('RES',900))
    for i,a in enumerate(sys.argv[3:]): f,az,el,z=map(float,a.split(',')); pose(P,parts,O,'Retract',min(L,int(f))); shot(H,az,el,z,f'/root/w/o/{pre}{i}.png',(R,R))
