"""Exercise the local Windows watcher in a temporary isolated project, with no engine or service calls."""
import os,sys,subprocess,json,tempfile,time,shutil
from pathlib import Path
from PIL import Image
import studio

def wait(test,seconds=8):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if test():return
        time.sleep(.18)
    raise TimeoutError(test)

def main():
    with tempfile.TemporaryDirectory(dir=studio.S) as root:
        R=Path(root);tools=R/'Tools';tools.mkdir()
        app=tools/'studio.py'
        shutil.copyfile(studio.__file__,app)
        def cli(*args,spawn=False):
            cmd=[sys.executable,'-B',str(app),*args]
            if spawn:return subprocess.Popen(cmd)
            return subprocess.run(cmd,timeout=5,check=True,capture_output=True,text=True).stdout
        def read():
            s=(R/'Previews/Studio/feed.js').read_text()
            return json.loads(s[len('window.renderDesk('):-2])
        def start():
            p=cli('watch',spawn=True)
            wait(lambda:(R/'Previews/Studio/feed.js').exists())
            return p
        def stop(p):
            cli('stop')
            assert p.wait(timeout=6)==0
        p=start()
        try:
            assert 'already active' in cli('watch')
            frames=R/'Saved/Studio/frames/Blender';frames.mkdir(exist_ok=True)
            f=frames/'render.png';f.write_bytes(b'incomplete frame')
            time.sleep(2.6)
            assert not read()['events']
            Image.new('RGB',(4,4),'tan').save(f)
            wait(lambda:len(read()['events'])==1)
            before=read()['events'][0]
            assert before['file']=='../../Saved/Studio/frames/Blender/render.png'
            cli('job','Blender','Done','Finished','done','10','10')
            wait(lambda:read()['jobs']['Blender']['state']=='done')
            stop(p)
            t=read()['ts']
            time.sleep(1.2);assert read()['ts']==t
            p=start()
            wait(lambda:read()['ts']>t)
            time.sleep(2.3)
            assert read()['events']==[before]
            Image.new('RGB',(5,5),'grey').save(frames/'next.png')
            wait(lambda:len(read()['events'])==2)
            assert read()['events'][1]==before
            print('PASS partial file, duplicate watcher, stable frame, progress, stop and restart, history, next render')
        finally:
            if p.poll() is None:stop(p)
if __name__=='__main__':main()

