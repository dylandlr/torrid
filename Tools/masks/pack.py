"""Collect the exported masks and their pictures for Unreal: python pack.py <folder with the FBX files> <folder with the pictures and materials.json> <out folder>"""
import hashlib, json, shutil, sys
from pathlib import Path
fbx, art, out = map(Path, sys.argv[1:4]); out.mkdir(parents=True, exist_ok=True)
made = json.loads((art/'materials.json').read_text()); looks = {}
for source, sheet in (('Blacktide-v2.glb', 'T_Blacktide'), ('Mara-Escapement.glb', 'T_Escapement')):
    for name, m in made[source].items():
        if name == 'Material_0': continue
        looks[name] = dict(tint=m.get('baseColorFactor', [1, 1, 1, 1])[:3], metal=m.get('metallicFactor', 1), rough=m.get('roughnessFactor', 1), glow=m.get('emissive') or [0, 0, 0],
            sheet=sheet if 'baseColorTexture' in m else None, bump=(m.get('normal') or {}).get('scale', 1))
# The parts that were added so that the masks can be worn.
for name, tint, metal, rough in (('Strap leather', (.026, .015, .010), 0, .6), ('Pad', (.05, .035, .028), 0, .75), ('Strap thread', (.35, .27, .16), 0, .8), ('Strap brass', (.62, .42, .17), 1, .33)):
    looks[name] = dict(tint=tint, metal=metal, rough=rough, glow=[0, 0, 0], sheet=None, bump=1)
meshes = {k: json.loads((fbx/f'{k}.json').read_text()) for k in ('SK_Blacktide_Oakum', 'SK_Blacktide_Nerys', 'SK_Escapement_Nerys')}
files = [f'{k}.fbx' for k in meshes]+[f'A_{k[3:]}_{c}.fbx' for k in meshes for c in ('Retract', 'Deploy', 'Cycle')]
for f in files: shutil.copy(fbx/f, out/f)
pictures = [f'T_{n}_{x}.png' for n in ('Blacktide', 'Escapement') for x in ('B', 'N', 'ORM')]
for f in pictures: shutil.copy(art/f, out/f)
# Nerys herself: dyl's file still calls her Mara. The full model is for Nanite, the light one has its own normal map.
bodies = dict(SK_Nerys=dict(sheet=['T_Nerys_B', 'T_Nerys_N', 'T_Nerys_ORM'], nanite=True, tall=170), SK_NerysGameplay=dict(sheet=['T_Nerys_B', 'T_NerysGameplay_N', 'T_Nerys_ORM'], nanite=False, tall=170))
for f in [b+'.fbx' for b in bodies]+[t+'.png' for t in sorted({t for b in bodies.values() for t in b['sheet']})]:
    shutil.copy(art/f.replace('Nerys', 'Mara'), out/f); (files if f.endswith('.fbx') else pictures).append(f)
used = {s for m in meshes.values() for s in m['slots']}; assert used <= set(looks), used-set(looks)
facts = dict(meshes=meshes, bodies=bodies, looks={k: v for k, v in looks.items() if k in used}, sha256={f: hashlib.sha256((out/f).read_bytes()).hexdigest() for f in files+pictures})
(out/'facts.json').write_text(json.dumps(facts, indent=1)); print(len(files), 'models and clips,', len(pictures), 'pictures,', sum((out/f).stat().st_size for f in files+pictures)//2**20, 'MB')
