"""End-to-end test for the public hand release. Uses a fresh temporary checkout."""
import sys,shutil,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def test():
    with tempfile.TemporaryDirectory(prefix='torrid-hand-') as folder:
        root=Path(folder).resolve()
        (root/'Tools').mkdir()
        for n in ('Tools/restore_runtime.py','Tools/png_public.py','Assets.json'):
            shutil.copyfile(R/n,root/n)
        args=[sys.executable,'-B','Tools/restore_runtime.py','--hand-only']
        subprocess.run(args,cwd=root,check=True)
        subprocess.run(args+['--verify'],cwd=root,check=True)
        hand=root/'Art/References/HandR'
        dest=hand/'Studio.png'
        for edit in ((hand/'Palm.png').read_bytes(),b'incomplete local edit'):
            dest.write_bytes(edit)
            proc=subprocess.run(args,cwd=root,capture_output=True,text=True)
            assert proc.returncode!=0 and 'Local edits preserved' in proc.stderr,proc.stderr[-240:]
            assert dest.read_bytes()==edit
        print('Public restore passed. Valid and incomplete local edits preserved.')
if __name__=='__main__':test()
