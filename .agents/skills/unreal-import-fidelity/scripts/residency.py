"""Audit a captured Unreal texture inventory against approved full-detail views."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

# One line per sampled use, so two components sharing a map count twice.
ROW = re.compile(r'(\S+) (?:(\S+) )?(\S+) ([1-9]\d*)x([1-9]\d*) (?:mips )?(\d+)/([1-9]\d*)'
                 r'(?: srgb ([01]) format (\d+))?')


def samples(record):
    if not isinstance(record, list) or not record:
        raise ValueError('Supply a nonempty list of texture samples')
    for line in record:
        match = ROW.fullmatch(line) if isinstance(line, str) else None
        if not match:
            raise ValueError(f'Invalid texture sample {line!r}')
        view, material, texture, w, h, loaded, total, srgb, fmt = match.groups()
        w, h, loaded, total = map(int, (w, h, loaded, total))
        if loaded > total or total > max(w, h).bit_length():
            raise ValueError(f'Impossible mip counts {line!r}')
        key = (view, material, texture, w, h, total, srgb, fmt)
        yield key, loaded


def audit(expected, observed):
    """Require identical inventory, channel settings and residency at the named views."""
    targets = Counter()
    actual = Counter()
    short = []
    for key, count in samples(expected):
        if count != key[5]:
            raise ValueError('The reference must specify the intended resident chain')
        targets[key] += 1
    for key, count in samples(observed):
        actual[key] += 1
        view, surface, name, w, h, total, _, _ = key
        if count < total:
            shift = total - count
            size = [max(1, w >> shift), max(1, h >> shift)] if count else None
            short.append(dict(view=view, surface=surface, texture=name,
                              loaded=count, levels=total, highestResident=size))

    def diff(a, b):
        return [dict(view=k[0], surface=k[1], texture=k[2], width=k[3], height=k[4],
                     levels=k[5], srgb=k[6], format=k[7], uses=n) for k, n in (a - b).items()]

    return dict(passed=targets == actual and not short, uses=sum(actual.values()),
                fullyResident=sum(actual.values())-len(short),
                textureNames=len({key[2] for key in actual}), views=len({key[0] for key in actual}),
                missing=diff(targets, actual), unexpected=diff(actual, targets), incomplete=short)


def read(path, entry):
    record = json.loads(Path(path).read_bytes())
    for key in entry.split('.') if entry else []:
        record = record[key]
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('approved')
    p.add_argument('candidate')
    p.add_argument('--approved-key', default='maps')
    p.add_argument('--candidate-key', default='maps')
    a = p.parse_args()
    report = audit(read(a.approved, a.approved_key), read(a.candidate, a.candidate_key))
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
