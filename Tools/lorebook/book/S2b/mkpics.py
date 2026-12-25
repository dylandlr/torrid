# crops for this section -> board/
from PIL import Image
def go(src,dst,box=None,w=None,q=90):
    i=Image.open('../art/'+src+'.jpg').convert('RGB')
    if box: W,H=i.size;i=i.crop(tuple(int(a*b) for a,b in zip(box,(W,H,W,H))))
    i.save(f'board/{dst}.jpg',quality=q);print(dst,i.size)
go('truce_flags','flags');go('hall_winding','hall');go('noonboat','boat');go('umbrella7','brolly',(.12,.06,.475,.96))
go('urn','urn');go('ice','ice');go('tablecloth','cloth');go('stair','stair');go('jars','jars')
go('tramnight','tram',(.004,.004,.996,.54))
go('women_side','ward')
go('tramnight','foot',(.004,.735,.996,.996))
# the headwater, moved right so that no figure stands on the fold: the bare paint left of the first man is drawn out to fill the margin
import numpy as np
i=Image.open('../art/sluice.jpg').convert('RGB');W,H=i.size;a=np.asarray(i,float);z=int(W*.098);e=int(W*.0455)
# stretched most at the edge, hardly at all beside him
src=np.clip(z+e-1-np.arange(z+e),0,None).astype(float);u=src/(z+e-1);src=z-1-(src*(1-(e/(z+e))*np.minimum(1,u*1.0)))
k=np.clip(np.floor(src).astype(int),0,W-2);f=(src-k)[None,:,None];l=a[:,k]*(1-f)+a[:,k+1]*f
o=np.concatenate([l,a[:,z:]],1).clip(0,255).astype(np.uint8);o=Image.fromarray(o);o.save('board/sluice.jpg',quality=92);print('sluice',o.size,src[:2],src[-1],z)
