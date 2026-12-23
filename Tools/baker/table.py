"""Write Docs/Armoury/BakerLines.json and print the table for BakerVoice.h: python3 Tools/baker/table.py OUT SCRIPTS.json"""
import json,sys
OUT,SCRIPTS=sys.argv[1:3]
R=[r for r in json.load(open(OUT+'/lines.json')) if not r['group'].startswith('Unused')]
G=['LacquerDraw','LacquerReload','LacquerDry','LastShot','CapstanDraw','CapstanReload','CapstanDry','LongBurst','Kill','Miss','Effort']
R.sort(key=lambda r:(G.index(r['group']),r['file']))
out=[dict(file=r['file']+'.wav',group=r['group'],words=r['words'],seconds=r['takes'][0]['sec'],lufs=r['takes'][0]['lufs'],true_peak_db=r['takes'][0]['dbtp'],take=r['takes'][0]['take'],source=r['source']+str(r['takes'][0]['take'])) for r in R]
rows=[]
for g in G:
    s=[o['seconds'] for o in out if o['group']==g];rows.append('        {"%s",%d,{%s}},'%(g,len(s),','.join('%.2f'%x for x in s)))
print('\n'.join(rows))
T={'voice':{'name':'Baker','voice_id':'AWU9M2EuuNj0nG2hZu2y','service':'ElevenLabs','model':'eleven_v4','settings':'defaults, two takes a script (one take of D)','credits':1528,'plan':'free: no commercial licence, see BakerLines.md'},'scripts':json.load(open(SCRIPTS)),'lines':out}
json.dump(T,open('Docs/Armoury/BakerLines.json','w'),indent=1,ensure_ascii=False)
