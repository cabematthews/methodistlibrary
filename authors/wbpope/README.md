# William Burt Pope, *A Compendium of Christian Theology*

A digital and print edition of Pope's *Compendium*, prepared for Rev. Matthews.

- **Base text:** second edition, revised and enlarged (London: Wesleyan Conference Office; Vol. I 1879, Vol. II 1877, Vol. III 1879).
- **Witness:** New York printing (Phillips & Hunt; Cincinnati: Cranston & Stowe, 1881). Every difference from London is footnoted.
- **Comparison text:** first edition (London, 1875, one volume), in `ed1875/`, with paragraph labels shared with the second edition.

- **Also here:** *A Higher Catechism of Theology* (London: T. Woolmer, 1883), complete in `catechism/`, collated with the New York printing (Phillips & Hunt, 1884).
- **Also here:** *The Person of Christ* (2nd ed., London: Wesleyan Conference Office, 1875), complete in `person-of-christ/`: the Fernley Lecture of 1871, two essays and notes, collated with the third edition (1885).
- **Also here:** *The Prayers of St. Paul* (London: Wesleyan Conference Office, 1876), complete in `prayers/`.
- **Also here:** *The Inward Witness and Other Discourses* (London: T. Woolmer, 1885), complete in `inward-witness/`: seventeen sermons and charges.
- **Also here:** *Discourses on the Kingdom and Reign of Christ* (Manchester: Palmer & Howe, 1869), complete in `discourses/`.
- **Also here:** *Sermons, Addresses, and Charges* (London: Wesleyan Conference Office, 1878), complete in `sermons-addresses/`: nineteen pieces from Pope's year as President of the Conference.
- **Also here:** the two chapters added to the *Discourses* in the third edition, *The Lordship of the Incarnate Redeemer* (London, 1880), in `discourses-1880/`.
- **Also here:** *Essays and Addresses*, five pieces printed apart from 1867 to 1882, in `essays/`.
- **Also here:** *Short Sermons and Magazine Pieces*, eight pieces printed apart from 1852 to 1869, in `short-sermons/`.
- **Also here:** Pope's memoirs of John Fernley (1874), John Hannah (1875) and James Heald (1876), complete in `memoirs/`.
- **Also here:** Pope's commentary on Ezra and Nehemiah, from Ellicott's *Old Testament Commentary for English Readers*, Vol. III (London: Cassell, 1883), in `ezra-nehemiah/`: introductions and notes, without the Bible text.
- **Also here:** the commentary on the Epistles of John credited to Pope and William F. Moulton, from Schaff's *International Illustrated Commentary on the New Testament*, Vol. IV (New York: Scribner, 1890), in `epistles-of-john/`: introductions and notes, without the Bible text.

Files are Pandoc Markdown. See `EDITORIAL.md` for the conventions and rules, and `SOURCES.md` for the scans used.

## Website

`site/scripture.py` makes the index of Scripture references, which covers every work. `site/names.py` makes the index of names from the table `site/names.txt`. `python3 site/build.py` builds the reading website into `site/_site/` (needs pandoc and Python's beautifulsoup4). It has one page per chapter with Pope's page numbers, margin notes and footnotes, a go-to-page box for citations (links like `#v1-p306`), and a side-by-side comparison of the editions for passages that carry paragraph labels (`COMPARE` in `site/build.py`). In the Higher Catechism every question can be cited by page and number (links like `#hc-p72-q2`), and its sections link to the matching parts of the Compendium; those links are the editor's and are kept in `catechism/compendium-links.tsv`. The output is a plain static folder that any web host can serve.

The public site is at <https://cabematthews.com/wbpope/>. `.github/workflows/pages.yml` rebuilds and publishes it with GitHub Pages each time a change is merged into `main`.

## License

Pope's text is public domain. The editorial work and the website are © 2026 Cabe Matthews, licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See `LICENSE`.
