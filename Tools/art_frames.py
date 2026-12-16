"""Extract the art department's exact frames from the local final edit. Never uploads."""
from movies import ROOT, executable
from pathlib import Path
from hashlib import sha256
import json,subprocess
from PIL import Image
FRAMES=[
    (1,'escapement','Roofline','Read the pierced gold dial against the pale basin. Keep a clear gap between silhouette and distant campaniles.'),
    (5,'tram','Transit','Heavy red cabins, black window rhythm and cool domes. Give public works one colour that carries half a street.'),
    (13,'cloth','Market','Canvas stripes, guild banners, light through cloth, a doubled shadow at each threshold. Reserve the red for an invitation.'),
    (19,'mantle','Costume','Weight of cloth, crisp ochre folds, short warm strokes against cool shadows. Carry that weight down into the cuffs.'),
    (33,'reach','First person','Current prop floats in frame. Use this only to measure the view. Replace the pose with an actual wrist, grip and forearm under load.'),
    (47,'glass','Optics','Deep green glass with hairline gold ribs. A few points of light show a process in motion, never a wash over the entire machine.'),
    (49,'porcelain','Keeper','Cool porcelain framed in dark enamel, lost edges on cloth, sharp catchlights. Keep this value contrast rare.'),
    (61,'bird','Articulation','Tapered shins and daylight around moving links. Spend geometry on the edges that move. Keep the gap visible in shadow.')
]
def main():
    dest=ROOT/'Art'/'Reference'
    dest.mkdir(exist_ok=True)
    source=ROOT/'Previews'/'ThePriceOfRain.mp4'
    info=dict(source=source.name, sha256=sha256(source.read_bytes()).hexdigest(), fps=24, frames=[])
    for second,code,short,note in FRAMES:
        path=dest/(code+'.jpg')
        subprocess.run([str(executable()),'-nostdin','-threads','2','-loglevel','error','-ss',str(second),'-i',str(source),'-an','-frames:v','1','-q:v','2','-y',str(path)], check=True)
        with Image.open(path) as im:
            im.load()
            assert im.size==(1920,1080)
        info["frames"].append(dict(second=second,frame=second*24,code=code,title=short,role='composition only' if code=='reach' else 'style',note=note,sha256=sha256(path.read_bytes()).hexdigest()))
    (dest/'Cut.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(len(FRAMES),'frames. 1920x1080. Source',info['sha256'])
if __name__=='__main__': main()
