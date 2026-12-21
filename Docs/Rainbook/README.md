# Torrid • The Last Storm

[Read Volume I · 540 pages](Torrid-The-Last-Storm.pdf) · [Page-by-page art register](register.tsv)

[Design research, visual influences and editorial review](DesignStudy.md) · [Begin with the eight-page guide](Torrid-The-Last-Storm.pdf#page=517) · [Glossary](Torrid-The-Last-Storm.pdf#page=537)

The book follows the sale in [Vey](../Vey.md), the city in [Greater Vey](../GreaterVey.md) and [Ash Stairs](../AshStairs.md), and the project art archive. Pages 39–45 are mutually exclusive futures. Pages 69–97 are a proposed story drawing on [world studies](../VeyStory/World.md). Pages 98–109 tell a second proposed story in neighbours.txt, illustrated by n50 through n61. Pages 110–115 contain proposed city plans drawn by urban.py with historical sources linked on each page. Pages 116–117 link to the extended collection. See the [editorial review](Review.md) for continuity checks and recommended routes. The opening index is on page 498. No game content changes with this edition.

## Revising the book

Run `python Docs/Rainbook/book.py` with Pillow, pypdf, ReportLab, Georgia and Consolas on Windows. This rebuilds the PDF and register offline. The manuscript files use one entry per line and vertical bars between fields. A literal backslash followed by n starts a paragraph.

* witnesses.txt holds the opening cast, endings and three workshop entries in title, text, source order.
* atlas.txt and works.txt hold title, space-separated plate IDs, text and source. An @ number selects a numbered witness entry.
* proposals.txt holds title, category, story and marginal note. Plate numbers n0 through n28 follow this order. The cover is n29. Paintings n30 through n49 interpret existing material.
* plates.tsv identifies the originals behind the compressed publication copies. Purely numeric IDs refer to project assets. The register maps these to pages in placement order. Some archive studies are retained as alternates.

When adding pages update the chapter starts, printed cross-references, index and pagination checks together. Keep proposals separate until the underlying story is adopted.

## Extended edition

* chronicle.txt supplies 96 interpretations on pages 118–213. Each line gives chapter, title, plate ID, prose and source.
* cabinet.txt and notes.txt pair 48 concept paintings with simplified motion studies on pages 214–309. The cabinet fields give title, painting brief, [Brass & Bone](../Brass/Brass-and-Bone.pdf) page, model, parameters, input, output and two story beats. kinematics.py draws the two positions.
* tales1.txt through tales3.txt give nine stories on pages 310–489. Each line holds the story, spread title, inscription and prose. scenes.txt gives the matching painting briefs. The v series runs from 000 through 047 for the cabinet and 048 through 137 for the tales.
* routes.txt supplies pages 490–497. The three linked passages follow the title and comma-separated page numbers.
* book.py runs collection500.py in the book layout context. Run python Docs/Rainbook/check500.py after rebuilding to check navigation, references and the order of the illustrations. The PDF opens best downloaded in a two-page view with the cover displayed separately.

## Government steam

This edition includes [Vespers](Vespers.md) on pages 501–508 and eight historical machines with Vey adaptations on pages 509–516. The source line on each machine page opens the reference. The paintings are original interpretations of the equipment in Vey. The Eda Venn case remains a proposal. See vespers.txt, engines.txt, steam.py and plates v138–v153. The original 500 page numbers are unchanged.

## Illustrated reader’s edition

The first 516 page numbers stay fixed. The guide starts at 517, ten proposed inventions at 525, the eight alternate designs for the choir shad at 535 and the linked glossary at 537. The selected shad is v158. It appears in the comparison and on page 502. Plates v139, v140 and v145 remain in the archive as previous designs. The guide, glossary and inventions use reader.txt, glossary.txt and inventions.txt through guide.py.

The authoritative print headings are in names.txt. A page number starts a sequence. Names advance one page at a time except in the cabinet and stories, where each spread takes two pages. The optional second field gives the technical name. The build uses labels.py to carry these titles into the spread, contents, bookmarks and guide. Earlier manuscript titles remain available as working titles. Run python Docs/Rainbook/book.py and then python Docs/Rainbook/check500.py.
