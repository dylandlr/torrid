"""Regression guard for the hand-off. No file writes. Compare the game log, portable kit and rig manifests."""
import hashlib,json,posixpath,re,sys
from pathlib import Path
from zipfile import ZipFile
from html.parser import HTMLParser

root=Path(__file__).resolve().parents[1]
def digest(file):
    with file.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(path):
    return path.read_text(encoding='utf-8-sig')

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.urls=[]
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k=='id':
                assert v not in self.ids,v
                self.ids.add(v)
            if k in ('src','href','poster'):self.urls.append(v)

def main():
    out=root/'Builds/Torrid-Foundry.zip'
    assert out.with_suffix('.sha256').read_text().split()==[digest(out),out.name]
    base=root/'Art/Service'
    with ZipFile(out) as z:
        names=set(z.namelist())
        assert len(names)==len(z.infolist())
        for n in names:
            if n=='Start.txt':continue
            src=(root/n).resolve()
            assert src.is_relative_to(root) and src.is_file()
            if '/Rigged/' in n or n.endswith('.mp4') or n.startswith('Art/Service/'):
                assert digest(src)==hashlib.sha256(z.read(n)).hexdigest(),n
        page=Links()
        page.feed(z.read('Docs/Foundry.html').decode('utf8'))
        for url in page.urls:
            if url.startswith('#'):assert url[1:] in page.ids,url
            else:assert posixpath.normpath(posixpath.join('Docs',url)) in names,url
        print('Verified',len(names),'archive members and',len(page.urls),'local links')
    summary=read(root/'Saved/Logs/CheckCassette.log')
    imports=read(root/'Saved/Logs/CheckBlender.log')
    film=read(root/'Saved/Logs/WorksFilm.log')
    check=read(root/'Saved/Logs/WorksCheck.log')
    total=0
    for k,name in enumerate(('Dew','Sweep','Porter','Mole')):
        m=json.loads(read(base/'Rigged'/(name+'.json')))
        assert digest(base/'Rigged'/(name+'.glb'))==m['glb']['sha']
        assert digest(root/'Content/Models/Works'/(name+'.train'))==m['sha']
        assert digest(base/(name+'.glb'))==m['original']
        assert digest(base/'Alloy'/(name+'_Enamel.png'))==m['base']
        links=m['groups']
        inside=sum(l['triangles'] for l in links if l['role']==2)
        outside=sum(l['triangles'] for l in links if l['role']!=2)
        assert sum(l['triangles'] for l in links if l['role']==0)==50000
        moves=[sum(l['animated'] for l in links if (l['role']==2)==flag) for flag in (False,True)]
        assert moves[1]==6 and moves[0]>=6
        assert f'IMPORT PASS {name} {inside+outside} triangles {sum(moves)} moving groups' in imports
        assert f'{name} 5061 internal pairs clear' in summary
        assert re.search(name+r' \d+ pairs over 241 poses; 0 intersections',summary)
        for log in [film,check]:
            assert 'VEY bench complete' in log
            assert f'VEY movement {name} exterior={outside} internal={inside} links={len(links)}' in log,name
            for layer,motion in enumerate(moves):
                assert f'VEY bench cut {k*2+layer} moving={motion} ' in log
        total+=inside+outside
        print(name,outside,'shell +',inside,'inside,',sum(moves),'moving groups')
    print('PASS',total,'triangles across the four complete models')
if __name__=='__main__':main()
