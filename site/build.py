#!/usr/bin/env python3
"""Build the Methodist Library website.

    python3 site/build.py            # writes site/_site/

Needs pandoc and Python 3.11+ with beautifulsoup4. The output is a static
folder: index.html (the list of authors) and one folder for each author, with
index.html (the reader) and content/*.html (one fragment per chapter).
Each author is described in authors/<folder>/author.toml; see README.md.
"""
import hashlib, html, json, re, shutil, subprocess, sys, tomllib
from pathlib import Path
from bs4 import BeautifulSoup
from scripture import BOOKS, Ref, book_list, book_page, book_slug, counts, references, write_author_index

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = SITE / "_site"
LOGO = ROOT / "logo"
URL = "https://cabematthews.com/methodistlibrary/"


def template(name):
    """A page template. The link to the stylesheet carries a mark of its contents,
    so that browsers never show a new page with an old, saved stylesheet."""
    mark = hashlib.sha256((SITE / "style.css").read_bytes()).hexdigest()[:8]
    return (SITE / name).read_text().replace('style.css">', f'style.css?v={mark}">')


def icons(root):
    """The links that give a page the library's book and flame in the browser tab and on a phone's
    home screen. ?v= makes browsers fetch a changed icon: raise it with each new drawing. root leads back to the front page."""
    return (f'<link rel="icon" href="{root}logo/icon.png?v=3" sizes="96x96" type="image/png">\n'
            f'<link rel="icon" href="{root}logo/icon.svg?v=3" type="image/svg+xml">\n'
            f'<link rel="apple-touch-icon" href="{root}logo/touch-icon.png?v=5">')


def copy_logo():
    """The parts of the logo that the site shows. logo/README.md describes the files."""
    (OUT / "logo").mkdir()
    for f, name in (("stained-glass-banner.svg", "banner.svg"), ("stained-glass-header.svg", "header.svg"),
                    ("stained-glass-icon.svg", "icon.svg"), ("stained-glass-icon.png", "icon.png"),
                    ("stained-glass-touch-icon.png", "touch-icon.png"),
                    ("plain-portrait.svg", "no-portrait.svg")):
        shutil.copy(LOGO / f, OUT / "logo" / name)


def fail(message):
    sys.exit("Build stopped: " + message)


def pandoc(md, prefix=""):
    args = ["pandoc", "-f", "markdown", "-t", "html5", "--wrap=none"]
    if prefix:
        args += ["--id-prefix=" + prefix]
    frag = subprocess.run(args, input=md, capture_output=True, text=True, check=True).stdout
    # Links to a printed page (#elem2-p656) go across chapters, so they take no prefix.
    return re.sub(rf'href="#{re.escape(prefix)}(\w+-p\d+)"', r'href="#\1"', frag) if prefix else frag


def front(md):
    m = re.match(r"---\n(.*?)\n---\n", md, re.S)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip().strip('"')
    return meta


def slug(path):
    return re.sub(r"^\d+-", "", path.stem)


def page_markers(frag, ed):
    def rep(m):
        n = m.group(1)
        return (f'<a class="pb" id="{ed["id"]}-p{n}" href="#{ed["id"]}-p{n}" '
                f'title="{html.escape(ed["cite"])}, p. {n}">{n}</a>')
    return re.sub(r'<span class="pb" data-n="(\w+)"></span>', rep, frag)


def index_chapter(soup, cid, records):
    """Give every paragraph an id and add its text to the search index, split
    at the printed page breaks so that each hit carries the page it is on."""
    page, fnpage, n = None, {}, 0
    skip = ["footnote-ref", "footnote-back", "pb"]
    blocks = [b for b in soup.find_all(["p", "h1", "h2", "h3", "h4", "h5", "h6"])
              if not b.find_parent(["p", "aside", "section", "li"])]
    for b in blocks:
        if not b.get("id"):
            n += 1
            b["id"] = f"{cid}-s{n}"
        kind = "h" if b.name[0] == "h" else ""
        seg = []
        state = {"page": page, "anchor": b["id"]}
        def flush():
            t = re.sub(r"\s+", " ", "".join(seg)).strip()
            if t and state["page"]:
                records.append([cid, state["page"], state["anchor"], t, kind])
            seg.clear()
        for el in b.descendants:
            name = getattr(el, "name", None)
            cls = (el.get("class") or []) if name else []
            if name == "a" and "pb" in cls:
                page = el.get_text()
                if re.search(r"\w", "".join(seg)):
                    flush()
                    state["anchor"] = el["id"]
                state["page"] = page
            elif name == "a" and "footnote-ref" in cls:
                fnpage[el["href"][1:]] = page
            elif name is None and not el.find_parent(class_=skip):
                margin = el.find_parent(class_=["side", "ref"])
                seg.append(f" {el} " if margin else str(el))
        flush()
    for li in soup.select(".footnotes li"):
        t = re.sub(r"\s+", " ", "".join(x for x in li.find_all(string=True)
                                          if not x.find_parent(class_=skip))).strip()
        if t and li.get("id"):
            records.append([cid, fnpage.get(li["id"], ""), li["id"], t, "n"])


def shorten_headings(soup, secs):
    """Where a half-title lists the chapter's sections, the contents links use
    its wording, and the half-title itself is not repeated."""
    ht = soup.find("div", class_="half-title")
    if not ht:
        return
    names = [t.strip() for t in ht.get_text("\n").split("\n") if t.strip()]
    top = min((x["l"] for x in secs), default=0)
    main = [x for x in secs if x["l"] == top + 1]
    if len(names) > 1 and len(names) == len(main) and not names[0].startswith("BOOK"):
        for x, n in zip(main, names):
            x["full"], x["t"] = x["t"], n.rstrip(".")
        nxt, head = ht.find_next_sibling(), ht.find_previous_sibling(["h1", "h2"])
        if nxt and nxt.name == "p" and nxt.get_text(strip=True).isdigit() and head:
            head.append(nxt.find("a"))   # keep the editor's note mark
            nxt.decompose()
        ht.decompose()


def mark_own_notes(soup):
    """Set the author's own footnotes apart from the editor's (Ed.: and Tr.:)."""
    for li in soup.select(".footnotes li"):
        if not re.match(r"\s*(Ed|Tr|NY)\.?:", li.get_text()):
            li["class"] = "own"
            for a in soup.select(f'a.footnote-ref[href="#{li["id"]}"]'):
                a["class"] = a["class"] + ["own"]


def build_chapter(f, ed, out, records, refs):
    md = f.read_text()
    meta = front(md)
    cid = f'{ed["id"]}-{slug(f)}'
    frag = page_markers(pandoc(md, cid + "-"), ed)
    where = f.relative_to(ROOT)
    lost = re.search(r"\[\^[\w-]+\]", frag)
    if lost:
        fail(f"{where}: footnote {lost.group()} has no text")
    pages = re.findall(r'<a class="pb" id="' + re.escape(ed["id"]) + r'-p(\w+)"', frag)
    if not pages:
        fail(f"{where}: no page numbers")
    soup = BeautifulSoup(frag, "html.parser")
    secs = [{"id": h["id"], "t": h.get_text(), "l": int(h.name[1])}
            for h in soup.find_all(["h2", "h3", "h4"]) if h.get("id")]
    shorten_headings(soup, secs)
    mark_own_notes(soup)
    index_chapter(soup, cid, records)
    refs += [(r, ed["cite"]) for r in references(soup)]
    (out / f"{cid}.html").write_text(str(soup))
    return {"id": cid, "title": meta.get("title", slug(f)), "pages": [pages[0], pages[-1]],
            "allpages": pages, "secs": secs} | {k: meta[k] for k in ("book", "chapter") if k in meta}


def build_about(author, out):
    """The sources of each volume, then the editorial rules and the license."""
    md = ["# About this edition"]
    if any(w["volumes"] for w in author["works"]):
        md.append("## Sources")
    for w in author["works"]:
        for v in w["volumes"]:
            scan = f' ([scan](https://archive.org/details/{v["scan"]}))' if v.get("scan") else ""
            md.append(f'- *{w["title"]}*, {v["title"]}{scan}')
    own = author["dir"] / "EDITORIAL.md"
    rules = (ROOT / "EDITORIAL.md").read_text()
    md += ["", rules[rules.index("## Rules"):]]
    if own.exists():
        md.append(own.read_text())
    md += ["## License", "The original texts are in the public domain. The editorial work and the website are "
           "© 2026 Cabe Matthews, licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)."]
    (out / "about.html").write_text(pandoc("\n".join(md), "about-"))


def run_builder(author):
    """An author whose folder has its own site code: run it. Its header carries
    the library's logo already. Returns the titles of the books in it.
    Its content/scripture.json holds its references for the general Scripture index."""
    subprocess.run([sys.executable, author["dir"] / author["builder"]], check=True)
    out = OUT / author["id"]
    shutil.copytree((author["dir"] / author["builder"]).parent / "_site", out)
    page = (out / "index.html").read_text()
    listed = out / "content" / "scripture.json"
    if not listed.exists():
        print(f'WARNING: {author["id"]} has no content/scripture.json and is left out of the general Scripture index')
    author["references"] = [(Ref(*r), cite) for *r, cite in json.loads(listed.read_text())] if listed.exists() else []
    found = re.search(r"^const M=(\{.*\});$", page, re.M)
    if not found:
        fail(f'{author["id"]}: no list of editions in the page')
    return [e["book"] for e in json.loads(found[1])["editions"] if e.get("book") and e["chapters"]]


def build_author(author):
    out = OUT / author["id"] / "content"
    out.mkdir(parents=True)
    records, refs, editions, works = [], [], [], []
    for w in author["works"]:
        works.append({"title": w["title"], "note": w.get("note", ""), "volumes": [v["id"] for v in w["volumes"]],
                      "numbered": w.get("numbered", False)})
        for v in w["volumes"]:
            if v["id"] in [e["id"] for e in editions]:
                fail(f'{author["id"]}: two volumes have the id {v["id"]}')
            files = sorted((author["dir"] / v["folder"]).glob("*.md"))
            slugs = [slug(f) for f in files]
            if len(set(slugs)) < len(slugs):
                fail(f'{author["id"]}/{v["folder"]}: two chapters have the same name')
            editions.append({"id": v["id"], "work": w["title"], "book": w["title"], "label": v["label"],
                             "cite": v["cite"], "title": v["title"], "ref": v.get("ref", ""),
                             "scan": v.get("scan", ""), "lend": v.get("lend", False), "unit": w.get("unit", "chapter"),
                             "count": len([f for f in files if not ("unit" in w and f.name.startswith("00-"))]),
                             "chapters": [build_chapter(f, v, out, records, refs) for f in files]})
    (out / "search.json").write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")))
    author["references"] = refs
    if refs:
        write_author_index(refs, out, f'All of {author["name"][1]}’s works in this library')
    build_about(author, out)
    first, last = author["name"]
    about = {k: author[k] for k in ("name", "dates", "tagline") if k in author}
    if "portrait" in author:
        p = author["portrait"]
        caption = re.sub(r"\*(.+?)\*", r"<i>\1</i>", html.escape(p["caption"]))
        about["portrait"] = {"src": "../" + portrait_file(author), "alt": p["alt"], "caption": caption, "source": p["source"]}
    else:
        about["portrait"] = {"src": "../" + NO_PORTRAIT, "alt": ""}
    data = json.dumps({"author": about, "url": URL + author["id"] + "/",
                       "works": works, "editions": editions, "scripture": len(refs)}, ensure_ascii=False)
    page = template("reader.html").replace("{{ICONS}}", icons("../"))
    page = page.replace("{{AUTHOR}}", html.escape(f"{first} {last}")).replace("{{SURNAME}}", html.escape(last.lower()))
    (OUT / author["id"] / "index.html").write_text(page.replace("/*MANIFEST*/null", data.replace("</", "<\\/")))
    return sum(len(e["chapters"]) for e in editions)


# ---- the library ----------------------------------------------------------------

def read_authors():
    authors = []
    for f in (ROOT / "authors").glob("*/author.toml"):
        authors.append(tomllib.loads(f.read_text()) | {"id": f.parent.name, "dir": f.parent})
    return sorted(authors, key=lambda a: (a["born"], a["name"][1]))


# Shown for an author whose portrait has not been found: the shield in grays.
NO_PORTRAIT = "logo/no-portrait.svg"


def portrait_file(author):
    """Where the site keeps an author's portrait, from the site's top folder."""
    return f'portraits/{author["id"]}{Path(author["portrait"]["file"]).suffix}'


def copy_portraits(authors):
    (OUT / "portraits").mkdir()
    for a in authors:
        if "portrait" in a:
            f = a["dir"] / a["portrait"]["file"]
            if not f.exists():
                fail(f'{a["id"]}: no portrait at {f.relative_to(ROOT)}')
            shutil.copy(f, OUT / portrait_file(a))


def build_library(authors):
    """The front page: every author, in order of birth, with portrait and tagline."""
    cards = []
    for a in authors:
        href = html.escape(a["id"] + "/")
        name = " ".join(a["name"])
        if "portrait" in a:
            pic = f'<img src="{html.escape(portrait_file(a))}" alt="{html.escape(a["portrait"]["alt"])}" width="720" height="800">'
        else:
            pic = f'<img src="{NO_PORTRAIT}" alt="" width="720" height="800">'
        tagline = f'<p>{html.escape(a["tagline"])}</p>' if a.get("tagline") else ""
        cards.append(f'<a class="author" href="{href}">{pic}<h2>{html.escape(name)}</h2>'
                     f'<p class="muted">{html.escape(a["dates"])}</p>{tagline}</a>')
    grid = "\n".join(cards)
    total = sum(len(a["references"]) for a in authors)
    write_page(OUT, "", "Methodist Library", f'''<h1 class="unseen">Methodist Library</h1>
<div class="authors">
{grid}
</div>
<div class="works"><div class="work wide"><h2>Index of Scripture</h2><p class="muted">Every Scripture reference in every author.</p><ul><li><a href="scripture/">Open the index</a><span>{total:,} references, by book, chapter and verse</span></li></ul></div></div>''')


def write_page(folder, root, title, main):
    """A page of the library itself, in the frame of library.html. root leads back to the front page."""
    folder.mkdir(parents=True, exist_ok=True)
    page = template("library.html")
    # the front page has no links at the top; the Scripture index's own pages lead back to its list of books
    nav = f' <a class="nav" href="{root}scripture/">scripture</a>\n' if root else ""
    # and it opens with the stained glass banner
    banner = "" if root else '<div class="banner"><img src="logo/banner.svg" alt="" width="2600" height="320"></div>\n'
    for key, value in (("TITLE", html.escape(title)), ("ICONS", icons(root)), ("NAV", nav), ("BANNER", banner), ("ROOT", root), ("MAIN", main)):
        page = page.replace("{{" + key + "}}", value)
    (folder / "index.html").write_text(page)


def build_general_index(authors):
    """The Scripture index to every author: scripture/ lists the books, scripture/romans/ holds one,
    and scripture/romans/#8 is a chapter. Under each passage the authors stand in order of birth."""
    everyone = [(a["name"][1], [(r, cite, f'../../{a["id"]}/#{r.anchor}') for r, cite in a["references"]])
                for a in authors if a["references"]]
    count = counts(r for _, entries in everyone for r, _, _ in entries)
    names = ", ".join(name for name, _ in everyone[:-1]) + " and " + everyone[-1][0]
    write_page(OUT / "scripture", "../", "Index of Scripture references · Methodist Library",
               f'<div class="text sidx"><h1>Index of Scripture references</h1><p class="lede">{html.escape(names)}</p>'
               f'{book_list(count, lambda b: book_slug(b) + "/")}</div>')
    for b in count:
        name = html.escape(BOOKS[b][0])
        write_page(OUT / "scripture" / book_slug(b), "../../", f"{BOOKS[b][0]} · Index of Scripture references · Methodist Library",
                   f'<div class="text sidx"><p class="muted up"><a href="../">Index of Scripture references</a> · {html.escape(names)}</p>'
                   f'<h1>{name}</h1>{book_page(b, everyone, lambda x: "../" + book_slug(x) + "/", str)}</div>')


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    shutil.copy(SITE / "style.css", OUT)
    authors = read_authors()
    copy_portraits(authors)
    copy_logo()
    for a in authors:
        if "builder" in a:
            listed = [w["title"] for w in a["works"]]
            a["works"] += [{"title": t} for t in dict.fromkeys(run_builder(a)) if t not in listed]
        else:
            print(a["id"] + ":", build_author(a), "chapters")
    build_library(authors)
    build_general_index(authors)


if __name__ == "__main__":
    main()
