# Torrid • The Last Storm

[Read Volume I](Torrid-The-Last-Storm.pdf) · [Page-by-page art register](register.tsv)

The book follows the sale in [Vey](../Vey.md), the city in [Greater Vey](../GreaterVey.md) and [Ash Stairs](../AshStairs.md), and the project art archive. Pages 39–45 are mutually exclusive futures. Pages 69–97 are a proposed story drawing on [world studies](../VeyStory/World.md). Pages 98–109 tell a second proposed story in neighbours.txt, illustrated by n50 through n61. Pages 110–115 contain proposed city plans drawn by urban.py with historical sources linked on each page. The index starts on page 116. No game content changes with this edition.

## Revising the book

Run `python Docs/Rainbook/book.py` with Pillow, pypdf, ReportLab, Georgia and Consolas on Windows. This rebuilds the PDF and register offline. The manuscript files use one entry per line and vertical bars between fields. A literal backslash followed by n starts a paragraph.

* witnesses.txt holds the opening cast, endings and three workshop entries in title, text, source order.
* atlas.txt and works.txt hold title, space-separated plate IDs, text and source. An @ number selects a numbered witness entry.
* proposals.txt holds title, category, story and marginal note. Plate numbers n0 through n28 follow this order. The cover is n29. Paintings n30 through n49 interpret existing material.
* plates.tsv identifies the originals behind the compressed publication copies. Numbers without an n refer to project assets. The register maps these to pages in placement order. Some archive studies are retained as alternates.

When adding pages update the chapter starts, printed cross-references, index and pagination checks together. Keep proposals separate until the underlying story is adopted.
