"""Torrid's arsenal and field technology: what each item is, and its numbers.

`python Tools/armoury/roster.py` recomputes every number and writes
Docs/Armoury/Roster.md and Docs/Armoury/Armoury.json. Edit this file, never
those two.
"""
import json, os, sys
from dataclasses import asdict, replace
sys.path.insert(0, os.path.dirname(__file__))
import steam as S
from steam import Gun

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, '..', '..', 'Docs', 'Armoury'))

GUNS = {
    'Starling': Gun('Starling', bore=.010, barrel=.180, shot=.0042),
    'Sunbell': Gun('Sunbell', .016, .260, .012, barrels=3, boiler=260e-6, chamber=5e-6, port=.011,
                   ampoule=6000, refill=9e3, slide=1.3, frame=2.4, spring=10500, damper=95, stroke=.036, hold=6000),
    'Sexton': Gun('Sexton', .012, .620, .0085, pressure=70e5, boiler=1800e-6, chamber=4e-6, port=.009, dwell=.005,
                  ampoule=9000, refill=22e3, slide=3.2, frame=38, spring=24000, damper=300, stroke=.030, hold=60000),
    'Longshore': Gun('Longshore', .018, .780, .095, pressure=70e5, boiler=900e-6, chamber=12e-6, port=.014, dwell=.012,
                     friction=30, ampoule=14000, refill=9e3, slide=2.6, frame=4.6, spring=15000, damper=170, stroke=.048, hold=6000),
}

# key, name, kind, wave, what it is and does, Torrid rule and its limit, moving parts
NEW = [
 ('Starling', 'Steam pistol', 1,
  'The Ninth Bell sidearm rebuilt as a real machine. An egg-shaped boiler sits behind a 180 mm barrel. Five brine ampoules fan out from the left side like a folded wing.',
  'Two steel tines above the barrel ring at each shot and draw the ampoule’s heat into the boiler. A gloved hand on the tines silences them, and the gun is down to what is left in the egg.',
  'sliding barrel, twin tines, stepping wing, striker, valve, trigger, pressure needle, relief valve'),
 ('Sunbell', 'Scattergun', 1,
  'Three short barrels open into a petalled bell. One valve feeds all three.',
  'Its three reeds are tuned to a chord. If one petal is bent the chord sours, and the link carries a third less heat.',
  'break-open barrels, three petals, valve gang, recoil slide, ampoule drum'),
 ('Crescent', 'Folding blade', 1,
  'A curved blade that lies along the forearm and swings out on a steam-driven crank.',
  'A hairline slot along the spine leaks tuned vapour, which cuts life threads the steel cannot reach. Each opening spends a quarter ampoule.',
  'blade hinge, crank, ram, locking pawl, vapour shutter'),
 ('Vesper', 'Steam hammer', 1,
  'A two-handed bell mallet. A ram inside the head throws the striking face forward at the moment of impact.',
  'The head is a bell. A blow sounds the pitch of whatever it hits, so a hollow wall answers before it breaks.',
  'ram, striking face, inlet valve, twist grip, exhaust flaps'),
 ('Heddle', 'Quill-thrower', 2,
  'A silent bow shaped like the harness of a loom. A low-pressure ram draws two leaf limbs, and the limbs do the throwing.',
  'The string is spun with shad gut. It hums toward a living pulse, which steadies the aim and gives the archer away to anyone who can hear threads.',
  'two limbs, draw ram, cocking slide, string, quill gate'),
 ('Quills', 'Heddle ammunition', 2,
  'Four quills share one shaft: Hush, Brine, Salt and Line.',
  'Hush carries a felted reed that damps a machine’s link for a few seconds. Brine carries heat, Salt drinks water, Line pays out a climbing cord.',
  'spring fins, glass nose, reed clapper, line spool'),
 ('Longshore', 'Harpoon gun', 2,
  'A dockworker’s line gun. It throws a barbed iron and 25 metres of cord, then reels in with the exhaust.',
  'The iron is a tuning rod. While the cord is tight the bearer feels the target’s heartbeat, and so can the target.',
  'recoil slide, reel, brake, toggling barbs, loading gate'),
 ('Kettle', 'Steam grenade', 2,
  'A sealed copper gourd. Pull the reed and it sings up to pressure, then opens along six scored seams.',
  'The note climbs as it heats. A damped reed never reaches pressure, so a quick hand can save the kettle and keep it.',
  'reed pull, safety spoon, six seam petals'),
 ('Barnacle', 'Ringing mine', 2,
  'A limpet with a brass clapper. It clings to a wall and vents sideways when a footstep matches its pitch.',
  'It hears one rhythm only. Walk out of step and it stays asleep.',
  'gripping feet, clapper, six shutters, arming dial'),
 ('Fogbell', 'Vapour screen', 2,
  'A small bell that fills a street with cold fog.',
  'The fog hides people from eyes. In thread sight it is clear glass.',
  'bell, rocker, wick, vent collar'),
 ('Almoner', 'Dosing needle', 2,
  'A nurse’s spring syringe with a glass well. It gives tonic, or draws a sample of brine.',
  'Drawn brine keeps the rhythm of its spring, so a sample can prove which bed a boiler is robbing.',
  'needle, plunger, trigger, glass well, shutter'),
 ('Stoker', 'Steam gauntlet', 2,
  'A porter’s lifting glove with a ram over the knuckles.',
  'The palm reed can take hold of a tuned pipe and shut it. The glove then carries the pressure, for a moment.',
  'four fingers, thumb, knuckle ram, wrist cuff, exhaust louvres'),
 ('Sexton', 'Street gun', 3,
  'A single-barrel repeating gun hung in a bell yoke, so that it nods and swings like a bell.',
  'A blind shad in the base turns toward a crowd’s pulse, not a face. A person who can slow their breath may walk past.',
  'yoke, trunnion, slewing ring, recoiling barrel, feed wheel, governor'),
 ('Cantor', 'Pulse mast', 3,
  'A slender mast of stacked reeds. It hammers the air with one low note.',
  'It throws every small reed nearby out of time. Steam arms go cold inside its ring, the owner’s included.',
  'reed stack, pump bellows, collar, three folding feet'),
 ('Weir', 'Steam gate', 3,
  'Two posts and a floor slot make a wall of dry steam across a street. It drinks over a thousand litres an hour, so it opens only when its ear hears a step.',
  'Residents carry a tag cut to the gate’s note, and the sheet parts for them. Copy the note and it parts for you.',
  'slot shutters, post louvres, tag ear, drain'),
 ('Beadle', 'Clockwork constable', 3,
  'A tall two-legged machine with a lantern for a head and long arms that fold behind its back.',
  'Its keeper hums it orders from up to a street away. If the hum stops it finishes the last order and waits.',
  'legs, folding arms, hands, lantern shutter, flywheel, governor'),
 ('Ebbglass', 'Tide lens', 3,
  'A hand lens with four folding leaves.',
  'It shows the sea that used to stand in the room. Things lost under that water can be seen but not touched.',
  'four leaves, focus ring, tide escapement'),
 ('Shadlamp', 'Life lantern', 3,
  'A glass travelling tank for one living shad, carried on a hook.',
  'The threads around it glow in time with the nearest pulse. In a crowd it cannot pick one person out.',
  'hook, gimbal ring, shutter, air bellows'),
 ('Turnkey', 'Tuning key', 3,
  'A key with an adjustable reed for its bit.',
  'It retunes a machine’s reed to a new owner. The work takes as long as the machine’s own note takes to decay.',
  'three bit leaves, thumb slide, ratchet, reed'),
 ('Font', 'Revival bath', 4,
  'A public copper bath with a bellows hood, licensed to the hospital.',
  'It holds a failing pulse in time with a shad’s until a medic arrives. One bath, one shad, one patient.',
  'hood, bellows, wave paddle, drain valve'),
 ('Apothek', 'Ampoule exchange', 4,
  'A street cabinet that takes spent glass and water tokens and gives back charged ampoules.',
  'The charge comes from the ward’s own brine bed. A gauge on the front shows how much the street has left.',
  'carousel, coin scale, drawer, shutter, gauge'),
 ('Lathe', 'Tuner’s bench', 4,
  'A treadle bench for filing reeds, fitting petals and changing a weapon’s note.',
  'Each upgrade is audible. An enemy tuner can recognise the player’s gun by ear.',
  'treadle, flywheel, clamp, file carriage, lamp arm'),
]

# Technology in the archive that Torrid already has. Improve these, do not remake them.
HAVE = [
 ('Power armour and its stand', 'Warden 06', 'HD rebuild under way in its own thread'),
 ('Flying security drone', 'storm cicadas', 'built and flying (StormRun.inl)'),
 ('Service and farm robots', 'Dew, Sweep, Porter, Mole', 'built, with working steam'),
 ('Wind turbine', 'Dew Fan', 'built'),
 ('Wrist computer', 'pace gauge on the Tessera cuff', 'built'),
 ('Listening device', 'pear pip and the Listener', 'built'),
 ('Cars and carriages', 'copper coach, trams, Dispatch motorcycle', 'coach and trams built, Dispatch supplied as a source kit'),
 ('Paddle steamer', 'the *Little Mercy*', 'in the story'),
 ('Pipes, stove, barrels, hose reel, till', 'district kits', 'built as city props'),
]


def numbers(key):
    """Physics for one item, as (label, value, unit)."""
    if key in GUNS:
        g = GUNS[key]; o = S.fire(g); r, _ = S.recoil(g, o['impulse'])
        gap = {'Starling': .215, 'Sunbell': .64, 'Sexton': .30, 'Longshore': 1.9}[key]
        hot = S.string(g, 10, gap)[-1]['speed']; cold = S.string(S.plain(g), 10, gap)[-1]['speed']
        per = max(1, int(g.ampoule // (o['refill'] + o['link'])))
        rows = [('muzzle speed', o['speed'], 'm/s'), ('energy, each barrel', o['per_barrel'], 'J'),
                ('steam used', o['water'] * 1000, 'g water'), ('recoil travel', r['travel'] * 1000, 'mm'),
                ('ready again', o['ready'], 's'), ('shots per ampoule', per, ''),
                ('tenth fast shot, reed ringing', hot, 'm/s'), ('tenth fast shot, reed damped', cold, 'm/s')]
        if key == 'Longshore':
            rows = rows[:-2]
        return rows
    if key == 'Crescent':
        # Ram turns the hinge through 165 degrees on a crank. Blade as a rod about its end.
        w = S.piston(.012, .034, 22e5, 1); I = .46 * .46 ** 2 / 3
        om = (2 * w['work'] / I) ** .5
        return [('ram work', w['work'], 'J'), ('tip speed on opening', om * .46, 'm/s'),
                ('opening time', 2.88 / (om * .5), 's'), ('steam used', w['water'] * 1000, 'g water')]
    if key == 'Vesper':
        w = S.piston(.038, .045, 45e5, 3.4, assist=9.0); arm = .5 * 3.4 * 81
        return [('blow by arm alone', arm, 'J'), ('blow with steam', w['energy'], 'J'),
                ('face speed', w['speed'], 'm/s'), ('steam used', w['water'] * 1000, 'g water')]
    if key == 'Stoker':
        w = S.piston(.030, .050, 30e5, 1.1, assist=6.0)
        return [('ram force', w['force'] / 1000, 'kN'), ('blow with steam', w['energy'], 'J'), ('steam used', w['water'] * 1000, 'g water')]
    if key == 'Heddle':
        w = S.piston(.028, .150, 13e5, 1, cut=.30); b = S.bow(w['work'], .060, .028)
        return [('draw work', w['work'], 'J'), ('quill speed', b['speed'], 'm/s'), ('quill energy', b['energy'], 'J'), ('steam used', w['water'] * 1000, 'g water')]
    if key == 'Weir':
        c = S.curtain(4.0, .0004, 2.2e5)
        return [('steam per second', c['flow'] * 1000, 'g water'), ('boiler needed', c['power'] / 1000, 'kW'), ('water per hour', c['flow'] * 3600, 'litres')]
    if key == 'Barnacle':
        return [('listening reed', S.tine(.060, .0004), 'Hz')]
    if key == 'Cantor':
        return [('lowest reed', S.tine(.42, .0060), 'Hz')]
    if key == 'Turnkey':
        return [('reed, slide out to in', S.tine(.052, .0012), 'Hz'), ('', S.tine(.034, .0012), 'Hz')]
    return []


def num(v):
    return f'{v:.0f}' if v >= 20 else f'{v:.1f}' if v >= 2 else f'{v:.2f}'


def main():
    os.makedirs(DOCS, exist_ok=True)
    data = {'version': 1, 'items': []}
    md = ['# Torrid armoury', '',
          'Written by `python Tools/armoury/roster.py`. Edit that file, not this one.', '',
          'Every weapon runs on the city’s own science. Steam does the work. A tuned reed draws heat out of charged brine to make the next charge, '
          'and the brine is finite. Water is money in Vey, so each shot has a price.', '',
          '**What the reed is worth.** On a single pistol shot, almost nothing: the shot is gone in about two milliseconds. '
          'It pays between shots, by refilling the boiler. Damp the reed and the gun still fires, weaker each time.', '']
    for wave, head in ((1, 'Rebuild the four weapons the game already has'), (2, 'Hand weapons and tools'),
                       (3, 'Street machines and instruments'), (4, 'Public machines')):
        md += [f'## Wave {wave}: {head}', '']
        for key, what, w, text, rule, parts in NEW:
            if w != wave: continue
            n = numbers(key)
            md += [f'### {key} · {what.lower()}', '', text + ' ' + rule, '', f'*Moves:* {parts}.', '']
            if n:
                line = []
                for l, v, u in n:
                    t = f'{num(v)} {u}'.strip()
                    if l: line.append(f'{l} {t}')
                    else: line[-1] += f' to {t}'
                md += ['*Computed:* ' + '; '.join(line) + '.', '']
            data['items'].append({'key': key, 'kind': what, 'wave': w, 'about': text, 'rule': rule,
                                  'parts': [p.strip() for p in parts.split(',')],
                                  'computed': [{'label': l, 'value': float(f'{v:.5g}'), 'unit': u} for l, v, u in n],
                                  **({'gun': asdict(GUNS[key])} if key in GUNS else {})})
    md += ['## Already in Torrid', '', '| Technology | Torrid’s version | State |', '| --- | --- | --- |']
    md += [f'| {a} | {b} | {c} |' for a, b, c in HAVE]
    for name, body in (('Roster.md', '\n'.join(md) + '\n'), ('Armoury.json', json.dumps(data, indent=1, ensure_ascii=False) + '\n')):
        with open(os.path.join(DOCS, name), 'w', encoding='utf-8', newline='\n') as f: f.write(body)
    return data


if __name__ == '__main__':
    for i in main()['items']:
        print(i['key'], '; '.join(f"{c['label']} {num(c['value'])} {c['unit']}" for c in i['computed']))
