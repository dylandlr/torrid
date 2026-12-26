import base64
B='/home/user/lorebook/book/'
svg=open('map.svg').read()
F=lambda n,f:f"@font-face{{font-family:'{n}';src:url('file://{B}fonts/{f}.woff2')}}"
css=F('cas','libre-caslon-text-latin-400-normal')+F('casb','libre-caslon-text-latin-700-normal')+F('casi','libre-caslon-text-latin-400-italic')+F('did','gfs-didot-latin-400-normal')+F('bod','libre-bodoni-latin-700-normal')+F('pk','caveat-brush-latin-400-normal')+F('oss','old-standard-tt-latin-400-normal')
css+=".cap{font-family:'cas'}.capb{font-family:'casb'}.it{font-family:'casi'}.ttl{font-family:'bod'}body{margin:0;background:#e3e0c8}svg{display:block}"
open('map.html','w').write(f'<meta charset=utf8><style>{css}</style>{svg}')
