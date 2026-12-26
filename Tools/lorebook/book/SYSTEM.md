# How to set a chapter of this book
Model: book/FINAL. Copy the folder. Put the chapter's words in words.py and the layouts in spreads.py. Then run `python3 build.py`, and from book/ `node render.js <folder>`.

## Idea
Every page is one painter's board: white salt plaster or black tar. Paintings and papers lie on it. Only the board, the titles and the bylines repeat. Each paper is its own object.

## Files
- build.py: tools and SVG filters. style.css: type. board/: salt1-4 and tar1-3 grounds, wax.png (crayon), ink.png (violet stamp).
- Work in inches on a 15 x 10 spread; page 2 starts at x = 7.5. In SVG, 100 units are 1 inch.
- `spread(kind, base, left, right)`; kind is 'light' or 'dark'. Objects on both pages go in base, type for one page in left or right.

## Spread rhythm
- Light and dark spreads alternate, always. Light is salt, dark is tar.
- One loud page per chapter (here page 3). Everything else is quiet.
- Change the plan every spread: picture right, two sheets overlapping, picture top left, leaves above a figure, one object across the gutter, full page facing a form.
- Outer margin .5in. Keep all type .4in clear of the gutter.

## The book's own voice
- Chapter title: `.title`, Goudy Bookletter 74pt, first page only.
- `cap(x,y,w,title,from)`: title 28pt, byline 12.5pt italic. The byline is the entry's From line, word for word. It goes where the eye enters, at the top of the left page, never under the paper.
- `note(x,y,w,text)`: 11.5pt captions, 12 words at most, a clerk's dry fact. Not every spread needs one.
- Page numbers 15pt, bottom outer corner, straight. Use FOL to force a pale number over a dark picture.
- Contents list on page 2, set in the dark of the painting.

## Type by speaker (one hand per person, kept through the whole book)
- Night nurse `.nurse`; Crewe `.crewe` with Arden's replies `.a`; Rusk `.rusk`; Licensing Bench `.bench`; Dow `.dow`
- Dunnock `.dk`; Sallow `.sl`; Abbs `.corin`; Maud `.maud`; Hebble `.hebble` (the same hand in the Slip of Attendance, but steady)
- Printed matter: League Gothic and Old Standard for Crewe & Daughter; Zilla Slab for Ministry forms; Big Shoulders for every rubber stamp.
- A new person gets a new font from book/fonts. Handwriting 12.5pt or more, print 9.5pt or more. Run hand text through `hand()` so words sit unevenly.

## Stocks: `sheet(x,y,w,h,rot,fill,tex,ed,lift,inner)`
- Ward chart #dcd8cc squared | newsprint #c3c0b6 | kraft #c39e72 crumpled | minute book #d6d1c1 ruled, sewn edge
- Oilcloth log #d3d2bd green rules, black cover | registry grey #c6c8c1 | laid letter #e2dfd4
- Still to make: army flimsy, buff slip, grocer's paper, gilt card.
- Edges: cut, worn, deckle, torn, hacked. Rotate 1.6 degrees at most. Light comes from top left, so shadows fall short to the lower right.
- One mark of damage per paper, and only if the text or its Object note explains it (`tide`, `fold`, pin holes, stitch holes).

## Colour
- Colour comes from the paintings: bluestone #1f4d66, oxblood #6d1c18 and #7a1f1c, stamp violet #4c2875, iron brown #381e09, kraft. Never a flat coloured page.
- Ink is dark and warm. Two writers on one sheet need two ink colours.

## Paintings
- `paint(img,W,H,x,y,ppi)`. Bleed on three sides, or stop at the gutter, or cross it by a large amount. Never a thin strip over the fold.
- Show the thing the story is about (the lit windows, the holes, the shoes).
- On salt, fade to white in Python and multiply (mkfade.py). On tar, fade with `mask`. Type goes only on plain plaster or plain black.
- Printer's cuts: turn a painting into one ink (mkeel.py).

## Stamps and lettering
- Stamps are large, 2 to 4 degrees off straight, uneven, and never cover a name or the last line of an entry.
- `wt()` sets wood type, a different grain for each letter. Once per chapter.

## Never
- Tea rings, burnt edges, tape, paper clips, fingerprints, grey corner shading, cloudy torn edges, drawn icons.
- Edited text, a missing byline, headings on the second page of an entry, letters squeezed to fit.
- CSS masks or filters on multiplied pictures (the PDF drops them), or `-webkit-text-stroke` on fine scripts (they go bold in the PDF).
- Trusting the overflow report alone. It misses text that leaves its paper but stays on the page. Open every page and the PDF.
