#!/usr/bin/env python3
"""Build the website from the edition's Markdown files.

    python3 site/build.py            # writes site/_site/

Needs pandoc and Python 3 with beautifulsoup4. The output is a static
folder: index.html (the reader, with its contents built in) and content/*.html
(one fragment per chapter). It works on any static host or as a private page.
"""
import difflib, html, json, re, shutil, subprocess, sys
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "_site"
ROMAN = {1: "I", 2: "II", 3: "III"}

# Editions shown on the site. Each chapter file becomes one page.
SANDERS = "https://fredfredfred.com/wp-content/uploads/"   # scans published by Fred Sanders

EDITIONS = [
    {"id": "v1", "work": "Compendium, 2nd ed.", "label": "Vol. I", "cite": "Vol. I",
     "title": "Second edition, Volume I (London, 1879)", "glob": "vol1/*.md",
     "ref": "2nd ed. (London: Wesleyan Conference Office, 1879), 1:", "scan": "compendiumofchri01pope"},
    {"id": "v2", "work": "Compendium, 2nd ed.", "label": "Vol. II", "cite": "Vol. II",
     "title": "Second edition, Volume II (London, 1877)", "glob": "vol2/*.md",
     "ref": "2nd ed. (London: Wesleyan Conference Office, 1877), 2:", "scan": "compendiumofchri02pope"},
    {"id": "v3", "work": "Compendium, 2nd ed.", "label": "Vol. III", "cite": "Vol. III",
     "title": "Second edition, Volume III (London, 1879)", "glob": "vol3/*.md",
     "ref": "2nd ed. (London: Wesleyan Conference Office, 1879), 3:", "scan": "compendiumofchri03pope"},
    {"id": "e75", "work": "Compendium, 1st ed.", "label": "1875", "cite": "1875",
     "title": "First edition (London, 1875, one volume)", "glob": "ed1875/*.md",
     "ref": "1st ed. (London: Wesleyan Conference Office, 1875), ", "scan": "compendiumofchri0000wbpo"},
    {"id": "hc", "work": "A Higher Catechism of Theology", "label": "London, 1883", "cite": "Higher Catechism",
     "title": "London, 1883", "glob": "catechism/*.md",
     "book": "A Higher Catechism of Theology", "ref": "(London: T. Woolmer, 1883), ",
     "scan": "highercatechismo00pope_0"},
    {"id": "pr", "work": "The Prayers of St. Paul", "label": "London, 1876", "cite": "Prayers of St. Paul",
     "title": "London, 1876", "glob": "prayers/*.md",
     "book": "The Prayers of St. Paul", "ref": "(London: Wesleyan Conference Office, 1876), ",
     "scan": "prayersofstpaulb00pope"},
    {"id": "poc", "work": "The Person of Christ", "label": "London, 1875", "cite": "Person of Christ",
     "title": "Second edition (London, 1875)", "glob": "person-of-christ/*.md",
     "book": "The Person of Christ", "ref": "2nd ed. (London: Wesleyan Conference Office, 1875), ",
     "scan": "personofchristdo00pope"},
    {"id": "iw", "work": "The Inward Witness and Other Discourses", "label": "London, 1885", "cite": "Inward Witness",
     "title": "London, 1885", "glob": "inward-witness/*.md",
     "book": "The Inward Witness and Other Discourses", "ref": "(London: T. Woolmer, 1885), ",
     "scan": "inwardwitnessan00popegoog", "scan_leaf": 11},   # this scan has no page numbers: p. 1 is image n12
    {"id": "dk", "work": "Discourses on the Kingdom and Reign of Christ", "label": "Manchester, 1869", "cite": "Kingdom and Reign",
     "title": "Manchester, 1869", "glob": "discourses/*.md",
     "book": "Discourses on the Kingdom and Reign of Christ", "ref": "(Manchester: Palmer & Howe, 1869), ",
     "scan": "791oAAAAcAAJ", "scan_site": "google"},   # a Google Books id; the book is not on archive.org
    {"id": "sac", "work": "Sermons, Addresses, and Charges", "label": "London, 1878", "cite": "Sermons, Addresses, and Charges",
     "title": "London, 1878", "glob": "sermons-addresses/*.md",
     "book": "Sermons, Addresses, and Charges", "ref": "(London: Wesleyan Conference Office, 1878), ",
     "scan": "https://fredfredfred.com/wp-content/uploads/2021/06/WBPope-1878-Sermons-Addresses-Charges.pdf",
     "scan_site": "pdf", "scan_leaf": 7},   # a PDF on Fred Sanders's site: p. 1 is PDF page 8
    # The third edition (1880) of the Discourses adds two chapters, and only these are given here.
    {"id": "lir", "work": "The Lordship of the Incarnate Redeemer", "label": "London, 1880", "cite": "Lordship",
     "title": "The two chapters added in the third edition of the Discourses (London, 1880)", "glob": "discourses-1880/*.md",
     "book": "Discourses on the Lordship of the Incarnate Redeemer", "ref": "3rd ed. (London, 1880), "},
    # Collections of pieces that were printed apart, each with its own page numbers. Every
    # piece carries its own citation and scan in its front matter ("cite", "scan", "scan_leaf"),
    # and its pages are linked by piece: #ess-peculiarities-p7.
    {"id": "ess", "work": "Essays and Addresses", "label": "1867–1882", "cite": "Essays and Addresses",
     "title": "Pieces printed apart, 1867–1882", "glob": "essays/*.md", "pieces": True},
    {"id": "ss", "work": "Short Sermons and Magazine Pieces", "label": "1852–1869", "cite": "Short Sermons",
     "title": "Pieces printed apart, 1852–1869", "glob": "short-sermons/*.md", "pieces": True},
    # The memoirs and commentaries link to the PDFs on Fred Sanders's site: "scan_leaf" is
    # the PDF page less the book page, and "scan_title" the PDF page of the title page.
    {"id": "jf", "work": "Memoir of John Fernley", "label": "London, 1874", "cite": "Memoir of Fernley",
     "title": "London, 1874", "glob": "memoirs/*-fernley.md",
     "book": "A Memoir of John Fernley, Esq., J.P.", "ref": "(London: Wesleyan Conference Office, 1874), ",
     "scan": SANDERS + "2021/06/WBPope-1874-Memoir-John-Fernley.pdf",
     "scan_site": "pdf", "scan_leaf": 4, "scan_title": 3},
    {"id": "jh", "work": "Memoir of the Rev. John Hannah, D.D.", "label": "London, 1875", "cite": "Memoir of Hannah",
     "title": "London, 1875", "glob": "memoirs/*-hannah.md",
     "book": "Memoir of the Rev. John Hannah, D.D.", "ref": ", in John Hannah, Introductory Lectures on the Study of "
     "Christian Theology, 2nd ed. (London: Wesleyan Conference Office, 1875), ",
     "scan": SANDERS + "2021/06/WBPope-1875-Hannah-Lectures-Memoir.pdf",
     "scan_site": "pdf", "scan_leaf": 7, "scan_title": 2},
    {"id": "he", "work": "Memoir of James Heald", "label": "London, 1876", "cite": "Memoir of Heald",
     "title": "London, 1876", "glob": "memoirs/*-heald.md",
     "book": "Memoir of the Late James Heald", "ref": "(London: Wesleyan Conference Office, 1876), ",
     "scan": SANDERS + "2021/06/WBPope-1876-memoir-James-Heald.pdf",
     "scan_site": "pdf", "scan_leaf": 3, "scan_title": 2},
    {"id": "en", "work": "Commentary on Ezra and Nehemiah", "label": "London, 1883", "cite": "Ezra and Nehemiah",
     "title": "From Ellicott's Old Testament Commentary, Vol. III (London, 1883)", "glob": "ezra-nehemiah/*.md",
     "book": "Ezra and Nehemiah", "ref": ", in An Old Testament Commentary for English Readers, ed. Charles John Ellicott, "
     "vol. 3 (London: Cassell, 1883), ",
     "scan": SANDERS + "2022/01/WB-Pope-1883-Ezra-Nehemiah-Ellicott.pdf", "scan_site": "pdf", "scan_leaf": -450},
    {"id": "jn", "work": "Commentary on the Epistles of John", "label": "New York, 1890", "cite": "Epistles of John",
     "title": "By Pope and William F. Moulton, from Schaff's International Illustrated Commentary, Vol. IV (New York, 1890)",
     "glob": "epistles-of-john/*.md", "author": "William Burt Pope and William F. Moulton",
     "book": "The Epistles of John", "ref": ", in The International Illustrated Commentary on the New Testament, "
     "ed. Philip Schaff, vol. 4 (New York: Charles Scribner's Sons, 1890), ",
     "scan": SANDERS + "2021/06/WBPope-1890-Popular-Comm-123-John.pdf", "scan_site": "pdf", "scan_leaf": 7},
]

# Side-by-side comparisons, chapter by chapter: 1875 file beside 2nd-ed. file.
# An entry may also carry "stop": the heading where the 2nd-ed. passage stops.
COMPARE = [
    {"id": "compare-" + key, "title": title,
     "old": f"ed1875/{n}-{key}.md", "old_pages": op,
     "new": f"vol1/{n}-{key}.md", "new_pages": "Vol. I, " + np_}
    for n, key, title, op, np_ in [
        ("01", "preliminaries", "Preliminaries", "pp. 1–20", "pp. 1–32"),
        ("02", "revelation", "The Rule of Faith: Revelation", "pp. 21–60", "pp. 33–155"),
        ("03", "inspiration", "The Rule of Faith: Inspiration", "pp. 60–80", "pp. 156–192"),
        ("04", "canon", "The Rule of Faith: The Canon", "pp. 80–106", "pp. 193–230"),
        ("05", "god", "God: Existence, Notion and Triune Essence", "pp. 107–139", "pp. 231–286"),
        ("06", "attributes", "The Attributes of God", "pp. 139–156", "pp. 287–358"),
        ("07", "creation", "God and the Creature: Creation", "pp. 157–186", "pp. 359–436"),
        ("08", "providence", "God and the Creature: Providence", "pp. 186–200", "pp. 437–456"),
    ]
]
COMPARE.append({"id": "compare-sin", "title": "Sin", "old": "ed1875/09-sin.md", "old_pages": "pp. 201–248",
                "new": "vol2/01-sin.md", "new_pages": "Vol. II, pp. 1–86"})
for old, new, title, op, np_ in (
    ("10-purpose", "02-purpose", "The Divine Purpose", "249–264", "87–105"),
    ("11-person", "03-person", "The Person of Christ", "264–295", "106–139"),
    ("12-work", "04-work", "The Process of the Mediatorial Work", "296–382", "140–262"),
    ("13-atonement", "05-atonement", "The Finished Work: Atonement", "382–414", "263–316"),
    ("14-holy-spirit", "06-holy-spirit", "The Holy Spirit", "415–430", "317–334"),
    ("15-vocation", "07-vocation", "The Gospel Vocation", "430–447", "335–357"),
    ("16-preliminaries", "08-preliminaries", "The Preliminaries of Salvation", "447–471", "358–390"),
):
    COMPARE.append({"id": "compare-" + old[3:], "title": title,
                    "old": f"ed1875/{old}.md", "old_pages": "pp. " + op,
                    "new": f"vol2/{new}.md", "new_pages": "Vol. II, pp. " + np_})
# The 1875 chapter on the State of Salvation runs over the end of Volume II.
COMPARE.append({"id": "compare-righteousness", "title": "The State of Salvation: Christian Righteousness",
                "old": "ed1875/17-salvation.md", "old_pages": "pp. 472–497", "old_to": "sonship",
                "new": "vol2/09-salvation.md", "new_pages": "Vol. II, pp. 391–451"})
for args in (
    ("sonship", "The State of Salvation: Christian Sonship", "17-salvation", "497–510", "01-sonship", "1–27",
     "sonship", "sanctification"),
    ("sanctification", "The State of Salvation: Christian Sanctification", "17-salvation", "510–541",
     "02-sanctification", "28–99", "sanctification", None),
    ("tenure", "The Tenure of Covenant Blessings", "18-tenure", "542–570", "03-tenure", "100–147", None, None),
    ("ethics", "Christian Ethics", "19-ethics", "571–617", "04-ethics", "148–258", None, None),
    ("church", "The Christian Church", "20-church", "618–708", "05-church", "259–364", None, None),
    ("eschatology", "Eschatology, or the Last Things", "21-eschatology", "709–752", "06-eschatology", "365–454", None, None),
):
    cid, title, old, op, new, np_, start, end = args
    row = {"id": "compare-" + cid, "title": title, "old": f"ed1875/{old}.md", "old_pages": "pp. " + op,
           "new": f"vol3/{new}.md", "new_pages": "Vol. III, pp. " + np_}
    if start:
        row["old_from"] = start
    if end:
        row["old_to"] = end
    COMPARE.append(row)
# Editor's remarks on particular rows, by comparison and paragraph label.
NOTES = {
    "compare-attributes": {
        "attr-intro": "Rewritten: adds a definition from Scripture and the distinction from Properties and Acts.",
        "attr-rel": "Lightly revised; adds “They are one in God, yet many to us.”",
        "attr-rel-1": "Expanded: Pantheistic mysticism, Glory as effulgence, the Incarnate Son.",
        "attr-rel-2": "Expanded: Schoolmen, Nominalists and Realists added before the “safeguard” passage.",
        "attr-rel-3": "New in the second edition.",
        "attr-class": "Adds “as difficult as it is important”.",
        "attr-class-3": "Adds “Qualis homo, talis Deus” and grants “a ground of truth”.",
        "abs-intro": "The list of absolute attributes grows from five to seven.",
        "spirit-intro": "Split into three paragraphs; “Personal” is largely new.",
        "spirit-1": "Expanded and divided.",
        "spirit-2": "Nearly unchanged.",
        "inf": "One paragraph becomes three sections (Infinity, Immensity, Eternity); the view of immensity changes.",
    },
}
for _c in COMPARE:
    _c["notes"] = NOTES.get(_c["id"], {})


def pandoc(md, prefix=""):
    args = ["pandoc", "-f", "markdown", "-t", "html5", "--wrap=none"]
    if prefix:
        args += ["--id-prefix=" + prefix]
    return subprocess.run(args, input=md, capture_output=True, text=True, check=True).stdout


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


def page_markers(frag, key, cite):
    """Make each page break a link. `key` begins the page's address: the edition's id,
    or the piece's in a collection, where page numbers repeat from piece to piece."""
    def rep(m):
        n = m.group(1)
        return (f'<a class="pb" id="{key}-p{n}" href="#{key}-p{n}" '
                f'title="{html.escape(cite)}, p. {n}">{n}</a>')
    return re.sub(r'<span class="pb" data-n="(\w+)"></span>', rep, frag)


def compare_links():
    """For each source file in a comparison, map each linked label to its comparison row."""
    links = {}
    for c in COMPARE:
        rows = compare_rows(c)
        links[c["new"]] = {r["new"][0]: (c["id"], r["key"]) for r in rows if r["new"]}
        links[c["old"]] = links.get(c["old"], {}) | {l: (c["id"], r["key"]) for r in rows for l in r["old"]}
    return links


SCRIPTURE = []


def index_chapter(soup, cid, cite, records):
    """Give every paragraph an id and add its text to the search index, split
    at Pope's page breaks so that each hit carries the page it is on."""
    page, fnpage, n = None, {}, 0
    skip = ["footnote-ref", "footnote-back", "cmp-link", "pb"]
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
            elif name == "span" and ("ref" in cls or "epi" in cls) and page:
                for r in parse_refs(el.get_text()):
                    SCRIPTURE.append((*r, cite, page, b["id"]))
            elif name is None and not el.find_parent(class_=skip):
                margin = el.find_parent(class_=["side", "ref"])
                seg.append(f" {el} " if margin else str(el))
        flush()
    for li in soup.select(".footnotes li"):
        t = re.sub(r"\s+", " ", "".join(x for x in li.find_all(string=True)
                                          if not x.find_parent(class_=skip))).strip()
        if t and li.get("id"):
            records.append([cid, fnpage.get(li["id"], ""), li["id"], t, "n"])


# ---- the General Index at the end of Volume III ---------------------------------

INDEX_REF = re.compile(r"\b(?P<vol>i{1,3})\.\s?(?=\d)|\b(?P<a>\d+)(?!\w)(?:–(?P<b>\d+))?")
# Numbers that are not pages of the Compendium: dates and Scripture references.
NOT_PAGES = re.compile(r"A\.D\.\s?\d+(?:–\d+)?|\b(?:[12] )?(?:Rom|John|Acts|Eph|Tim)\. [ivxl]+\. ?\d+(?:–\d+)?|\bJohn [ivxl]+\. \d+|"
                       r"(?<=\(Rom\. viii\. 3), 32")


def link_index(soup):
    """Turn the page numbers of the General Index into links. A volume number
    holds for the pages after it, within an entry, until another is given."""
    count = 0
    for p in soup.find_all("p"):
        if p.find_parent(class_="footnotes"):
            continue
        nodes = [t for t in p.find_all(string=True) if not t.find_parent("a")]
        text = "".join(nodes)
        text = NOT_PAGES.sub(lambda m: "·" * len(m.group()), text)
        links, vol = [], None
        for m in INDEX_REF.finditer(text):
            if m.group("vol"):
                vol = len(m.group("vol"))
            elif vol:
                links.append((m.start(), m.end(), f"#v{vol}-p{m.group('a')}"))
            else:
                print("General Index: no volume for", m.group(), "in", text[:60])
        start = 0
        for t in nodes:
            end, at, parts = start + len(t), start, []
            for a, b, href in links:
                x, y = max(a, start), min(b, end)
                if x >= y:
                    continue
                parts.append(str(t)[at - start:x - start])
                link = soup.new_tag("a", href=href, attrs={"class": "ixp"})
                link.string = str(t)[x - start:y - start]
                parts.append(link)
                at = y
            if parts:
                parts.append(str(t)[at - start:])
                t.replace_with(*[q for q in parts if q])
            start = end
        count += len(links)
    print("General Index:", count, "page references linked")


# ---- the Higher Catechism -------------------------------------------------------

COMPENDIUM_LINKS = {"hc": ROOT / "catechism" / "compendium-links.tsv",
                    "poc": ROOT / "person-of-christ" / "compendium-links.tsv"}


def mark_questions(soup, ed):
    """Make each question number a link that readers can cite (page and number)."""
    ids = []
    for q in soup.find_all("span", class_="q"):
        qid = f'{ed["id"]}-{re.search(r"p[0-9]+-q[0-9]+[a-z]?$", q["id"]).group()}'
        q["id"] = qid
        ids.append(qid)
        num, _, rest = str(q.contents[0]).partition(" ")
        a = soup.new_tag("a", href="#" + qid, attrs={"class": "qn"})
        a.string = num + " "
        q.contents[0].replace_with(a, rest)
        q.find_parent("p")["class"] = "question"
    return ids


def compendium_links(path):
    """The editor's table of links from the sections of another work to the Compendium:
    {(page, heading): [target, ...]}."""
    table = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                page, heading, *targets = line.split("\t")
                table[page, heading] = targets
    return table


def heading_text(h):
    return re.sub(r"\s+", " ", "".join(x for x in h.find_all(string=True) if not x.find_parent("a"))).strip()


def heading_pages(soup, ed, spans):
    """Note for every heading its text and the first and last page of what it covers,
    in `spans`: {heading id: [text, first page, last page]}."""
    page, last, still_open = None, None, []

    def close(level):
        while still_open and still_open[-1][0] >= level:
            spans[still_open.pop()[1]][2] = last

    for node in soup.descendants:
        if isinstance(node, NavigableString):
            if node.strip() and not node.find_parent(["a", "section", "script"]):
                last = page
        elif node.name == "a" and "pb" in node.get("class", []):
            page = node["id"].split("-p", 1)[1]
        elif re.fullmatch("h[1-6]", node.name):
            level = int(node.name[1])
            close(level)
            still_open.append((level, node["id"]))
            spans[node["id"]] = [heading_text(node), page, None]
    close(0)


def compendium_link(target, spans):
    """One target of the table, as (heading id, text of the link)."""
    m = re.fullmatch(r"([^@=]+)(?:@([\d-]+))?(?:=(.+))?", target)
    if m[1] not in spans:
        print("Compendium links: no such target:", m[1])
        return None
    text, first, last = spans[m[1]]
    pages = (m[2] or (first if first == last else f"{first}-{last}")).replace("-", "–")
    volume = {"1": "I", "2": "II", "3": "III"}[m[1][1]]
    return m[1], f'{m[3] or text}, Vol. {volume}, {"pp." if "–" in pages else "p."} {pages}'


def add_compendium_links(soup, table, spans):
    page = None
    for node in soup.find_all(["a", "h1", "h2", "h3", "h4", "h5"]):
        if node.name == "a":
            if "pb" in node.get("class", []):
                page = node["id"].split("-p", 1)[1]
            continue
        links = [compendium_link(t, spans) for t in table.pop((page, heading_text(node)), [])]
        if any(links):
            p = soup.new_tag("p", attrs={"class": "complink", "title": "Link added by the editor; not in Pope's text"})
            p.append("Compare the Compendium: ")
            for i, (target, label) in enumerate(filter(None, links)):
                a = soup.new_tag("a", href="#" + target)
                a.string = label
                p.extend(["; ", a] if i else [a])
            node.insert_after(p)


# ---- The Person of Christ -------------------------------------------------------

POC_NOTES = {}   # number of an illustrative note: the page it begins on


def link_person_of_christ(soup, cid):
    """Link the page numbers of Pope's Analysis, his references to the Notes
    ("[15.]" in the text), and the pages named in the headings of the Notes."""
    def link(node, pattern, target):
        parts, at = [], 0
        for m in re.finditer(pattern, node):
            page = target(m)
            if page:
                a = soup.new_tag("a", href=f"#poc-p{page}", attrs={"class": "ixp"})
                a.string = m.group("t")
                parts += [node[at:m.start("t")], a]
                at = m.end("t")
        if parts:
            node.replace_with(*[x for x in parts + [node[at:]] if x])

    texts = [t for t in soup.find_all(string=True) if not t.find_parent(["a", "section"])]
    for t in texts:
        if cid == "poc-front":
            m = re.search(r" \. \. \. (?P<t>\d+)$", t)
            if m:
                note = re.match(r"([IVX]+)\.(?: and XIX\.)? ", t.strip())
                if note and int(m["t"]) > 230:
                    POC_NOTES[roman(note[1].lower())] = m["t"]
                link(t, r" \. \. \. (?P<t>\d+)$", lambda m: m["t"])
        elif cid == "poc-notes":
            if t.find_parent("h3") and re.match(r"Note [IVX]+", t):
                link(t, r"(?<=[\s.])(?P<t>\d+)(?=[.,])", lambda m: m["t"])
        else:
            # two references are numbered 19: the one on p. 79 is to the note on p. 261
            page = t.find_previous("a", class_="pb")
            link(t, r"\[(?P<t>\d+)\.\]", lambda m: POC_NOTES.get(
                15 if (m["t"], page.text) == ("19", "79") else int(m["t"])))


def build_editions(records):
    links = compare_links()
    comp_links, spans = {k: compendium_links(p) for k, p in COMPENDIUM_LINKS.items()}, {}
    manifest = []
    for ed in EDITIONS:
        files = sorted(ROOT.glob(ed["glob"]))
        chapters = []
        for f in files:
            md = f.read_text()
            meta = front(md)
            cid = f'{ed["id"]}-{slug(f)}'
            title = meta.get("title", slug(f))
            key, cite = (cid, title) if ed.get("pieces") else (ed["id"], ed["cite"])
            frag = page_markers(pandoc(md, cid + "-"), key, cite)
            pages = re.findall(r'data-n="(\w+)"|id="' + key + r'-p(\w+)"', frag)
            pages = [a or b for a, b in pages]
            soup = BeautifulSoup(frag, "html.parser")
            questions = mark_questions(soup, ed)
            heads = [h for h in soup.find_all(["h2", "h3", "h4"]) if h.get("id")]
            secs = [{"id": h.get("id"), "t": h.get_text(), "l": int(h.name[1])} for h in heads]
            # Where Pope's half-title lists the chapter's sections, the contents
            # links use his wording, and the half-title itself is not repeated.
            ht = soup.find("div", class_="half-title")
            if ht:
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
            rel = str(f.relative_to(ROOT))
            if rel in links:
                for lab, (comp, key) in links[rel].items():
                    sp = soup.find(id=f"{cid}-{lab}")
                    if sp:
                        a = soup.new_tag("a", href=f"#{comp}-{key}", attrs={"class": "cmp-link",
                              "title": "Compare this passage with the other edition"})
                        a.string = "compare"
                        sp.insert_after(a)
            index_chapter(soup, cid, cite, records)
            if ed["id"] == "poc":
                link_person_of_christ(soup, cid)
            if ed["id"] in comp_links:
                add_compendium_links(soup, comp_links[ed["id"]], spans)
            elif ed["id"].startswith("v"):
                heading_pages(soup, ed, spans)
            if cid == "v3-index":
                link_index(soup)
                soup = BeautifulSoup(f'<div class="gindex">{soup}</div>', "html.parser")
            frag = str(soup)
            (OUT / "content" / f"{cid}.html").write_text(frag)
            chapters.append({"id": cid, "title": title, "pages": [pages[0], pages[-1]] if pages else [],
                             "allpages": pages, "secs": secs}
                            # a page shared by two chapters: which questions on it belong to this one
                            | ({"qfirst": [q for q in questions if q.split("-")[1] == f"p{pages[0]}"]} if questions else {})
                            | {k: meta[k] for k in ("book", "chapter", "cite", "scan", "scan_leaf", "scan_repeat") if k in meta})
        manifest.append({k: ed[k] for k in ("id", "work", "label", "title", "cite", "ref", "scan", "scan_leaf", "scan_site", "scan_title", "book", "author", "pieces") if k in ed} | {"chapters": chapters})
    for work, table in comp_links.items():
        for page, heading in table:
            print("Compendium links: no such heading in", work, page, heading)
    return manifest


# ---- Scripture index -----------------------------------------------------------

BOOKS = [  # (name, abbreviations Pope uses)
    ("Genesis", "Gen"), ("Exodus", "Ex Exod"), ("Leviticus", "Lev"), ("Numbers", "Numb Num"),
    ("Deuteronomy", "Deut"), ("Joshua", "Josh"), ("Judges", "Judg Judges"), ("Ruth", "Ruth"),
    ("1 Samuel", "1 Sam"), ("2 Samuel", "2 Sam"), ("1 Kings", "1 Kings 1 Kgs"), ("2 Kings", "2 Kings 2 Kgs"),
    ("1 Chronicles", "1 Chron"), ("2 Chronicles", "2 Chron"), ("Ezra", "Ezra"), ("Nehemiah", "Neh Nehem Nehemiah"),
    ("Esther", "Esth"), ("Job", "Job"), ("Psalms", "Ps Psalm Psalms Psa"), ("Proverbs", "Prov"),
    ("Ecclesiastes", "Eccles Eccl"), ("Song of Solomon", "Cant Song"), ("Isaiah", "Isa Is Isaiah"),
    ("Jeremiah", "Jer"), ("Lamentations", "Lam Lamentations"), ("Ezekiel", "Ezek Eze Ezekiel"), ("Daniel", "Dan"),
    ("Hosea", "Hos"), ("Joel", "Joel"), ("Amos", "Amos"), ("Obadiah", "Obad"), ("Jonah", "Jonah"),
    ("Micah", "Mic Micah"), ("Nahum", "Nah"), ("Habakkuk", "Hab"), ("Zephaniah", "Zeph"), ("Haggai", "Hagg Hag"),
    ("Zechariah", "Zech"), ("Malachi", "Mal"),
    ("Matthew", "Matt Mat"), ("Mark", "Mark"), ("Luke", "Luke Lu"), ("John", "John Jn Jno"), ("Acts", "Acts"),
    ("Romans", "Rom Ro Romans"), ("1 Corinthians", "1 Cor"), ("2 Corinthians", "2 Cor"), ("Galatians", "Gal Galatians"),
    ("Ephesians", "Eph Ephes Ephesians"), ("Philippians", "Phil Philippians"), ("Colossians", "Col"), ("1 Thessalonians", "1 Thess"),
    ("2 Thessalonians", "2 Thess"), ("1 Timothy", "1 Tim"), ("2 Timothy", "2 Tim"), ("Titus", "Tit Titus"),
    ("Philemon", "Philem"), ("Hebrews", "Heb Hebrews"), ("James", "Jas James"), ("1 Peter", "1 Pet 1 Peter"),
    ("2 Peter", "2 Pet 2 Peter"), ("1 John", "1 John 1 Jno"), ("2 John", "2 John"), ("3 John", "3 John"),
    ("Jude", "Jude"), ("Revelation", "Rev"),
    ("Tobit", "Tob"), ("Wisdom of Solomon", "Wisd Wis"), ("Ecclesiasticus (Sirach)", "Ecclus"),
    ("Baruch", "Baruch Bar"), ("1 Maccabees", "1 Macc"), ("2 Maccabees", "2 Macc"),
]
ABBR = {}
for i, (name, ab) in enumerate(BOOKS):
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
    text = re.sub(r"\b(I{1,3})\. (?=[A-Z][a-z])", lambda m: f"{len(m.group(1))} ", text)  # "I. Tim. iv. 7"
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


def build_scripture(refs, manifest):
    """refs: (book, chapter, verse, printed, edition label, page, anchor)."""
    from collections import defaultdict
    by = defaultdict(lambda: defaultdict(list))
    for b, ch, v, printed, cite, page, anchor in refs:
        by[b][(ch, v, printed)].append((cite, page, anchor))
    books = sorted(by)
    out = ['<div class="text sidx"><h1>Index of Scripture references</h1>'
           f'<p class="lede">Every Scripture reference in Pope\'s margins, with the texts of his discourses and of the prayers he expounds, in the order of the books of the Bible, '
           f'with the pages where he cites it. Chapters and verses are given here in Arabic numerals; the text keeps Pope\'s own form. {len(refs)} references so far; the index grows as each volume is added.</p>',
           '<p class="jump">' + " · ".join(f'<a href="#scripture-{i}">{html.escape(BOOKS[i][0])}</a>' for i in books) + '</p>']
    for i in books:
        out.append(f'<h3 id="scripture-{i}">{html.escape(BOOKS[i][0])}</h3><ul>')
        for (ch, v, printed), places in sorted(by[i].items()):
            groups = {}
            for cite, page, anchor in places:
                g = groups.setdefault(cite, {})
                g.setdefault(page, anchor)
            parts = []
            for cite, pages in groups.items():
                ps = ", ".join(f'<a href="#{a}">{html.escape(pg)}</a>' for pg, a in pages.items())
                parts.append(f'{html.escape(cite)}, {"pp." if len(pages) > 1 else "p."}&#160;{ps}')
            out.append(f'<li><span class="sref">{html.escape(printed)}</span> {"; ".join(parts)}</li>')
        out.append("</ul>")
    out.append("</div>")
    (OUT / "content" / "scripture.html").write_text("\n".join(out))


# ---- comparison -------------------------------------------------------------

LABEL = re.compile(r"\[\]\{#([\w-]+)\}")
BLOCKISH = re.compile(r"^(#+ .*|\[\]\{\.pb n=\"\w+\"\}\s*|\s*)$")


def chunks(md, stop=None, marks=False):
    """Split a chapter into passages, one per paragraph label, in Markdown.
    With marks=True, each passage also lists the footnote ids it cites."""
    md = re.sub(r"^---\n.*?\n---\n", "", md, flags=re.S)
    if stop:
        md = md.split(stop)[0]
    md = re.sub(r"^\[\^[\w-]+\]:.*$", "", md, flags=re.M)      # footnote texts
    if not marks:
        md = re.sub(r"\[\^[\w-]+\]", "", md)                     # footnote marks
    md = re.sub(r"^:::.*$", "", md, flags=re.M)                  # thesis fences
    parts = LABEL.split(md)
    out, carry = [], parts[0]
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        # headings that sit just before the next label belong to the next passage
        lines = body.rstrip("\n").split("\n")
        tail = []
        while lines and BLOCKISH.match(lines[-1]):
            tail.insert(0, lines.pop())
        text = carry + "\n".join(lines)
        text = re.sub(r"^(\d+|[IVX]+)\. ", r"\1\\. ", text, flags=re.M)
        if marks:
            out.append([parts[i], re.findall(r"\[\^([\w-]+)\]", text)])
        else:
            out.append([parts[i], text])
        carry = "\n".join(tail) + "\n"
    return out


KIND = {"side": "side", "ref": "ref"}


def tokens(frag):
    """Words of a passage in reading order, each tagged with what it is:
    text, head (Pope's heading), side (margin note), ref (margin reference)
    or a paragraph break."""
    soup = BeautifulSoup(frag, "html.parser")
    for el in soup.select(".pb"):
        el.decompose()
    out = []
    for blk in soup.find_all(["p", "li", "h1", "h2", "h3", "h4", "h5", "h6"]):
        if blk.find_parent(["p", "li"]):
            continue
        start, prev_space = len(out), True
        for st in blk.find_all(string=True):
            kind = "head" if blk.name[0] == "h" else "text"
            for par in st.parents:
                if par is blk:
                    break
                cls = par.get("class") or []
                kind = next((KIND[c] for c in cls if c in KIND), kind)
            words = st.split()
            joined = not st[:1].isspace() and not prev_space
            prev_space = st[-1:].isspace()
            if not words:
                continue
            texts = [i for i in range(start, len(out)) if out[i][1] == "text"]
            if joined and kind == "text" and len(out) > start and out[-1][1] == "text":
                out[-1] = (out[-1][0] + words.pop(0), kind)      # one word split by markup
            elif kind == "text" and words[0][:1] in ";:,.!?)" and texts:
                i = texts[-1]                                      # stop printed after a margin reference
                out[i] = (out[i][0] + words.pop(0), kind)
            out += [(w, kind) for w in words]
        if len(out) > start:
            out.append(("¶", "br"))
    return out[:-1] if out and out[-1][1] == "br" else out


def norm(w):
    w = w.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return w


WRAP = {"side": ('<span class="side">', "</span>"), "ref": ('<span class="ref">', "</span>"),
        "head": ('<b class="dh">', "</b>"), "text": ("", "")}


def render(toks, mark):
    """Tokens to HTML paragraphs; runs of the same kind and mark are grouped."""
    paras, cur, run = [], [], []
    def flush():
        if run:
            (kind, m), words = run[0], [w for (w, _) in run[1:]]
            o, c = WRAP[kind]
            t = html.escape(" ".join(words))
            cur.append(f"{o}<{m}>{t}</{m}>{c}" if m else f"{o}{t}{c}")
            run.clear()
    for (w, kind), m in zip(toks, mark):
        if kind == "br":
            flush(); paras.append(" ".join(cur)); cur = []
            continue
        if not run or run[0] != (kind, m):
            flush(); run.append((kind, m))
        run.append((w, kind))
    flush(); paras.append(" ".join(cur))
    return "".join(f"<p>{p}</p>" for p in paras if p)


def diff_html(a, b):
    key = lambda t: (norm(t[0]), t[1])
    sm = difflib.SequenceMatcher(None, [key(t) for t in a], [key(t) for t in b], autojunk=False)
    ma, mb, same = [""] * len(a), [""] * len(b), 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            same += sum(1 for t in b[j1:j2] if t[1] == "text")
        if op in ("delete", "replace"):
            for i in range(i1, i2): ma[i] = "del"
        if op in ("insert", "replace"):
            for j in range(j1, j2): mb[j] = "ins"
    return render(a, ma), render(b, mb), same


def groups(md, stop=None):
    """Passages by label. Labels standing together at the head of one paragraph
    (where two 1875 paragraphs are joined in the second edition) form one group."""
    out, pend, carry = [], [], ""
    for label, text in chunks(md, stop):
        bare = "\n".join(l for l in text.split("\n") if not BLOCKISH.match(l))
        if not bare.strip():
            pend.append(label)
            carry += text
            continue
        out.append([pend + [label], carry + text])
        pend, carry = [], ""
    return out


def old_chunks(c):
    """The 1875 passages of a comparison. "old_from" and "old_to" name the
    labels where a chapter split over two volumes begins and ends."""
    parts = chunks((ROOT / c["old"]).read_text())
    names = [l for l, _ in parts]
    a = names.index(c["old_from"]) if c.get("old_from") else 0
    b = names.index(c["old_to"]) if c.get("old_to") else len(parts)
    return parts[a:b]


def compare_rows(c):
    """The rows of a comparison in second-edition order. A passage found only
    in 1875 follows the row that holds the 1875 passage before it."""
    new = groups((ROOT / c["new"]).read_text(), c.get("stop"))
    oldorder = [l for l, _ in old_chunks(c)]
    rows = []
    for labels, text in new:
        olds = [l for l in oldorder if l in labels]
        rows.append({"key": olds[0] if olds else labels[0], "new": labels, "old": olds, "nmd": text})
    seen = {l for r in rows for l in r["old"]}
    for i, l in enumerate(oldorder):
        if l in seen:
            continue
        at = 0
        for p in reversed(oldorder[:i]):
            hit = [k for k, r in enumerate(rows) if p in r["old"]]
            if hit:
                at = hit[0] + 1
                break
        rows.insert(at, {"key": l, "new": [], "old": [l], "nmd": ""})
        seen.add(l)
    return rows


def build_compare(c):
    old = dict(old_chunks(c))
    cid = lambda path, ed: f"{ed}-{slug(Path(path))}"
    oc, nc = cid(c["old"], "e75"), cid(c["new"], "v" + c["new"][3])
    src = (ROOT / c["new"]).read_text()
    defs = dict(re.findall(r"^\[\^([\w-]+)\]:\s*(.*)$", src, flags=re.M))
    notes_of = dict(chunks(src, c.get("stop"), marks=True))
    def ny(labels):
        out = []
        for m in [m for l in labels for m in notes_of.get(l, [])]:
            t = defs.get(m, "")
            if "New York" in t and not re.search(r"both London and New York|in both", t):
                body = re.sub(r"^<p>|</p>\s*$", "", pandoc(re.sub(r"^(Ed\.:?|New York:)\s*", "", t)).strip())
                pg = re.match(r"p(\w+)-", m)
                out.append(f'<li><b>p. {pg.group(1) if pg else "?"}</b> {body}</li>')
        return out
    rows = []
    for r in compare_rows(c):
        omd = "\n\n".join(old.get(l, "") for l in r["old"])
        nmd = r["nmd"]
        ofrag = page_markers(pandoc(omd), EDITIONS[3]["id"], EDITIONS[3]["cite"]) if omd else ""
        nfrag = page_markers(pandoc(nmd), EDITIONS[0]["id"], EDITIONS[0]["cite"]) if nmd else ""
        ot, nt = tokens(ofrag), tokens(nfrag)
        ow = [t for t in ot if t[1] == "text"]
        nw = [t for t in nt if t[1] == "text"]
        dl, dr, same = diff_html(ot, nt)
        note = c["notes"].get(r["key"], "")
        if not note and len(r["old"]) > 1:
            note = f"{len(r['old'])} paragraphs of 1875 are joined here."
        if not note and not r["new"]:
            note = "Not carried into the second edition in this form."
        rows.append({"label": r["key"], "nlabel": r["new"][0] if r["new"] else "",
                     "olabel": r["old"][0] if r["old"] else "", "note": note,
                     "old": ofrag, "new": nfrag, "dold": dl, "dnew": dr,
                     "ow": len(ow), "nw": len(nw), "same": same, "ny": ny(r["new"])})
    out = [f'<h1>Compare the editions</h1><p class="lede">{html.escape(c["title"])}: first edition (1875, {c["old_pages"]}) '
           f'beside the second edition ({c["new_pages"]}). Each row pairs passages that carry the same paragraph label.</p>',
           '<div class="cmpbar"><label><input type="checkbox" id="showdiff" checked> Highlight changed wording</label>'
           '<label><input type="checkbox" id="showny" checked> New York 1881 readings</label>'
           '<span class="key"><del>only in 1875</del> <ins>new in the second edition</ins></span></div>',
           '<div class="cmp"><div class="cmphead"><span>1875</span><span>Second edition</span></div>']
    for r in rows:
        kept = round(100 * r["same"] / r["nw"]) if r["nw"] else 0
        grow = (f'{r["ow"]} → {r["nw"]} words' if r["ow"] and r["nw"] else
                f'{r["nw"]} words, new' if r["nw"] else f'{r["ow"]} words, 1875 only')
        out.append(
            f'<section class="row" id="{c["id"]}-{r["label"]}">'
            f'<div class="rowhead"><a href="#{c["id"]}-{r["label"]}" class="lab">{r["label"]}</a>'
            f'<span class="grow">{grow}</span>'
            f'<span class="bar" title="{kept}% of the second-edition wording is carried over from 1875"><i style="width:{kept}%"></i></span>'
            '<span class="ctx">read in context: '
            + ' · '.join(([f'<a href="#{nc}-{r["nlabel"]}">second edition</a>'] if r["nlabel"] else [])
                         + ([f'<a href="#{oc}-{r["olabel"]}">1875</a>'] if r["olabel"] else [])) + '</span>'
            f'<span class="note">{html.escape(r["note"])}</span></div>'
            f'<div class="pair"><div class="col old"><div class="printed">{r["old"] or "<p class=none>No matching passage in 1875.</p>"}</div>'
            f'<div class="diff">{r["dold"] or "<p class=none>No matching passage in 1875.</p>"}</div></div>'
            f'<div class="col new"><div class="printed">{r["new"] or "<p class=none>No matching passage in the second edition.</p>"}</div>'
            f'<div class="diff">{r["dnew"] or "<p class=none>No matching passage in the second edition.</p>"}</div>'
            + (f'<div class="ny"><div class="nyh">New York printing, 1881</div><ul>{"".join(r["ny"])}</ul></div>' if r["ny"] else '')
            + '</div></div></section>')
    out.append("</div>")
    (OUT / "content" / f'{c["id"]}.html').write_text("\n".join(out))
    return {k: c[k] for k in ("id", "title", "old_pages", "new_pages")}


def build_about():
    readme = (ROOT / "README.md").read_text()
    ed = (ROOT / "EDITORIAL.md").read_text()
    rules = ed[ed.index("## Rules"):]
    md = readme.replace("See `EDITORIAL.md` for the conventions and rules, and `SOURCES.md` for the scans used.", "") \
        + "\n\n" + rules.replace("## Work in progress", "## Work in progress (for editors)")
    (OUT / "content" / "about.html").write_text(pandoc(md, "about-"))


def main():
    (OUT / "content").mkdir(parents=True, exist_ok=True)
    records = []
    manifest = build_editions(records)
    (OUT / "content" / "search.json").write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")))
    comps = [build_compare(c) for c in COMPARE]
    build_scripture(SCRIPTURE, manifest)
    build_about()
    data = json.dumps({"editions": manifest, "compare": comps}, ensure_ascii=False)
    tpl = (ROOT / "site" / "template.html").read_text()
    (OUT / "index.html").write_text(tpl.replace("/*MANIFEST*/null", data))
    shutil.copytree(ROOT / "site" / "img", OUT / "img", dirs_exist_ok=True)
    print("built", OUT, sum(len(e["chapters"]) for e in manifest), "chapters")


if __name__ == "__main__":
    main()
