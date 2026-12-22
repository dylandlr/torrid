"""Shared public headings used on plates, bookmarks, stories and cross-references."""
names={}
terms={}
for record in Path('names.txt').read_text(encoding='utf-8-sig').splitlines():
    if record.split()[0].isdecimal():
        number,record=record.split(' ',1)
        number=int(number)
    label,_,term=record.partition('|')
    assert number not in names
    names[number]=label
    if term:terms[number]=term
    number+=2 if 214<=number<490 else 1
assert len(names)==355
def technical(page,y):
    if page in terms:say(47,y,terms[page],'I',15,ac,lim=505)
items=[(names[n],*row[1:]) for n,row in enumerate(items,5)]
