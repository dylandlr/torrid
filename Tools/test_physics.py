"""Run the rig physics self-test and the service rig checks.

python -B Tools/test_physics.py                       editor executable, -PhysicsCheck only
python -B Tools/test_physics.py --standalone Builds/AshStairs/Windows
python -B Tools/test_physics.py --service             also run test_service.py and check its rig lines
python -B Tools/test_physics.py --offline             the Python port of the self-test, no Unreal needed

-PhysicsCheck (UTidePhysics::SelfTest) simulates every profile in Config/TidePhysics.json
for four minutes at 30, 60 and 144 Hz through scripted starts, stops, turns and work
cycles, and fails if any state goes non-finite, the mount passes its limit, the boiler
leaves its range, the valve never opens or the puff budget is exceeded. It needs no
content, so it also runs on a fresh checkout without the runtime archives.
"""
from pathlib import Path
import argparse
import json
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(r'C:\Program Files\Epic Games\UE_5.9')


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def profiles():
    data = json.loads((ROOT / 'Config/TidePhysics.json').read_text(encoding='utf-8'))
    check(data.get('version') == 1 and data.get('profiles'), 'Config/TidePhysics.json is not version 1 or has no profiles')
    names = [p['model'] for p in data['profiles']]
    check(len(set(names)) == len(names), ('duplicate profile', names))
    for p in data['profiles']:
        boiler = p.get('boiler', {})
        check(boiler.get('burstTo', 1.4) < boiler.get('burstAt', 3.0), ('burstTo must stay below burstAt', p['model']))
        for port in p.get('ports', []):
            check(port['kind'] in ('vent', 'exhaust', 'burst', 'drip'), ('unknown port kind', p['model'], port))
            check(len(port.get('at', [0, 0, 0])) == 3 and len(port.get('dir', [0, 0, 1])) == 3, ('port needs xyz', p['model'], port))
    return names


def self_test(standalone):
    names = profiles()
    log = ROOT / 'Saved/Logs/PhysicsCheck.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    if standalone:
        exe = standalone / 'Torrid.exe'
        args = [str(exe), '-UserDir=' + str(ROOT / 'Saved/PhysicsCheck')]
    else:
        exe = ENGINE / 'Engine/Binaries/Win64/UnrealEditor.exe'
        args = [str(exe), str(ROOT / 'Torrid.uproject'), '-game']
    args += ['-PhysicsCheck', '-NullRHI', '-NoSound', '-unattended', '-NoSplash', '-NoP4', '-NoLiveCoding',
             '-NoScreenMessages', '-NoSteam', '-Abslog=' + str(log)]
    start = time.time()
    flags = dict(creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) if sys.platform == 'win32' else {}
    result = subprocess.run(args, cwd=str(ROOT), timeout=300, **flags)
    check(log.is_file() and log.stat().st_mtime >= start - 1, 'No fresh PhysicsCheck log')
    text = log.read_text(errors='replace')
    errors = [line for line in text.splitlines() if 'TORRID PHYSICS' in line and ('failed' in line or 'never' in line or 'FAIL' in line)]
    check('TORRID PHYSICS pass' in text and not errors, ('self-test failed', result.returncode, errors[:8], log))
    rows = re.findall(r'TORRID PHYSICS (\S+) (\d+) Hz pitch<=([\d.]+) roll<=([\d.]+) pressure ([\d.]+)\.\.([\d.]+) bursts=(\d+) strokes=(\d+) drips=(\d+) puffs<=(\d+)', text)
    seen = {(model, int(hz)) for model, hz, *_ in rows}
    check(seen == {(n, hz) for n in names for hz in (30, 60, 144)}, ('missing rate rows', sorted(seen)))
    for model, hz, pitch, roll, lo, hi, bursts, strokes, drips, puffs in rows:
        print(f'{model:14s} {hz:>3s} Hz  tilt <= {pitch}/{roll} deg  pressure {lo}..{hi}  bursts {bursts}  strokes {strokes}  drips {drips}  puffs <= {puffs}')
    print('PASS', len(rows), 'profile runs')


def service(standalone):
    cmd = [sys.executable, '-B', str(ROOT / 'Tools/test_service.py')]
    if standalone:
        cmd += ['--standalone', str(standalone)]
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    text = (ROOT / 'Saved/Logs/ServiceCheck.log').read_text(errors='replace')
    rigs = re.findall(r'VEY service rig (\d+) (\d+) (\S+) pressure=([\d.]+) temp=([\d.]+) pitch=(-?[\d.]+) roll=(-?[\d.]+)', text)
    check(rigs, 'The service check logged no rig lines. Is Config/TidePhysics.json staged?')
    check(all(0 <= float(p) <= 4.5 and 0 <= float(t) <= 1 for *_, p, t, _, _ in rigs), 'rig state out of range')
    kinds = {int(k) for _, k, *_ in rigs}
    check(kinds == {0, 1, 2, 3}, ('not every automaton carried a rig', sorted(kinds)))
    print('PASS', len(rigs), 'service rigs reported with pressure and tilt in range')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--standalone', type=Path, help='packaged build folder holding Torrid.exe')
    parser.add_argument('--service', action='store_true', help='also run the service route check and read its rig lines')
    parser.add_argument('--offline', action='store_true', help='run Tools/physics_model.py only (no Unreal)')
    opts = parser.parse_args()
    if opts.offline:
        profiles()
        sys.path.insert(0, str(ROOT / 'Tools'))
        import physics_model
        check(physics_model.self_test(ROOT / 'Config/TidePhysics.json'), 'offline model failed')
        return
    stage = opts.standalone.resolve() if opts.standalone else None
    self_test(stage)
    if opts.service:
        service(stage)


if __name__ == '__main__':
    main()
