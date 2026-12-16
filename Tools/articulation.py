"""Bake TORRID's 50 Hz jaw, signed width, lip compression and tooth reveal.

Run python -B Tools/articulation.py after mastering the cast. Only numpy and
scipy are needed. A duration-constrained alignment of *approximate* mouth
gestures supplies weak priors to continuous acoustic curves. This is not a
phonetic transcript. All timing is relative to the untrimmed playback WAV.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.signal import resample_poly

CONTENT = Path(__file__).resolve().parents[1] / 'Content'
STORY = CONTENT / 'Story'
TARGET = STORY / 'articulation.json'
FPS = 50
SR = 14700  # exact 3:1 decimation of the game stereo masters
HOP = SR // FPS
MAX_STEP = np.array([.30, .46, .36, .34])  # per 20 ms sample

# A open, E front, O rounded, U central, W glide, S sizzle, F lip-teeth,
# M humming closure, B stopped closure, T other consonant, _ break.
COMMON = {
    'a':'U', 'an':'UT', 'as':'AS', 'and':'UTT', 'all':'OT', 'are':'AT',
    'the':'TU', 'to':'TO', 'of':'UF', 'that':'TAT', 'this':'TES', 'you':'WO',
    'your':'WOT', 'my':'MAE', 'i':'AE', 'it':'ET', 'me':'ME', 'is':'ES',
    'in':'ET', 'he':'TE', 'her':'TUT', 'his':'TES', 'have':'TAF', 'for':'FOT',
    'we':'WE', 'was':'WUS', 'with':'WET', 'be':'BE', 'one':'WUT', 'two':'TO',
    'they':'TE', 'no':'TO', 'do':'TO', 'by':'BAE', 'who':'TO', 'were':'WUT',
    'quay':'TE', 'quays':'TES', 'vey':'FE', 'mrs':'MESES', 'odo':'OTO',
    'said':'SET', 'what':'WUT', 'from':'FTUM', 'but':'BUT', 'so':'SO',
    'some':'SUM', 'there':'TET', 'their':'TET', 'come':'TUM', 'would':'WOT',
}
GROUPS = [
    ('ph','F'), ('mb$|mm?','M'), ('bb?|pp?','B'), ('ff?|v','F'),
    ('sh|ch|tion|ss?|z|c(?=[eiy])|j','S'), ('wh|w|qu','W'), ('th|ng|ck','T'),
    ('ee|ea|ei|ie|ay|ai|ey|e|i|y','E'), ('oo|ou|ow|oa|aw|au|o','O'),
    ('a','A'), ('u','U'), ('.','T')
]
PATTERN = re.compile('|'.join('('+k+')' for k, _ in GROUPS))
WEIGHT = dict(A=1.65, E=1.34, O=1.55, U=1.2, W=.8, S=1.25,
              F=.96, M=.97, B=.93, T=.84, _=0.)


def gestures(text):
    """Return coarticulated spelling hints with optional word/sentence breaks."""
    result = [('_', .62)]
    for word in re.findall(r"[a-z]+(?:'[a-z]+)*|[.,?!]+", text.lower().replace('’', "'")):
        if not word[0].isalpha():
            result[-1] = ('_', .9 if word == ',' else 2.)
            continue
        word = word.replace("'", '')
        hints = COMMON.get(word)
        if not hints:
            word = re.sub(r'(?<=[^aeiou])e(?=s?$)', '', word) if len(word) > 3 else word
            hints = ''.join(GROUPS[m.lastindex-1][1] for m in PATTERN.finditer(word))
            hints = re.sub(r'(.)\1+', r'\1', hints)
        result.extend((k, WEIGHT[k]) for k in hints)
        result.append(('_', 0.))
    result[-1] = ('_', .8)
    return result


def smoothstep(a, b, x):
    u = np.clip((x-a)/(b-a), 0., 1.)
    return u*u*(3.-2.*u)


def features(path):
    sr, pcm = wavfile.read(path)
    if sr != SR*3 or pcm.dtype != np.int16 or pcm.ndim != 2 or pcm.shape[1] != 2:
        raise ValueError(f'{path} needs mastering to 44100 Hz stereo PCM16')
    x = resample_poly(pcm.mean(axis=1)/32768., 1, 3)
    # Center analysis on frame times. Include a neutral sample at or after EOF.
    frames = (len(pcm)+3*HOP-1)//(3*HOP)+1
    window = np.hanning(2*HOP)
    clips = np.lib.stride_tricks.sliding_window_view(
        np.pad(x, (HOP, 2*HOP)), len(window))[::HOP][:frames]*window
    db = 10*np.log10(1.e-12+(clips**2).sum(axis=1)/(window**2).sum())
    power = np.abs(np.fft.rfft(clips, 1024))**2
    freq = np.fft.rfftfreq(1024, 1/SR)
    def band(low, high):
        return power[:, (freq >= low) & (freq < high)].sum(axis=1)+1.e-9

    # Upper and lower formant regions. Measure broad resonances with mild
    # pre-emphasis instead of following individual moving pitch harmonics.
    def center(low, high):
        take = (freq >= low) & (freq < high)
        f = freq[take]
        weights = np.sqrt(power[:, take])*f
        return (weights*f).sum(axis=1)/(weights.sum(axis=1)+1.e-9)

    ref = np.percentile(db, 90)
    live = smoothstep(max(-52., ref-37.), ref-19., db)
    loud = smoothstep(ref-24., ref+3., db)
    hiss = smoothstep(-17., 4., 10*np.log10(band(3400,7300)/band(90,3300)))
    low = smoothstep(-3., 15., 10*np.log10(band(85,430)/band(430,3000)))
    voiced = live*(1-hiss)
    clear = (voiced > .72) & (loud > .29)
    def scale(values):
        if clear.sum() < 5:
            return np.full(len(db), .5)
        lo, hi = np.percentile(values[clear], [9, 91])
        return np.clip((values-lo)/max(hi-lo, 15), 0, 1)

    opened = scale(center(245, 1040))
    front = scale(center(880, 2870))
    # Local valley before release, partly preserved even in a noisy take.
    future = np.maximum.reduce([np.pad(db[i:], (0,i), constant_values=-120)
                                for i in (1,2,3,4)])
    closure = smoothstep(5., 23., future-db)*smoothstep(ref-23., ref-7., future)
    nasal = low*(1-opened*.65)*voiced
    return db, live, loud, hiss, voiced, opened, front, closure, nasal


def align(hints, features):
    """Find a low-cost duration for each hint in order.

    The path can skip a silent letter, dwell on a vowel or stop at any word
    boundary. Local constraints limit how far a single ambiguous sound can
    pull its neighbours away from the observed speech.
    """
    db, live, loud, hiss, voice, opened, front, closure, nasal = features
    n = len(db)
    vowel = voice*(.7+.3*loud)
    quiet = 1-live
    costs = {
        '_':live,
        'B':1-np.maximum(closure, quiet*.69+nasal*.48),
        'M':1-np.maximum(nasal, .5*closure),
        'F':1-(hiss*.75+.25)*live,
        'S':1-hiss*live,
        'T':.36+.34*quiet+.19*loud,
        'W':1-voice*(1-front*.55),
        'O':1-vowel*(1-front*.52),
        'E':1-vowel*(.48+.35*front+.17*(1-opened)),
        'U':1-vowel*.83,
        'A':1-vowel*(.47+.53*opened),
    }
    integral = {k:np.r_[0., np.cumsum(v)] for k,v in costs.items()}
    scale = np.clip((.88*live.sum()+.12*n)/sum(w for k,w in hints if k!='_'), 1., 7.)
    previous = np.full(n+1, np.inf)
    previous[0] = 0.
    history = np.empty((len(hints), n+1), dtype=np.int16)
    ends = np.arange(n+1)
    spans = {}
    for i, (k, weight) in enumerate(hints):
        nominal = scale*weight
        if k == '_':
            duration = 80 if weight else 36
        else:
            duration = max(6, int(3*nominal)+1)
        if duration not in spans:
            length = np.arange(duration+1)[:, None]
            start = ends-length
            spans[duration] = length, np.maximum(start,0), np.where(start<0, np.inf, 0.)
        length, start, invalid = spans[duration]
        if k == '_':
            # Written punctuation can be read straight through. Unmarked
            # pauses are common where the casting tool joined phrases.
            penalty = .07*np.minimum(abs(length-nominal), 5)+.009*length
            if not weight:
                penalty = .31*(length>0)+.03*length
        else:
            penalty = .51*((length-nominal)/nominal)**2 + .54*(length==0)
        accum = integral[k]
        candidates = (previous-accum)[start]+invalid+penalty
        best = np.argmin(candidates, axis=0)
        history[i] = best
        previous = candidates[best, ends]+accum
    if not np.isfinite(previous[n]):
        raise ValueError('Audio exceeds the allowed line duration')
    aligned = np.empty(n, dtype='U1')
    for i in range(len(hints)-1, -1, -1):
        start = n-int(history[i,n])
        aligned[start:n] = hints[i][0]
        n = start
    assert n == 0
    return aligned


def pose(f, labels):
    _, live, loud, hiss, voiced, opened, front, closure, nasal = f
    def is_any(chars):
        return np.isin(labels, list(chars)).astype(float)
    def blur(x, width):
        return gaussian_filter1d(x, width, mode='constant')
    def lead(x):
        return np.r_[.28*x[:-1]+.72*x[1:], 0.]
    vowel = is_any('AEOU')
    round_lips = is_any('OW')
    spread = is_any('ES')
    teeth_hint = is_any('FS')
    closed = is_any('BM')
    # Put compression on the quiet side of a release. An M can retain a
    # strong low-frequency hum, whereas a P normally has little energy.
    evidence = np.maximum.reduce([nasal, closure, .72*(1-live)])
    press = closed*(.14+.86*evidence) + (1-closed)*(.38*nasal+.24*closure)
    seal = blur(press, 1.04)
    # Let level and F1-region resonance drive opening. Teeth and a pursed
    # vowel can be bright without calling for a large jaw movement.
    openness = .15+.39*loud+.27*opened+.1*vowel+.13*is_any('A')
    jaw = openness*(1-.66*hiss)*(1-.29*round_lips-.32*teeth_hint)
    jaw *= (1-.51*nasal)*(1-.6*closed)*live
    jaw = blur(lead(jaw), 1.16)*(1-.84*seal)
    # Rounding often leads the start of a sound. Keep it across brief dips.
    width = (.79*(front-.5)*voiced+.49*hiss*live
             +(.36*spread-.66*round_lips)*live)
    width = blur(lead(width), 1.57)*(1-.65*seal)
    teeth = (.73*hiss+.42*teeth_hint+.24*spread+.14*front)*live
    teeth = blur(lead(np.minimum(teeth,1.08)), 1.29)*(1-seal)
    # A short articulation can overlap the preceding frame but a sustained
    # rest must reset *every* channel, including lips and teeth.
    active = maximum_filter1d(live, 5, mode='constant')
    rest = smoothstep(.02, .67, active)
    curves = np.column_stack((jaw, width, seal, teeth))*rest[:,None]
    curves[[0,-1],:] = 0.
    # Attenuate the rare abrupt edge (e.g. initial plosive after a long
    # break). Two passes limit slope from either direction without extending
    # movement into the rests. Keeping the sign separate protects width.
    curves = np.clip(curves, [0,-1,0,0], 1.)
    ramp = np.arange(len(curves))[:,None]*MAX_STEP
    for values in (curves, curves[::-1]):
        upper = np.minimum.accumulate(np.maximum(values,0)-ramp, axis=0)+ramp
        lower = np.maximum.accumulate(np.minimum(values,0)+ramp, axis=0)-ramp
        values[:] = np.where(values > 0, upper, lower)
    return np.round(curves, 3)+0.


def check(key, f, data):
    db = f[0]
    assert data.shape == (len(db), 4), key
    assert np.isfinite(data).all() and np.all(data <= 1) and np.all(data >= [0,-1,0,0]), key
    assert not np.any(data[[0,-1]]), key
    assert np.all(abs(np.diff(data, axis=0)) <= MAX_STEP+1.e-6), key
    silence = maximum_filter1d(db, 5, mode='nearest') < -52
    assert not np.any(data[silence]), key
    assert data[:,0].max() > .32 and np.max(abs(data[:,1])) > .1, key
    return int(silence.sum())


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='validate existing bake without writing')
    parser.add_argument('--inspect', metavar='ID', nargs='+', help='preview first two seconds for named lines without writing')
    args = parser.parse_args()
    nodes = {}
    for name in ('story', 'quay', 'undercroft', 'neighbors', 'wards', 'waterfront'):
        nodes.update(json.loads((STORY/(name+'.json')).read_text(encoding='utf-8-sig'))['nodes'])
    files = {p.stem[3:]:p for p in sorted((CONTENT/'AudioSource').glob('VO_*.wav'))}
    if not files:
        raise FileNotFoundError('No mastered game voices')
    tracks = {}
    result = {'fps':FPS,'stride':4,'lines':tracks}
    if args.check:
        previous = json.loads(TARGET.read_text(encoding='utf-8'))
        assert previous['fps'] == FPS and previous['stride'] == 4 and files.keys() == previous['lines'].keys()
    stats = []
    rests = 0
    for key in args.inspect or files:
        text = nodes[key]['text']
        f = features(files[key])
        labels = align(gestures(text), f)
        data = pose(f, labels)
        rests += check(key, f, data)
        if args.inspect:
            print(key, text[:80])
            print('sec      dB hint   jaw   width   seal  teeth')
            for j,frame in enumerate(data[:100]):
                print(f'{j/FPS:5.2f} {f[0][j]:5.1f}   {labels[j]}   ', ' '.join(f'{v:5.2f}' for v in frame))
        if args.check:
            assert np.array_equal(previous['lines'][key], data.ravel()), key+' needs rebaking'
        tracks[key] = data.ravel().tolist()
        stats.append(data)
    if not (args.check or args.inspect):
        TARGET.write_text(json.dumps(result, ensure_ascii=False, separators=(',',':'), allow_nan=False)+'\n', encoding='utf-8')
    all_frames = np.concatenate(stats)
    print(f'{len(stats)} voices, {len(all_frames)} frames, {rests} confirmed silent frames.')
    print('jaw, width, seal, teeth at 1, 10, 50, 90, 99 percentiles')
    print(np.round(np.percentile(all_frames, [1,10,50,90,99], axis=0), 3))


if __name__ == '__main__':
    main()
