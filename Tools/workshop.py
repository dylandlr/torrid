"""Assemble the offline review desk. Local media are linked, never uploaded."""
from foundry import *
rows,ids,clips=gather()
master=load(ART/'Generation.json')
assert master['jobs']==make_queue(ids,references())
data=dict(parts=sorted(rows,key=lambda r:r['priority']),clips=clips,jobs=master['jobs'],models=load(ART/'Survey.json')['models'],
          frames=load(ART/'Reference/Cut.json')['frames'],rig=load(ART/'HandsRig.json'),tiles=load(ART/'Drought/Index.json'),
          links=[
            'Build the pressure bridge and its broken graduation as separate pieces. At street height the sky should be visible between them.',
            'Reserve the old red for public transit and cloth. A distant tram should read before its destination board.',
            'Use canvas pitch and shadow to tell a trading floor from a private landing. Preserve the signs as editable type.',
            'Give the cuff a weight-bearing upper fold. Let broken strokes catch along the ridge and leave the deep folds quiet.',
            'Keep the action centre clear. Check sight lines on both narrow and ultrawide screens with the forearms moving.',
            'Limit the tea-green glint to the face of the pressure lens. Other glass should reflect the surrounding stone.',
            'A pearwood split is the shape that returns. A pinhead of salt should be the first sign that something is wrong.',
            'The listening spoon needs air on either side of its joint. The speaker and the machine can share a quiet beat.'
          ],hints=dict(parts='P0 covers the pilot street, first-person view and Eighteen Cups. P1 expands the high-use pieces. P2 and P3 cover interiors, travel and rare sites.',
            clips='Timing is in milliseconds. Accent frames are animation targets. Gameplay continues to own the effect, spending and outcome.',
            jobs='Planned briefs only. A01 and A04 are the first independent studies. A source model must pass inspection before any dependent reconstruction. Each optional job needs a specific unmet need.',
            models='File, part count, sections and triangle count in the local mesh streams. The half-precision test identifies risk, including intentional swatch lookups. It does not measure the active camera or the procedural district.'))
template=ROOT/'Tools'/'workshop.html'
out=ROOT/'Docs'/'Workshop.html'
text=template.read_text(encoding='utf-8-sig')
assert text.count('WORKDATA')==1
out.write_text(text.replace('WORKDATA',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')),encoding='utf-8')
print(out.name,out.stat().st_size)

