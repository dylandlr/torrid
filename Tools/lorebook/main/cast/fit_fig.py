# 2:3 figure -> 3:4 page picture that keeps head and feet: trims the frayed border, widens a thin strip of tar at both sides
from PIL import Image
TOP=dict(rinn=58,iona=52,hessa=35,odo=78,mara=45,iri=65,ruck=65,hale=78,culver=62,anselm=52,marrow=75,ossa=70) # top of the figure, in 750ths
for w,t in TOP.items():
    im=Image.open(f'orig/{w}_fig.jpg');W,H=im.size
    im=im.crop((46,round((t-26)/750*H),W-46,H-40));w0,h=im.size;need=round(h*.75);m=(need-w0+1)//2
    if m>0:
        o=Image.new('RGB',(w0+2*m,h));o.paste(im,(m,0))
        k=48 if w=='iri' else 110 # her fingertips are close to the edge
        o.paste(im.crop((0,0,k,h)).resize((k+m,h),3),(0,0));o.paste(im.crop((w0-k,0,w0,h)).resize((k+m,h),3),(m+w0-k,0));im=o
    print(w,m,im.size);im.save(f'{w}_fig.jpg',quality=94)
