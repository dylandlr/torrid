"""Build an offline visual review with untouched camera captures from the Windows executable."""
from pathlib import Path
import json
from PIL import Image
root=Path(__file__).resolve().parents[1]
base=root/'Previews/City'
def build():
    meta=json.loads((base/'City.json').read_text())
    names=meta['names']
    shots=[]
    notes=[
        "The paired brass cicadas come alive near the pressure dial. Stand under the roost for a few seconds to watch their first flight.",
        "The Sable Court arch stands out in the open. Behind it, the towers rise through a veil of salt dust.",
        "Look up from the apothecary windows to the copper bells between the broken rows of shade cloth.",
        "A fossil spirals into a furnace on the enamel crest. Daylight reaches the shops between the steel ties.",
        "The three towers on the station sign repeat the stepped forms of the exchange buildings.",
        "The high strip of daylight is framed by a stepped sheet-metal roof.",
        "A row of bells hangs above the broad approach to the orchard.",
        "Striped ochre and red canvas leaves bands of sun on the road.",
        "A pale fluted roof covers the narrower lane. The aqueduct emblem here also marks the hospital line.",
        "A sheltered row of counters runs alongside the dark blue canopy.",
        "The exposed trusses let full light through to the paving below.",
        "Blue cloth and steeply pitched awnings shade the garden approach.",
        "Broad bays of blue-green and ivory canvas shelter the hospital frontage.",
        "Brick shop bays and open trusses lead to the copper works.",
        "The narrowest part of the approach sits in the shadow of the upper storeys.",
        "Beyond the last stop, the salt shelf meets the basalt walls of the basin.",
        "The tenant meters share the wall with a single clock. Follow the red runner to the lift.",
        "Pairs of ceramic displays frame the entry to the arcade.",
        "The pressure risers pass above the corridor. Red wheels mark the bleed valves.",
        "Pneumatic tubes carry claim slips between the receipt desk and the numbered boxes.",
        "The ward keeps its lights behind opal glass. Enamel crosses hang over the recovery bays.",
        "Velvet curtains, woven moths and rows of footlights lead to an artificial eclipse.",
        "Cloth samples hang in long strips underneath overlapping green and red shades.",
        "The key board is beside the desk. A roof of frosted panes lights the planters.",
        "The watchmaker faces a line of shops extending to the base of the office towers.",
        "The ironworks side street runs between a public square and a row of narrow gables.",
        "The street opens out onto a crossing. A cart and a row of shop signs mark the left pavement.",
        "Late sunlight reaches one side of this avenue while the opposite pavement stays in shadow."]
    for k,n in enumerate(names):
        desc=notes[k]
        shots.append([n,f'City/Hall{k:02}.png',f'Sirocco/Before/Hall{k:02}.png',desc])
    for tag,name in [('Orr','Orr & Finch'),('Reeds','Nine Reeds'),('Gallery','Witness gallery'),('Assay','Private assay'),('Pipes','Pipe fitters'),('Linen','Linen press'),('Dorm','Night shift'),('Tank','Return tank'),('Workshop','Testing bench'),('Exchange','Claims counter')]:
        shots.append([name,'Reeds/'+tag+'.png','Sirocco/Before/'+tag+'.png','Drag across the picture to compare the previous build with the new one.'])
    assert len(names)==28 and len(meta['counts'])==16
    for row in shots:
        for name in row[1:3]:
            if not name:continue
            with Image.open(root/'Previews'/name) as im:assert im.size==(1600,900)
    body=(root/'Tools/districts.html').read_text(encoding='utf-8-sig').replace('/*DATA*/',json.dumps(shots))
    (root/'Docs/Districts.html').write_text(body,encoding='utf-8')
    print('Checked',len(shots),'views and',sum(int(v[4]) for v in meta['counts']),'infill placements across 16 loads')
if __name__=='__main__':build()
