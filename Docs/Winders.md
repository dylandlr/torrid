# Winders

Status: proposal. The proper name is dyl's choice. The body, the key and the walk are built; see "The model" below.

A **winder** is any automaton that runs on a mainspring and has to be wound by a person.
It is a street word and it covers a whole category. The first kind is the one that fills the streets of Greater Vey.

## Why Vey has them

Vey counts water. A porter who drinks on the job costs a ration; a spring does not drink.
So the city's errands went to clockwork: standing in tap queues, carrying ledgers, sweeping, holding a place on the quay.
They wear their employer's old clothes because cloth keeps salt out of the works, and because people found bare ones hard to stand beside.

## The first model: name choices

| Name | Why it fits | Against it |
|---|---|---|
| **Dryhand** (recommended) | A hand that needs no water ration. It comes from the one thing everyone in Vey counts, it sounds like a job title, and it can be an insult or a compliment. | Close to "dry quay" and "dry goods"; that is also why it sounds local. |
| **Latchkey** | It is let into houses on its owner's errands, and it carries a key it cannot use. | "Latchkey kid" is a modern phrase. |
| **Fusee** | The cone in a clock that keeps a weakening spring pulling evenly. A maker's name, cold and exact. | Needs explaining, and "fusee" is also a flare. |
| **Standfast** | What it does in a queue, and what it does when the spring runs out. | More motto than name. |

How they are used together: "That winder's a Dryhand, municipal pattern, wound this morning."

Later kinds can take the same shape of name, a plain job word from the city. None is fixed yet.

## The key

- Two rings on a stem, set in a round service plate between the shoulders. One ring is oxblood enamel, so a turn can be counted from across the street.
- A full winding is good for about **8,000 steps**, most of a working day of short errands.
- The great wheel gives up one tooth a step and the key turns once every 60 steps, so the key ticks round as the winder walks. Standing still it moves only for breath and gestures.
- The small dial under the plate shows what is left. The last third is marked red.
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

## The model

- `Tools/winder_parts.py` holds the body: enamel face plate, lens eyes, louvred mouthpiece, brass hands, shells on forearm and shin, service plate and key.
- `Tools/citizens.py --winders` builds all 22 residents as winders, in their own clothes, and writes `Content/Models/Winders.tide`. Without the switch it still writes the same people as before.
- Joints, part names and lengths match the people, so the walk in `PoseCitizens` is unchanged. `Key` is one extra part.
- `Tools/winder_view.py` renders a packet in that walk without Unreal. It previews shape and colour, not the game's picture.
- The named people of the story, such as Osric and Tess, stay human. Only the nameless walkers of Greater Vey become winders.
