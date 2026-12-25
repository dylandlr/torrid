# real page numbers for each section's pages
import json
from pages import order
d={}
for n,s,k in order(): d.setdefault(s,{})[k]=str(n)
json.dump(d,open('numbers.json','w'))
print({k:len(v) for k,v in d.items()})
