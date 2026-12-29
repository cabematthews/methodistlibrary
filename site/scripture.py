"""The Scripture index: finds the references in a chapter and writes the index pages.

The same file is in cabematthews/wbpope and cabematthews/methodistlibrary (site/scripture.py).
When one is changed, copy it to the other.

What is found, wherever it stands (margin, running text, headings, tables, the author's notes):
  "Rom. 8:3, 4", "Romans 8", "1 Cor. 15:22; 16:1", "Jude 4", "the eighth chapter of Romans".
The editions give chapters in Arabic numerals (see arabic.py). The printed books' Roman numerals,
"Rom. viii. 3, 4", are understood too.
What does not name its book ("verse 12", "chap. 3:5") has to be marked in the text:
  [verse 12]{.iref to="Rom. 9:12"}        and to="" keeps something out of the index.
In the editor's own notes only these count, and they are shown in square brackets: references marked
{.iref}, any in a translation (Tr.:), and notes that hold nothing but references. A reference in
quotation marks there is a misprint that the note corrects, and does not count.
The text of a sermon, or the verses a commentary explains, are marked {.epi}, or {.iref .main to="..."}.
"""
import html, re
from collections import namedtuple

# name, number of chapters, forms the printed books use (without 1, 2 or 3 in front)
BOOKS = [
    ("Genesis", 50, "Gen"), ("Exodus", 40, "Ex Exod"), ("Leviticus", 27, "Lev Levit"), ("Numbers", 36, "Numb Num"),
    ("Deuteronomy", 34, "Deut"), ("Joshua", 24, "Josh"), ("Judges", 21, "Judg"), ("Ruth", 4, ""),
    ("1 Samuel", 31, "Sam"), ("2 Samuel", 24, "Sam"), ("1 Kings", 22, "Kgs"), ("2 Kings", 25, "Kgs"),
    ("1 Chronicles", 29, "Chron Chr"), ("2 Chronicles", 36, "Chron Chr"), ("Ezra", 10, "Ezr"), ("Nehemiah", 13, "Neh Nehem"),
    ("Esther", 10, "Esth"), ("Job", 42, ""), ("Psalms", 150, "Ps Psalm Psal Psa Pss"), ("Proverbs", 31, "Prov"),
    ("Ecclesiastes", 12, "Eccles Eccl Ecc Ec"), ("Song of Solomon", 8, "Cant Canticles Song Song_of_Sol"), ("Isaiah", 66, "Isa Isai Is"),
    ("Jeremiah", 52, "Jer Jerem"), ("Lamentations", 5, "Lam"), ("Ezekiel", 48, "Ezek Eze"), ("Daniel", 12, "Dan"),
    ("Hosea", 14, "Hos"), ("Joel", 3, ""), ("Amos", 9, ""), ("Obadiah", 1, "Obad"), ("Jonah", 4, "Jon"),
    ("Micah", 7, "Mic"), ("Nahum", 3, "Nah"), ("Habakkuk", 3, "Hab"), ("Zephaniah", 3, "Zeph"), ("Haggai", 2, "Hagg Hag"),
    ("Zechariah", 14, "Zech Zach"), ("Malachi", 4, "Mal"),
    ("Matthew", 28, "Matt Matth Mat"), ("Mark", 16, ""), ("Luke", 24, "Lu Luk"), ("John", 21, "Jn Jno"), ("Acts", 28, "Act"),
    ("Romans", 16, "Rom Ro"), ("1 Corinthians", 16, "Cor"), ("2 Corinthians", 13, "Cor"), ("Galatians", 6, "Gal"),
    ("Ephesians", 6, "Eph Ephes"), ("Philippians", 4, "Phil Philip"), ("Colossians", 4, "Col Coloss"),
    ("1 Thessalonians", 5, "Thess Thes"), ("2 Thessalonians", 3, "Thess Thes"), ("1 Timothy", 6, "Tim"), ("2 Timothy", 4, "Tim"),
    ("Titus", 3, "Tit"), ("Philemon", 1, "Philem"), ("Hebrews", 13, "Heb Hebr"), ("James", 5, "Jas Jam"), ("1 Peter", 5, "Pet Pe"),
    ("2 Peter", 3, "Pet Pe"), ("1 John", 5, "Jn Jno"), ("2 John", 1, "Jn Jno"), ("3 John", 1, "Jn Jno"),
    ("Jude", 1, ""), ("Revelation", 22, "Rev Revelations Apoc Apocalypse"),
    ("Tobit", 14, "Tob"), ("Wisdom of Solomon", 19, "Wisdom Wisd Wis"), ("Ecclesiasticus (Sirach)", 51, "Ecclesiasticus Ecclus"),
    ("Baruch", 6, "Bar"), ("1 Maccabees", 16, "Macc"), ("2 Maccabees", 15, "Macc"),
    ("Judith", 16, ""), ("1 Esdras", 9, "Esd"), ("2 Esdras", 16, "Esd"),
]
GROUPS = [("Old Testament", 0, 39), ("New Testament", 39, 66), ("Apocrypha", 66, len(BOOKS))]
FORMS = {}   # (number or "", form) -> index
for i, (name, _, forms) in enumerate(BOOKS):
    n, base = (name[0], name[2:]) if name[0].isdigit() else ("", name.split(" (")[0])
    for form in [base, *forms.split()]:
        FORMS[n, form.replace("_", " ")] = i
NUMBERS = {"1": "1", "I": "1", "1st": "1", "First": "1", "first": "1", "2": "2", "II": "2", "2d": "2", "2nd": "2", "Second": "2",
           "second": "2", "3": "3", "III": "3", "3d": "3", "3rd": "3", "Third": "3", "third": "3"}
UNITS = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth " \
        "sixteenth seventeenth eighteenth nineteenth".split()
TENS = {"twent": 20, "thirt": 30, "fort": 40, "fift": 50, "sixt": 60, "sevent": 70, "eight": 80, "ninet": 90}
ORDINALS = {u: k + 1 for k, u in enumerate(UNITS)}
for t, v in TENS.items():
    ORDINALS[t + "ieth"] = v
    ORDINALS |= {f"{t}y-{u}": v + k + 1 for k, u in enumerate(UNITS[:9])}
ORDINALS |= {f"hundred and {k}": 100 + v for k, v in list(ORDINALS.items()) if v < 51}

_num = r"(?:(?P<{0}num>[123]|I{{1,3}}|1st|2n?d|3r?d|[Ff]irst|[Ss]econd|[Tt]hird)\.?\s*(?:(?:[Ee]pistle|[Bb]ook) (?:to|of) (?:the )?)?)?"
_forms = "|".join(sorted({re.escape(f) for _, f in FORMS}, key=len, reverse=True))
_book = _num + rf"\b(?P<{{0}}book>{_forms})\b"
_chapword = r"(?:[Cc]hap(?:ter|s)?\b\.?|ch\.|c\.(?=\s*(?:[ivxl]|\d+:)))"
_numbered = "Sam|Kings|Kgs|Chr|Cor|Thes|Tim|Pet|John|Jn|Jno|Macc|Ep|Esd"
_not_book = r"(?!\d|\s*(?:st|nd|rd|th|d)\b|\.?\s*(?:" + _numbered + r")|\s*[:.]\s?\d)"
_not_ordinal = r"\s*(?:st|nd|rd|th|d)\b"
_dash = r"(?:---?|–|—|-|\bto\b)"
_verses = (rf"(?P<vs>\d{{1,3}}(?!\d)(?:\s*(?:{_dash}|,\s*and\b|,|\band\b|&(?!c))\s*(?:[Vv]er(?:ses?|s)?\b\.?\s*)?\d{{1,3}}{_not_book})*)"
           rf"(?:\s*{_dash}\s*(?P<ch2>[ivxlc]+\.|\d{{1,3}}:)\s*(?P<vs2>\d{{1,3}}))?")
_ver = r"[Vv]er(?:ses?|s)?\b\.?\s*"
_averses = re.sub(r"\?P<(\w+)>", r"?P<a\1>", _verses).replace(_not_book, _not_book.replace(r"[:.]\s?", ":"))
_chapter = (rf"(?:(?P<ch>[ivxlc]+|[IVXLC]+(?=\.?,?\s*\d))\b(?:[.,:]*\s*\(?(?:{_ver})?{_verses}|\.?\s*{_dash}\s*(?P<chto>[ivxlc]+)\b)?"
            rf"|(?P<ach>\d{{1,3}})(?!\d|{_not_ordinal}|\.?\s*(?:and\s+[123]\s+)?(?:{_numbered}))(?:(?::|[,.]*\s*\(?{_ver}){_averses}|\s*{_dash}\s*(?P<achto>\d{{1,3}})(?!\d|:\d|{_not_ordinal}|\.?\s*(?:{_numbered})))?)")
FULL = re.compile(_book.format("") + rf"[.,]?\s*(?:{_chapword}\s*)?" + _chapter)
ONE = re.compile(_book.format("") + rf"[.,]?\s*(?:[Vv]er(?:ses?|s)?\b\.?\s*)?(?P<one>\d{{1,2}}(?!\d)(?:\s*(?:{_dash}|,)\s*\d{{1,2}}{_not_book})*)")
NEXT = re.compile(rf"[\s;,:.()\[\]]*(?:\b(?:and|or|with|also|compared? with|[Cc]omp(?:are|\.)|[Ss]ee|[Cc]f\.)\s*)*(?:{_chapword}\s*)?" + _chapter)
LISTED = re.compile(rf"\s*;|[.,]?\s*{_book.format('')}")
_ord = "|".join(sorted(ORDINALS, key=len, reverse=True))
WORDS = re.compile(rf"\b(?P<ord>{_ord})(?: (?:chapter|Psalm))?(?: (?:of|to|in))(?: (?:the|St\.?|St\.? Paul's|his))?(?: (?:Epistle|Book|Gospel|Prophecy|prophecy|book|epistle)(?: (?:of|to|according to))?(?: (?:the|St\.?))?)? "
                   + _book.format("") + rf"(?!\s*[.,]?\s*[ivxlc]+\b)|\b(?P<psalm>{_ord}) Psalm\b", re.S)
LOOSE = re.compile(r"\b[Cc]h(?:ap(?:ter|s)?)?\b\.?\s*(?:[ivxlc]+|\d+)\b(?:[.,]*\s*\d+(?:\s*(?:–|-|,)\s*\d+)*)?|\b[Vv]er(?:ses?|s)?\b\.?\s*\d+(?:\s*(?:–|-|,|and|to)\s*\d+)*")
ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}

# kind: "main" the text of a sermon or the verses explained, "ed" supplied by the editor, or ""
Ref = namedtuple("Ref", "book chapter verse label page anchor kind")


def roman(r):
    r, n = r.lower(), 0
    for a, b in zip(r, r[1:] + " "):
        n += -ROMAN[a] if ROMAN.get(b, 0) > ROMAN[a] else ROMAN[a]
    return n


def _number(n):
    n = n.strip(".:")
    return int(n) if n.isdigit() else roman(n)


def _tidy(vs):
    vs = re.sub(r"\s*(?:[Vv]er(?:ses?|s)?\b\.?)\s*", " ", vs)
    vs = re.sub(r"\s*(?:---?|–|—|-|\bto\b)\s*", "–", vs)
    return re.sub(r"\s*(?:,\s*and\b|,|\band\b|&)\s*", ", ", vs).strip()


def _reading(m, book):
    """(chapter, first verse, label) of a match, or None where there is no such chapter."""
    g = m.groupdict()
    if g.get("one"):
        ch, vs, more = 1, g["one"], ""
    else:
        a = "a" if g["ach"] else ""
        ch, vs, more = _number(g[a + "ch"]), g[a + "vs"], ""
        if g[a + "ch2"]:
            more = f'–{_number(g[a + "ch2"])}:{g[a + "vs2"]}'
        elif g[a + "chto"]:
            more = f'–{_number(g[a + "chto"])}'
    if BOOKS[book][1] == 1 and ch > 1 and not vs:   # "Jude iv."
        ch, vs = 1, str(ch)
    if not 1 <= ch <= BOOKS[book][1] or vs and not 1 <= int(re.match(r"\d+", vs).group()) <= 176:
        return None
    return ch, int(re.match(r"\d+", vs).group()) if vs else 0, f"{ch}:{_tidy(vs)}{more}" if vs else f"{ch}{more}"


def _named(m):
    """The book a match names, or None ("Cor. v." without its number)."""
    n, form = NUMBERS.get(m.group("num") or "", ""), m.group("book")
    if n and (n, form) not in FORMS:
        n = ""
    if form == "Phil" and not n and "one" in m.groupdict():   # "Phil. 16"
        form = "Philem"
    if form in ("Is", "Act", "Ex", "Ec", "Pe", "Jam", "Song", "Bar", "Ro", "Lu Luk") and m.string[m.end("book"):m.end("book") + 1] not in (".", ","):
        return None
    return FORMS.get((n, form))


def matches(text, book=None):
    """[(match, book, (chapter, verse, label))] in a piece of text. With `book`, a reference
    at the start that names no book belongs to that one."""
    out, at = [], 0
    if book is not None:
        m = NEXT.match(text)
        r = m and _reading(m, book)
        if r:
            out.append((m, book, r))
            at = m.end()
    while True:
        if out and out[-1][0].end() == at:   # "Rom. 5:12; 6:3", "and 7:1"
            n = NEXT.match(text, at)
            if n and (n["vs"] or n["avs"] or re.match(r"\W*(and |; ?|, ?|or )", text[at:])):
                # a number alone is a chapter only after another chapter ("Rom. 5, 6") or in a list of passages ("Rom. 5:12; 6; 8:1"), or where the text says so
                verse = n["ach"] and not n["avs"] and out[-1][2][1] and not re.search(_chapword + r"\s*$", text[at:n.start("ach")]) \
                    and not (re.match(r"\W*;", text[at:]) and LISTED.match(text, n.end()))
                verse = verse or n["ach"] and not n["avs"] and out[-1][0].re is WORDS
                r = _reading(n, out[-1][1]) if not verse and (n["ch"] not in ("c", "l") or n["vs"]) else None
                if r:
                    out.append((n, out[-1][1], r))
                    at = n.end()
                    continue
        full, one, word = (rx.search(text, at) for rx in (FULL, ONE, WORDS))
        if one and (_named(one) is None or BOOKS[_named(one)][1] > 1):
            one = next((x for x in ONE.finditer(text, at) if _named(x) is not None and BOOKS[_named(x)][1] == 1), None)
        if one and full and full.start() == one.start() and full["ach"] and not full["avs"] \
                and (BOOKS[_named(full)][1] == 1 or not _reading(full, _named(full))):   # "Jude 3, 4", "Phil. 16"
            full = None
        m = min((x for x in (full, one, word) if x), key=lambda x: x.start(), default=None)
        if m is None:
            return out
        if m is word:
            b = FORMS["", "Psalms"] if m.group("psalm") else _named(m)
            ch = ORDINALS[m.group("psalm") or m.group("ord")]
            r = (ch, 0, str(ch)) if b is not None and ch <= BOOKS[b][1] else None
        else:
            b = _named(m)
            r = _reading(m, b) if b is not None else None
            if m is full and m["ach"] and not m["avs"] and not m["achto"] and text[m.end("book"):m.start("ach")].strip() == "." \
                    and m["book"] == BOOKS[b][0].lstrip("123 ") and len(m["book"]) > 4 if b is not None else False:
                r = None   # "the Christian Revelation. 5. Hence"
        if r:
            out.append((m, b, r))
        if not r and m is not word and m["num"]:   # "§ 3. John 6:44": the number is not the book's
            at = m.start("book")
            continue
        at = m.end() if r or m.group("book") is None else m.end("book")


def find_refs(text, book=None):
    """[(start, end, book, chapter, verse, label)] in a piece of text."""
    return [(m.start(), m.end(), b, *r) for m, b, r in matches(text, book)]


BLOCKS = ["p", "li", "td", "th", "dt", "dd", "figcaption", "h1", "h2", "h3", "h4", "h5", "h6"]
SKIP = {"footnote-ref", "footnote-back", "cmp-link", "complink", "pb"}
EDITOR = re.compile(r"\s*(Ed|Tr|NY|New York|1885)\b")
PLAIN = re.compile(r"\b(?:Ed|see|also|compare|comp|cf|and|with|freely|quoted|from|for|the|sense|of|marks?)\b|[\W\d_]", re.I)


def references(soup, loose=None):
    """Every reference in a chapter. A list given as `loose` receives the ones that name no book
    and are not marked, for the editor to look at: (references before it, page, text before, words, text after)."""
    page, pb, notes, buffers = None, None, {}, {}
    order = []
    for el in soup.descendants:
        name = getattr(el, "name", None)
        cls = set(el.get("class") or []) if name else set()
        if "pb" in cls:
            page, pb = el.get("data-n") or el.get_text(), el.get("id")
        elif name == "a" and "footnote-ref" in cls:
            notes[el["href"][1:]] = page
        elif name is None and type(el).__name__ == "NavigableString":
            ups = list(el.parents)
            if any(SKIP & set(u.get("class") or []) for u in ups):
                continue
            foot = next((u for u in ups if u.name == "li" and u.find_parent(class_="footnotes")), None)
            mark = next((u for u in ups if {"ref", "iref", "epi"} & set(u.get("class") or [])), None)
            block = foot or next((u for u in ups if {"ref", "side"} & set(u.get("class") or [])), None) \
                or next((u for u in ups if u.name in BLOCKS), None)
            if block is None:
                continue
            if id(block) not in buffers:
                buffers[id(block)] = [block, foot, "", []]
                order.append(buffers[id(block)])
            b = buffers[id(block)]
            if foot is None and b[3] and "side" not in (block.get("class") or []) and el.parent.name == "p" and el.find_previous_sibling() is None:
                b[2] += " "
            b[3].append((len(b[2]), len(b[2]) + len(el), page, pb, mark))
            b[2] += re.sub(r"\s", " ", el)
    out, last = [], None
    for block, foot, text, parts in order:
        own = block if block.get("id") else block.find_parent(id=True)

        def here(at):
            """The page and the link for a place in this block."""
            if foot is not None:   # a note is on the page of its mark
                return notes.get(foot.get("id")), foot.get("id")
            _, _, p, pb, _ = next(q for q in parts if at < q[1])
            whole = own is not None and (p == parts[0][2] or not pb)   # the paragraph begins on this page
            return p, own["id"] if whole else pb

        def marked(f, cls=None):
            return any(q[4] is not None and q[0] < f[1] and f[0] < q[1] and (cls is None or cls in q[4]["class"]) for q in parts)

        blank, seen = text, set()
        for a, _, _, _, mark in parts:   # what the editor has resolved by hand
            if mark is not None and mark.has_attr("data-to") and id(mark) not in seen:
                seen.add(id(mark))
                z = max(q[1] for q in parts if q[4] is mark)
                blank = blank[:a] + "\x00" * (z - a) + blank[z:]
                out += [Ref(*r[2:], *here(a), "main" if "main" in mark["class"] else "") for r in find_refs(mark["data-to"])]
        lead = re.match(r"\W*(?:(?:Compare|Comp\.|See|Cf\.)\s+)?", blank).end()
        margin = "ref" in (block.get("class") or []) and not FULL.match(blank, lead) and not ONE.match(blank, lead)
        found = find_refs(blank, last if margin else None)
        if foot is None and found:
            last = found[-1][2]
        ed = []   # the editor's words in a note
        if foot is not None:
            m = EDITOR.match(text)
            ed = [(0, len(text), m.group(1))] if m else [
                (m.start(), m.end(), m.group(1)) for m in re.finditer(r"\[(Ed|Tr)\.?:.*?(?:\]|$)", text)]
        for a, z, sort in ed:
            mine = [f for f in found if a <= f[0] < z]
            quoted = [f for f in mine if text[:f[0]].rstrip(" ,.")[-1:] in ("“", '"') and text[f[1]:].lstrip(" ,.")[:1] in ("”", '"')]
            rest = text[a:z]
            for f in reversed(mine):
                rest = rest[:f[0] - a] + rest[f[1] - a:]
            bare = sort == "Tr" or sort == "Ed" and not PLAIN.sub("", rest)
            out += [Ref(*f[2:], *here(f[0]), "ed") for f in mine if (bare or marked(f)) and f not in quoted]
            found = [f for f in found if f not in mine]
        out += [Ref(*f[2:], *here(f[0]), "main" if marked(f, "epi") else "") for f in found]
        if loose is not None:
            for m in LOOSE.finditer(blank):
                if not any(f[0] < m.end() and m.start() < f[1] for f in found) and not any(a <= m.start() < z for a, z, _ in ed):
                    loose.append((len(out), here(m.start())[0], text[max(0, m.start() - 400):m.start()], m.group(), text[m.end():m.end() + 160]))
    return [r for r in out if r.page]


# ---- the index pages ------------------------------------------------------------

KEY = ("<b>Bold</b>: the text of a sermon, or the verses a commentary explains. "
       "[Square brackets]: the reference is given in an editor’s note.")
LIBRARY = "https://cabematthews.com/methodistlibrary/scripture/"


def book_slug(book):
    """The name of a book in the addresses of the library's general index: "1-corinthians"."""
    return re.sub(r"\W+", "-", BOOKS[book][0].split(" (")[0].lower())


def _plain(label):
    """One form for one passage: "3, 4" and "3–4" are the same."""
    ch, colon, vs = label.partition(":")
    if not colon or ":" in vs or not re.fullmatch(r"\d+(?:(?:–|, )\d+)*", vs):
        return label
    spans = []
    for part in vs.split(", "):
        a, *_, z = [int(x) for x in part.split("–")] * 2 if "–" not in part else [int(x) for x in part.split("–")]
        if spans and a == spans[-1][1] + 1:
            spans[-1][1] = z
        else:
            spans.append([a, z])
    return ch + ":" + ", ".join(f"{a}" if a == z else f"{a}–{z}" for a, z in spans)


def _places(entries):
    """The works and pages of one passage. entries: (Ref, name of the work, address of the text)."""
    works = {}
    for r, cite, href in entries:
        pages = works.setdefault(cite, {})
        old = pages.get(r.page)
        if old is None or ["main", "", "ed"].index(r.kind) < ["main", "", "ed"].index(old[0]):
            pages[r.page] = (r.kind, href)
    parts = []
    for cite, pages in works.items():
        links = []
        for page, (kind, href) in pages.items():
            a = f'<a href="{html.escape(href)}">{html.escape(str(page))}</a>'
            links.append(f"<b>{a}</b>" if kind == "main" else f"[{a}]" if kind == "ed" else a)
        parts.append(f'{html.escape(cite)}, {"pp." if len(pages) > 1 else "p."}&#160;{", ".join(links)}')
    return "; ".join(parts)


def book_list(count, link):
    """The books of the Bible with the number of references to each. count: {book: number}."""
    out = [f'<p class="muted">{sum(count.values()):,} references. {KEY}</p>']
    for name, first, end in GROUPS:
        books = [b for b in range(first, end) if count.get(b)]
        if books:
            out.append(f'<h2>{name}</h2><ul class="books">' + "".join(
                f'<li><a href="{link(b)}">{html.escape(BOOKS[b][0])}</a> <span>{count[b]:,}</span></li>' for b in books) + "</ul>")
    return "\n".join(out)


def book_page(book, authors, link, anchor):
    """The passages of one book, chapter by chapter. authors: [(name or None, entries)];
    link(book) is the address of another book's page, anchor(chapter) the id of a chapter."""
    passages, books = {}, sorted({r.book for _, entries in authors for r, _, _ in entries})
    for name, entries in authors:
        for e in entries:
            if e[0].book == book:
                passages.setdefault((e[0].chapter, e[0].verse, _plain(e[0].label)), {}).setdefault(name, []).append(e)
    chapters = {}
    for (ch, v, label), who in passages.items():
        chapters.setdefault(ch, []).append(([v, *map(int, re.findall(r"\d+", label)[1:])], label, who))
    title, single = html.escape(BOOKS[book][0]), BOOKS[book][1] == 1
    out = []
    if len(chapters) > 1:
        out.append('<p class="jump">' + " ".join(f'<a href="#{anchor(ch)}">{ch}</a>' for ch in sorted(chapters)) + "</p>")
    for ch in sorted(chapters):
        head = title if single else f'{"Psalm" if title == "Psalms" else title} {ch}'
        out.append(f'<h2 id="{anchor(ch)}">{head}</h2><ul>')
        for _, label, who in sorted(chapters[ch], key=lambda x: x[:2]):
            if ":" not in label:
                label = "all" if single else label if "–" in label else "chapter"
            elif single:
                label = label.partition(":")[2]
            if None in who:
                text = _places(who[None])
            else:
                text = "".join(f'<span class="by"><i>{html.escape(n)}</i> {_places(e)}</span>' for n, e in who.items())
            out.append(f'<li><span class="sref">{html.escape(label)}</span><span class="at">{text}</span></li>')
        out.append("</ul>")
    i = books.index(book)
    out.append('<nav class="chapnav"><span>' + (f'← <a href="{link(books[i - 1])}">{html.escape(BOOKS[books[i - 1]][0])}</a>' if i else "")
               + "</span><span>" + (f'<a href="{link(books[i + 1])}">{html.escape(BOOKS[books[i + 1]][0])}</a> →' if i + 1 < len(books) else "")
               + "</span></nav>")
    return "\n".join(out)


def counts(refs):
    count = {}
    for r in refs:
        count[r.book] = count.get(r.book, 0) + 1
    return count


def write_author_index(found, out_dir, scope):
    """The index of one author, as fragments for the reader: scripture.html lists the books and
    scripture-<n>.html holds one of them. found: [(Ref, name of the work)]; scope says what is indexed."""
    entries = [(r, cite, "#" + r.anchor) for r, cite in found]
    link = lambda b: f"#scripture-{b}"
    count = counts(r for r, _ in found)
    (out_dir / "scripture.html").write_text(
        f'<div class="text sidx"><h1>Index of Scripture references</h1><p class="lede">{html.escape(scope)}</p>'
        f'{book_list(count, link)}<p class="wider"><a href="{LIBRARY}">Index to all the authors of the Methodist Library</a></p></div>')
    for b in count:
        (out_dir / f"scripture-{b}.html").write_text(
            f'<div class="text sidx"><p class="muted up"><a href="#scripture">Index of Scripture references</a> · {html.escape(scope)}</p>'
            f'<h1>{html.escape(BOOKS[b][0])}</h1>'
            f'<p class="wider"><a href="{LIBRARY}{book_slug(b)}/">The same book in all the authors of the Methodist Library</a></p>'
            f'{book_page(b, [(None, entries)], link, lambda ch: f"scripture-{b}-{ch}")}</div>')
