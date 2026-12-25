# Who writes in which hand
Keys are in F in TEMPLATE/build.py, classes in TEMPLATE/style.css. Specimen: hands.png.

## Rules
- Use the class as it is. Sizes are set by eye so that all hands look about the same height; a thin script needs 17pt or more. You may go up. Never go below 12.5pt.
- Run hand text through `hand()`, but not the two machines, the Keeper and 318: they write dead level. Add your own rotation on a wrapper, not on `.h-gran` or `.h-stannard2`, which have a transform.
- These fonts belong to one person each. Never use them for anyone else: homemade (Rinn), archit (Ruck), petit (Iona), shadows (Hessa), bilbo (Odo), girlnext (Mind), school (Tace), sqpeg (Win), qwigley (Fosk), kolker (Iri), bedfort (Sela), kristi (Adair), npen (the clock fitter). The Keeper's hand is playsci; no one else writes in it.
- There are more people than fonts. A minor hand may share a font with someone in another chapter, or once inside one. Then ink, size and slant differ, so keep the ink given here.
- Green ink is Rinn's. Mrs. Cobb's green is much brighter. Purple is Iona's. Mrs. Bagshaw's violet, the copying pencils and the stamps must stay lighter or bluer.
- Straight quotes must be set as curly quotes. No font has a tick (Ruck's list): write `<i class="tick"></i>`. Every other character in the texts is in its font.
- Print: body text on the class, headings in `<span class="hd">`. Rubber stamps are always `bigsh`.
- `.h-318` is made of dots with a clipped background, like the GRANTED stamp. It needs the `flat` filter in build.py, which stops a stray line in the PDF.
- White, chalk and scratched hands (`.h-ostrey`, `.h-chain`, `.h-ninedays`, `.h-nail`) need their dark ground.
- Picture labels said to be in someone's hand use that person's class.

## The Lot
| Entry | Person | Key | Class | pt | Ink | Slant or weight |
|---|---|---|---|---|---|---|
| One Breath | *print:* The Exchange, Vey (ticket, catalogue, summons, declaration, betting page rule) | bodoni (heads abril) | `.p-exch` | 10.5 | #16130f | heads caps, italic bodonii, bold bodonib |
|  | Granddaughter of a customer | dow | `.h-gran` | 12.8 | soft pencil #3b3a3c | joined, sinking |
| Lot 1 | *print:* The Exchange, Vey (ticket, catalogue, summons, declaration, betting page rule) | bodoni (heads abril) | `.p-exch` | 10.5 | #16130f | heads caps, italic bodonii, bold bodonib |
|  | A solicitor | vonm | `.h-solic` | 20 | sharp pencil #4a4a4e | fine slant |
| The Child Who Was Late | *print:* Board of Schools (The Child Who Was Late) | unna (heads unnab) | `.p-school` | 11 | #3d2413 | stage directions unnai |
|  | A teacher (the play) | zeyada | `.h-teacher` | 17 | pencil #4a4a4e | light, upright |
| Noises, Seventh Year | A. Speight, Warden | almhand | `.h-speight` | 13 | black ink #16130f | upright, broad nib |
| Coat, One | Miss E. Thrupp, sewing room | annie | `.h-thrupp` | 14.5 | blue-black ink #17223a | small, upright |
| Horse | Mrs. Pinnock, Matron | vibur | `.h-pinnock` | 14.5 | black ink #14161c | large, firm |
|  | J. Sallis, porter | dunnock | `.h-sallis` | 17.5 | pencil #3b3a3c | shaky, upright |
| Some Letters to the Luckiest Child in Vey | Miss E. Mabbott | stalemate | `.h-mabbott` | 20.5 | brown ink #38200c | very small |
|  | Mrs. F. Garland | arden | `.h-garland` | 14 | black ink #16130f | sloping, soft |
|  | Wm. Dyce, lock hand | nurse | `.h-dyce` | 19 | thick pencil #26262b | cramped, upright |
|  | Child, wallpaper letter | giveglory | `.h-wall` | 13 | dark pencil #2c2a2b | jumbled, dark |
|  | Locket, actor | delafield | `.h-locket` | 21 | violet-black ink #35215a | theatrical slant |
|  | Horse, as a child | gaegu | `.h-horse` | 14 | pencil #3b3a3c | round, upright |
|  | Mrs. Pinnock, Matron | vibur | `.h-pinnock` | 14.5 | black ink #14161c | large, firm |
| To Look Wet at All Hours | The monument man | rusk | `.h-monument` | 14.6 | several inks #33240f | bold, narrow |
| To Be Read Out at the Window End | Sister Amory | mynerve | `.h-amory` | 14 | blue-black ink #17223a | big, plain |
|  | Night nurse, fever ward (now) | sallow | `.h-nightnurse` | 13.6 | pencil #36363a | thin, upright |
| You Are Wanted | *print:* The Exchange, Vey (ticket, catalogue, summons, declaration, betting page rule) | bodoni (heads abril) | `.p-exch` | 10.5 | #16130f | heads caps, italic bodonii, bold bodonib |
|  | Iona, auctioneer | petit | `.h-iona` | 12.5 | purple ink #4b1f66 | upright, exact |
|  | T. Brill, beadle | beth | `.h-brill` | 12.5 | black ink #16130f | plump, sloping |

## The War, the Fish and the Water
| Entry | Person | Key | Class | pt | Ink | Slant or weight |
|---|---|---|---|---|---|---|
| Women's Side, Nights | Night nurse (20 years before) | nurse | `.nurse` | 19 | soft pencil #1f1c1b | upright, pressed |
| For Worms | Bettany Crewe, proofreader | crewe | `.crewe` | 12.9 | hard pencil #141211 | easy slant |
|  | Josse Arden, Minister | arden | `.crewe .a` | 15 | brown ink #6d3009 | sloping |
| Account Rendered for a Truce | Wenna Loy, interpreter | licorice | `.h-loy` | 17.5 | black ink #16130f | upright, easy |
| Slip of Attendance | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
|  | Josiah Hebble, town clerk | hebble | `.hebble` | 17.7 | black ink #1d140d | copperplate |
|  | Ministry pencil | vonm | `.h-minpencil` | 21 | blue pencil #3c4a6a | fine slant |
| Umbrellas and Sunshades by the Day | Umbrella stall keeper | zeyada | `.h-umbrella` | 17 | copying pencil #51406f | sloping, light |
| Petition of a Licensed Organ | Tobit Rusk, street organ | rusk | `.rusk` | 15.2 | carpenter's pencil #130d08 | bold, narrow |
|  | Licensing Bench clerk | bench | `.bench` | 19 | clerk's ink #16264a | joined, thin |
| Special Meeting, Sarn Cross | Lettice Dow, vestry clerk | dow | `.dow` | 12.6 | brown iron ink #381e09 | upright, neat |
| One Fish, One Urn | *print:* Field court typist, carbon | cutive | `.p-flimsy` | 10.8 | #3f3c58 | violet-grey, slightly soft |
| Fish Book: Sarn Cross 214 | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
|  | Nell Dunnock, keeper | dunnock | `.dk` | 17.2 | loose pencil #191716 | upright, big |
|  | T. Sallow, keeper | sallow | `.sl` | 13.2 | blue-black ink #0e1c3a | small, upright |
| The Twenty-Fourth Coupon | Josiah Hebble, town clerk | hebble | `.hebble` | 17.7 | black ink #1d140d | copperplate |
| Thanksgiving at the Headwater | *print:* Second Water Regiment, order of service | corm (heads playscb) | `.p-reg` | 13 | #3a2c12 | italic cormi; gilt edge |
|  | Ansel Toft, chaplain | italianno | `.h-toft` | 19 | soft pencil #2c2a2b | tidy slant |
| Concerning a Tablecloth | Hanne Brock, widow | beth | `.h-brock` | 12.5 | washing blue #2c55a0 | round, sloping |
|  | *print:* Office of Claims, typed | courier | `.p-claims` | 10.5 | #4b2f7a | violet ribbon |
| Reply to Six Queries | E. Stannard, surgeon | haviland | `.h-stannard` | 21 | black ink #16130f | fast slant |
|  | E. Stannard, last side | haviland | `.h-stannard2` | 22.5 | black ink #16130f | awkward, loose |
| To Alter a Name | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
|  | Corin Abbs, reed tuner | corin | `.corin` | 13.2 | ink #131a26 | upright, loose |
|  | Maud Abbs, seven | maud | `.maud` | 100 | wax crayon #1f1d1e | huge capitals |

## People and Their Papers
| Entry | Person | Key | Class | pt | Ink | Slant or weight |
|---|---|---|---|---|---|---|
| How to Be Pip | Neve, eleven | gochi | `.h-neve` | 13.5 | pencil #3b3a3c | round, sure |
|  | Dara | shortst | `.h-dara` | 12.5 | brown pencil #5b3a22 | wide, upright |
|  | Lio, seven | maud | `.h-lio` | 17 | pencil, pressed #1f1d1e | big, wobbling |
|  | Iri Vale, dye on a stick | kolker | `.h-iristick` | 27 | dyer's blue #1d4a86 | slanting, thick |
|  | Tam, signature | crewe | `.h-k1` | 14 | pencil #3b3a3c | name only |
|  | Wren, signature | himelody | `.h-k2` | 17 | pencil #3b3a3c | name only |
|  | Olly, signature | rocksalt | `.h-k3` | 12.5 | pencil #3b3a3c | name only |
|  | Birdie, signature | coming | `.h-k4` | 14 | pencil #3b3a3c | name only |
|  | Joss, signature | cavbrush | `.h-k5` | 15 | pencil #3b3a3c | name only |
|  | Pike, signature | marker | `.h-k6` | 14 | pencil #3b3a3c | name only |
|  | Suke, signature | annie | `.h-k7` | 16 | pencil #3b3a3c | name only |
|  | Hal, signature | walter | `.h-k8` | 14 | pencil #3b3a3c | name only |
|  | Esme, signature | sueellen | `.h-k9` | 16 | pencil #3b3a3c | name only |
|  | Corby, signature | giveglory | `.h-k10` | 14 | pencil #3b3a3c | name only |
|  | Minnow, signature | swanky | `.h-k11` | 16 | pencil #3b3a3c | name only |
|  | The Baby, signature | gaegu | `.h-k12` | 19 | pencil #3b3a3c | name only |
| The Sixteenth Pair | *print:* Relief Bank, Relief Tribunal, certificates of drowning | didot (heads playsc) | `.p-relief` | 10.2 | #16130f | boxes labelled in playsc |
|  | Sela, assayer | bedfort | `.h-sela` | 17 | black ink #16130f | upright, engraved |
|  | Storeman, Relief Bank | rocksalt | `.h-stores` | 12.5 | thick pencil #3b3a3c | blunt capitals |
| A Wager | *print:* The Exchange, Vey (ticket, catalogue, summons, declaration, betting page rule) | bodoni (heads abril) | `.p-exch` | 10.5 | #16130f | heads caps, italic bodonii, bold bodonib |
|  | Amos Tull, gauger | corin | `.h-tull` | 13 | blunt pencil #3b3a3c | loose, upright |
|  | Sela, assayer | bedfort | `.h-sela` | 17 | black ink #16130f | upright, engraved |
| Certificate of Drowning No. 31 | *print:* Relief Bank, Relief Tribunal, certificates of drowning | didot (heads playsc) | `.p-relief` | 10.2 | #16130f | boxes labelled in playsc |
|  | Iona, roll clerk (17 years before) | petit | `.h-ionaform` | 12.5 | brown ink #5a3413 | upright, exact |
|  | Berrin Linn | swanky | `.h-berrin` | 14.5 | pencil #4a4a4e | wide, plain |
| In Friday, Out Thursday | *print:* F. Graul, pawn ticket form | stint (heads rozha) | `.p-pawn` | 14 | #3a1a1e | date stamp in bigsh, violet |
|  | F. Graul, pawnbroker | annie | `.h-graul` | 21 | small pencil #2c2a2b | fast, thin |
| To Tie the Mint | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
|  | Ada Pell, gauge clerk | himelody | `.h-ada` | 15.5 | hard pencil #4a4a4e | tiny, upright |
|  | Nessa Pell, apothecary | licorice | `.h-nessa` | 18 | shop ink #3a2410 | sloping, brisk |
| Ossa's Prices | Ossa, laundress | marker | `.h-ossa` | 18 | tar, brush #17120e | bold capitals |
| Sums on a Lozenge Box | Dr. Mara | loved | `.h-mara` | 14.5 | hard pencil #4a4a4e | tall, thin |
| Noises in the Pipe | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
|  | Mr. Toller, night guard | dunnock | `.h-toller` | 18 | indelible pencil #51406f | upright, loose |
|  | Avel Rinn, president | homemade | `.h-rinn` | 12.5 | green ink #1d5a36 | sloping, round |
| At the Wedding of Nan Cutler | The Keeper, clockwork | playsci | `.h-keeper` | 14.5 | blue ink #1f3f86 | level, all one height |
|  | Caretaker, Saddlers' Hall | cavbrush | `.h-hall` | 14 | carpenter's pencil #3b3a3c | fat, upright |
| The Crossing, Written Out for Mind | Hessa Reed, pilot | shadows | `.h-hessa` | 13.5 | lamp soot #2a2119 | narrow, firm |
|  | Mind, tread 9 | girlnext | `.h-mind` | 13.5 | lamp soot #30251c | upright, plain |
|  | Wm. Cutler | nurse | `.h-cutler` | 19 | lamp soot, brown #4a2c18 | upright, short |
|  | Mrs. A. Orrin | arden | `.h-orrin` | 14 | lamp soot #2a2119 | sloping, old |
|  | Odo Linn, fare keeper | bilbo | `.h-odo` | 17 | lamp soot, thin #33271a | sloping, careful |
|  | Tace, grown | school | `.h-tace` | 12.8 | lamp soot #2a2119 | round, upright |
| Shall We Stop Another Year | Odo Linn, fare keeper | bilbo | `.h-odo` | 17 | lamp soot, thin #33271a | sloping, careful |
|  | Win, tread 13 | sqpeg | `.h-win` | 18.5 | lamp soot #2a2119 | small, upright |
|  | Arthur, tread 12 | rusk | `.h-arthur` | 15 | pencil #3b3a3c | bold, narrow |
|  | Mrs. A. Orrin | arden | `.h-orrin` | 14 | lamp soot #2a2119 | sloping, old |
|  | Hessa Reed, pilot | shadows | `.h-hessa` | 13.5 | lamp soot #2a2119 | narrow, firm |
|  | Voter 1, unsigned slip | mynerve | `.h-v1` | 13.5 | pencil #3b3a3c | as written |
|  | Voter 2, unsigned slip | nbrush | `.h-v2` | 18 | lamp soot #2a2119 | as written |
|  | Voter 3, unsigned slip | gochi | `.h-v3` | 13.5 | pencil #3b3a3c | as written |
|  | Voter 4, unsigned slip | coming | `.h-v4` | 12.5 | lamp soot #2a2119 | as written |
|  | Voter 5, unsigned slip | dow | `.h-v5` | 13 | pencil #3b3a3c | as written |
|  | Voter 6, unsigned slip | marker | `.h-v6` | 15 | red thread #7a1f1c | as written |
|  | Voter 7, unsigned slip | corin | `.h-v7` | 13 | lamp soot #2a2119 | as written |
|  | Voter 8, unsigned slip | nurse | `.h-v8` | 19 | pencil #3b3a3c | as written |
|  | Voter 9, unsigned slip | sueellen | `.h-v9` | 14.2 | lamp soot #2a2119 | as written |
|  | Voter 10, unsigned slip | stalemate | `.h-v10` | 21 | lamp soot #2a2119 | as written |
|  | Voter 11, unsigned slip | giveglory | `.h-v11` | 13 | pencil #3b3a3c | as written |
|  | Voter 12, unsigned slip | zeyada | `.h-v12` | 17 | lamp soot #2a2119 | as written |
|  | Voter 13, unsigned slip | patrick | `.h-v13` | 13.5 | pencil #3b3a3c | as written |
|  | Voter 14, unsigned slip | cavbrush | `.h-v14` | 14 | lamp soot #2a2119 | as written |
|  | Uncounted slip, a paperless worker | shortst | `.h-paperless` | 12.5 | thin lamp soot #54432f | wide, careful |
| This Is Still Walter | Mind, tread 9 | girlnext | `.h-mind` | 13.5 | lamp soot #30251c | upright, plain |
| Corrections to Forty-Three Certificates | Iona, auctioneer | petit | `.h-iona` | 12.5 | purple ink #4b1f66 | upright, exact |

## The City by the Cup
| Entry | Person | Key | Class | pt | Ink | Slant or weight |
|---|---|---|---|---|---|---|
| Vey in a Day | *print:* Steam Office (guidebook, found property, owl form) | caslon (heads caslonb) | `.p-steam` | 9.8 | #16130f | hours in caslonb, italic casloni |
|  | The packer, Ostrey’s mother | cavbrush | `.h-packer` | 13 | blunt pencil #2c2a2b | heavy, sloping |
| Somebody on This Stair | Miss E. Pruett | stalemate | `.h-pruett` | 21.5 | black ink #16130f | upright, prim |
|  | Third-floor neighbour | rusk | `.h-third` | 15 | carpenter's pencil #3b3a3c | bold, narrow |
|  | Mrs. Ruth Cobb | giveglory | `.h-cobb` | 13.5 | bright green ink #1b8a3c | jumbled, large |
|  | Lucy Dacre | sallow | `.h-lucy` | 13.6 | thin ink #17223a | thin, school |
|  | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
| To Families | *print:* The Hanging Court, enamel | anton | `.p-court` | 15 | #f3f2ec | white on black, tracking .02em |
|  | Child at the Hanging Court | gochi | `.h-ninedays` | 13.5 | pencil on black enamel #d8d6d0 | low, uneven |
|  | Chain painter, Hanging Court | marker | `.h-chain` | 15 | white paint, brush #f1efe8 | bold capitals |
| With Your New Cup | *print:* Brassworks forger, gilt card | garami | `.p-forger` | 12 | #2b2117 | the most beautiful print in chapter 4 |
| Shelf 1140 | *print:* Gilt Crows and Tide Hounds (rent book, dock slips) | garam (heads chon) | `.p-crows` | 10.8 | #16130f | italic garami, bold garamb |
|  | S. Tench, Friday collector | nbrush | `.h-tench` | 18 | docker's pencil #3b3a3c | square, blunt |
| Pinned Inside a Coat | *print:* Gilt Crows and Tide Hounds (rent book, dock slips) | garam (heads chon) | `.p-crows` | 10.8 | #16130f | italic garami, bold garamb |
|  | Mrs. Stent | dunnock | `.h-stent` | 17.8 | pencil, pressed #2c2a2b | hurried slant |
|  | Mrs. G. Garside | himelody | `.h-garside` | 16 | small ink #17223a | round, upright |
| Twelve Doors | *print:* Skipping League, Orchard Office prizes | almen (heads almenb) | `.p-league` | 12.5 | #2a4a6b | rhyme in almhand |
|  | Tace, aged nine | school | `.h-tace9` | 15 | licked pencil #3b3a3c | round, heavy |
|  | Miss P., Skipping League | annie | `.h-missp` | 14.5 | red ink #7a1f1c | neat, small |
| Why He Comes Home Clean | *print:* Miss Varley, typed | elite | `.p-varley` | 10.8 | #1c1a19 | dirty type, clogged e |
|  | Miss E. Varley, by hand | fuggles | `.h-varley` | 22 | brown ink #4a2a10 | thin, quick |
| Cordage Street, the Whole | *print:* Harbottle & Nye, letting agents | corm (heads cormb) | `.p-agent` | 12.5 | #16130f | rooms in cormi |
| Found on the Night Car | *print:* Steam Office (guidebook, found property, owl form) | caslon (heads caslonb) | `.p-steam` | 9.8 | #16130f | hours in caslonb, italic casloni |
|  | J. Cropper, conductor | walter | `.h-cropper` | 12.5 | blunt pencil #3b3a3c | square capitals |
| Rain Is Shy | Constable Peter Amble | bench | `.h-amble` | 19 | pencil #3b3a3c | laboured, joined |
|  | *print:* Gauge Office memorandum, typed | anon | `.p-gauge` | 10.8 | #22242a | bold anonb |
| On the Cup That Came Back Light | *print:* Canon Thrale, gift pamphlet | pica (heads fellsc) | `.p-canon` | 11.5 | #211a14 | quotation in picai |
| The Decent Friendly | Mrs. G. Pomfret, treasurer | dow | `.h-pomfret` | 14.5 | blue-black ink #152347 | large loops |
| Register | J. Ostrey, eight | patrick | `.h-ostrey` | 17 | white chalk #eceadf | upright, ruled |

## Machines, Animals and Arms
| Entry | Person | Key | Class | pt | Ink | Slant or weight |
|---|---|---|---|---|---|---|
| For the Keeping Down of Moths | *print:* Office of the Ninth Bell, contract | mincho (heads rozha) | `.p-bell` | 10.2 | #16130f | clause numbers in rozha |
| One Hundred Lines | Wilf Tarn, nine | shortst | `.h-wilf` | 12.5 | school ink #17223a | round, loosening |
|  | Wilf's teacher | italianno | `.h-wilfmiss` | 19.5 | red ink #a11d1d | quick slant |
| Our Brass Friends | *print:* Bluetongue Lozenges, picture cards | bevan (heads limel) | `.p-blue` | 10.5 | #7a2a16 | titles limel, chromo colours |
|  | Bert Ansty, mains fitter | sueellen | `.h-ansty` | 15.5 | flat pencil #3b3a3c | tall, narrow |
| A Notice to Owners of Crick | *print:* Merriman's Nursery Goods | oldenb (heads fred) | `.p-merri` | 10.5 | #5a2230 | letters A to D in fred |
| Range Card | Gunner Lew Oram | rocksalt | `.h-oram` | 12.5 | pencil #4a4a4e | square capitals |
| The War Is Over. Why Waste It? | *print:* Dunnage & Son, disposals | caslonb (heads ultra) | `.p-dun` | 9.8 | #16130f | one head each: ultra, gravitas, vast, holt, bowlby, sancr |
|  | E. Ives, saddler | cavbrush | `.h-ives` | 13.2 | marking ink #1a1512 | thick, upright |
| On a Black Pistol, Nine Times Mended | Orla Fenn, mender | rouge | `.h-orla` | 15.5 | brown, brush #4f2f14 | fine, upright |
| Retired Fish, with Onions | Mrs. Bagshaw, landlady | crewe | `.h-bagshaw` | 12.8 | violet ink #5a2a7a | easy slant |
| How This Suit Works | *print:* Warden suit makers, cast plate | bevan | `.p-plate` | 10.8 | #17130d | black wax in brass |
|  | Nail scratches, Warden 06 | walter | `.h-nail` | 13.5 | scratched brass #e3c98a | thin capitals |
| Four Words a Copper | *print:* Steam Office (guidebook, found property, owl form) | caslon (heads caslonb) | `.p-steam` | 9.8 | #16130f | hours in caslonb, italic casloni |
|  | *print:* Owl post, punched tape | sharet | `.p-owl` | 11.5 | #4b1f66 | capitals, gummed strips |
| Articles for Mr. Askew and Mr. Askew | H. Pym, barber | ruthie | `.h-pym` | 19.5 | black ink #16130f | flourished |
| Paper for the Turnkey's Ticket | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
|  | Queenie Hobday, sixteen | coming | `.h-queenie` | 12.5 | school ink #17223a | large, round |
|  | Wick Adair, Turnkey | kristi | `.h-adair` | 17 | red ink #9a1d1a | small, quick |
| The Will of Bet Sculley | The baker, for Bet Sculley | zeyada | `.h-baker` | 17.5 | floury pencil #4a4a4e | upright, light |
| To Stay on the Key | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
|  | Wick Adair, on the key card | kristi | `.h-adairp` | 18 | indelible pencil #51406f | small, quick |
|  | Dryhand 318 | anonb | `.h-318` | 13.5 | punched holes #1a1511 | level, upright |

## The Last Hand
| Entry | Person | Key | Class | pt | Ink | Slant or weight |
|---|---|---|---|---|---|---|
| Fifteen Short Lengths | Iri Vale, dyer (Mrs. Vale) | kolker | `.h-iri` | 23 | hard pencil #3b3a3c | slanting, thick |
|  | Dorcas, dyer | cavbrush | `.h-dorcas` | 17 | red crayon #a5231c | thick, sloping |
| A Sum, for Checking | *print:* President's office, typed | courier | `.p-rinn` | 10.2 | #1b1a1a | plain black ribbon, wide margins |
|  | Avel Rinn, president | homemade | `.h-rinn` | 12.5 | green ink #1d5a36 | sloping, round |
|  | Rinn's typist | coming | `.h-typist` | 12.5 | neat pencil #4a4a4e | upright, neat |
| Seventy Letters | *print:* The law, as cut in the wall | cormb | `.p-stone` | 26 | #2a1f14 | capitals, tracking .12em |
|  | The first Marchbank | meddon | `.h-marchold` | 12.5 | rusty ink #6b3a17 | old, joined |
|  | Jo Marchbank, letter-cutter | swanky | `.h-jo` | 14.5 | flat pencil #3b3a3c | wide, sloping |
| Standing Stock | *print:* Growers' Almanac and farm forms | fell (heads fellsc) | `.p-alm` | 11.5 | #16130f | italic felli |
|  | Tamsin Ruck, head pruner | archit | `.h-ruck` | 12.5 | brown ink #4a2a10 | square, upright |
| On Our Being Floated | Alderman Fosk | qwigley | `.h-fosk` | 19 | lamp soot #2a2119 | sweeping slant |
|  | Hessa Reed, pilot | shadows | `.h-hessa` | 13.5 | lamp soot #2a2119 | narrow, firm |
| Pear, One | The Keeper, clockwork | playsci | `.h-keeper` | 14.5 | blue ink #1f3f86 | level, all one height |
| Hem of a Hospital Blanket | Win, tread 13 | sqpeg | `.h-win` | 18.5 | lamp soot #2a2119 | small, upright |
|  | Tace, grown | school | `.h-tace` | 12.8 | lamp soot #2a2119 | round, upright |
| The Usual Thing on Leaving | *print:* Growers' Almanac and farm forms | fell (heads fellsc) | `.p-alm` | 11.5 | #16130f | italic felli |
|  | Tamsin Ruck, head pruner | archit | `.h-ruck` | 12.5 | brown ink #4a2a10 | square, upright |
|  | Avel Rinn, president | homemade | `.h-rinn` | 12.5 | green ink #1d5a36 | sloping, round |
|  | *print:* Ministry offices: Registry, Water Office, Winding Office, Gauge Office, fish book, Weigh House sheet | zilla (heads zillab) | `.p-min` | 10.2 | #1e2123 | italic zillai; as in SYSTEM.md |
| Sighted by the Auctioneer | *print:* The Exchange, Vey (ticket, catalogue, summons, declaration, betting page rule) | bodoni (heads abril) | `.p-exch` | 10.5 | #16130f | heads caps, italic bodonii, bold bodonib |
|  | Iona, auctioneer | petit | `.h-iona` | 12.5 | purple ink #4b1f66 | upright, exact |
| Treads | The fitter to the great clock | npen | `.h-fitter` | 17 | blunt pencil #3b3a3c | upright, blunt |

## Notes on single entries
- **Some Letters:** Horse's drafts are `.h-horse`; "Not sent." and "Cup fetched in." are Matron, `.h-pinnock`. The summons blank stays empty.
- **To Look Wet:** change the ink between paragraphs (brown, black, green-black); the last lines are chalk pencil, #6a675f.
- **Reply to Six Queries:** `.h-stannard2` from query 6 on.
- **How to Be Pip:** Neve, Dara and Lio sign in their own classes; `.h-k1` to `.h-k12` are Tam to The Baby in printed order. The Baby is dotted, then traced.
- **A Wager:** the bet, the two readings and "43 what" are Tull. "She takes it.", "Paid." and the line signed S. are Sela.
- **In Friday, Out Thursday:** Graul writes both the statement and the notes round it; set the statement larger.
- **The Crossing:** "WHAT IS A HERON" is given to Mind, the reader of the letter.
- **Shall We Stop:** `.h-v1` to `.h-v14` are the unsigned slips in printed order. `.h-v6` (GO GO GO) is the one in thread. Signed slips use the person's own class. The question, the count and the cover are Odo.
- **This Is Still Walter:** all Mind. Walter's own hand is never shown.
- **Range Card:** the lines under TUES. are the same man with a softer pencil, #1d1b1c.
- **To Stay on the Key:** Adair to 30 Nov., the machine from 1 Dec.
- **Standing Stock, The Usual Thing:** Ruck's brown ink on the almanac printer's forms. Rinn's note and initials are `.h-rinn`.
- **Corrections, Sighted, You Are Wanted, Certificate 31:** all one hand, Iona's. It is brown on the certificate and purple ever after.

## Doubtful
- "Miss P." in Twelve Doors could be Miss Pruett of Lens Court. The text does not say so. She has a different hand here.
- The two night nurses of the fever ward, twenty years apart, are treated as two people.
