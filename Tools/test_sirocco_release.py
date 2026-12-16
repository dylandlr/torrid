"""Validate the Windows city handoff against the staged files and art register.
Run after ash_release.py --smoke and the editor/Windows prop comparisons.
The studio review is allowed to contain source art. The game is self-contained.
"""
from pathlib import Path
from zipfile import ZipFile
import hashlib, json, re

root = Path(__file__).resolve().parents[1]
stage = root / 'Builds/AshStairs/Windows'
archive = root / 'Builds/Torrid-Ash-Stairs-Windows.zip'
receipt = archive.with_suffix('.sha256').read_text().split()
with archive.open('rb') as f:
    assert receipt == [hashlib.file_digest(f, 'sha256').hexdigest(), archive.name]

with ZipFile(archive) as z:
    names = set(z.namelist())
    assert len(names) == len(z.infolist())
    for entry in z.infolist():
        relative = entry.filename.removeprefix('Torrid/')
        local = (stage / relative).resolve()
        assert entry.filename.startswith('Torrid/') and local.is_relative_to(stage.resolve())
        assert local.stat().st_size == entry.file_size, relative
        if local.suffix.lower() in ('.txt','.html','.md','.cmd'):
            data = z.read(entry)
            assert data == local.read_bytes(), relative
            data = data.lower()
            assert not any(key in data for key in
                           (b'fal_sk_', b'fal_key=', b'v3b.fal.media', b'/receipts.json')), relative
    for item in ('StormFlight.html', 'Gallery/City/Plate.png', 'Gallery/City/Dock.png', 'Districts.html', 'Five Readings.html', 'Play Ash Stairs.cmd'):
        assert z.read('Torrid/' + item) == (stage / item).read_bytes(), item
    for item in ('Copper.mp4','Frontage.png','Ornament.png','Font.png','Shop.png','Registry.png','Coach.png'):
        assert z.read('Torrid/Gallery/Copper/'+item)==(root/'Previews/Copper'/item).read_bytes()
    assert z.read('Torrid/Gallery/City/Foundry.mp4') == (root/'Previews/Foundry/Foundry.mp4').read_bytes()
    for name in ('Walk.mp4', 'Meetings.mp4', 'Flight.mp4', 'Clockwork.mp4', 'Service.mp4'):
        assert z.read('Torrid/Gallery/City/' + name) == (root / 'Previews/City' / name).read_bytes()
    # Extracted tests refresh studio screenshots with live pedestrians. Compare
    # the archived gallery with its stage, not a different run of the city.
    public = z.read('Torrid/Districts.html').decode()
    studio = (root / 'Docs/Districts.html').read_text(encoding='utf-8')
    def rows(page):
        return json.loads(page.split('const rows=',1)[1].split(',el=id',1)[0])
    current, comparisons = rows(public), rows(studio)
    assert len(current) == 28 and len(comparisons) == 38
    assert current == [[n, f, None, d] for n,f,old,d in comparisons[:28]]
    assert '../Previews/' not in public and 'Sirocco/Before/' not in public
    for _, filename, _, _ in current:
        assert z.read('Torrid/Gallery/' + filename) == (stage / 'Gallery' / filename).read_bytes()
    print(f'{len(names)} files, {archive.stat().st_size:,} bytes packed, '
          f'{sum(i.file_size for i in z.infolist()):,} bytes extracted')
    print('PASS launcher, guides, current gallery and films')

for path in [root/'Docs/Sirocco.md', root/'Docs/Sirocco.html']:
    for a,b in re.findall(r'\]\((.*?)\)|(?:src|href)="([^"]*)"',path.read_text(encoding='utf-8-sig')):
        target = path.parent / (a or b).split('#')[0].replace('%20',' ')
        assert target.is_file(),target
    print('PASS source links',path.name)
for name in ('StageDustSurfaces','DustExtractProof'):
    log = root / ('Saved/Logs/' + name + '.log')
    raw = log.read_bytes()
    report = raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig')
    deltas = re.findall(r'(\w+) mean absolute RGB difference, .*?native to Windows ([0-9.]+)',report)
    assert len(set(k for k,v in deltas)) == 12
    peak, prop = max((float(v),k) for k,v in deltas)
    assert peak < 8 and 'Traceback' not in report
    print(f'PASS {name} maximum {peak:.3f} for {prop}')
print('Verified', receipt[0])
