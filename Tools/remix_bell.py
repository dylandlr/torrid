from trailer import mix,OUTPUT_FILE,SAVED,executable
import subprocess
args,graph=mix()
tmp=SAVED/'Remixed.mp4'
subprocess.run([str(executable()),'-loglevel','error','-y','-i',str(OUTPUT_FILE),*args,'-filter_complex',graph,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000','-t','84','-movflags','+faststart',str(tmp)],check=True)
subprocess.run([str(executable()),'-v','error','-xerror','-i',str(tmp),'-f','null','-'],check=True)
tmp.replace(OUTPUT_FILE)
print('Trailer decoded successfully')
