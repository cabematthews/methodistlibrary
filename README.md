# Methodist Library

Digital editions of John Wesley and the Methodist theologians, edited by Cabe Matthews.

The site's address is <https://cabematthews.com/methodistlibrary/>.

## Layout

- `authors/<folder>/author.toml`: one author, with their works and volumes. The folder name is also the web address, such as `/methodistlibrary/rwatson/`.
- `authors/<folder>/...`: the texts in Pandoc Markdown, one folder per volume and one file per chapter (`01-name.md`, `02-name.md`).
- `EDITORIAL.md`: markup and rules for all the texts.
- `site/`: the website's code.
- `logo/`: the library's logo.

The front page lists the authors by year of birth, each with a portrait, dates and a tagline.
## William Burt Pope

Pope is edited in his own repository, [cabematthews/wbpope](https://github.com/cabematthews/wbpope), and `authors/wbpope/` is a copy of it. The publishing workflow brings the copy up to date about once an hour, and whenever anything is merged here. **Do not edit the copy**: changes there are overwritten. Only `author.toml` belongs to this repository. `tools/sync-pope` does the copying.

His pages are built by his own `site/build.py`, so they are the same as at <https://cabematthews.com/wbpope/>, with a link back to the library. New books of his appear on the front page by themselves if their entry in his `EDITIONS` list has a `book` title.

## Adding a volume

Put its chapters in a folder and describe it in `author.toml`:

```toml
name = ["First names", "Surname"]
born = 1700
dates = "1700–1770"
tagline = "A few words on who the author was"   # optional; on the front page and the author's page

[portrait]                  # optional; without it the site shows the library's shield in grays
file = "portrait.jpg"       # in the author's folder, 720 × 800 pixels
alt = "Engraved portrait of the author"
caption = "From *Title of the Book* (London, 1800)"
source = "https://archive.org/details/..."      # the page of the scan

[[works]]
title = "Title of the Work"
note = "A short line under the title (optional)"
unit = "sermon"             # optional; what the site calls a chapter of this work (files named 00-… are not counted)
numbered = true             # optional; also lists the chapters by number and by title ("## Sermon 55. On the Trinity") on the author's page

[[works.volumes]]
id = "title1"               # begins every link to this volume: #title1-p25
label = "Vol. I"
cite = "Title, Vol. I"      # used in search results and indexes
title = "Volume I (London, 1750)"
ref = "(London: Publisher, 1750), 1:"   # what a citation has between title and page
scan = "archive.org id"     # optional; page numbers link to it
folder = "title/vol1"
```

A volume with no chapters yet is shown as in preparation. Each chapter begins with its title and needs at least one page number:

```markdown
---
title: "Chapter title"
---

[]{.pb n="1"}

# Chapter title
```

Scripture references are given in Arabic numerals ("Rom. 8:3"). After adding a text, run `python3 site/arabic.py`, which changes any Roman ones; pull requests are checked for them.

Ids, folder names and file names become part of links that readers cite, so they should not change once published.

## Website

`python3 site/build.py` builds the site into `site/_site/` (needs pandoc and Python 3.11 or later with beautifulsoup4). To look at it, run `python3 -m http.server -d site/_site`. `.github/workflows/pages.yml` builds every pull request as a check, and publishes the site each time a change is merged into `main` or arrives from the Pope repository.

In a chapter, every heading below the title can be clicked to fold or open its section (`foldSections` in `site/reader.html`; Pope's `site/template.html` has the same code). Links to a page, note or passage open the section it is in.

The Scripture indexes build themselves: one for each author, and one for all of them at `scripture/`. A new volume or author enters both as soon as its text is here. `EDITORIAL.md` says what has to be marked in the text. An author with his own site code supplies `content/scripture.json`.

Pope's side-by-side comparison of editions, Catechism question links and linked General Index are in his own build, and are not available to other authors yet.

## License

The original texts are in the public domain. The editorial work and the website are © 2026 Cabe Matthews, licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See `LICENSE`.
