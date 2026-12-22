# Methodist Library

Digital editions of John Wesley and the Methodist theologians, edited by Cabe Matthews.

The site's address is <https://cabematthews.com/methodistlibrary/>.

## Layout

- `authors/<folder>/author.toml`: one author, with their works and volumes. The folder name is also the web address, such as `/methodistlibrary/rwatson/`.
- `authors/<folder>/...`: the texts in Pandoc Markdown, one folder per volume and one file per chapter (`01-name.md`, `02-name.md`).
- `EDITORIAL.md`: markup and rules for all the texts.
- `site/`: the website's code.

The front page lists the authors by year of birth. William Burt Pope's edition is still in its own repository, [cabematthews/wbpope](https://github.com/cabematthews/wbpope), and the front page links to it.

## Adding a volume

Put its chapters in a folder and describe it in `author.toml`:

```toml
name = ["First names", "Surname"]
born = 1700
dates = "1700–1770"

[[works]]
title = "Title of the Work"
note = "A short line under the title (optional)"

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

Ids, folder names and file names become part of links that readers cite, so they should not change once published.

## Website

`python3 site/build.py` builds the site into `site/_site/` (needs pandoc and Python 3.11 or later with beautifulsoup4). To look at it, run `python3 -m http.server -d site/_site`. `.github/workflows/pages.yml` builds every pull request as a check, and publishes the site each time a change is merged into `main`.

Pope's side-by-side comparison of editions, his Catechism's question links and his linked General Index are not in this build yet. They stay in the Pope repository until his texts move here.

## License

The original texts are in the public domain. The editorial work and the website are © 2026 Cabe Matthews, licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See `LICENSE`.
