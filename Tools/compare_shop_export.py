import hashlib,struct
from pathlib import Path
def summary():
    items={}
    with Path('Content/Models/Streets.tide').open('rb') as f:
        m,n=struct.unpack('<4si',f.read(8))
        assert m==b'VEY1'
        for i in range(n):
            head=f.read(40)
            raw,style,x,y,z,size,packed=struct.unpack('<16si3fii',head)
            key=raw.rstrip(b'\0').decode()
            items.setdefault(key,hashlib.sha256()).update(head+f.read(packed))
        assert not f.read()
    result={k:v.hexdigest() for k,v in items.items()}
    for file in ('Streets.json','../Story/shops.json'):
        result[file]=hashlib.sha256((Path('Content/Models')/file).read_bytes()).hexdigest()
    return result
if __name__=='__main__':
    import json,sys
    record=Path('Saved/Logs/SignSurvey.json')
    if '--before' in sys.argv:record.write_text(json.dumps(summary(),indent=2))
    else:
        before=json.loads(record.read_text())
        now=summary()
        assert set(before)==set(now)
        diff=[k for k in before if before[k]!=now[k]]
        print('Changed',diff,'identical',len(now)-len(diff))
        assert all(k.startswith(('WdsParlour','WdsCab','WdsBoat')) for k in diff)
