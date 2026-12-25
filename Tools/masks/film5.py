import sys; from view import *; from dark import dark
K,tag,a,b=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); s,P,parts,O=build(K); setup(s,K,12); hz=163.3 if K=='oakum' else 152.6; H=M.Vector((0,-3,hz-2)); dark(s,K,H); s.render.use_persistent_data=True; n=len(P['frames']['Retract'])
for f in range(a,b): pose(P,parts,O,'Retract',round(f*(n-1)/35)); shot(H,-62,3,22,f'/root/w/f6/{K}_{tag}_{f:03d}.png',(640,720))
