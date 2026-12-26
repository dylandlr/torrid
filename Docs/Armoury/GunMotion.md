# How the guns move

Two layers. The clips move a gun's own parts (`Tools/armoury/lacquer.py`, `capstan.py`). `Source/Torrid/SteamMove.h` moves the
whole gun and the hands on it: weight, breath, stride, lag, drawing, putting away, and the knocks of the reload. It is plain C++
and `Tools/test_armoury.py` tests it without the engine.

| | Black Lacquer | Capstan |
|---|---|---|
| Drawn, ready to fire | 0.30 s | 0.42 s |
| Put away | 0.20 s | 0.24 s |
| Behind a 200 degree a second turn | 3.5 degrees | 5.3 degrees |
| Breath at the grip | 1.6 mm | 2.6 mm |
| Most the reload tips the gun, besides its lean | 7.1 degrees | 5.6 degrees |

- **Drawing.** The lift leads, the roll follows, and both run a little past and settle. The Black Lacquer's striker is drawn back just before it is ready and its reeds wake. The Capstan's barrels take one free turn, slowing until the lock takes them.
- **Shots.** Each shot adds a little twist and sideways push of its own, mostly to the right.
- **Reload.** Three beats that can be read: old one out, new one in, close. Every hard stop in `GunEvents.md` is a knock the hands feel, and the gun is tipped on purpose so that the well faces the hand.
- **Barrels.** One of the Capstan's five is enamelled oxblood (`Tools/armoury/mark.py`). A shot leaves it one place further on, and winding the lever brings it home.
- **Still.** The motion setting stops breath and stride. Lag, recoil and the reload stay.

What the study took from other games, as principles only: separate firing, idle, moving and turning layers (Halo 2's published
animation set); a reload with few, clear beats, and quick moves with a short settle (Valorant, Overwatch); weight shown by how
late a thing starts and stops.
