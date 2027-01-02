"""The index of personal names.

`found(records, table)` finds the persons named in the text and `write_author_index` writes the
index pages. Who is who stands in the table, `names.txt`. Like scripture.py this file holds nothing
about one author, so that it can serve the Methodist Library too.
"""
import bisect
import html
import re
import unicodedata
from collections import namedtuple

Person = namedtuple("Person", "group name who")
Place = namedtuple("Place", "person chapter page anchor ed")

TRINITY, BIBLE, OTHERS = "Persons of the Trinity", "Persons in Scripture", "Other persons"
# A Scripture reference names a book, not a person.
REFERENCE = re.compile(
    r"(?:\b[123] )?\b(?:John|James|Matthew|Mark|Luke|Peter|Jude|Daniel|Job|Isaiah|Jeremiah|Ezekiel|Hosea|Joel|Amos|Jonah|Micah"
    r"|Zechariah|Malachi|Joshua|Samuel|Ezra|Nehemiah|Esther|Ruth|Timothy|Titus|Philemon|Haggai|Zephaniah|Jno|Jhn)"
    r"(?:,|\.)? ?\d[\d:,;–\- ]*")
EDITOR = re.compile(r"(?:Ed|Tr|NY|New York|1885)\b")   # a note of the editor's
INLINE = re.compile(r"\[(?:Ed|Tr)\.?:.*?(?:\]|$)")
OWN_PAGE = 120   # a person named on more pages than this has a page to himself


def read_table(path):
    """[(Person or None, regular expression, {chapter: [(first page, last page)]} or None)], and for a
    cross-reference (Person, None, heading it points to)."""
    group, rules = None, []
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("["):
            group = line.strip("[] ")
            continue
        name, who, spellings = [x.strip() for x in line.split(" | " if line.count(" | ") == 2 else "|", 2)]
        person = Person(group, name, who) if name != "-" else None
        if spellings.startswith("see "):
            rules.append((person, None, spellings[4:]))
            continue
        for spelling in re.split(r";\s+(?![^(]*\))", spellings):
            rx, at, where = spelling.partition(" @")
            places = None
            if at:
                places = {}
                for part in where.split(", "):
                    chapter, _, pages = part.partition(":")
                    places[chapter] = [(a, b or a) for a, _, b in (x.partition("-") for x in pages.split())]
            rules.append((person, re.compile(f"(?:{rx})(?!\\w)"), places))
    return rules


def _within(page, spans):
    if not spans:
        return True
    return any(page == a or a.isdigit() and page.isdigit() and int(a) <= int(page) <= int(b) for a, b in spans)


def found(records, rules, spans=None):
    """The persons named in the records: [Place], in the order of the text. `spans`, if given, is filled
    with (start, end, person, editor's note?) in the joined text, for checking.
    records: [(chapter id, page, address, text, kind)], kind "n" for a footnote."""
    starts, texts, at = [], [], 0
    for r in records:
        starts.append(at)
        texts.append(r[3])
        at += len(r[3]) + 1
    whole = REFERENCE.sub(lambda m: "\x01" * len(m[0]), "\n".join(texts))
    editors = []
    for i, r in enumerate(records):
        editors.append([(0, len(r[3]))] if r[4] == "n" and EDITOR.match(r[3]) else
                       [m.span() for m in INLINE.finditer(r[3])] if "[" in r[3] else [])
    hits = []
    for person, rx, places in rules:
        if rx is None:
            continue
        for m in rx.finditer(whole):
            a, z = m.span()
            if a and (whole[a - 1].isalnum() or whole[a - 1] == "_"):
                continue
            i = bisect.bisect_right(starts, a) - 1
            if places is not None and (records[i][0] not in places or not _within(str(records[i][1]), places[records[i][0]])):
                continue
            hits.append((a, z, places is not None, i, person))
    # the longest spelling wins, and one meant for this very place wins over a general one of its length
    taken, out = bytearray(len(whole)), []
    for a, z, _, i, person in sorted(hits, key=lambda h: (h[0] - h[1], not h[2], h[0])):
        if any(taken[a:z]):
            continue
        taken[a:z] = b"\x01" * (z - a)
        if person is None:
            continue
        ed = any(x <= a - starts[i] < y for x, y in editors[i])
        if ed and person.group != OTHERS:
            continue
        if spans is not None:
            spans.append((a, z, person, ed))
        out.append((a, Place(person, records[i][0], str(records[i][1]), records[i][2], ed)))
    return [p for _, p in sorted(out, key=lambda x: x[0]) if p.page]


# ---- the index pages ------------------------------------------------------------

KEY = "[Square brackets]: the name is given in an editor’s note."


def _plain(name):
    name = name.replace("’", "").replace("Œ", "Oe").replace("œ", "oe").replace("Æ", "Ae").replace("æ", "ae")
    return "".join(c for c in unicodedata.normalize("NFD", name) if not unicodedata.combining(c)).lower()


def _slug(text):
    return re.sub(r"\W+", "-", _plain(text)).strip("-")


def _pages(places):
    """The pages of one work, each once. places: [(Place, address)]."""
    pages = {}
    for p, href in places:
        if p.page not in pages or pages[p.page][0] and not p.ed:
            pages[p.page] = (p.ed, href)
    links = [f'<a href="{html.escape(h)}">{html.escape(n)}</a>' for n, (_, h) in pages.items()]
    links = [f"[{a}]" if ed else a for a, (ed, _) in zip(links, pages.values())]
    return f'{"pp." if len(links) > 1 else "p."}&#160;{", ".join(links)}'


def _by(key, things):
    out = {}
    for t in things:
        out.setdefault(key(t), []).append(t)
    return out


def _count(places):
    return len({(c, p.page) for p, c, *_ in places})


def _head(person):
    return html.escape(person.name) + (f' <i>{html.escape(person.who)}</i>' if person.who else "")


def write_author_index(places, out_dir, scope, rules=()):
    """The index of one author, as fragments for the reader: names.html lists the persons, names-<letter>.html
    gives the pages for one letter, and the persons named most often have pages of their own.
    places: [(Place, name by which the text is cited, name of the work, title of the chapter, address)].
    rules: the table, for its cross-references and the order of the Persons of the Trinity.
    Returns the number of persons."""
    people = _by(lambda x: x[0].person, places)
    order = sorted(people, key=lambda p: (_plain(p.name.removeprefix("The ")), p.who))
    own = {p for p in order if p.group == TRINITY or _count(people[p]) > OWN_PAGE}
    slugs = {}
    for p in order:
        s = _slug(p.name)
        slugs[p] = s if s not in slugs.values() and len(s) > 1 else s + "-" + _slug(p.who)
    letter = lambda p: _plain(p.name.removeprefix("The "))[0]
    letters = sorted({letter(p) for p in order})
    link = lambda p: f"#names-{slugs[p]}" if p in own else f"#names-{letter(p)}-{slugs[p]}"
    jump = '<p class="jump">' + " ".join(f'<a href="#names-{x}">{x.upper()}</a>' for x in letters) + "</p>"
    up = f'<p class="muted up"><a href="#names">Index of names</a> · {html.escape(scope)}</p>'

    headings, see = [p.name for p, _, _ in rules if p], {}   # {Person: the Person to see}
    for p, rx, name in rules:
        if rx is None:
            see[p] = next(q for q in people if q.name == name)
    groups = []
    for g in (TRINITY, BIBLE, OTHERS):
        who = [p for p in order if p.group == g]
        if g == TRINITY:   # in the order of the table
            who.sort(key=lambda p: headings.index(p.name))
        if who:
            groups.append(f'<h2>{g}</h2><ul class="books">' + "".join(
                f'<li><a href="{link(p)}">{html.escape(p.name)}</a> <span>{_count(people[p]):,}</span></li>' for p in who) + "".join(
                f'<li>{html.escape(p.name)} <span>see <a href="{link(q)}">{html.escape(q.name)}</a></span></li>' for p, q in see.items() if p.group == g) + "</ul>")
    (out_dir / "names.html").write_text(
        f'<div class="text sidx"><h1>Index of names</h1><p class="lede">{html.escape(scope)}</p>'
        f'<p class="muted">{len(people):,} persons. The number is the number of pages.</p>{jump}{"".join(groups)}</div>')

    for i, x in enumerate(letters):
        rows = []
        for p in sorted([*order, *see], key=lambda p: (_plain(p.name.removeprefix("The ")), p.who)):
            if letter(p) != x:
                continue
            if p in see:
                rows.append(f'<li><span class="sref">{_head(p)}</span><span class="at">See <a href="{link(see[p])}">{html.escape(see[p].name)}</a></span></li>')
                continue
            if p in own:
                text = f'<a href="{link(p)}">{_count(people[p]):,} pages</a>'
            else:
                text = "; ".join(f"{html.escape(c)}, {_pages([(t[0], t[4]) for t in ts])}"
                                 for c, ts in _by(lambda t: t[1], people[p]).items())
            rows.append(f'<li id="names-{x}-{slugs[p]}"><span class="sref">{_head(p)}</span><span class="at">{text}</span></li>')
        prev, nxt = letters[i - 1] if i else "", letters[i + 1] if i + 1 < len(letters) else ""
        (out_dir / f"names-{x}.html").write_text(
            f'<div class="text sidx names">{up}<h1>{x.upper()}</h1><p class="muted">{KEY}</p>{jump}<ul>{"".join(rows)}</ul>'
            f'<nav class="chapnav"><span>{f"""← <a href="#names-{prev}">{prev.upper()}</a>""" if prev else ""}</span>'
            f'<span>{f"""<a href="#names-{nxt}">{nxt.upper()}</a> →""" if nxt else ""}</span></nav></div>')

    for p in own:
        works = _by(lambda t: t[2], people[p])
        out = ['<p class="jump list">' + " · ".join(f'<a href="#names-{slugs[p]}-{i}">{html.escape(c)}</a>' for i, c in enumerate(works, 1)) + "</p>"]
        for i, (c, ts) in enumerate(works.items(), 1):
            rows = "".join(f'<li><span class="sref">{html.escape(title)}</span><span class="at">{_pages([(t[0], t[4]) for t in us])}</span></li>'
                           for title, us in _by(lambda t: t[3], ts).items())
            out.append(f'<h2 id="names-{slugs[p]}-{i}">{html.escape(c)}</h2><ul>{rows}</ul>')
        (out_dir / f"names-{slugs[p]}.html").write_text(
            f'<div class="text sidx names">{up}<h1>{html.escape(p.name)}</h1>'
            f'<p class="muted">{html.escape(p.who + ". " if p.who else "")}{_count(people[p]):,} pages, by work and chapter.'
            f'{" " + KEY if any(t[0].ed for t in people[p]) else ""}</p>{"".join(out)}</div>')
    return len(people)
