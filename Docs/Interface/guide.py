"""Build the portable Vey reference beside the shared interface assets."""
from pathlib import Path
from html import escape
import re
import base64

ROOT = Path(__file__).resolve().parent


def asset(name):
    return (ROOT / name).read_text(encoding="utf-8-sig").strip()


def glyph(name):
    return f'<svg class="vey-glyph" aria-hidden="true"><use href="#i-{name}"/></svg>'


def build():
    css = asset("base.css")
    mark = asset("mark.svg")
    symbols = asset("symbols.svg")
    colors = re.findall(r'--vey-([a-z]+)\s*:\s*(#[0-9a-fA-F]+)\s*;', css)
    icons = re.findall(r'<symbol id="i-([\w-]+)"', symbols)
    tabs = [('compass', 'Controls'), ('sun', 'Palette'), ('book', 'Type'),
            ('key', 'Symbols'), ('settings', 'Assembly')]
    nav = ''.join(f'<button role="tab" id="tab{i}" aria-controls="p{i}">{glyph(icon)}{name}</button>'
                  for i, (icon, name) in enumerate(tabs))
    swatches = ''.join(f'<button data-token="{name}" data-value="{value}" title="Copy {name}">'
                       f'<i style="background-color:var(--vey-{name})"></i>'
                       f'<span>{name.title()}</span><code>{value.upper()}</code></button>' for name, value in colors)
    stamps = ''.join(f'<button data-icon="{name}">{glyph(name)}{name}</button>' for name in icons)
    samples = "".join(f'<button data-copy="{escape(value)}">Copy {name}</button>'
                      for name, value in [('base.css', css), ('mark.svg', mark), ('symbols.svg', symbols)])
    values = dict(css=css, mark=mark, symbols=symbols, nav=nav, swatches=swatches,
                  stamps=stamps, samples=samples, count=str(len(icons)))
    for key in ("Case","Harbour"):
        values[key]="data:image/png;base64,"+base64.b64encode((ROOT / (key+".png")).read_bytes()).decode()
    return re.sub(r'@@(\w+)', lambda m: values[m[1]] if m[1] in values else glyph(m[1]), TEMPLATE)


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vey · Torrid interface guide</title>
<style>
@@css
*{box-sizing:border-box}
[hidden]{display:none!important}
body.vey-shell{margin:0;background:radial-gradient(ellipse at 25% 0,var(--vey-steel),var(--vey-night) 55%,var(--vey-deep)) fixed;min-height:100vh;border-top:1px solid var(--vey-hair)}
body:before,.ticks{display:block;content:"";height:6px;background:repeating-linear-gradient(90deg,var(--vey-hair) 0 1px,transparent 1px 9px)}
button,textarea{font:inherit;background:none;color:inherit;border:none;cursor:pointer}
button:hover{color:var(--vey-active)}
h1,h2,h3,p{margin:0;font-weight:400}
h1,h2,h3{font-family:var(--vey-heading);line-height:1.14}
h1{font-size:clamp(2rem,4vw,3.3rem);letter-spacing:-.04em}
h1 em,h2 em{color:var(--vey-brass)}
h2{font-size:clamp(1.75rem,3vw,2.55rem);letter-spacing:-.025em}
h3{font-size:1.55rem}
main{width:min(1140px,92%);margin:auto;padding:clamp(20px,4vh,48px) 0 20px}
header,.bar,nav,footer,.inline,.badge{display:flex;gap:16px;align-items:center}
header{margin-bottom:26px}
header svg{width:76px;height:76px}
header .vey-eyebrow{letter-spacing:.3em}
.line{flex:1;height:1px;background:var(--vey-hair);position:relative}
.line:after,.line:before{content:"";position:absolute;width:5px;height:5px;background:var(--vey-brass);transform:rotate(45deg);top:-2px}
.line:after{right:0}
nav{border-bottom:1px solid var(--vey-hair);gap:6px;align-items:end}
nav button,.choices button,#stamps button,.small,.files button{font:500 .78rem/1.35 var(--vey-label);letter-spacing:.115em;text-transform:uppercase}
nav button,.choices button,.files button,#stamps button{min-height:44px;border:1px solid var(--vey-line);background:linear-gradient(160deg,var(--vey-steel),var(--vey-night));position:relative}
nav button{padding:0 clamp(9px,1.75vw,28px);display:flex;justify-content:center;align-items:center;gap:10px;border-bottom:0}
nav button svg{color:var(--vey-brass)}
nav .ticks{flex:1;margin:0 0 4px 12px}
nav button[aria-selected=true],.choices button[aria-pressed=true],#stamps button[aria-pressed=true],.routes button[aria-pressed=true]{border-color:var(--vey-active);background:linear-gradient(155deg,#26545a,#17333d);color:var(--vey-active)}
nav button[aria-selected=true]{box-shadow:0 1px var(--vey-active)}
nav button[aria-selected=true] svg{color:inherit}
nav button[aria-selected=true]:after{content:"";width:8px;height:8px;position:absolute;bottom:-5px;left:calc(50% - 4px);background:currentColor;transform:rotate(45deg);box-shadow:0 0 10px currentColor}
.bar{justify-content:space-between;flex-wrap:wrap;gap:12px;margin:28px 0 18px}
.inline{gap:10px;flex-wrap:wrap}
.spread{display:grid;grid-template-columns:minmax(255px,32fr) minmax(0,68fr);padding:8px;gap:8px}
.station{padding:clamp(14px,2vw,32px);display:flex;flex-direction:column;gap:18px;justify-content:center}
.station h3{font-size:2rem;margin-top:6px}
.routes{display:grid;gap:5px}
.routes button{padding:10px 12px;display:flex;align-items:center;gap:12px;font-size:1.15rem;border:1px solid transparent;border-bottom-color:var(--vey-line);position:relative;text-align:left}
.routes button[aria-pressed=true]:before{content:"";width:7px;height:7px;position:absolute;transform:rotate(45deg);left:-5px;border:1px solid var(--vey-brass);background:var(--vey-panel)}
.routes button svg{color:var(--vey-brass)}
.routes button:after{content:"›";margin-left:auto;opacity:0}
.routes button[aria-pressed=true]:after{opacity:1}
.muted,.note p,footer{font:400 .97rem/1.5 var(--vey-label);color:var(--vey-mute)}
kbd{margin-right:4px}
article{clip-path:var(--vey-cut);background:var(--vey-night);display:flex;flex-direction:column}
.water{display:block;width:100%;height:clamp(120px,13vw,185px);background:var(--vey-steel)}
.letter{padding:22px clamp(20px,3vw,42px) 26px;flex:1}
.letter>.vey-eyebrow{display:flex;gap:18px;align-items:center;color:var(--vey-brass)}
.vey-paper .letter>.vey-eyebrow{color:var(--vey-red)}
.letter h2{font-size:2rem;margin:8px 0}
.letter p{font-size:1.12rem;max-width:56ch;min-height:3em;line-height:1.5}
.letter .inline{margin-top:16px}
.notes{display:grid;grid-template-columns:repeat(3,1fr);gap:3vw;margin:26px 0}
.note p{margin-top:6px}
.choices,.files{display:flex;flex-wrap:wrap}
.choices button,.files button{padding:8px 14px}
footer{border-top:1px solid var(--vey-line);justify-content:space-between;padding-top:14px;font-size:.85rem;margin-top:24px;flex-wrap:wrap}
footer .vey-glyph{color:var(--vey-brass);margin-right:8px}
code,pre{font: .89rem/1.5 Consolas,monospace;color:var(--vey-active);overflow-wrap:anywhere;white-space:pre-wrap}
.swatches{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}
.swatches button{display:grid;grid-template-columns:1fr auto;align-items:center;padding:0;text-align:left;gap:5px}
.swatches i{height:88px;grid-column:1/-1;border:1px solid var(--vey-line);box-shadow:inset 0 0 0 3px #0b1b2322;clip-path:var(--vey-notch)}
.swatches button:hover i{border-color:var(--vey-active)}
.swatches code{font-size:.82rem;color:var(--vey-mute)}
.swatches button:hover code{color:inherit}
.type{padding:30px 5%;clip-path:var(--vey-notch)}
.type>div{border-bottom:1px solid var(--vey-line);padding:16px 0;display:grid;grid-template-columns:29% minmax(0,1fr);align-items:center;gap:4%}
.type>div:last-child{border:none}
.type.vey-paper .vey-eyebrow,.type.vey-paper code{color:var(--vey-red)}
.type p{font-size:1.2rem;max-width:48ch}
.type small{display:block;font: .9rem/1.4 var(--vey-label)}
#stamps{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:5px}
#stamps button{display:grid;place-content:center;justify-items:center;text-transform:none;letter-spacing:.04em;gap:4px;padding:10px 0}
.iconspread{display:grid;grid-template-columns:3fr 2fr;gap:24px}
.specimen{text-align:center;padding:24px;min-width:0}
.specimen>svg{width:112px;height:112px;margin-bottom:14px;background:linear-gradient(var(--vey-line) 1px,transparent 1px),linear-gradient(90deg,var(--vey-line) 1px,transparent 1px);background-size:16px 16px;color:var(--vey-brass);outline:1px solid var(--vey-line)}
pre{padding:14px;text-align:left;background:var(--vey-deep);border-left:2px solid var(--vey-hair)}
.assembly{display:grid;grid-template-columns:35fr 65fr;gap:4%;align-items:center}
.assembly>div{min-width:0}
.badge{flex-direction:column;padding:28px}
.badge>svg{width:min(180px,100%);height:auto}
.badge .vey-rule{width:100%;color:var(--vey-active)}
.files{gap:8px;margin:16px 0}
.snackbar{position:fixed;bottom:22px;left:50%;transform:translateX(-50%);padding:12px 24px;background:var(--vey-active);color:var(--vey-night);font:1rem var(--vey-label);box-shadow:0 8px 30px var(--vey-shadow);pointer-events:none}
.snackbar:empty{display:none}
dialog{width:min(90%,540px);color:var(--vey-bone)}
textarea{cursor:text;background:var(--vey-deep);width:100%;height:8rem;padding:10px;margin:12px 0}
@media(max-width:900px){
 nav button{flex:1;gap:6px;padding:0 6px;letter-spacing:.06em}
 nav .ticks{display:none}
 .swatches{grid-template-columns:repeat(3,minmax(0,1fr))}
 #stamps{grid-template-columns:repeat(4,1fr)}
 .station{padding:12px}
}
@media(max-width:720px){
 header>.line,header>.small{display:none}
 header svg{width:52px;height:52px}
 nav{gap:2px}
 nav button{padding:7px 0;flex-direction:column;font-size:clamp(.6rem,2.2vw,.74rem);letter-spacing:0}
 .spread,.assembly,.notes,.iconspread,.type>div{grid-template-columns:minmax(0,1fr);gap:18px}
 .station{gap:12px}
 .routes{grid-template-columns:repeat(3,minmax(0,1fr))}
 .routes button{flex-direction:column;font-size:.98rem;gap:6px;padding:9px 0}
 .routes button:after,.station .muted{display:none}
 .station h3{font-size:1.4rem}
 .swatches{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
 .swatches button{grid-template-columns:1fr;gap:2px}
 .swatches i{height:56px}
 .specimen{grid-row:1}
 .specimen>svg{width:64px;height:64px}
 .assembly .badge>svg{width:96px}
 .bar{margin-top:24px}
 .bar .muted{font-size:.9rem}
 .type{padding:18px}
}
</style></head>
<body class="vey-shell">@@symbols
<main>
<header>@@mark<div><div class="vey-eyebrow">Torrid &ensp; / &ensp; Vey</div>
<h1>Interface <em>guide</em></h1></div><span class="line"></span><span class="small">Design reference</span></header>
<nav role="tablist" aria-label="Interface guide">@@nav<div class="ticks"></div></nav>
<section id="p0" role="tabpanel" aria-labelledby="tab0">
<div class="bar"><h2>Field <em>journal</em></h2><div class="inline"><span class="vey-eyebrow">Demo page</span>
<div class="choices" data-target="#entry"><button aria-pressed="true">Paper</button><button aria-pressed="false">Night</button></div></div></div>
<div class="spread vey-panel">
<div class="station"><div><div class="vey-eyebrow">District &ensp; / &ensp; 03</div><h3>South bank</h3></div>
<div class="routes" role="group" aria-label="Choose a landmark">
<button>@@rail Viaduct</button><button>@@ship Docks</button><button>@@lamp Light</button>
</div>
<div class="muted"><kbd class="vey-key">↑</kbd><kbd class="vey-key">↓</kbd> Browse landmarks</div>
</div>
<article class="vey-paper" id="entry">
<svg class="water" viewBox="0 0 800 198" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
<defs>
 <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#294956"/><stop offset=".62" stop-color="#b4815c"/><stop offset=".76" stop-color="#dda963"/><stop offset="1" stop-color="#163448"/></linearGradient>
 <pattern id="rivets" width="13" height="12" patternUnits="userSpaceOnUse"><path d="M0 12L7 0l6 12" fill="none" stroke="var(--vey-night)" stroke-width="1.5"/></pattern>
 <pattern id="cars" width="56" height="16" patternUnits="userSpaceOnUse"><rect width="54" height="16" rx="2" fill="var(--vey-deep)"/><path d="M4 7h45" stroke="var(--vey-brass)" stroke-width="5" stroke-dasharray="4 4"/></pattern>
 <pattern id="arc" width="155" height="100" patternUnits="userSpaceOnUse"><path d="M0 0h155v100h-8C142 3 13 3 8 100H0Z" fill="var(--vey-night)"/><path d="M0 96C6 0 149 0 155 96M0 16H155" stroke="#4a6161" stroke-width="2" fill="none"/></pattern>
</defs>
<rect width="800" height="198" fill="url(#sky)"/>
<g fill="none" stroke="var(--vey-brass)" opacity=".7"><circle cx="522" cy="88" r="68" stroke-dasharray="1 5"/><circle cx="522" cy="88" r="62"/><path d="M522 0v182M400 88h270"/></g>
<circle cx="522" cy="88" r="52" fill="#ffd48c"/>
<path fill="#49565a" d="M0 140V88h100V73h31V53h22v40h60V77h30v56h54v-23h17V78h12v20h10v33h60v-14h105v-9h28v-7h45v22h18V89h14V59h8v46h48V67h18v36h80V76h40v85H0"/>
<path fill="#28414a" d="M0 150V86h44v-8h69v38h60V98h125v40h88V92h18v36h42v-9h50v18h62v-16h20V95h17v24h78V93h13V64h12v54h56V80h46v78H0"/>
<g transform="rotate(-4 400 95)">
<rect y="100" width="800" height="100" fill="url(#arc)"/><rect y="88" width="800" height="12" fill="url(#rivets)"/>
<path d="M0 86H800" stroke="var(--vey-night)" stroke-width="6"/>
<g transform="translate(204 68)"><rect width="208" height="16" fill="url(#cars)"/><path d="M201 16V1h7l18 7 4 8" fill="var(--vey-deep)"/></g>
<path d="M70 88V18m158 70V22m185 66V22m190 66V22m154 66V22M0 54Q38 52 70 27Q142 62 228 27Q308 62 413 27Q500 62 603 27Q677 62 757 27L800 43" stroke="var(--vey-night)" stroke-width="2" fill="none"/></g>
<path d="M0 154H800V198H0Z" fill="var(--vey-night)"/>
<path d="M0 156H800M0 169h99m-20 7h138m22-12h134m-93 20h87m160-14h119m-30-8h122m-32 26h94" stroke="var(--vey-steel)" stroke-width="3"/>
<path d="M468 155h101m-82 4h75m-94 4h68m-39 5h58m-52 7h32m-20 7h27m-36 5h16" stroke="var(--vey-brass)" stroke-width="1.5"/>
</svg>
<div class="letter"><div class="vey-eyebrow"><span id="folio"></span><span class="line"></span></div>
<div aria-live="polite"><h2 id="landmark"></h2><p id="prose"></p></div>
<div class="inline"><button class="vey-button primary" id="next">Next entry @@arrow</button>
<button class="vey-button" id="pin" aria-pressed="false">@@flag <span>Bookmark</span></button></div></div>
</article></div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">01 &ensp; Selection</div><p>Pair the turquoise fill with a brass diamond and a trailing arrow. Keep the keyboard outline visible as focus moves.</p></div>
<div class="note"><div class="vey-eyebrow">02 &ensp; Action</div><p>Give one forward action a brass face. Frame secondary actions in dark steel. Change the verb or label when a toggle takes effect.</p></div>
<div class="note"><div class="vey-eyebrow">03 &ensp; Reading</div><p>Keep the list in place as the reader turns the page. Carry the bookmark and page tone across entries for this session.</p></div>
</div>
</section>
<section id="p1" role="tabpanel" aria-labelledby="tab1" hidden>
<div class="bar"><h2>Colour <em>register</em></h2><div class="inline"><span class="vey-eyebrow">Click to copy</span>
<div class="choices" id="format"><button aria-pressed="true">Hex</button><button aria-pressed="false">CSS variable</button></div></div></div>
<div class="swatches">@@swatches</div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">Ground</div><p>Set the screen in Night, recessed fields in Deep and raised surfaces in Panel or Steel. Draw fine dividers with Line.</p></div>
<div class="note"><div class="vey-eyebrow">Signals</div><p>Use Brass for fixed labels and the main command. Reserve Active for feedback. Keep Rust for ornament and Red for seals on paper.</p></div>
<div class="note"><div class="vey-eyebrow">Text</div><p>Pair Bone and Mute with dark panels. Switch to Ink on Paper. The final three swatches include alpha and show the ground beneath.</p></div>
</div></section>
<section id="p2" role="tabpanel" aria-labelledby="tab2" hidden>
<div class="bar"><h2>Type <em>specimen</em></h2><div class="choices" data-target="#type"><button aria-pressed="true">Paper</button><button aria-pressed="false">Night</button></div></div>
<div class="type vey-panel vey-paper" id="type">
<div><span><code>.vey-title</code><small>Georgia · display</small></span><div class="vey-title">The Last Rain</div></div>
<div><span><code>--vey-heading</code><small>Georgia · chapter</small></span><h2>At the Ninth Bell</h2></div>
<div><span><code>--vey-body</code><small>Constantia · reading</small></span><p>We waited for the last carriage to clear the bridge. Then we unfolded the map on the wet boards and held down the corners with our boots.</p></div>
<div><span><code>.vey-eyebrow</code><small>Bahnschrift · label</small></span><span class="vey-eyebrow">South bank &ensp; / &ensp; 18.40</span></div>
<div><span><code>.vey-key</code><small>Bahnschrift · shortcut</small></span><span><kbd class="vey-key">Enter</kbd> Select &emsp;<kbd class="vey-key">Esc</kbd> Back</span></div>
</div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">Display</div><p>Use the largest serif once per view. Let the heading scale from 2.5 to 5 rem and allow room for two lines.</p></div>
<div class="note"><div class="vey-eyebrow">Reading</div><p>Allow 1.5 lines of leading and roughly 55–70 characters per line. Use the reader’s preferred text size.</p></div>
<div class="note"><div class="vey-eyebrow">Labels</div><p>Keep spaced capitals short. Use sentence case for instructions. The kit uses installed fonts with serif and sans-serif fallbacks.</p></div>
</div></section>
<section id="p3" role="tabpanel" aria-labelledby="tab3" hidden>
<div class="bar"><h2>Symbol <em>index</em></h2><span class="vey-eyebrow">@@count glyphs &ensp; / &ensp; 28 × 28</span></div>
<div class="iconspread">
<div id="stamps">@@stamps</div>
<div class="specimen vey-panel">@@book<h3 id="iconname"></h3>
<pre id="snippet"></pre>
<div class="inline" style="justify-content:center"><button class="vey-button primary" id="copyuse">Copy HTML</button><button class="vey-button" id="copysvg">Copy SVG</button></div>
<p class="muted" style="margin-top:18px">HTML uses the shared symbols and base styles. SVG includes the complete drawing. Pair each glyph with a label or name its button for screen readers.</p>
</div></div></section>
<section id="p4" role="tabpanel" aria-labelledby="tab4" hidden>
<div class="bar"><h2>Building a <em>screen</em></h2><span class="vey-eyebrow">Shared assets</span></div>
<div class="assembly">
<div class="badge vey-panel" style="background:#0f1a21 url(@@Case) center/100% 100%">@@mark<div class="vey-word">Torrid</div><div class="vey-rule">◆</div><div class="vey-eyebrow">Vey</div></div>
<div><h3>Start with the shell</h3>
<p style="margin-top:10px">Load base.css, then insert the contents of symbols.svg once inside the body. Place mark.svg beside the title. Copy the shared files below or use the originals in Docs/Interface.</p>
<div class="files">@@samples</div>
<pre id="starter">&lt;body class="vey-shell"&gt;
  &lt;!-- Insert symbols.svg here --&gt;
  &lt;main class="vey-panel"&gt;
    &lt;h1 class="vey-title"&gt;Field journal&lt;/h1&gt;
    &lt;button class="vey-button primary"&gt;Continue&lt;/button&gt;
  &lt;/main&gt;
&lt;/body&gt;</pre>
<button class="vey-button" id="copystarter">Copy starter</button>
</div></div>
<div class="notes">
<div class="note"><div class="vey-eyebrow">Signature</div><p>Keep the needle upright above the waves. Give the mark a clear field. Repeat the diamond on rules and active rows.</p></div>
<div class="note"><div class="vey-eyebrow">Edges</div><p>Use a one-pixel brass rule and a second inset line on dark panels. Cut opposite corners with <code>--vey-cut</code> or <code>--vey-notch</code>.</p></div>
<div class="note"><div class="vey-eyebrow">Native screens</div><p>Run <code>python Docs/Interface/build.py</code> from the game root after changing base.css. Use the generated VeyUI colours and the controls in VeyUI.h.</p></div>
</div>
<div class="bar" style="margin-top:28px"><h2>Vey <em>harbour</em></h2></div>
<p>Set live route markers on the landmarks. Draw labels separately so the chart can be inspected without them. The cabinet uses nine sections in Unreal to protect its engraved corners when the panel changes size.</p>
<img src="@@Harbour" loading="lazy" alt="Copperplate view of the harbour with the naval school, lift bridge and battery" style="margin-top:20px;display:block;width:100%;border:1px solid var(--vey-brass)">
</section>
<footer><span>@@book Torrid &ensp; / &ensp; Vey interface reference</span><span><kbd class="vey-key">←</kbd><kbd class="vey-key">→</kbd> Switch sections with a tab focused</span></footer>
</main>
<div role="status" class="snackbar"></div>
<dialog class="vey-panel" aria-label="Manual copy"><form method="dialog">Select and copy this text<textarea readonly aria-label="Text to copy"></textarea><button class="vey-button">Close</button></form></dialog>
<script>
const $=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s))
function setup(selector,attribute,change,arrows=[]){
 const buttons=all(selector)
 function activate(i){
  buttons.forEach((button,j)=>{
   button.setAttribute(attribute,i===j)
   if(attribute==='aria-selected')button.tabIndex=i===j?0:-1
  })
  change(i,buttons[i])
 }
 buttons.forEach((button,i)=>{
  button.onclick=()=>activate(i)
  if(arrows.length)button.onkeydown=e=>{
   const delta=arrows.indexOf(e.key)
   if(delta<0&&!['Home','End'].includes(e.key))return
   e.preventDefault()
   const j=delta<0?(e.key==='Home'?0:buttons.length-1):(i+buttons.length+delta*2-1)%buttons.length
   buttons[j].focus()
   activate(j)
  }
 })
 activate(0)
 return activate
}
setup('nav button','aria-selected',i=>all('section').forEach((p,j)=>p.hidden=j!==i),['ArrowLeft','ArrowRight'])
all('.choices[data-target]').forEach(el=>setup(el.dataset.target==='#type'?'#p2 .choices button':'#p0 .choices button','aria-pressed',i=>$(el.dataset.target).classList.toggle('vey-paper',i===0)))
const entries=[
 ['The last crossing','The evening train casts a row of lit windows on the water. Count them before the tide reaches the iron steps.'],
 ['The south landing','A bell rings twice from the ferry. The deckhand takes a coil of red rope down to the empty berth.'],
 ['The keeper’s lamp','From the bridge, the lamp looks steady. Stand beneath it and you can see the flame bending toward the door.']
]
const saved=new Set()
let current
function flag(){
 const marked=saved.has(current)
 $('#pin').setAttribute('aria-pressed',marked)
 $('#pin span').textContent=marked?'Bookmarked':'Bookmark'
}
const go=setup('.routes button','aria-pressed',i=>{
 current=i
 $('#folio').textContent='Entry 0'+(i+1)+'　/　03'
 $('#landmark').textContent=entries[i][0]
 $('#prose').textContent=entries[i][1]
 flag()
},['ArrowUp','ArrowDown'])
$('#next').onclick=()=>go((current+1)%entries.length)
$('#pin').onclick=()=>{if(saved.has(current))saved.delete(current);else saved.add(current);flag()}
let timer
async function copy(value,name){
 clearTimeout(timer)
 const status=$('.snackbar')
 status.textContent=''
 try{await navigator.clipboard.writeText(value)}
 catch{
  $('textarea').value=value
  $('dialog').showModal()
  $('textarea').select()
  return
 }
 status.textContent='Copied '+name
 timer=setTimeout(()=>status.textContent='',1800)
}
let variable
setup('#format button','aria-pressed',i=>variable=i===1)
all('[data-token]').forEach(b=>b.onclick=()=>{
 const text=variable?'var(--vey-'+b.dataset.token+')':b.dataset.value
 copy(text,text)
})
let standalone
setup('#stamps button','aria-pressed',(i,b)=>{
 const n=b.dataset.icon
 $('#iconname').textContent=n[0].toUpperCase()+n.slice(1)
 $('.specimen use').setAttribute('href','#i-'+n)
 $('#snippet').textContent=$('.specimen>svg').outerHTML
 standalone='<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'+$('#i-'+n).innerHTML+'</svg>'
})
$('#copyuse').onclick=()=>copy($('#snippet').textContent,'HTML')
$('#copysvg').onclick=()=>copy(standalone,'SVG')
$('#copystarter').onclick=()=>copy($('#starter').textContent,'starter')
all('[data-copy]').forEach(b=>b.onclick=()=>copy(b.dataset.copy,b.textContent.slice(5)))
</script>
</body></html>
"""

if __name__ == "__main__":
    (ROOT / "Interface guide.html").write_bytes(build().encode("utf-8"))
