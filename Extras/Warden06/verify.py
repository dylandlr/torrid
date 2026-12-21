"""Read-only checker for the Warden 06 model release. Python 3.11+."""
from pathlib import Path, PurePosixPath
from struct import unpack
from zipfile import ZipFile
import hashlib, json, re, sys

def require(ok, message):
    if not ok:
        raise ValueError(message)

def manifest(text):
    result = {}
    for line in text.splitlines():
        digest, name = line.split('  ', 1)
        path = PurePosixPath(name)
        require(re.fullmatch(r'[a-f0-9]{64}', digest), 'Invalid SHA-256 digest')
        require(name and name not in result and '..' not in path.parts and not path.is_absolute()
                and '\\' not in name and ':' not in name, 'Invalid or duplicate member')
        result[name] = digest
    return result

def sha(reader):
    return hashlib.file_digest(reader, 'sha256').hexdigest()

def archive(p):
    with ZipFile(p) as z:
        expected = manifest(z.read('SHA256SUMS.txt').decode('utf8'))
        require(sorted(z.namelist()) == sorted([*expected, 'SHA256SUMS.txt']), 'Unexpected ZIP members')
        for name, digest in expected.items():
            with z.open(name) as member:
                require(sha(member) == digest, 'Damaged member '+name)
        if p.name == 'Warden06_Rig.zip':
            require(sum(v.endswith('.fbx') for v in expected) == 18, 'Missing FBX exports')
            require(sum(v.endswith('.blend') for v in expected) == 3, 'Missing Blender scenes')
        if p.name == 'Warden06_Unreal.zip':
            require(sum(v.endswith('.uasset') for v in expected) == 42, 'Missing native assets')

def model(p):
    with p.open('rb') as f:
        magic,version,size,n,kind = unpack('<4sIII4s',f.read(20))
        require((magic,version,size,kind)==(b'glTF',2,p.stat().st_size,b'JSON'), 'Bad GLB')
        data = json.loads(f.read(n))
        length,kind = unpack('<I4s',f.read(8))
        base=f.tell()
        require(kind==b'BIN\0' and length+base==size and len(data['buffers'])==1, 'Bad embedded data')
        require('uri' not in data['buffers'][0], 'Expected embedded buffer')
        require(len(data['skins'])==1 and len(data['skins'][0]['joints'])==61, 'Unexpected skeleton')
        require(len(data['meshes'])==51, 'Missing meshes')
        require([a['name'] for a in data['animations']]==['A_Idle','A_Walk','A_Drive','A_Vent','A_Signal'], 'Missing clip')
        total=0
        for m in data['meshes']:
            for prim in m['primitives']:
                require(prim.get('mode',4)==4 and {'JOINTS_0','WEIGHTS_0','TEXCOORD_0','NORMAL','TANGENT'}.issubset(prim['attributes']), 'Bad skin or topology')
                total+=data['accessors'][prim['indices']]['count']
        require(total==3*(325286 if 'Field' in p.name else 435326), 'Triangle count changed')
        size=4096 if '4K' in p.name else 2048
        require(len(data['images'])==6, 'Missing map')
        for img in data['images']:
            view=data['bufferViews'][img['bufferView']]
            f.seek(base+view.get('byteOffset',0))
            require(f.read(8)==b'\x89PNG\r\n\x1a\n', 'Expected PNG')
            f.read(8)
            require(unpack('>II',f.read(8))==(size,size), 'Map resolution changed')

def verify(folder, all_files=False, entries=None):
    table=manifest(Path(__file__).with_name('SHA256SUMS.txt').read_text('utf8'))
    missing=[]
    for name, digest in table.items():
        require(PurePosixPath(name).name==name,'Expected a flat directory')
        p=folder/name if entries is None else entries[name]
        if not p.is_file():
            missing.append(name)
            continue
        with p.open('rb') as f:
            require(sha(f)==digest,'Checksum mismatch for '+name)
        if name.endswith('.zip'):archive(p)
        if name.endswith('.glb'):model(p)
        print('OK',name,flush=True)
    if missing:print('Not present',', '.join(missing))
    require(len(missing)<len(table) and (not missing or not all_files),'Missing files')
    print(len(table)-len(missing),'of',len(table),'assets verified')

if __name__=='__main__':
    args=[v for v in sys.argv[1:] if v!='--all']
    if len(args)!=1:
        raise SystemExit('Usage: python verify.py DIRECTORY [--all]')
    verify(Path(args[0]).resolve(),'--all' in sys.argv)
