"""Mix a minute of the city out of the finished bank, by the rules in SoundBank.inl and CitySound.inl, so it can be judged without the game.

python Tools/soundbank/scene.py BANK out.wav

It is a mock-up: steps, beds, ducking, far sounds and levels follow the game's numbers, distance and side are simple gains,
and the game's reverb is a short synthetic tail.
"""
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recipe as K  # noqa: E402

R, rng = 44100, np.random.default_rng(7)
bank = Path(sys.argv[1])
length = 78
dry, wet, bed = (np.zeros((length * R, 2)) for _ in range(3))
duck = np.ones(length * R)
last = {}


def read(n):
    with wave.open(str(bank / f'{n}.wav')) as w:
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2) / 32768


def take(n):
    many = len([p for p in bank.glob(f'{n}*.wav') if p.stem[len(n):].isdigit()])
    pick = [k for k in range(1, many + 1) if k not in last.get(n, ())[-(2 if many > 3 else 1):]] or [1]
    k = int(rng.choice(pick))
    last[n] = (*last.get(n, ()), k)
    return read(f'{n}{k}')


def shot(n, t, level=1., side=0., send=.1):
    y = take(n)
    f = rng.uniform(.97, 1.03)
    i = np.arange(0, len(y) - 1, f)
    y = np.stack([np.interp(i, np.arange(len(y)), y[:, c]) for c in (0, 1)], 1) * K.gain(n) * level * rng.uniform(.9, 1)
    y = y * [np.sqrt((1 - side) / 2) * 1.414, np.sqrt((1 + side) / 2) * 1.414]
    a = int(t * R)
    y = y[:length * R - a]
    dry[a:a + len(y)] += y
    wet[a:a + len(y)] += y * send
    if K.get('RANK', n) in ('Signal', 'Fight'):
        hold(t, t + min(len(y) / R, 3), .5)


def hold(a, b, g):
    t = np.arange(length * R) / R
    duck[:] = np.minimum(duck, 1 - (1 - g) * np.clip((t - a) / .18, 0, 1) * np.clip(1 - (t - b) / 1.6, 0, 1))


def air(n, a, b):
    y = read(n)
    t = np.arange(int(a * R), int(b * R))
    y = y[t % len(y)] * K.gain(n)
    f = np.clip((t / R - a) / 2.6, 0, 1) * np.clip((b - t / R) / 3.2, 0, 1)
    bed[t] += y * np.sin(f * np.pi / 2)[:, None]


count = 0


def walk(a, b, floor, run=False, send=.1):
    global count
    t, step = a, (.36 if run else .537)
    while t < b:
        own = floor + 'Run' if run else floor
        shot(own, t, send=send)
        shot('FO_CoatRun' if run else 'FO_Coat', t + .03, send=0)
        count += 1
        if count % 4 == 1:
            shot('FO_Buckle', t + .05, 1.2 if run else .8, send=0)
        if count % 7 == 3:
            shot('FO_Leather', t + .1, .8, send=0)
        t += step * rng.uniform(.97, 1.03)


air('AM_Street', 0, 25)
walk(2, 13, 'FT_Flag')
walk(13, 17, 'FT_Cobble')
for k in range(10):                                         # a Dryhand passes from the left to the right
    shot('DH_Step', 7 + k * .62, 1 - abs(k - 5) * .15, -1 + k * .2)
shot('DH_Hello', 9.6, 1.) if list(bank.glob('DH_Hello*.wav')) else None
shot('SP_BellFar', 3.5, .45, -.5, .5)
shot('SP_ShoutFar', 14, .45, .7, .4)
shot('OB_Tap', 17.6, .9, .1, .2)
air('AM_BackStreet', 23, 48)
air('DR_Deep', 23, 48)
walk(23.5, 33, 'FT_CobbleWet', send=.35)
shot('SP_DoorFar', 26, .5, -.8, .5)
shot('SP_PipeKnock', 30.5, .5, .5, .5)
shot('CI_Pass', 33, .8, .2, .3)
walk(37, 40.5, 'FT_Cobble', True, .35)
shot('BL_Draw', 40.6, send=.3)
for t, n in ((41.6, 'BL_Swing'), (41.75, 'BL_HitBrass'), (42.5, 'BL_Swing'), (42.66, 'BL_HitBrass'), (43.5, 'BL_SwingHeavy'), (43.72, 'DH_Hit'), (44.2, 'DH_Fall')):
    shot(n, t, send=.35)
shot('BL_Sheathe', 47.4, send=.3)
shot('OB_IronDoorOpen', 49, send=.4)
air('AM_Undercroft', 50, 64)
air('DR_Deep', 50, 64)
walk(53.5, 60, 'FT_CobbleWet', send=.6)
shot('PW_ListenIn', 60, send=.5)
shot('OB_ShopBell', 65, send=.2)
air('AM_TeaShop', 64.5, 78)
walk(66.5, 71, 'FT_Wood', send=.12)
shot('OB_Cup', 72, send=.1), shot('OB_Coin', 73, send=.1)

tail = rng.standard_normal((int(1.1 * R), 2)) * np.exp(-np.arange(int(1.1 * R)) / R * 5.5)[:, None]
tail[:int(.018 * R)] = 0
tail = np.apply_along_axis(lambda c: np.convolve(c, np.ones(6) / 6, 'same'), 0, tail)
tail /= np.sqrt((tail ** 2).sum(0))
room = np.stack([fftconvolve(wet[:, c], tail[:, c])[:length * R] for c in (0, 1)], 1)
mix = dry + room * 2 + bed * duck[:, None]
mix *= 10 ** (10 / 20)                                       # the game leaves room for guns and speech; a preview needn't
mix = np.tanh(mix * .9) / .9
mix *= min(1, .89 / np.abs(mix).max())
with wave.open(sys.argv[2], 'wb') as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(R)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('peak %.2f' % np.abs(mix).max())
