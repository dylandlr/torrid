// node render.js <folder>: renders index.html .page elements to png and a pdf
const {chromium}=require('playwright');const path=require('path');
(async()=>{const d=path.resolve(process.argv[2]);const b=await chromium.launch();const p=await b.newPage({viewport:{width:1500,height:1000},deviceScaleFactor:1.25});
await p.goto('file://'+d+'/index.html');await p.waitForTimeout(1500);await p.evaluate(()=>document.fonts.ready);
const over=await p.evaluate(()=>[...document.querySelectorAll('.page')].flatMap((g,i)=>{const r=g.getBoundingClientRect();return [...g.querySelectorAll('p,li,td,h1,h2,h3,span,div')].filter(e=>e.innerText&&!e.children.length).filter(e=>{const q=e.getBoundingClientRect();return q.bottom>r.bottom+1||q.right>r.right+1||q.left<r.left-1||q.top<r.top-1}).map(e=>'page '+(i+1)+': '+e.innerText.slice(0,40))}));
console.log('text outside the page:',over.length?over:'none');
const s=await p.$$('.page');for(let i=0;i<s.length;i++)await s[i].screenshot({path:`${d}/page${String(i+1).padStart(2,'0')}.png`});
await p.pdf({path:d+'/book.pdf',preferCSSPageSize:true,printBackground:true});console.log(s.length+' pages');await b.close()})()
