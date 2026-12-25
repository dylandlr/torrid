# python3 assemble.py <out.pdf> [scale] [quality]: page pictures + invisible words + bookmarks -> one PDF
import sys,json,io
import pymupdf
from PIL import Image
from pages import order,T,_w
out=sys.argv[1];scale=float(sys.argv[2]) if len(sys.argv)>2 else 1;q=int(sys.argv[3]) if len(sys.argv)>3 else 0
W={}
def words(s):
    if s not in W: W[s]=json.load(open(f'out/{s}.json'))
    return W[s]
seq=[('FRONT',k) for k in (1,9,2,3,4,5,6)]+[(s,k) for _,s,k in order()]+[('FRONT',7),('FRONT',10),('FRONT',8)]
doc=pymupdf.open();font=pymupdf.Font('helv')
for s,k in seq:
    pg=doc.new_page(width=540,height=720);f=f'out/{s}_{k:02d}.jpg'
    if scale==1 and not q: pg.insert_image(pg.rect,filename=f)
    else:
        im=Image.open(f);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.LANCZOS);b=io.BytesIO();im.save(b,'JPEG',quality=q or 85,optimize=True);pg.insert_image(pg.rect,stream=b.getvalue())
    tw=pymupdf.TextWriter(pg.rect)
    for t,x,y,w,h in words(s)[k-1]:
        x,y,w,h=[v*.75 for v in (x,y,w,h)]
        if y+h>725 or x<-5 or x>540: continue
        L=font.text_length(t,1) or 1;size=max(2,min(w/L,h*1.2,200))
        tw.append((x,y+h*.78),t+' ',font=font,fontsize=size)
    tw.write_text(pg,render_mode=3)
idx={}
for i,(s,k) in enumerate(seq): idx[s,k]=i+1
CH={'S1':'The Lot','S2a':'The War, the Fish and the Water','S3a':'People and Their Papers','S4a':'The City by the Cup','S5a':'Machines, Animals and Arms','S6':'The Last Hand'}
ent={idx[s,k]:t for s,d in T.items() for t,k in d.items()}
toc=[[1,'Contents',6]]
L2=1
for n,v in _w.items():
    ent[idx[f'P{n}',1]]=None
PLT={f'P{n}':v['title'] for n,v in _w.items()}
pe={}
for n,v in _w.items():
    for k,w in v['where'].items():
        if k!='O': pe.setdefault(idx[f'P{n}',w],[]).append(v['titles'][int(k)])
ent={k:v for k,v in ent.items() if v}
for i,(s,k) in enumerate(seq,1):
    if s=='DV' and k in (1,3): toc.append([1,'Vey, Told Plainly' if k==1 else 'The Papers',i])
    if s in PLT and k==1: toc.append([2,PLT[s],i])
    for t in pe.get(i,[]): toc.append([3,t.replace('&amp;','&'),i])
    if s in CH and k==1: toc.append([2,CH[s],i])
    if i in ent: toc.append([3,ent[i],i])
doc.set_toc(toc)
doc.set_metadata({'title':'Torrid: The Last Rain Papers','author':'','creator':'','producer':''})
doc.set_page_labels([{'startpage':0,'prefix':'cover ','style':'D','firstpagenum':1},{'startpage':2,'prefix':'','style':'D','firstpagenum':1}])
doc.xref_set_key(doc.pdf_catalog(),'PageLayout','/TwoPageRight')
doc.save(out,garbage=3,deflate=True)
print(len(doc),'pages',len(toc),'bookmarks')
