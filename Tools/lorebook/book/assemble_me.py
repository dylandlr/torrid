# python3 assemble_me.py <out.pdf> [scale] [quality]: the main edition from out_me/ (NUM=ME/numbers.json node shoot.js out_me M0.. S..)
import sys,json,io,os
import pymupdf
from PIL import Image
from concurrent.futures import ProcessPoolExecutor as PP
O=json.load(open('ME/order.json'));scale=float(sys.argv[2]) if len(sys.argv)>2 else 1;q=int(sys.argv[3]) if len(sys.argv)>3 else 88
F=lambda k:['FRONT',k]
seq=[F(k) for k in(1,9,2,3,4)]+[o[1:] for o in O['order']]+[F(k) for k in(7,10,8)];LEAD=2 # two cover pages before page 1
def pic(x):
    if x[0]=='IMG':
        im=Image.open(x[1]).convert('RGB')
        if im.width>im.height: h=im.width//2;im=im.crop((x[2]*h,0,x[2]*h+h,im.height))
        im=im.resize((round(1440*scale),round(1920*scale)),3)
    else:
        f=f'{"out" if x[0]=="FRONT" else "out_me"}/{x[0]}_{x[1]:02d}.jpg'
        if scale==1 and q>=88: return open(f,'rb').read()
        im=Image.open(f).convert('RGB').resize((round(1440*scale),round(1920*scale)),3)
    b=io.BytesIO();im.save(b,'JPEG',quality=q,optimize=True);return b.getvalue()
if __name__=='__main__':
    with PP() as ex: P=list(ex.map(pic,seq,chunksize=4))
    os.makedirs('/tmp/me',exist_ok=True)
    for i,p in enumerate(P): open(f'/tmp/me/{i+1:03d}.jpg','wb').write(p)
    W={};doc=pymupdf.open();font=pymupdf.Font('helv')
    for x,p in zip(seq,P):
        pg=doc.new_page(width=540,height=720);pg.insert_image(pg.rect,stream=p)
        if x[0]=='IMG': continue
        s,k=x;d='out' if s=='FRONT' else 'out_me'
        if s not in W: W[s]=json.load(open(f'{d}/{s}.json'))
        tw=pymupdf.TextWriter(pg.rect)
        for t,a,y,w,h in W[s][k-1]:
            a,y,w,h=[v*.75 for v in(a,y,w,h)]
            if y+h>725 or a<-5 or a>540: continue
            L=font.text_length(t,1) or 1;tw.append((a,y+h*.78),t+' ',font=font,fontsize=max(2,min(w/L,h*1.2,200)))
        tw.write_text(pg,render_mode=3)
    toc=[]
    for n in map(str,range(9)):
        if n not in('0','8'): toc.append([1,O['ch'][n][0] if isinstance(O['ch'][n],list) else O['ch'][n],O['start'][n]+LEAD])
        for t,p in O['toc'][n]: toc.append([2 if n not in('0','8') else 1,t.replace('&amp;','&'),p+LEAD])
    doc.set_toc(toc);doc.set_metadata({'title':'Torrid: The Last Rain Papers, main edition','author':'','creator':'','producer':''})
    doc.set_page_labels([{'startpage':0,'prefix':'cover ','style':'D','firstpagenum':1},{'startpage':LEAD,'prefix':'','style':'D','firstpagenum':1}])
    doc.xref_set_key(doc.pdf_catalog(),'PageLayout','/TwoPageRight');doc.save(sys.argv[1],garbage=3,deflate=True);print(len(doc),'pages',len(toc),'bookmarks',os.path.getsize(sys.argv[1])//10**6,'MB')
