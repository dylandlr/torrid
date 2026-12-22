# Torrid • The Last Storm

[Volume I · Illustrated PDF](Torrid-The-Last-Storm.pdf) · [Phone and e-reader edition · EPUB](Torrid-The-Last-Storm.epub) · [Art by page](register.tsv)

[Design research, visual influences and editorial review](DesignStudy.md) · [Begin with the eight-page guide](Torrid-The-Last-Storm.pdf#page=517) · [Glossary](Torrid-The-Last-Storm.pdf#page=537)

In Vey, the last rainstorm hangs over a dry canal. So does a ferry with forty-three people aboard. The hospital and the growers have each bid everything they have for the rain. The last person to touch it casts the deciding vote.

Open either edition anywhere. For the auction, try page 5. For the machine that cheats an apprentice out of two hours’ pay, turn to 214. To meet the fish that powers the government, turn to 502. Both editions use the same 540 page numbers. In the EPUB you can change the type size and a numbered entry can take several screens. Download the files to read them. In the PDF, choose a two-page view with the cover displayed separately to place each painting beside its story.

The book draws on [Vey](../Vey.md), [Greater Vey](../GreaterVey.md), [Ash Stairs](../AshStairs.md), the playable story in the local game files and the project art archive. Pages 39–45 are mutually exclusive futures. Pages 69–97 are a proposed story drawing on [world studies](../VeyStory/World.md). Pages 98–109 tell a second proposed story in neighbours.txt, illustrated by n50 through n61. Pages 110–115 contain proposed city plans drawn by urban.py with historical sources linked on each page. Pages 116–117 link to the extended collection. See the [editorial review](Review.md) for continuity checks and recommended routes. The index for the opening chapters is on page 498. No game content changes with this edition.

## Revising the book

On Windows the print build needs Python, Pillow, pypdf, ReportLab, Georgia and Consolas. The EPUB also uses Poppler’s `pdftoppm` on the search path. To build and check both editions offline, run

```
python Docs/Rainbook/book.py --epub
python Docs/Rainbook/check500.py --epub
```

Omit `--epub` from both commands for a print proof. The build writes the PDF and art register. The manuscript files use one entry per line and vertical bars between fields. A literal backslash followed by n starts a paragraph.

* witnesses.txt holds the opening cast, endings and three workshop entries in title, text, source order.
* atlas.txt and works.txt hold title, space-separated plate IDs, text and source. An @ number selects a numbered witness entry.
* proposals.txt holds title, category, story and marginal note. Plate numbers n0 through n28 follow this order. The cover is n29. Paintings n30 through n49 interpret existing material.
* plates.tsv identifies the originals behind the compressed publication copies. Purely numeric IDs refer to project assets. The register maps these to pages in placement order. Some archive studies are retained as alternates.

When adding pages update the chapter starts, printed cross-references, index and pagination checks together. Keep proposals separate until the underlying story is adopted.

## Extended edition

* chronicle.txt supplies 96 interpretations on pages 118–213. Each line gives chapter, working title, plate ID, prose, source and a short description of what the picture shows. The o plates reproduce project captures in WebP. The print build converts them in memory for PDF readers.
* cabinet.txt and notes.txt pair 48 concept paintings with simplified motion studies on pages 214–309. The cabinet fields give title, painting brief, [Brass & Bone](../Brass/Brass-and-Bone.pdf) page, model, parameters, input, output and two story beats. Each note has a plain-language explanation and a question. motion.py supplies the measurements for both editions. kinematics.py draws the two positions.
* tales1.txt through tales3.txt give nine stories on pages 310–489. Each line holds the story, spread title, inscription and prose. scenes.txt gives the matching painting briefs. captions.txt supplies the 90 linked picture captions in the same order. The v series runs from 000 through 047 for the cabinet and 048 through 137 for the tales.
* routes.txt supplies pages 490–497. The linked passages follow the title and comma-separated page numbers. Page 497 links to all nine tales.
* book.py runs collection500.py in the print layout. pocket.py uses the same paragraphs and illustrations for reflowable reading. It retains the print page numbers, puts paired views in reading order and adds native text tables under the diagrams. The build checks the EPUB pages, text, image references, internal links and archive integrity. check500.py reads the finished PDF to compare the text, references and artwork with the manuscript.

## Government steam

This edition includes [Vespers](Vespers.md) on pages 501–508 and eight historical machines with Vey adaptations on pages 509–516. The source line on each machine page opens the reference. The paintings are original interpretations of the equipment in Vey. The Eda Venn case remains a proposal. See vespers.txt, engines.txt, steam.py and plates v138–v153. The original 500 page numbers are unchanged.

## Illustrated reader’s edition

The first 516 page numbers stay fixed. The guide starts at 517, ten proposed inventions at 525, the eight alternate designs for the choir shad at 535 and the linked glossary at 537. The selected shad is v158. It appears in the comparison and on page 502. Plates v139, v140 and v145 remain in the archive as previous designs. The guide, glossary and inventions use reader.txt, glossary.txt and inventions.txt through guide.py.

The public headings for the opening chapters, archive, cabinet, tales and government steam are in names.txt. A page number starts a sequence. Names advance one page at a time except in the cabinet and stories, where each spread takes two pages. The optional second field gives the technical name. The build uses labels.py to carry these titles into the spread, contents, bookmarks and guide. Earlier manuscript titles remain available as working titles.
