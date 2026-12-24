"""Reference silhouettes for the camera search: reference/*.jpeg -> reference/mask_{i}.npy (bool, full res)."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
H=Path(__file__).resolve().parent/'reference'
for i,n in enumerate(('front','left','back','right')):
    a=np.asarray(Image.open(H/f'{i}_{n}.jpeg').convert('RGB')).astype(int)
    m=a.sum(2)<3*232
    m=ndimage.binary_opening(m,iterations=2);lab,k=ndimage.label(m)
    if k>1:m=lab==(np.argmax(ndimage.sum(m,lab,range(1,k+1)))+1)
    np.save(H/f'mask_{i}.npy',m);print(n,m.mean().round(3),m.shape)
