"""Create a portable copy of each packed Blender hand scene. Requires zstandard."""
from pathlib import Path
import re,zstandard,zipfile,json,hashlib
R=Path(__file__).resolve().parents[1]
out=R/'Saved/Publish/rill-1'
names=('Art/Player/Brine/RiggerHands.blend','Art/Rill/Ember/Hands.blend')
def pack():
    assert __debug__
    arc=out/'Torrid-Rill-Studio.zip'
    with zipfile.ZipFile(arc,'x') as z:
        for name in names:
            p=R/name
            data=zstandard.ZstdDecompressor().stream_reader(p.read_bytes()).read()
            # Only rewrite NUL-terminated fixed-size path fields in the release copy.
            def relative(m):
                source=m[0].decode()
                path='//'
                if source.lower().endswith('.png'):
                    target=Path(source).resolve().relative_to(R/'Art')
                    path+='../../'+target.as_posix()
                else:assert source.lower().endswith('documents')
                assert len(path.encode())<len(m[0])
                return path.encode().ljust(len(m[0]),b'\0')
            portable=re.sub(rb'(?i)[a-z]:[\\/]users[\\/][^\0]{1,300}(?=\0)',relative,data)
            assert len(portable)==len(data)
            for key in (b'users/',b'users\\',b'https://',b'fal_sk_',b'github_pat_',b'fal.media',b'x-amz-signature',b'-----begin private key'):
                assert key not in portable.lower()
            compressed=zstandard.ZstdCompressor(level=3).compress(portable)
            assert zstandard.ZstdDecompressor().decompress(compressed)==portable
            dest=out/'Portable'/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(compressed)
            z.writestr(zipfile.ZipInfo(name,(2026,1,1,0,0,0)),compressed)
    print(arc.name,arc.stat().st_size,hashlib.sha256(arc.read_bytes()).hexdigest())
if __name__=='__main__':pack()
