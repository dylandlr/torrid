const fs=require('fs')
const js=fs.readFileSync('Previews/Patina/index.html','utf8').split('<script>')[1].split('</script>')[0]
class Item{
 constructor(){this.children=[];this.dataset={}}
 append(...a){this.children.push(...a)}
 replaceChildren(){this.children=[]}
 setAttribute(k,v){this[k]=v}
 get style(){return {setProperty(){}}}
 pause(){}
 addTextTrack(){return {cues:[],removeCue(c){this.cues.splice(this.cues.indexOf(c),1)},addCue(c){this.cues.push(c)}}}
 addEventListener(e,fn){this[e]=fn}
}
const els={},document={querySelector:e=>(els[e]??=new Item()),createElement:k=>new Item(),querySelectorAll:s=>[]}
const Image=Item, VTTCue=class{constructor(s,e,text){this.text=text}},window={VTTCue}
const location={hash:'#compare'};document.querySelector('#baseline').value='Loom'
for(let id of ['#who','#tabs','#details','#artzoom'])for(let i=0;i<(id==='#who'?2:id==='#details'?8:id==='#artzoom'?4:7);i++)document.querySelector(id).append(new Item())
eval(js)
for(const [,target] of fs.readFileSync('Previews/Patina/index.html','utf8').matchAll(/href="([^"]+)"/g)){
    if (!fs.existsSync('Previews/Patina/'+target)) throw new Error(target)
}
const check=p=>{if(!fs.existsSync('Previews/Patina/'+p))throw new Error(p)}
for(let button of els['#who'].children){
 button.onclick()
 for(let [k,b] of els['#tabs'].children.entries()){
    b.onclick()
    if(els['#photos'].children.length!==[3,4,2,0,4,0,4][k])throw new Error(k)
    for(const f of els['#photos'].children)check(f.children[0].href)
    if(k===3){els['#cinema'].loadedmetadata();check(els['#cinema'].src);check(els['#cinema'].poster);continue}
    if(k===5)for(let base of ['Art','Glaze','Umber','Flax','Silk','Enamel','Kohl','Loom','Sable']){
        els['#baseline'].value=base;els['#baseline'].onchange();if(els['#details'].hidden!==(base==='Art'))throw new Error('comparison selection')
        for(const d of els[base==='Art'?'#artzoom':'#details'].children){d.onclick();check(els['#rear'].src);check(els['#after'].src);check(els['#full'].href)}
    }
    check(els['#full'].href)
 }
}
console.log('Viewer tabs pass')
