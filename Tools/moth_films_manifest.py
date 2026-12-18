"""Write the SHA-256 manifest for the benchmark films, for the spindle-N release and the docs.

python -B Tools/moth_films_manifest.py [Edition] [--release=spindle-N]
The release name defaults to spindle-1. A published release's films never change, so films filmed again go to a new
release name; Tools/moth_release.py then publishes that tag from this manifest and writes Release.json."""
import hashlib,json,sys
from pathlib import Path
import studio
R=studio.R
def main(edition=None,release='spindle-1'):
    folder=studio.S/'Westgate/Bench'/(edition or '')
    rows=[]
    for phase in ('Morning','Midday','Evening'):
        film=folder/f'{phase}.mp4'
        digest=hashlib.sha256(film.read_bytes()).hexdigest()
        rows.append(dict(name=f'OldChimes-{phase}{("-"+edition) if edition else ""}.mp4',source=str(film.relative_to(R)).replace('\\','/'),bytes=film.stat().st_size,sha256=digest))
    out=R/'Docs/Spindle'/('Films'+(edition or '')+'.json')
    studio.write(out,json.dumps(dict(release=release,repository='dylandlr/torrid',films=rows),indent=1)+'\n')
    (folder/'SHA256SUMS.txt').write_text(''.join(f"{r['sha256']}  {r['name']}\n" for r in rows),encoding='utf-8')
    for r in rows:print(r['sha256'],r['bytes'],r['name'])
if __name__=='__main__':
    args=[a for a in sys.argv[1:] if not a.startswith('--release=')]
    main(args[0] if args else None,next((a.split('=',1)[1] for a in sys.argv[1:] if a.startswith('--release=')),'spindle-1'))
