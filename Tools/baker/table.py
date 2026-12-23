"""Write Docs/Armoury/BakerLines.json and print the table for BakerVoice.h: python3 Tools/baker/table.py OUT SCRIPTS.json"""
import json,sys
OUT,SCRIPTS=sys.argv[1:3]
R=[r for r in json.load(open(OUT+'/lines.json'))]
G=['LacquerDraw','LacquerReload','LacquerDry','LastShot','CapstanDraw','CapstanReload','CapstanDry','LongBurst','Kill','Miss','Effort']
R.sort(key=lambda r:(G.index(r['group']),r['file']))
out=[dict(file=r['file']+' B'[k].strip()+'.wav',group=r['group'],number=int(r['file'][-2:]),take='AB'[k],words=r['words'],seconds=t['sec'],lufs=t['lufs'],true_peak_db=t['dbtp'],source=r['source']+str(t['take'])) for r in R for k,t in enumerate(r['takes'])]
rows=[]
for g in G:
    s=[[t['sec'] for t in r['takes']]+[0]*(2-len(r['takes'])) for r in R if r['group']==g];rows.append('        {"%s",%d,{%s}},'%(g,len(s),','.join('{%.2f,%.2f}'%tuple(x) for x in s)))
print('\n'.join(rows))
T={'voice':{'name':'Baker','voice_id':'AWU9M2EuuNj0nG2hZu2y','service':'ElevenLabs','model':'eleven_v4','settings':'defaults, two takes a script (one take of D)','credits':1528,'plan':'free: no commercial licence, see BakerLines.md'},'scripts':json.load(open(SCRIPTS)),'lines':out}
json.dump(T,open('Docs/Armoury/BakerLines.json','w'),indent=1,ensure_ascii=False)
