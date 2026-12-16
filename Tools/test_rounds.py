"""No-input crowd regression for the Six Wards. Run python -B Tools/test_rounds.py.

Mirrors SampleRound and AdvanceRounds in Rounds.cpp for 240 seconds after
entering the city, with the player standing at the lift. Distances are between
ground pivots, so brief contact between loose clothing or props is untested.
Pass --stress to check twenty minutes of route drift.
Only NumPy and the shipped JSON are needed. No files are generated.
"""
from pathlib import Path
import argparse
import json
import math

import numpy as np

MODELS = Path(__file__).resolve().parents[1]/'Content'/'Models'
SECONDS = 240
# In centimetres along UE X (north) and Y (east), relative to the city origin.
VISITOR = np.array([-4700., 0.])


def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


def turn(a, b, alpha):
    return a + ((b-a+np.pi) % (2*np.pi)-np.pi)*alpha


def along(leg, travel):
    return np.stack([np.interp(travel, leg['dist'], dim) for dim in leg['xy'].T], axis=-1)


def heading(leg, travel):
    d = along(leg, travel+38.) - along(leg, travel-27.)
    return np.arctan2(d[..., 1], d[..., 0])


def prepare(people):
    """Rebuild the spline distances and collect all distinct work marks."""
    marks = {}
    assert len(people) == len({p['name'] for p in people}) == 22
    for index, person in enumerate(people):
        speed = person['speed']
        legs = person['legs']
        name = person['name']
        assert 60 <= speed <= 185 and len(legs) >= 2, name
        assert .7 <= person['scale'] <= 1.3 and person['travel'].strip(), name
        if index >= 16:
            assert len(legs) == 5 and len({leg['home'] for leg in legs if leg['home'] >= 0}) == 3, name
        seconds = 0.
        for leg, after in zip(legs, legs[1:]+legs[:1]):
            assert leg['path'][-1] == after['path'][0], f'Open route for {name}'
            points = np.array(leg['path'], dtype=float)[:, ::-1]*100
            dist = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
            assert np.isfinite(points).all() and dist[-1] >= 20 and leg['wait'] >= 1., name
            assert (abs(points) <= [4900., 3890.]).all() and -1 <= leg['home'] < 18, name
            assert np.all(np.diff(dist) > 0) and leg['work'].strip(), name
            ease = min(.78, .4*dist[-1]/speed)
            leg.update(xy=points, dist=dist, start=seconds, ease=ease, run=dist[-1]/speed+ease)
            seconds += leg['wait'] + leg['run']
            home = leg['home']
            if home >= 0:
                marks.setdefault(home, []).append((name, points[0]))
        person['period'] = seconds
    assert set(marks) == set(range(18))
    assert sum(len(p['legs']) for p in people[:16]) == 65
    assert sum(len(p['legs']) for p in people) == 95
    for home, stops in marks.items():
        for i, (name, place) in enumerate(stops):
            for other, target in stops[:i]:
                if np.linalg.norm(place-target) < .1:
                    raise AssertionError(f'{name} and {other} share work mark in ward{home:02} at {place[::-1]/100} m')


def sample(people, fps):
    frames = SECONDS*fps
    base = np.full((frames, len(people), 2), np.nan)
    yaw = np.full(base.shape[:2], np.nan)
    working = np.zeros_like(yaw, dtype=bool)
    dt = np.float32(1/fps)
    for i, person in enumerate(people):
        # RoundTimes advances once *before* the first sample. Preserve float
        # accumulation and wrap even though interpolation uses doubles.
        now, period = np.float32(person['lead']), np.float32(person['period'])
        times = np.empty(frames)
        for j in range(frames):
            now = (now+dt) % period
            times[j] = float(now) % person['period']
        speed = person['speed']
        for k, leg in enumerate(person['legs']):
            previous = person['legs'][k-1]
            elapsed = times-leg['start']
            hold = leg['wait']
            at = (elapsed >= 0) & (elapsed < hold)
            past = heading(previous, previous['dist'][-1])
            facing = turn(past, np.radians(leg['yaw']), smooth(0, .61, elapsed[at]))
            yaw[at, i] = turn(facing, heading(leg, 0.), 1-smooth(0, .53, hold-elapsed[at]))
            base[at, i] = leg['xy'][0]
            working[at, i] = True
            moving = (elapsed >= hold) & (elapsed < hold+leg['run'])
            t = elapsed[moving]-hold
            end, ease = leg['run']-t, leg['ease']
            travel = np.where(t < ease, .5*speed*t*t/ease,
                              np.where(end < ease, leg['dist'][-1]-.5*speed*end*end/ease,
                                       speed*(t-.5*ease)))
            base[moving, i] = along(leg, travel)
            yaw[moving, i] = heading(leg, travel)
    assert np.isfinite(base).all() and np.isfinite(yaw).all(), 'Invalid pose on a route'
    return base, yaw, working


def desired_offsets(base, yaw, first, second):
    """Use the same unshifted positions for both halves of every encounter."""
    right = np.stack((-np.sin(yaw), np.cos(yaw)), axis=-1)
    wanted = np.zeros_like(base)

    def repel(t, i, other, free, weight):
        delta = base[t, i]-other
        ease = 1.-smooth(38., 151., np.linalg.norm(delta, axis=1))
        side = right[t, i]
        lateral = (delta*side).sum(axis=1)
        amount = np.where(lateral < -2., -1., 1.)*ease*weight*np.maximum(0., free-abs(lateral))
        np.add.at(wanted, (t, i), side*amount[:, None])

    # Visit one pair at a time to avoid allocating a whole-crowd tensor
    # for the longer schedule-drift regression.
    nearby = {}
    for i, j in zip(first, second):
        gap = np.linalg.norm(base[:, i]-base[:, j], axis=1)
        t = np.flatnonzero(gap <= 156.)
        if len(t):
            repel(t, i, base[t, j], 74., .54)
            repel(t, j, base[t, i], 74., .54)
        for frame in np.flatnonzero(gap < 206.01):
            nearby.setdefault(frame, []).append((i,j))
    visitor = np.linalg.norm(base-VISITOR, axis=2)
    t, i = np.where(visitor <= 156.)
    repel(t, i, VISITOR, 85., 1.)
    wanted *= np.minimum(1., 78./np.maximum(1., np.linalg.norm(wanted, axis=2)))[..., None]
    return wanted, nearby, np.any(visitor < 133.01, axis=1)


def avoid_walls(start, offset, bounds):
    if np.max(np.abs(offset)) <= .0001:
        return offset
    end = start + offset
    x, y = np.minimum(start,end)
    u, v = np.maximum(start,end)
    candidates = (bounds[0]<u)&(bounds[1]<v)&(bounds[2]>x)&(bounds[3]>y)
    scale = 1.
    for j in np.flatnonzero(candidates):
        enter, leave = 0., scale
        for axis in range(2):
            if abs(offset[axis]) < 1.e-9:
                continue
            a = (bounds[axis,j]-start[axis])/offset[axis]
            b = (bounds[axis+2,j]-start[axis])/offset[axis]
            enter, leave = max(enter,min(a,b)), min(leave,max(a,b))
        if enter < leave:
            scale = max(0.,enter-.0001)
    return offset*scale


def separate(base, offset, bounds, pairs, visitor=VISITOR, talking=-1):
    def nudge(i, direction, amount):
        if i == talking or amount < .001:
            return 0.
        shift = avoid_walls(base[i]+offset[i], amount*direction, bounds)
        point = offset[i]+shift
        point *= min(1.,78./max(1.e-9,np.linalg.norm(point)))
        delta = avoid_walls(base[i],point,bounds)-offset[i]
        gain = delta @ direction
        if gain <= 0. or delta @ delta > (amount+.001)**2:
            return 0.
        offset[i] += delta
        return gain

    for _ in range(2):
        contact = False
        for i,j in pairs:
            delta = (base[i]+offset[i])-(base[j]+offset[j])
            gap = np.linalg.norm(delta)
            if gap >= 50.:
                continue
            contact = True
            axis = delta/gap if gap > .001 else np.array([0.,1.])
            need = 50.-gap
            left = need-nudge(i, axis, need*.5)
            extra = left-nudge(j, -axis, left)
            nudge(i, axis, extra)
        if visitor is not None:
            difference = base+offset-visitor
            for i in np.flatnonzero((difference*difference).sum(axis=1) < 55.**2):
                if i == talking:
                    continue
                contact = True
                gap = np.linalg.norm(difference[i])
                axis = difference[i]/gap if gap>.001 else np.array([0.,1.])
                nudge(i,axis,55.-gap)
        if not contact:
            break


def test_crowd_constraints():
    """Exercise contacts absent from the no-input schedule."""
    empty = np.empty((4, 0))
    wall = np.array([[-80., -80., -5., 80.]]).T
    pair = [(0, 1)]
    base = np.array([[0., 0.], [20., 0.]])
    offset = np.zeros_like(base)
    separate(base, offset, wall, pair, visitor=None)
    # One shoulder pinned against a door. The free walker takes the rest.
    assert -5. <= offset[0,0] < -4.9 and 24.9 < offset[1,0] < 25.1
    assert np.linalg.norm(np.diff(base+offset, axis=0)) >= 49.999
    offset.fill(0.)
    separate(base, offset, empty, pair, visitor=None, talking=0)
    assert np.allclose(offset, [[0.,0.],[30.,0.]])
    # Zero separation must have a deterministic fallback direction.
    offset.fill(0.)
    separate(np.zeros_like(base), offset, empty, pair, visitor=None)
    assert np.allclose(offset, [[0.,25.],[0.,-25.]])
    visitor = np.array([5., 0.])
    offset.fill(0.)
    separate(base, offset, empty, [], visitor, talking=1)
    assert np.allclose(offset, [[-50.,0.],[0.,0.]]) and np.array_equal(visitor,[5.,0.])
    offset.fill(0.)
    separate(base, offset, wall, [], visitor)
    assert -5. <= offset[0,0] < -4.9 and offset[1,0] == 40.
    # The midpoint and end of this segment both miss the corner.
    corner = np.array([[0., 0., 60., 60.]]).T
    step = avoid_walls(np.array([-10.,12.]), np.array([50.,-50.]), corner)
    assert 9.99 < step[0] < 10. and step[1] == -step[0]
    print('PASS door, speaker, coincident pivots, visitor and diagonal clipping.')


def check_paths(people, bounds):
    """Check entire polyline segments, including those between tick samples."""
    # Segment vs. box by the separating axis theorem. A separating axis is
    # one of the two wall axes or the normal to the segment.
    centre = (bounds[:2]+bounds[2:])*.5
    extent = (bounds[2:]-bounds[:2])*.5
    for person in people:
        for leg in person['legs']:
            a = leg['xy'][:-1]
            b = leg['xy'][1:]
            half = ((b-a)*.5).T[..., None]
            delta = ((a+b)*.5).T[..., None] - centre[:, None]
            overlap = (abs(delta) < extent[:, None]+abs(half)).all(axis=0)
            normal = abs(delta[0]*half[1]-delta[1]*half[0])
            reach = abs(half[1])*extent[0]+abs(half[0])*extent[1]
            assert not (overlap & (normal < reach)).any(), (person['name'], leg['work'])


def simulate(people, walls, fps):
    prepare(people)
    base, yaw, working = sample(people, fps)
    first, second = np.triu_indices(len(people), 1)
    wanted, nearby, near_visitor = desired_offsets(base, yaw, first, second)
    offset = np.zeros_like(base[0])
    positions = np.empty_like(base)
    # Streets.cpp adds 23 cm for the player. Rounds.cpp adds 13 cm for cargo.
    bounds = (np.array(walls)[:, [1, 0, 3, 2]]*100 + [-36., -36., 36., 36.]).T
    check_paths(people, bounds)
    for frame in range(len(base)):
        delta = wanted[frame]-offset
        distance = np.linalg.norm(delta, axis=1)
        offset += delta*np.minimum(1., (152./fps)/np.maximum(1.e-10, distance))[:, None]
        for i in np.flatnonzero((abs(offset) > .0001).any(axis=1)):
            offset[i] = avoid_walls(base[frame, i], offset[i], bounds)
        # No pair can close more than twice the 78 cm offset limit.
        active = nearby.get(frame)
        if active or near_visitor[frame]:
            separate(base[frame], offset, bounds, active or [], VISITOR if near_visitor[frame] else None)
        positions[frame] = base[frame]+offset

    shift = positions-base
    assert np.linalg.norm(shift, axis=2).max() <= 78.0001
    # The complete unshifted routes were tested above. Test every additional
    # ground position introduced by avoidance or contact resolution.
    displaced = positions[(abs(shift) > .0001).any(axis=2)]
    for x, y, u, v in bounds.T:
        hits = ((displaced[:, 0] > x) & (displaced[:, 1] > y) &
                (displaced[:, 0] < u) & (displaced[:, 1] < v))
        assert not hits.any(), ('Wall contact', displaced[hits][0])

    def describe(t, p):
        a, b = people[first[p]]['name'], people[second[p]]['name']
        east, north = positions[t, first[p], ::-1]/100
        gap = np.linalg.norm(positions[t, first[p]]-positions[t, second[p]])
        return (f'{a} and {b} at {(t+1)/fps:.3f}s near E{east:.2f} N{north:.2f}, '
                f'{gap:.2f} cm apart')

    # Keep peak memory bounded for the high-rate 20 minute test by evaluating
    # one pair at a time. Report critical overlap before minor contacts.
    nearest, stationary = math.inf, math.inf
    for p, (i, j) in enumerate(zip(first, second)):
        gaps = np.linalg.norm(positions[:, i]-positions[:, j], axis=1)
        assert np.isfinite(gaps).all()
        t = gaps.argmin()
        if gaps[t] < nearest:
            nearest, encounter = gaps[t], (t, p)
        stationary = min(stationary, gaps[working[:, i] & working[:, j]].min(initial=math.inf))
        if gaps[t] < 25.:
            raise AssertionError('Overlapping bodies. '+describe(t, p))
        if gaps[t] < 45.:
            runs = np.flatnonzero(np.diff(np.r_[False, gaps < 45., False])).reshape(-1, 2)
            for start, end in runs:
                if end-start >= math.ceil(.25*fps):
                    t = start + gaps[start:end].argmin()
                    raise AssertionError(f'Close for {(end-start)/fps:.2f}s. '+describe(t, p))
    assert nearest >= 49.99, 'Residual contact. '+describe(*encounter)
    print(f'PASS 22 residents, 95 stops, 18 interiors, {SECONDS}s at {fps} Hz.')
    print(f'{len(displaced)} shifted positions checked against {len(walls)} walls.')
    print(f'Closest encounter was {describe(*encounter)}.')
    print(f'Closest stationary pair was {stationary:.2f} cm apart.')


def test_rounds(fps=30):
    doc = json.loads((MODELS/'Rounds.json').read_text(encoding='utf-8-sig'))
    city = json.loads((MODELS/'Streets.json').read_text(encoding='utf-8-sig'))
    assert doc['version'] == 1
    simulate(doc['rounds'], city['walls'], fps)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fps', type=int, default=30, help='fixed simulation rate (default 30)')
    parser.add_argument('--stress', action='store_true', help='20 minutes to cover phase drift')
    args = parser.parse_args()
    if not 17 <= args.fps <= 120:
        parser.error('Use 17 to 120 Hz to stay within Tide.cpp tick limits and a modest memory budget.')
    if args.stress:
        SECONDS = 1200
    test_crowd_constraints()
    test_rounds(args.fps)
