"""Offline narrative prototype. All state lives in this process."""
import argparse
from itertools import combinations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RULINGS = ("White Linen", "A River for an Hour", "Soundings", "Rain in the Kitchens",
           "The Long Watch", "Another Childhood", "A Pear in Winter")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def records():
    rows = [line.strip("|").split("|") for line in
            (HERE / "World.md").read_text(encoding="utf-8-sig").splitlines()
            if line.startswith("|")]
    header = [s.strip() for s in rows[0]]
    result = {}
    for row in rows[2:]:
        cells = [s.strip() for s in row]
        require(len(cells) == len(header) == 5 and all(cells), cells)
        key = cells[0]
        require(key.isidentifier() and key not in result, key)
        result[key] = dict(zip(header, cells))
    return result


# Record, player action, observation. No author-only text goes to the player.
SCENES = {
    "wall": ("Net Wharf · Climb the laundry roof",
             "The fountain on the hill stutters each time the tap coughs. You tie a strip of lace to each gauge. Both lift together."),
    "relief": ("Bell Street · Take a rubbing of a paid bill",
               "The raised letters come up backwards. You hold them to a barber’s mirror. CONTROL OF MAIN AND ALL DEPENDENT VALVES TRANSFERS TO THE OFFICE OF THE PRESIDENT."),
    "throat": ("The Aquarium · Warm the surgeon’s glass with your hands",
               "A jaw ring floats in the glass. You squeeze the rubber bulb. One knock. As your fingers warm the rim, a second knock comes from inside. A scar clouds the ring."),
    "brass": ("Under the wall · Stop the cicada and listen",
              "The key stops between your nails. The main still knocks twice. A window in the regulator shows a ring of cartilage tightening on the second stroke."),
    "order": ("City Hall · Unfold the carbon beneath the drill order",
              "Rinn’s signature runs through both sheets. The second assigns factory beds and orders the clearance of Net Wharf today. The rupture report is still blank."),
    "census": ("Saffron Market · Help Dita pair the bed tickets",
               "Two shifts share each bunk. Dita lays out the tickets by street. On the back of the last is a signed instruction from Rinn to clear Net Wharf at the test whistle and admit only factory hands."),
    "cable": ("Lift house · Pull the slack with Sef",
              "The brake lifts a finger’s breadth. Sef puts his boot against the wheel. ‘I can give you a hand valve. You’ll be carrying people down those stairs all night.’"),
    "stool": ("Tap queue · Mend the stool keeper’s split seat",
              "Under three household marks you find a lift diagram. The seat was cut from a service door. One cable runs from the hand valve to the brake. The keeper points to the stairs. ‘We carried them up for a week last time.’"),
    "shoal": ("Deep Water Gallery · Watch the fish through a pump cycle",
              "The whole shoal faces the inlet. A moment later the needle moves. The attendant says they knew. Both clocks wind on the same spring."),
}
# Any one observation in each group will do.
GATES = {
    "leave": (),
    "publish": ({"order", "census"}, {"relief", "wall"}),
    "splice": ({"throat", "brass"}, {"cable", "stool"}),
    "share": ({"throat", "brass"}, {"order", "census"}, {"relief", "wall"}),
}
ENDS = {
    "leave": ("Walk to the Exchange now. The scheduled test goes ahead.",
              "A porter leads a family to the train. The mother carries a wet dress in her arms. The factory has issued one bed ticket."),
    "publish": ("Pin the evidence to the public board. The addresses will be visible.",
                "The clerk stays the clearance pending a hearing. A rent collector starts copying the addresses. Dita turns the bench round so she can see his face."),
    "splice": ("Give Sef the cable. Save the street’s supply and lose the lift.",
               "The tap keeps running through the whistle. A stretcher waits at the top of the stairs. Sef takes the heavy end. Above him a clerk goes on numbering doors."),
    "share": ("Send the mechanism and the clearance evidence to Mara. Give the ward a veto over closures, even during a rupture.",
              "Mara holds the second key. A burst at the ice shed takes three minutes to isolate while a runner finds her. The quay keeps its water. The ice train leaves half full."),
}


def options(seen):
    return {end for end, groups in GATES.items() if all(seen & group for group in groups)}


def resolve(seen, end):
    require(end in options(seen), "Insufficient evidence")
    return ENDS[end][1]


def carry(seen, end, ruling):
    require(ruling in RULINGS and end in options(seen), "Invalid handoff")
    return {} if ruling == "Another Childhood" else dict(seen=sorted(seen), decision=end)


def check(data):
    companion = (HERE.parent / "Vey.md").read_text(encoding="utf-8-sig")
    book = (HERE / "README.md").read_text(encoding="utf-8-sig")
    nodes = json.loads((ROOT / "Content/Story/story.json").read_text(encoding="utf-8-sig"))["nodes"]
    require({"origin", "sef", "mara", "lens", "orrery", "watch"} <= nodes.keys(), "Story anchors moved")
    for name in RULINGS:
        require("### " + name in companion and "| " + name + " |" in book, name)
    require(SCENES.keys() <= data.keys() and GATES.keys() == ENDS.keys(), "Missing record or outcome")
    for groups in GATES.values():
        for group in groups:
            require(group and group <= SCENES.keys(), group)
    states = transfers = 0
    minimal = {end: [] for end in ENDS}
    for size in range(len(SCENES) + 1):
        for subset in combinations(SCENES, size):
            seen = set(subset)
            states += 1
            routes = options(seen)
            require("leave" in routes, "Trapped")
            for end in routes:
                require(resolve(seen, end).strip(), end)
                if not any(s <= seen for s in minimal[end]):
                    minimal[end].append(seen)
                for ruling in RULINGS:
                    saved = carry(seen, end, ruling)
                    require((not saved) == (ruling == "Another Childhood"), ruling)
                    transfers += 1
    for end, paths in minimal.items():
        require(paths and (end == "leave" or len(paths) >= 2 and all(paths)), end)
    require(options({"stool", "throat"}) == {"leave", "splice"}, "Stool route lost")
    require(options({"shoal", "throat"}) == {"leave"}, "Rumour unlocks intervention")
    require(options({"wall", "order"}) == {"leave", "publish"}, "Public proof changed")
    require(options({"cable", "brass"}) == {"leave", "splice"}, "Manual route changed")
    require("share" in options({"relief", "census", "throat"}), "Alternate route lost")
    print(len(data), "records,", states, "evidence sets,", transfers, "ruling handoffs")
    print("Minimal paths", {k: len(v) for k, v in minimal.items()})


def play():
    print("THE SECOND THROAT\nNet Wharf · Morning of the sale")
    print("A woman boils a wedding dress in the street. The tap coughs. So does a fountain across the wall. At the evening whistle the engineers will try again. A notice offers a second shutoff key to any hospital that can prove a danger to its patients.")
    seen = set()
    while True:
        actions = {k: v for k, v in SCENES.items() if k not in seen}
        actions.update({k: v for k, v in ENDS.items() if k in options(seen)})
        for i, (key, (label, _)) in enumerate(actions.items(), 1):
            print(i, "[DECIDE]" if key in ENDS else "", label)
        try:
            pick = input("> ").strip()
        except EOFError:
            return
        if pick not in map(str, range(1, len(actions) + 1)):
            continue
        key = list(actions)[int(pick) - 1]
        if key in ENDS:
            print("\nEvening at the tap\n" + resolve(seen, key))
            print("The Exchange bell sounds. Your summons still bears a child’s hand.")
            return
        seen.add(key)
        print("\n" + SCENES[key][1] + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--brief")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = records()
    if args.check:
        check(data)
    elif args.brief:
        if args.brief not in data:
            parser.error("Choose " + ", ".join(data))
        for label, value in data[args.brief].items():
            print(label, "·", value)
    else:
        play()

