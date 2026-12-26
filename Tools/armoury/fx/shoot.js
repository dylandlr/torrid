// node shoot.js scene.json gun.glb outdir [workers]   Renders every frame of a scene with the game's own shader files.
const http=require('http'),fs=require('fs'),path=require('path'),{chromium}=require('playwright');
const [,,scene,glb,out,n='1']=process.argv,here=__dirname,tools=path.resolve(here,'../..'),three=process.env.THREE_DIR;
const type={'.html':'text/html','.js':'text/javascript','.json':'application/json'};
const s=http.createServer((q,r)=>{const u=q.url.split('?')[0];const f=u=='/'?path.join(here,'preview.html'):u=='/scene.json'?scene:u=='/gun.glb'?glb:u=='/cloud.bin'?(process.env.CLOUD||''):u.startsWith('/ush/')?path.join(tools,path.basename(u)):u.startsWith('/three/')?path.join(three,path.normalize(u.slice(6))):null;
  if(!f||!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':type[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)}).listen(0,'127.0.0.1',async()=>{
  const size=JSON.parse(fs.readFileSync(scene)).size,W=+n;fs.mkdirSync(out,{recursive:true});let bad=0;
  await Promise.all([...Array(W).keys()].map(async w=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:size[0],height:size[1]}});
    p.on('console',m=>{if(m.type()=='error'){bad=1;console.log(m.text().slice(0,1500))}});p.on('pageerror',e=>{bad=1;console.log(String(e))});p.setDefaultTimeout(240000);
    await p.goto(`http://127.0.0.1:${s.address().port}/`);await p.waitForFunction('window.ready');const N=await p.evaluate('window.frames');
    for(let i=w;i<N;i+=W){const d=await p.evaluate(i=>{draw(i);return document.querySelector('canvas').toDataURL('image/png')},i);fs.writeFileSync(path.join(out,String(i).padStart(4,'0')+'.png'),Buffer.from(d.split(',')[1],'base64'))}
    await b.close()}));s.close();console.log(bad?'ERRORS':'done');process.exit(bad)});
