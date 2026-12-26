// node shoot.js <outdir> <folder...>: page jpgs at 192 dpi plus every word's box, for the assembled PDF
const {chromium}=require('playwright');const path=require('path');const fs=require('fs');
(async()=>{
const out=process.argv[2];fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch({args:['--allow-file-access-from-files']});
for(const f of process.argv.slice(3)){
  const p=await b.newPage({viewport:{width:1500,height:1000},deviceScaleFactor:2});
  await p.goto('file://'+path.resolve(f)+'/index.html');if(/^[PM]\d+$/.test(f)){await p.waitForFunction(()=>document.body.dataset.done==1,null,{timeout:60000});await p.waitForTimeout(1200)}else await p.waitForTimeout(2500);
  await p.evaluate(()=>document.fonts.ready.then(()=>1));
  const nums=JSON.parse(fs.readFileSync(process.env.NUM||'numbers.json'))[f]||{};
  await p.evaluate(n=>{document.querySelectorAll('.page').forEach((g,i)=>{const e=g.querySelector('.no');if(e&&n[i+1])e.textContent=n[i+1]})},nums);
  const words=await p.evaluate(()=>[...document.querySelectorAll('.page')].map(g=>{
    const r=g.getBoundingClientRect(),o=[];const w=document.createTreeWalker(g,4);let t;
    while(t=w.nextNode()){
      if(t.parentElement.closest('style,defs,script'))continue;
      const re=/\S+/g;let m;
      while(m=re.exec(t.data)){
        const a=document.createRange();a.setStart(t,m.index);a.setEnd(t,m.index+m[0].length);
        const q=a.getBoundingClientRect();
        if(q.width>0&&q.right>r.left&&q.left<r.right&&q.bottom>r.top&&q.top<r.bottom)o.push([m[0],q.left-r.left,q.top-r.top,q.width,q.height]);
      }
    }
    return o}));
  fs.writeFileSync(out+'/'+f+'.json',JSON.stringify(words));
  const s=await p.$$('.page');
  for(let i=0;i<s.length;i++)await s[i].screenshot({path:out+'/'+f+'_'+String(i+1).padStart(2,'0')+'.jpg',type:'jpeg',quality:88});
  console.log(f,s.length);await p.close();
}
await b.close();
})()
