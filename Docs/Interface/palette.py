"""Emit the runtime Unreal palette from the same CSS tokens the journal uses."""
from pathlib import Path
import re
def render(source):
    tokens=dict(re.findall(r'--vey-([a-z]+):#([\da-fA-F]{6});',source))
    lines=['// Generated from Docs/Interface/base.css by palette.py. Rebuild after changing tokens.',
           '#pragma once','#include "CoreMinimal.h"','namespace VeyUI','{']
    for key in ('night','deep','panel','steel','brass','active','bone','paper','ink','red','rust','mute'):
        c=bytes.fromhex(tokens[key])
        lines.append('    inline const FLinearColor '+key.title()+'=FLinearColor::FromSRGBColor(FColor('+','.join(str(x) for x in c)+'));')
    return '\n'.join(lines+['}',''])
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    dst=root.parents[1]/'Source/Torrid/VeyPalette.h'
    if not dst.parent.is_dir():raise SystemExit('Run from the game checkout under Docs/Interface.')
    src=render((root/'base.css').read_text(encoding='utf8'))
    if not dst.exists() or dst.read_text(encoding='utf8')!=src:dst.write_text(src,encoding='utf8')
