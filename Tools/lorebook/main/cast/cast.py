# the main cast: class first, then a shape, a face, a colour, one object. Writes cast1.json (heads) and cast2.json (full figures, with the heads as reference)
import json,sys
R='https://raw.githubusercontent.com/dylandlr/torrid/41c8f4f704a2c9a186c433d8fb4eda135197284f/'
REF=[R+f's8_{x}.webp' for x in('room','street','crowd')]
HAND=json.load(open('/home/user/torrid/Tools/lorebook/plain.json'))['items'][0]['prompt'].split(' The picture: ')[0]
A="Faces and hands near us are as rough as the walls: a few broad pulls, never a finished portrait."
assert A in HAND
HAND=HAND.replace(A,"The face is where the blade works closest: still broad pulls, but every plane of the skull is placed exactly, so this one person could be picked out of a crowd.")
P={
'rinn':dict(col='bottle green',shape='a wide soft bell, everything sloping down from the neck',
 face="a woman of 64 with a wide, soft, round face like a risen loaf, full cheeks with deep dimples, a small double chin, small warm eyes almost shut by a real smile, big soft earlobes, thick white hair plaited and wound round the head like a crown. She looks like everyone's favourite aunt",
 wear='a plain bottle green wool dress buttoned to the chin with a high stiff collar, and a grey hand-knitted shawl',
 fig='She stands squarely with her feet together, holding a half-knitted grey sock on needles; the wool runs down to a ball by her good shoes. On her belt hangs a heavy ring of small iron valve keys, half hidden by the shawl'),
'iona':dict(col='plum purple',shape='a tall thin upright post with a small head',
 face='a woman of 70 with a long, very narrow face, high bald-looking forehead, long straight thin nose, eyelids so heavy that they half cover the eyes, a mouth pressed to one exact line, pale parchment skin, thin grey hair scraped into a tiny hard knot on top of the head, and small steel spectacles pushed up on the forehead',
 wear='a narrow plum purple auctioneer\'s coat with a stiff white collar',
 fig='She stands dead straight, thin arms close to her body, a small ivory hammer in one hand held like a pen. The other hand, bare, hangs open and shows an old half-ring of tooth marks in the web of the thumb. Flat worn walking shoes under the formal coat'),
'hessa':dict(col='signal vermilion',shape='a hard square block on strong legs',
 face='a woman of 48 with a square, bony face, a broad jaw, a nose broken once and set crooked, deep squint lines from looking over water, skin white as candle wax from years underground, iron grey hair hacked short with a knife, very light grey eyes looking straight and level, chin up like someone giving an order',
 wear='a coarse undyed hospital shift, with a strip of vermilion boat canvas tied round the neck',
 fig='She stands barefoot, feet wide apart as if on a moving deck, sleeves rolled, very strong calves and broad flat feet, one arm raised to beat time, a bent kitchen spoon tucked in the cord round her waist'),
'odo':dict(col='tobacco ochre',shape='a long bent hook, the head hanging forward',
 face='a man of 55 with a very long, mournful horse-like face, a long flat upper lip, large ears that stick straight out, hollow cheeks, soft brown eyes with loose pouches, thin sandy hair combed carefully flat over a bald crown, waxy pale skin, an apologetic half smile with one front tooth missing',
 wear='the remains of a ferry conductor\'s ochre waistcoat over a coarse shift, three buttons left, all polished',
 fig='He stands barefoot with bent knees and rounded shoulders, one long arm holding an empty leather fare satchel against his chest with care, the other hand offering a small paper slip'),
'mara':dict(col='mustard yellow',shape='a sharp triangle, wide shawl on top, thin legs below',
 face='a woman of 46 with a sharp triangular face, wide cheekbones and a small pointed chin, a big curved beak of a nose, round gold spectacles, sunken sleepless eyes ringed in dark brown, olive skin, and a great untidy bush of black hair with one broad white streak, badly pinned up',
 wear='a large mustard yellow shawl knotted across the chest over a stained grey ward dress',
 fig='She strides forward, leaning into it, a belt of small glass vials at her waist, a rolled grey blanket under one arm, chalk dust on her fingers, unlaced boots'),
'iri':dict(col='indigo blue',shape='a round barrel with short quick arms',
 face='a woman of about 45 with very dark brown skin, a round full-cheeked face, broad flat nose, a wide gap between her front teeth, thick eyebrows that nearly meet, bright worried eyes looking sideways, a dyer\'s cloth wound high round her head',
 wear='a faded work smock and an indigo blue headcloth and apron',
 fig='She stands with both short strong arms out as if to hide something behind her, hands and forearms stained solid indigo to the elbow. Behind her wide skirt the small bare feet and one peeping eye of a child show. Clogs'),
'ruck':dict(col='chrome yellow',shape='a plain upright box, tools hanging in order',
 face='a woman of 60 with a broad, flat, weathered farmer\'s face, high wide cheekbones, thick straight dark eyebrows, pale lips, a thin old knife scar from lip to chin, freckled ruddy skin, brown hair with a little grey parted dead centre and oiled flat, a calm proud look with no unkindness in it',
 wear='a stiff brown leather pruner\'s apron over a clean chrome yellow shirt with sleeve garters',
 fig='She stands with heels together and hands folded over a small notebook. Pruning knives, a saw and a coil of twine hang from the apron in perfect order of size. Clean polished boots. A single onion bulges in one pocket'),
'hale':dict(col='sulphur yellow green',shape='a smooth narrow egg on a long white column',
 face='a man of 58 with a smooth, hairless, egg-shaped head, a high polished skull, almost no eyebrows, pale lashes, a small weak chin, a neat small mouth in a polite listening smile, very clean pink skin. One ear is missing: in both heads, on the side of the head that the profile shows, there is no outer ear at all, only a small dark hole in a knot of shiny puckered scar; in the front view that is the ear on the right of the picture, and the ear on the left of the picture is whole',
 wear='a spotless white coat buttoned to the throat, with a sulphur yellow green tie just showing',
 fig='He stands with his feet neatly together, head tilted to listen, long clean hands joined at the fingertips. A small stoppered jar stands on the floor beside his narrow shining shoes. No mark or crease on the white coat. The ear on the right of the picture is missing, only a knot of scar there'),
'culver':dict(col='hard cobalt blue',shape='a huge black mound with a small hat on top',
 face='a vastly fat woman of 66 whose head is a huge block wider at the jaw than at the brow, three chins, no visible neck, a face like an old bulldog, long hanging jowls, a wide down-turned mouth, tiny bright clever eyes, a flat pocked nose, a few white chin hairs, skin grey from lamp soot, a battered black hat much too small for her set dead level on cropped white hair',
 wear='a vast black clerk\'s coat with ink-shiny cuffs, and a cobalt blue scarf',
 fig='She stands like a hill, a huge closed ledger clamped under one arm and a crowbar held in the other hand as easily as a walking stick, brick dust on her knees, small neat feet'),
'anselm':dict(col='brick red',shape='a low square wall, wider than it is tall',
 face='a man of 44 with a wide square head set straight on the shoulders with no neck, a flattened twice-broken nose, small ears folded in like dried fruit, thick lips, a cropped black skull, heavy blue jaw, brick red dust ground into every crease of dark tan skin, surprisingly gentle long-lashed eyes',
 wear='a sleeveless paviour\'s jerkin of sacking, brick red with dust',
 fig='He stands with legs apart and enormous hands hanging, one on a paving hammer. A child\'s square of smoked glass for watching an eclipse hangs on a string on his chest. A pencil behind one folded ear. Knee pads of old tyre leather'),
'marrow':dict(col='cold sea green',shape='a thin candle in a heavy white stone base',
 face='a woman of 39, starved thin, with enormous wide-set pale eyes whose whites are blood red from deep diving, a long neck, sharp collarbones, blue lips, no eyebrows, wet red-brown hair plastered to a narrow skull and hanging in two ropes, a still, certain, inward look',
 wear='a long soaked pale shift with a sea green cord at the throat',
 fig='She stands stiff and perfectly upright, lifting the wet hem to show both legs cased from foot to knee in rough white limestone crust like stockings of stone, one of them cracked down the front. Her thin arms hang open'),
'ossa':dict(col='pear green',shape='a great pear, small head, heavy arms',
 face='a woman of 57 laughing with her mouth open, a broad red steamed face, small snub nose, two teeth missing, a mole on the cheek, damp grey-blonde curls escaping a pear green kerchief, thick neck, shrewd eyes that are not laughing',
 wear='rolled sleeves, a pear green kerchief and a soaked white apron',
 fig='She stands wide with a wet sheet slung over one shoulder like a toga, huge forearms, one hand held out flat for coins, a dented tin jug in the other, and three small brass moths sitting on the rim'),
}
def heads(k,p): return HAND+f" The picture: a study of one person's head, painted twice on one wide board, both heads the same size, large, cut at the shoulders. Left: the face seen straight from the front. Right: the same head seen in exact side profile, facing left. It is plainly the same person with the same hair and clothes. Proportion comes first: push the shape of this skull and its features well past an ordinary face, as a great caricaturist would, so that the outline alone would name this person in a crowd; never handsome, never average, still a believable human being. The person: {p['face']}. Clothes: {p['wear']}. The large flat stain is {p['col']}, one big rough block standing behind both heads and in the cloth; it is lit from the left. Outside it the board is black tar. The two heads do not touch. No other people, no objects. Edge to edge, no border, no text, no letters, no numbers, no signature, an original style."
def fig(k,p): return HAND.replace('The attached pictures are ours','The first attached picture is our study of this person: keep exactly this face, hair and clothes. The other attached pictures are ours')+f" The picture: the same person as in the first picture, full figure from head to feet, one body with one head, standing alone, seen from the front and a little to the side, filling the height of the board. The whole body makes one clear silhouette: {p['shape']}. {p['fig']}. Clothes: {p['wear']}. The large flat stain is {p['col']}, one tall rough block behind the figure and in the cloth. The floor is one plain pull of salt. Outside it black tar. Feet and hands complete, inside the picture. Edge to edge, no border, no text, no letters, no numbers, no signature, an original style."
D=dict(endpoint='google/nano-banana-3/edit',defaults=dict(resolution='2K',output_format='png',thinking_level='medium',num_images=1))
json.dump(dict(D,items=[dict(id=f'm_{k}_heads',aspect_ratio='3:2',image_urls=REF,prompt=heads(k,p)) for k,p in P.items()]),open('cast1.json','w'),indent=1)
if len(sys.argv)>1: # commit of the finished heads on claude/lorebook-art
    H=f'https://raw.githubusercontent.com/dylandlr/torrid/{sys.argv[1]}/'
    json.dump(dict(D,items=[dict(id=f'm_{k}_figure',aspect_ratio='2:3',image_urls=[H+f"m_{k}_heads{'2' if k in('hale','culver') else ''}.webp"]+REF[:2],prompt=fig(k,p)) for k,p in P.items()]),open('cast2.json','w'),indent=1)
