"""Write Docs/Sound/List.md: every sound in the bank, how many takes, how loud, and whether the game plays it yet."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402
import page  # noqa: E402
import recipe as K  # noqa: E402

B, now = build.bank(), page.wired()
used = [n for n in B if n in now]
out = f'''# Every sound Torrid needs

Written by `Tools/soundbank/listing.py`. {len(B)} new sounds in {sum(len(s['takes']) for s in B.values())} takes. The game code names {len(used)} of them, all behind `-NewSounds`; the other {len(B) - len(used)} are made and wait for a place to play.
Which one is good is for a person to say: nobody had listened to them when they were chosen. The recordings, prompts and settings are listed in `Tools/soundbank/bank.json`.

## What the game already had

| Sounds | Where they come from | With the new bank |
|---|---|---|
| Both guns, 216 files | ElevenLabs, 23 December, free plan | Kept. They have no commercial licence, so they must be made again before a sale. |
| Baker's lines, 61 | ElevenLabs, 23 December, free plan | Kept. The same licence problem. |
| Dryhands' voice and winding, 25 `DH_` files | ElevenLabs, 24 December, paid plan | Kept. The bank adds their step, joint, fall and hit. |
| Rain score | The Measure of Rain | Kept. |
| Player's step on city streets: 1 cue for every floor | Made from code | Replaced by a sole for the floor, a coat, and now and then a buckle or leather. |
| `Lift`: one cue for doors, rides, lifts and buying | Made from code | Replaced by separate door, shop bell, lift, tram and coin sounds in Greater Vey. |
| City air in Greater Vey | None | Seven of the fourteen places, one low layer under them, and sixteen far sounds. |
| Citizens' steps by outfit, bells, trials, wards, works | Made from code, 106 files | Kept. Dryhands get their own step. |

## The new bank

Level is the loudest tenth of a second in dBFS before distance; loops are given by their average.
'''
for p, name, about in page.GROUPS:
    out += f'\n### {name}\n\n{about}\n\n| Sound | What it is | Takes | Level | In the game |\n|---|---|---|---|---|\n'
    for n in (n for n in B if n.startswith(p + '_')):
        out += f"| `{n}` | {B[n]['what']} | {'loop' if n.startswith(K.LOOP) else len(B[n]['takes'])} | {K.get('HEARD', n)} | {'with `-NewSounds`' if n in now else 'not yet'} |\n"
(HERE.parents[1] / 'Docs/Sound/List.md').write_text(out, encoding='utf-8')
print(len(B), len(used))
