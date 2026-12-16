"""Explicit per-batch Fish Audio credit guard, with local recovery and PCM output."""
import json,sys,subprocess,time,hashlib,urllib.request,urllib.parse,re,argparse
from pathlib import Path
import fish_catalog as cli
from movies import executable
def main():
    a=argparse.ArgumentParser()
    a.add_argument('brief',type=Path);a.add_argument('--spend',type=int,default=0)
    opts=a.parse_args()
    info=json.loads(opts.brief.read_text(encoding='utf-8-sig'));out=opts.brief.parent
    p,s=cli.connect()
    idx=12
    try:
        tid=s('thread/start',{'ephemeral':True,'approvalPolicy':'never','sandbox':'read-only'},4)['thread']['id']
        def call(method,**params):
            nonlocal idx
            idx+=1
            v=s('mcpServer/tool/call',{'threadId':tid,'server':'fish-audio','tool':method,'arguments':params},idx)
            if v.get('isError'):raise ValueError(str(v.get('content'))[:180])
            return v.get('structuredContent') or json.loads(v['content'][0]['text'])
        ledger=out/(opts.brief.stem+'.ledger.json')
        records=json.loads(ledger.read_text()) if ledger.exists() else {}
        def save():
            temp=ledger.with_suffix('.tmp');temp.write_text(json.dumps(records,indent=2));temp.replace(ledger)
        pending=[];total=sum(r['reserved'] for r in records.values())
        for name,txt in info['lines'].items():
            if not re.fullmatch('[A-Za-z][A-Za-z0-9_]+',name):raise ValueError('Bad ID')
            args=dict(voice_id=info['voice'],model=info['model'],text=txt)
            key=hashlib.sha256(json.dumps(args).encode()).hexdigest()
            if name in records:
                if key!=records[name]['digest']:raise ValueError('Use a new take ID')
                continue
            q=call('text_to_speech',**args,dry_run=True)
            cost=int(q['estimated_credits'])
            if not q['has_sufficient_balance'] or q['credits_charged'] or cost<=0:raise ValueError('Check quote')
            total+=cost;pending.append((name,args,key,cost))
            print('Quote',name,cost,flush=True)
        print('Total including prior reservations',total,flush=True)
        # Include committed takes and unfinished bookings in the project allowance.
        art=Path(__file__).resolve().parents[1]/'Art'
        prior=sum(int(row['reserved']) for item in art.rglob('*.ledger.json')
                  if item.resolve()!=ledger.resolve()
                  for row in json.loads(item.read_text(encoding='utf-8-sig')).values())
        print('Fish Audio project reservations including this quote',prior+total,'of 1000')
        if not opts.spend:return
        if pending and prior+total>1000:raise ValueError('Fish Audio project allowance exceeded')
        if total>opts.spend:raise ValueError('Budget exceeded')
        bal=call('get_credit_balance')['package_balance']
        if bal<sum(a[-1] for a in pending):raise ValueError('Insufficient package credits')
        for name,args,key,cost in pending:
            records[name]=dict(digest=key,reserved=cost);save()
            v=call('text_to_speech',**args,dry_run=False)
            records[name].update({k:v[k] for k in ['task_id','status','credits_charged','audio_url'] if k in v});save()
            print('Booked',name,records[name].get('credits_charged'),v.keys(),flush=True)
        for name,r in records.items():
            wav=out/(name+'.wav')
            if r.get('sha256') and wav.exists() and hashlib.sha256(wav.read_bytes()).hexdigest()==r['sha256']:continue
            if not r.get('audio_url') and not r.get('task_id'):raise RuntimeError('Review Fish history before resuming '+name)
            for i in range(50):
                if r.get('audio_url'):break
                v=call('get_speech',task_id=r['task_id'])
                r.update({k:v[k] for k in ['status','audio_url','credits_charged'] if k in v});save()
                if r.get('status')=='failed':raise RuntimeError('Generation failed')
                if not r.get('audio_url'):time.sleep(max(2,v.get('poll_after_seconds',2)))
            u=urllib.parse.urlparse(r['audio_url'])
            if u.scheme!='https' or not u.hostname.endswith(('.fish.audio','.fishstatic.com','.fish-audio.com')):raise ValueError(u.hostname)
            raw=urllib.request.urlopen(u.geturl(),timeout=45).read(16000000)
            subprocess.run([str(executable()),'-loglevel','error','-y','-i','pipe:0','-ac','1','-ar','48000','-c:a','pcm_s16le',str(wav)],input=raw,check=True)
            r['sha256']=hashlib.sha256(wav.read_bytes()).hexdigest();save()
            print(name,'PCM ready',flush=True)
        print('Package delta',bal-call('get_credit_balance')['package_balance'])
    finally:cli.close(p)
if __name__=='__main__':main()
