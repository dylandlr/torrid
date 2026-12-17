# Chapter 2: UI Redesign, Recast Voices, and Combat

## Core Idea
The owner's first critique set three lasting tastes: the interface must not look AI-generated, voices must not sound like obvious AI, and generated footage that looks wrong gets cut. The same phase added the game's only combat system.

## Owner Feedback That Drove This Phase
- "Improve the UI so it doesnt look like ai generated. Watch the trailer and fix anything you see thats wrong."
- "Some of the models we created dont look right when mapped onto a geometric body."
- "We need better voice overs. These sound like obvious AI voices and it doesnt fit the characters."
- "Whats up with the rain in the trailer? Looks weird. UI still needs substantial work too."
- Then: "work on voices, sound effects, character mouth movements, all needed animations, power system, guns, melee weapons, and consumables all with their own assets … include action gameplay scene in the trailer."

## Decisions the Owner Made
| Question | Answer |
|---|---|
| Replacement voices, budget spent | "Find another free option that sounds better" |
| Which rain looked wrong | The suspended drops in the opening cinematic |
| UI direction | **Dark, restrained menus with strong typography and no decorative panels** |

## What Changed
**Voices.** All 42 Kokoro lines were replaced with Supertonic 3, a free local speech model, after auditioning ten voices. Directions: Iona lower and authoritative; Mara direct, practical, slightly weary; Sef conversational, quicker, British; the Keeper softer, deliberate, slight mechanical resonance. Metallic processing was reduced. Still synthetic; emotion remained weak. (Fish Audio later replaced this route for new lines — ch07.)

**UI.** Characters stay physically present in conversation with the camera framing the speaker and dialogue beside them; portraits, bordered containers and coloured selection bars were removed. Character creation dropped its three competing cards for one large illustration and typography. The exploration HUD recedes after the opening; hold Q to bring back navigation.

**Texture mapping.** Generated atlases had lost detail from the references. A second UV layer was fitted in Blender, registering faces, seams, jewellery and embroidery individually and blending back into the original texture at the sides. This is the first appearance of the "detail lost between reference and game" problem.

**Rain.** The opening cinematic produced huge spherical droplets forming a wall across the canal. That section was removed from trailer and game, replaced with clean canal footage and a new in-engine camera pass; live rain particles were made smaller.

## The Ninth Bell (combat)
The great clock is attacked by mechanical moths: three waves, then a larger guardian. Enemy tells, lunges, hit reactions, health, regenerating charge, defeat and retry. Reached from the main menu or by pressing V in the Exchange for a story reward (bell seal, primed basin pump, faster charge recovery).

| Equipment | Type | Role |
|---|---|---|
| Starling | Arcane pistol | Rapid precise shots |
| Sunbell | Arcane scattergun | Spreading burst |
| Crescent | Curved blade | Sweeping melee |
| Vesper | Ceremonial hammer | Heavy close impact |

| Power | Effect | Charge |
|---|---|---|
| Still | Slows the swarm for three seconds | 40 |
| Toll | Damaging pulse through every enemy | 55 |
| Slip | Supernatural dodge | 16 |

Consumables: Tonic restores 48 vitality, Dew restores 65 charge. Backgrounds differ: Medic gets an extra tonic, Clerk extra dew, Rigger +20 vitality.

Also added: jaw movement from audio, blinking, breathing, head inclination; 95 audio files; trailer with an action sequence starting at 0:32.

## Limits the Agent Stated
- Equipment floats in first person; no rigged arms yet (addressed in ch04, ch07, ch10).
- No roaming humanoid enemies; combat lives in one arena.
- Lip sync is approximate; voices are synthetic.
- The trailer's action uses scripted player movement through the real combat simulation.

## End-to-End Test Pass
The owner asked for a full e2e test of every feature. Bugs fixed during it: wrong menu selection, unreliable save protection, combat objects visible outside the arena, navigation pointing through walls, incomplete courtyard paving, automated tests picking up unrelated desktop input. Test saves are kept separate from the owner's story save.

## Anti-patterns
- **Decorative panels, portrait cards, coloured selection bars**: read as AI-generated UI; rejected.
- **Generated footage with physically odd elements**: cut it rather than keep it.
- **Similar-sounding processed voices**: reduce processing, cast distinct registers.

## Key Takeaways
1. UI standard: dark, restrained, typographic, no decorative panels, world stays visible.
2. Combat, powers and consumables exist but are confined to The Ninth Bell and three later upper-floor challenges.
3. Preserve the owner's save on every rebuild and verify its checksum.

## Connects To
- **ch01**: the build being critiqued.
- **ch07 / ch08**: Fish Audio becomes the only voice provider.
- **ch10**: first-person hands replace floating equipment.
