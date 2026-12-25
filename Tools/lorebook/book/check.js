// node check.js <folder> <chapter.md> "Title 1|Title 2|...": is every word of those entries on the pages, in order?
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
const norm=s=>s.toLowerCase().replace(/&[a-z]+;/g,' ').normalize('NFD').replace(/[^a-z0-9]+/g,'');
(async()=>{const [,,dir,md,titles]=process.argv;const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+path.resolve(dir)+'/index.html');
const txt=norm(await p.evaluate(()=>{document.querySelectorAll('style,script,title').forEach(e=>e.remove());const seen=new Set();return [...document.querySelectorAll('.page')].map(e=>e.textContent).join(' ')}));await b.close();
let bad=0;const parts=fs.readFileSync(md,'utf8').split(/^### /m).slice(1);
for(const t of titles.split('|')){const e=parts.find(x=>x.split('\n')[0].trim()===t.trim());if(!e){console.log('NO SUCH ENTRY',t);bad++;continue}
 const L=e.split(/^## /m)[0].split('\n');const from=L.find(l=>l.startsWith('**From:**'))||'';
 for(const l of [L[0],from.replace('**From:**',''),...L.slice(1).filter(l=>l.trim()&&!/^\*\*(Object|From|Picture):\*\*/.test(l))])
  for(const s of l.split(/(?<=[.?!:])\s+/)){const n=norm(s);if(n.length>3&&!txt.includes(n)){bad++;console.log('MISSING ['+t+'] '+s.slice(0,110))}}}
console.log(bad?bad+' pieces missing':'every word is there')})()
