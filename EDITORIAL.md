# Editorial conventions

These hold for every author in the library. They were worked out for the edition of William Burt Pope. What is particular to one author goes in `authors/<folder>/EDITORIAL.md`, beginning at a `##` heading.

## Markup
| Feature | Markup |
| --- | --- |
| Headings | `#` part, `##` chapter or main section, `###` sub-section, `####` minor head |
| Large-type summary statement | `::: thesis` ... `:::` |
| Half-title or list of a chapter's sections | `::: half-title` ... `:::` |
| Smallest run-in heads | `[Wonderful Works of God]{.minor-head}` |
| Margin topic note | `[Spirituality.]{.side}` at the point where it stands |
| Margin scripture reference | `[John 4:24.]{.ref}` after the words it stands beside |
| Scripture reference printed in the line | nothing to mark: it stays where it is and goes into the Scripture index |
| Scripture reference that does not name its book | `[verse 12]{.iref to="Rom. 9:12"}`: says what it means, for the Scripture index (see below) |
| Small capitals | `[God is Spirit]{.sc}` |
| Questions at the end of a chapter | `::: questions` ... `:::`, one paragraph to a question |
| Reference that keeps its Roman numerals, because it is quoted as printed | `[Rom. xv. 19]{.as-printed}`; not needed where it stands alone in quotation marks in an editor's note |
| Italic | `*...*` as printed |
| Greek / Hebrew | `[...]{lang=grc}` / `[...]{lang=he}` |
| Original page break | `[]{.pb n="288"}` at the first word of the page |
| Paragraph label, for links | `[]{#label}` at the start of the paragraph |
| Footnote | `[^p288-1]` in the text, `[^p288-1]: ...` at the end of the file |
| The author's own footnote | footnote with no prefix; shown with a black mark |
| Passage added by the original book's editor (Summers) | `::: tigert` ... `:::` |
| Editorial note | footnote beginning `Ed.:` |
| Translation | footnote beginning `Tr.:` |

### The index of Scripture references

`site/scripture.py` finds the references by itself: in the margin, in the running text, in headings and in the author's notes. The same file serves Pope's own site (`site/scripture.py` in cabematthews/wbpope): when one copy is changed, change the other. Only a few things have to be marked in the text:

- A reference that does not name its book: `[verse 12]{.iref to="Rom. 9:12"}`, `[21.]{.ref to="1 Cor. 1:21"}`. The word printed stays as it is.
- Something that is not a Scripture reference, or must stay out: `{.iref to=""}`.
- The text of a sermon and the verses that a commentary explains: `{.epi}`, or `{.iref .main to="1 John 1:1"}`. Their pages are in bold in the index.
- An editor's note counts only where the reference in it is marked `{.iref}`, where it holds nothing but references, or where it is a translation (`Tr.:`). These pages stand in square brackets in the index.

Quotations that carry no reference, in the text or in a note, are not in the index.

## Rules
1. Keep the author's spelling, capitals and punctuation.
2. Rejoin words broken at line ends; keep the author's own hyphens.
3. Fix OCR misreadings silently. Every change to what the printer set is footnoted.
4. Every editorial judgment call is footnoted where it is made, with the evidence.
5. Greek, Hebrew and Latin are translated in `Tr.` footnotes.
6. Keep all margin notes and the original page numbers.
7. The sharpest scan is the final check; doubts are footnoted.
8. Running heads, printer's signatures and the contents pages are not reproduced (contents are regenerated).
9. Where the editor is sure the text is wrong (for example a scripture reference that does not match the verse quoted), it is corrected in the text and the original reading is given in the note. Where there is doubt, the text is left as printed and the doubt noted.
10. Scripture references have the chapter in Arabic numerals, with a colon before the verse ("Rom. 8:3, 4"), where the old printings have Roman numerals ("Rom. viii. 3, 4"). The author's names and abbreviations for the books of the Bible, and the order and punctuation of the verses, are kept. This change is not footnoted. A reference that a note quotes as a misprint or a variant of a printing stays as printed. References to other books than the Bible (and the Apocrypha) keep their Roman numerals. `site/arabic.py` makes the change, and `site/arabic.py --check` lists any that were missed.
