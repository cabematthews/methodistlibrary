#!/usr/bin/env python3
"""Build the Methodist Library website.

    python3 site/build.py            # writes site/_site/

Needs pandoc and Python 3.11+ with beautifulsoup4. The output is a static
folder: index.html (the list of authors) and one folder for each author, with
index.html (the reader) and content/*.html (one fragment per chapter).
Each author is described in authors/<folder>/author.toml; see README.md.
"""
import hashlib, html, json, re, shutil, subprocess, sys, tomllib
from collections import defaultdict
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = SITE / "_site"
URL = "https://cabematthews.com/methodistlibrary/"


def template(name):
    """A page template. The link to the stylesheet carries a mark of its contents,
    so that browsers never show a new page with an old, saved stylesheet."""
    mark = hashlib.sha256((SITE / "style.css").read_bytes()).hexdigest()[:8]
    return (SITE / name).read_text().replace('style.css">', f'style.css?v={mark}">')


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


def index_chapter(soup, cid, ed, records, refs):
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
            elif name == "span" and ("ref" in cls or "iref" in cls) and page:
                for r in parse_refs(el.get_text()):
                    refs.append((*r, ed["cite"], page, b["id"]))
            elif name is None and not el.find_parent(class_=skip):
                margin = el.find_parent(class_=["side", "ref"])
                seg.append(f" {el} " if margin else str(el))
        flush()
    for li in soup.select(".footnotes li"):
        t = re.sub(r"\s+", " ", "".join(x for x in li.find_all(string=True)
                                          if not x.find_parent(class_=skip))).strip()
        if t and li.get("id"):
            records.append([cid, fnpage.get(li["id"], ""), li["id"], t, "n"])
            if li["id"] in fnpage:
                for ref in li.select(".ref, .iref"):
                    refs.extend((*r, ed["cite"], fnpage[li["id"]], li["id"]) for r in parse_refs(ref.get_text()))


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
    index_chapter(soup, cid, ed, records, refs)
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
    """An author whose folder has its own site code: run it, and put a link to
    the library at the top of its pages. Returns the titles of the books in it."""
    subprocess.run([sys.executable, author["dir"] / author["builder"]], check=True)
    out = OUT / author["id"]
    shutil.copytree((author["dir"] / author["builder"]).parent / "_site", out)
    page = (out / "index.html").read_text()
    if page.count("<header><nav>") != 1:
        fail(f'{author["id"]}: no place in the page for the link to the library')
    (out / "index.html").write_text(page.replace(
        "<header><nav>", '<header><nav>\n <a class="library" href="../" style="flex-basis:100%;font-size:14px">← Methodist Library</a>'))
    found = re.search(r"^const M=(\{.*\});$", page, re.M)
    if not found:
        fail(f'{author["id"]}: no list of editions in the page')
    return [e["book"] for e in json.loads(found[1])["editions"] if e.get("book") and e["chapters"]]


def build_author(author):
    out = OUT / author["id"] / "content"
    out.mkdir(parents=True)
    records, refs, editions, works = [], [], [], []
    for w in author["works"]:
        works.append({"title": w["title"], "note": w.get("note", ""), "volumes": [v["id"] for v in w["volumes"]]})
        for v in w["volumes"]:
            if v["id"] in [e["id"] for e in editions]:
                fail(f'{author["id"]}: two volumes have the id {v["id"]}')
            files = sorted((author["dir"] / v["folder"]).glob("*.md"))
            slugs = [slug(f) for f in files]
            if len(set(slugs)) < len(slugs):
                fail(f'{author["id"]}/{v["folder"]}: two chapters have the same name')
            editions.append({"id": v["id"], "work": w["title"], "book": w["title"], "label": v["label"],
                             "cite": v["cite"], "title": v["title"], "ref": v.get("ref", ""),
                             "scan": v.get("scan", ""), "lend": v.get("lend", False),
                             "chapters": [build_chapter(f, v, out, records, refs) for f in files]})
    (out / "search.json").write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")))
    if refs:
        build_scripture(refs, out)
    build_about(author, out)
    first, last = author["name"]
    about = {k: author[k] for k in ("name", "dates", "tagline") if k in author}
    if "portrait" in author:
        p = author["portrait"]
        caption = re.sub(r"\*(.+?)\*", r"<i>\1</i>", html.escape(p["caption"]))
        about["portrait"] = {"src": "../" + portrait_file(author), "alt": p["alt"], "caption": caption, "source": p["source"]}
    data = json.dumps({"author": about, "url": URL + author["id"] + "/",
                       "works": works, "editions": editions, "scripture": bool(refs)}, ensure_ascii=False)
    page = template("reader.html")
    page = page.replace("{{AUTHOR}}", html.escape(f"{first} {last}")).replace("{{SURNAME}}", html.escape(last.lower()))
    (OUT / author["id"] / "index.html").write_text(page.replace("/*MANIFEST*/null", data.replace("</", "<\\/")))
    return sum(len(e["chapters"]) for e in editions)


# ---- Scripture index -----------------------------------------------------------

BOOKS = [  # (name, abbreviations the printed books use)
    ("Genesis", "Gen"), ("Exodus", "Ex Exod"), ("Leviticus", "Lev"), ("Numbers", "Numb Num"),
    ("Deuteronomy", "Deut"), ("Joshua", "Josh"), ("Judges", "Judg Judges"), ("Ruth", "Ruth"),
    ("1 Samuel", "1 Sam"), ("2 Samuel", "2 Sam"), ("1 Kings", "1 Kings 1 Kgs"), ("2 Kings", "2 Kings 2 Kgs"),
    ("1 Chronicles", "1 Chron"), ("2 Chronicles", "2 Chron"), ("Ezra", "Ezra"), ("Nehemiah", "Neh Nehem Nehemiah"),
    ("Esther", "Esth"), ("Job", "Job"), ("Psalms", "Ps Psalm Psalms Psa"), ("Proverbs", "Prov"),
    ("Ecclesiastes", "Eccles Eccl"), ("Song of Solomon", "Cant Song"), ("Isaiah", "Isa Is Isaiah"),
    ("Jeremiah", "Jer"), ("Lamentations", "Lam"), ("Ezekiel", "Ezek Ezekiel"), ("Daniel", "Dan"),
    ("Hosea", "Hos"), ("Joel", "Joel"), ("Amos", "Amos"), ("Obadiah", "Obad"), ("Jonah", "Jonah"),
    ("Micah", "Mic Micah"), ("Nahum", "Nah"), ("Habakkuk", "Hab"), ("Zephaniah", "Zeph"), ("Haggai", "Hagg Hag"),
    ("Zechariah", "Zech"), ("Malachi", "Mal"),
    ("Matthew", "Matt Mat"), ("Mark", "Mark"), ("Luke", "Luke Lu"), ("John", "John Jn Jno"), ("Acts", "Acts"),
    ("Romans", "Rom"), ("1 Corinthians", "1 Cor"), ("2 Corinthians", "2 Cor"), ("Galatians", "Gal"),
    ("Ephesians", "Eph Ephes"), ("Philippians", "Phil"), ("Colossians", "Col"), ("1 Thessalonians", "1 Thess"),
    ("2 Thessalonians", "2 Thess"), ("1 Timothy", "1 Tim"), ("2 Timothy", "2 Tim"), ("Titus", "Tit Titus"),
    ("Philemon", "Philem"), ("Hebrews", "Heb"), ("James", "Jas James"), ("1 Peter", "1 Pet 1 Peter"),
    ("2 Peter", "2 Pet 2 Peter"), ("1 John", "1 John 1 Jno"), ("2 John", "2 John"), ("3 John", "3 John"),
    ("Jude", "Jude"), ("Revelation", "Rev"),
    ("Tobit", "Tob"), ("Wisdom of Solomon", "Wisd Wis"), ("Ecclesiasticus (Sirach)", "Ecclus"),
    ("Baruch", "Baruch Bar"), ("1 Maccabees", "1 Macc"), ("2 Maccabees", "2 Macc"),
]
ABBR = {}
for i, (name, ab) in enumerate(BOOKS):
    ABBR[name] = i
    toks = ab.split()
    j = 0
    while j < len(toks):
        if toks[j] in "123" and j + 1 < len(toks):
            ABBR[toks[j] + " " + toks[j + 1]] = i; j += 2
        else:
            ABBR[toks[j]] = i; j += 1
ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}
CITE = re.compile(r"(?:(?P<book>(?:[1-3] )?[A-Z][a-z]+)\.?\s+)?(?P<ch>[ivxlc]+)\b\.?(?:\s*(?P<vs>\d+(?:\s*(?:--|–|-|,)\s*\d+)*))?")


def roman(r):
    n = 0
    for a, b in zip(r, r[1:] + " "):
        v = ROMAN[a]
        n += -v if b != " " and ROMAN.get(b, 0) > v else v
    return n


def parse_refs(text):
    """Scripture references in a margin note, as (book index, chapter, first verse, label 1:1)."""
    out, book = [], None
    text = re.sub(r"^(Compare|Comp\.|See|Cf\.)\s+", "", text.strip())
    text = re.sub(r"\b(Obad|Philem|[23] John|Jude)\.? (?=\d)", r"\1 i. ", text)   # books of one chapter
    for m in CITE.finditer(text):
        if m.group("book"):
            book = ABBR.get(m.group("book"))
        if book is None:
            continue
        vs = m.group("vs")
        first = int(re.match(r"\d+", vs).group()) if vs else 0
        ch = roman(m.group("ch"))
        printed = f'{ch}:{re.sub(r"\s*(--|-)\s*", "–", re.sub(r"\s*,\s*", ", ", vs))}' if vs else str(ch)
        out.append((book, ch, first, printed))
    return out


def build_scripture(refs, out_dir):
    """refs: (book, chapter, verse, printed, edition label, page, anchor)."""
    by = defaultdict(lambda: defaultdict(list))
    for b, ch, v, printed, cite, page, anchor in refs:
        by[b][(ch, v, printed)].append((cite, page, anchor))
    books = sorted(by)
    out = ['<div class="text sidx"><h1>Index of Scripture references</h1>',
           '<p class="jump">' + " · ".join(f'<a href="#scripture-{i}">{html.escape(BOOKS[i][0])}</a>' for i in books) + '</p>']
    for i in books:
        out.append(f'<h3 id="scripture-{i}">{html.escape(BOOKS[i][0])}</h3><ul>')
        for (ch, v, printed), places in sorted(by[i].items()):
            groups = {}
            for cite, page, anchor in places:
                groups.setdefault(cite, {}).setdefault(page, anchor)
            parts = []
            for cite, pages in groups.items():
                ps = ", ".join(f'<a href="#{a}">{html.escape(pg)}</a>' for pg, a in pages.items())
                parts.append(f'{html.escape(cite)}, {"pp." if len(pages) > 1 else "p."}&#160;{ps}')
            out.append(f'<li><span class="sref">{html.escape(printed)}</span> {"; ".join(parts)}</li>')
        out.append("</ul>")
    out.append("</div>")
    (out_dir / "scripture.html").write_text("\n".join(out))


# ---- the library ----------------------------------------------------------------

def read_authors():
    authors = []
    for f in (ROOT / "authors").glob("*/author.toml"):
        authors.append(tomllib.loads(f.read_text()) | {"id": f.parent.name, "dir": f.parent})
    return sorted(authors, key=lambda a: (a["born"], a["name"][1]))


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
        else:   # no portrait found: the author's initials
            pic = f'<span class="noimg" aria-hidden="true">{html.escape(a["name"][0][0] + a["name"][1][0])}</span>'
        tagline = f'<p>{html.escape(a["tagline"])}</p>' if a.get("tagline") else ""
        cards.append(f'<a class="author" href="{href}">{pic}<h2>{html.escape(name)}</h2>'
                     f'<p class="muted">{html.escape(a["dates"])}</p>{tagline}</a>')
    page = template("library.html")
    (OUT / "index.html").write_text(page.replace("{{AUTHORS}}", "\n".join(cards)))


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    shutil.copy(SITE / "style.css", OUT)
    authors = read_authors()
    copy_portraits(authors)
    for a in authors:
        if "builder" in a:
            listed = [w["title"] for w in a["works"]]
            a["works"] += [{"title": t} for t in dict.fromkeys(run_builder(a)) if t not in listed]
        else:
            print(a["id"] + ":", build_author(a), "chapters")
    build_library(authors)


if __name__ == "__main__":
    main()
