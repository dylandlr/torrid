import bpy,json,re
col=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name][0]
pat=re.compile(r'speak|speech|grille|voice|diaphragm|gauge|dial|manometer|needle|optic|lens|ocular|goggle|rim|bezel|brow|seal|stitch|welt|cheek|malar|jaw',re.I)
rows=[(o.name,o.type,o.parent.name if o.parent else '',[m.material.name for m in o.material_slots if m.material][:2]) for o in col.all_objects if pat.search(o.name)]
print('NAMES',json.dumps(rows))
