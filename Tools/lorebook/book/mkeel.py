# the printer's eel: a one-colour block cut from the shad plate -> board/eel.png
from PIL import Image,ImageFilter
import numpy as np
im=Image.open('../art/shad_plate.jpg').convert('L').resize((3000,2000),Image.LANCZOS)
a=np.asarray(im,float);lo=np.asarray(im.filter(ImageFilter.GaussianBlur(16)),float)
det=a+1.5*(a-lo)
k=np.clip((104-det)/30+.5,0,1)
s=np.asarray(im.resize((600,400)).filter(ImageFilter.GaussianBlur(1)),float)<150
seen=np.zeros_like(s);st=[(200,300)];seen[200,300]=1
while st:
    y,x=st.pop()
    for v,u in((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
        if 0<=v<400 and 0<=u<600 and s[v,u] and not seen[v,u]: seen[v,u]=1;st.append((v,u))
M=Image.fromarray((seen*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7)).resize((3000,2000),Image.BILINEAR)
k=k*(np.asarray(M)>100)
out=np.zeros(a.shape+(4,),np.uint8);out[...,3]=(k*255).astype(np.uint8);out[...,:3]=(18,15,13)
Image.fromarray(out).save('board/eel.png',optimize=True)

