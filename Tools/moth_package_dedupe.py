"""Hard-link byte-identical files between two staged Windows builds to recover disk, deleting nothing.

python -B Tools/moth_package_dedupe.py <Edition> <AgainstEdition>
Files in Builds/<Edition>/Windows that match a file at the same relative path in Builds/<AgainstEdition>/Windows
by size and SHA-256 are replaced by an NTFS hard link to the older copy, as the Mercer package shares with Canopy.
Executables, saves and screenshots are left alone.
"""
import hashlib,os,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main(edition,against):
    new=R/'Builds'/edition/'Windows';old=R/'Builds'/against/'Windows'
    linked=saved=0;kept=[]
    for p in new.rglob('*'):
        if not p.is_file() or p.suffix.lower() in ('.exe','.cmd','.sav','.png','.txt','.html') or 'Saved' in p.parts:continue
        q=old/p.relative_to(new)
        if not q.is_file() or q.stat().st_size!=p.stat().st_size or q.stat().st_size<1024*1024:continue
        if os.stat(p).st_ino==os.stat(q).st_ino:continue
        if sha(p)!=sha(q):kept.append(p.name);continue
        tmp=p.with_name(p.name+'.linking')
        os.link(q,tmp);os.replace(tmp,p)
        linked+=1;saved+=q.stat().st_size
    print(f'linked {linked} files, {saved/1024**3:.2f} GiB shared with {against}; differing large files: {kept}')
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
