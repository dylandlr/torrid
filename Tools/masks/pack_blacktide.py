"""Collect the two new Blacktides and their two sheets for Unreal: python pack_blacktide.py <folder with the FBX files> <folder with the pictures>. Writes facts.json beside the FBX files."""
import hashlib, json, shutil, sys
from pathlib import Path
out, art = map(Path, sys.argv[1:3]); meshes = {k: json.loads((out/f'{k}.json').read_text()) for k in ('SK_Blacktide_Oakum', 'SK_Blacktide_Nerys')}
pictures = [f'T_{n}_{x}.png' for n in ('Blacktide', 'BlacktideStrap') for x in ('B', 'N', 'ORM')]
for f in pictures: shutil.copy(art/f, out/f)
look = lambda sheet: dict(tint=[1, 1, 1], metal=1, rough=1, glow=[0, 0, 0], sheet=sheet, bump=1)
looks = {'Blacktide | Weathered steel, leather and amber': look('T_Blacktide'), 'Blacktide | Strap, brass and amber': look('T_BlacktideStrap')}
used = {s for m in meshes.values() for s in m['slots']}; assert used == set(looks), used ^ set(looks)
files = [f'{k}.fbx' for k in meshes]+[f'A_{k[3:]}_{c}.fbx' for k in meshes for c in ('Retract', 'Deploy', 'Cycle')]+pictures
(out/'facts.json').write_text(json.dumps(dict(meshes=meshes, bodies={}, looks=looks, sha256={f: hashlib.sha256((out/f).read_bytes()).hexdigest() for f in files}), indent=1)); print(len(files), 'files,', sum((out/f).stat().st_size for f in files)//2**20, 'MB')
