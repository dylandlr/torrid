"""Check that the cicada's two steam muscle pairs can flap its wings.

Front view, millimetres. The springy back plate rests on the inner end of each
wing lever. The upright muscles pull the plate down, which lifts the wings. The
lengthwise muscles pull the ends of the plate together, which bows it up and
drives the wings down. The plate is taken as one circular arc of fixed length.
This checks movement only, not force, lift or steam use.

Run: python -B Tools/cicada/flap.py
"""
import math

ARM = 2.2          # wing hinge to the plate's push point
UP, DOWN = 42, 28  # wing angles above and below level, degrees
PLATE = 14.0       # length of the springy back plate, front to back
LOW = 0.8          # height of the plate's bow when pulled down
UPRIGHT = 10.5     # relaxed length of an upright muscle
LIMIT = .25        # a braided muscle shortens 20 to 30% in practice


def chord(rise):
    """Straight distance between the ends of a PLATE-long arc with this rise."""
    if rise <= 0:
        return PLATE
    low, high = 1e-6, math.pi          # half angle of the arc
    for _ in range(80):
        half = (low + high) / 2
        if PLATE / (2 * half) * (1 - math.cos(half)) < rise:
            low = half
        else:
            high = half
    return PLATE / half * math.sin(half)


def solve():
    travel = ARM * (math.sin(math.radians(UP)) + math.sin(math.radians(DOWN)))
    high = LOW + travel
    long_relaxed = chord(LOW)
    long_pull = long_relaxed - chord(high)
    return {"travel": travel, "low": LOW, "high": high,
            "upright": travel / UPRIGHT,
            "ends": long_pull, "lengthwise": long_pull / long_relaxed}


def wing(rise):
    """Wing angle, up positive, for a given rise of the plate."""
    top = LOW + ARM * math.sin(math.radians(UP))
    return math.degrees(math.asin((top - rise) / ARM))


if __name__ == "__main__":
    r = solve()
    print(f"back plate travel        {r['travel']:.2f} mm ({r['low']:.2f} to {r['high']:.2f} mm bow)")
    print(f"upright muscles shorten  {r['upright']:.1%}")
    print(f"plate ends close by      {r['ends']:.2f} mm")
    print(f"lengthwise muscles       {r['lengthwise']:.1%}")
    assert abs(wing(r["low"]) - UP) < 1e-6 and abs(wing(r["high"]) + DOWN) < 1e-6
    steps = [wing(r["low"] + r["travel"] * i / 100) for i in range(101)]
    assert all(a > b for a, b in zip(steps, steps[1:])), "wing must not reverse"
    for name in ("upright", "lengthwise"):
        ok = r[name] <= LIMIT
        print(f"{name}: {'within' if ok else 'OVER'} the {LIMIT:.0%} limit")
        assert ok
    print("wings", f"+{UP} to -{DOWN} degrees: ok")
