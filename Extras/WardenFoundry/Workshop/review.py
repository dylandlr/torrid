"""Summarize two completed 4K Unreal runs and crop their actual frames for inspection."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('equipment_run')
    parser.add_argument('route_run')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'Review'
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 16)
    frames = {}
    checks = {}
    for label, marker in [(args.equipment_run, 'WARDEN_FOUNDRY PASS'),
                          (args.route_run, 'BK06_RESULT PASS Route')]:
        lines = (root / ('UE_Test_' + label + '.log')).read_text(encoding='utf-8-sig').splitlines()
        entries = [line.split('LogTemp: Display: ')[1] for line in lines if 'LogTemp: Display: ' in line]
        assert any(line.startswith(marker) for line in entries), label
        checks[label] = [line for line in entries if line.startswith(
            ('WARDEN_SENTRY ', marker, 'BK06_RELAY '))] + [
            next(line for line in reversed(entries) if line.startswith(prefix))
            for prefix in ('WARDEN_EQUIPMENT ', 'BK06_MATERIALS ')]
        files = sorted((root / label).glob('*.png'))
        assert files, label
        for p in files:
            with Image.open(p) as image:
                assert image.size == (3840, 2160), p
                image.verify()
            with p.open('rb') as f:
                frames[label + '/' + p.name] = file_digest(f, 'sha256').hexdigest()
    source = root / args.equipment_run
    shots = [('Field', 'Field helmet'), ('Sentry', 'Sentry carriage lowered'),
             ('Dock', 'Watch helmet and fixed viewport')]
    sheet = Image.new('RGB', (1620, 447), (30, 32, 32))
    for i, (name, label) in enumerate(shots):
        with Image.open(source / (name + '.png')) as image:
            crop = image.crop((1490, 120, 2360, 780)).resize((540, 410), Image.Resampling.LANCZOS)
            sheet.paste(crop, (540 * i, 0))
        ImageDraw.Draw(sheet).text((540 * i + 12, 417), label, fill='white', font=font)
    sheet.save(root / 'CarriageProof.jpg', quality=93)
    with Image.open(root / args.route_run / 'Play_0232.png') as image:
        image.thumbnail((1600, 900), Image.Resampling.LANCZOS)
        image.convert('RGB').save(root / 'WorksYard.jpg', quality=94)
    (root / 'Gameplay.json').write_text(json.dumps(dict(checks=checks, frames=frames), indent=2) + '\n')


if __name__ == '__main__':
    main()
