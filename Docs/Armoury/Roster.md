# Torrid armoury

Written by `python Tools/armoury/roster.py`. Edit that file, not this one.

Every weapon runs on the city’s own science. Steam does the work. A tuned reed draws heat out of charged brine to make the next charge, and the brine is finite. Water is money in Vey, so each shot has a price.

**What the reed is worth.** On a single pistol shot, almost nothing: the shot is gone in about two milliseconds. It pays between shots, by refilling the boiler. Damp the reed and the gun still fires, weaker each time.

## Wave 1: Rebuild the four weapons the game already has

### Starling · steam pistol

The Ninth Bell sidearm rebuilt as a real machine. An egg-shaped boiler sits behind a 180 mm barrel. Five brine ampoules fan out from the left side like a folded wing. Two steel tines above the barrel ring at each shot and draw the ampoule’s heat into the boiler. A gloved hand on the tines silences them, and the gun is down to what is left in the egg.

*Moves:* sliding barrel, twin tines, stepping wing, striker, valve, trigger, pressure needle, relief valve.

*Computed:* muzzle speed 172 m/s; energy, each barrel 62 J; steam used 0.24 g water; recoil travel 9.5 mm; ready again 0.09 s; shots per ampoule 2.0; tenth fast shot, reed ringing 172 m/s; tenth fast shot, reed damped 63 m/s.

### Sunbell · scattergun

Three short barrels open into a petalled bell. One valve feeds all three. Its three reeds are tuned to a chord. If one petal is bent the chord sours, and the link carries a third less heat.

*Moves:* break-open barrels, three petals, valve gang, recoil slide, ampoule drum.

*Computed:* muzzle speed 179 m/s; energy, each barrel 192 J; steam used 1.78 g water; recoil travel 33 mm; ready again 0.57 s; shots per ampoule 1.00; tenth fast shot, reed ringing 179 m/s; tenth fast shot, reed damped 23 m/s.

### Crescent · folding blade

A curved blade that lies along the forearm and swings out on a steam-driven crank. A hairline slot along the spine leaks tuned vapour, which cuts life threads the steel cannot reach. Each opening spends a quarter ampoule.

*Moves:* blade hinge, crank, ram, locking pawl, vapour shutter.

*Computed:* ram work 5.7 J; tip speed on opening 8.6 m/s; opening time 0.31 s; steam used 0.01 g water.

### Vesper · steam hammer

A two-handed bell mallet. A ram inside the head throws the striking face forward at the moment of impact. The head is a bell. A blow sounds the pitch of whatever it hits, so a hollow wall answers before it breaks.

*Moves:* ram, striking face, inlet valve, twist grip, exhaust flaps.

*Computed:* blow by arm alone 138 J; blow with steam 297 J; face speed 13.2 m/s; steam used 0.32 g water.

## Wave 2: Hand weapons and tools

### Heddle · quill-thrower

A silent bow shaped like the harness of a loom. A low-pressure ram draws two leaf limbs, and the limbs do the throwing. The string is spun with shad gut. It hums toward a living pulse, which steadies the aim and gives the archer away to anyone who can hear threads.

*Moves:* two limbs, draw ram, cocking slide, string, quill gate.

*Computed:* draw work 70 J; quill speed 52 m/s; quill energy 38 J; steam used 0.14 g water.

### Quills · heddle ammunition

Four quills share one shaft: Hush, Brine, Salt and Line. Hush carries a felted reed that damps a machine’s link for a few seconds. Brine carries heat, Salt drinks water, Line pays out a climbing cord.

*Moves:* spring fins, glass nose, reed clapper, line spool.

### Longshore · harpoon gun

A dockworker’s line gun. It throws a barbed iron and 25 metres of cord, then reels in with the exhaust. The iron is a tuning rod. While the cord is tight the bearer feels the target’s heartbeat, and so can the target.

*Moves:* recoil slide, reel, brake, toggling barbs, loading gate.

*Computed:* muzzle speed 151 m/s; energy, each barrel 1078 J; steam used 3.8 g water; recoil travel 41 mm; ready again 1.22 s; shots per ampoule 1.00.

### Kettle · steam grenade

A sealed copper gourd. Pull the reed and it sings up to pressure, then opens along six scored seams. The note climbs as it heats. A damped reed never reaches pressure, so a quick hand can save the kettle and keep it.

*Moves:* reed pull, safety spoon, six seam petals.

### Barnacle · ringing mine

A limpet with a brass clapper. It clings to a wall and vents sideways when a footstep matches its pitch. It hears one rhythm only. Walk out of step and it stays asleep.

*Moves:* gripping feet, clapper, six shutters, arming dial.

*Computed:* listening reed 92 Hz.

### Fogbell · vapour screen

A small bell that fills a street with cold fog. The fog hides people from eyes. In thread sight it is clear glass.

*Moves:* bell, rocker, wick, vent collar.

### Almoner · dosing needle

A nurse’s spring syringe with a glass well. It gives tonic, or draws a sample of brine. Drawn brine keeps the rhythm of its spring, so a sample can prove which bed a boiler is robbing.

*Moves:* needle, plunger, trigger, glass well, shutter.

### Stoker · steam gauntlet

A porter’s lifting glove with a ram over the knuckles. The palm reed can take hold of a tuned pipe and shut it. The glove then carries the pressure, for a moment.

*Moves:* four fingers, thumb, knuckle ram, wrist cuff, exhaust louvres.

*Computed:* ram force 2.0 kN; blow with steam 92 J; steam used 0.15 g water.

## Wave 3: Street machines and instruments

### Sexton · street gun

A single-barrel repeating gun hung in a bell yoke, so that it nods and swings like a bell. A blind shad in the base turns toward a crowd’s pulse, not a face. A person who can slow their breath may walk past.

*Moves:* yoke, trunnion, slewing ring, recoiling barrel, feed wheel, governor.

*Computed:* muzzle speed 287 m/s; energy, each barrel 349 J; steam used 1.15 g water; recoil travel 6.3 mm; ready again 0.15 s; shots per ampoule 2.0; tenth fast shot, reed ringing 287 m/s; tenth fast shot, reed damped 248 m/s.

### Cantor · pulse mast

A slender mast of stacked reeds. It hammers the air with one low note. It throws every small reed nearby out of time. Steam arms go cold inside its ring, the owner’s included.

*Moves:* reed stack, pump bellows, collar, three folding feet.

*Computed:* lowest reed 28 Hz.

### Weir · steam gate

Two posts and a floor slot make a wall of dry steam across a street. It drinks over a thousand litres an hour, so it opens only when its ear hears a step. Residents carry a tag cut to the gate’s note, and the sheet parts for them. Copy the note and it parts for you.

*Moves:* slot shutters, post louvres, tag ear, drain.

*Computed:* steam per second 327 g water; boiler needed 930 kW; water per hour 1177 litres.

### Beadle · clockwork constable

A tall two-legged machine with a lantern for a head and long arms that fold behind its back. Its keeper hums it orders from up to a street away. If the hum stops it finishes the last order and waits.

*Moves:* legs, folding arms, hands, lantern shutter, flywheel, governor.

### Ebbglass · tide lens

A hand lens with four folding leaves. It shows the sea that used to stand in the room. Things lost under that water can be seen but not touched.

*Moves:* four leaves, focus ring, tide escapement.

### Shadlamp · life lantern

A glass travelling tank for one living shad, carried on a hook. The threads around it glow in time with the nearest pulse. In a crowd it cannot pick one person out.

*Moves:* hook, gimbal ring, shutter, air bellows.

### Turnkey · tuning key

A key with an adjustable reed for its bit. It retunes a machine’s reed to a new owner. The work takes as long as the machine’s own note takes to decay.

*Moves:* three bit leaves, thumb slide, ratchet, reed.

*Computed:* reed, slide out to in 366 Hz to 857 Hz.

## Wave 4: Public machines

### Font · revival bath

A public copper bath with a bellows hood, licensed to the hospital. It holds a failing pulse in time with a shad’s until a medic arrives. One bath, one shad, one patient.

*Moves:* hood, bellows, wave paddle, drain valve.

### Apothek · ampoule exchange

A street cabinet that takes spent glass and water tokens and gives back charged ampoules. The charge comes from the ward’s own brine bed. A gauge on the front shows how much the street has left.

*Moves:* carousel, coin scale, drawer, shutter, gauge.

### Lathe · tuner’s bench

A treadle bench for filing reeds, fitting petals and changing a weapon’s note. Each upgrade is audible. An enemy tuner can recognise the player’s gun by ear.

*Moves:* treadle, flywheel, clamp, file carriage, lamp arm.

## Already in Torrid

| Technology | Torrid’s version | State |
| --- | --- | --- |
| Power armour and its stand | Warden 06 | HD rebuild under way in its own thread |
| Flying security drone | storm cicadas | built and flying (StormRun.inl) |
| Service and farm robots | Dew, Sweep, Porter, Mole | built, with working steam |
| Wind turbine | Dew Fan | built |
| Wrist computer | pace gauge on the Tessera cuff | built |
| Listening device | pear pip and the Listener | built |
| Cars and carriages | copper coach, trams, Dispatch motorcycle | coach and trams built, Dispatch supplied as a source kit |
| Paddle steamer | the *Little Mercy* | in the story |
| Pipes, stove, barrels, hose reel, till | district kits | built as city props |
