// node PL/shot.js <P folder...>: prints the fit report and saves spread previews to /tmp/pl
const {chromium}=require('playwright');const fs=require('fs');fs.mkdirSync('/tmp/pl',{recursive:true});
(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']});for(const f of process.argv.slice(2)){const p=await b.newPage({viewport:{width:1500,height:1000},deviceScaleFactor:.75});p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file:///home/user/lorebook/book/'+f+'/index.html');await p.waitForFunction(()=>document.body.dataset.done==1,null,{timeout:60000}).catch(()=>console.log('not done'));await p.waitForTimeout(700);
console.log(f+'\n  '+(await p.title()).split(' || ').join('\n  '));const s=await p.$$('.page');for(let i=0;i<s.length;i++)await s[i].screenshot({path:`/tmp/pl/${f}_${String(i+1).padStart(2,'0')}.jpg`,type:'jpeg',quality:80});await p.close()}await b.close()})()
