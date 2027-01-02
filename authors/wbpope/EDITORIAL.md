# Editorial conventions

## Markup
| Feature | Markup |
| --- | --- |
| Pope's headings | `#` part, `##` chapter or main section, `###` sub-section, `####` minor head |
| Large-type summary statement | `::: thesis` ... `:::` |
| Pope's smallest run-in heads (when a fifth heading level is already in use) | `[Wonderful Works of God]{.minor-head}` |
| Margin topic note | `[Spirituality.]{.side}` at the point where it stands |
| Margin scripture reference | `[John 4:24.]{.ref}` after the words it stands beside |
| Small capitals | `[God is Spirit]{.sc}` |
| Reference of a discourse's text | `[1 [John]{.sc} 5:10.]{.epi}` after the text |
| Scripture reference that does not name its book | `[verse 12]{.iref to="Rom. 9:12"}`: says what it means, for the Scripture index (see below) |
| Reference that keeps its Roman numerals, because it is quoted as printed | `[Rom. xv. 19]{.as-printed}`; not needed where it stands alone in quotation marks in an editor's note |
| Italic (scripture quotations, emphasis) | `*...*` as printed |
| Greek / Hebrew | `[...]{lang=grc}` / `[...]{lang=he}` |
| Original page break | `[]{.pb n="288"}` at the first word of the page |
| Paragraph label (for 1875 comparison) | `[]{#label}` at the start of the paragraph, or at the word where a passage matching 1875 begins; the same label in both editions ; two labels together (`[]{#a}[]{#b}`) mark two 1875 paragraphs joined in the second edition; a second-edition paragraph with no 1875 match still gets its own label (from its margin note) |
| Question in the Higher Catechism | `[2. Then is the testimony to the Trinity a testimony also to the Unity?]{.q #p72-q2}`: page and number; a number that occurs twice on a page (because a new section begins there) takes `b`, then `c` |
| Scripture passage set at the head of a prayer (*The Prayers of St. Paul*) | `> "..."—[1 Thess. 3:12, 13.]{.epi}` |
| Editorial note | footnote beginning `Ed.:` |
| Translation | footnote beginning `Tr.:` |
| New York 1881 difference | footnote beginning `NY:` |
| Third-edition difference (*The Person of Christ*) | footnote beginning `1885:` |
| Words commented on (the commentaries) | `**...**` |
| Section title supplied from Pope's own Analysis (*The Person of Christ*) | `[The Old Testament]{.supplied}`, shown in square brackets |

### The index of Scripture references

`site/scripture.py` finds the references by itself: in the margin, in the running text, in headings and in the author's notes. The same file serves the Methodist Library (`site/scripture.py` in cabematthews/methodistlibrary): when one copy is changed, change the other. Only a few things have to be marked in the text:

- A reference that does not name its book: `[verse 12]{.iref to="Rom. 9:12"}`, `[21.]{.ref to="1 Cor. 1:21"}`. The word printed stays as it is.
- Something that is not a Scripture reference, or must stay out: `{.iref to=""}`.
- The text of a sermon and the verses that a commentary explains: `{.epi}`, or `{.iref .main to="1 John 1:1"}`. Their pages are in bold in the index.
- An editor's note counts only where the reference in it is marked `{.iref}`, where it holds nothing but references, or where it is a translation (`Tr.:`). These pages stand in square brackets in the index.

Quotations that carry no reference, in the text or in a note, are not in the index.

### The index of names

`site/names.py` finds the persons named in the text, and the table `site/names.txt` says who is who: one line for each person, with every spelling that means that person. Nothing is marked in the text itself. `site/names.py` holds nothing about one author, so that it can serve the Methodist Library too.

- Persons of the Trinity are entered under "Father", "The Son" (with "Jesus", "Christ", "Messiah" and "Immanuel", which have cross-references to it) and "Holy Spirit" (with "Holy Ghost" and "the Spirit"). "God" is left out, and so are other titles such as "the Redeemer" and "the Lord". Other uses of these words (the church Fathers, a human spirit, "God is a Spirit", the Prodigal Son) are not counted.
- Where one name belongs to several persons, the table gives the chapters or pages for each: "John" is the Apostle, except on the pages where he is the Baptist.
- A Scripture reference ("John 4:24") and a book ("the Epistle to Titus", "the Book of Job") do not count as naming the person. Schools and adjectives ("Arian", "Calvinism", "Wesleyan"), the gods of other religions, and publishers and printers are left out, as are some names in Ezra and Nehemiah that occur only in lists.
- Names that stand only in an editor's note are in square brackets in the index. For persons in Scripture the editor's notes are not counted.
- A new text enters the index by itself, but new persons must be added to the table.

## Rules (decided with Rev. Matthews, Dec. 2026)
1. Keep Pope's spelling, capitals and punctuation.
2. Rejoin words broken at line ends; keep Pope's own hyphens.
3. Fix OCR misreadings silently. Every change to what the printer set is footnoted.
4. Every editorial judgment call is footnoted where it is made, with the evidence.
5. Every difference between London and New York is footnoted. Where New York corrects a slip, its reading goes in the text and the London reading in the note.
6. Greek, Hebrew and Latin are translated in `Tr.` footnotes.
7. Keep all margin notes and the original page numbers.
8. Sharpest scan is the final check; doubts are footnoted.
9. A full stop missing at the end of a side-note (where the printer dropped it) is supplied without a note.
10. Running heads, printer's signatures and the volume contents pages are not reproduced (contents are regenerated).
11. Where the editor is sure the text is wrong (for example a scripture reference that does not match the verse quoted), it is corrected in the text even if both printings agree, and the original reading is given in the note. Where there is doubt, the text is left as printed and the doubt noted.
12. Scripture references have the chapter in Arabic numerals, with a colon before the verse ("Rom. 8:3, 4"), where the old printings have Roman numerals ("Rom. viii. 3, 4"). Pope's names and abbreviations for the books of the Bible, and the order and punctuation of the verses, are kept. This change is not footnoted. A reference that a note quotes as a misprint or a variant of a printing stays as printed. References to other books than the Bible (and the Apocrypha) keep their Roman numerals. `site/arabic.py` makes the change, and `site/arabic.py --check` lists any that were missed. (Decided with Rev. Matthews, 29 December 2026.)

## How New York is collated
Every page of New York is compared word for word with London by machine (OCR text of both scans), and every word that differs is checked against the page images. Differences in punctuation alone, or a stop missing through worn type, are hard to catch this way: where one is noticed on the images it is footnoted, but the collation does not claim to be complete for punctuation. The OCR reads the margins poorly, so margin references are compared by machine only roughly; any margin reference that looks wrong in London is checked on the New York page image.

## The Higher Catechism
The London printing of 1883 is the text, and the rules above apply to it. A few things are particular to this book:

- Pope's question numbers begin again at every section, so a question is cited by page and number ("p. 72, q. 2").
- New York was set afresh from London. It moves the scripture references from the margin into the block of text and sometimes divides the paragraphs differently. London is followed in both, and these differences of layout are not footnoted. Differences of wording are.
- The half-titles and the chapter headings often word the same title differently. Both stand as printed.
- The links from its sections to the Compendium are the editor's, not Pope's. They go to the second edition, and are chosen by subject.

## The Person of Christ
The second edition (London, 1875) is the text, because it is the one Pope enlarged. The third edition (London, 1885) is the witness: it makes about forty changes of wording, most of them in the lecture. The rules above apply. A few things are particular to this book:

- 1885 was set afresh, with page numbers of its own. The page numbers here are those of 1875.
- The two editions were compared word for word by machine, and every real difference of wording was checked on the page images. Pope's revisions are footnoted and the 1875 wording stays in the text; where 1885 only corrects a slip, its reading goes in the text and the 1875 reading in the note. Differences of punctuation and capitals, "&c." printed as "etc.", italics printed as small capitals, and the page numbers in the headings of the Notes are not footnoted.
- The text was established by comparing several machine readings, of 1875 and of 1885, and every page was then read against its page image.
- The corrections in the list of errata printed in 1875 are made in the text, with a note at each place.
- Pope heads the main sections with numerals only. Their titles, in square brackets, are supplied from his Analysis. His smaller divisions can be found from the Analysis, where every page number is a link.
- Long quotations that Pope prints in small type in the Notes are set as block quotations.
- Every Scripture reference with a chapter and verse was checked by machine against the verse, and the doubtful ones by hand.
- The links to the Compendium are the editor's, not Pope's, and are kept in `person-of-christ/compendium-links.tsv`.

## The Prayers of St. Paul
The only printing known is London, 1876, so there is no second printing to collate. Two copies of it were read against each other by machine, and every page was read against the page images of the sharper copy (Princeton). The rules above apply. A few things are particular to this book:

- The passage of Scripture that Pope prints in small type at the head of each prayer is set as a block quotation.
- The printer sets the first word of most chapters and some sections in small capitals. That is his house style, not Pope's emphasis, and it is not reproduced. Small capitals elsewhere are kept.
- The half-titles (pp. 1, 39, 69, 103) only list the chapters that follow. They are not reproduced, and their names stand as the group headings in the contents.
- Pope's margin holds Scripture references only. Each one was checked against the words it stands beside.

## The Inward Witness and Other Discourses
The London printing of 1885 is the only one known to the editor, and only one scan of it was found, so there is no second printing to collate. The text was read twice by machine and every page was then checked against its page image. The rules above apply. A few things are particular to this book:

- The book has no margin notes. The text of each discourse stands at its head, and its reference is marked `[...]{.epi}` so that it enters the index of Scripture references.
- Pope's own notes on where a discourse was preached, printed at the foot of its first page, are given as footnotes to the title, without `Ed.:`.
- Pope quotes Scripture freely, sometimes in the Revised Version's wording and sometimes in his own. This is not footnoted, except where the wording looks like a slip.
- The titles follow the contents page in their capitals.

## Discourses on the Kingdom and Reign of Christ
Only one printing (Manchester, 1869) and one scan of it are known to the editor, so there is no second printing to collate. The text was read twice by machine, every page was then checked against its page image, and the finished text was compared again with both machine readings. The rules above apply. A few things are particular to this book:

- The book has no margin notes. The text of each discourse stands at its head, with its reference marked `[...]{.epi}` so that it enters the index of Scripture references.
- The printer is not consistent with hyphens ("selfsacrifice", "Godman" beside "God-man") or capitals. The words stand as printed, without a note.
- Pope quotes Scripture freely, in italics and without references. This is not footnoted, except where the wording looks like a slip.
- Letters that are worn or broken in this copy but not in doubt are restored without a note.

## Sermons, Addresses, and Charges
Only one printing (London, 1878) and one scan of it are known to the editor, so there is no second printing to collate. The text was read three times by machine, every page was then read against its page image, and the finished text was compared again with all three machine readings. The rules above apply. A few things are particular to this book:

- The book has no margin notes. The text of each sermon stands at its head, with its reference marked `[...]{.epi}` so that it enters the index of Scripture references.
- The bracketed line under a title, saying where the piece was delivered and who asked for it, is given as a footnote to the title, without `Ed.:`.
- The address at the funeral of John Lomas (pp. 56-63) follows the third sermon, as in the book, and has no number of its own.
- Pope's numbered divisions run on in the paragraph and are not made into headings.
- On pp. 209-212 the running head changes to "The Love of the Trinity in the Atonement". Running heads are not reproduced.
- The printer is not consistent with hyphens ("turningpoint", "neverceasing"). The words stand as printed, without a note.
- Pope quotes Scripture freely, mostly without references. This is not footnoted, except where the wording looks like a slip.
- Letters that are worn or broken in this copy but not in doubt are restored without a note.

## Essays and Addresses; Short Sermons and Magazine Pieces
Pieces that were printed apart, in pamphlets, in the *Wesleyan-Methodist Magazine* and in volumes by several hands, are gathered in `essays/` and `short-sermons/` in order of date. Only one printing of each is used. Each was read twice by machine, then every page was read against its page image, and the finished text was compared again with the machine readings. The rules above apply. A few things are particular to these pieces:

- Page numbers repeat from piece to piece, so a page is linked and cited by piece ("The Dawn", p. 14; `#ss-dawn-p14`). The citation and the scan of each piece are in its front matter (`cite`, `scan`, `scan_leaf`).
- What the title page or the magazine's heading adds to the title is given in a footnote to the title. Matter on the same pages that is not Pope's is left out, and the note says so.
- *The Abiding Word* has no printed date; the note to its title gives the evidence.
- *Methodist Doctrine* was printed in New York and keeps its American spelling.
- The printer's house style of setting the first words of a piece in small capitals is not reproduced.
- Pope's own footnotes have no `Ed.:`, as elsewhere.
- Pope quotes Scripture freely, mostly without references. This is not footnoted, except where the wording looks like a slip.
- Letters that are worn or broken in the copy used but not in doubt are restored without a note.

## The Lordship of the Incarnate Redeemer
The third edition of the Discourses (1880) has this new title and adds two chapters, XX and XXI. Only these two are given, in `discourses-1880/`, with the page numbers of 1880. The rest of that edition has not been found in a scan, so it is not known here how far Pope changed the discourses of 1869. The printer's "selfrenouncing" beside "self-denial" stands without a note.

## The Memoirs
Each memoir is known to the editor in one printing, so there is nothing to collate. Every page was read against its page image. The rules above apply. The memoir of Hannah stands before the second edition of his *Introductory Lectures*; only the title page and the memoir are given, not Hannah's lectures.

## The Commentaries
Both are Pope's share of a commentary by several writers. Every page that holds his work was read against its page image. The rules above apply. A few things are particular to them:

- The Bible text printed above the notes, with its marginal readings and references, is not reproduced. Pages that hold nothing else are passed over, so their numbers are missing. Running heads are not reproduced.
- The words commented on are printed in bold, as in the originals.
- In the Epistles of John, the headings that stand over the Bible text are kept, as `##`. The subsections of the notes are `###`.
- Ezra and Nehemiah are credited to Pope alone on the title page and in the contents of Ellicott's volume.
- **The Epistles of John are credited to Pope and William F. Moulton together**, and the volume does not say who wrote what. Pope's biographer, R. W. Moss, speaks of "his own treatment of the Epistles, incorporated in Schaff's Commentary on the New Testament"; the *Dictionary of National Biography* (1912 supplement) also names the work as Pope's; and the introduction leans on Haupt's book on the First Epistle, which Pope translated. Nothing was found that gives any part to Moulton. The whole is therefore included, and the joint credit is kept in a note and in the citations.

## Work in progress
While a chapter is being transcribed, its footnotes are collected in a `.notes` file beside it and moved to the end of the chapter when the chapter is finished.
