"""Docs/HumanMotion/Book.md is the original. This writes its chapters into the skill, so the two never differ."""
import re
from pathlib import Path
root=Path(__file__).resolve().parents[2];out=root/'.agents/skills/torrid-human-motion/chapters'
b=(root/'Docs/HumanMotion/Book.md').read_text();cut=b.index('## Sources');src=b[cut:].splitlines()
p=re.split(r'(?m)^## Chapter (\d+): (.*)$',b[:cut])
for n,t,x in zip(p[1::3],p[2::3],p[3::3]):
    used={int(i) for i in re.findall(r'\[(\d+)\]',x)};ref=[l for l in src if re.match(r'\d+\.',l) and int(l.split('.')[0]) in used]
    (out/f"ch{int(n):02d}-{re.sub(r'[^a-z]+','-',t.lower()).strip('-')}.md").write_text(f'# Chapter {n}: {t}\n\n'+x.strip()+('\n\n## Sources for this chapter\n\n'+'\n'.join(ref) if ref else '')+'\n')
