"""Bundle approved Warden assets, with project-relative package names and checksums."""
import hashlib
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
release = root / 'Review' / 'Release'
release.mkdir(exist_ok=True)


def bundle(name, members):
    assert members
    target = release / (name + '.zip')
    with ZipFile(target, 'w', compression=ZIP_DEFLATED, compresslevel=2) as archive:
        for source, path in sorted(members, key=lambda pair: pair[1]):
            assert source.is_file() and not source.is_symlink()
            archive.write(source, path)
    with ZipFile(target) as archive:
        assert archive.testzip() is None
    print(target.name, target.stat().st_size, flush=True)


if 'art' in sys.argv:
    files = []
    for folder in ['Source', 'Edition']:
        for source in (root / folder).rglob('*'):
            if source.suffix.lower() in {'.fbx', '.blend', '.png', '.glb', '.json'}:
                files.append((source, source.relative_to(root).as_posix()))
    bundle('WardenFoundry-Blender', files)
if 'unreal' in sys.argv:
    content = root.parents[1] / 'Content' / 'WardenFoundry'
    assert (content / 'SK_Warden06_Skeleton.uasset').exists()
    assert (content / 'FoundryInspection.umap').exists()
    files = [(p, 'Content/WardenFoundry/' + p.name) for p in content.iterdir()
             if p.suffix in {'.umap','.uasset','.uexp','.ubulk'}]
    bundle('WardenFoundry-Unreal', files)
if 'hash' in sys.argv:
    lines=[]
    for path in sorted(release.glob('WardenFoundry-*.zip')):
        with path.open('rb') as handle:
            digest=hashlib.file_digest(handle,'sha256').hexdigest()
        lines.append(digest+'  '+path.name)
    (release/'SHA256SUMS.txt').write_bytes(('\n'.join(lines)+'\n').encode('ascii'))
