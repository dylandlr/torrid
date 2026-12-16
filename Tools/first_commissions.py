"""Make a reproducible offline copy of the first two art briefs with their exact inputs."""
from foundry import ROOT, ART, gather, load, make_queue, references, sha
from zipfile import ZipFile, ZipInfo
import io, argparse, hashlib
from PIL import Image

def build():
    items={}
    rows, ids, clips=gather()
    master=load(ART/'Generation.json')
    if master['spend_enabled'] or master['jobs']!=make_queue(ids,references()):
        raise ValueError('Check the planning manifest and reference hashes first.')
    jobs={j['id']:j for j in master['jobs']}
    for code, title, ref_ids in [
        ('A01','Paired hands',('hands','mantle')),
        ('A04','Mira Lockley at Ash Stairs',('shop','alley','cloth'))
    ]:
        job=jobs[code]
        if tuple(r['id'] for r in job['references'])!=ref_ids or job['depends']:
            raise ValueError('Reference roles or dependencies changed')
        notes=['# '+code+' · '+title,'','Read the brief before choosing a tool. Use the field of view of the first image. Keep all images separate and in order.','',
            '## Inputs','']
        for i,r in enumerate(job['references'],1):
            p=(ROOT/r['path']).resolve()
            if not p.is_relative_to(ROOT) or p.suffix.lower()!='.jpg' or sha(p)!=r['sha256']:
                raise ValueError(r['path'])
            data=p.read_bytes()
            with Image.open(io.BytesIO(data)) as im:
                w,h=im.size
                if im.format!='JPEG':raise ValueError(p)
                im.verify()
            filename=f"{i:02}_{r['id']}.jpg"
            notes.extend([f"- [{filename}]({filename}) · {r['role']} · {w} × {h}"])
            items[code+'/'+filename]=data
        notes.extend(['','## Check before any further work','',job['accept'],'',
            'Use the original camera crop. Review at 100% and compare against the first input. Flag any changed landmarks, poor contact or loss of brushwork. Return an image for review. Leave final geometry, lettering and rigging under local control.','','## Prompt','','[Open the plain text prompt](Prompt.txt)',''])
        items[code+'/Review.md']='\n'.join(notes).encode()
        items[code+'/Prompt.txt']=(job['prompt']+'\n').encode()
    items['SHA256.txt']=''.join(hashlib.sha256(b).hexdigest()+'  '+n+'\n' for n,b in items.items()).encode()
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for k,v in items.items():z.writestr(ZipInfo(k),v)
    with ZipFile(io.BytesIO(buf.getvalue())) as z:
        if z.testzip() or z.namelist()!=list(items) or any(z.read(k)!=v for k,v in items.items()):raise ValueError('Archive verification failed')
    return buf.getvalue()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',action='store_true',help='Create or refresh the generated preview pack')
    args=p.parse_args()
    pack=build()
    dest=ROOT/'Previews'/'FirstCommissions.zip'
    if args.build:dest.write_bytes(pack)
    if dest.read_bytes()!=pack:raise ValueError('Archive differs from current references')
    print('PASS paired hands and Ash Stairs, five checked JPEGs, two prompts, two review sheets and checksums',len(pack))

