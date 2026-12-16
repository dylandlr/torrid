# Greater Vey

*A city built on the water accounts*

At Kettle Mile the water office collects a ration on behalf of a drain. The neighbours hear cups being washed somewhere below the grating. No one wants to tell the clerk.

[Visit the dry season](../Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) · [Earlier city build](../Play%20Greater%20Vey.cmd) · [Regional atlas](GreaterVey.html) · [Play the story](../Play%20Torrid.cmd)

![A street under the old overhead services](../Previews/GreaterVey.jpg)

## First walk

The visit shortcut opens the city without creating a story file. To keep a case or a location, start from a story file. In the Exchange or on the ground floor of the Six Wards, press **M**. The same key returns you to the place you left. Hold the right stick button and press **Y** on a controller.

1. Start at Kettle Mile. **J** shows the surrounding streets. The arrow is your heading, and the gold outlines belong to buildings with at least 18 floors. Select a tram stop with **Up** and **Down**, then press **E**. The distance is measured in a straight line. The tram itself is a transfer between stops.
2. Stand on the road and press **F** to call a cab. Use **WASD**, **Space** to brake and **F** to park. On a controller, use D-pad up, left stick and A. Park before entering a doorway or boarding a tram.
3. Walk up to a numbered street door. **E** uses the door or calls the lift. Walk to the side of the lobby, look back towards the entrance and find the brass control. Choose a floor with the arrow keys or **Page Up** and **Page Down**, then press **E**. **C** takes you directly back outside.
4. At the Salt Apron look north from the old condenser line. Salt, broken stone and red dust cover the floor of the basin. Where the long pipes enter town, the taller buildings carry receivers, wind scoops and cooling fins.

![Two businesses and their counters](../Previews/Shopfronts.jpg)

## Eighteen Cups

At the brass cover in Kettle Mile, press **E** to take the inspection route. Follow blue lamps down and amber lamps back. Read the dial cases in the dry intercept, the nameless market, the civil shelter and the pear cut. Look for a copper handwheel above each cache. Once you have all four records, return to the case at the nameless market. Choose whether to enter the claimants in the public register or conceal them under a repair order. The decision changes the record on subsequent visits. This case has no expiration and does not consume a main-story ending.

![The intercept, market, shelter and pear cut](../Previews/EighteenCups.jpg)

## What the build generates

The movement limits enclose **68 × 54 km**. The rectangle includes the dry outskirts. A tram trip to another district changes the set of blocks loaded around the player. The simulation keeps a local origin near the camera and rebuilds more distant geometry at lower detail. The Exchange and the original authored wards and islands remain connected through travel controls.

| Metric | Result from the generator |
| --- | ---: |
| Interior survey sites counted | 353,423 |
| Sites reserved for public spaces | 13,033 |
| Generated building addresses | 4,527,404 |
| Potential storeys | 27,451,957 |
| Buildings with at least 20 storeys | 183,895 |
| Tallest generated building | 84 storeys |
| Retail and market addresses | 831,165 |
| Distinct retail and market names | 831,165 |
| Tram stops | 16 |

These figures come from [the parcel census](../Source/Torrid/BoroughCensus.inl) run inside the game. It iterates survey points, rejects perimeter desert, fits lots to each polygon and counts building records. It compares the actual generated sign strings for retail and market addresses. It does not visit every door, build all floors concurrently, simulate a permanent household for every dwelling or verify every path.

The region uses repeatable building rules, 32 shop trades, four typefaces, a shared material library and a rotating local cast. Floors load individually. Some room plans use more space than their exterior footprint, and the street and interior scenes do not provide continuous window views. The underground entrances reach the same four-level case. The time of day, distribution of people and commerce are simplified. The cast in this region is drawn from the original wards. The island boats stay on the canals.

## Reproducible checks

Run the following from the project root with the Windows game staged.

```powershell
.\Tools\BoroughTour.ps1 -Census
python -B Tools/test_borough_rooms.py
python -B Tools/test_street_uv.py --after
python -B Tools/region_views.py
```

The [runtime walk](../Saved/Logs/BoroughTour.log) checked the loaded street surface, 94 entrance points, an upper-floor save and reload on floor 65, a 429.1 m walking circuit, cab movement, two businesses, the four underground caches, a return to the market and a saved ruling. Stops in opposite corners were loaded by tram. It also inspected the stored dimensions of 24 colour, normal and roughness maps. Each measured 2,048 pixels wide and between 1,971 and 2,075 pixels high. The renderer can select smaller mip levels with distance. The test does not measure detail on every asset.

The independent floor-plan check sampled 384 tower layouts with 1,824 reachable suite windows and 1,536 shop layouts. [The screenshots](../Previews/AcrossVey.jpg) come from the Windows executable with scripted player actions. The check runs without taking over the player's save files.
