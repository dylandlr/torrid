"""Reflect Unreal's actual cook and staging counters in the local dashboard."""
import re,time,sys,json
import studio
from studio_streets import D
def watch(name):
    assert name.isalpha()
    file=D/(name+'Windows.log')
    old=None
    for _ in range(600):
        if not file.exists():time.sleep(2);continue
        buf=file.read_bytes()
        raw=buf.decode('utf-16' if buf.startswith(b'\xff\xfe') else 'utf-8-sig',errors='replace')
        counts=re.findall(r'Cooked packages (\d+) Packages Remain \d+ Total (\d+)',raw)
        if 'BUILD FAILED' in raw:
            studio.job('Review',name+' / package','The build needs review. See '+file.name,'failed')
            break
        if 'BUILD SUCCESSFUL' in raw:break
        if counts:
            done,total=map(int,counts[-1])
            staging='STAGE COMMAND STARTED' in raw
            if (done,total,staging)!=old:
                old=done,total,staging
                title='Writing Windows archives' if staging else 'Cooking for Windows'
                message='Writing assets and sound to the new installation.' if staging else f'Unreal processed {done:,} of {total:,} packages.'
                studio.job('Review',name+' / '+title,message,'running',done,total)
        time.sleep(2)
if __name__=='__main__':watch(sys.argv[1])
