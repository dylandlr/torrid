# python3 mkpics.py: chapters 1-8 (plain.json); python3 mkpics.py 9 10 11 12: the later chapters (plain2.json)
import json,re,sys
NS=[int(x) for x in sys.argv[1:]] or list(range(1,9));OUT='plain2' if NS[0]>8 else 'plain'
from extra import X
E0=json.load(open('/home/user/torrid/Tools/lorebook/ending.json'))
it=E0['items'][0];STY=it['prompt'].split(' COLOUR IS LOUD HERE.')[0]
REF=it['image_urls'];items=[]
END=' Edge to edge, no border, no text, no letters, no numbers, no signature, an original style.'
for n in NS:
    d=json.load(open(f'c{n}.json'))
    for k,e in enumerate(d['entries']):
        if (n,k) in X and not (e.get('pic') and e['pic'].get('new')):
            a,s,c=X[n,k];e['pic']={'new':s,'aspect':a};e['caption']=c
        p=e.get('pic')
        if p and p.get('new'):
            w=re.sub(r"^(The|A|How|Why) ",'',e['title']);i=f"p{n}_"+'_'.join(re.sub(r'[^a-z ]','',w.lower().replace('’','')).split()[:2]);
            if i in {q['id'] for q in items}: i+='b'
            p['id']=i
            items.append(dict(id=i,aspect_ratio=p['aspect'],image_urls=REF,prompt=STY+' COLOUR IS LOUD HERE. The one strong colour named below is the large stain: one big shape, at least a quarter of the board, bared to strong, saturated, flat stain, as bold as the ochre wall and red faces in the attached pictures; brown is only a thin edge around it. Everything else is black tar and bare salt. The picture: '+p['new'].strip()+END))
    json.dump(d,open(f'c{n}.json','w'),ensure_ascii=False,indent=1)
assert len({i['id'] for i in items})==len(items)
json.dump({'endpoint':E0['endpoint'],'defaults':E0['defaults'],'items':items},open('/home/user/torrid/Tools/lorebook/'+OUT+'.json','w'),ensure_ascii=False,indent=1)
from collections import Counter
print(len(items),Counter(i['aspect_ratio'] for i in items));print(' '.join(i['id'] for i in items))
print([len(i['prompt']) for i in items][:3])
