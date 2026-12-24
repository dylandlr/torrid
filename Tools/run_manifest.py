"""Bind each evidence run to the commit and build it came from: Docs/Spindle/Logs/<Run>/run.json.

Standard library only; Windows first, and it also runs under Linux and macOS.

In a runner (Tools/moth_bench.py, Tools/spindle_capture.py):
    with run_manifest.Run('Tools/moth_bench.py',keep=['BenchMorning.log','BenchMorning.json']) as m:
        m.module(dll);m.launch(cmd);...;m.keep(log,'BenchMorning.log');m.wrote(docs/'BenchMorning.json')
The run's name comes from --run=<Name> on the runner's command line (default: <UTC stamp>-<short commit>).
A runner whose logs are evidence for the gate's game checks (Tools/market_day.py) also calls m.bind('editor'|'packaged'):
run.json then carries build, files (every game input with its git blob at the commit) and outputs (each kept file with
its git blob), the fields Tools/aaa_gate.py binds a run folder by.

Any other command (an import, a review export, an overlay run):
    python -B Tools/run_manifest.py run --run=<Name> [--keep=<file>[=<Name>]]... [--wrote=<file>]... -- <command...>

Builds (Tools/Build.ps1, Tools/BuildWorkshop.ps1, Tools/PackageInlay.ps1):
    python -B Tools/run_manifest.py begin             (prints a pending-stamp path)
    python -B Tools/run_manifest.py stamp <pending> <target> <config> <module>...
writes Saved/BuildStamps/<sha256 of module>.json, which a later run finds by the module's own digest.

The format is documented in Docs/Spindle.md ("Run records").
"""
import contextlib,datetime,hashlib,json,os,re,shutil,subprocess,sys,threading,time,uuid
from pathlib import Path
R=Path(__file__).resolve().parents[1]
LOGS=R/'Docs/Spindle/Logs'
STAMPS=R/'Saved/BuildStamps'
FORMAT=1
INTERVAL=5.  # seconds between process samples
NAME=re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
def rel(p):
    p=Path(p).resolve()
    return p.relative_to(R).as_posix() if p.is_relative_to(R) else str(p)
GAME=('Source/','Config/')  # the game's inputs, as the gate counts them: all of Source/ and Config/, and these files
GAME_FILES=('Torrid.uproject','Assets.json')
def blob(data):
    """Git's blob id of these bytes, as `git hash-object --no-filters` prints it."""
    return hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()
def game_inputs(commit):
    """{path: blob id} of every game input in the commit's tree, or None if git cannot list it."""
    out,error=git('ls-tree','-r','--full-tree',commit)
    if error:return None
    files={}
    for line in out.decode('utf-8','replace').splitlines():
        meta,_,path=line.partition('\t')
        if path.startswith(GAME) or path in GAME_FILES:files[path]=meta.split()[2]
    return files
def game_on_disk():
    """Every file under Source/ and Config/ on disk, tracked or not, and the two game files if present."""
    found={p.relative_to(R).as_posix() for d in GAME for p in (R/d).rglob('*') if p.is_file()}
    return sorted(found|{f for f in GAME_FILES if (R/f).is_file()})
def sha256(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    return h.hexdigest()
def git(*args):
    try:out=subprocess.run(['git','-C',str(R),*args],capture_output=True,timeout=120)
    except (OSError,subprocess.SubprocessError) as e:return None,str(e)
    return (out.stdout,None) if out.returncode==0 else (None,out.stderr.decode('utf-8','replace').strip()[:400])
def tree():
    """HEAD, and every path `git status --porcelain` lists (untracked files one by one; ignored files are not listed)."""
    head,error=git('rev-parse','HEAD')
    status,error2=git('status','--porcelain=v1','-z','--untracked-files=all')
    state=dict(commit=head.decode().strip() if head else None,dirty=None,dirtyPaths=None,dirtyOutsideDocs=None,diffSha256=None,diffOutsideDocsSha256=None)
    if error or error2:state['gitError']=error or error2
    if status is not None:
        paths,items=[],status.decode('utf-8','replace').split('\0')
        i=0
        while i<len(items):
            item=items[i];i+=1
            if not item:continue
            paths.append(item[3:])
            if item[0] in 'RC':i+=1  # the rename's source path follows
        state.update(dirty=bool(paths),dirtyPaths=sorted(paths),dirtyOutsideDocs=sorted(p for p in paths if not p.startswith('Docs/')))
        for key,spec in (('diffSha256',[]),('diffOutsideDocsSha256',['--','.',':(exclude)Docs'])):  # tracked changes only
            diff,_=git('diff','HEAD','--binary',*spec)
            if diff is not None:state[key]=hashlib.sha256(diff).hexdigest()
    return state
def engine(root=None):
    """The installed engine's Engine/Build/Build.version (UE_ROOT, else the default install)."""
    root=Path(root or os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    p=root/'Engine/Build/Build.version'
    try:v=json.loads(p.read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):return dict(root=str(root),version=None)
    return dict(root=str(root),version='%s.%s.%s-%s'%(v.get('MajorVersion'),v.get('MinorVersion'),v.get('PatchVersion'),v.get('Changelist')),branch=v.get('BranchName'),buildVersion=v)
def logged(text):
    """What a UE log says about the process that wrote it."""
    out={}
    for key,pattern in (('engineVersion',r'LogInit: Engine Version: (.+)'),('buildConfiguration',r'LogInit: Build Configuration: (\w+)'),
                        ('executable',r'LogInit: ExecutableName: (.+)'),('commandLine',r'LogInit: Command Line: (.*)')):
        m=re.search(pattern,text)
        if m:out[key]=m.group(1).strip()
    return out
def config_of(module):
    """UBT's file naming: no suffix is Development; otherwise <Name>-<Platform>-<Config>."""
    m=re.search(r'-Win64-(Debug|DebugGame|Test|Shipping)$',Path(module).stem)
    return m.group(1) if m else 'Development'

# ---------------------------------------------------------------- processes
# blender-mcp.exe is the Blender connector's helper (an idle stdio server), not Blender: round 13's Morning bench was
# marked contended by two of them alone. Blender itself, when that connector drives it, is blender.exe and still counts.
WATCH=re.compile(r'^(unrealeditor|torrid|blender(?!-mcp))',re.I)  # UnrealEditor.exe, UnrealEditor-Cmd.exe, any packaged Torrid.exe or Torrid-Win64-Shipping.exe, blender.exe, blender-launcher.exe
def processes():
    """([(pid, parent pid, image name)] for every process, method), or (None, method) if the table cannot be read."""
    if os.name=='nt':
        try:return toolhelp(),'toolhelp'
        except OSError:pass
        try:out=subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,text=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
        except (OSError,subprocess.SubprocessError):return None,'tasklist'
        rows=[]
        for line in out.stdout.splitlines():
            cells=[c.strip('"') for c in line.split('","')]
            if len(cells)>1 and cells[1].isdigit():rows.append((int(cells[1]),None,cells[0]))
        return rows or None,'tasklist'
    try:out=subprocess.run(['ps','-A','-o','pid=,ppid=,comm='],capture_output=True,text=True,timeout=30)
    except (OSError,subprocess.SubprocessError):return None,'ps'
    rows=[]
    for line in out.stdout.splitlines():
        cells=line.split(None,2)
        if len(cells)==3 and cells[0].isdigit() and cells[1].isdigit():rows.append((int(cells[0]),int(cells[1]),os.path.basename(cells[2])))
    return rows or None,'ps'
def toolhelp():
    import ctypes
    from ctypes import wintypes
    class ENTRY(ctypes.Structure):
        _fields_=[('dwSize',wintypes.DWORD),('cntUsage',wintypes.DWORD),('th32ProcessID',wintypes.DWORD),('th32DefaultHeapID',ctypes.c_size_t),
                  ('th32ModuleID',wintypes.DWORD),('cntThreads',wintypes.DWORD),('th32ParentProcessID',wintypes.DWORD),('pcPriClassBase',wintypes.LONG),
                  ('dwFlags',wintypes.DWORD),('szExeFile',wintypes.WCHAR*260)]
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateToolhelp32Snapshot.restype=wintypes.HANDLE;k.CreateToolhelp32Snapshot.argtypes=[wintypes.DWORD,wintypes.DWORD]
    k.Process32FirstW.argtypes=k.Process32NextW.argtypes=[wintypes.HANDLE,ctypes.POINTER(ENTRY)]
    k.Process32FirstW.restype=k.Process32NextW.restype=wintypes.BOOL
    k.CloseHandle.argtypes=[wintypes.HANDLE]
    snap=k.CreateToolhelp32Snapshot(2,0)  # TH32CS_SNAPPROCESS
    if snap is None or snap==ctypes.c_void_p(-1).value:raise OSError(ctypes.get_last_error(),'CreateToolhelp32Snapshot')
    rows=[]
    try:
        e=ENTRY();e.dwSize=ctypes.sizeof(ENTRY)
        ok=k.Process32FirstW(snap,ctypes.byref(e))
        while ok:
            rows.append((int(e.th32ProcessID),int(e.th32ParentProcessID),e.szExeFile))
            ok=k.Process32NextW(snap,ctypes.byref(e))
    finally:k.CloseHandle(snap)
    if not rows:raise OSError('empty process table')
    return rows
# A watched process that used less than IDLE_CPU seconds of CPU while the run watched it is idle, not contention: round 14's
# block test was marked contended by a stale UnrealEditor (one thread, 84 KB) left over from another folder hours before.
# Its CPU is read with GetProcessTimes (Windows) or /proc (elsewhere). A process whose CPU cannot be read, or that was
# seen in only one sample (so no change can be measured), still counts, and so does one first seen after the run began
# whose whole CPU since its start is IDLE_CPU or more.
IDLE_CPU=1.
def cpu_seconds(pid):
    """User plus kernel CPU seconds of pid so far, or None if it cannot be read."""
    if os.name=='nt':
        try:
            import ctypes
            from ctypes import wintypes
            k=ctypes.WinDLL('kernel32',use_last_error=True)
            k.OpenProcess.restype=wintypes.HANDLE;k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
            k.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4;k.GetProcessTimes.restype=wintypes.BOOL
            k.CloseHandle.argtypes=[wintypes.HANDLE]
            h=k.OpenProcess(0x1000,False,pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:return None
            try:
                t=[wintypes.FILETIME() for _ in range(4)]
                if not k.GetProcessTimes(h,*[ctypes.byref(x) for x in t]):return None
                return sum((x.dwHighDateTime<<32|x.dwLowDateTime) for x in t[2:])/1e7
            finally:k.CloseHandle(h)
        except (OSError,AttributeError,ValueError):return None
    try:
        with open(f'/proc/{pid}/stat') as f:cells=f.read().rsplit(')',1)[1].split()
        return (int(cells[11])+int(cells[12]))/os.sysconf('SC_CLK_TCK')
    except (OSError,ValueError,IndexError):return None
class Watch:
    """Sample the process table every INTERVAL seconds. A watched process (UnrealEditor*, Torrid* packaged games, blender*) counts as contention
    unless it descends from this Python process (the run's own editor or game, and anything they start), or it stayed idle
    (IDLE_CPU) for the whole run."""
    def __init__(self):
        self.me=os.getpid();self.ours={self.me};self.seen={};self.samples=0;self.failed=0;self.methods=set()
        self.stop=threading.Event();self.thread=threading.Thread(target=self.loop,daemon=True)
    def sample(self):
        rows,method=processes()
        self.methods.add(method)
        if rows is None:self.failed+=1;return
        self.samples+=1
        parent={pid:ppid for pid,ppid,_ in rows}
        for pid,_,name in rows:  # mark descendants of this process; once ours, always ours (the parent may exit first)
            chain,p=[],pid
            while p is not None and p not in self.ours and p not in chain and len(chain)<64:
                chain.append(p);p=parent.get(p)
            if p in self.ours:self.ours.update(chain)
        at=utc()
        for pid,_,name in rows:
            if WATCH.match(name or '') and pid not in self.ours:
                s=self.seen.setdefault(pid,dict(name=name,pid=pid,firstSeen=at,samples=0,atStart=self.samples==1,firstCpu=cpu_seconds(pid),lastCpu=None))
                s['lastSeen']=at;s['samples']+=1;s['lastCpu']=cpu_seconds(pid)
    def loop(self):
        while not self.stop.wait(INTERVAL):self.sample()
    def __enter__(self):self.sample();self.thread.start();return self
    def __exit__(self,*_):
        self.stop.set();self.thread.join(timeout=60);self.sample()
    @staticmethod
    def busy(s):
        """CPU seconds s used while watched, or None when that cannot be measured (counts as contention)."""
        if s['lastCpu'] is None or s['samples']<2:return None
        if not s['atStart']:return s['lastCpu']
        return None if s['firstCpu'] is None else s['lastCpu']-s['firstCpu']
    def record(self):
        others=[s for pid,s in sorted(self.seen.items()) if pid not in self.ours]
        for s in others:
            used=self.busy(s);s['cpuSeconds']=used;s['idle']=used is not None and used<IDLE_CPU
        busy=[s for s in others if not s['idle']]
        return dict(contended=bool(busy) if self.samples else None,others=others,idleCpuSeconds=IDLE_CPU,samples=self.samples,failedSamples=self.failed,
                    intervalSeconds=INTERVAL,methods=sorted(self.methods))

# ---------------------------------------------------------------- the run record
def run_name(argv):return next((a.split('=',1)[1] for a in argv if a.startswith('--run=')),None)
class Refused(RuntimeError):pass
class Run:
    def __init__(self,tool,keep=(),name=None,launched=True,argv=None):
        self.argv=list(sys.argv if argv is None else argv)
        self.tool=tool;self.planned=list(keep);self.launched=launched;self.watch=None;self.build=None
        self.state=tree()
        self.name=name or run_name(self.argv) or datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+(self.state['commit'] or 'nocommit')[:8]
        if not NAME.match(self.name):raise Refused(f'run name {self.name!r}: letters, digits, _ . - only')
        self.folder=LOGS/self.name
        self.inv=dict(tool=tool,command=[sys.executable]+self.argv,cwd=os.getcwd(),launched=launched,child=None,
                      commit=self.state['commit'],dirty=self.state['dirty'],dirtyPaths=self.state['dirtyPaths'],
                      dirtyOutsideDocs=self.state['dirtyOutsideDocs'],diffSha256=self.state['diffSha256'],diffOutsideDocsSha256=self.state['diffOutsideDocsSha256'],
                      config=None,engine=engine(),logged={},module=None,host=dict(platform=sys.platform,python=sys.version.split()[0]),
                      start=None,end=None,status='running',error=None,exitCode=None,contention=None,outputs=[])
        if 'gitError' in self.state:self.inv['gitError']=self.state['gitError']
        self.check()
    def existing(self):
        p=self.folder/'run.json'
        if not p.is_file():return None
        return json.loads(p.read_text(encoding='utf-8'))
    def check(self):
        """Refuse before anything runs: one commit per run folder, no unattested files, nothing overwritten."""
        if not self.state['commit']:raise Refused('no git commit: '+str(self.state.get('gitError')))
        old=self.existing()
        files={p.relative_to(self.folder).as_posix() for p in self.folder.rglob('*') if p.is_file()} if self.folder.is_dir() else set()
        files.discard('run.json')
        listed=set()
        if old:
            if old.get('format')!=FORMAT or old.get('commit')!=self.state['commit']:
                raise Refused(f'{rel(self.folder)} records commit {old.get("commit")}; HEAD is {self.state["commit"]}. Use a new --run name.')
            listed={o['file'] for i in old['invocations'] for o in i['outputs'] if o.get('file')}
        if files-listed:raise Refused(f'{rel(self.folder)} holds files no run.json lists: {sorted(files-listed)[:4]}. Use a new --run name.')
        clash=[n for n in self.planned if (self.folder/n).exists()]
        if clash:raise Refused(f'{rel(self.folder)} already holds {clash}. Use a new --run name.')
    def __enter__(self):
        self.inv['start']=utc();self.started=time.time()
        self.watch=Watch() if self.launched else None
        if self.watch:self.watch.__enter__()
        return self
    def bind(self,build):
        """Write the gate's binding fields (build, files, outputs) into run.json for this run: build is 'editor' or 'packaged'."""
        assert build in ('editor','packaged'),build
        self.build=build
        self.inv['build']=build
    def launch(self,cmd):
        """The child's command line, as launched."""
        self.inv['child']=[str(c) for c in cmd]
    def own(self,pid):
        """The child's process id: never contention, even where the process table has no parent ids."""
        if self.watch:self.watch.ours.add(pid)
    def module(self,path):
        """The project module the run executes (UnrealEditor-Torrid.dll or a packaged Torrid.exe), with any build stamps for its digest."""
        path=Path(path)
        digest=sha256(path)
        stamp=STAMPS/f'{digest}.json'
        builds=json.loads(stamp.read_text(encoding='utf-8'))['builds'] if stamp.is_file() else []
        commits=sorted({b['commit'] for b in builds if b.get('commit') and b.get('consistent')})
        configs=sorted({b['config'] for b in builds if b.get('config')})
        clean=sorted({b['commit'] for b in builds if b.get('commit') and b.get('consistent') and b.get('dirtyOutsideDocs')==[]})
        self.inv['module']=dict(path=rel(path),sha256=digest,bytes=path.stat().st_size,stamps=builds,builtFrom=commits,builtClean=clean,
            matchesHead=self.state['commit'] in commits,cleanAtHead=self.state['commit'] in clean,configFromName=config_of(path))
        self.inv['config']=configs[0] if len(configs)==1 else config_of(path)
        self.inv['configSource']='stamp' if len(configs)==1 else 'file name'
        return digest
    def keep(self,src,name=None,fresh=True):
        """Copy a log or record into the run folder and hash the copy. With fresh, a file last written before this
        invocation started (a log left by an earlier run) is listed as stale and not copied."""
        src=Path(src);name=name or src.name
        if not src.is_file():
            self.inv['outputs'].append(dict(file=None,source=rel(src),missing=True));return None
        if fresh and src.stat().st_mtime<self.started-2:
            self.inv['outputs'].append(dict(file=None,source=rel(src),stale=True,sha256=sha256(src)));return None
        self.folder.mkdir(parents=True,exist_ok=True)
        dest=self.folder/name
        if dest.exists():raise Refused(f'{rel(dest)} exists')
        shutil.copyfile(src,dest)
        if dest.suffix.lower() in ('.log','.txt'):
            text=dest.read_text(encoding='utf-8',errors='replace')
            for k,v in logged(text).items():self.inv['logged'].setdefault(k,v)
        self.inv['outputs'].append(dict(file=name,source=rel(src),sha256=sha256(dest),bytes=dest.stat().st_size))
        return dest
    @contextlib.contextmanager
    def keeping(self,src,name=None,fresh=True):
        """Keep src when the block ends, failed or not (put it inside the temporary folder's 'with' so it runs first)."""
        try:yield
        finally:self.keep(src,name,fresh)
    def wrote(self,path):
        """A file the run wrote elsewhere in the repository (Docs/Spindle/Bench*.json, stills), hashed as written."""
        path=Path(path)
        if path.is_file():self.inv['outputs'].append(dict(file=None,path=rel(path),sha256=sha256(path),bytes=path.stat().st_size))
        else:self.inv['outputs'].append(dict(file=None,path=rel(path),missing=True))
    def __exit__(self,kind,value,tb):
        if self.watch:self.watch.__exit__();self.inv['contention']=self.watch.record()
        else:self.inv['contention']=dict(contended=None,note='the game was not launched by this invocation')
        self.inv['end']=utc()
        self.inv['contended']=self.inv['contention']['contended']
        end=tree()
        self.inv['commitAtEnd']=end['commit']
        self.inv['dirtyOutsideDocsAtEnd']=end['dirtyOutsideDocs']
        if kind is None:
            if self.inv['status']=='running':self.inv['status']='ok'
        else:self.inv.update(status='failed',error=f'{kind.__name__}: {value}'[:600])
        self.save()
        return False
    def save(self):
        self.folder.mkdir(parents=True,exist_ok=True)
        record=self.existing() or dict(format=FORMAT,run=self.name,commit=self.state['commit'],invocations=[])
        if record['commit']!=self.state['commit']:raise Refused(f'{rel(self.folder)} changed commit during the run')
        record['invocations'].append(self.inv)
        record['dirty']=None if any(i['dirty'] is None for i in record['invocations']) else any(i['dirty'] for i in record['invocations'])
        record['contended']=None if any(i['contended'] is None and i['launched'] for i in record['invocations']) else any(i['contended'] for i in record['invocations'])
        if self.build:self.binding(record)
        tmp=self.folder/('.'+uuid.uuid4().hex+'.part')
        # LF on every platform, so the bytes committed are the bytes written (the gate compares git blob ids).
        with open(tmp,'w',encoding='utf-8',newline='\n') as f:f.write(json.dumps(record,indent=1)+'\n')
        for n in range(8):
            try:os.replace(tmp,self.folder/'run.json');break
            except PermissionError:time.sleep(.1)
        else:raise RuntimeError(self.folder/'run.json')
        print('run record',rel(self.folder/'run.json'),'commit',self.state['commit'][:12],'dirty',self.inv['dirty'],'contended',self.inv['contended'],flush=True)

    def binding(self,record):
        """The fields the gate reads (Tools/aaa_gate.py, 'run evidence'): build; files, every game input in the commit's
        tree with its blob id, listed only when each file on disk has the same bytes and no other file lies under Source/
        or Config/ (else files is left out and gameInputs says why); outputs, every file kept in this folder by any
        invocation, with the blob id of the copy here."""
        builds={i.get('build') for i in record['invocations'] if i.get('build')}
        record['build']=builds.pop() if len(builds)==1 else None
        files=game_inputs(record['commit'])
        disk=game_on_disk()
        differ=[p for p in sorted(files or {}) if not (R/p).is_file() or blob((R/p).read_bytes())!=files[p]] if files is not None else None
        extra=sorted(set(disk)-set(files or {}))
        record['gameInputs']=dict(listed=len(files or {}),differ=differ,untracked=extra)
        if files is not None and not differ and not extra:record['files']=files
        else:record.pop('files',None)
        outputs={}
        for i in record['invocations']:
            for o in i['outputs']:
                if o.get('file') and (self.folder/o['file']).is_file():outputs[o['file']]=blob((self.folder/o['file']).read_bytes())
        record['outputs']=outputs

# ---------------------------------------------------------------- builds
def begin():
    STAMPS.mkdir(parents=True,exist_ok=True)
    p=STAMPS/f'pending-{uuid.uuid4().hex}.json'
    p.write_text(json.dumps(dict(start=utc(),**tree())),encoding='utf-8')
    print(p)
def stamp(pending,target,config,modules,script):
    before=json.loads(Path(pending).read_text(encoding='utf-8'))
    after=tree()
    # Docs/ does not reach the binary: evidence written while the build ran does not make it inconsistent.
    consistent=bool(before['commit']) and before['commit']==after['commit'] and before['dirtyOutsideDocs']==after['dirtyOutsideDocs'] \
        and before['diffOutsideDocsSha256']==after['diffOutsideDocsSha256']
    for module in modules:
        module=Path(module)
        if not module.is_file():print('no module to stamp:',module,file=sys.stderr);continue
        digest=sha256(module)
        build=dict(script=script,target=target,config=config,module=rel(module),start=before['start'],end=utc(),commit=before['commit'],commitAtEnd=after['commit'],
                   dirty=before['dirty'],dirtyPaths=before['dirtyPaths'],dirtyOutsideDocs=before['dirtyOutsideDocs'],diffSha256=before['diffSha256'],
                   diffOutsideDocsSha256=before['diffOutsideDocsSha256'],
                   consistent=consistent,engine=engine())
        p=STAMPS/f'{digest}.json'
        record=json.loads(p.read_text(encoding='utf-8')) if p.is_file() else dict(format=FORMAT,sha256=digest,builds=[])
        record['builds'].append(build)
        p.write_text(json.dumps(record,indent=1)+'\n',encoding='utf-8')
        print('build stamp',rel(p),'commit',(before['commit'] or '?')[:12],'consistent',consistent,'dirty outside Docs',len(before['dirtyOutsideDocs'] or []))
    Path(pending).unlink(missing_ok=True)

def wrap(argv):
    """run --run=<Name> [--keep=<file>[=<Name>]]... [--wrote=<file>]... -- <command...>"""
    if '--' not in argv:raise SystemExit(wrap.__doc__)
    own,cmd=argv[:argv.index('--')],argv[argv.index('--')+1:]
    if not cmd:raise SystemExit(wrap.__doc__)
    keeps=[]
    for a in own:
        if a.startswith('--keep='):
            v=a.split('=',1)[1]
            src,name=(v.rsplit('=',1) if '=' in v else (v,Path(v).name))
            keeps.append((src,name))
    wrote=[a.split('=',1)[1] for a in own if a.startswith('--wrote=')]
    code=None
    with Run('Tools/run_manifest.py run',keep=[n for _,n in keeps],name=run_name(own),argv=['Tools/run_manifest.py','run']+argv) as m:
        m.launch(cmd)
        try:
            with subprocess.Popen(cmd) as child:
                m.own(child.pid)
                code=child.wait()
            m.inv['exitCode']=code
        finally:
            for src,name in keeps:m.keep(src,name)
            for p in wrote:m.wrote(p)
        if code:m.inv.update(status='failed',error=f'exit code {code}')
    return code
if __name__=='__main__':
    a=sys.argv[1:]
    if a[:1]==['begin']:begin()
    elif a[:1]==['stamp'] and len(a)>=5:stamp(a[1],a[2],a[3],a[4:],os.environ.get('TORRID_BUILD_SCRIPT','?'))
    elif a[:1]==['run']:sys.exit(wrap(a[1:]) or 0)
    else:raise SystemExit(__doc__)
