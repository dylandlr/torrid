"""Every moment at which a part of either gun does something that can be seen, heard or spoken over.

The times come from the numbers that build the clips (steam.py, capstan_mech.py, lacquer.py, capstan.py) and from
SteamPistol.h. Sound, voice, effects and the camera all take their cues from the file this writes, by event name, so a
clip can be retimed without touching what hangs on it: python Tools/armoury/events.py

Seconds. In 'fire', 0 is the shot itself: the game hits and flashes at once, and the clip starts lead s in, at the shot.
In 'dry' 0 is the trigger. In 'reload' 0 is the start of the reload clip; the left hand sets off before it, so those are negative.
'at' names the bone that carries the sound or effect. 'to' is the end of a movement or a held sound.
"""
import json, os, sys
from dataclasses import replace
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steam as S, capstan_mech as M
from roster import GUNS

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def lacquer():
    g = replace(GUNS['Starling'], name='BlackLacquer', boiler=40e-6); shot = S.fire(g); kick, path = S.recoil(g, shot['impulse'], seconds=.8); back = min(path, key=lambda q: q[1])[0]; lead = .05
    return dict(name='Black Lacquer', slot=0, key='1', shots=6, interval=.215, lead=lead, bones=dict(muzzle='open end of the barrel', slide='barrel, reeds and ampoule rail, one sliding piece', striker='rear of the drum', clip='ampoule rail', fill_0='first of six brine ampoules, front to back, to fill_5', reed_top='upper reed', reed_low='lower reed', trigger='trigger', spring='recoil spring', frame='lacquered body, drum and grip'),
        fire=[
            ('striker_falls', -.014, 0, 'striker', 'steel pin on the valve seat, dry tick'), ('muzzle_blast', 0, shot['ready'] * .3, 'muzzle', f'dry steam leaves at {shot["exit"] / 1e5:.0f} bar; crack, then a short roar; no powder flame'),
            ('ampoule_spends', 0, shot['ready'] + .06, 'fill_n', 'the n-th ampoule empties as its heat goes into the drum; glass creaks, light drains from it'), ('pulse', 0, shot['ready'] + .06, 'frame', 'the heat runs from the ampoule through the gold seams to the drum'),
            ('reeds_ring', .001, .5, 'reed_top', f'both reeds ring at {S.tine(.066, .00095):.0f} Hz and die away with a time constant of .22 s'), ('slide_back', 0, back, 'slide', f'barrel slides back {kick["travel"] * 1000:.1f} mm on its spring'), ('slide_home', kick['home'], None, 'slide', 'steel on the brass post ring; the loudest mechanical sound of the shot'),
            ('drum_refills', .012, .012 + shot['ready'], 'frame', 'hiss of steam climbing back to pressure'), ('striker_cocks', .15, .25, 'striker', 'pin drawn back, soft double click at the end'), ('trigger_resets', .11, .19, 'trigger', 'small click')],
        dry=[('trigger_pulled', 0, .035, 'trigger', 'take-up'), ('striker_falls', .05, None, 'striker', 'hollow tick, no steam'), ('striker_cocks', .16, .26, 'striker', 'pin drawn back')],
        reload=[
            ('hand_sets_off', -.25, .13, 'hand_L', 'sleeve and leather; the gun rolls to show its left side'), ('latch_opens', .04, .10, 'clip', 'latch lets go and the rail springs out 14 mm'), ('hand_takes_rail', .13, None, 'clip', 'finger and thumb close on the tab'),
            ('rail_draws_clear', .15, .45, 'clip', 'steel rail slides out of the lugs, six glasses chatter'), ('old_rail_away', .40, .90, 'clip', 'carried down and out of sight; dropped in the pouch at .90'), ('new_rail_up', 1.00, 1.35, 'clip', 'full glasses clink, brine sloshes, glow comes up into view'),
            ('rail_slides_in', 1.10, 1.44, 'clip', 'rail back along the lugs'), ('hand_lets_go', 1.46, 1.80, 'hand_L', 'fingers open, sleeve'), ('latch_shuts', 1.47, 1.55, 'clip', 'latch pulls the rail home the last 14 mm: solid double clack at 1.55'),
            ('reeds_wake', 1.55, 1.90, 'reed_top', 'the clack sets both reeds humming'), ('seams_light', 1.55, 1.90, 'frame', 'glow runs from the full rail back along the seams'), ('gun_returns', 1.58, 1.90, 'frame', 'back to the aim; ready to fire at 1.90')])


def capstan():
    shot = S.fire(M.GUN); turn = M.index()['seconds']; go = M.INDEX - M.HIT; stop = go + turn; h = M.HIT
    return dict(name='Capstan', slot=4, key='5', shots=M.SHOTS, interval=M.GAP, lead=h, bones=dict(muzzle='lowest barrel, the one that fires; it does not turn', barrels='five barrels and their gears', feed='feed gear under the hopper', pump='sight bar and upper ram', ram='index ram and pawl, below', wheel='brass counter-wheel under the frame', counter='rear gear', hopper='glass hopper', cap_00='first of twenty capsules, to cap_19', charge='capsule in the feed tube', medium='green tank in the frame, seen through the window', relief='relief valve', lever='winding lever', needle_a='boiler dial', needle_b='tank dial', buffer='buffer spring', trigger='trigger', frame='body and boiler'),
        fire=[
            ('striker_falls', -.004, 0, 'trigger', 'light tick, covered by the shot'), ('muzzle_blast', 0, shot['ready'] * .3, 'muzzle', f'steam leaves at {shot["exit"] / 1e5:.0f} bar; shorter and drier than the pistol'), ('ram_back', 0, .012, 'pump', 'sight bar thrown back 4 mm'), ('ram_home', .03, .11, 'pump', 'and returns'),
            ('medium_surges', 0, .125, 'medium', 'green fluid is pushed down, froths and rises again'), ('barrels_turn', go, stop, 'barrels', 'a fifth of a turn; eleven ring teeth pass the pinion, quickest half way'), ('barrels_lock', stop, None, 'barrels', 'escapement drops in: the hard clank of each shot'), ('wheel_spins', 0, M.SPIN, 'wheel', 'one full turn, slowing to a stop'),
            ('capsule_drops', .06 - h, .14 - h, 'hopper', 'one capsule falls through the neck; the pile settles'), ('capsule_seats', .14 - h, None, 'feed', 'glassy tap in the feed tube'), ('pawl_resets', .096, .126, 'ram', 'small ratchet click'), ('boiler_refills', .008, .008 + shot['ready'], 'frame', 'hiss; both needles dip and climb'), ('trigger_resets', .056, .116, 'trigger', 'small click')],
        dry=[('trigger_pulled', 0, .03, 'trigger', 'take-up'), ('ram_knocks', .034, .05, 'pump', 'dull knock with a breath of steam'), ('ram_home', .07, .13, 'pump', 'returns'), ('trigger_resets', .12, .20, 'trigger', 'small click')],
        reload=[
            ('hand_sets_off', -.25, .04, 'hand_L', 'sleeve; the gun drops and rolls left; the fingers close round the glass from the open hand'), ('hand_takes_hopper', .04, None, 'hopper', 'palm on glass'), ('hopper_unlocks', .05, .16, 'hopper', 'a sixth of a turn, then it springs up 12 mm'),
            ('relief_opens', .08, .34, 'relief', 'valve unscrews; steam bleeds off and both needles fall'), ('lever_out', .12, .42, 'lever', 'lever swings out, stop at .42'), ('hopper_lifts', .34, .96, 'hopper', 'lifted off and carried down; loose capsules rattle if any are left'),
            ('new_hopper_up', 1.02, 1.36, 'hopper', 'twenty capsules rattle, bright green'), ('hopper_sets_down', 1.12, 1.52, 'hopper', 'glass and steel on the neck, contact at 1.52'), ('hopper_locks', 1.70, 1.84, 'hopper', 'twist and catch at 1.84'), ('relief_shuts', 1.72, 2.00, 'relief', 'valve screws shut, hiss stops'),
            ('medium_fills', 1.72, 2.12, 'medium', 'green rises in the window'), ('lever_winds', 1.86, 2.12, 'lever', 'fourteen ratchet clicks, wheel makes a full turn, hard stop at 2.12'), ('hand_lets_go', 1.86, 2.15, 'hand_L', 'fingers open, sleeve'), ('pressure_up', 1.90, 2.20, 'frame', 'needles climb'), ('gun_returns', 1.90, 2.25, 'frame', 'back to the aim; ready to fire at 2.30')])


# Not built yet. Names are fixed, times are what the new clips are being made to and may move.
PLANNED = {
    'Black Lacquer': dict(equip=[('gun_rises', 0, .30, 'frame', 'cloth and leather, up from below right'), ('striker_cocks', .22, .30, 'striker', 'double click'), ('reeds_wake', .30, .75, 'reed_top', 'low hum swells and settles'), ('seams_light', .30, .75, 'frame', 'glow runs from the ampoules to the drum'), ('ready', .30, None, 'frame', 'may fire from here')], holster=[('gun_drops', 0, .20, 'frame', 'cloth')]),
    'Capstan': dict(equip=[('gun_rises', 0, .38, 'frame', 'heavier; capsules rattle in the hopper'), ('barrels_spin_up', .16, .55, 'barrels', 'one full free turn, ratchet slowing'), ('barrels_lock', .55, None, 'barrels', 'clank'), ('ready', .42, None, 'frame', 'may fire from here; a shot cuts the spin short')], holster=[('gun_drops', 0, .24, 'frame', 'cloth and a rattle')])}


def rows(q): return [dict(event=n, t=round(a, 4), **({'to': round(b, 4)} if b else {}), at=c, what=d) for n, a, b, c, d in q]


def main():
    guns = []
    for g in (lacquer(), capstan()):
        for k in ('fire', 'dry', 'reload'): g[k] = rows(g[k])
        g['planned'] = {k: rows(v) for k, v in PLANNED[g['name']].items()}; guns.append(g)
    path = os.path.join(HOME, 'Docs/Armoury/GunEvents.json'); json.dump(dict(version=1, units='seconds, bones of SK_BlackLacquer and SK_Capstan', guns=guns), open(path, 'w'), indent=1, ensure_ascii=False)
    out = ['# Gun events', '', __doc__.split('\n\n', 1)[1].strip(), '', 'Written by `Tools/armoury/events.py`. `GunEvents.json` beside it has the same rows for programs.', '']
    for g in guns:
        out += [f'## {g["name"]}', '', f'Weapon slot {g["slot"]}, key {g["key"]}. {g["shots"]} shots, one every {g["interval"]} s while firing. The Fire clip starts at {g["lead"]} s, the moment of the shot.', '', '| Bone | Part |', '|---|---|'] + [f'| `{k}` | {v} |' for k, v in g['bones'].items()] + ['']
        for k, q in [(k, g[k]) for k in ('fire', 'dry', 'reload')] + [(k + ' (planned, times may move)', v) for k, v in g['planned'].items()]:
            out += [f'### {k[0].upper() + k[1:]}', '', '| Event | From | To | On | What happens |', '|---|---|---|---|---|'] + [f'| `{r["event"]}` | {r["t"]:.3f} | {("%.3f" % r["to"]) if "to" in r else ""} | `{r["at"]}` | {r["what"]} |' for r in q] + ['']
    open(os.path.join(HOME, 'Docs/Armoury/GunEvents.md'), 'w').write('\n'.join(out))


if __name__ == '__main__': main()
