"""Inspect the Fish Audio MCP tools advertised by the installed CLI. No model turn or synthesis."""
import subprocess,shutil,json,sys,os,threading,queue
from pathlib import Path
def connect():
    exe=shutil.which('codex.cmd') or shutil.which('codex')
    proc=subprocess.Popen([exe,'app-server'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    q=queue.Queue()
    def receive():
        for row in proc.stdout:
            try:q.put(json.loads(row))
            except ValueError:pass
        q.put(None)
    threading.Thread(target=receive,daemon=True).start()
    def send(method,params,id=None):
        msg={'method':method,'params':params}
        if id is not None:msg['id']=id
        proc.stdin.write(json.dumps(msg)+'\n');proc.stdin.flush()
        if id is not None:
            while True:
                v=q.get(timeout=45)
                if v is None:raise RuntimeError('CLI exited')
                if v.get('id')==id:
                    if 'error' in v:raise RuntimeError((method,v['error']['code']))
                    return v['result']
    send('initialize',{'clientInfo':{'name':'torrid_audio','title':'Torrid audio','version':'1.0'},'capabilities':{'experimentalApi':True}},1)
    send('initialized',{})
    return proc,send
def catalog(send):
    cursor=None
    for i in range(15):
        result=send('mcpServerStatus/list',{'detail':'toolsAndAuthOnly','cursor':cursor,'limit':100},20+i)
        for s in result['data']:
            if s['name']=='fish-audio':return s['tools']
        cursor=result.get('nextCursor')
        if not cursor:break
    return {}
def close(p):
    p.stdin.close()
    try:p.wait(timeout=5)
    except subprocess.TimeoutExpired:p.terminate()
def invoke(send,method,args):
    # Only open the local MCP transport. No model turn.
    context=send('thread/start',{'ephemeral':True,'approvalPolicy':'never','sandbox':'read-only'},3)
    data=send('mcpServer/tool/call',{'server':'fish-audio','threadId':context['thread']['id'],'tool':method,'arguments':args},5)
    if data.get('isError'): raise RuntimeError(str(data.get('content'))[:280])
    if data.get('structuredContent'):return data['structuredContent']
    return json.loads(next(m['text'] for m in data['content'] if m['type']=='text'))
if __name__=='__main__':
    p,send=connect()
    try:
        t=catalog(send)
        print([k for k in t if 'speech' in k or 'voice' in k])
    finally:close(p)
