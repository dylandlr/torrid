"""Compare the packaged benchmark films against the editor films, stop by stop.

python -B Tools/moth_bench_compare.py <Edition>
Decodes the same frame from both films at each stop, records the mean RGB difference
(threshold 4 of 255) and the capture frame times, into Docs/Spindle/BenchCompare<Edition>.json.
"""
import json,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import studio
from movies import executable
R=studio.R
DOCS=R/'Docs/Spindle'
def frame(film,at,dest):
    subprocess.run([str(executable()),'-loglevel','error','-nostdin','-y','-ss',f'{max(at,0):.2f}','-i',str(film),'-frames:v','1',str(dest)],check=True)
    with Image.open(dest) as im:return im.convert('RGB')
def compare(edition):
    report={}
    worst=0.
    with tempfile.TemporaryDirectory(dir=R/'Saved',prefix='BenchCompare_') as folder:
        for phase in ('Morning','Midday','Evening'):
            a=json.loads((DOCS/f'Bench{phase}.json').read_text(encoding='utf-8'))
            b=json.loads((DOCS/f'Bench{phase}{edition}.json').read_text(encoding='utf-8'))
            assert a['frames']==b['frames'] and a['receipts']==b['receipts']==4,(phase,a['frames'],b['frames'])
            stops=[]
            for sa,sb in zip(a['stops'],b['stops']):
                assert sa['index']==sb['index']
                at=(sa['frame']-1)/a['rate']-3. if sa['index'] else 6.
                x=frame(R/a['film'],at,Path(folder)/'a.png');y=frame(R/b['film'],at,Path(folder)/'b.png')
                delta=sum(ImageStat.Stat(ImageChops.difference(x,y)).mean)/3
                worst=max(worst,delta)
                stops.append(dict(name=sa['name'],meanDelta=round(delta,3),editorMs=sa['meanMs'],packagedMs=sb['meanMs'],
                    editorP95=sa['p95Ms'],packagedP95=sb['p95Ms'],prompt=sa['prompt'] and sb['prompt'],
                    mapsEditor=f"{sa['mapsResident']}/{sa['maps']}",mapsPackaged=f"{sb['mapsResident']}/{sb['maps']}"))
            report[phase]=dict(stops=stops,editorFilm=a['film'],packagedFilm=b['film'],packagedModule=b['module'])
    report['threshold']=4.
    report['worstMeanDelta']=round(worst,3)
    report['passed']=worst<=4.
    studio.write(DOCS/f'BenchCompare{edition}.json',json.dumps(report,indent=1)+'\n')
    print(edition,'worst',round(worst,3),'passed',report['passed'])
    for phase in ('Morning','Midday','Evening'):
        print(phase,[(s['name'],s['meanDelta'],s['editorMs'],s['packagedMs']) for s in report[phase]['stops']])
if __name__=='__main__':compare(sys.argv[1])
