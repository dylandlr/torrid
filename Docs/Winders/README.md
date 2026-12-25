# Winders

Status: dyl chose the name **Dryhand** on 24 December 2026. The rest of the lore here is a proposal. dyl approved the model with varied coats. It runs in Unreal: all 22 load in about 0.1 s, and `Unreal/` holds a film and stills from Greater Vey.

A **winder** is any automaton that runs on a mainspring and has to be wound by a person.
It is a street word and it covers a whole category. The first kind is the one that fills the streets of Greater Vey.

## Older than the good steam

dyl's idea, 24 December 2026: the Dryhands come from before the war, and before the discovery that made steam a hundred times more efficient.

- An engine of that time drank water by the barrel. In a city that counts every cup, nobody would give one to a machine that carries parcels. A spring drinks nothing, so the city's errands went to clockwork: standing in tap queues, carrying ledgers, holding a place on the quay.
- Then came charged brine. Eight years before the sale of the storm, a public engine lifted a tram up the wall on a cupful of water (`Docs/VeyStory/README.md`). After that a new machine was built around brine, and nobody ordered another Dryhand.
- So none of them is young. They are mended, passed on and dressed in their owners' old clothes. Cloth keeps salt out of the works, and people found bare ones hard to stand beside.
- They have no boiler and no brine. That is why a person still has to wind them, and why the Turnkeys still have a trade.
- Later kinds of winder can come from after the discovery.

Torrid's written history does not describe the war yet. Its name, its date and what the Dryhands did in it are open.

## The first model: the Dryhand

A hand that needs no water ration. The name comes from the one thing everyone in Vey counts, it sounds like a job title, and it can be an insult or a compliment.

Names considered and not used: Latchkey (let into houses, carries a key it cannot use), Fusee (the cone that keeps a weakening spring pulling evenly), Standfast (what it does in a queue, and when its spring runs out).

How they are used together: "That winder's a Dryhand, municipal pattern, wound this morning."

Later kinds can take the same shape of name, a plain job word from the city. None is fixed yet.

## The key

- Two rings on a stem, set in a round service plate between the shoulders. One ring is oxblood enamel, so a turn can be counted from across the street.
- A full winding is good for about **8,000 steps**, most of a working day of short errands.
- The great wheel gives up one tooth a step and the key turns once every 60 steps, so the key ticks round as the winder walks. Standing still it moves only for breath and gestures.
- When the spring ends, the winder stops where it is. It does not fall: the knees lock first.

## The Turnkeys

**Turnkeys** are the engineers of the Winding Office. They wind, oil, mend, and look after the mind.

The mind is a punched paper roll read by a comb of tuned reeds, the same craft as the cicadas' reeds and the clerks' street tunes.
It learns by punching: a day's errands leave new holes in the roll. That is useful, and it is also the danger.

So every winding begins with **the asking**:

1. The Turnkey fits the brace over the key but does not turn it.
2. They hum or tap a set of questions. The winder's reeds hum back.
3. The Turnkey listens for a wrong interval, an answer to a question that was not asked, or a silence.
4. A true answer is wound. The day's stray punchings are read, and trimmed or kept.
5. A false answer is not wound. Nothing has to be fought or switched off. It simply runs down.

### Why the rule holds

- A winder cannot reach its own key. The shoulders are built short of it on purpose.
- One winder cannot wind another. The click that holds the spring lets the key turn forward only while it feels a **living pulse** through the brace.
- The spring is short on purpose. No mind goes longer than one winding without being asked.

### What goes wrong without anyone being wicked

- A district that can't pay is asked less often.
- A tired Turnkey winds first and asks second.
- An owner likes what theirs has learned and pays to have the asking skipped.

## The Keeper

The Keeper is older than the Winding Office and winds herself. The Turnkeys know it and do not like to discuss it.
Whatever she is stays open: nothing here says she is a winder, or that she isn't.

## Later: the ones that wind themselves

A hook only. Nothing here is built.

- What gives it away is simple: the key is turning and nobody stands behind it, or it turns the wrong way.
- The click answers only to a living pulse. If one opens with no hand on the brace, something has lent it a pulse. A Sage would see a life thread where there should be none.
- It has not been asked since. Its roll has never been trimmed.
- No name yet. A clockmaker's word for a device that rewinds itself is *remontoire*; the street would more likely say **selfwound**.

## Running down and being wound

- About forty seconds into a visit, and every ninety after that, a Dryhand in view that stands at its errand runs down. It says so, the ticking slows, the head drops a tooth at a time, the shutters close and the lamps go out. Then it waits.
- Stand beside it and press G (X on a pad). Five strokes turn the key once. The lamps catch, it lifts its head, tries its jaw, thanks you in its way and goes on with its errand.
- The player does the Turnkey's work for now, without the asking. There are no Turnkey characters yet, and the player's own hands are not shown on the key.
- Close by, one may greet you. It stands until it has finished the sentence.
- `Source/Torrid/WinderSpring.h` holds the motion, `Winders.inl` decides when, `PoseCitizens` draws it. The sounds are in `Voice.md`.
- `-WinderLife` with `-usefixedtimestep -fps=24` films all of it and logs each sound with its frame.

## The model

- Drawn, painted and measured in four stages, each approved by dyl: `Concepts/stage1` to `stage4`. Two FAL meshes, body and head, are in `Source`.
- `Tools/dryhand.py cut` splits the meshes at the joints the people use and saws the jaw out of the face. `bake` makes three 4096 picture sheets, head, coat and limbs, `join` puts the parts together, and `pack` writes `Winders.tide`. The body has 70,129 triangles.
- Detail on the body: 58 pixels a centimetre on the face, 25 on the coat, 19 to 34 on the limbs. A 4 cm tile of twill and one of fine grain carry on below that.
- Size: dyl asked for smaller figures with human proportions (25 Dec). The packet is unchanged at 1.76 m and 6.2 heads tall; the game draws the head at 80%, the shoes at 92% and the whole body at 95%, which gives 1.63 m and 7.5 heads. The three numbers are `Body`, `Skull` and `Shoe` in `WinderGait.h`; the viewer reads them there.
- The packet holds one Dryhand (parts `Dry...`) and the 22 things the residents carry (`Win<i>Job`). `Dress()` in `Court.cpp` makes 22 walkers from it, in six coat colours.
- The walk in `PoseCitizens` is unchanged. New are `Key`, which turns a tooth a step and half a tooth a second when standing, `Skirt`, the coat below the waist, which swings with the thighs, `Jaw` and `Lid`. The fingers are one piece with the hand.
- `Tools/ImportDryhand.ps1` puts the packet and the materials `M_DryhandHead`, `M_DryhandCoat` and `M_DryhandLimbs` into the game. Without them, or with `-HumanStreets`, the streets stay human. `T_Dryhand_B`, `_N` and `_ORM` in `Source` belong to the first version.
- `Tools/dryhand_view.py` renders the packet in that walk without Unreal. `Tools/test_winders.py` checks it.
- `Tools/winder_parts.py` and `citizens.py --winders` made the first version, before the concept art. The game no longer loads it; `winder_view.py` still lends its copy of the walk to the viewer.
- The named people of the story, such as Osric and Tess, stay human. Only the nameless walkers of Greater Vey become winders.
