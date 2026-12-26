import sys,glob
from PIL import Image
d=sys.argv[1];cols=int(sys.argv[2]) if len(sys.argv)>2 else 3
P=sorted(glob.glob(d+'/page*.png'));S=[]
for i in range(0,len(P),2):
    a=[Image.open(p).convert('RGB').resize((450,600)) for p in P[i:i+2]];c=Image.new('RGB',(900,600));[c.paste(x,(450*k,0)) for k,x in enumerate(a)];S.append(c)
r=(len(S)+cols-1)//cols;o=Image.new('RGB',(cols*915,r*615),'#777')
for k,c in enumerate(S):o.paste(c,(k%cols*915,k//cols*615))
o.save(sys.argv[3] if len(sys.argv)>3 else d+'_sheet.jpg',quality=85);print(o.size)
