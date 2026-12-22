# How the edition is produced

Volume order: 2nd edition Vol. I (done Dec 2026), Vol. II, Vol. III, then the 1875 one-volume 1st edition.

## Tools
`tools/prep V A B` prints the London OCR of pages A-B of volume V, the word differences against the New York printing, and saves page images to `/tmp/img/vVlon_pN.jpg`. `python3 -c "import pages; pages.prep_image('V',N,'ny')"` (run inside `tools/`) saves the New York image. Source OCR and page maps are in `/mnt/project-files/pope-compendium/sources/`.

## Per page
1. Read the OCR and the London page image (resize to ~900 px wide). Check italics, small caps, side-notes, margin references, Greek and Hebrew on the image.
2. Check every flagged London/New York difference on the images. Check doubtful margin references against the verse text, and against the New York image.
3. Write the page into the chapter file following EDITORIAL.md, with `[]{.pb n="N"}` at the exact word where the page turns.
4. Put footnotes in `NN-name.notes` beside the chapter while it is in progress (ids `[^pPAGE-N]`).

## Chapter end
Merge notes onto the end of the chapter, check that every footnote reference has one definition, check page numbers are continuous, build with `pandoc` (no unintended `<ol>` lists: escape `1\.` where a numbered paragraph has no side-note), commit and push.

Working copy: `/mnt/project-files/pope-compendium/edition/` (copy into a clone of this repo to push).
