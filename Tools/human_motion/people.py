"""The people: which captures are used, and who is kept back for the exam.

Carnegie Mellon University's motion capture database (mocap.cs.cmu.edu, funded by NSF EIA-0196217): may be
copied, changed and used in products that are sold, but not resold as data. Read as GLB skeletons from
huggingface.co/datasets/codepawl/cmu-mocap-glb. The captures stay out of git; `fetch` downloads them again."""
import collections,hashlib,json,os,re,subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import capture,measure
HOME=Path(os.getenv('TORRID_CAPTURES',Path.home()/'.cache/torrid-captures'))
SITE='https://huggingface.co/datasets/codepawl/cmu-mocap-glb/resolve/main/'
PLAIN=re.compile(r'^(walk|walk forward|normalwalk|normal walk|walkstraight|walking|slowwalk|slow walk|walk slow|walk fast|brisk walk|'
    r'walk at a brisk pace|casual ?walk|casualquickwalk|quickwalk|walkforward|normal walk forward|straight walk|neutral male walk, exact footfalls|'
    r'regularwalk8|walk/stride|slow walk, stop|walk around|walking001|confident walk forward|walk forward, turn around, walk back|walk8)$',re.I)
SAME={105:91}                 # one person under two numbers: same bones to the millimetre
# Left out before any walk was made. The database's own notes give the reason for the first five. 141 was
# left out after looking: it sat 2.1 from the others, where the next worst plain walker sat at 1.2.
LEFT_OUT={111:'pregnant',114:'pregnant',120:'acts Mickey Mouse',132:'acts odd walks',133:'acts a baby',141:'far outlier'}
EXAM=12
# The second exam, listed before any of them was read: everyone else in the database who walks forward in some take. They
# walk between other things (beside a partner, along a path, starting and stopping), so only straight steady strides count.
SECOND=re.compile(r'walk',re.I);SECOND_PEOPLE=(9,15,18,19,20,21,22,23,40,41,54,86,127,131)

def index():
    HOME.mkdir(parents=True,exist_ok=True);f=HOME/'metadata.jsonl'
    if not f.exists():subprocess.run(['curl','-sSfL','-o',str(f),SITE+'metadata.jsonl'],check=True)
    return [json.loads(l) for l in f.read_text().splitlines()]
def clips():
    return [r for r in index() if PLAIN.match(r['title'].strip()) and r['subject'] not in LEFT_OUT]
def second():
    return [r for r in index() if r['subject'] in SECOND_PEOPLE and SECOND.search(r['title'])]
def path(r):return HOME/'skeleton'/(r['id'].split('-')[0]+'.glb')
def fetch(rows):
    (HOME/'skeleton').mkdir(parents=True,exist_ok=True)
    want=[r for r in rows if not path(r).exists()]
    if not want:return
    cfg=''.join(f'url="{SITE}{r["files"]["skeleton"].replace(" ","%20")}"\noutput="{path(r)}"\n' for r in want)
    subprocess.run(['curl','-sSfL','-Z','--parallel-max','12','--retry','3','-K','-'],input=cfg,text=True,check=True)
def person(r):return SAME.get(r['subject'],r['subject'])
def _read(r):
    P=capture.glb(path(r));return person(r),r['id'],measure.strides(P)
def load(rows=None):
    rows=rows or clips();fetch(rows)
    with ProcessPoolExecutor() as x:got=list(x.map(_read,rows))
    by=collections.defaultdict(list)
    for p,i,ss in got:by[p]+=[dict(s,clip=i) for s in ss]
    return {p:s for p,s in sorted(by.items()) if len(s)>=2}
def split(by):
    """The exam group is chosen by a hash of the subject number, before any walk was made. Nothing may be tuned on it."""
    order=sorted(by,key=lambda p:hashlib.sha256(f'torrid-exam-{p}'.encode()).hexdigest())
    exam=set(order[:EXAM])
    return {p:s for p,s in by.items() if p not in exam},{p:s for p,s in by.items() if p in exam}
