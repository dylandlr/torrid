import sys,glob
from PIL import Image
for c in sys.argv[1:]:
    f=sorted(glob.glob(f'/tmp/pl/{c}_*.jpg'));n=(len(f)+7)//8;W=Image.new('RGB',(8*250+36,n*338),(120,120,120))
    for i,x in enumerate(f):W.paste(Image.open(x).resize((250,333)),((i%8)*250+(i%8)//2*12,(i//8)*338))
    W.save(f'/tmp/pl/sheet_{c}.jpg',quality=86)
